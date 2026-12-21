"""research_V0.11 batch B6, fix round 1 (adversarial verification of the registered B6 run: 1 serious and 5 minor findings).

One counted run on real data after the registered run. b6_short.py is NOT edited (its SHA-256 is asserted equal to the registered file's,
034168ff77606b8f...); lib.py, lib_stats.py and lib_engine.py are not edited. Everything below was fixed before this script's real run (2.13): the
pipeline was first run on synthetic engine paths with a throw-away register (`dev`). Choices of this round (repeated in RESULTS_B6.md):

D-B6-13 B6.5 MATCHED CORE (finding 1, serious). The registered "split vs single venue" compared the split (V7ns core, share = 1, range bid on,
  CEX.IO cex0) with B6.1's HL arm (core-only, share = 0, HL spot 0.07% + 1 bp), so it mixed the range-bid on/off effect into a venue
  comparison. PREREG B6.5 names "the single-venue arm of B6.1" as the comparator, and B6.1 defines that arm as core-only (share = 0). The
  comparator is therefore kept exactly as B6.1-HL and the split side is matched to it: f1_split0|F|c = the registered split (SH one UTC
  day late, F USD per move, conversion c, HL short: perp 0.045% + 1 bp, HL lot rules, HL funding, basis, collateral reserved; CEX.IO cex0
  core with CEX.IO's minimum rule) with share = 0; f1_ref0 = the S1-venue reference with share = 0 (no delay, no cost); f1_park_core0 =
  core-only V7ns at CEX.IO on half the capital (parking's core half, the perp half b65_park_perp holds no core either way). The other
  reading the verifier offered (B6.1-HL's settings with share = 1) is not run: it would change B6.1's arm, and the range bid's trips exist
  in lib only at CEX.IO cost levels (cex0, cex10, cex25), so an HL-fee core with the range bid on has no consistent trip input.
  Benchmarks of the matched comparison: "vs V7ns" = core-only V7ns at CEX.IO cex0 (B6.1's benchmark, core0); "vs single venue" = B6.1-HL.
  So ref0 - single isolates the core venue (CEX.IO 0% + 2 bp and its minimum vs HL 0.07% + 1 bp and 10 USD), and split0 - ref0 the
  split's own friction (delay, transfers, conversion). Grid and break-even as D-B6-9 (85, 250, 1,000 USD in every window; 500, 2,000,
  5,000 USD in S1 and S2; log-size interpolation). The registered share = 1 split vs V7ns (share = 1) is matched and is kept; the
  registered "vs single venue" column and its break-even sizes are kept only as superseded, with the decomposition
  registered = (split - ref) [own friction, share 1] + (ref - ref0) [range bid on with the short] + (ref0 - single) [core venue].
  Trials (2.9, 2.14): one counted variant `B6.5-split-fix1` (family deterministic, note 'fix round 1') for the matched runs, one
  infrastructure key for the reproduction runs (V7ns, the share = 1 reference and the 1 USD / 0% split, every B6.5 cell; compared leaf by
  leaf with B6.json, expected identical) and for the StepM recomputation (D-B6-16), and one vault_open (B6.5's S3 rows are recomputed).
D-B6-14 B6.3 DECISION (finding 2). PREREG's rule has an explicit otherwise branch: "Loss <= 25% of the gain with next-open re-entry -> robust;
  otherwise venues with ADL are marked ADL-exposed". With S1's (2020-21) arithmetic short-leg gain negative, D-B6-6's fallback recorded
  "not decidable"; but the rule is decidable as written (the S1 next-open loss is positive, so it is not <= 0.25 x a negative gain) and it
  takes the otherwise branch. The PREREG text governs, so B6.3 is recorded "ADL-exposed" (register status failed under its registered key,
  no rerun: every number is the registered one). Every other reading is printed beside it (S2, S3, both 2018-19 stresses, S1 + S2 pooled;
  each share lost against 0.25); the decision does not depend on the reading. D-B6-6's fallback still governs B6.5-delay (D-B6-15).
D-B6-15 B6.5-DELAY (finding 3). Its rule ("keeps >= 80% of the gain and the worst episode no worse by more than 2 points -> delay tolerable")
  has no otherwise branch, and with a negative S1 gain its readings disagree: (a) literal multiplicative g_delay >= 0.8 x g_ref: no;
  (b) the kept ratio g_delay / g_ref >= 0.8 (two negatives): yes; (c) B6.2's convention (D-B6-5) g_delay >= g_ref - 0.2 |g_ref|: yes.
  Both D-B6-5 and D-B6-6 were fixed before the registered run; the registered "not decidable on S1" stands and the three readings are
  printed beside it (no verdict change).
D-B6-16 STEPM WITH CONSTANT MEMBERS (finding 4). lib_stats.stepm divides by the bootstrap SE; a member whose d_t is identically 0 (B6.2-Q in
  S2: its gate never acted) gets t = 0/0 = NaN, its Z column is all NaN, nanmax skips it, pk = 0 and the step-down copies the running
  maximum (0.0938) into its adjusted p. The correct reading is "undefined" (p = 1: a member that equals its benchmark is never rejected).
  The registered StepM is recomputed from out/B6/b6_daily_85usd.csv (85 USD, S1 and S2, the registered seed and 5,000 draws) to check the
  reproduction, then once more with the constant members left out of the step-down and given p = 1 (the same calendar-block resampling:
  the block is the registered one, passed explicitly). lib_stats is not edited; the edge case is reported to the batch-L owner. SPA is
  not affected (its omega of a constant member is set to infinity, so the member contributes 0); its p is recomputed as a check.
D-B6-17 FINDINGS 5 AND 6. The operator's one read-only `git status` (finding 5) is already disclosed; nothing else changes. The root cause of
  findings 2 and 3 (finding 6: PREREG's B6-shared line defines "S1's gain" as the 2020-21 gain, while the source notes mean the gap
  study's S1 scenario, the short at a perp venue in-sample 2018-2025) is recorded for the owner / architect; PREREG.md is not edited, and
  no rule is re-decided on another span.

Output: out/B6/B6_fix1.json (every fix-round number and check), out/B6/b6_fix1_daily_85usd.csv (daily account value of the matched runs
at 85 USD), out/B6/run_log_fix1.txt; out/B6/B6.json gains a 'fix_round_1' key (summary; the registered content is kept). Usage:
python3 b6_fix1.py dev (synthetic engine paths, throw-away register) | run (once, real data).
"""
import os, sys, json, time, hashlib
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_stats as LS, lib_engine as LE
import b6_short as B6

T = lib.T
OUTD = B6.OUTD
REGISTERED_SHA = '034168ff77606b8f9cef55785bcedd28c98a60a9303be7b2f9355fe8eafbd964'     # b6_short.py of the registered run (B6.json code_sha256)
CSV85 = os.path.join(OUTD, 'b6_daily_85usd.csv')
WMAIN = B6.WMAIN; CAPS = B6.CAPS; SPLIT_F = B6.SPLIT_F; SPLIT_C = B6.SPLIT_C
SZ = {w: CAPS + ((500., 2000., 5000.) if w in ('S1', 'S2') else ()) for w in WMAIN}
FIX1_NOTE = ('fix round 1 (verifier finding 1, serious): B6.5 split vs single venue rerun with a matched core (share = 0, as B6.1-HL): '
             'split, reference and parking core-only; counted variant (2.9, 2.14)')
FIX1_NAME = 'B6.5-split-fix1 instruments_venues-H12V: batch B6 (the short leg at real venues), fix round 1 (matched core, share 0)'
INFRA_NAME = 'batch B6 fix round 1: reproduction of registered B6.5 runs and the F-SHORT StepM recomputation (not a hypothesis test)'

def log(*a): B6.log('[fix1]', *a)

def code_files():
    return B6.code_files() + [os.path.join(HERE, 'b6_fix1.py')]

# ===================================================================================================================== designs (D-B6-13)
_design_reg = B6.design
_run_capital_reg = B6.run_capital

def design_f1(name, wmode, cap, gapmode=False):
    """the registered designs, plus the matched-core (share = 0) split, reference and parking core half"""
    if name == 'f1_ref0':
        d = _design_reg('ref', wmode, cap); d['kw'] = dict(d['kw'], share=0.); return d
    if name.startswith('f1_split0|'):
        _, F, c = name.split('|'); d = _design_reg(f'b65_split|{F}|{c}', wmode, cap); d['kw'] = dict(d['kw'], share=0.); return d
    if name == 'f1_park_core0':
        return _design_reg('core0', wmode, cap)
    return _design_reg(name, wmode, cap, gapmode=gapmode)

def run_capital_f1(name, cap):
    return cap / 2. if name.startswith(('b65_park', 'f1_park')) else cap

B6.design = design_f1            # module attribute only (the file is unchanged): B6._worker_run and B6.Synthetic resolve names through it
B6.run_capital = run_capital_f1

def check_designs():
    """the matched reference and B6.1-HL must differ only in the core venue (exchange cost level and minimum rule)"""
    out = {}
    for cap in (85., 1000.):
        a = design_f1('f1_ref0', 'real', cap); b = design_f1('b61_hl', 'real', cap)
        same_short = bool(np.array_equal(a['X'], b['X']) and a['kw'] == b['kw'] and a['fund'] == b['fund'] and a['basis'] == b['basis'])
        s = design_f1('f1_split0|1.0|0.001', 'real', cap)
        sx = s['X'].copy(); sx[B6.TFEE] = 0.; sx[LE.CONV] = 0.
        out[int(cap)] = dict(short_and_share_equal=same_short, ref0_core=(a['ex'], a['O']), single_core=(b['ex'], b['O']),
                             split0_equals_ref0_but_delay_fee_conv=bool(np.array_equal(sx, a['X']) and s['kw'] == a['kw'] and s.get('Osh') == 'delay' and s['fund'] == a['fund']))
        if not (out[int(cap)]['short_and_share_equal'] and out[int(cap)]['split0_equals_ref0_but_delay_fee_conv']): raise RuntimeError(f'design check failed: {out}')
    return out

# ===================================================================================================================== tasks
def tasks_fix(Kfix, Kinf):
    t = []; seen = set()
    def add(key, name, w, cap):
        if (name, w, cap) in seen: return
        seen.add((name, w, cap)); t.append((key, name, w, cap, False))
    for w in WMAIN:
        for cap in SZ[w]:
            for F in SPLIT_F:
                for c in SPLIT_C: add(Kfix, f'f1_split0|{F}|{c}', w, cap)
            add(Kfix, 'f1_ref0', w, cap); add(Kfix, 'b61_hl', w, cap); add(Kfix, 'b65_park_perp', w, cap)
            if w != 'stress10':                                   # no short: the funding stress is irrelevant (stress10 reads stress0, as registered)
                add(Kfix, 'core0', w, cap); add(Kfix, 'f1_park_core0', w, cap); add(Kinf, 'v7ns|c1', w, cap)
            add(Kinf, 'ref', w, cap); add(Kinf, 'b65_split|1.0|0.0', w, cap)
    return t

# ===================================================================================================================== B6.5 matched comparison
def g_(a, b): return float(B6.gain_pts(a, b))

def compute_b65(R, J):
    out = dict(base={}, matched={}, parking0={}, breakeven0={}, decomposition={}, reproduction={})
    for w in WMAIN:
        wv = 'stress0' if w == 'stress10' else w
        for cap in SZ[w]:
            k = f'{w}|{int(cap)}'
            cv = R[('v7ns|c1', wv, cap, False)]; c0 = R[('core0', wv, cap, False)]; cref = R[('ref', w, cap, False)]
            cref0 = R[('f1_ref0', w, cap, False)]; csv = R[('b61_hl', w, cap, False)]
            out['base'][k] = dict(ref0_vs_core0=g_(cref0, c0), single_vs_core0=g_(csv, c0), ref0_vs_single=g_(cref0, csv), ref_vs_v7ns=g_(cref, cv),
                                  v7ns_vs_core0=g_(cv, c0), ref_vs_ref0=g_(cref, cref0), ref_vs_single=g_(cref, csv),
                                  ref0_worst_episode=B6.worst_episode(cref0)[0], ref0_episodes=B6.worst_episode(cref0)[1])
            for F in SPLIT_F:
                for c in SPLIT_C:
                    cs0 = R[(f'f1_split0|{F}|{c}', w, cap, False)]; we, ne = B6.worst_episode(cs0)
                    out['matched'][f'{F}|{c}|{k}'] = dict(d_vs_core0=g_(cs0, c0), d_vs_single=g_(cs0, csv), d_vs_ref0=g_(cs0, cref0),
                                                          transfer_conv_usd=float(-B6.c_tf(cs0)), episodes=ne, worst_episode=we)
                    reg = (J or {}).get('B65', {}).get('split', {}).get(f'{F}|{c}|{k}')
                    if reg:
                        parts = dict(own_friction_share1=reg['d_vs_ref'], rangebid_with_short=out['base'][k]['ref_vs_ref0'], core_venue=out['base'][k]['ref0_vs_single'])
                        out['decomposition'][f'{F}|{c}|{k}'] = dict(registered_vs_single=reg['d_vs_single'], **parts, residual=reg['d_vs_single'] - sum(parts.values()))
            pc0 = R[('f1_park_core0', wv, cap, False)]; pp = R[('b65_park_perp', w, cap, False)]
            for F in SPLIT_F:
                for c in SPLIT_C:
                    sc = max(cap / 2 - F - c * cap / 2, 0.) / (cap / 2)          # the registered parking formula (one initial move)
                    cc = dict(value=pc0['value'] + pp['value'] * sc)
                    out['parking0'][f'{F}|{c}|{k}'] = dict(d_vs_core0=g_(cc, c0), d_vs_single=g_(cc, csv),
                                                           d_vs_split0=g_(cc, R[(f'f1_split0|{F}|{c}', w, cap, False)]))
            # reproduction of the registered B6.5 leaves at F = 1 USD, c = 0
            cs = R[('b65_split|1.0|0.0', w, cap, False)]
            rec = dict(d_vs_v7ns=g_(cs, cv), d_vs_single=g_(cs, csv), d_vs_ref=g_(cs, cref), ref_gain=g_(cref, cv), single_vs_v7ns=g_(csv, cv),
                       conversion_and_transfer_usd=float(-B6.c_tf(cs)), episodes=B6.worst_episode(cs)[1])
            reg = (J or {}).get('B65', {}).get('split', {}).get(f'1.0|0.0|{k}')
            out['reproduction'][k] = dict(recomputed=rec, max_abs_diff=(max(abs(float(rec[x]) - float(reg[x])) for x in rec) if reg else None))
    for w in ('S1', 'S2'):
        sz = sorted(SZ[w])
        for F in SPLIT_F:
            for c in SPLIT_C:
                m = [out['matched'][f'{F}|{c}|{w}|{int(s)}'] for s in sz]
                out['breakeven0'][f'{F}|{c}|{w}'] = dict(vs_single=B6.breakeven(sz, [x['d_vs_single'] for x in m]), vs_core0=B6.breakeven(sz, [x['d_vs_core0'] for x in m]),
                                                        grid={int(s): dict(vs_single=x['d_vs_single'], vs_core0=x['d_vs_core0'], vs_ref0=x['d_vs_ref0']) for s, x in zip(sz, m)})
    rep = [v['max_abs_diff'] for v in out['reproduction'].values() if v['max_abs_diff'] is not None]
    out['reproduction_max_abs_diff'] = float(max(rep)) if rep else None
    dec = [abs(v['residual']) for v in out['decomposition'].values()]
    out['decomposition_max_abs_residual'] = float(max(dec)) if dec else None
    return out

def csv_check(R):
    """the recomputed 85 USD daily values of v7ns|c1, core0, ref and b61_hl against the registered out/B6/b6_daily_85usd.csv (10 significant digits)"""
    if not os.path.exists(CSV85): return dict(note='no registered csv')
    C = pd.read_csv(CSV85, index_col=0, parse_dates=True); out = {}
    for nm in ('v7ns|c1', 'core0', 'ref', 'b61_hl'):
        for w in WMAIN:
            key = (nm, w, 85., False)
            if key not in R: continue
            col = f'{nm}|{w}|85|value'
            if col not in C.columns: continue
            a = R[key]['value']; b = C[col].dropna(); j = pd.concat([a.rename('a'), b.rename('b')], axis=1).dropna()
            out[f'{nm}|{w}'] = dict(days=int(len(j)), days_registered=int(len(b)), max_rel=float((j.a / j.b - 1).abs().max()) if len(j) else None)
    vals = [v['max_rel'] for v in out.values() if v['max_rel'] is not None]
    return dict(cells=out, max_rel=float(max(vals)) if vals else None, days_equal=all(v['days'] == v['days_registered'] for v in out.values()))

def save_daily(R):
    rows = []
    for (nm, w, cap, gap), c in R.items():
        if cap == 85. and nm.startswith(('f1_', 'b65_park_perp')):
            rows.append(c['value'].rename(f'{nm}|{w}|85|value'))
    if rows: pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b6_fix1_daily_85usd.csv'), float_format='%.10g')

# ===================================================================================================================== B6.3 and B6.5-delay readings (D-B6-14, D-B6-15)
def b63_readings(J):
    W = J['B63']['windows']; rd = {}
    for w in ('S1', 'S2', 'S3', 'stress0', 'stress10'):
        x = W[w]; g = float(x['gain_arith_pct']); L = float(x['next_open']['loss_pct'])
        rd[w] = dict(gain_pct=g, gain_pts_yr=float(x['gain_arith_pts_yr']), loss_pct=L, loss_pts_yr=float(x['next_open']['loss_pts_yr']),
                     share_lost=(L / g if g != 0 else None), robust=bool(L <= .25 * g))
    p = J['B63']['S1+S2']['next_open']; gp = float(W['S1']['gain_arith_pct'] + W['S2']['gain_arith_pct']); Lp = -float(p['adl_minus_hold_pct'])
    rd['S1+S2'] = dict(gain_pct=gp, loss_pct=Lp, share_lost=(Lp / gp if gp != 0 else None), robust=bool(Lp <= .25 * gp))
    s1 = rd['S1']
    dec = dict(rule='Loss <= 25% of the gain with next-open re-entry -> robust; otherwise ADL-exposed (PREREG B6.3)',
               s1_loss_pts_yr=s1['loss_pts_yr'], s1_gain_pts_yr=s1['gain_pts_yr'], s1_quarter_gain_pts_yr=.25 * s1['gain_pts_yr'],
               robust=s1['robust'], decision=('the short design is robust to ADL' if s1['robust'] else 'ADL-exposed: venues with ADL are marked "ADL-exposed" in the venue decision table'),
               status=('passed' if s1['robust'] else 'failed'), all_readings_agree=bool(len({v['robust'] for v in rd.values()}) == 1),
               supersedes='not decidable on S1 (no gain to keep) (D-B6-6 fallback; registered decision)')
    return dict(readings=rd, decision=dec)

def delay_readings(J):
    D = J['B65']['delay']; out = {}
    for cap in ('85', '250'):
        x = D[f'S1|{cap}']; g, gr = float(x['gain']), float(x['gain_ref']); wk = bool(x['worst_ok'])
        out[cap] = dict(gain=g, gain_ref=gr, worst_episode=x['worst_episode'], worst_episode_ref=x['worst_episode_ref'], worst_ok=wk,
                        a_literal_multiplicative=bool(g >= .8 * gr and wk), b_kept_ratio=bool(gr != 0 and g / gr >= .8 and wk), kept_ratio=(g / gr if gr else None),
                        c_b62_convention=bool(g >= gr - .2 * abs(gr) and wk))
    return out

# ===================================================================================================================== F-SHORT StepM (D-B6-16)
def stepm_fix(key, J, synthetic=False, seed=7):
    out = {}
    if synthetic:
        rng = np.random.default_rng(seed); idx = pd.date_range('2022-01-02', periods=600, freq='D', tz='UTC')
        x = rng.standard_normal((600, 2)) * 1e-4 + 2e-6
        Ds = {'S1': pd.DataFrame({'B6.2-S|c1': x[:, 0], 'B6.2-S|c2': x[:, 1], 'B6.2-Q|c1': x[:, 0] * .5, 'B6.2-Q|c2': x[:, 1] * .5}, index=idx),
              'S2': pd.DataFrame({'B6.2-S|c1': x[:, 0], 'B6.2-S|c2': x[:, 1], 'B6.2-Q|c1': 0., 'B6.2-Q|c2': 0.}, index=idx)}
    else:
        C = pd.read_csv(CSV85, index_col=0, parse_dates=True); Ds = {}
        for w in ('S1', 'S2'):
            cols = {}
            for a, A_ in (('s', 'B6.2-S'), ('q', 'B6.2-Q')):
                for cl in ('c1', 'c2'):
                    va = C[f'b62_{a}|{cl}|{w}|85|value'].dropna(); vu = C[f'b62_u|{cl}|{w}|85|value'].dropna()
                    j = pd.concat([va.pct_change().dropna().rename('a'), vu.pct_change().dropna().rename('b')], axis=1).dropna()
                    cols[f'{A_}|{cl}'] = pd.Series(B6.dser(j.a.values, j.b.values), index=j.index)
            Ds[w] = pd.concat(cols, axis=1).sort_index()
    for w, D in Ds.items():
        mv = np.nanmean(D.values, 1); blk = LS.block_of(mv[np.isfinite(mv)], 10)
        sm = LS.stepm(D, B=B6.B_BOOT, seed=B6.SEEDS['B6.2'], mean_block=blk, key=key)
        sp = LS.spa(D.values, B=B6.B_BOOT, seed=B6.SEEDS['B6.2'], mean_block=blk, key=key)
        const = [c for c in D.columns if np.all(np.nan_to_num(D[c].values) == 0.)]
        live = [c for c in D.columns if c not in const]
        fix = {}
        if live:
            sl = LS.stepm(D[live], B=B6.B_BOOT, seed=B6.SEEDS['B6.2'], mean_block=blk, key=key)
            fix.update({n: dict(t=float(t), p_adj=float(p), note=None) for n, t, p in zip(sl['names'], sl['t'], sl['p_adj'])})
        fix.update({n: dict(t=None, p_adj=1., note='n/a (d_t identically 0): t undefined, p = 1') for n in const})
        reg = (J or {}).get('FAM62', {}).get('windows', {}).get(w, {}) if not synthetic else {}
        rs = reg.get('stepm', {}); rspa = reg.get('spa', {})
        recomputed = {n: dict(t=(float(t) if np.isfinite(t) else None), p_adj=float(p)) for n, t, p in zip(sm['names'], sm['t'], sm['p_adj'])}
        rep = dict(block=blk, block_registered=rspa.get('block'), spa_p=sp['p'], spa_p_registered=rspa.get('p'),
                   t_max_abs_diff=max([abs(recomputed[n]['t'] - rs[n]['t']) for n in recomputed if rs.get(n) and rs[n].get('t') is not None and recomputed[n]['t'] is not None] or [0.]),
                   p_equal=all(abs(recomputed[n]['p_adj'] - rs[n]['p_adj']) < 1e-12 for n in recomputed if rs.get(n)) if rs else None)
        out[w] = dict(days=int(D.shape[0]), constant_members=const, recomputed_as_registered=recomputed, corrected=fix, reproduction=rep,
                      spa=dict(p=sp['p'], p_lower=sp['p_lower'], p_upper=sp['p_upper'], T=sp['T']))
    return out

# ===================================================================================================================== compute, register, save
def compute(P, R_or_none, Kfix, Kinf, J, synthetic=False):
    res = dict(designs=check_designs())
    tasks = tasks_fix(Kfix, Kinf); log('engine runs', len(tasks)); t0 = time.time()
    R = P.run_all(tasks); log('runs done', round(time.time() - t0), 's')
    res['n_runs'] = len(R)
    res['B65'] = compute_b65(R, J); log('B6.5 matched done; reproduction max |diff|', res['B65']['reproduction_max_abs_diff'], 'decomposition residual', res['B65']['decomposition_max_abs_residual'])
    res['csv_check'] = csv_check(R) if not synthetic else dict(note='synthetic')
    res['B63'] = b63_readings(J); res['delay'] = delay_readings(J)
    res['stepm'] = stepm_fix(Kinf, J, synthetic=synthetic); log('StepM recomputed')
    res['_R'] = R
    return res

def register_fix(REG):
    Kfix = REG.register('deterministic', FIX1_NAME, dict(B6.arm_config('B6.5-split', 'B6.5'), fix_round=1, design='matched core share 0 (D-B6-13)'),
                        ('2018-01-01', '2026-12-08'), code_files(), kind='variant', note=FIX1_NOTE)
    Kinf = REG.register('infrastructure', INFRA_NAME, dict(batch='B6', stage='fix1-infra'), ('2018-01-01', '2026-12-08'), code_files(), kind='research',
                        note='infrastructure of batch B6 fix round 1 (D-L7 convention): reproduction runs and the StepM recomputation')
    return Kfix, Kinf

def tidy(x): return B6.tidy(x)

def main():
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); B6.LOGF = os.path.join(OUTD, 'run_log_fix1.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); log('fix round 1 start; PREREG', prereg[:16])
    have = lib.sha256_file(os.path.join(HERE, 'b6_short.py'))
    if have != REGISTERED_SHA: raise SystemExit(f'b6_short.py differs from the registered file: {have}')
    J = json.load(open(os.path.join(OUTD, 'B6.json')))
    if J.get('code_sha256', {}).get('b6_short.py') != REGISTERED_SHA: raise SystemExit('B6.json does not name the registered b6_short.py')
    REG = lib.register()
    if any(r.get('name', '') == FIX1_NAME for r in REG.T.rows()): raise SystemExit('fix round 1 already registered: a rerun must be registered as a counted variant')
    B6.fetch()                                                       # cached CSVs exist: no download
    Kfix, Kinf = register_fix(REG); log('registered fix-round trial', Kfix[:16], 'infra', Kinf[:16])
    B6.build_series(Kinf); log('series built; switch date', B6.G['switch_date'])
    P = B6.Real()
    res = compute(P, None, Kfix, Kinf, J)
    REG.vault_open('B6 fix1')
    K = J['keys']
    REG.update(Kfix, 'ran', note='output only: matched-core (share 0) split vs single venue and its break-even sizes go to the venue decision table (fix round 1)')
    d = res['B63']['decision']
    REG.update(K['B6.3'], d['status'], note=('fix round 1 (verifier finding 2): ' + d['decision'] + '; PREREG rule applied as written (otherwise branch): S1 next-open loss '
                                            f"{d['s1_loss_pts_yr']:.2f} pts/yr is not <= 0.25 x the S1 gain {d['s1_gain_pts_yr']:.2f} pts/yr; every other reading agrees: {d['all_readings_agree']}"))
    res['trial_status'] = {'B6.5-split-fix1': dict(status='ran', key=Kfix), 'fix1-infra': dict(status='registered', key=Kinf), 'B6.3': dict(status=d['status'], key=K['B6.3'], note='status line added in fix round 1'),
                           'vault_open': 'vault_open|research_V0.11|B6 fix1'}
    res['keys'] = dict(fix=Kfix, infra=Kinf); res['prereg_sha256'] = prereg; res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    res['utc'] = dict(end=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), start=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0)))
    save_daily(res['_R'])
    out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
    with open(os.path.join(OUTD, 'B6_fix1.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    # summary into B6.json (registered content kept)
    J['fix_round_1'] = dict(file='out/B6/B6_fix1.json', code_sha256=out['code_sha256'].get('b6_fix1.py'), keys=out['keys'], trial_status=out['trial_status'],
                            b63_decision=out['B63']['decision'], b65_breakeven_matched=out['B65']['breakeven0'],
                            reproduction_max_abs_diff=out['B65']['reproduction_max_abs_diff'], csv_check_max_rel=out['csv_check'].get('max_rel'),
                            stepm_corrected={w: out['stepm'][w]['corrected'] for w in out['stepm']}, utc=out['utc'])
    with open(os.path.join(OUTD, 'B6.json'), 'w') as f: json.dump(J, f, indent=1, default=str)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development on synthetic engine paths with a throw-away register (2.13); prints only synthetic numbers and shapes"""
    B6.LOGF = None
    J = json.load(open(os.path.join(OUTD, 'B6.json')))
    with lib.temp_register() as REG:
        Kfix, Kinf = register_fix(REG); B6.build_series(Kinf, synthetic=True)
        P = B6.Synthetic(seed)
        res = compute(P, None, Kfix, Kinf, J, synthetic=True)
        out = tidy({k: v for k, v in res.items() if not k.startswith('_')}); json.dumps(out, default=str)
    return res, out

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        r, o = dev()
        print(json.dumps(dict(n_runs=o['n_runs'], designs=o['designs'], n_matched=len(o['B65']['matched']), n_parking0=len(o['B65']['parking0']),
                              breakeven_keys=list(o['B65']['breakeven0'])[:3], b63=o['B63']['decision'], stepm=o['stepm']), indent=1, default=str)[:4000])
    else: print('usage: b6_fix1.py dev | run')
