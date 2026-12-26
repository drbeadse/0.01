"""research_V0.11 batch D4, fix round 1 (2.14): the adversarial verifier's findings on RESULTS_D4.md (1 serious, 5 minor).

b_D4.py is imported unchanged (byte-identical to the registered run; its hash is checked below). lib*.py are not edited. Every engine run
here is registered first and counted (2.9); no second vault_open is added (the registered run already counted one for D4, 2.9).
Choices of this fix round (logged after the registered run, 2.14):

D-D4-R1 D4.3 (a) THE 2023-03-11 MARK IS READ AS A REALIZED LOSS (verifier finding 1, serious). D-D4-8 read PREREG D4.3's "plus a -12%
  one-day mark on cash on 2023-03-11" as a valuation that recovers the next day. Under that reading the term cannot change net Delta CAGR,
  which is the entry's only output and its decision metric, although the PREREG lists the mark as a term of that computation ("... minus
  hazard ... plus a -12% one-day mark on cash ... Output: net Delta CAGR"), and the merged hypothesis (instruments_venues-H8) asks for a
  yield "net of an expected counterparty loss and a depeg stress". Arm (b) of the same entry reads the same phrase ("a one-day mark ... on
  the UBTC leg") as a realized loss (D-D4-9), and there the PREREG puts the mark into the decision cell ("at a -5% peg mark"), which only
  a realized reading can make matter. So the two arms read one phrase two ways; D-D4-8 was written separately from D-D4-9 and was not
  checked against it before the run. This fix round reads the arm (a) mark as the text's only operative reading: 12% of the cash held at
  the end of 2023-03-11 (UTC) is lost on that day and stays lost (applied at the day's last engine bar, so that day's value equals the
  registered marked value exactly; nothing changes before it). The PREREG attaches no hazard to arm (a)'s mark (unlike arm (b)'s), so it
  is applied with certainty. Both readings are printed beside each other; the temporary reading's numbers are the registered ones
  (reproduced). Decision as registered: net >= +0.5 point a year at hazard 2% at 85 and at 250 USD; S3 (no 2023-03-11 in it) kill-only.
  The reading is adopted by the batch under 2.14 and is open to confirmation by the coordinator / architect; if the temporary reading is
  kept instead, the registered pass stands, labelled "conditional on the 2023-03-11 mark being temporary", and that label goes into the
  venue-decision-table row with the sensitivity of D-D4-R2.
D-D4-R2 D4.3 (a) VENUE FEE AND TRANSFER SENSITIVITY (verifier finding 5; reported, decides nothing). The registered arm earns OKX lending on
  the cash while the core still trades at CEX.IO's 0% fee (cex0) and pays no transfer (as the PREREG text states). Beside it, in S2 at 85,
  250 and 1,000 USD: the core at a 0.10% spot fee (the engine's cex10 level: the single-venue design at OKX, whose spot fee the source note
  lists as 0.08/0.10% unverified) and a one-time move of the whole account to OKX at the window's first day at B6.5's transfer costs (none;
  1 USD + 0%; 3.6 USD + 0.10%; 7 USD + 0.25%): the run starts with capital x (1 - c) - F (core minimum rule of the nominal size) and the
  first counted return is scaled by that start over the nominal capital, so the one-time cost is charged once. Each cell under both mark
  readings, against V7ns at cex0 with no yield (the live venue). Net = gross - h x 50% x the run's mean cash share.
D-D4-R3 D4.3 (b) RERUN (2.14: a fix that changes an entry's results reruns all its arms). Arm (b)'s code is unchanged; it is rerun through
  b_D4's own engine and analysis and every stored number is compared with the registered D4.json (the verdict cannot change).
D-D4-R4 D4.1 TRACKING-GAP TABLE BY WINDOW (verifier finding 2). The registered table was labelled "IS 2018-01-01..2025-12-08" but its
  episodes ran on the NYSE closes to 2026-12-10, so it held the S3 episodes too. It is re-cut from the same NAV arrays: IS = ETF episodes
  opened on or after 2018-01-01 and closed on or before 2025-12-08 (an episode still open on 2025-12-08 is counted as open, not as an
  episode); S3 = the same from a fresh start on 2025-12-09, closed on or before 2026-12-08; the registered table is kept and relabelled
  2018-01-01..2026-12-10 (IS + S3). Descriptive; no verdict reads it.
D-D4-R5 LABELS (verifier findings 3 and 4; numbers unchanged). D4.5: the registered flags compared the stress and S3 improvements with 0
  (improvement claimed > 0), not with the observed S1 and S2 effects, which are negative; they are relabelled "stress improvement
  negative" and "S3 improvements both positive (opposite in sign to the S1 and S2 effects)", and both kill rules (B6 shared, 2.3) apply
  only to a variant that passed S1 and S2, so they are moot. D4.4: Hyperliquid's S3 part (HL3) is not "contradicted in S3" (2.3 keeps that
  label for an S3 effect of opposite sign more than 1 SE from zero; HL3's mean difference has the same sign as WHL's); relabelled "rule not
  met in S3 (same direction as WHL)".
D-D4-R6 CONVENTIONS (verifier finding 6; no rerun). Each verdict is stated under the alternative convention the verifier names: D4.2-HAR's
  literal share rule, D4.5's TWR drawdown, D4.4's CAGR-based short gain.
D-D4-R7 TRIALS. Registered before any run (family deterministic, kind variant): D4.3-a-fix1 (arm (a) rerun, both readings), D4.3-a-sens-fix1
  (D-D4-R2), D4.3-b-fix1 (D-D4-R3), D4.1-track-fix1 (D-D4-R4, no engine run); one infrastructure key (inputs, identity checks). The
  original D4.3-a key gets one status line `failed` that points to D4.3-a-fix1 (append-only; counted once). At most 2 worker processes.
"""
import os, sys, json, time, inspect
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, lib_engine as LE, lib_stats as LS
import b6_short as B6
import b_D4 as D4

T = lib.T
OUTD = D4.OUTD
LOGF = os.path.join(OUTD, 'run_log_fix1.txt')
B_D4_REGISTERED_SHA12 = '2cc08ec7ca08'          # b_D4.py's hash in the registered run (D4.json code_sha)
MARK_DAY, MARK = '2023-03-11', -.12
TRANSFERS = ((0., 0.), (1., 0.), (3.6, .001), (7., .0025))
FEES = ('cex0', 'cex10')
CAPS = D4.CAPS

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    return [os.path.join(HERE, 'b_D4_fix1.py')] + D4.code_files()

# ============================================================================================ the mark engine: the D4 engine + one realized cash mark
def _make_mk():
    es = D4.ENGINE_D4_SRC
    pats = [('CA, CMS, CFH):', 'CA, CMS, CFH, MK):'),
            ('        VH = hb_c + hb_u * C[t] + hb_p * (hb_pe - C[t])\n        d_iv[day[t]]',
             '        if MK[t] != 0.:\n            cash += MK[t] * cash\n        VH = hb_c + hb_u * C[t] + hb_p * (hb_pe - C[t])\n        d_iv[day[t]]')]
    for a, b in pats:
        if es.count(a) != 1: raise RuntimeError(f'mark engine pattern count {es.count(a)}: {a[:80]!r}')
        es = es.replace(a, b)
    ns = dict(LE.W7.__dict__); ns['_INSEV'] = D4._insev; exec(compile(es, 'engine_d4mk', 'exec'), ns); eng = ns['engine_d4']
    ss = inspect.getsource(LE.W7.simulate)
    sp = list(D4.D4_SIM_PATTERNS)
    sp[0] = (sp[0][0], sp[0][1].replace('_CFH, ', '_CFH, _MK, ')); sp[3] = (sp[3][0], sp[3][1].replace('_CFH)', '_CFH, _MK)'))
    for a, b in sp:
        if ss.count(a) != 1: raise RuntimeError(f'mark simulate pattern count {ss.count(a)}: {a[:80]!r}')
        ss = ss.replace(a, b)
    ns2 = dict(LE.W7.__dict__); ns2['_ENG'] = eng; exec(compile(ss, 'simulate_d4mk', 'exec'), ns2)
    return ns2['simulate_d4']

SIMMK = _make_mk()

def _run_mk(Xv, ex='cex0', start='2018-01-01', capital=85., basis=False, rf=None, fund=None, SM=None, YX=None, O=None, INS=None, CAR=None, MK=None, **kw):
    """b_D4._run_d4 plus MK: per-bar fraction of the cash lost at that bar (applied just before the bar's value is recorded)"""
    B = LE.inputs(); SB = LE.short_bars(); n = len(SB['DH']); Z = SB['ZERO']
    pO = SB['PO'] if basis else Z; pV = SB['PV'] if basis else Z
    sm = np.ones(n) if SM is None else np.ascontiguousarray(SM, dtype=np.float64)
    yx = Z if YX is None else np.ascontiguousarray(YX, dtype=np.float64)
    rf_ = B['RF'] * 0. if rf is None else rf
    if INS is None: ia = np.zeros(4); ip = iev = iby = isl = ifb = ifs = Z; iub = D4._ONES()
    else: ia = INS['IA']; ip = INS['IP']; iev = INS['IEV']; iby = INS['IBY']; isl = INS['ISL']; iub = INS['IUB']; ifb = INS['IFB']; ifs = INS['IFS']
    if CAR is None: ca = np.zeros(8); cms = cfh = Z
    else: ca = CAR['CA']; cms = CAR['CMS']; cfh = CAR['CFH']
    mk = Z if MK is None else np.ascontiguousarray(MK, dtype=np.float64)
    return SIMMK(np.asarray(Xv, dtype=np.float64), pO, pV, SB['DH'], sm, yx, dict(O or {}), ia, ip, iev, iby, isl, iub, ifb, ifs, ca, cms, cfh, mk, B['I'],
                 start=start, capital=capital, F=B['F'], trips=B['trips'][B6.TRIPS_OF[ex]], rf=rf_, exchange=ex,
                 funding=(B['FUND'] if fund is None else fund), P=B['P'], **kw)

run_mk = lib.guarded(_run_mk)
MKA = {}

def mark_array():
    if 'x' not in MKA:
        I = LE.inputs()['I']; idx = I['idx']; day = np.asarray(I['day']); d0 = idx.get_loc(T(MARK_DAY))
        bars = np.flatnonzero(day == d0); mk = np.zeros(len(day)); mk[bars[-1]] = MARK; MKA['x'] = mk; MKA['bar'] = int(bars[-1])
    return MKA['x']

# ============================================================================================ tasks
def _worker(task):
    kind, key, name, w, cap, ex, F, c, mk = task
    if kind == 'reg':                                                    # b_D4's own engine and worker (byte-identical to the registered run)
        k_, v = D4._worker_run((key, name, w, cap)); return (kind, name, w, cap, ex, F, c, mk), v
    a, b, wm = D4.WRUN[w]; d = D4.design(name, wm, cap); k, _ = D4.resolve(d, a); k['ex'] = ex
    r = run_mk(d['X'], start=a, capital=cap * (1. - c) - F, key=key, MK=(mark_array() if mk else None), **k)
    return (kind, name, w, cap, ex, F, c, mk), D4.compact(r, T(a), T(b))

def tasks(K, Ki):
    t = []
    for cap in CAPS:
        for w in ('S2', 'S3'):
            t.append(('reg', Ki, 'v7ns', w, cap, 'cex0', 0., 0., False)); t.append(('reg', K['D4.3-a-fix1'], 'okx', w, cap, 'cex0', 0., 0., False))
        t.append(('mk', K['D4.3-a-fix1'], 'okx', 'S2', cap, 'cex0', 0., 0., True))
        for ex in FEES:
            for F, c in TRANSFERS:
                for mk in (False, True):
                    if ex == 'cex0' and F == 0. and c == 0.: continue
                    t.append(('mk', K['D4.3-a-sens-fix1'], 'okx', 'S2', cap, ex, F, c, mk))
    for cap in (85., 250.):
        t.append(('reg', Ki, 'v7ns', 'WHL', cap, 'cex0', 0., 0., False))
        for F in D4.F_GRID:
            for c in D4.C_GRID:
                for w in ('WHL', 'S3'): t.append(('reg', K['D4.3-b-fix1'], f'carry|{F}|{c}', w, cap, 'cex0', 0., 0., False))
    return t

def run_all(tl):
    import multiprocessing as mp
    out = {}
    with mp.get_context('fork').Pool(2) as pool:
        for i, (k, v) in enumerate(pool.imap_unordered(_worker, tl, chunksize=2)):
            out[k] = v
            if (i + 1) % 20 == 0: log(f'  runs {i + 1}/{len(tl)}')
    return out

# ============================================================================================ measures
def gain_scaled(c_arm, c_b, scale=1.):
    """gain_pts with the arm's first counted return scaled by `scale` (a one-time transfer charged once)"""
    ra = B6.rets(c_arm).copy(); rb = B6.rets(c_b)
    ra.iloc[0] = (1. + ra.iloc[0]) * scale - 1.
    j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna()
    return (LS.cagr(j.a.values) - LS.cagr(j.b.values)) * 100, ra

def arm_a(R):
    get = lambda kind, w, cap, ex='cex0', F=0., c=0., mk=False, nm='okx': R[(kind, nm, w, cap, ex, F, c, mk)]
    Rsub = {}
    for cap in CAPS:
        for w in ('S2', 'S3'):
            Rsub[('okx', w, cap)] = get('reg', w, cap); Rsub[('v7ns', w, cap)] = get('reg', w, cap, nm='v7ns')
    temp = D4.run_d43a(Rsub)
    real = dict(cells={}, checks={})
    dd = T(MARK_DAY)
    for cap in CAPS:
        ct = get('reg', 'S2', cap); cr = get('mk', 'S2', cap, mk=True); cv = get('reg', 'S2', cap, nm='v7ns')
        g = B6.gain_pts(cr, cv); cs = float((cr['cash'] / cr['value']).mean())
        cash_t = float(ct['cash'].loc[dd]); val_t = float(ct['value'].loc[dd]); loss = -MARK * cash_t
        rr = B6.rets(cr)
        real['cells'][str(int(cap))] = dict(gross=g, cash_share=cs, net={str(h): g - h * .5 * cs * 100 for h in D4.HAZ}, cagr=B6.mets(rr.values)['cagr'],
                                           cagr_v7ns=B6.mets(B6.rets(cv).values)['cagr'], maxdd=B6.mets(rr.values)['maxdd'], worst_day=float(rr.min() * 100),
                                           mark_day_return=float(rr.loc[dd] * 100), mark_usd=loss, mark_pct_of_account=loss / val_t * 100,
                                           cash_share_mark_day=cash_t / val_t, interest_usd=cr['interest'])
        pre = (ct['value'].index < dd)
        real['checks'][f'{int(cap)}_pre_mark_max_rel_diff'] = float((cr['value'][pre] / ct['value'][pre] - 1).abs().max())
        real['checks'][f'{int(cap)}_mark_day_value_vs_registered_marked'] = float(abs(cr['value'].loc[dd] / (val_t + MARK * cash_t) - 1))
    dec = {}
    for cap in (85., 250.):
        n2 = real['cells'][str(int(cap))]['net']['0.02']; n3 = temp['cells'][f'S3|{int(cap)}']['net']['0.02']
        dec[int(cap)] = dict(net_h2=n2, met=bool(n2 >= .5), s3_net_h2=n3, s3_killed=bool(n2 >= .5 and n3 <= 0), holds=bool(n2 >= .5 and n3 > 0))
    real['decision'] = dict(by_size=dec, status='passed' if any(v['holds'] for v in dec.values()) else 'failed', sizes=[k for k, v in dec.items() if v['holds']])
    # sensitivity (D-D4-R2)
    sens = {}
    for cap in CAPS:
        cv = get('reg', 'S2', cap, nm='v7ns')
        for ex in FEES:
            for F, c in TRANSFERS:
                for mk in (False, True):
                    if ex == 'cex0' and F == 0. and c == 0.: ca = get('mk', 'S2', cap, mk=True) if mk else get('reg', 'S2', cap)
                    else: ca = get('mk', 'S2', cap, ex, F, c, mk)
                    sc = (cap * (1. - c) - F) / cap; g, ra = gain_scaled(ca, cv, sc); cs = float((ca['cash'] / ca['value']).mean())
                    sens[f'{int(cap)}|{ex}|{F}|{c}|{"realized" if mk else "temporary"}'] = dict(gross=g, cash_share=cs, net={str(h): g - h * .5 * cs * 100 for h in D4.HAZ},
                                                                                              start_scale=sc, maxdd=B6.mets(ra.values)['maxdd'])
    return dict(temporary=temp, realized=real, sensitivity=sens)

def arm_b(R):
    Rsub = {}
    for k, v in R.items():
        kind, nm, w, cap = k[:4]
        if kind == 'reg' and (nm.startswith('carry|') or (nm == 'v7ns' and w in ('WHL', 'S3') and cap in (85., 250.))): Rsub[(nm, w, cap)] = v
    return D4.run_d43b(Rsub)

def max_diff(a, b, path=''):
    """largest absolute difference between two nested dicts of numbers (registered vs rerun); strings and bools must be equal"""
    if isinstance(a, dict):
        m = 0.
        for k in set(a) | set(b):
            if k not in a or k not in b: return float('inf')
            m = max(m, max_diff(a[k], b[k], path + '/' + str(k)))
        return m
    if isinstance(a, (list, tuple)):
        if len(a) != len(b): return float('inf')
        return max([0.] + [max_diff(x, y) for x, y in zip(a, b)])
    if isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or isinstance(b, str) or a is None or b is None:
        return 0. if a == b else float('inf')
    return abs(float(a) - float(b))

# ============================================================================================ D4.1 tracking-gap table by window (D-D4-R4)
def tracking_by_window():
    E = D4.G['etf']; ct = E['ct']; S = E['S']; out = {}
    def stats(g):
        g = np.array(g) * 100
        return dict(episodes=int(len(g)), mean=float(g.mean()) if len(g) else None, median=float(np.median(g)) if len(g) else None,
                    p05=float(np.percentile(g, 5)) if len(g) else None, p95=float(np.percentile(g, 95)) if len(g) else None)
    for c in D4.ROLLS:
        nav = E['nav'][c]; row = {}
        for lab, start, end in (('IS', '2018-01-01', '2025-12-08'), ('S3', '2025-12-09', '2026-12-08'), ('IS+S3 (registered table)', '2018-01-01', None)):
            _, ep = D4.etf_arrays(start, c); gaps = []; open_end = 0; after = 0
            for k0, k1 in ep:
                if k1 is None: open_end += 1; continue
                if end is not None and ct[k1] >= T(end) + pd.Timedelta(days=1):
                    if ct[k0] < T(end) + pd.Timedelta(days=1): open_end += 1
                    else: after += 1
                    continue
                gaps.append((nav[k1] / nav[k0] - 1) - (-(S[k1] / S[k0] - 1)))
            row[lab] = dict(stats(gaps), open_at_end=open_end, opened_after_end=after,
                            first_close=str(ct[ep[0][0]]) if ep else None)
        out[str(c)] = row
    return out

# ============================================================================================ main
def main():
    t0 = time.time()
    prereg = lib.check_prereg(); lib.check_snapshot()
    sha_d4 = lib.sha256_file(os.path.join(HERE, 'b_D4.py'))
    if sha_d4[:12] != B_D4_REGISTERED_SHA12: raise SystemExit(f'b_D4.py changed since the registered run: {sha_d4[:12]}')
    J = json.load(open(os.path.join(OUTD, 'D4.json')))
    log('D4 fix round 1 start; PREREG', prereg[:16], '; b_D4.py', sha_d4[:12])
    REG = lib.register()
    for r in REG.T.rows():
        if 'fix1' in r.get('name', '') and 'batch D4' in r.get('name', ''): raise SystemExit('D4 fix round 1 already registered')
    win = ('2018-01-01', '2026-12-10')
    Ki = REG.register('infrastructure', 'batch D4 fix round 1: inputs, mark-engine identity checks, V7ns benchmark reruns (not a hypothesis test)',
                      dict(batch='D4', stage='fix1-infra', prereg=prereg), win, code_files(), kind='research', note='infrastructure of D4 fix round 1 (D-L7 convention)')
    arms = {'D4.3-a-fix1': ('short_leg_small_venue-H5', 'arm (a) OKX lending rerun: the 2023-03-11 -12% mark read as a realized loss (D-D4-R1), the registered temporary reading reproduced beside it'),
            'D4.3-a-sens-fix1': ('short_leg_small_venue-H5', 'arm (a) sensitivity: core at a 0.10% spot fee and a one-time transfer to OKX (D-D4-R2), reported, decides nothing'),
            'D4.3-b-fix1': ('short_leg_small_venue-H5', 'arm (b) Hyperliquid carry rerun, code unchanged (D-D4-R3, 2.14: every arm of the affected entry)'),
            'D4.1-track-fix1': ('instruments_venues-H13V', 'tracking-gap table re-cut by window, IS and S3 separately (D-D4-R4), descriptive, no engine run')}
    K = {}
    for arm, (hyp, what) in arms.items():
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what} (batch D4)', dict(batch='D4', arm=arm, fix='fix round 1', prereg=prereg, run1_key=J['trial_status'].get(arm.split('-fix1')[0].replace('-sens', ''), {}).get('key')),
                              win, code_files(), kind='variant', note=f'fix round 1 (2.14): {what}; counted (2.9)')
    log('registered', {k: v[:16] for k, v in K.items()}, 'infra', Ki[:16])
    D4.build_inputs(Ki); log('inputs built; switch date', D4.G['switch_date'])
    # identity checks in the parent (also compiles both engines before the pool forks)
    ck = {}
    for cap, ex in ((85., 'cex0'), (1000., 'cex0'), (85., 'cex10')):
        a, b, wm = D4.WRUN['S2']; d = D4.design('okx', wm, cap); k, _ = D4.resolve(d, a); k['ex'] = ex
        r1 = D4.run_d4(d['X'], start=a, capital=cap, key=Ki, **k); r2 = run_mk(d['X'], start=a, capital=cap, key=Ki, MK=None, **k)
        ck[f'mark_engine_off_vs_d4_{int(cap)}_{ex}'] = float((r2['days'].value / r1['days'].value - 1).abs().max())
    mark_array(); ck['mark_bar_utc'] = str(pd.Timestamp(int(D4.G['bt'][MKA['bar']]), unit='s', tz='UTC'))
    log('identity checks', ck)
    if not all(v < 1e-12 for k_, v in ck.items() if k_.startswith('mark_engine_off')): raise SystemExit(f'mark engine identity failed: {ck}')
    tl = tasks(K, Ki); log('engine runs', len(tl))
    R = run_all(tl); log('runs done', round(time.time() - t0), 's')
    nr = {}
    for t in tl: nr[t[1]] = nr.get(t[1], 0) + 1
    inv = {v: k for k, v in K.items()}; inv[Ki] = 'infra'; n_by = {inv[k]: v for k, v in nr.items()}
    A = arm_a(R); log('arm (a) done')
    Bb = arm_b(R); log('arm (b) done')
    TR = tracking_by_window(); log('tracking by window done')
    rep = dict(arm_a_temporary_vs_registered=max_diff(J['D43a'], D4.tidy(A['temporary'])), arm_b_vs_registered=max_diff(J['D43b'], D4.tidy(Bb)),
               tracking_registered_vs_recut=max(abs((J['D41']['tracking'][str(c)][f] or 0) - (TR[str(c)]['IS+S3 (registered table)'][f] or 0)) for c in D4.ROLLS for f in ('episodes', 'mean', 'median', 'p05', 'p95')))
    rep.update(A['realized']['checks'])
    log('reproduction', rep)
    # register
    st = {}
    dR = A['realized']['decision']; dT = A['temporary']['decision']
    note_a = ('realized-mark reading (D-D4-R1): net at hazard 2% ' + ', '.join(f"{k} USD {v['net_h2']:+.2f}" for k, v in dR['by_size'].items()) + ' (bar +0.5); registered temporary reading '
              + ', '.join(f"{k} USD {v['net_h2']:+.2f}" for k, v in dT['by_size'].items()) + ' (conditional pass); reading adopted under 2.14, open to coordinator/architect confirmation')
    REG.update(K['D4.3-a-fix1'], 'ran', n=n_by.get('D4.3-a-fix1')); REG.update(K['D4.3-a-fix1'], dR['status'], n=n_by.get('D4.3-a-fix1'), note=note_a); st['D4.3-a-fix1'] = (dR['status'], note_a)
    orig = J['trial_status']['D4.3-a']['key']
    note_o = f"fix round 1: superseded by D4.3-a-fix1 ({K['D4.3-a-fix1'][:16]}); the registered pass rested on reading the 2023-03-11 mark as temporary (D-D4-8); under the realized reading (D-D4-R1) {dR['status']}"
    REG.update(orig, dR['status'], note=note_o); st['D4.3-a (original key)'] = (dR['status'], note_o)
    REG.update(K['D4.3-a-sens-fix1'], 'ran', n=n_by.get('D4.3-a-sens-fix1'), note='sensitivity, reported, decides nothing'); st['D4.3-a-sens-fix1'] = ('ran', 'sensitivity, reported, decides nothing')
    nb = f"reproduces the registered arm (b): max abs difference {rep['arm_b_vs_registered']:.3g}; sizes meeting the rule: {Bb['decision']['sizes']}"
    REG.update(K['D4.3-b-fix1'], 'ran', n=n_by.get('D4.3-b-fix1')); REG.update(K['D4.3-b-fix1'], Bb['decision']['status'], n=n_by.get('D4.3-b-fix1'), note=nb); st['D4.3-b-fix1'] = (Bb['decision']['status'], nb)
    nt = 'descriptive re-cut: IS episodes %d (c 0), S3 %d' % (TR['0.0']['IS']['episodes'], TR['0.0']['S3']['episodes'])
    REG.update(K['D4.1-track-fix1'], 'ran', n=0, note=nt); st['D4.1-track-fix1'] = ('ran', nt)
    REG.update(Ki, 'ran', note='inputs, identity checks and V7ns reruns of D4 fix round 1')
    res = dict(prereg_sha256=prereg, b_D4_sha256=sha_d4, keys=K, key_infra=Ki, n_runs=len(tl), n_runs_by_trial=n_by, identity_checks=ck, reproduction=rep,
               D43a=dict(temporary=A['temporary'], realized=A['realized'], sensitivity=A['sensitivity']), D43b=Bb, D41_tracking=TR, trial_status=st,
               labels=dict(D44_HL_S3='rule not met in S3 (same direction as WHL)' if not J['D44']['decision']['HL|HL3']['met'] else 'not contradicted in S3'),
               code_sha={os.path.basename(p): lib.sha256_file(p)[:12] for p in code_files()},
               run_utc=dict(start=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0)), end=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())),
               prereg_after=lib.check_prereg())
    json.dump(D4.tidy(res), open(os.path.join(OUTD, 'D4_fix1.json'), 'w'), indent=1, default=str)
    log('D4 fix round 1 done', round(time.time() - t0), 's')
    return res

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    else: print('usage: b_D4_fix1.py run')
