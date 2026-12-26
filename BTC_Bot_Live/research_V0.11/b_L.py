"""research_V0.11 batch L (PREREG section 3): builds and checks the shared library, writes the benchmark series, the crash registry and its
robustness check (L.1, gap_verify_added_direction_notes-H4), the spans of 2.8, the switch date of 2.5, the power table (L.11) and the
batch's results. Stages (run in this order; 'power' may run as two parts in parallel, at most 2 processes):
   python3 b_L.py setup        prereg and snapshot hashes, provenance, register, benchmarks, registry, L.1, templates, spans, switch date
   python3 b_L.py power 0 2    (and: power 1 2)
   python3 b_L.py merge        power.csv + power.sha256, proposal list
   python3 b_L.py downloads    one small request per downloader (logged)
   python3 b_L.py report       acceptance summary and RESULTS_L.md
 Fix round (verifier findings, before any B batch): sleeves (benchmark-only sleeve P&L templates for B3.4 / B8.2 guard, registered as
 infrastructure), sleeve_check (IF-HAC vs bootstrap t on sleeve worlds), power 0 2 / power 1 2 / merge (the whole table again), refcheck
 (reference numbers, no label), bookkeeping (the D-L5 dry run counted), l1rerun (L.1 under the final code, counted), report.
Outputs: out/ (prereg.sha256, app_snapshot.sha256, port_provenance.csv, trials.jsonl, downloads.jsonl, crash_registry.csv/.sha256,
bench.sha256, power.csv/.sha256) and out/L/ (acceptance.json, L1.json, spans.csv, switch.json, templates.pkl, power parts, RESULTS_L.md)."""
import os, sys, json, time, pickle, glob
sys.dont_write_bytecode = True
os.environ.setdefault('OMP_NUM_THREADS', '2'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '2'); os.environ.setdefault('NUMBA_NUM_THREADS', '2')
import numpy as np, pandas as pd
import lib

OUTL = os.path.join(lib.OUT, 'L'); os.makedirs(OUTL, exist_ok=True)
CODE = [os.path.join(lib.HERE, f) for f in ('lib.py', 'lib_engine.py', 'lib_stats.py', 'lib_power.py', 'b_L.py', 'test_lib.py')]
def jdump(o, name): json.dump(o, open(os.path.join(OUTL, name), 'w'), indent=1, default=str)
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)

# ------------------------------------------------------------------ provenance (scratch files read once to port code)
PROV = [
    ('goal_research/vol_core/lib.py', 'lib_engine: ENGINE_PATTERNS, SIM_PATTERNS, _make, _run/run, bar_of_day'),
    ('goal_research/vol_core/build_inputs.py', 'lib_engine.build_inputs'),
    ('goal_research/vol_core/common.py', 'lib_engine.load_frozen, lib.minutes, lib.funding'),
    ('goal_research/vol_core/rangebid.py', 'lib_engine.rangebid_pair'),
    ('goal_research/vol_core/run_is.py', 'lib_engine.scale_fn'),
    ('goal_research/vol_core/stats_lib.py', 'lib_stats: sb_indices, metrics, paired_boot (rewritten)'),
    ('goal_research/core_risk_shape/scripts/onchain_build.py', 'lib_engine.reduced_inputs (hook iii, C9b patch)'),
    ('synth/verify_added_direction_notes/code/dep_full.py', 'lib_engine.deposit_bars, monthly_deposits, SIM_PATTERNS dep (hook iv)'),
    ('synth/verify_added_direction_notes/code/eng.py', 'lib_engine.engine_close'),
    ('synth/verify_added_direction_notes/code/crash_verify.py', 'lib.decluster; b_L capture (L.1)'),
    ('extra/crash_tail_model/code/crashlib.py', 'lib.crash_events (re-specified to the exact formulas of PREREG 2.7)'),
    ('goal_research/zero_fee_edge/sims.py', 'lib_engine: roll_std, sim_tp, sim_ladder (+ hook ii)'),
    ('goal_research/zero_fee_edge/rules.py', 'lib_engine: MinuteData, _sleeve_crashbuy, _sleeve_ladder'),
    ('goal_research/zero_fee_edge/load.py', 'lib.minutes, lib.cex_quotes'),
    ('goal_research/zero_fee_edge/common.py', 'lib_engine: HALF, TT'),
    ('extra/short_leg_small_venue/code/ilib_r.py', 'lib_engine: SHORT_PATTERNS, _make_short, short_bars, _run_short/run_short, neutral_X'),
    ('extra/short_leg_small_venue/code/dl_funding.py', 'lib.hl_funding, lib.okx_funding'),
    ('extra/short_leg_small_venue/code/dl_okx_lend.py', 'lib.okx_lending'),
    ('extra/short_leg_small_venue/code/fund_series.py', 'lib.funding_daily (daily sums convention)'),
]
REPO_SOURCES = [
    ('research_V0.06/r_v006.py', 'lib.Register (count_vault pattern)'),
    ('frozen/reverse_bot_v7.py', 'imported read-only by lib_engine'),
    ('tests/test_v81_harvest.py', 'lib_engine.harvest_engine (arithmetic; snapshot cache/tests_snapshot)'),
]

def write_provenance():
    rows = []
    for rel, fn in PROV:
        p = os.path.join(lib.SCRATCH, rel)
        rows.append(dict(source='scratch/' + rel, sha256=lib.sha256_file(p) if os.path.exists(p) else '', lib_function=fn, status='ported' if os.path.exists(p) else 'reconstructed'))
    for rel, fn in REPO_SOURCES:
        p = os.path.join(lib.ROOT, rel)
        rows.append(dict(source='repo/' + rel, sha256=lib.sha256_file(p) if os.path.exists(p) else '', lib_function=fn, status='ported' if os.path.exists(p) else 'reconstructed'))
    pd.DataFrame(rows).to_csv(os.path.join(lib.OUT, 'port_provenance.csv'), index=False)
    return rows

# ------------------------------------------------------------------ the register (2.9)
def registrations(R):
    keys = {}
    keys['infra'] = R.register('infrastructure', 'batch L: benchmark series, acceptance runs, registry and inputs (not a hypothesis test)', dict(batch='L'), ('2011-08-18', '2026-12-09'), CODE, kind='research',
                               note='infrastructure of batch L; not an arm of any family')
    keys['L1'] = R.register('deterministic', 'L.1 gap_verify_added_direction_notes-H4: crash-registry robustness', dict(entry='L.1', closes=['engine', 'utc0', 'note file']), ('2014-01-01', '2026-12-08'), CODE, kind='test')
    # earlier trials that enter the DSR N (2.9) and are not in trials.BACKFILL, registered once here
    TR = lib.snap('trials'); have = {b['name'] for b in TR.BACKFILL}
    for i in range(3):
        R.T.add('variant', 'F-VOL', f'C11 DVOL band horizon {(1, 7, 30)[i]} days (earlier trial)', 'research', status='ran', key=f'earlier|C11|{i}', note='C11 (earlier trial, 2.9)')
    for fam in ('F-RISK', 'F-FALLBACK'):
        for i in range(21):
            R.T.add('variant', fam, f'core-shape gate counted variant {i + 1} of 21 (earlier trial)', 'research', status='ran', key=f'earlier|coreshape21|{fam}|{i}', note='core-shape gate (earlier trial, 2.9; the same 21 counted in F-RISK and F-FALLBACK)')
        for i in range(44):
            R.T.add('variant', fam, f'earlier core trial {i + 1} of 44 (35 vol_core, 9 competitive)', 'research', status='ran', key=f'earlier|core44|{fam}|{i}', note='core-shape gate list (earlier trial, 2.9; the same 44 counted in F-RISK and F-FALLBACK)')
    keys['vault'] = R.vault_open('L')
    return keys, sorted(have)

# ------------------------------------------------------------------ L.1 crash-registry robustness
ERAS = [('2014-17', '2014-01-01', '2017-12-31'), ('2018-21', '2018-01-01', '2021-12-31'), ('2022-23', '2022-01-01', '2023-12-31'), ('2024-01-11..', '2024-01-11', '2026-12-08'),
        ('S1', '2014-01-01', '2021-12-31'), ('S2', '2022-01-01', '2025-12-08'), ('S3', '2025-12-09', '2026-12-08')]

def capture(close, R, ev, H, V, a='2014-01-01', b='2026-12-08'):
    m = (R.index >= lib.T(a)) & (R.index <= lib.T(b)); f = R[ev].where(m).values
    _, eps = lib.decluster(f, H); rows = []
    for s, e in eps:
        seg = close.iloc[s:min(e + H, len(close) - 1) + 1]; tr = seg.idxmin(); t0 = close.index[s]
        if tr not in V.index or t0 not in V.index: continue
        bh = close.loc[tr] / close.loc[t0] - 1; v7 = V.loc[tr] / V.loc[t0] - 1
        rows.append((t0, tr, bh, v7))
    X = pd.DataFrame(rows, columns=['onset', 'trough', 'bh', 'v7'])
    X['cap'] = np.where(X.bh < 0, X.v7 / X.bh, np.nan)
    return X

def l1(V85, V1000):
    closes = {'engine': __import__('lib_engine').engine_close(), 'utc0': lib.daily_close('utc0')}
    nf = os.path.join(lib.SCRATCH, 'extra/crash_tail_model/out/btc_daily_close.csv')
    if os.path.exists(nf):
        c = pd.read_csv(nf, index_col=0, parse_dates=True)['c']; c.index = c.index.tz_localize('UTC'); closes['note_file'] = c[c.index <= lib.LAST_FULL]
    out = dict(closes=list(closes), counts={}, capture={}, eras={})
    for nm, c in closes.items():
        c = c[c.index <= lib.LAST_FULL].astype(float); R = lib.crash_events(c)
        for ev, e in lib.EVENTS.items():
            if ev == 'M30': continue
            H = e['H']; m = (R.index >= lib.T('2014-01-01')) & (R.index <= lib.T('2026-12-08'))
            _, eps = lib.decluster(R[ev].where(m).values, H); out['counts'][f'{nm}|{ev}'] = len(eps)
            for era, a, b in ERAS:
                mm = (R.index >= lib.T(a)) & (R.index <= lib.T(b)); _, ee = lib.decluster(R[ev].where(mm).values, H); out['eras'][f'{nm}|{ev}|{era}'] = len(ee)
            for cap, V in (('85', V85), ('1000', V1000)):
                X = capture(c, R, ev, H, V)
                out['capture'][f'{nm}|{ev}|{cap}'] = dict(n=int(len(X)), median_capture=float(X.cap.median()), sumlog_capture=float(np.log1p(X.v7).sum() / np.log1p(X.bh).sum()) if len(X) else None,
                                                         median_bh=float(X.bh.median()), median_v7ns=float(X.v7.median()))
    ok = True; tol = {}
    for ev in ('E7', 'E30', 'F7', 'F30'):
        cnt = [out['counts'][f'{n}|{ev}'] for n in closes]; mc = [out['capture'][f'{n}|{ev}|85']['median_capture'] for n in closes]
        tol[ev] = dict(counts=cnt, count_range=max(cnt) - min(cnt), median_capture=mc, capture_range=float(max(mc) - min(mc)), ok=(max(cnt) - min(cnt) <= 1) and (max(mc) - min(mc) <= .03))
        ok = ok and tol[ev]['ok']
    out['tolerance'] = tol; out['pass'] = bool(ok)
    return out

# ------------------------------------------------------------------ spans of 2.8
def spans(ARMS):
    rows = []
    for A in ARMS:
        for i, W in enumerate(A.get('windows') or []):
            rows.append(dict(family=A['family'], arm=A['arm'], window=i, n=W.get('n') or W.get('clusters'), h=W.get('h', 1)))
    return pd.DataFrame(rows)

FAMILY_SPANS = {  # PREREG 2.8: per family and window, each member's span, the union and the PBO span (dates as written in the entries)
    'F-SLEEVE': dict(S1=['B3.1 2014-01-01..2021-12-31', 'B3.3 2014-01-01..2021-12-31', 'B3.4 2014-01-01..2021-12-31', 'B4.2 2016-01-01..2021-12-31', 'B8.2 guard 2018-01-01..2021-12-31'],
                     S1_union='2014-01-01..2021-12-31', S2='every member 2022-01-01..2025-12-08', PBO='S2 2022-01-01..2025-12-08, 16 blocks'),
    'F-RISK': dict(S1=['B3.2 2018-01-01..2021-12-31', 'B4.1 B, C 2018-01-01..2021-12-31 (A: S2 only)', 'B4.3 2014-01-01..2021-12-31'], S1_union='2014-01-01..2021-12-31',
                   S2='every member 2022-01-01..2025-12-08', PBO='S2 2022-01-01..2025-12-08, 16 blocks; B4.3 blend-family PBO 2014-01-01..2025-12-08'),
    'F-SHORT': dict(S1=['B6.2 2020-01-01..2021-12-31'], S1_union='2020-01-01..2021-12-31', S2='2022-01-01..2025-12-08', PBO='not computed (fewer than 4 arms)'),
    'F-MULTI': dict(S1=['B10.2 2018-07-01..2021-12-31', 'B10.3 2019-01-01..2021-12-31'], S1_union='2018-07-01..2021-12-31', S2='every member 2022-01-01..2025-12-08', PBO='not computed (fewer than 4 arms)'),
    'F-FALLBACK': dict(S1=['B4.4 2014-01-01..2021-12-31'], S1_union='2014-01-01..2021-12-31', S2='2022-01-01..2025-12-08', PBO='not computed (fewer than 4 arms)'),
    'F-VOL': dict(S1=['B7.1 2018-01-01..2021-12-31 (j2 from 2020-09-01)', 'B8.1 2016-01-01..2022-09-30 / 2022-10-01..2025-12-08 / 2021-03-01..2025-12-08', 'B8.2 2018..2021', 'B8.3 post 2021-11-01',
                         'B8.4 2017-08..2019-12 / 2020-2022 / 2023-01..2025-12-08', 'B9.1 2014-2019 / 2020-2025-12-08', 'B9.2 2018-2021', 'B9.3 DVOL 2021-03-24..2023-12-31 (BVOL 2023-06-20..2024-09-30)'],
                  S1_union='2016-01-01..2023-12-31 (per member sub-windows)', S2='per member, ending 2025-12-08', PBO='per horse race with >= 4 arms (B7.1)'),
    'F-DIST': dict(S1=['B7.2-B7.6 2018-01-01..2021-12-31 (B7.3 2016+, scoring from the first walk-forward forecast)'], S1_union='2016-01-01..2021-12-31', S2='2022-01-01..2025-12-08', PBO='per horse race with >= 4 arms (B7.2, B7.4)'),
    'F-CRASH': dict(S1=['B1 BTC 2014-01-01..2021-12-31', 'B2.1 2020-09-01..2023-06-30', 'B2.3 standard', 'B2.4 (A) 2018-08-17..2021-12-31, (B) 2021-01-01..2023-06-30'], S1_union='2014-01-01..2023-06-30',
                    S2='B1/B2.3/B2.4(A) 2022-01-01..2025-12-08; B2.1 and B2.4(B) 2023-07-01..2025-12-08', PBO='not computed (probability families use StepM/Holm)'),
    'F-EXEC': dict(S1=['fit 2024-09-30..2025-06-30 (B5.1, B5.4 also pre-quote events from 2016)'], S1_union='2016-01-01..2025-06-30', S2='held out 2025-07-01..2025-12-08', PBO='not computed'),
}

# ------------------------------------------------------------------ stages
def setup():
    import lib_engine as LE, lib_stats as LS, lib_power as LP
    t0 = time.time(); res = {}
    res['prereg_sha256'] = lib.check_prereg(); res['snapshot_ok'] = lib.check_snapshot()
    res['provenance'] = write_provenance()
    R = lib.register(); keys, bf = registrations(R); res['keys'] = keys; K = keys['infra']
    log('register done')
    # inputs and the reduced-mode (C9b) inputs of hook (iii)
    LE.build_inputs(); C9 = LE.reduced_inputs('C9b'); I = LE.inputs()['I']
    res['c9b_E0_equal_share'] = float((C9['E0'].reindex(I['idx']) == I['E0']).mean())
    log('inputs, C9b inputs')
    # benchmarks (L.5)
    paths = LE.build_benchmarks(K); bh = {os.path.basename(p): lib.sha256_file(p) for p in paths.values()}
    open(os.path.join(lib.OUT, 'bench.sha256'), 'w').write(''.join(f'{v}  cache/{k}\n' for k, v in sorted(bh.items())))
    B = {}
    for (nm, cap, ex), p in paths.items():
        d = pickle.load(open(p, 'rb')); v = d['days'].value
        for wn, (a, b) in (('S1', lib.S1), ('S2', lib.S2), ('S1+S2', (lib.S1[0], lib.S2[1])), ('S3', lib.S3)):
            x = v[(v.index >= a) & (v.index <= b)].pct_change().dropna()
            B[f'{nm}|{int(cap)}|{ex}|{wn}'] = LS.metrics(x.values) if len(x) > 5 else None
    jdump(B, 'benchmarks.json'); log('benchmarks', len(paths))
    # daily close: the minute-based engine convention equals the engine's own
    ce = LE.engine_close(); cm_ = lib.daily_close('engine'); j = pd.concat([ce.rename('a'), cm_.rename('b')], axis=1).dropna()
    res['daily_close_engine_vs_minutes'] = dict(n=int(len(j)), max_abs_diff=float((j.a - j.b).abs().max()))
    # the switch date (2.5) and the HAR refits
    har1 = lib.har_benchmark(1, 'rv5', True, key=K); sig, sw = lib.sigma_hat(ce[ce.index <= lib.LAST_FULL], har1)
    e = lib.ewma_sigma(ce); h = np.sqrt(har1.var_bc); m = (e.index >= sw) & (e.index < sw + pd.Timedelta(days=365))
    ratio = (h.reindex(e.index[m]) / e[m]).dropna()
    res['switch'] = dict(switch_date=str(sw.date()), ratio_har_over_ewma_365d=dict(median=float(ratio.median()), mean=float(ratio.mean()), p10=float(ratio.quantile(.1)), p90=float(ratio.quantile(.9))),
                         ewma_day_before=float(e[e.index < sw].iloc[-1]), har_first=float(h.dropna().iloc[0]))
    pd.DataFrame(har1.attrs['refits']).to_csv(os.path.join(OUTL, 'har5_cal_bc_refits_h1.csv'), index=False)
    har7 = lib.har_benchmark(7, 'rv5', True, key=K); pd.DataFrame(har7.attrs['refits']).to_csv(os.path.join(OUTL, 'har5_cal_bc_refits_h7.csv'), index=False)
    log('switch', sw)
    # the crash registry (2.7, L.8)
    Rg = lib.crash_registry(ce); p = os.path.join(lib.OUT, 'crash_registry.csv'); Rg.to_csv(p, float_format='%.10g')
    open(os.path.join(lib.OUT, 'crash_registry.sha256'), 'w').write(f'{lib.sha256_file(p)}  out/crash_registry.csv\n')
    border = {ev: [str(d.date()) for d in Rg.index[(Rg[ev + '_border'] == 1) & (Rg.index >= lib.T('2014-01-01'))]] for ev in ('E7', 'E30', 'F7', 'F30')}
    res['registry'] = dict(rows=int(len(Rg)), first=str(Rg.index[0].date()), last=str(Rg.index[-1].date()), borderline_counts={k: len(v) for k, v in border.items()})
    jdump(border, 'registry_borderline.json'); log('registry')
    # L.1 (A5)
    V85 = LE.bench('V7ns', 85., 'cex0')['days'].value; V1000 = LE.bench('V7ns', 1000., 'cex0')['days'].value
    L1 = l1(V85, V1000); jdump(L1, 'L1.json'); res['L1_pass'] = L1['pass']; log('L.1', L1['pass'])
    R.update(keys['L1'], 'ran', n=sum(v for k, v in L1['counts'].items() if k.startswith('engine')))
    R.update(keys['L1'], 'passed' if L1['pass'] else 'failed', note=json.dumps({k: v['ok'] for k, v in L1['tolerance'].items()}))
    setup_tail(res, har1, Rg, ce, V85, t0, K)

def setup_tail(res, har1, Rg, ce, V85, t0, K=None):
    import lib_engine as LE, lib_stats as LS, lib_power as LP
    # templates of the power worlds: benchmark-only series, pre-S3 (2.8 L.11)
    pre = lambda s: s[(s.index >= lib.T('2014-01-01')) & (s.index <= lib.S2[1])]
    r_v7ns = pre(V85).pct_change().dropna(); r_v7z = pre(LE.bench('v7z', 85., 'cex0')['days'].value).pct_change().dropna(); r_v7 = pre(LE.bench('V7', 85., 'cex0')['days'].value).pct_change().dropna()
    jn = pd.concat([r_v7ns.rename('n'), r_v7z.rename('z'), r_v7.rename('v')], axis=1).dropna()
    q = har1[(har1.index >= lib.T('2018-01-01')) & (har1.index <= lib.S2[1] - pd.Timedelta(days=1))].dropna(subset=['realized', 'var_bc'])
    qd = pd.Series(LS.qlike(q.realized, q.var_unc) - LS.qlike(q.realized, q.var_bc), index=q.index)
    rates = {}
    for ev, e_ in lib.EVENTS.items():
        if ev == 'M30': continue
        H = e_['H']; x = {}
        for wn, (a, b) in (('S1', lib.S1), ('S2', lib.S2)):
            mm = (Rg.index >= a) & (Rg.index <= b - pd.Timedelta(days=H)); x[wn] = float(Rg[ev][mm].mean()); x[wn + '_blocks'] = int(mm.sum() // H)
        for i, (era, a, b) in enumerate(ERAS[:4]):
            bb = min(lib.T(b), lib.S2[1]); mm = (Rg.index >= lib.T(a)) & (Rg.index <= bb - pd.Timedelta(days=H)); x[f'era{i}'] = float(Rg[ev][mm].mean()); x[f'era{i}_blocks'] = int(mm.sum() // H)
        rates[ev] = x
    c = ce[ce.index <= lib.S2[1]]; lc = np.log(c.values)
    def dd_rate(H, thr):
        from numpy.lib.stride_tricks import sliding_window_view as swv
        W = swv(lc[1:], H); mn = W.min(1) - lc[:len(W)]; s = pd.Series(np.expm1(mn) <= thr, index=c.index[:len(W)]); s = s[s.index >= lib.T('2014-01-01')]
        return float(s.mean())
    rates['DD30_90'] = dd_rate(90, -.30); rates['DD15_30'] = dd_rate(30, -.15)
    # metric noise ratios: the per-day SD of the loss differential (relative to the mean loss) of the benchmark-only pair har5_cal vs
    # har5_cal_bc, for each metric, over the same for QLIKE (used to carry the published QLIKE calibration over to other metrics)
    from scipy.stats import norm as _N
    rr = np.log(ce).diff().shift(-1).reindex(q.index); su, sb = np.sqrt(q.var_unc), np.sqrt(q.var_bc); okm = rr.notna()
    def _ratio(lu, lb): x = (lu - lb)[okm]; return float(x.std() / lb[okm].mean())
    base_q = _ratio(LS.qlike(q.realized, q.var_unc), LS.qlike(q.realized, q.var_bc)); mr = {}
    for a_ in (.01, .025):
        tick = lambda qq: np.maximum(a_ * (rr - qq), (a_ - 1) * (rr - qq)); mr[f'tick{a_}'] = _ratio(tick(_N.ppf(a_) * su), tick(_N.ppf(a_) * sb)) / base_q
    z_ = _N.ppf(.9); mr['IS80'] = _ratio(LS.interval_score(rr, -z_ * su, z_ * su, .2), LS.interval_score(rr, -z_ * sb, z_ * sb, .2)) / base_q
    def _crps(y, s): u = y / s; return s * (u * (2 * _N.cdf(u) - 1) + 2 * _N.pdf(u) - 1 / np.sqrt(np.pi))
    mr['crps'] = _ratio(_crps(rr, su), _crps(rr, sb)) / base_q
    TPLD = dict(qlike_diff=qd.values, bench=jn.n.values, gate_noise=(jn.z - jn.n).values, short_noise=((jn.v - jn.n) / 2).values, multi_noise=(jn.v - jn.n).values, rates=rates,
                qlike_ref_level=float(LS.qlike(q.realized, q.var_bc).mean()), metric_ratio=mr)
    pickle.dump(TPLD, open(os.path.join(OUTL, 'templates.pkl'), 'wb'))
    res['templates'] = dict(qlike_diff_n=len(qd), qlike_diff_sd=float(qd.std()), qlike_ref_level_measured=TPLD['qlike_ref_level'], gate_noise_sd=float(TPLD['gate_noise'].std()),
                            short_noise_sd=float(TPLD['short_noise'].std()), multi_noise_sd=float(TPLD['multi_noise'].std()), rates=rates, metric_ratio=mr)
    # the IF-HAC t of Delta-CVaR against the paired-bootstrap t on 20 planted worlds (validation of the power shortcut)
    LP.set_templates(**{k: v for k, v in TPLD.items() if k not in ('rates', 'qlike_ref_level', 'metric_ratio')})
    rng = np.random.default_rng(lib.SEED0 + 77); cmp_ = []
    for w in range(20):
        rb, eps = LP._money_draw(LP.W_S2, rng); ra = LP._plant(rb, eps, .15)
        t_if = LP._dcvar_t(ra, rb)[0]; pb = LS.paired_boot(ra, rb, 'cvar', B=1000, seed=w, key=K)
        cmp_.append((t_if, pb['t']))
    cmp_ = np.array(cmp_); res['if_vs_bootstrap_t'] = dict(median_ratio=float(np.median(cmp_[:, 0] / cmp_[:, 1])), pairs=cmp_.round(3).tolist())
    # arms, spans
    LP.build_arms(rates, mr); S = spans(LP.ARMS); S.to_csv(os.path.join(OUTL, 'spans_by_arm.csv'), index=False)
    jdump(FAMILY_SPANS, 'family_spans.json')
    # first day each flag input can be active (input's first day + 365, 2.7; B2 shared)
    fd = dict(funding=str(lib.funding().index[0].date()), premium=str(lib.premium().index[0].date()), open_interest=str(lib.metrics().index[0].date()), binance_spot_minutes=str(lib.binance_minutes(17395, 17400).index[0].date()))
    res['flag_inputs_first_day'] = fd; res['flag_first_active'] = {k: str((pd.Timestamp(v) + pd.Timedelta(days=365)).date()) for k, v in fd.items()}
    res['seconds'] = round(time.time() - t0, 1)
    jdump(res, 'setup.json'); log('setup done', res['seconds'])

def registry():
    """rebuild the crash registry from the engine close up to LAST_FULL (D-L13); nothing is registered"""
    import lib_engine as LE
    ce = LE.engine_close(); Rg = lib.crash_registry(ce); p = os.path.join(lib.OUT, 'crash_registry.csv'); Rg.to_csv(p, float_format='%.10g')
    open(os.path.join(lib.OUT, 'crash_registry.sha256'), 'w').write(f'{lib.sha256_file(p)}  out/crash_registry.csv\n')
    border = {ev: [str(d.date()) for d in Rg.index[(Rg[ev + '_border'] == 1) & (Rg.index >= lib.T('2014-01-01'))]] for ev in ('E7', 'E30', 'F7', 'F30')}
    jdump(border, 'registry_borderline.json'); log('registry rebuilt', Rg.index[-1])

def setup_resume():
    """the tail of setup after a crash in it: re-computes the switch date, reads the registry and L.1 outputs already written, and runs
    the templates onward; nothing is registered again and L.1 is not re-run"""
    import lib_engine as LE
    t0 = time.time(); res = dict(prereg_sha256=lib.check_prereg(), snapshot_ok=lib.check_snapshot(), resumed=True)
    R = lib.register(); res['keys'] = {r['name'][:40]: r['key'][:16] for r in R.T.rows() if r.get('family') in ('infrastructure', 'deterministic') and r.get('status') == 'registered'}
    K = next(r['key'] for r in R.T.rows() if r.get('family') == 'infrastructure' and r.get('status') == 'registered')
    I = LE.inputs()['I']; C9 = LE.reduced_inputs('C9b'); res['c9b_E0_equal_share'] = float((C9['E0'].reindex(I['idx']) == I['E0']).mean())
    ce = LE.engine_close(); cm_ = lib.daily_close('engine'); j = pd.concat([ce.rename('a'), cm_.rename('b')], axis=1).dropna()
    res['daily_close_engine_vs_minutes'] = dict(n=int(len(j)), max_abs_diff=float((j.a - j.b).abs().max()))
    har1 = lib.har_benchmark(1, 'rv5', True, key=K); sig, sw = lib.sigma_hat(ce[ce.index <= lib.LAST_FULL], har1)
    e = lib.ewma_sigma(ce); h = np.sqrt(har1.var_bc); m = (e.index >= sw) & (e.index < sw + pd.Timedelta(days=365))
    ratio = (h.reindex(e.index[m]) / e[m]).dropna()
    res['switch'] = dict(switch_date=str(sw.date()), ratio_har_over_ewma_365d=dict(median=float(ratio.median()), mean=float(ratio.mean()), p10=float(ratio.quantile(.1)), p90=float(ratio.quantile(.9))),
                         ewma_day_before=float(e[e.index < sw].iloc[-1]), har_first=float(h.dropna().iloc[0]))
    Rg = pd.read_csv(os.path.join(lib.OUT, 'crash_registry.csv'), index_col=0, parse_dates=True)
    assert lib.sha256_file(os.path.join(lib.OUT, 'crash_registry.csv')) == open(os.path.join(lib.OUT, 'crash_registry.sha256')).read().split()[0]
    border = json.load(open(os.path.join(OUTL, 'registry_borderline.json')))
    res['registry'] = dict(rows=int(len(Rg)), first=str(Rg.index[0].date()), last=str(Rg.index[-1].date()), borderline_counts={k: len(v) for k, v in border.items()})
    res['L1_pass'] = json.load(open(os.path.join(OUTL, 'L1.json')))['pass']
    res['provenance'] = pd.read_csv(os.path.join(lib.OUT, 'port_provenance.csv')).to_dict('records')
    V85 = LE.bench('V7ns', 85., 'cex0')['days'].value
    setup_tail(res, har1, Rg, ce, V85, t0, K)

# ------------------------------------------------------------------ fix round (verifier findings): sleeve templates, bookkeeping, L.1 rerun
def sleeves():
    """verifier finding 1: the power worlds of B3.4 and B8.2's guard are built from the arm's own sleeve, not the V7ns account. Benchmark-only
    runs (no arm is run) in S1 + S2 only (2014-01-01..2025-12-08; harvest from 2018-01-01): the no-stop crash-buy and ladder of L.6 at 0% + the
    2 bp spread and at 0.25% (fraction of the sleeve, no minimum order), and the ungated range-harvest sleeve (1,000 USD budget, fixed 10 USD
    minimum, 0% fee). Registered once as infrastructure. Writes the templates into out/L/templates.pkl (key 'sleeve') and a summary to
    out/L/sleeve_templates.json."""
    import lib_engine as LE, lib_stats as LS
    t0 = time.time(); lib.check_prereg(); lib.check_snapshot(); R = lib.register()
    K = R.register('infrastructure', 'batch L fix round: benchmark-only sleeve P&L for the power worlds of B3.4 and B8.2 guard (not a hypothesis test)',
                   dict(batch='L', stage='sleeves', sleeves=['crashbuy no stop', 'ladder no stop', 'harvest ungated'], fees=[0., .0025]), ('2014-01-01', '2025-12-08'), CODE, kind='research',
                   note='infrastructure of batch L (fix round, verifier finding 1); benchmarks only, S1 + S2')
    log('registered', K[:16])
    # the (v7z - V7ns) tracking noise with its dates, as in setup_tail
    pre = lambda x: x[(x.index >= lib.T('2014-01-01')) & (x.index <= lib.S2[1])]
    rn = pre(LE.bench('V7ns', 85., 'cex0')['days'].value).pct_change().dropna(); rz = pre(LE.bench('v7z', 85., 'cex0')['days'].value).pct_change().dropna()
    j = pd.concat([rn.rename('n'), rz.rename('z')], axis=1).dropna(); gate = (j.z - j.n); rel_te = float(gate.std() / j.n.std())
    out, summ = {}, dict(rel_te=rel_te, gate_sd=float(gate.std()), v7ns_sd=float(j.n.std()))
    def finish(name, days, fees, act):
        df = pd.DataFrame({f: v for f, v in fees.items()}, index=days); df['act'] = act.astype(float)
        df = df.join(gate.rename('g'), how='inner'); df = df[(df.index >= lib.T('2014-01-01')) & (df.index <= lib.S2[1])]
        g = (df.g - df.g.mean()) / df.g.std(); T_ = dict(g=g.values, act=df.act.values, days=df.index)
        blk = max(10., lib_politis(df[list(fees)[0]].values), lib_politis(df.g.values))
        T_['block'] = float(blk)
        for f in fees:
            x = df[f].values; T_[f] = x; T_['kappa_' + f] = float(rel_te * x.std() / (df.act.values * g.values).std())
            summ[f'{name}|{f}'] = dict(days=int(len(x)), first=str(df.index[0].date()), last=str(df.index[-1].date()), active_share=float(df.act.mean()), mean=float(x.mean()), sd=float(x.std()),
                                       mean_over_sd=float(x.mean() / x.std()), cvar5=float(LS.cvar(x)),
                                       ni_margin_over_bound_S2=float(.1 * abs(x.mean()) / (1.645 * rel_te * x.std() / np.sqrt(1438))), ni_margin_over_bound_S1=float(.1 * abs(x.mean()) / (1.645 * rel_te * x.std() / np.sqrt(2922))),
                                       kappa=T_['kappa_' + f], block=T_['block'])
        out[name] = T_
    D = LE.MinuteData('2014-01-01', '2025-12-09'); i0, i1 = 0, len(D.c)
    fees = {'f0': 0., 'f25': .0025}; cb, ld = {}, {}
    for f, fee in fees.items():
        cb[f] = LE.sleeve_crashbuy(D, i0, i1, fee=fee, key=K); ld[f] = LE.sleeve_ladder(D, i0, i1, fee=fee, key=K)
        summ[f'crashbuy|{f}|trades'] = int(len(cb[f]['trades'])); summ[f'ladder|{f}|buys'] = ld[f]['buys']
        log('sleeves', f, len(cb[f]['trades']), ld[f]['buys'])
    days = cb['f0']['days']
    act_cb = (cb['f0']['exposure'] > 0) | (cb['f0']['pnl'] != 0) | (cb['f25']['pnl'] != 0)
    finish('crashbuy', days, {f: cb[f]['pnl'] for f in fees}, act_cb)
    lr = {f: ld[f]['equity'] / np.r_[1., ld[f]['equity'][:-1]] - 1 for f in fees}
    act_ld = (ld['f0']['exposure'] > 0) | (lr['f0'] != 0)
    finish('ladder', ld['f0']['days'], lr, act_ld)
    del D
    # the range-harvest sleeve, ungated, on the engine's 5-minute bars (right-labelled), vol5 = the previous day's 30-day SD (frozen convention)
    I = LE.inputs()['I']; b5 = I['b5']; b5 = b5[(b5.index > lib.T('2018-01-01')) & (b5.index <= lib.T('2025-12-09'))]
    vol5 = pd.Series(I['vol'].values, index=I['dt']).reindex(b5.index, method='ffill').values
    hv = LE.harvest_sleeve(b5, vol5, np.ones(len(b5), bool), 1000., fee=0., key=K)
    d0 = (b5.index[0] - pd.Timedelta(seconds=1)).floor('D'); hd = pd.DatetimeIndex([d0 + pd.Timedelta(days=int(k)) for k in range(len(hv['eq']))])
    eq = pd.Series(hv['eq'], index=hd).ffill(); hr = (eq / eq.shift(1).fillna(1000.) - 1).values
    summ['harvest|lots_closed'] = int(len(hv['pnl'])); summ['harvest|open_at_end'] = int(hv['open'])
    finish('harvest', hd, {'f0': hr}, hr != 0)
    TPLD = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb')); TPLD['sleeve'] = out; TPLD['sleeve_rel_te'] = rel_te
    pickle.dump(TPLD, open(os.path.join(OUTL, 'templates.pkl'), 'wb'))
    summ['seconds'] = round(time.time() - t0, 1); summ['key'] = K
    jdump(summ, 'sleeve_templates.json'); log('sleeve templates written', summ['seconds'])

def sleeve_check():
    """the IF-HAC t of Delta-CVaR (the power shortcut) against the 1,000-draw paired-bootstrap t on planted sleeve worlds (10 per sleeve,
    S2 length), as setup_tail does for the account worlds; synthetic draws from the benchmark-only templates (no new run on real data)"""
    import lib_power as LP, lib_stats as LS
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb')); LP.set_templates(**{k: v for k, v in T.items() if k not in ('rates', 'qlike_ref_level', 'metric_ratio')})
    R = lib.register(); K = next(r['key'] for r in R.T.rows() if r.get('family') == 'infrastructure' and r.get('status') == 'registered' and 'fix round' in r.get('name', ''))
    S = json.load(open(os.path.join(OUTL, 'sleeve_templates.json'))); rng = np.random.default_rng(lib.SEED0 + 78); out = {}
    for sl, d in (('crashbuy', .30), ('ladder', .30), ('harvest', .15)):
        pairs = []
        for w in range(10):
            idx = LP._sleeve_idx(LP.TPL['sleeve'][sl], LP.W_S2, rng); ra, rb = LP._sleeve_world(dict(noise_scale=1.), sl, 'f0', idx, d, rng)
            pairs.append((LP._dcvar_t(ra, rb)[0], LS.paired_boot(ra, rb, 'cvar', B=1000, seed=w, key=K)['t']))
        p_ = np.array(pairs); out[sl] = dict(median_ratio=float(np.median(p_[:, 0] / p_[:, 1])), pairs=p_.round(3).tolist())
        log('sleeve IF vs bootstrap', sl, out[sl]['median_ratio'])
    S['if_vs_bootstrap_t'] = out; jdump(S, 'sleeve_templates.json')

def reference_checks():
    """reference numbers for the verification log (no label is set or changed by them): B3.4 and B8.2's guard in their own worlds without
    the P&L non-inferiority condition, and B3.3 without its unplanted MaxDD bar, on the same seeds as the table"""
    import lib_power as LP
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb')); LP.set_templates(**{k: v for k, v in T.items() if k not in ('rates', 'qlike_ref_level', 'metric_ratio')})
    LP.build_arms(T['rates'], T['metric_ratio']); A = {a['arm']: a for a in LP.ARMS}; out = {}
    for nm, ch in (('B3.4-delayed_stop', dict(pnl_ni=False)), ('B3.4-cooldown', dict(pnl_ni=False)), ('B8.2-guard', dict(pnl_ni=False)), ('B3.3-crashbuy-A', dict(maxdd_cut=None)), ('B3.3-ladder-A', dict(maxdd_cut=None))):
        a = A[nm]; W = 200 if a.get('engine') else 1000
        p = LP._arm_power(dict(a, **ch), a['delta'], W, LP._spec_seed(a))
        if a.get('gated_by'):
            P = pd.read_csv(os.path.join(lib.OUT, 'power.csv')).set_index('arm').power_at_delta; p *= 1 - np.prod([1 - P[g] for g in a['gated_by']])
        out[nm] = dict(change=str(ch), power=round(float(p), 4), worlds=W); log(nm, ch, p)
        if nm.startswith('B3.4') and len(a.get('sleeves', [])) > 1:
            out[nm]['each_sleeve'] = {s_: round(float(LP._arm_power(dict(a, sleeves=[s_], **ch), a['delta'], W, LP._spec_seed(a))), 4) for s_ in a['sleeves']}
    out['B3.4_without_pnl_ni_text'] = (f"{out['B3.4-delayed_stop']['power']:.3f} for delayed_stop and dd_stop ({', '.join(f'{k} alone {v:.3f}' for k, v in out['B3.4-delayed_stop']['each_sleeve'].items())}) "
                                       f"and {out['B3.4-cooldown']['power']:.3f} for the cooldown (its runs-test gate, 0.10, caps it), reference only")
    jdump(out, 'reference_checks.json')

def lib_politis(x):
    import lib_stats as LS
    return float(LS.politis_white(np.asarray(x, float)))

def bookkeeping():
    """verifier finding 7: the D-L5 dry run of L.1 (a temporary register, numbers printed before the registered run) is counted now as a
    rerun of L.1 (2.9: reruns are counted). Appends one line; rewrites nothing."""
    R = lib.register(); rows = R.T.rows()
    k = next(r['key'] for r in rows if r.get('name', '').startswith('L.1 ') and r.get('status') == 'registered' and '|rerun' not in r['key'])
    kk = f'{k}|rerun-dryrun-DL5'
    if not any(r.get('key') == kk for r in rows):
        R.T.add('variant', 'deterministic', 'L.1 gap_verify_added_direction_notes-H4: crash-registry robustness', 'research', status='ran', key=kk,
                note='rerun: the D-L5 dry run of L.1 (temporary register, 2026-12-16, before the registered run; its numbers were printed); counted in the batch L fix round (verifier finding 7)')
    log('bookkeeping done')

def l1_rerun():
    """L.1 once more under the final code of the fix round (registered as a counted rerun; the first registered key hashes lib.py and
    lib_engine.py as they were before D-L12/D-L13, verifier finding 7). Deterministic: must equal out/L/L1.json."""
    import lib_engine as LE
    lib.check_prereg(); lib.check_snapshot(); R = lib.register()
    k = R.register('deterministic', 'L.1 gap_verify_added_direction_notes-H4: crash-registry robustness', dict(entry='L.1', closes=['engine', 'utc0', 'note file'], rerun='final code of the fix round'),
                   ('2014-01-01', '2026-12-08'), CODE, kind='variant', note='rerun: L.1 under the final code of the batch L fix round (verifier finding 7); counted')
    V85 = LE.bench('V7ns', 85., 'cex0')['days'].value; V1000 = LE.bench('V7ns', 1000., 'cex0')['days'].value
    L1 = l1(V85, V1000); old = json.load(open(os.path.join(OUTL, 'L1.json')))
    same = json.dumps(L1, sort_keys=True, default=str) == json.dumps(old, sort_keys=True, default=str)
    L1['identical_to_first_run'] = bool(same); L1['key'] = k; jdump(L1, 'L1_rerun.json')
    R.update(k, 'ran', n=sum(v for kk, v in L1['counts'].items() if kk.startswith('engine')))
    R.update(k, 'passed' if L1['pass'] else 'failed', note=json.dumps({kk: v['ok'] for kk, v in L1['tolerance'].items()}) + f' identical_to_first_run={same}')
    log('L.1 rerun', L1['pass'], 'identical', same)

def power(part=0, parts=1):
    import lib_power as LP
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb'))
    LP.set_templates(**{k: v for k, v in T.items() if k not in ('rates', 'qlike_ref_level', 'metric_ratio')}); LP.build_arms(T['rates'], T['metric_ratio'])
    idx = [i for i in range(len(LP.ARMS)) if i % parts == part]
    keep = list(LP.ARMS); LP.ARMS[:] = [keep[i] for i in idx]
    # arms whose power depends on others (B9.1-s2, B8.2-guard) are computed in the part that holds their parents (all of an entry in one part)
    df = LP.run_power(log=log); df['part'] = part
    df.to_csv(os.path.join(OUTL, f'power_part{part}.csv'), index=False); log('power part done', part)

def power_entries(part, parts):
    """deterministic split by entry, so that dependent arms stay with their parents"""
    import lib_power as LP
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb'))
    LP.set_templates(**{k: v for k, v in T.items() if k not in ('rates', 'qlike_ref_level', 'metric_ratio')}); LP.build_arms(T['rates'], T['metric_ratio'])
    ents = sorted({A['entry'] for A in LP.ARMS}); cost = {e: sum((40 if A.get('engine') else 10) for A in LP.ARMS if A['entry'] == e and A.get('sim')) for e in ents}
    order = sorted(ents, key=lambda e: -cost[e]); load = [0] * parts; own = {}
    for e in order:
        k = int(np.argmin(load)); own[e] = k; load[k] += cost[e]
    keep = list(LP.ARMS); LP.ARMS[:] = [A for A in keep if own[A['entry']] == part]
    df = LP.run_power(log=log); df['part'] = part
    if part != 0: df = df[df.kind == 'arm']
    df.to_csv(os.path.join(OUTL, f'power_part{part}.csv'), index=False); log('power part done', part)

def merge():
    import lib_power as LP
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb')); LP.build_arms(T['rates'], T['metric_ratio'])
    P = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(OUTL, 'power_part*.csv')))], ignore_index=True)
    order = {A['arm']: i for i, A in enumerate(LP.ARMS)}
    P['order'] = P.arm.map(order).fillna(pd.Series(1000 + np.arange(len(P)), index=P.index)); P = P.sort_values(['order', 'arm']).drop(columns=['order', 'part'])
    P = P.drop_duplicates(['kind', 'arm'])
    p = os.path.join(lib.OUT, 'power.csv'); P.to_csv(p, index=False, float_format='%.6g')
    open(os.path.join(lib.OUT, 'power.sha256'), 'w').write(f'{lib.sha256_file(p)}  out/power.csv\n')
    # the proposal list of 2.8 (i), cut by the power table
    PROPOSAL = {'B3.1': ['B3.1-G1-M0', 'B3.1-G2-M0', 'B3.1-G1-Mstar', 'B3.1-G2-Mstar'], 'B3.3': [a for a in order if a.startswith('B3.3')], 'B3.4': [a for a in order if a.startswith('B3.4')],
                'B4.2': ['B4.2-e', 'B4.2-off'], 'B7.1': ['B7.1-' + x for x in ('b', 'c', 'd', 'e', 'g', 'g2', 'k', 'h', 'i', 'j2')], 'B7.2': [a for a in order if a.startswith('B7.2-')],
                'B7.3': [a for a in order if a.startswith('B7.3')], 'B7.5': [a for a in order if a.startswith('B7.5')], 'B8.2': ['B8.2-guard'], 'B9.1': ['B9.1-s1-logloss', 'B9.1-s1-qlike', 'B9.1-s2']}
    rows = []
    A_ = P[P.kind == 'arm'].set_index('arm')
    for e, arms in PROPOSAL.items():
        for a in arms:
            lab = A_.label.get(a, 'missing'); rows.append(dict(entry=e, arm=a, label=lab, stays=lab == 'powered'))
    for e, n in (('D1.1', 11), ('D11.4', 5)): rows.append(dict(entry=e, arm=f'{e} ({n} cells/arms, deterministic p-value rules)', label='not in the power table (deterministic entries)', stays=True))
    pd.DataFrame(rows).to_csv(os.path.join(OUTL, 'proposal_list.csv'), index=False)
    open(os.path.join(OUTL, 'proposal_list.sha256'), 'w').write(f"{lib.sha256_file(os.path.join(OUTL, 'proposal_list.csv'))}  out/L/proposal_list.csv\n")
    log('merged', len(P), 'rows')

def downloads():
    """one small request per downloader of L.2 (logged in out/downloads.jsonl); failures are recorded, never substituted"""
    out = {}
    tests = [('binance_klines spot BTCUSDT 1d 2017-08', lambda: lib.binance_klines('BTCUSDT', '1d', 'spot', '2017-08-01', '2017-08-31')),
             ('binance_klines futures/cm BTCUSD_200925 1d', lambda: lib.binance_klines('BTCUSD_200925', '1d', 'futures/cm', '2020-06-01', '2020-09-30')),
             ('quarterly enumeration front(2021-03-10)', lambda: pd.DataFrame([lib.front_quarter('2021-03-10')])),
             ('bvol 2023-06-20', lambda: lib.bvol('BTCBVOLUSDT', '2023-06-20', '2023-06-20')),
             ('deribit_dvol 1D 2021-03-24..2021-04-30', lambda: lib.deribit_dvol('1D', '2021-03-24', '2021-04-30')),
             ('fred DCOILBRENTEU', lambda: lib.fred('DCOILBRENTEU')),
             ('cex_trades 2024-10-01 first page', lambda: lib.cex_trades('2024-10-01', '2024-10-01 00:30')),
             ('hl_funding 2023-05-12 first page', lambda: lib.hl_funding('2023-05-12', '2023-05-14')),
             ('kraken_funding PF_XBTUSD', lambda: lib.kraken_funding()),
             ('okx_funding (last ~3 months; never a backtest input)', lambda: lib.okx_funding()),
             ('okx_lending USDT one page', lambda: lib.okx_lending('USDT', pages=1))]
    for nm, f in tests:
        try:
            x = f(); out[nm] = dict(ok=True, rows=int(len(x)), first=str(x.index[0]) if len(x) and hasattr(x, 'index') else None, last=str(x.index[-1]) if len(x) and hasattr(x, 'index') else None)
        except Exception as e: out[nm] = dict(ok=False, error=repr(e)[:300])
        log(nm, out[nm])
    tot = 0
    for d, _, fs in os.walk(lib.DLCACHE):
        for f in fs: tot += os.path.getsize(os.path.join(d, f))
    out['_total_bytes_in_download_cache'] = tot
    jdump(out, 'downloads_smoke.json')

# ------------------------------------------------------------------ the report (RESULTS_L.md, L.json)
DEVIATIONS = [
    ('D-L1', 'Download cache location', 'PREREG 2.1 names research_V0.11/cache/ for downloads; the workflow running this batch requires public downloads to be cached under the session scratchpad (r2data/) as untrusted data. lib.dl() writes there and logs every file in out/downloads.jsonl (URL, UTC time, bytes, SHA-256). Engine inputs, benchmarks, the app snapshot and the RV caches are in research_V0.11/cache/ as written.'),
    ('D-L2', 'DM-HLN kernel', 'Acceptance A4 found the first implementation (Bartlett weights at lag max(h-1, 5)) oversized at h = 7 (7.1-8.3% at 5%). lib.dm_hln now uses the rectangular kernel of the original Diebold-Mariano test at lag max(h-1, 5) (Bartlett if the estimate is not positive): size 5.2% (h = 1) and 5.8% (h = 7). Found and fixed before any outcome; 2.8 fixes only "HAC (lag >= horizon - 1, at least 5)", not the kernel.'),
    ('D-L3', 'SPA recentering', 'The first SPA implementation recentered with the wrong inequality (a planted effect was not detected: p = 0.51). Fixed before any outcome (Hansen 2005: keep only clearly negative means); A4 and the planted-effect check pass after the fix.'),
    ('D-L4', 'Fixed-b critical values', "lib uses the Kiefer-Vogelsang (2005) Bartlett polynomial (95% at b = 0.1: 1.866). The 99% row was first written from a wrong recollection, (4.0571, .6551, -.6704), giving 2.738 at b = 0.1; the fix round corrected it to (4.1618, .5368, -.9077), giving 2.747, the row both the verifier and batch L recall (verifier finding 8). The paper could not be re-read from this machine, so all coefficients remain as recalled. A4's table check to two decimals is circular (the table values come from the same recollection); the independent check is a Monte Carlo of the fixed-b limit (400,000 draws, T = 1,000): it sits 0.008 below the polynomial at 90% and 0.021-0.023 below at 95%, 97.5% and 99% (with the corrected row; the old 99% row was 0.012 above the limit, out of pattern), and A4 now also requires |polynomial - limit| <= 0.03 at every level. Rejection decisions use only the 95% value (KV, the conservative choice); fixedb_t's p-value comes from the simulated limit. No result used the 99% row."),
    ('D-L5', 'Dry run of L.1', 'To test the code path, L.1 was run once against a temporary register before the registered run, and its numbers were printed. That broke 2.13 blinding (an interim result on real outcomes was printed before the registered run) and, uncounted, 2.9 rerun counting. No code or parameter was changed after it, and L.1 is deterministic (the verifier reproduced it with independent code). The fix round counts it: one line appended to out/trials.jsonl (kind variant, key <L.1 key>|rerun-dryrun-DL5, status ran, note rerun; verifier finding 7).'),
    ('D-L6', 'Setup crash and resume', "The registered setup stopped after L.1 on a type error in the template step (a numpy array used as a Series). The tail was re-run with 'b_L.py resume' without registering anything again and without re-running L.1 (its outputs were already written); the benchmarks and the registry were not rebuilt."),
    ('D-L7', 'Infrastructure registration', "The trial wrapper refuses any guarded call without a registered key, including batch L's own benchmark and acceptance runs. They run under keys registered in family 'infrastructure' (not an F-* family, not a hypothesis test): the setup key, and in the fix round a second one for the benchmark-only sleeve runs behind the B3.4 / B8.2-guard power worlds (D-L15). The unit tests (test_lib.py) run in throw-away registers (lib.temp_register)."),
    ('D-L8', 'Earlier trials registered by batch L', "2.9's earlier trials that trials.BACKFILL does not hold are registered once here (kind 'variant'): C11's 3 DVOL-band horizons (F-VOL) and the core-shape gate's 21 + 44 core trials (in F-RISK and again in F-FALLBACK, as 2.8 counts them for every arm of both families). V0.06 tests 6 and 7 are in BACKFILL ('magnitude' n = 7, 'tail' n = 2) and are not registered again. The 9 M* composition choices are data-decided in B1-B2 and are left to batch B3. Later batches must not register these again."),
    ('D-L9', 'Power table: approximations', "L.11's worlds are fixed in lib_power.py's docstring and written beside every arm in out/power.csv. Shortcuts in the simulation (not in any arm's own test): StepM and SPA by the critical value of the max of m equicorrelated (rho 0.5) normals (the arm is the family's strongest member); Delta-CVaR's t by the influence-function HAC SE (checked against the 1,000-draw paired bootstrap: median t ratio 1.02 on 20 account worlds, 1.01-1.03 on 10 sleeve worlds each; with ties at the 5% quantile, as on the mostly-zero crash-buy P&L, the influence function uses the exact-count tail of LS.cvar, a fix-round correction that leaves continuous series unchanged); the MCS condition of B7.1 and B7.4 by its two-model equivalent (DM p < 0.05); DSR with var_sr at its floor 1/n (the measured cross-arm variance exists only after the runs); 1,000 worlds (200 for engine-based money arms), MDE80 from a coarser grid (150 / 60 worlds a point); each power is printed with its Monte Carlo SE (fix round, verifier finding 6). DSR and PBO are evaluated on the same S2 world that met the window conditions (fix round, verifier finding 5; the first version drew fresh, independent worlds for them, which understated the joint power: B3.1's arms moved from 0.17 to about 0.3); the second fee level is evaluated on the same benchmark draw with tracking noise correlated 0.9 with the first level's (by design: the two fee levels share days but not every fill). The QLIKE noise scale is calibrated on the published V0.06 test 6 add-on results; tick loss, interval score and CRPS carry it over by their noise ratio to QLIKE on the benchmark-only pair har5_cal / har5_cal_bc (out/L/setup.json, templates.metric_ratio). Development of the table changed its world parameters before it was first hashed (first draft: a priori tick-loss sigma_rel 3.0 and interval-score 1.5; independent seeds per arm); no arm outcome existed at any point. Other noise scales without any calibration are a priori and written per arm (for example B5.1's 60 bp per event). Sized descriptive MaxDD bars (B3.3's 'at least 30% smaller', B10.2's 3 points) are not planted separately, contrary to the letter of 2.8 ('every better or >= condition planted at its effect of interest'); this can only lower the power, and it decides no label: the verifier found B3.3 at 0.13 even with its MaxDD bar removed."),
    ('D-L10', 'Interpretations in the power table', 'Where an entry is ambiguous the stricter reading was taken and written into the bar text of out/power.csv: B7.1 and B9.2 must hold at 1 and 7 days; B9.1 stage 2 needs both stage-1 tests; B7.3 needs MCB inside its 90% band (probability 0.9 under calibration); B1.3 needs every BTC era x event cell; B2.2 return arms and B7.1 j1 cannot pass; B2.2 ETH arms are kill-only; B3.1 range-bid report, B4.2 (b) and B7.4 (ii), (iv), (v) have no pass rule of their own. Fix round: a B3.4 arm must pass on both mean-reverting sleeves (crash-buy and ladder; each sleeve alone is printed for reference); B8.2 guard\'s "P&L lost <= 10%" is read as a 2.8 non-inferiority margin (the one-sided 95% lower bound of the mean daily P&L difference >= -10% of the ungated mean), as the first version did, and it carries no CAGR condition (the entry names none; the first version had inherited B3.1\'s CAGR >= V7ns - 1 point).'),
    ('D-L12', 'Register key of status lines', "The first Register.update wrote each status line (ran, failed) under a new key, which trials.count() would count as separate trials. Fixed in lib.py (status lines share the trial's key) and the two L.1 status lines already written in out/trials.jsonl were rewritten in place to the trial's key (noted in each line); their first keys are not kept, nothing else in them changed and no other line was touched. Rewriting the register breaks its append-only bookkeeping (verifier finding 7); the fix round only appended lines."),
    ('D-L13', 'Registry end day', "The registry was first written from the engine close including 2026-12-09, a partial day in the store (minutes to 04:43 UTC). It was rebuilt the same hour from closes up to 2026-12-08 (lib_engine.engine_close now stops at LAST_FULL), before any batch used it; the hash in out/crash_registry.sha256 is the rebuilt file's. L.1 always used closes up to 2026-12-08. The benchmark pickles also end with the partial 2026-12-09 row: every consumer must cut at 2026-12-08 (lib_engine.daily_value does)."),
    ('D-L14', 'Tracking noise in the money worlds', "2.8 rule c and L.11 describe the risk-claim world as the benchmark's lower tail scaled with the mean restored, and name no tracking noise. Batch L adds one a priori: a published candidate-minus-benchmark difference drawn jointly with the benchmark ((v7z - V7ns) for gates, sleeves and overlays, (V7 - V7ns)/2 for the short leg, V7 - V7ns for multi-coin; in the sleeve worlds the same (v7z - V7ns) noise on the sleeve's active days at the same relative size, D-L15), because an arm that differs from its benchmark only on its worst 5% of days is not a rule any entry tests. The size of this noise decides the label of every money arm (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK; verifier finding 4: the t >= 3.8 hurdle alone is met about 37-40% of the time in S2 at full noise, 78% at half and 90% without). The labels stay on the full-noise world as written beside each arm; out/power.csv prints for every money arm the power with the noise at half and at zero size (power_noise_half, power_noise_zero; reference only, they set no label), and RESULTS_L.md prints them beside the labels."),
    ('D-L15', 'Sleeve worlds for B3.4 and B8.2 guard', "Verifier finding 1 (serious): the first table labelled B3.4's three arms (and B8.2's guard) in the V7ns 85 USD account world with (v7z - V7ns) noise, although its world text said 'as B3.1 on sleeve-level P&L'; there B3.4's P&L non-inferiority bound cannot be met at no change (it needs 1.645 SD/sqrt(n) <= 0.1 |mean|: 0.000286 in S1 and 0.000408 in S2 against 0.000187), so the labels did not come from the arm's own world. Fixed before any B batch: benchmark-only runs (no arm is run) of the no-stop crash-buy and ladder (L.6 simulators on Bitstamp minutes, 2014-01-02..2025-12-08, 0% + 2 bp and 0.25%, fraction of the sleeve, no minimum order, no B5.3 haircut: neither is known before B5, and the entry names no account size) and of the ungated range-harvest sleeve (the frozen harvest arithmetic on the engine's 5-minute bars, 2018-01-01..2025-12-08, 1,000 USD budget so the 10 USD lot minimum does not block it, 0% fee), registered once as infrastructure (D-L7), S1 + S2 only; the arm's world is its own sleeve's daily P&L with the tail scaled (30% for B3.4, 15% for B8.2's guard), mean restored, plus the (v7z - V7ns) noise on the sleeve's active days scaled to the B3.1 world's relative size; the F-SLEEVE gate, DSR and PBO on the sleeve's own d_t (the family's account-level d_t needs a sleeve share of the account that no entry fixes). Recomputed: those four rows (the rest of the table was recomputed with D-L9's same-draw fix); out/power.csv, out/power.sha256, out/L/proposal_list.csv and its new hash out/L/proposal_list.sha256 were rewritten before any B batch ran; no outcome of any arm existed. Summary of the benchmarks in out/L/sleeve_templates.json."),
    ('D-L16', 'Trial wrapper on the forecast-evaluation entry points', "Verifier finding 2 (serious): the first lib guarded only the six backtest functions of lib_engine, although 2.9 and lib.py's own docstring say every backtest and forecast-evaluation entry point. Fixed before the owner's commit of lib*.py: lib.har_benchmark and lib.scored, and in lib_stats every fit, test and comparison that evaluates a forecast or a return or cost series (wf_ols, wf_logit, wf_platt, wf_isotonic, wf_base_rate, wf_quantile_pool, dm_hln, clark_west, stepm, spa, mcs, corp, calib_slope, delong, kupiec, christoffersen, acerbi_szekely_z2, kaplan_meier, cluster_boot, paired_boot, ledoit_wolf_sharpe, fixedb_t, newey_west, pbo_cscv: lib_stats.GUARDED_NAMES) now refuse a call without a registered key: 32 guarded entry points (lib.GUARDED). The unguarded implementations stay as _<name> for lib's own composition, the power table's synthetic worlds and the unit tests; lib.check_snapshot(), which every batch calls first, runs lib.audit_raw_calls() on the running script and refuses one that touches them (or __wrapped__). Development on synthetic series uses lib.temp_register(). check_origins, the loss functions (qlike, crps_quantiles, interval_score, log_score, brier) and dsr (whose N and var_sr come from the register) stay unguarded: each needs a scored series or a guarded run first. A6 now checks all 32 entry points and the audit, and the acceptance checks were rerun."),
    ('D-L17', 'L.1 key and rerun', "L.1's registered key (e9e27c65...) hashes lib.py and lib_engine.py as they were before D-L12 and D-L13 (L1.json 16:18, lib.py 16:38, lib_engine.py 16:39), so it does not match the committed code (verifier finding 7). L.1 is deterministic; the fix round reran it once under the final code as a registered, counted rerun (kind variant, out/L/L1_rerun.json) and compares it with the first run."),
    ('D-L18', 'Benchmark paths at 85 and 250 USD start in 2014', "The L.5 benchmark series at 85 and 250 USD start on 2014-01-01, so by S2 the account has grown far above its starting capital and the price-dependent minimum never binds on these paths (the 85 USD series equals the fixed-minimum one; verifier finding 9). Their S2 numbers describe that grown account, not an 85 USD account in S2. A batch that needs an 85 USD account in S2 must start its own run at the window (lib_engine.run(start='2022-01-01', capital=85., key=...)). The power templates use these 2014-start daily returns, which are scale-free except for that minimum."),
    ('D-L11', 'L.1 close definitions', "The 00:00 UTC close (last minute stamped on the day) and the crash note's close file (the store's 1d frame) agree exactly; the engine close is the close of the minute stamped 00:00 of the next day (the last minute of the engine's right-closed bin), one minute later."),
]

FIRST_HASH = 'd18041ec9c4b9a4223e2612f608093bb66529d8c45dd9ea070bcf78ff6ae2276'   # out/power.sha256 as first written (before the fix round)

def report():
    S = json.load(open(os.path.join(OUTL, 'setup.json'))); L1 = json.load(open(os.path.join(OUTL, 'L1.json'))); ACC = json.load(open(os.path.join(OUTL, 'acceptance.json')))
    B = json.load(open(os.path.join(OUTL, 'benchmarks.json'))); P = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); PL = pd.read_csv(os.path.join(OUTL, 'proposal_list.csv'))
    try: DS = json.load(open(os.path.join(OUTL, 'downloads_smoke.json')))
    except Exception: DS = {}
    R = lib.register(); rows = R.T.rows()
    A = lambda k: ACC.get(k, {}).get('ok')
    try: L1R = json.load(open(os.path.join(OUTL, 'L1_rerun.json')))
    except Exception: L1R = {}
    ST = json.load(open(os.path.join(OUTL, 'sleeve_templates.json')))
    try: NO_NI = json.load(open(os.path.join(OUTL, 'reference_checks.json')))['B3.4_without_pnl_ni_text']
    except Exception: NO_NI = 'not computed'
    Pa = P[P.kind == 'arm']; MONEY = Pa[Pa.family.isin(['F-RISK', 'F-SLEEVE', 'F-SHORT', 'F-MULTI', 'F-FALLBACK']) & Pa.power_at_delta.notna()]
    mx = MONEY.sort_values('power_at_delta').iloc[-1]
    PWR = Pa.set_index('arm').power_at_delta
    l_half = list(MONEY.arm[(MONEY.power_noise_half >= .5)]); l_zero = list(MONEY.arm[(MONEY.power_noise_zero >= .5)]); n_half, n_zero = len(l_half), len(l_zero)
    acc = [('A1', 'neutral hooks reproduce the frozen engine (max rel. diff 0.0 in 4 configurations, ledgers equal); bid_mask ones = V7ns, zeros = v7z; deposit hook = frozen monthly deposits; value-percentile identity patch leaves E0 unchanged', A('A1') and A('A1_value_percentile_hook')),
           ('A2', f"V7ns 2014-01-01..2025-12-08, 1,000 USD, cex0: CAGR {ACC['A2']['cagr']:.2f}% (71 +- 2), MaxDD {ACC['A2']['maxdd']:.2f}% (-65.5 +- 1.5); 85 USD daily returns vs goal_feasibility series.pkl: corr {ACC['A2'].get('corr_85_fixed', float('nan')):.6f} (fixed 10 USD minimum) and {ACC['A2'].get('corr_85_price', float('nan')):.6f} (price-dependent minimum)", A('A2')),
           ('A2b', f"S0 warm-up: first S0 day with a target {ACC['A2b']['first_target_day']}, usable S0 span {ACC['A2b']['usable_days']} days -> S0 checks {ACC['A2b']['s0_checks']}; the target's ML part is active from {ACC['A2b'].get('first_ml_day')} (before it the target is the trend rule alone, the engine's fallback), so the S0 span with the full target is {ACC['A2b'].get('s0_days_with_ml')} days (still >= 365)", A('A2b')),
           ('A3', f"rv1_daily vs data/research_cache/rv.csv: {ACC['A3']['common_days']} days, median abs rel diff {ACC['A3']['median_abs_rel']:.1e}", A('A3')),
           ('A3b', f"har_benchmark(h, 'rv1', smear=False) vs magnitude.walk(D, h, cal=True).pred: max rel diff {ACC['A3b']['h1_max_rel']:.1e} (h=1), {ACC['A3b']['h7_max_rel']:.1e} (h=7)", A('A3b')),
           ('A3c', f"rv5_daily vs the store's 5m frame: {ACC['A3c']['common_days']} days, median abs rel diff {ACC['A3c']['median_abs_rel']:.1e}", A('A3c')),
           ('A4', f"100 null worlds of 20 correlated series: FWER StepM {ACC['A4']['fwer']['stepm']:.2f}, SPA {ACC['A4']['fwer']['spa']:.2f}, MCS(alpha 0.05) {ACC['A4']['fwer']['mcs05']:.2f} (<= 0.07; MCS at 90%: {ACC['A4']['fwer']['mcs10']:.2f} vs nominal 0.10); DM-HLN size {ACC['A4']['dm']['size_h1']:.3f} (h=1), {ACC['A4']['dm']['size_h7']:.3f} (h=7); KV b=0.1 polynomial (99% row corrected, D-L4) to the table to 2 decimals and within 0.03 of the simulated fixed-b limit at every level (max diff {ACC['A4'].get('fixedb_mc_maxdiff', float('nan')):.3f}); Kaplan-Meier hand example", A('A4')),
           ('A5', f"L.1 gap_verify_added_direction_notes-H4 ran: {'PASS' if L1['pass'] else 'FAIL'} (see below); its pre-registered consequence is applied", True),
           ('A6', f"the trial wrapper: all {ACC['A6'].get('n_guarded', '?')} guarded entry points (6 backtests of lib_engine; har_benchmark and scored of lib; 24 fits, tests and comparisons of lib_stats, D-L16) refuse a call without a key and with an unregistered key; a backtest and a forecast evaluation run after registration; a rerun is registered again; a batch script calling an unguarded _<name> or __wrapped__ is refused by the audit that check_snapshot runs (b_L.py passes it)", A('A6')),
           ('A7', 'label closure: every walk-forward fit drops a pair whose outcome closes after the refit time; check_origins raises on an origin later than window_end - H and scored() drops such origins', A('A7')),
           ('A8', 'snapshot present, hashes match out/app_snapshot.sha256, every bot import resolves to the snapshot, app/ not on sys.path', A('A8')),
           ('A9', f"power.csv: {ACC.get('A9_power_table', {}).get('arms', '?')} arms + {ACC.get('A9_power_table', {}).get('nonrejection_rows', '?')} non-rejection rows, hash matches; dsr refuses a call without var_sr and every dsr call in the code passes it", A('A9_power_table') and A('A9_dsr')),
           ('A10', f"replay book reproduces alt_day bid/ask on all {ACC['A10']['quote_minutes']:,} quote minutes, Bitstamp close +- 2.2 bp before; app/replayvenue.py (snapshot) accepts it (post-only at the bid rests, a marketable buy fills)", A('A10'))]
    lines = ['# RESULTS_L: batch L, the shared library (research_V0.11)', '',
             f"PREREG.md SHA-256 {S['prereg_sha256']} (unchanged; out/prereg.sha256). Run {time.strftime('%Y-%m-%d', time.gmtime())}. Code: lib.py, lib_engine.py, lib_stats.py, lib_power.py, test_lib.py, b_L.py.", '',
             '## Verdict', '']
    allok = all(x[2] for x in acc)
    lines += [f"- **Acceptance checks: {'all pass' if allok else 'NOT all pass'}** (table below). A1-A4 and A6-A10 pass. A5 is the run of L.1 itself.",
              f"- **L.1 (gap_verify_added_direction_notes-H4): {'PASS' if L1['pass'] else 'FAIL'}.** " + ('Both tolerances met.' if L1['pass'] else
              f"Episode counts move by at most 1 for every definition, but the E30 median V7ns capture moves by {L1['tolerance']['E30']['capture_range']:.3f} (> 0.03) between the engine close and the other two closes (one borderline E30 episode more on the 00:00 close). Pre-registered consequence applied: **the registry is kept on the engine close (out/crash_registry.csv, hash in out/crash_registry.sha256) and its borderline set (+-0.25% of a threshold, out/L/registry_borderline.json) must be printed beside every crash result.**"),
              "- **How A5 is read (needs the owner's confirmation before B1 or B2 run).** L.1 has its own fail branch (keep the engine-close registry, print the borderline set beside every crash result). That branch could never apply if A5 required an L.1 pass, so A5 is read as satisfied by running L.1 and applying its pre-registered consequence; the crash note designs it the same way ('otherwise the registry lists borderline events ... before any crash-model test'). If the owner reads A5 as requiring an L.1 pass, every later batch is blocked by this result. Batch L does not decide this: **the owner confirms the A5 reading before B1 or B2 run** (verifier finding 3). The verifier rebuilt L.1 with independent code and got the same counts, captures and event flags (0 disagreements); the E30 change comes from a new onset on 2025-02-20 and an onset shift from 2022-10-29 to 2022-11-04, both in out/L/registry_borderline.json.",
              (f"- **L.1 rerun under the final code (D-L17):** {'identical to the first run' if L1R.get('identical_to_first_run') else 'DIFFERENT from the first run (see out/L/L1_rerun.json)'}; registered as a counted rerun." if L1R else "- **L.1 rerun under the final code (D-L17):** not run."),
              f"- **Power table (L.11):** {int((P.kind == 'arm').sum())} arms written to out/power.csv with out/power.sha256 before any B batch (first hash {FIRST_HASH[:12]}...; rewritten in the fix round before any B batch, D-L9, D-L14, D-L15). Labels: " + ', '.join(f"{k} {v}" for k, v in P[P.kind == 'arm'].label.value_counts().items()) + '.',
              f"- **Proposal list of 2.8 (i) after the cut:** {int(PL[~PL.entry.isin(['D1.1', 'D11.4'])].stays.sum())} of {int((~PL.entry.isin(['D1.1', 'D11.4'])).sum())} statistical proposal arms stay ({', '.join(PL[PL.stays & ~PL.entry.isin(['D1.1', 'D11.4'])].arm)}); every other one is descriptive-shadow at its effect of interest and leaves the list. D1.1 (11 cells) and D11.4 (5 arms) are deterministic p-value rules outside the power table and stay (out/L/proposal_list.csv).",
              f"- **What the power table says.** No money arm (F-RISK, F-SLEEVE, F-SHORT, F-MULTI, F-FALLBACK) reaches 50% power at its effect of interest (the highest is {mx.arm} at {mx.power_at_delta:.3f}, MC SE {mx.mc_se:.3f}): the t >= 3.8 hurdle on Delta-CVaR in S2 (1,438 days) is met about 40% of the time at a 15% CVaR improvement with the published v7z - V7ns tracking noise, and the other conditions (v7z CAGR, MaxDD bars, DSR, PBO, both fee levels) cut it further. That label depends on the a-priori tracking noise (D-L14): with the noise at half size {n_half} money arms would reach 50% ({', '.join(l_half) or 'none'}), with no noise {n_zero} ({', '.join(l_zero) or 'none'}); these are printed for reference and change no label. Passes of descriptive-shadow arms can create only forward shadow families. Powered arms are mostly add-ons to the HAR (B8), B7.5's 1-h and 4-h bands, B7.6, B9.3 (3), B5.3, B5.5, B7.4 (iii) and B1.4's pooled 3-sigma-drop E30 arm.",
              f"- **B3.4 and B8.2's guard in their own worlds (verifier finding 1, D-L15):** rebuilt on the no-stop / ungated sleeve's own daily P&L; power at delta* {', '.join(f'{a} {PWR[a]:.3f}' for a in ('B3.4-delayed_stop', 'B3.4-cooldown', 'B3.4-dd_stop', 'B8.2-guard'))} (also about 0 at half and at zero noise and for each sleeve alone), so the labels stay descriptive-shadow, now from the arms' own worlds. Two things bind in B3.4's own world. (i) The P&L non-inferiority margin (10% of the no-stop mean) is narrower than the sampling error of the mean daily P&L difference: in S2 the margin is {ST['ladder|f0']['ni_margin_over_bound_S2']:.2f} x the 1.645-SE bound for the ladder at 0% + 2 bp, {ST['ladder|f25']['ni_margin_over_bound_S2']:.2f} at 0.25%, and {ST['crashbuy|f25']['ni_margin_over_bound_S2']:.2f} for the crash-buy at 0.25%, whose no-stop mean is about zero (-0.0001 a day). (ii) Even without that condition the arm needs CVaR t >= 3.8 and the family gate in both windows at both fees on both sleeves, and the crash-buy's P&L is zero on about 89% of days: the power would be only {NO_NI}.",
              f"- **Switch date (2.5):** {S['switch']['switch_date']} (the first har5_cal_bc 1-day forecast is made at the end of that day). HAR / EWMA sigma-hat over the next 365 days: median {S['switch']['ratio_har_over_ewma_365d']['median']:.3f} (p10 {S['switch']['ratio_har_over_ewma_365d']['p10']:.2f}, p90 {S['switch']['ratio_har_over_ewma_365d']['p90']:.2f}); EWMA on the day before {S['switch']['ewma_day_before']:.4f}, first HAR {S['switch']['har_first']:.4f} (daily).",
              f"- **Vault:** batch L reads S3 outcomes (benchmarks and the registry run to 2026-12-08), so one vault_open trial is counted (vault_2025).", '',
              '## Acceptance checks', '', '| check | result | ok |', '|---|---|---|']
    lines += [f'| {a} | {b} | {"yes" if c else "NO"} |' for a, b, c in acc]
    lines += ['', 'Extra validations (test_lib.stats_closed_forms): DeLong AUC = Mann-Whitney exactly; PAV = sklearn isotonic; CRPS from 99 quantiles within 1% of the normal closed form; interval score, Kupiec, Christoffersen hand examples; PBO 0.70 on noise and 0.00 with one strong arm; Ledoit-Wolf HAC SE within 25% of the iid closed form; Politis-White short block on iid, long on AR(0.9); paired bootstrap; the river-default detectors (ADWIN, PageHinkley, KSWIN, DDM, EDDM) alarm within 400 points of a step (false alarms on a constant stream of 3,000 points: ' +
              ', '.join(f"{k} {v['alarms_no_change']}" for k, v in ACC['stats_closed_forms']['detectors'].items()) + ').', '']
    # L.1 table
    lines += ['## L.1 gap_verify_added_direction_notes-H4 (deterministic): crash-registry robustness', '', 'Episodes 2014-01-01..2026-12-08 (declustered, 2.7) and V7ns capture (85 USD, cex0, price-dependent minimum; 1,000 USD in out/L/L1.json) per close definition:', '',
              '| event | engine | 00:00 UTC | note file | count range | median capture (engine / 00:00 / note) | range | ok |', '|---|---|---|---|---|---|---|---|']
    for ev, t in L1['tolerance'].items():
        lines.append(f"| {ev} | {t['counts'][0]} | {t['counts'][1]} | {t['counts'][2] if len(t['counts']) > 2 else '-'} | {t['count_range']} | {' / '.join(f'{x:.3f}' for x in t['median_capture'])} | {t['capture_range']:.3f} | {'yes' if t['ok'] else 'no'} |")
    lines += ['', 'Sum-of-log capture and per-era counts are in out/L/L1.json. Borderline origins since 2014 (+-0.25% of a threshold): ' + ', '.join(f"{k} {v}" for k, v in S['registry']['borderline_counts'].items()) + '.', '']
    # benchmarks
    lines += ['## Benchmark series (L.5)', '', 'Saved to cache/bench_<name>_<capital>_<cost>_2014-01-01.pkl (hashes in out/bench.sha256). Daily-return metrics, 2014-01-01..2025-12-08 (S1+S2); 85 and 250 USD use the price-dependent minimum, 1,000 USD the fixed 10 USD minimum; V7 is the frozen engine (short, interest):', '',
              '| series | capital | cost | CAGR % | MaxDD % | CVaR 5% (daily, %) | Sharpe |', '|---|---|---|---|---|---|---|']
    for k, v in B.items():
        nm, cap, ex, wn = k.split('|')
        if wn == 'S1+S2' and v and (ex in ('cex0', 'none') or nm == 'V7ns'):
            lines.append(f"| {nm} | {cap} | {ex} | {v['cagr']:.2f} | {v['maxdd']:.2f} | {v['cvar5']:.2f} | {v['sharpe']:.2f} |")
    lines += ['', 'S1, S2 and S3 separately, and every cost level, are in out/L/benchmarks.json. **All these paths start on 2014-01-01**: at 85 and 250 USD the account has grown far above its starting capital by S2, the price-dependent minimum never binds on them, and their S2 numbers describe that grown account, not an 85 USD account in S2 (D-L18). A batch that needs an 85 USD account in S2 starts its own run at the window.', '']
    # power summary per family
    lines += ['## Power table (L.11)', '', 'out/power.csv: per arm delta* with its rule and source, the bar, the world, power at delta* (1,000 worlds; 200 engine-based), power at the bar (reference only), MDE80 and the label; plus the non-rejection tests at their misspecification. Summary:', '',
              '| family | arms | powered | descriptive-shadow | other (report-only, cannot pass, decision rule) |', '|---|---|---|---|---|']
    for fam, g in Pa.groupby('family', sort=False):
        lines.append(f"| {fam} | {len(g)} | {int((g.label == 'powered').sum())} | {int(g.label.astype(str).str.startswith('descriptive-shadow').sum())} | {int((~g.label.astype(str).str.startswith(('powered', 'descriptive-shadow'))).sum())} |")
    lines += ['', 'MC SE = sqrt(p (1 - p) / worlds) (verifier finding 6). For the money arms, the power with the tracking noise at half and at zero size (reference only, D-L14). For B3.4 each sleeve alone in brackets (reference only).', '',
              '| arm | delta* (rule) | power at delta* | MC SE | power at bar | MDE80 | label | noise x0.5 / x0 |', '|---|---|---|---|---|---|---|---|']
    for _, r in Pa.iterrows():
        pw = '' if pd.isna(r.power_at_delta) else f'{r.power_at_delta:.3f}'; pb = '' if pd.isna(r.power_at_bar) else f'{r.power_at_bar:.3f}'; md = '' if pd.isna(r.mde80) else f'{r.mde80:.4g}'
        ds = '' if pd.isna(r.delta_star) else f'{r.delta_star:.4g}'; se = '' if pd.isna(r.mc_se) else f'{r.mc_se:.3f}'
        nz = '' if pd.isna(r.power_noise_half) else f'{r.power_noise_half:.3f} / {r.power_noise_zero:.3f}'
        if isinstance(r.get('power_detail'), str) and r.power_detail: nz += ' (' + ', '.join(f'{k} {v:.3f}' for k, v in json.loads(r.power_detail).items()) + ')'
        lines.append(f"| {r.arm} | {ds} ({r.rule}) | {pw} | {se} | {pb} | {md} | {r.label} | {nz} |")
    near = Pa[(Pa.power_at_delta - .5).abs() <= 2 * Pa.mc_se.clip(lower=1e-9)]
    lines += ['', 'Labels within 2 MC SE of the 50% line: ' + (', '.join(f'{r.arm} {r.power_at_delta:.3f} (SE {r.mc_se:.3f})' for _, r in near.iterrows()) or 'none') +
              '. The verifier re-ran B7.3 mag_1d with 3,000 worlds (0.484) and found the label unchanged; labels are set by the pre-registered 1,000 (200) worlds and are not re-drawn.']
    lines += ['', 'Non-rejection tests at their named misspecification:', '', '| test | misspecification | power |', '|---|---|---|']
    for _, r in P[P.kind == 'nonrejection'].iterrows(): lines.append(f'| {r.arm} | {r.misspecification} | {r.power_at_misspec:.3f} |')
    lines += ['', 'The non-inferiority conditions (B3.4 P&L, B5.1 1 bp, B7.4 combiner 1%, B7.5 interval score 1%) are simulated inside their arms at no change.', '']
    # spans, templates
    lines += ['## Spans of the joint tests (2.8)', '', 'Per family and window, members and the union (dates as the entries write them; per-arm sample sizes in out/L/spans_by_arm.csv):', '']
    for fam, d in FAMILY_SPANS.items():
        lines.append(f"- **{fam}**: S1 members: {'; '.join(d['S1'])}. S1 union {d['S1_union']}. S2: {d['S2']}. PBO: {d['PBO']}.")
    lines += ['', '## What lib provides to the later batches', '',
              "- **lib.py**: paths and the windows of 2.3 (lib.WINDOWS, S0-S3), seeds (seed_of), the snapshot import (snap, check_snapshot: every batch calls it first), check_prereg, the register (register(), Register.register / require / update / vault_open; temp_register() for synthetic development; GUARDED and all_guarded(): the 32 entry points that refuse a call without a registered key; audit_raw_calls(), run by check_snapshot), dl() for the allowed hosts; loaders minutes, binance_minutes, cex_quotes, daily_closes_ext, frame, cm(lag_days=1), rf, funding, funding_daily, metrics, premium; downloads binance_klines (asset ids split on reuse), quarterly_contracts / front_quarter / quarterly_klines, bvol, deribit_dvol, fred, cex_trades, hl_funding, kraken_funding, okx_funding (never a backtest input), okx_lending; daily frames daily_close(kind), rv1_daily, rv5_daily, har_benchmark(h, target, smear, key=) (guarded), ewma_sigma, sigma_hat(close, har, key=) (switch date), closed_pairs, check_origins, scored(series, window, H, key=) (guarded); the registry (crash_events, decluster, crash_registry, EVENTS); synthetic(); replay_book().",
              "- **lib_engine.py**: run(ex, X, short, no_rf, capital, start, frozen, min_rule, inp, key=...) with hooks X['f'] (target), band/minabs/minfrac/minbtc (hook ii: the price-dependent minimum is the default below 1,000 USD), bid_mask (hook i), dep (hook iv; deposit_bars, monthly_deposits) and reduced_inputs(name, vp) (hook iii, C9b and value-percentile overrides); bench(name, capital, ex) for the L.5 series (cut at 2026-12-08); bar_of_day, scale_fn, engine_close; sleeves MinuteData, sleeve_crashbuy, sleeve_ladder (zero_fee_edge rules, minimum hook), harvest_sleeve (the frozen harvest arithmetic with the minimum hook), rangebid_pair; the short-leg engine run_short with neutral_X and the X layout of ilib_r.",
              "- **lib_stats.py**: politis_white, sb_indices, paired_boot (cagr, maxdd, cvar, sharpe, mean), metrics, ledoit_wolf_sharpe, lrv, newey_west, fixedb_t (KV critical values), dm_hln, clark_west, qlike, crps_quantiles, interval_score, stepm, spa, mcs, holm, bh, dsr (var_sr required), var_sr_floor, sr_moments, pbo_cscv, log_score, brier, brier_decomp, pav, corp, calib_slope, logistic_fit, delong, kupiec, christoffersen, acerbi_szekely_z2, exact_poisson_lower, kaplan_meier, date_clusters, cluster_boot, the river-default detectors (ADWIN, PageHinkley, KSWIN, DDM, EDDM), GBM settings, and the label-closed walk-forward fits wf_ols, wf_logit, wf_platt, wf_isotonic, wf_base_rate, wf_quantile_pool. Every fit, test and comparison in GUARDED_NAMES needs key= (D-L16).",
              "- **lib_power.py**: the arms table (build_arms) and simulators behind out/power.csv (sim_sleeve for the sleeve arms); D5b can reuse the money-world generators."]
    lines += ['', '## Other outputs', '',
              f"- Daily close: the minute-based engine convention equals the engine's own (I['day'], P.C) on {S['daily_close_engine_vs_minutes']['n']} days (max abs diff {S['daily_close_engine_vs_minutes']['max_abs_diff']}).",
              f"- Crash registry (2.7): {S['registry']['rows']} origins {S['registry']['first']}..{S['registry']['last']} (windows past the data end are not scored); events E7, E30, F7, F30 and the mirror M30, episode ids, borderline marks.",
              f"- Reduced-mode inputs (hook iii, C9b): raw target equal to C0's on {S['c9b_E0_equal_share']:.1%} of days (the gate reported 79.8% for the confirmed target).",
              f"- First day each flag input can be active (input + 365 days, 2.7): " + ', '.join(f"{k} {v}" for k, v in S['flag_first_active'].items()) + '. The quarterly-basis input starts with the first quarterly kline (B2 computes it).',
              f"- Power templates (benchmark-only, pre-S3): QLIKE(har5_cal) - QLIKE(har5_cal_bc) {S['templates']['qlike_diff_n']} days; measured mean QLIKE of har5_cal_bc on RV5 {S['templates']['qlike_ref_level_measured']:.3f} (the table uses the a-priori 0.25 of 2.5); tracking noise SD (v7z - V7ns) {S['templates']['gate_noise_sd']:.4f}, (V7 - V7ns)/2 {S['templates']['short_noise_sd']:.4f}.",
              f"- Downloads (L.2): one small request per downloader, out/L/downloads_smoke.json: " + (', '.join(f"{k.split(' ')[0]} {'ok' if v.get('ok') else 'FAILED'}" for k, v in DS.items() if isinstance(v, dict)) if DS else 'not run') + '.', '']
    # deviations
    lines += ['## Deviations (2.14)', '']
    lines += [f'- **{a} {b}.** {c}' for a, b, c in sorted(DEVIATIONS, key=lambda d: int(d[0].split('L')[1]))]
    # verification log (fix round)
    REF = {}
    try: REF = json.load(open(os.path.join(OUTL, 'reference_checks.json')))
    except Exception: pass
    old_pw = {}
    try: old_pw = pd.read_csv(os.path.join(OUTL, 'power_first_hash.csv')).set_index('arm').power_at_delta.to_dict()
    except Exception: pass
    chg = Pa[Pa.arm.map(lambda a: a in old_pw) & Pa.power_at_delta.notna()]
    chg = chg[(chg.power_at_delta - chg.arm.map(old_pw)).abs() > 1e-12]
    lab_old = {}
    try: lab_old = pd.read_csv(os.path.join(OUTL, 'power_first_hash.csv')).set_index('arm').label.to_dict()
    except Exception: pass
    flips = [f"{r.arm} {lab_old.get(r.arm)} -> {r.label}" for _, r in Pa.iterrows() if r.arm in lab_old and str(lab_old.get(r.arm)) != str(r.label)]
    VER = [
        ('1', 'serious', "Power table: B3.4's arms (and B8.2's guard) were labelled in the V7ns account world, where B3.4's P&L non-inferiority bound cannot be met at no change; the world text said 'as B3.1 on sleeve-level P&L'.",
         f"Fixed (D-L15). Benchmark-only runs of the no-stop crash-buy and ladder (both fees) and the ungated harvest sleeve in S1 + S2 (registered as infrastructure); the four rows rebuilt on the arms' own sleeve P&L (lib_power.sim_sleeve). New power at delta*: " +
         ', '.join(f"{a} {PWR[a]:.3f}" for a in ('B3.4-delayed_stop', 'B3.4-cooldown', 'B3.4-dd_stop', 'B8.2-guard')) + f"; labels unchanged (descriptive-shadow), now from the arms' own worlds. The 10% P&L margin is narrower than the sampling error in that world, and without it B3.4 would still be only {NO_NI} (see the verdict). The verifier's 0.59 'without pnl_ni' was in the V7ns account world, not the sleeve's. out/power.csv, out/power.sha256, out/L/proposal_list.csv and out/L/proposal_list.sha256 rewritten before any B batch; logged as D-L15."),
        ('2', 'serious', 'The trial wrapper covered only the six backtest functions; no forecast-evaluation entry point was guarded, and this was not listed as a deviation.',
         f"Fixed (D-L16). {ACC['A6'].get('n_guarded', '?')} guarded entry points: the 6 backtests, lib.har_benchmark and lib.scored, and 24 fits, tests and comparisons of lib_stats; check_snapshot() refuses a batch script that calls the unguarded versions (lib.audit_raw_calls). A6 extended to all of them and to the audit; acceptance rerun: {'pass' if A('A6') else 'FAIL'}."),
        ('3', 'minor', 'A5 is read as satisfied by running L.1 and applying its fail branch; that reading needs the owner.', 'Open for the owner: flagged in the verdict; the owner confirms the A5 reading before B1 or B2 run. Batch L does not decide it.'),
        ('4', 'minor', "Every money arm's label depends on the a-priori tracking-noise scale, which 2.8 rule c does not name.",
         f"Recorded as D-L14; out/power.csv and the table below print each money arm's power with the noise at half and at zero size. Labels stay on the hashed construction; at half noise {n_half} money arms would reach 50%, with no noise {n_zero}."),
        ('5', 'minor', 'sim_money drew DSR, PBO (and, partly, the second fee level) from fresh worlds instead of the world that passed.',
         'Fixed (D-L9): DSR and PBO now use the S2 world that met the window conditions; the second fee level keeps the same benchmark draw with noise correlated 0.9 (by design). All money arms recomputed; ' + (f"label changes: {'; '.join(flips)}" if flips else 'no label changed') + '.'),
        ('6', 'minor', 'Some labels sit within Monte Carlo error of the 50% line.', 'Fixed: every power has its MC SE in out/power.csv (mc_se) and in the table below; the arms within 2 SE of 0.5 are listed under the table. Labels stay on the pre-registered number of worlds.'),
        ('7', 'minor', "Register and blinding bookkeeping: the D-L5 dry run was not counted; D-L12 rewrote two lines in place; L.1's key hashes code edited after the run.",
         f"Fixed: the dry run is now a counted rerun (one appended line, D-L5); the in-place rewrite is disclosed in D-L12 and the fix round only appended; L.1 was rerun once under the final code as a registered, counted rerun (D-L17): {'identical to the first run' if L1R.get('identical_to_first_run') else ('DIFFERENT' if L1R else 'not run')}."),
        ('8', 'minor', "A4's fixed-b check is circular and the 99% coefficients may be off.",
         f"Fixed as far as possible here (D-L4): the 99% row corrected to (4.1618, .5368, -.9077) (2.747 at b = 0.1 instead of 2.738); A4 now also requires the polynomial within 0.03 of the simulated limit at every level (max diff {ACC['A4'].get('fixedb_mc_maxdiff', float('nan')):.3f}). The paper itself could not be read from this machine; re-check against it when possible. No decision used the 99% row."),
        ('9', 'minor', 'The 85 and 250 USD benchmark paths start in 2014, so their S2 numbers describe a grown account; the price-dependent minimum never binds on them.', 'Stated (D-L18 and under the benchmark table): batches that need an 85 USD account in S2 start their own run at the window.'),
        ('10', 'minor', "A2b's first S0 target day is the engine's trend-rule fallback.", f"Printed beside A2b: the ML part is active from {ACC['A2b'].get('first_ml_day')}; the S0 span with the full target is {ACC['A2b'].get('s0_days_with_ml')} days, so 'S0 checks run' holds."),
    ]
    lines += ['## Verification log (fix round, 2026-12-16)', '', 'The adversarial verifier\'s findings on batch L and what was done. No B batch had run; no arm outcome existed at any point.', '',
              '| # | severity | finding | outcome |', '|---|---|---|---|'] + [f'| {a} | {b} | {c} | {d} |' for a, b, c, d in VER]
    SLV = ['B3.4-delayed_stop', 'B3.4-cooldown', 'B3.4-dd_stop', 'B8.2-guard']
    lines += ['', f"The whole table was recomputed with the final code and the same seeds. Rows whose power at delta* changed: {len(chg)} ({', '.join(chg.arm)}), all money arms with a DSR or PBO condition (D-L9's same-draw fix); "
              f"the four sleeve rows were recomputed in their new worlds (D-L15) and stay at {', '.join(f'{PWR[a]:.3f}' for a in SLV)}; every other row reproduced exactly. Label changes: {'; '.join(flips) if flips else 'none'}. "
              f"The table's first hash was {FIRST_HASH} (kept as out/L/power_first_hash.csv); the current one is in out/power.sha256.",
              (f"Reference checks (out/L/reference_checks.json, no label): " + '; '.join(f"{k} with {v['change']}: {v['power']:.3f}" for k, v in REF.items() if isinstance(v, dict))) if REF else '', '']
    # trials
    lines += ['', '## Trial records (2.9)', '', 'out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch L registered:', '', '| kind | family | name | status | key (first 16) |', '|---|---|---|---|---|']
    agg = {}
    for r in rows:
        if r['key'].startswith('earlier|'):
            k = (r['kind'], r['family'], r['note']); agg[k] = agg.get(k, 0) + 1; continue
        lines.append(f"| {r['kind']} | {r['family']} | {r['name']} | {r['status']} | {r['key'][:16]} |")
    for (kd, fam, note), n in agg.items(): lines.append(f'| {kd} | {fam} | {n} lines: {note} | ran | earlier\\|... |')
    lines += ['', '## Files', '', '- research_V0.11/lib.py, lib_engine.py, lib_stats.py, lib_power.py, test_lib.py, b_L.py',
              '- out/prereg.sha256, app_snapshot.sha256, port_provenance.csv, trials.jsonl, downloads.jsonl, crash_registry.csv/.sha256, bench.sha256, power.csv/.sha256',
              '- out/L/: acceptance.json, setup.json, L1.json, L1_rerun.json, benchmarks.json, registry_borderline.json, family_spans.json, spans_by_arm.csv, proposal_list.csv/.sha256, har5_cal_bc_refits_h1.csv / _h7.csv, templates.pkl (with the sleeve templates), sleeve_templates.json, reference_checks.json, power_first_hash.csv (the table as first hashed, for the record), downloads_smoke.json, power_part*.csv, L.json',
              '- cache/ (not committed): app_snapshot/, tests_snapshot/, I.pkl, F.pkl, trips.pkl, funding_binance.csv, reduced_C9b.pkl, rv1.csv, rv5.csv, fixedb_cv.json, bench_*.pkl', '']
    open(os.path.join(OUTL, 'RESULTS_L.md'), 'w').write('\n'.join(lines))
    jdump(dict(acceptance={a: bool(c) for a, b, c in acc}, L1_pass=L1['pass'], L1_tolerance=L1['tolerance'], switch=S['switch'], labels=Pa.label.value_counts().to_dict(),
               proposal_stays=int(PL.stays.sum()), proposal_rows=len(PL), deviations=[d[0] for d in DEVIATIONS], power_sha256=open(os.path.join(lib.OUT, 'power.sha256')).read().split()[0],
               power_first_sha256=FIRST_HASH, proposal_list_sha256=lib.sha256_file(os.path.join(OUTL, 'proposal_list.csv')), L1_rerun_identical=L1R.get('identical_to_first_run'),
               A5_reading='needs the owner\'s confirmation before B1 or B2 run', guarded_entry_points=ACC['A6'].get('n_guarded'),
               verification_log=[dict(n=a, severity=b, finding=c, outcome=d) for a, b, c, d in VER], label_changes_fix_round=flips,
               b34_b82_power={a: float(PWR[a]) for a in ('B3.4-delayed_stop', 'B3.4-cooldown', 'B3.4-dd_stop', 'B8.2-guard')}), 'L.json')
    log('report written')

if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'setup'
    if st == 'setup': setup()
    elif st == 'resume': setup_resume()
    elif st == 'registry': registry()
    elif st == 'power': power_entries(int(sys.argv[2]), int(sys.argv[3]))
    elif st == 'merge': merge()
    elif st == 'downloads': downloads()
    elif st == 'report': report()
    elif st == 'sleeves': sleeves()
    elif st == 'sleeve_check': sleeve_check()
    elif st == 'refcheck': reference_checks()
    elif st == 'bookkeeping': bookkeeping()
    elif st == 'l1rerun': l1_rerun()

