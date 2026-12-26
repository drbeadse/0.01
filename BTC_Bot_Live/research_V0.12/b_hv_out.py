"""research_V0.12 batch HV: the tables, the sentences and the register's lines (used by b_hv.py alone). Everything is written so that a reader sees at once that
HV1, HV2-buy, HV2-soft and MV1 are estimates that decide nothing; the numbers of L2 stand in HV_provenance.csv with file, reading, cell and side."""
import sys; sys.dont_write_bytecode = True
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import v12_run as R
import l2_c1_stats as S, l2_c2_harvest as C2
import b_hv_core as C

PT = C.PT; O = R.Outcome; PRIMARY = ('HV1', 'HV2-buy', 'HV2-soft', 'MV1'); HV2 = {'HV2-buy': 'hv2_buy', 'HV2-soft': 'hv2_soft'}; HVA = C2.DAYS.format(C.DAYS_MIN)
MERGED = 'not run: identical to buy at this size'
HEAD = 'ESTIMATES THAT DECIDE NOTHING'
NO_S3 = "S3 was not read: no arm of this batch is tested (L2's power gate), and S3 can only take a pass away"
TWO = "'Nominal': the interval of the fixed-b t as if it had its textbook size. 'Size-corrected': from the null quantiles of L2.C (HV1 90%; HV2 95%, HV-a); quote this one first. Where it is missing L2.C has no factor for the series"
S3_COLUMNS = ('S3', 'S3_less_the_nearer_zero_skill_mean', 'S3_t', 'S3_discount_t', 'S3_discount_t_newey_west', 'S3_note')
INFORMED = "S3 is harvest-informed (R3's record ran to 2026-11-08): lenient for a claim in the harvest's favour, harsh for one against it"
FIXED_LINE = 'fixed-fraction line: holding 85% of V7ns costs 1.4 CAGR points in the central planning row and 10.4 in history; 75% costs 2.8 and 17.6'
CLAIM = {'HV1': "the ladder's own trading beyond its exposure-matched twin", 'HV2-buy': "'buy' beyond 'gated', net of exposure", 'HV2-soft': "'soft' beyond 'gated', net of exposure", 'MV1': 'a target floor of 0.5% against 0.3%'}
GOOD = {'Drag': 'passed', 'Costs': 'passed', 'Saves': 'passed', 'Equivalent': 'passed', 'Different, policy ahead': 'passed', 'Different, stage 0 ahead': 'passed', 'No evidence': 'failed', 'Inconclusive': 'failed', 'Neither': 'failed', 'Not applicable': 'not applicable'}

def f2(x, s='+.2f'): return 'none' if x is None or not math.isfinite(x) else format(round(x, 2) + 0. if s == '+.2f' else x, s)
def interval(mean, se, cv):
    """the nominal 90% interval in words; a series without variation has none, whatever its mean"""
    return f'nominal 90% interval {f2((mean - cv * se) * PT)} to {f2((mean + cv * se) * PT)}' if se > 0 else 'no interval (no variation)'
def corrected(e):
    """(level, low, high) of the size-corrected interval of an estimate row: HV2 stands on HV-a's factors, HV1 on the registered ones; None without a factor or a variation"""
    t = '_hv_a' if e.get('size_corrected_low_hv_a') is not None else ''; return (e['size_corrected_level' + t], e['size_corrected_low' + t], e['size_corrected_high' + t]) if e.get('size_corrected_low' + t) is not None else None
def both(e, cv):
    """the nominal interval and the size-corrected one beside it: the nominal one of a matched statistic is too narrow (L2.C), so it never stands alone"""
    s, c = interval(e['mean'] / PT, e['se'] / PT, cv), corrected(e); return s if not e['se'] > 0 else s + (f', size-corrected {c[0]} interval {f2(c[1])} to {f2(c[2])}' if c else ', no size-corrected one')


# ------------------------------------------------------------------ L2's numbers and where each comes from
class L2:
    """the zero-skill means, factors and critical values of L2.C, each written down with its source when it is used"""
    def __init__(self, ctx, cen):
        self.c = cen; self.rows = {}; self.mu0 = pd.read_csv(ctx.pinned('L2C_harvest_mu0.csv'), low_memory=False)
        with open(ctx.pinned('L2C.json'), encoding='utf-8') as f: d = json.load(f)
        self.day = d['matched_statistics']; self.small = d['matched_statistics_at_85_and_250_usd']; self.card = d['hv1_proposal_condition_at_85_usd']; self.z = d['zero_skill_extremes_pts_yr']
    def put(self, for_, what, value, file, entry, reading, cell, side):
        x = self.rows.setdefault((what, entry, reading, side), dict(used_for='', number=what, value=value, file=file, entry=entry, reading=reading, cell=cell, side=side))
        if for_ not in x['used_for'].split('; '): x['used_for'] = '; '.join(filter(None, (x['used_for'], for_)))
        return x
    def centre(self, arm, key):
        """(most negative, least negative) zero-skill mean in points a year, and which cell and gate state gave each"""
        name, fill, size, match = key.split('|'); q = self.z[key]; m = self.mu0; f, n = ('p05', 'price') if fill == 'p05_n_by_price' else (fill, 'value'); m = m[(m.statistic == name) & (m.match == match) & (m.fill_rule == f) & (m.n_rule == n) & (m.size_usd == int(size))]; out = []
        for side, x in (('most negative', q['centre_most_negative']), ('least negative', q['centre_least_negative'])):
            cell = 'all driftless PW cells: no difference in any world'
            if name != 'mv1' or x != 0:
                hit = [f'PW cell {j}' + ('' if pd.isna(w.gate_closed_share) else f', gate closed {w.gate_closed_share:.0%} in episodes of {w.gate_episode_days:.0f} days') for _, w in m.iterrows() for j in range(4) if pd.to_numeric(w[f'mu0_cell{j}_pts_yr'], errors='coerce') == x]; cell = hit[0] if hit else 'not found in the table'
            self.put(arm, 'zero-skill mean, points a year', x, 'out/L2C.json (zero_skill_extremes_pts_yr); per cell in out/L2C_harvest_mu0.csv', key, 'registered centre', cell, side); out.append(float(x))
        return tuple(out)
    def kappa(self, arm, key):
        """{reading: (kappa low, kappa high, critical value low, high)} of the statistic behind a centre key; HV2 decides on HV-a's reading, HV1 on the registered one"""
        name, fill, size, match = key.split('|')
        if name == 'mv1': return {}
        where, q = ('matched_statistics', self.day[f'{name}|{match}']) if size == '1000' else ('matched_statistics_at_85_and_250_usd', self.small[f'{name}|value|{size}|{match}']); out = {}
        for label, x in (('registered', q), ('30 days that matter (HV-a)', q['readings_not_registered'][HVA])):
            if name == 'hv1' and label != 'registered': continue
            for side in ('low', 'high'): w = x[f'where_{side}']; cell = f"PW cell {w['cell']}" + ('' if w.get('gate_closed_share') is None else f", gate closed {w['gate_closed_share']:.0%} in episodes of {w['gate_episode_days']} days") + f", {w['worlds']} worlds"; self.put(arm, 'factor kappa', x[f'kappa_{side}'], f'out/L2C.json ({where})', f'{name}|{size}|{match}' + ('' if fill == 'p05' else ' (measured at the 0.05% trade-through)'), HVA if label != 'registered' else 'registered: ' + x.get(f'set_{side}', ''), cell, side + ' side')
            out[label] = tuple(float(x[k]) for k in ('kappa_low', 'kappa_high', 'corrected_low', 'corrected_high'))
        return out

    def cost_rule(self, arm, key): self.put(arm + ' at the 0.25% fee', 'zero-skill mean, points a year', self.z[key]['centre_most_negative'], 'out/L2C.json (zero_skill_extremes_pts_yr)', key, "the primary cost's centre, as decided for the cost rule", 'as above', 'both')
    def factor(self, key, side):
        """the row of the factor that an arm's estimate meets on one side: HV-a's for HV2, the registered one for HV1"""
        name, _, size, match = key.split('|'); return next(v for (w, e, r, s), v in self.rows.items() if w == 'factor kappa' and e == f'{name}|{size}|{match}' and s == f'{side} side' and (name == 'hv1' or r == HVA))
    def source(self, key):
        """where the size-corrected interval of an arm comes from: file and reading, factor and binding cell of each side"""
        a, b = self.factor(key, 'low'), self.factor(key, 'high'); return f"size-corrected interval from {a['file']}, {'registered' if key.startswith('hv1') else 'HV-a'}: " + ', '.join(f"{x['side']} kappa {x['value']:.3f} ({x['cell']})" for x in (a, b))
    def grid(self): return sorted(float(x) for x in self.mu0.gate_closed_share.dropna().unique())               # the shares of closed days that L2.P imposed on its worlds
    def closed(self, x):
        """the share of days with the reconstructed gate closed, per window, beside the grid of L2's worlds, and whether it lies outside of it"""
        g = self.grid(); s = {w: n / x[f'days_{w}'] for w, n in zip(('S1i', 'S2'), x['closed'])}; out = [w for w, v in s.items() if not g[0] <= v <= g[-1]]
        return 'the reconstructed gate was closed on ' + ' and '.join(f"{s[w]:.0%} of the days of {w} ({n} of {x[f'days_{w}']})" for w, n in zip(s, x['closed'])) + f"; L2's worlds: {', '.join(f'{v:.0%}' for v in g)}; " + (f"outside their range in {' and '.join(out)}" if out else 'inside their range in both windows')

def power_line(ctx, arm, pw, put):
    """L2's sentence about the arm: the share of worlds that have a test at all, and the power among them"""
    p = pd.read_csv(ctx.pinned('power.csv'), low_memory=False); q = p[(p.arm == arm) & (p.kind == 'cell')]; w = pd.to_numeric(q.power_at_delta_star, errors='coerce').to_numpy(float); src = 'out/power.csv'
    if arm == 'MV1': return "L2 could not measure its power: the two ladders never differ on the worlds of L2"
    has = 1. - q.share_of_worlds_without_a_test.to_numpy(float); among = w / np.maximum(has, 1e-12); put(arm, 'power at 2 points a year', pw['power'], src, f'arm {arm}', 'binding world', str(p[(p.arm == arm) & (p.kind == 'arm')].binding_world.iloc[0]), 'claimed side' if arm == 'HV1' else 'the weaker side'); put(arm, 'share of worlds with a test, smallest', float(has.min()), src, f'cell rows of {arm}', 'over the 12 PW cells and SR' + ('' if arm == 'HV1' else ', worst gate state'), f"{q.world_type.iloc[int(has.argmin())]} {f2(q.cell.iloc[int(has.argmin())], '.0f')}", 'n/a')
    t = f"L2's power at 2 points a year is {pw['power']:.3f} (0.5 is needed): {has.min():.0%} to {has.max():.0%} of the worlds of a cell have a test" + (' in the worst gate state' if arm in HV2 else '') + f', and the power among them is {among.min():.2f} to {among.max():.2f}'
    if arm in HV2: v = p[(p.arm == arm) & (p.kind == 'reading') & (p.reading == 'at least 30 days that matter in each window')].iloc[0]; put(arm, 'power at 2 points a year', float(v.power_at_delta_star), src, f'reading row of {arm}', HVA, v.binding_world, 'the weaker side'); t += f'; with at least 30 days that matter in each window (HV-a) it is {float(v.power_at_delta_star):.3f}'
    return t


# ------------------------------------------------------------------ tables
def estimate(i, row, x, l2, cv95, cv975, disc):
    """one row of HV_estimates.csv: everything in points a year at the sleeve"""
    kind, a, b, how, first, key = row; m, se = x['mean'], x['se']; at = lambda k: (m + k * se) * PT if se > 0 else None; arm = next(p for p in PRIMARY if i.startswith(p)); o = dict(arm=i, reads_as='estimate, decides nothing' if i in PRIMARY else 'counted reading or readout of ' + arm, series=f"{a} less {b or {'day': 'its daily twin', 'bar': 'its bar-level twin', 'time': 'its time-weighted twin', 'hold': 'bitcoin'}[how]}" + (', each less its twin' if kind == 'hv2' and how != 'raw' else ''), first_day=str(first.date()), days=x['days'], mean=m * PT, ci90_low=at(-cv95), ci90_high=at(cv95), se=se * PT, t_against_0=C.t_of(m, se))
    if key:
        lo, hi = l2.centre(i, key); o.update(zero_skill_most_negative=lo, zero_skill_least_negative=hi, less_the_nearer_zero_skill_mean=C.nearest(m * PT, lo, hi), t_against_most_negative=C.t_of(m - lo / PT, se), t_against_least_negative=C.t_of(m - hi / PT, se), centre="the primary construction's (D-V12-HV-2)" if 'expanding' in i else 'L2.C, from worlds with k, m, widen at 1, 2, 1, the meta gate open and unlimited volume')
        for label, (k0, k1, q0, q1) in l2.kappa(i, key).items(): t = '' if label == 'registered' else '_hv_a'; o.update({f'kappa_low{t}': k0, f'kappa_high{t}': k1, f'critical_value_low{t}': q0, f'critical_value_high{t}': q1, f'size_corrected_low{t}': at(-q1), f'size_corrected_high{t}': at(-q0), f'size_corrected_level{t}': '90%' if kind == 'hv1' else '95%'})
    else: o.update(centre='none: L2.C has no zero-skill mean for this series, so its mean is not centred')
    o.update(S1i=x['S1i'] * PT, S2=x['S2'] * PT, days_that_matter_S1i=x['matter_S1i'], days_that_matter_S2=x['matter_S2'], days_that_differ=x['differ_S1i'] + x['differ_S2'], share_of_days_without_a_lot=x['no_lot']['S1i+S2'], not_applicable=f"no lot on more than half of the days of {x['dead']}" if x['dead'] else 'the gate never closes in a window' if min(x.get('closed', [1])) == 0 else '')
    if 'closed' in x: g = l2.grid(); o.update({f'gate_closed_share_{w}': n / x[f'days_{w}'] for w, n in zip(('S1i', 'S2'), x['closed'])}, gate_closed_share_in_the_worlds_of_L2=g)
    if 'fee25' in x: l2.cost_rule(i, key)
    if i in PRIMARY: o.update(dict.fromkeys(S3_COLUMNS))                  # empty for an arm that is not tested: S3 is not read for it
    if 'S3' in x: c = C.nearest(x['S3'] * PT, lo, hi) if key else x['S3'] * PT; o.update(S3=x['S3'] * PT, S3_less_the_nearer_zero_skill_mean=c if key else None, S3_t=C.t_of(c / PT, x['S3_se']), S3_discount_t=disc['t'], S3_discount_t_newey_west=disc['nw'], S3_note=INFORMED)
    if 'exposure_mean' in x: o.update(exposure_component=x['exposure_mean'] * PT, exposure_component_sum_points=x['exposure_sum'] * 100)
    return o

def windows(st):
    rows = []
    for i in PRIMARY:
        if i in st: rows += [dict(arm=i, period=str(y), days=n, mean_points_a_year=m * PT) for y, (m, n) in st[i]['by_year'].items()]
    return rows

def lots(T):
    out = []
    for name, t in T.items():
        for w, (a, z) in C.WINDOWS.items():
            x = t.loc[a:z]; n = x.N_first.to_numpy(float); out.append(dict(ladder=name, window=w, days=len(x), N_min=n.min(), N_p10=np.quantile(n, .1), N_median=np.median(n), N_max=n.max(), share_of_days_without_a_lot=float((n == 0).mean()), mean_open_lots=float(x.open.mean()), mean_btc_share=float(x.e_prev.mean()), buys=int(x.buys.sum()), sells=int(x.sells.sum()), taker_buys=int(x.taker.sum()), fills_cut_by_the_volume_cap=int(x.capped.sum())))
    return out

def flags(g, T, name):
    """section 7's flags per window and per year; lots skipped: the buys that 'buy' made on closed days"""
    import lib
    W = {**C.WINDOWS, **{str(y): (C.T(f'{y}-01-01'), min(C.T(f'{y}-12-31'), C.Z)) for y in range(2018, 2026)}}; shut = g.gated.reindex(T.index).to_numpy() == 0; b = T.buys.where(shut, 0)
    return [dict(record=name, window=w, **x) for w, x in lib.r3_gate_flags(g, W, {w: int(b.loc[a:z].sum()) for w, (a, z) in W.items()}).items()]


# ------------------------------------------------------------------ the whole output
def write(ctx, r, ROWS, pw, cen, merged):
    st, ver, fam, s3 = r['tests']['st'], r['tests']['verdicts']['out'], r['tests']['verdicts']['family'], r['s3']['arms']; T, I = r['ladders']['T'], r['inputs']; l2 = L2(ctx, cen); disc = R.discount(); cv95, cv975 = S.cv(.95), S.cv(.975)
    E = {i: estimate(i, row, st[i], l2, cv95, cv975, disc) for i, row in ROWS.items() if i in st}; N = lots(T); out = {}; live = [a for a in PRIMARY if a in ROWS]; est = [a for a in live if a not in fam and ver[a][0] != 'Not run']
    ci = lambda e: f"{f2(e['mean'])} points a year, {both(e, cv95)}"; short = lambda e: f"{f2(e['mean'])} pts/yr, " + both(e, cv95).replace(' interval', ''); label = ', '.join(est)
    say = [f'{HEAD}: {label}. No pass, no fail, no proposal to the owner, no forward record.', "L2's power gate gives each of them less than 0.5 power at 2 points a year, so none was run as a test; each number below is a mean with its interval, once.", TWO] if not fam else [f"DRY WORLD WITH THE POWER GATE OFF for {', '.join(fam)}: the registered rules run here to be checked; on real data these arms are estimates that decide nothing"]
    if 'MV1' not in live: say += ["MV1 is not run: MV0 found that the 0.5% floor never decides at the 0% fee; its five keys were registered and archived there"]
    for a in live:
        v, why, parts = ver[a]
        if v == 'Not run': out[a] = O('archived', note=MERGED); say.append(f"{a}: not run, identical to 'buy' at this size (its lot is at least 90% of the full lot on {I['soft90']:.0%} of the scored days)"); continue
        x, e = st[a], E[a]; tag = 'ESTIMATE ONLY' if a in est else 'RULE (dry world)'; out[a] = O(GOOD.get(v, 'ran'), t=C.t_of(x['mean'] - (e['zero_skill_most_negative' if a == 'HV1' else 'zero_skill_least_negative' if x['mean'] * PT > e['zero_skill_least_negative'] else 'zero_skill_most_negative']) / PT, x['se']) if x['se'] > 0 else None, n=x['days'], note=('' if v == 'Estimate only' else v + ': ') + ('estimate only, decides nothing' if a in est else why[:90]) + '; ' + short(e))
        say.append(f"{a}: {tag}, {'' if v == 'Estimate only' else v.lower() + ': '}{why}. {CLAIM[a][0].upper() + CLAIM[a][1:]}: {ci(e)} at the sleeve (1,000 USD account, 0% fee and 2 bp a side)")
        say.append(f"  without skill it would be {f2(e['zero_skill_most_negative'])} to {f2(e['zero_skill_least_negative'])}; S1i {f2(e['S1i'])}, S2 {f2(e['S2'])}; days that matter S1i {x['matter_S1i']}, S2 {x['matter_S2']}" + (f"; the registered factors in place of HV-a's would give {f2(e['size_corrected_low'])} to {f2(e['size_corrected_high'])}" if a in HV2 and x['se'] > 0 else ''))
        if a != 'MV1': say.append('  ' + l2.source(ROWS[a][5]) + ('; ' + l2.closed(x) if a in HV2 else ''))
        if a in s3: say.append(f"  S3 {f2(e['S3'])}, t of what lies beyond the zero-skill range {f2(e['S3_t'])} beside the discount {disc['t']:.3f} ({disc['nw']:.3f} with Newey-West); {INFORMED}")
        if a in HV2: d = e['less_the_nearer_zero_skill_mean']; say.append('  the estimate lies ' + (f"{f2(d)} points beyond the zero-skill range, on the side where {'the gate costs' if d > 0 else 'the gate saves'}: it meets the factor of the {'high' if d > 0 else 'low'} side, {l2.factor(ROWS[a][5], 'high' if d > 0 else 'low')['value']:.3f}" if d and x['se'] > 0 else 'inside the zero-skill range: no side, no factor' if x['se'] > 0 else 'on no side: ' + C.no_test(x)))
        if 'fee25' in x: f = x['fee25']; say.append(f"  at the 0.25% fee {f2(f['mean'] * PT)}, {interval(f['mean'], f['se'], cv95)} (both ladders sell at least 0.8% above their level); on the primary cost's zero-skill mean")
        if a == 'HV1': say.append(f"  the seen bar would have been t {pw[a]['seen_bar']:.2f} (3.8 and {pw[a]['t_dsr_at_the_floor']:.2f} at the 1/n floor beside) times kappa {l2.factor(ROWS[a][5], 'low')['value']:.3f}, low side; MDE80 {pw[a]['mde80']}")
        say.append('  ' + power_line(ctx, a, pw[a], l2.put))
        if a in fam: say.append('  parts of the rule: ' + '; '.join(f'{k} {v}' for k, v in R.clean(parts).items()))
    for i, row in ROWS.items():
        if i in out or i == 'HV2 gate flags': continue
        arm = next(p for p in PRIMARY if i.startswith(p)); gone = arm == 'HV2-soft' and merged
        if gone: out[i] = O('archived', note=MERGED)
        elif row is not None: e = E[i]; out[i] = O('not applicable' if e['not_applicable'] else 'ran', t=e.get('t_against_most_negative' if row[0] == 'hv1' else 't_against_0', e['t_against_0']), n=e['days'], note=(e['not_applicable'] + '; ' if e['not_applicable'] else '') + short(e)); say.append(f"{i} (beside): {ci(e)}" + (f"; without skill {f2(e['zero_skill_most_negative'])} to {f2(e['zero_skill_least_negative'])}" if 'zero_skill_most_negative' in e else '; not centred') + (f"; exposure component {f2(e['exposure_component'])}" if 'exposure_component' in e else '') + (''.join(f"; N {x['window']} {x['N_min']:.0f} to {x['N_max']:.0f} lots, median {x['N_median']:.0f}" for x in N if x['ladder'] == row[1] and x['window'] != 'S1i+S2') if i.endswith(' USD') else '') + (f"; {e['not_applicable']}" if e['not_applicable'] else ''))
    cells = [E[i]['mean'] - E[i]['zero_skill_most_negative'] for i in ROWS if i == 'HV1' or i.startswith('HV1 fill')]; say.append(f"HV1 specification curve (beside; four fill rules, from 2018 and from 2020): {sum(x < 0 for x in cells)} of {len(cells)} cells lie below their own most negative zero-skill mean")
    A = r['account']; out['HV1 account'] = O('ran', t=A['t'] if A['se'] > 0 else None, n=A['days'], note=f"{f2(A['mean'] * PT)} pts/yr against V7ns, descriptive"); say.append(f"HV1 account (descriptive): V7ns with 500 USD and the sleeve with 500 USD less V7ns with 1,000 USD, both at hour 0 (no 24-hour band, 2.2): {f2(A['mean'] * PT)} points a year of the account, {interval(A['mean'], A['se'], cv95)}; risk per window in HV1_account.csv beside the {FIXED_LINE}")
    ep, sk, fl = [], [], flags(I['gates']['primary'], T['open'], 'rolling 1773 days') + flags(I['gates']['expanding'], T['open'], 'expanding from 2014')
    for a, v in (('HV2-buy', 'open'), ('HV2-soft', 'soft')):
        if v not in r['ladders']['episodes']: continue
        x = r['ladders']['episodes'][v]; ep += [dict(arm=a, **y) for y in x]; tot = sum(y['matched_excess_points'] for y in x); out[f'{a} episodes'] = O('ran', n=len(x), note=f'closed-gate episodes: {len(x)}, matched excess {tot:+.2f} points in all') if x else O('not applicable', note='the gate never closes'); say.append(f"{a} episodes (descriptive): closed-gate episodes: {len(x)}, matched excess inside them {tot:+.2f} points of the sleeve in all, {sum(y['matched_excess_to_the_next_episode_points'] for y in x):+.2f} up to the next episode")
        for y in r['ladders']['skipped'][v]:
            sk.append(dict(arm=a, **y))
            if y['window'] == 'S1i+S2': i = f"{a} skipped {y['horizon']}"; out[i] = O('ran', n=y['known'], note=f"{y['known']} of {y['buys']} buys, mean {f2(y['mean_pct'])}%") if y['buys'] else O('not applicable', note='no buy on a closed day'); say.append(f"{i} (descriptive): no buy on a closed day" if not y['buys'] else f"{i} (descriptive): {y['known']} of {y['buys']} buys on closed days have a value: mean {f2(y['mean_pct'])}%, {f2(y['share_positive'], '.0%')} above their cost, {f2(y['sum_usd'])} USD in all" + (f"; {y['still_open']} lots still open, marked at {f2(y['open_mark_mean_pct'])}%" if y.get('still_open') else ''))
    g = {x['window']: x for x in fl if x['record'].startswith('rolling')}; out['HV2 gate flags'] = O('ran', n=g['S1i+S2']['days'], note=f"closed on {g['S1i+S2']['days_closed']} days, longest run {g['S1i+S2']['longest_closed_run']}"); say.append('HV2 gate flags (descriptive, an approximation and not the live gate): ' + '; '.join(f"{w} closed on {g[w]['days_closed']} of {g[w]['days']} days, longest run {g[w]['longest_closed_run']}, {g[w]['lots_skipped']} buys skipped, {'closed' if g[w]['closed_to_end'] else 'open'} at its end, the 2% branch would have fired on {g[w]['branch2_share']:.0%} of days" for w in ('S1i', 'S2')))
    say.append('S3 was read for the primary series of ' + ', '.join(s3) + ' alone; no reading and no readout has an S3 number' if s3 else f"{NO_S3}. The last engine day of every step is {I['last_day']}, the last bar closes {I['last_bar'][:16]} UTC")
    if not any(a in HV2 for a in fam): say.append('HV2 at the 0.25% fee: not computed. That cost rule is a part of a test, the arms are estimates, and 2.9 has no key for such a series')
    say.append('The zero-skill means come from worlds with k, m, widen at 1, 2, 1, the meta gate open and unlimited volume (section 7). HV1 k121 has the k, m, widen of those worlds; the other centred series borrow the mean for the yearly choice too, and all of them for the meta gate and the volume cap')
    say.append('Skipped buys: 1M is 30 days; a mark carries the buying cost alone')
    say.append('The stage-0 floors behind every sleeve number: 0.3% at the 0% fee, 0.8% at the 0.25% fee'); say.append(f"Ladder data: k, m, widen each January and the meta gate from the frozen code; the half-spread of the taker branch is measured on {I['measured_half_spread']:.0%} of the bars from {C.CEX0} on, else 2.2 bp; the reference ladder of the gate ran with {I['ref']['budget_usd']:,.0f} USD and closed {I['ref']['lots_closed']} of {I['ref']['lots']} lots" + ('' if r['s3'].get('twenty_lots_fit', True) else '; in S3 a twentieth of its value no longer holds the exchange minimum on some days, and it buys nothing on them'))
    say.append("TF0 on Bitstamp's 5-minute bars in place of CEX.IO's: " + ('proxy validated' if (y := ctx.gates['TF0']['proxy']['5m'])['validated'] else f"proxy not validated ({y['label']})"))
    if (y := ctx.gates['TF0'].get('years_removed_intraday')): say.append(f'TF0 removed the years {y} from intraday endpoints: their days are not scored here')
    c85 = E['HV1 85 USD']; p85 = l2.centre('HV1', 'hv1|p05_n_by_price|85|day'); card = dict(mean=c85['mean'], must_be_below=l2.card['mean_must_be_below_pts_yr'], centre_with_N_by_value=c85['zero_skill_most_negative'], centre_with_N_by_price=p85[0], holds=bool(c85['mean'] < l2.card['mean_must_be_below_pts_yr'])); l2.put('HV1', 'zero-skill mean at 85 USD that a proposal needs, points a year', l2.card['mean_must_be_below_pts_yr'], 'out/L2C.json (hv1_proposal_condition_at_85_usd)', 'hv1|85|day', 'the lower of N by value and N by price', 'n/a', 'most negative')
    if ver['HV1'][0] == 'Drag': say.append(f"HV1 drag: no owner proposal. P0-C1 has not passed, so the replay is not validated against the real sleeve; the 85 USD readout is {'on' if card['holds'] else 'not on'} the drag side of both lot-count paths")
    l2.put('all', 'nominal critical values', f'{cv95:.6f} one-sided 5%, {cv975:.6f} two-sided 5%', 'lib_stats.fixedb_cv (L2-13), equal to nominal in out/L2C.json', 'fixed-b, Bartlett 0.1', 'nominal', 'n/a', 'both')
    if s3: l2.put('S3 numbers', 'contamination discount t', disc['t'], 'out/L2C_discount.json', f"K = {disc['K']}", 'primary K', 'n/a', f"{disc['nw']} with Newey-West")
    files = {'HV_RESULTS.txt': '\n'.join(say) + '\n', 'HV_estimates.csv': [dict(status=HEAD.lower(), **e) if i in est else dict(status='tested in a dry world with the power gate off' if i in fam else 'beside', **e) for i, e in E.items()], 'HV_years.csv': windows(st), 'HV_provenance.csv': list(l2.rows.values()), 'HV_lots.csv': N, 'HV2_gate_flags.csv': fl, 'HV2_episodes.csv': ep, 'HV2_skipped_buys.csv': sk,
             'HV1_account.csv': [dict(x, beside=FIXED_LINE) for x in A['rows']], 'HV_walk.csv': [dict(fee_pct=fee * 100, january=y, k=k, m=m, widen=w) for fee, ch in I['hi']['choices'].items() for y, k, m, w in ch if y >= 2014],
             'HV.json': dict(read_this_first=say[0], decides=bool(fam), outcomes={a: dict(outcome=v[0], why=v[1], parts=v[2]) for a, v in ver.items()}, tested=fam, power_gate={a: pw[a] for a in live}, hv1_at_85_usd=card, hv1_cells_below_their_own_zero_skill_mean=[sum(x < 0 for x in cells), len(cells)], hv2_at_the_0_25_fee={a: {k: st[a]['fee25'][k] * PT for k in ('mean', 'se', 'S1i', 'S2')} for a in HV2 if a in fam}, soft_lot_at_least_90_percent_on=I['soft90'], reference_ladder=I['ref'], bars_compared_with_the_store=I['bars'], last_engine_day=I['last_day'], s3=dict(read_for=s3, note=INFORMED, discount=disc) if s3 else dict(read_for=[], note=NO_S3))}
    dev = [dict(id='D-V12-HV-1', what='HV1 time-weighted, HV1 gated and HV1 fee 0.25% are printed without a zero-skill mean' + (', and so is MV1-fee25' if 'MV1' in live else ''), why='section 7 centres every harvest series on the zero-skill mean of its fill rule; L2.C measured none for these series, and no other mean may stand in for it. They are readings and readouts and enter no rule'),
           dict(id='D-V12-HV-2', what="the HV2 readings on the expanding record" + (" and HV2's cost rule at 0.25%" if any(a in HV2 for a in fam) else '') + ' are centred on the zero-skill mean of the primary construction', why='L2.C measured no mean of their own. That mean, the registered centre of the primary ladder too, comes from worlds with imposed gate states, k, m, widen fixed at 1, 2, 1, the meta gate open and unlimited volume (section 7), so not from the yearly choice, the meta gate or the volume cap of the real ladders')]
    gate = dict(passed=True, decides=bool(fam), estimates=est, s3_read_for=s3, outcomes={a: v[0] for a, v in ver.items()}, proposals=[], mv1='not run: the policy does not bind' if 'MV1' not in live else ver['MV1'][0])
    return R.Result(files, out, say, gate=gate, deviations=dev)
