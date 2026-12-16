"""research_V0.11 batch L (PREREG section 3): builds and checks the shared library, writes the benchmark series, the crash registry and its
robustness check (L.1, gap_verify_added_direction_notes-H4), the spans of 2.8, the switch date of 2.5, the power table (L.11) and the
batch's results. Stages (run in this order; 'power' may run as two parts in parallel, at most 2 processes):
   python3 b_L.py setup        prereg and snapshot hashes, provenance, register, benchmarks, registry, L.1, templates, spans, switch date
   python3 b_L.py power 0 2    (and: power 1 2)
   python3 b_L.py merge        power.csv + power.sha256, proposal list
   python3 b_L.py downloads    one small request per downloader (logged)
   python3 b_L.py report       acceptance summary and RESULTS_L.md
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
    har1 = lib.har_benchmark(1, 'rv5', True); sig, sw = lib.sigma_hat(ce[ce.index <= lib.LAST_FULL], har1)
    e = lib.ewma_sigma(ce); h = np.sqrt(har1.var_bc); m = (e.index >= sw) & (e.index < sw + pd.Timedelta(days=365))
    ratio = (h.reindex(e.index[m]) / e[m]).dropna()
    res['switch'] = dict(switch_date=str(sw.date()), ratio_har_over_ewma_365d=dict(median=float(ratio.median()), mean=float(ratio.mean()), p10=float(ratio.quantile(.1)), p90=float(ratio.quantile(.9))),
                         ewma_day_before=float(e[e.index < sw].iloc[-1]), har_first=float(h.dropna().iloc[0]))
    pd.DataFrame(har1.attrs['refits']).to_csv(os.path.join(OUTL, 'har5_cal_bc_refits_h1.csv'), index=False)
    har7 = lib.har_benchmark(7, 'rv5', True); pd.DataFrame(har7.attrs['refits']).to_csv(os.path.join(OUTL, 'har5_cal_bc_refits_h7.csv'), index=False)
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
    # templates of the power worlds: benchmark-only series, pre-S3 (2.8 L.11)
    pre = lambda s: s[(s.index >= lib.T('2014-01-01')) & (s.index <= lib.S2[1])]
    r_v7ns = pre(V85).pct_change().dropna(); r_v7z = pre(LE.bench('v7z', 85., 'cex0')['days'].value).pct_change().dropna(); r_v7 = pre(LE.bench('V7', 85., 'cex0')['days'].value).pct_change().dropna()
    jn = pd.concat([r_v7ns.rename('n'), r_v7z.rename('z'), r_v7.rename('v')], axis=1).dropna()
    q = har1[(har1.index >= lib.T('2018-01-01')) & (har1.index <= lib.S2[1] - pd.Timedelta(days=1))].dropna(subset=['realized', 'var_bc'])
    qd = LS.qlike(q.realized, q.var_unc) - LS.qlike(q.realized, q.var_bc)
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
    TPLD = dict(qlike_diff=qd.values, bench=jn.n.values, gate_noise=(jn.z - jn.n).values, short_noise=((jn.v - jn.n) / 2).values, multi_noise=(jn.v - jn.n).values, rates=rates,
                qlike_ref_level=float(LS.qlike(q.realized, q.var_bc).mean()))
    pickle.dump(TPLD, open(os.path.join(OUTL, 'templates.pkl'), 'wb'))
    res['templates'] = dict(qlike_diff_n=len(qd), qlike_diff_sd=float(qd.std()), qlike_ref_level_measured=TPLD['qlike_ref_level'], gate_noise_sd=float(TPLD['gate_noise'].std()),
                            short_noise_sd=float(TPLD['short_noise'].std()), multi_noise_sd=float(TPLD['multi_noise'].std()), rates=rates)
    # the IF-HAC t of Delta-CVaR against the paired-bootstrap t on 20 planted worlds (validation of the power shortcut)
    LP.set_templates(**{k: v for k, v in TPLD.items() if k not in ('rates', 'qlike_ref_level')})
    rng = np.random.default_rng(lib.SEED0 + 77); cmp_ = []
    for w in range(20):
        rb, eps = LP._money_draw(LP.W_S2, rng); ra = LP._plant(rb, eps, .15)
        ia, _ = LP._cvar_if(ra); ib, _ = LP._cvar_if(rb); t_if = LP._lrv_t(ia - ib); pb = LS.paired_boot(ra, rb, 'cvar', B=1000, seed=w)
        cmp_.append((t_if, pb['t']))
    cmp_ = np.array(cmp_); res['if_vs_bootstrap_t'] = dict(median_ratio=float(np.median(cmp_[:, 0] / cmp_[:, 1])), pairs=cmp_.round(3).tolist())
    # arms, spans
    LP.build_arms(rates); S = spans(LP.ARMS); S.to_csv(os.path.join(OUTL, 'spans_by_arm.csv'), index=False)
    jdump(FAMILY_SPANS, 'family_spans.json')
    # first day each flag input can be active (input's first day + 365, 2.7; B2 shared)
    fd = dict(funding=str(lib.funding().index[0].date()), premium=str(lib.premium().index[0].date()), open_interest=str(lib.metrics().index[0].date()), binance_spot_minutes=str(lib.binance_minutes(17395, 17400).index[0].date()))
    res['flag_inputs_first_day'] = fd; res['flag_first_active'] = {k: str((pd.Timestamp(v) + pd.Timedelta(days=365)).date()) for k, v in fd.items()}
    res['seconds'] = round(time.time() - t0, 1)
    jdump(res, 'setup.json'); log('setup done', res['seconds'])

def power(part=0, parts=1):
    import lib_power as LP
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb'))
    LP.set_templates(**{k: v for k, v in T.items() if k not in ('rates', 'qlike_ref_level')}); LP.build_arms(T['rates'])
    idx = [i for i in range(len(LP.ARMS)) if i % parts == part]
    keep = list(LP.ARMS); LP.ARMS[:] = [keep[i] for i in idx]
    # arms whose power depends on others (B9.1-s2, B8.2-guard) are computed in the part that holds their parents (all of an entry in one part)
    df = LP.run_power(log=log); df['part'] = part
    df.to_csv(os.path.join(OUTL, f'power_part{part}.csv'), index=False); log('power part done', part)

def power_entries(part, parts):
    """deterministic split by entry, so that dependent arms stay with their parents"""
    import lib_power as LP
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb'))
    LP.set_templates(**{k: v for k, v in T.items() if k not in ('rates', 'qlike_ref_level')}); LP.build_arms(T['rates'])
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
    T = pickle.load(open(os.path.join(OUTL, 'templates.pkl'), 'rb')); LP.build_arms(T['rates'])
    P = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(OUTL, 'power_part*.csv')))], ignore_index=True)
    order = {A['arm']: i for i, A in enumerate(LP.ARMS)}
    P['order'] = P.arm.map(order).fillna(1000 + np.arange(len(P))); P = P.sort_values(['order', 'arm']).drop(columns=['order', 'part'])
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

if __name__ == '__main__':
    st = sys.argv[1] if len(sys.argv) > 1 else 'setup'
    if st == 'setup': setup()
    elif st == 'power': power_entries(int(sys.argv[2]), int(sys.argv[3]))
    elif st == 'merge': merge()
    elif st == 'downloads': downloads()
