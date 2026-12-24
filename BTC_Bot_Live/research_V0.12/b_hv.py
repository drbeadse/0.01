"""research_V0.12 batch HV: the harvest sleeve and its R3 gate (PREREG.md section 7, MV1 of section 6; HV-A, HV-B and HV-a of section 16; 2.3, 2.5-2.9, 2.13).

HV1, HV2-buy, HV2-soft and MV1 are ESTIMATES THAT DECIDE NOTHING. L2's power gate (out/power.csv) gives each of them less than 0.5 power at 2 points a year at
the sleeve, so none is run as a test: each is printed once, with its mean and its 90% interval, and creates no pass, no fail, no proposal and
no forward record. The registered rules are written out below them (b_hv_core.py) and run only for an arm that the power gate lets in, which
happens in the dry worlds that say so and nowhere else.

  HV1        the ladder without the R3 gate less its daily exposure-matched twin (B4.2-off with another benchmark; seen)
  HV2-buy    a ladder that buys whatever the reconstructed R3 gate says, less one that stops buying while the gate is closed, net of exposure
  HV2-soft   the same for a quarter lot while the gate is closed. Left out when its lot is at least 90% of the full one on more than half of the days
  MV1        a target floor of 0.5% against 0.3% at the 0% fee; only when MV0's gate is open (it is closed: MV0 archived its keys)

Every other key is a counted reading or readout. Ladders run from 2014-01-01 and are scored on 2018-01-01..2025-12-08. S3 can only take a pass away (2.3), so step 's3'
opens the vault only when the power gate lets an arm in, and then for the primary series of such arms alone. With estimates only, as in the real run, S3 is NOT read:
no vault_open line, no bar after 2025-12-08 in any step. Zero-skill means, factors kappa and critical values come from L2.C's files (HV_provenance.csv names file,
reading, cell and side of each), never from this run.

gate.json, read by FW and DX: passed (the batch is complete), decides (false for estimates), outcomes {arm: outcome}, proposals (empty).

  python3 -B b_hv.py                           the real run (needs out/run_ok_HV.json, a complete TF0 and a complete MV0)
  python3 -B b_hv.py --dry W0 --to DIR         the real length on a synthetic path"""
import sys; sys.dont_write_bytecode = True
import json, os, pickle

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np, pandas as pd
import lib, lib_engine as E, lib_stats as LS
import l2_c1_harvest as H1, l2_c2_harvest as C2
import b_hv_core as C, b_hv_out as OUT, b_mv0
import v12_worlds as VW

STOP = 'not run: data defect'; PT = C.PT; FEE25 = C.FEE25
FILLN = dict(p05='0.05%', p10='0.10%', p15='0.15%', bp1='1bp', same_bar='0.05%'); ARM2 = {'HV2-buy': ('open', 'hv2_buy'), 'HV2-soft': ('soft', 'hv2_soft')}
S12 = ('2018-01-01', '2025-12-08'); FULLW = ('2018-01-01', '2026-12-08'); ACCOUNT = 1000.; SEEN = dict(retest_of='B4.2-off', seen=True)


# ------------------------------------------------------------------ the arms (2.9: HV1 18, HV2 29, MV1 5) and the ladders behind them
ROWS = {}                                                          # arm id -> what is scored: (kind, ladder, comparator, match, first day, zero-skill key or None)
def arms(ctx):
    ROWS.clear(); out = []; pw = powers(ctx); wide = lambda a: FULLW if pw[a]['tested'] else S12            # the data window is a part of the key: that of an arm that is not tested ends before S3
    base = dict(account=1000, fill='0.05%', fee_pct=0., slippage_bp_a_side=2, floor_pct=.3, start='2018-01-01')
    def add(i, name, block, row=None, kind='variant', note='readout', window=S12, **c): out.append(R.Arm(i, 'F-SLEEVE', name, block, dict(base, entry=block, **c) if kind == 'test' else dict(base, entry=block, of=i.split(' ')[0], **c), window, kind=kind, note=note, **(SEEN if block == 'HV1' else dict(seen=False)))); ROWS[i] = row
    add('HV1', 'HV1 harvest ladder without the R3 gate against its daily exposure-matched twin', 'HV1', ('hv1', 'open', None, 'day', C.A, 'hv1|p05|1000|day'), 'test', 'also venue_decision_integrated-H5; new: the benchmark, the endpoint, the account size and the window', wide('HV1'), side='drag')
    n = "; HV1's re-test of B4.2-off"
    for f in C.FILL4:
        for y, d in ((2018, C.A), (2020, C.Y20)):
            if (f, y) != ('p05', 2018): add(f'HV1 fill {FILLN[f]} from {y}', f'HV1 specification curve: trade-through {FILLN[f]}, from {y}', 'HV1', ('hv1', 'open' + ('' if f == 'p05' else ' ' + f), None, 'day', d, f'hv1|{f}|1000|day'), note='reading' + n, fill=FILLN[f], start=f'{y}-01-01')
    add('HV1 time-weighted', "HV1 with the day's time-weighted mean exposure in place of the previous close's", 'HV1', ('hv1', 'open', None, 'time', C.A, None), note='reading' + n, twin='time-weighted')
    add('HV1 bar twin', 'HV1 against the bar-level exposure-matched twin', 'HV1', ('hv1', 'open', None, 'bar', C.A, 'hv1|p05|1000|bar'), note='reading' + n, twin='bar level')
    add('HV1 gated', "HV1 for the ladder with the reconstructed R3 gate ('gated')", 'HV1', ('hv1', 'gated', None, 'day', C.A, None), note='reading' + n, gate='primary')
    add('HV1 k121', 'HV1 with k, m, widen fixed at 1, 2, 1', 'HV1', ('hv1', 'open fixed', None, 'day', C.A, 'hv1|p05|1000|day'), note='reading' + n, walk='fixed (1, 2, 1)')
    add('HV1 same bar', "HV1 with the frozen same-bar arithmetic (no rest memory)", 'HV1', ('hv1', 'open same_bar', None, 'day', C.A, 'hv1|same_bar|1000|day'), note='reading' + n, rest=False)
    for s in (85, 250): add(f'HV1 {s} USD', f'HV1 at the {s} USD account', 'HV1', ('hv1', f'open {s}', None, 'day', C.A, f'hv1|p05|{s}|day'), note='readout' + n, account=s)
    add('HV1 fee 0.25%', 'HV1 at the 0.25% fee', 'HV1', ('hv1', 'open fee25', None, 'day', C.A, None), note='readout' + n, fee_pct=.25, floor_pct=.8)
    add('HV1 hold', 'HV1 descriptive: the sleeve against holding bitcoin', 'HV1', ('hv1', 'open', None, 'hold', C.A, None), note='readout, descriptive' + n)
    add('HV1 account', 'HV1 descriptive: core and sleeve against V7ns at the same capital, hour 0', 'HV1', None, note='readout, descriptive' + n)
    for a, (lad, k) in ARM2.items():
        v = a[4:]; r = 'related R18x, R18e'
        add(a, f"{a} '{v}' against 'gated' under the reconstructed R3 gate, exposure-matched", 'HV2', ('hv2', lad, 'gated', 'day', C.A, f'{k}|p05|1000|day'), 'test', f'{r}: earlier gates on harvest buys, not re-tests', wide(a), variant=v, gate='rolling 1773 days')
        add(f'{a} raw', f"{a}: raw excess over 'gated', with the exposure component", 'HV2', ('hv2', lad, 'gated', 'raw', C.A, None), note='readout; ' + r, match='raw')
        add(f'{a} expanding', f'{a}: the gate on an expanding record from 2014', 'HV2', ('hv2', lad if lad == 'open' else lad + ' expanding', 'gated expanding', 'day', C.A, f'{k}|p05|1000|day'), note='reading; ' + r, gate='expanding')
        add(f'{a} bar twin', f'{a}: the bar-level match', 'HV2', ('hv2', lad, 'gated', 'bar', C.A, f'{k}|p05|1000|bar'), note='reading; ' + r, match='bar level')
        for f in C.FILL4[1:]: add(f'{a} fill {FILLN[f]}', f'{a} with a trade-through of {FILLN[f]}', 'HV2', ('hv2', f'{lad} {f}', f'gated {f}', 'day', C.A, f'{k}|{f}|1000|day'), note='reading; ' + r, fill=FILLN[f])
        for s in (85, 250): add(f'{a} {s} USD', f'{a} at the {s} USD account', 'HV2', ('hv2', f'{lad} {s}', f'gated {s}', 'day', C.A, f'{k}|p05|{s}|day'), note='readout; ' + r, account=s)
        add(f'{a} episodes', f"{a} descriptive: the closed-gate episodes' P&L", 'HV2', note='readout, descriptive; ' + r)
        for h in ('1d', '1w', '1M', 'lot close'): add(f'{a} skipped {h}', f'{a} descriptive: the skipped buys valued at {h}', 'HV2', note='readout, descriptive; ' + r, horizon=h)
    add('HV2 gate flags', "HV2 descriptive: the reconstructed gate's flags (days closed, lots skipped, longest closed run, 2% branch)", 'HV2', note='readout, descriptive; related R18x, R18e')
    g = ctx.gates['MV0']; mv1 = bool(g.get('mv1_runs'))
    if mv1 != (g.get('mv1_keys_registered_by') == 'HV'): raise R.Refused("MV0's gate.json names another batch for MV1's keys than its own verdict does")
    if mv1:
        for a in b_mv0.mv1_arms(): x = '' if a.id == 'MV1' else ' fee25' if a.id == 'MV1-fee25' else ' ' + {v: k for k, v in FILLN.items()}[a.id.split('-')[-1]]; out.append(a); ROWS[a.id] = ('mv1', 'policy' + x, 'open' + x, 'raw', C.A, None if x == ' fee25' else f"mv1|{x.strip() or 'p05'}|1000|raw")
    if len(out) != (52 if mv1 else 47): raise R.Refused(f'{len(out)} keys, not the {52 if mv1 else 47} of the table of 2.9')
    return out

FILL = {f' {f}': dict(fill=f) for f in C.FILL4[1:]}; SIZE = {' 85': dict(size=85), ' 250': dict(size=250)}; FEE = {' fee25': dict(fee=FEE25)}
def ladders_of(mv1, soft, cost=True):
    """{name: arguments}: 'open' buys whatever R3 says and is HV1's sleeve and HV2's 'buy'. cost: HV2's cost rule at the 0.25% fee is applied, i.e. an HV2 arm is
    tested; without it no HV2 series is made at that fee (2.9 has no key for one)"""
    x = {'open' + k: v for k, v in ({'': {}, **FILL, ' same_bar': dict(fill='same_bar'), **SIZE, **FEE, ' fixed': dict(fixed=True)}).items()}
    for v in ('gated', 'soft')[:2 if soft else 1]: x.update({v + k: dict(a, gate=(v, 'primary')) for k, a in {'': {}, **FILL, **SIZE, **(FEE if cost else {})}.items()}); x[v + ' expanding'] = dict(gate=(v, 'expanding'))
    if mv1: x.update({'policy' + k: dict(a, floor=b_mv0.POLICY) for k, a in {'': {}, **FILL, **FEE}.items()})
    return x

def key_of(ctx, name): return ctx.keys['HV1' if name.startswith('open') else 'MV1' if name.startswith('policy') else 'HV2-soft' if name.startswith('soft') else 'HV2-buy']
def opened(ctx): return 'MV1' in ctx.keys

def gate_off(ctx):
    """the arms that a dry world lets through the power gate, so that the registered rules run; a real run has no world and gets none"""
    w = WORLDS.get(ctx.dry) if ctx.dry else None; return getattr(w.build, 'gate_off', ()) if w else ()

def powers(ctx):
    """what L2's power gate said of the arms (out/power.csv), and in a dry world the arms that the world lets in"""
    p = pd.read_csv(ctx.pinned('power.csv'), low_memory=False); p = p[(p.kind == 'arm') & p.arm.isin(('HV1', *ARM2, 'MV1'))]; o = {}
    for _, x in p.iterrows(): v = pd.to_numeric(x.power_at_delta_star, errors='coerce'); o[x.arm] = dict(tested=bool(v >= .5) and not str(x.label).startswith('estimate'), power=None if v != v else float(v), label=x.label, reason=x.reason, mde80=x.mde80, seen_bar=x.seen_bar, t_dsr_at_the_floor=x.t_dsr_at_the_1_over_n_floor)
    for a in gate_off(ctx): o[a].update(tested=True, label='test (dry world with the power gate off)')
    return o

def tested(ctx):
    """the arms of this run that the power gate lets in: the only ones with a rule, a cost rule and a use for S3"""
    pw = powers(ctx); return [a for a in OUT.PRIMARY if a in ctx.keys and pw[a]['tested'] and not (a == 'HV2-soft' and merged(ctx.r))]


# ------------------------------------------------------------------ the steps
_KEEP = {}
def bars(ctx, hi):
    """the per-bar inputs up to 2025-12-08, kept for the next step of the same process"""
    if _KEEP.get('k') != (ctx.dry, ctx.folder): _KEEP.update(k=(ctx.dry, ctx.folder), B=C.Bars(C.engine_input(), hi))
    return _KEEP['B']

def inputs(ctx):
    """the frozen rule's yearly and quarterly choices, the reference ladder and the gate's state per day, and the merge rule from price levels; nothing of S3"""
    if ctx.gates['TF0'].get('stale_minutes_excluded_from', C.STALE_MIN) != C.STALE_MIN: raise RuntimeError('TF0 excludes stale quotes from another age on than this batch')
    I = C.engine_input(); bad, n = C.bars_differ(I['b5'])
    if bad: raise RuntimeError(f'{bad} of {n} bars differ from the 5-minute bars of the store')
    hi = C.harvest_inputs(I, (0., FEE25)); _KEEP.clear(); B = C.Bars(I, hi); _KEEP.update(k=(ctx.dry, ctx.folder), B=B); g, ref = C.gates(B, ctx.keys['HV2 gate flags'])
    c = B.close.shift(1); c = c[C.scored(c.index)].to_numpy(float); q = H1.price_lots(1000, np.maximum(10., .00026 * c))[1]
    return dict(hi=hi, gates=g, ref=ref, last_day=str(B.days[-1].date()), last_bar=str(B.idx[-1]), soft90=float((q >= .9).mean()), bars=n, measured_half_spread=float(B.measured[B.idx >= C.T(C.CEX0)].mean()))

def merged(r): return r['inputs']['soft90'] > .5

def share(B, r, gate): return None if gate is None else B.of_day(r['gates'][gate[1]][gate[0]])

def ladders(ctx):
    r = ctx.r['inputs']; B = bars(ctx, r['hi']); T, ep, sk = {}, {}, {}
    for name, a in ladders_of(opened(ctx), not merged(ctx.r), any(a in ARM2 for a in tested(ctx))).items():
        a = dict(a); x = C.ladder(B, key_of(ctx, name), share=share(B, r, a.pop('gate', None)), **a); T[name] = C.table(B, x, a.get('size', 1000) / 2.)
        if name in ('open', 'soft'): sk[name] = C.skipped(B, x, r['gates']['primary'])
    for v in ('open', 'soft'):
        if v in T: ep[v] = C.episodes(r['gates']['primary'], T[v], T['gated'])
    return dict(T=T, episodes=ep, skipped=sk)

def account(ctx):
    """descriptive: V7ns at 500 USD and the sleeve at 500 USD, no rebalancing, against V7ns at 1,000 USD (out/B4's construction), at the 0% fee and 2 bp a side, both cores with the
    exchange's real minimum order (2.6: the harvest arms at 1,000 USD too), each window from its first day; beside it every part capped at its size on every 1 January (2.5)"""
    k = ctx.keys['HV1 account']; s = ctx.r['ladders']['T']['open'].r; out = []; diff = []
    for w, (a, z) in (('S1i', C.WINDOWS['S1i']), ('S2', C.WINDOWS['S2'])):
        for cap in (None, 'year'):
            run = lambda c: E.bench_run('V7ns', c, 'cex0', start=str(a.date()), end=str(z.date()), resets=cap, min_rule='cexmin', key=k, save=False)
            core, whole = run(ACCOUNT / 2), run(ACCOUNT); rc, rw = (E.bench_returns(x).loc[a:z] for x in (core, whole)); r = s.loc[a:z]
            if not (rc.index.equals(r.index) and rw.index.equals(r.index)) or not np.isfinite(rc.to_numpy()).all(): raise RuntimeError('the core and the sleeve are not on the same days')
            v, basis = ACCOUNT / 2, []; reset = set(E.reset_dates(a, z, cap))
            for d, x in r.items(): v = min(v, ACCOUNT / 2) if d in reset else v; basis.append(v); v *= 1 + x
            b = (core['days'].value.shift(1) - core['set_aside'].reindex(core['days'].index).fillna(0.)).reindex(r.index).to_numpy(); q = np.array(basis); both = (b * rc.to_numpy() + q * r.to_numpy()) / (b + q); y = both - rw.to_numpy()
            for p, x in (('V7ns 500 + sleeve 500', both), ('V7ns 1000', rw.to_numpy()), ('the sleeve alone', r.to_numpy()), ('hold', ctx.r['ladders']['T']['open'].r_btc.loc[a:z].to_numpy())): out.append(dict(window=w, capital='from the first day of the window' if cap is None else 'capped at its size every 1 January', path=p, days=len(x), **C.risk(x)))
            out[-4]['less_V7ns_points_a_year'] = float(y.mean()) * PT
            if cap is None: diff.append(y)
    f = LS.fixedb_t(np.concatenate(diff), key=k); return dict(rows=out, mean=f['mean'], se=f['se'], t=f['t'], days=sum(map(len, diff)))

SERIES = {'HV1': ('open',), 'HV2-buy': ('open', 'gated'), 'HV2-soft': ('soft', 'gated'), 'MV1': ('policy', 'open')}       # arm -> the ladders of its primary series
def s3(ctx):
    """the primary series of the TESTED arms over S3 (with HV2's cost rule at the 0.25% fee, which is part of its test) and nothing else: the same construction on the bars up to
    2026-12-08. Every value up to 2025-12-08 has to come out as it did without S3, else nothing is returned. S3 can only take a pass away, so without a tested arm
    the step reads nothing and writes no vault line: that is the real run"""
    _KEEP.clear(); live = tested(ctx)
    if not live: print(OUT.NO_S3); return dict(T={}, arms=[])
    r = ctx.r['inputs']; T0 = ctx.r['ladders']['T']; need = list(dict.fromkeys([x for a in live for x in SERIES[a]] + [x + ' fee25' for a in live if a in ARM2 for x in SERIES[a]]))
    with ctx.s3('primary series of ' + ', '.join(live)):
        I = C.engine_input(); hi = C.harvest_inputs(I, (0., FEE25)); B = C.Bars(I, hi); g, ref = C.gates(B, ctx.keys['HV2 gate flags'], r['ref']['budget_usd']); L = ladders_of(opened(ctx), True); T = {}
        for name in need: a = dict(L[name]); T[name] = C.table(B, C.ladder(B, key_of(ctx, name), share=share(B, dict(gates=g), a.pop('gate', None)), **a), a.get('size', 1000) / 2.)
    n = len(r['hi']['vol']); same = [np.array_equal(hi[k][:n], r['hi'][k], equal_nan=k == 'vol') for k in ('vol', 'meta')] + [hi['choices'][f][:len(c)] == c for f, c in r['hi']['choices'].items()]
    same += [g[k][['gated', 'soft']].loc[x.index].equals(x[['gated', 'soft']]) for k, x in r['gates'].items()] + [T[k].loc[T0[k].index].drop(columns='N').equals(T0[k].drop(columns='N')) for k in need]
    if not all(same): raise RuntimeError(f'the bars of S3 change a value before S3 ({same}): a look-ahead')
    return dict(T={k: x[(x.index >= C.S3A) & (x.index <= C.S3Z)] for k, x in T.items()}, arms=live, twenty_lots_fit=ref['twenty_lots_fit'])


# ------------------------------------------------------------------ statistics and verdicts
def tests(ctx):
    read = ctx.r['s3']['arms']; T, T3, G = ctx.r['ladders']['T'], ctx.r['s3']['T'], ctx.r['inputs']['gates']; rm = ctx.gates['TF0'].get('years_removed_intraday') or []; st = {}
    for i, row in ROWS.items():
        if row is None or any(x not in T for x in row[1:3] if x): continue
        k, a, b, how, first, _ = row; y = C.difference(k, T[a], None if b is None else T[b], how); s = None
        if i in read: s = C.difference(k, T3[a], None if b is None else T3[b], how)
        st[i] = C.stat(y, ctx.keys[i], rm, s, first)
        if how == 'raw' and k == 'hv2': z = C.scored(y.index, rm); e = ((T[a].e_prev - T[b].e_prev) * T[a].r_btc)[z]; st[i].update(exposure_mean=float(e.mean()), exposure_sum=float(e.sum()))
        n = {w: float((T[a].N_first.loc[p:q] == 0).mean()) for w, (p, q) in C.WINDOWS.items()}; st[i].update(no_lot=n, dead=next((w for w in ('S1i', 'S2') if n[w] > .5), None))
        if k == 'hv2': g = G['expanding' if 'expanding' in b else 'primary']; c = g.gated == 0; st[i]['closed'] = [int((c & C.scored(c.index, rm)).loc[p:q].sum()) for p, q in (C.WINDOWS['S1i'], C.WINDOWS['S2'])]
    for a, (v, _) in ARM2.items():                                        # the cost rule at the 0.25% fee: a part of a TEST, under the arm's own key; an estimate has no such number
        if a in read: st[a]['fee25'] = C.stat(lib.matched_excess(T[v + ' fee25'], T['gated fee25']), ctx.keys[a], rm, lib.matched_excess(T3[v + ' fee25'], T3['gated fee25']))
    return dict(st=st, verdicts=verdicts(ctx, st))

def centres(ctx, bar):
    with open(ctx.pinned('L2C.json'), encoding='utf-8') as f: return C2.Centres(json.load(f), bar)

def verdicts(ctx, st):
    """{arm: (outcome, why, the parts of the rule)}: the registered rules for the arms that the power gate lets in, 'Estimate only' for the others"""
    pw = powers(ctx); c = centres(ctx, pw['HV1']['seen_bar']); live = [a for a in ('HV1', *ARM2, 'MV1') if a in st]; fam = [a for a in live if pw[a]['tested']]; sp = [a for a in ('HV1', 'MV1') if a in fam]; days = C.DAYS_MIN; p, p25, out = {}, {}, {}
    for a in fam: p[a] = C.p_hv1(st[a], c) if a == 'HV1' else C.p_mv1(st[a], c)[0] if a == 'MV1' else C.p_hv2(st[a], ARM2[a][1], c, st[a]['closed'], days)[1]; p25[a] = C.p_hv2(st[a]['fee25'], ARM2[a][1], c, st[a]['closed'], days)[1] if a in ARM2 else p[a]
    for a in live:
        x = st[a]
        if a in fam: out[a] = C.rule_hv1(x, [st[i]['mean'] - c.mu('hv1', r[5].split('|')[1])[0] for i, r in ROWS.items() if i == 'HV1' or i.startswith('HV1 fill')], c, p, fam, sp, x['dead']) if a == 'HV1' else C.rule_mv1(x, c, p, fam) if a == 'MV1' else C.rule_hv2(a, x, x['fee25'], c, p, p25, fam, x['closed'], days)
        elif x['dead']: out[a] = 'Not applicable', f"no lot can be placed on more than half of the days of {x['dead']}", {}
        elif a in ARM2 and min(x['closed']) == 0: out[a] = 'Not applicable', 'the reconstructed gate never closes in ' + ' or '.join(w for w, n in zip(('S1i', 'S2'), x['closed']) if n == 0), {}
        else: w = C.no_test(x, days if a in ARM2 else 0); out[a] = 'Estimate only', 'no power (L2 power gate)' + (f'; not tested: {w}' if w else ''), {}
    if merged(ctx.r): out['HV2-soft'] = 'Not run', 'identical to buy at this size', {}
    return dict(out=out, family=fam)


# ------------------------------------------------------------------ what is written
def finish(ctx, r): p = powers(ctx); return OUT.write(ctx, r, ROWS, p, centres(ctx, p['HV1']['seen_bar']), merged(r))


# ------------------------------------------------------------------ dry worlds
START = lib._day('2015-12-01')
def engine_files(ctx, folder, M, seed):
    """I.pkl, F.pkl, trips.pkl and the funding file of a world, by the frozen build on the world's own minutes, and an invented on-chain file"""
    g = np.random.default_rng(seed); em = pd.to_datetime(M['em'].astype('int64') * 60, unit='s', utc=True); m = pd.DataFrame(dict(open=M['o'], high=M['h'], low=M['l'], close=M['c'], volume=M['vs'] / 1e8), index=em); V = E.W7.V
    d = pd.date_range('2009-01-03', '2026-05-23', tz='UTC'); n = len(d); c = m.close.resample('1D').last().reindex(d); c = c.fillna(c.dropna().iloc[0] * pd.Series(np.exp(np.cumsum(g.normal(0, .03, n))), index=d)); w = lambda s: np.exp(np.cumsum(g.normal(0, s, n)))
    pd.DataFrame(dict(time=d.strftime('%Y-%m-%d'), PriceUSD=c.to_numpy(), CapMVRVCur=np.exp(.5 * np.sin(np.arange(n) / 200.) + g.normal(0, .02, n)), AdrActCnt=1e5 * w(.02), HashRate=1e6 * w(.02), TxTfrCnt=1e5 * w(.02), FlowInExNtv=1e4 * w(.01), FlowOutExNtv=1e4 * w(.01), SplyCur=2e7)).to_csv(os.path.join(folder, 'frozen', 'cm_btc.csv'), index=False)
    old = V.M.load; V.M.load = lambda a: m
    try: I = V.build(None, None, os.path.join(folder, 'frozen', 'cm_btc.csv'), None, tfs=())
    finally: V.M.load = old
    P = E.W7.Z.Prep(I)
    for k, x in dict(I=I, F=P.F, trips={'cex0': E.W7.Y6.replay(P, 'cex0')}).items():
        with open(os.path.join(folder, 'cache', k + '.pkl'), 'wb') as f: pickle.dump(x, f, protocol=5)
    t = np.arange(lib.epoch_ms('2019-09-10'), lib.epoch_ms('2026-12-01'), 8 * 3600 * 1000); pd.DataFrame(dict(t=t, rate=g.normal(1e-4, 1e-4, len(t)))).to_csv(os.path.join(folder, 'cache', 'funding_binance.csv'), index=False)

def world(minutes, off=()):
    """a store, quotes from 2024-09-30 with stale stretches, and the engine's files, all from one path. off: the arms that the world lets through the power gate"""
    def build(ctx, folder):
        M = minutes(ctx); g = np.random.default_rng(ctx.seed(1, R.W_PW)); q = VW.quotes(M, g, half_bp=1.5, stale=[(700, 40), (50000, 300)]); VW.store(folder, M, dict(cex_bid=q[0], cex_ask=q[1]), derive=False); engine_files(ctx, folder, M, ctx.seed(2, R.W_PW))
    build.gate_off = tuple(off); return build

def planted(*parts, start=30000., peaks=False, thin=0):
    """a path of days with a known shape from 2015-12-01 on. parts: (first day, shape, size of the day's move, drift a day): 'cycle' falls for four days and rises for four, one way all day;
    'dips' falls and comes back three times a day; 'flat' is noise alone. peaks: every 30 days one 5-minute bar without a trade has a high half above the price; no order fills on it,
    but the frozen meta gate learns from the daily highs that every target is reached and stays open, so that the ladder never stops.
    thin: in every second year the volume is divided by this number, so that the cap of element 5 cuts fills and refuses buys"""
    def minutes(ctx):
        nd = VW.DAY1 + 1 - START; g = np.random.default_rng(ctx.seed(0, R.W_PW)); u = np.arange(1, 1441) / 1440.; x = np.empty((nd, 1440)); lev = 0.; at = [(lib._day(p[0]), *p[1:]) for p in parts]
        for d in range(nd):
            _, shape, a, mu = [p for p in at if p[0] <= START + d][-1]; m = g.uniform(.8, 1.2) * a; b = m * (-1 if d % 8 < 4 else 1) if shape == 'cycle' else 0.
            x[d] = lev + (b + mu) * u + (-m * np.sin(3 * np.pi * u) ** 2 if shape == 'dips' else 0.); lev = x[d, -1]
        c = np.round(start * np.exp(x.ravel() + 2e-5 * g.standard_normal(x.size)), 2); o = np.r_[c[0], c[:-1]]; n = len(c); e = 1e-5 * start * np.abs(g.standard_normal((2, n)))
        M = dict(em=START * 1440 + np.arange(n, dtype=np.int64), o=o, h=np.round(np.maximum(o, c) + e[0], 2), l=np.round(np.maximum(np.minimum(o, c) - e[1], .01), 2), c=c, vs=g.integers(1, 60, n) * 10 ** 7, flag=np.zeros(n, np.uint8))
        for d in range(10, nd, 30) if peaks else (): i = d * 1440 + 720; M['vs'][i + 1:i + 6] = 0; M['h'][i + 3] = np.round(1.5 * c[i + 3], 2)
        if thin: k = (M['em'] // 525600) % 2 == 1; M['vs'][k] //= thin
        return M
    return minutes

def pw(**k): return lambda ctx: VW.minutes('PW', VW.words(ctx.seed(0, R.W_PW)), START, VW.DAY1 + 1, **k)
def full(ctx): return VW.minutes('W0', VW.words(ctx.seed(0, R.W_W0)), VW.DAY0, VW.DAY1 + 1, start=30000., tick=1., cut_ends=True)

SHUT = dict(passed=True, mv1_runs=False, share=0., mv1_keys_registered_by='MV0'); OPEN = dict(SHUT, mv1_runs=True, share=.5, mv1_keys_registered_by='HV')
def gates(mv0=SHUT, **k): return dict(TF0=dict(dict(passed=True, stop_reason=None, years_removed_intraday=[], proxy={'5m': dict(validated=True, label='', trade_through_bp=1)}), **k), MV0=mv0)
ALL = ('HV1', *ARM2, 'MV1')
FEW = planted(('2015-12-01', 'cycle', .03, -.001), ('2018-10-01', 'flat', 0., 0.)); STILL = planted(('2015-12-01', 'cycle', .03, -.004), ('2017-10-01', 'flat', 0., 0.))
WORLDS = {
    'W0': R.World(world(full), gates=gates(), about='W0 over the real span of the store: estimates, MV1 closed, S3 not read, as in the real run; the run to measure time, memory and disk'),
    'PW-cycle': R.World(world(planted(('2015-12-01', 'cycle', .03, 0.), peaks=True), ALL), gates=gates(), about='power gate off; days that run one way: the ladder loses to its twin (HV1 drag); the R3 gate never closes'),
    'PW-falls': R.World(world(planted(('2015-12-01', 'cycle', .03, -.001), ('2020-01-01', 'cycle', .03, .0008), ('2022-01-01', 'cycle', .03, -.001), ('2024-01-01', 'cycle', .03, .0008), peaks=True), ALL), gates=gates(), about='power gate off; the same in long falls that fill the ladder and keep the R3 gate closed: every arm fails its rule'),
    'PW-dips': R.World(world(planted(('2015-12-01', 'dips', .03, 0.)), ALL), gates=gates(OPEN), about="power gate off; every fall comes back: the ladder beats its twin, the closed gate costs, the two target floors differ, 'soft' has no day that matters"),
    'PW-small': R.World(world(planted(('2015-12-01', 'dips', .01, 0.), thin=4000)), gates=gates(OPEN), about='the same with falls that reach the buy level on some days only, thin volume in every second year, and the power gate on: four estimates, MV1 opened, S3 not read'),
    'PW-few': R.World(world(FEW), gates=gates(), about='no movement from 2018-10 on: HV2 has fewer than 30 days that matter'),
    'PW-still': R.World(world(STILL), gates=gates(years_removed_intraday=[2020]), about='a fall that fills the ladder, then no movement: HV1 without a test, the gate never closes in S2; TF0 removed a year'),
    'PW-dear': R.World(world(pw(sigma=.03, start=6e7)), gates=gates(), about="a price at which 500 USD hold no lot: HV1 not applicable, 'soft' merged"),
    'TF0-failed': R.World(None, gates=dict(TF0=dict(passed=False, stop_reason=STOP), MV0=SHUT), about='TF0 did not pass: nothing runs')}

BATCH = R.Batch('HV', b=5, script=__file__, arms=arms, steps=[('inputs', inputs), ('ladders', ladders), ('account', account), ('s3', s3), ('tests', tests)], finish=finish, s3=('s3',), needs=('TF0', 'MV0'),
                blocked=lambda ctx: None if ctx.gates['TF0'].get('passed') else STOP, worlds=WORLDS, about='HV: the harvest sleeve and its R3 gate')

if __name__ == '__main__': sys.exit(R.main(BATCH))
