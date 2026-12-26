"""research_V0.11 batch D3, fix round 2 (2.14): answers the adversarial verifier's six minor findings on fix round 1. b_D3.py and
b_D3_fix1.py are imported unchanged (byte-identical to the registered run and to fix round 1); every setting below was fixed before this
script ran on real data.

1. D3.1 condition (iii), D-D3-11. PREREG's metric is "expected loss avoided minus fees" and the rule asks for "positive expected value";
   the registered code subtracted the realized, path-dependent delay cost (deficit x (P_t - P_t+delay) on the in-sample path) without
   logging it as a deviation. Here (iii) is read on expected values: EV_exp = expected loss avoided - sweep fees - re-deposit fees -
   E[delay cost], with E[delay cost] = 0 (a driftless price over the 1- or 3-day delay: the delay moves the date of a sale the core
   makes anyway, not its size). The realized delay cost and the registered EV stay beside it. To show the size of the realized figure
   against its own noise, the driftless standard deviation of each cell's total delay cost is computed from the re-deposit events:
   SD = sqrt(sum_i (deficit_i x P_i x sigma_i)^2 x days_i), sigma_i = SD of the 30 daily log returns of the engine close up to day i
   (known at day i), days_i = the delay actually applied (shorter at the end of the window); events never overlap (a re-deposit empties
   the off-venue BTC), so their variances add. This needs the per-event deficits, which D3.json does not keep, so D3.1 is rerun
   (deterministic: the same engine paths and the same replay, D3.sweep_replay itself; its stored numbers must be reproduced exactly) and
   counted as a variant trial. Verdict per cell under the corrected reading: (i) and (ii) as registered and (iii) = EV_exp > 0, on both
   paths.
2. D3.3 Monte Carlo error. 8 replicate seeds per (start, capital): seed = the registered seed + 1000 r, r = 1..8 (registered seed =
   20261519 + 10 x start index + capital index); the same 5,000 paths x 20 failure draws, D3.d33_boot itself. Replicate 0 (the registered
   seed) is recomputed and must reproduce D3.json exactly. Reported: per row, the registered value, the mean, SD and range of the CAGR cost
   over the 8 replicates, and the number of replicates in which the row pays. Decides nothing: the registered seed's verdict stands
   (2.13: nothing is re-chosen); counted as a variant trial (status ran).
3. D3.2 narrative. The S3 hourly composite gap of 2026-10-29 18:00 .. 2026-10-30 14:00 (natural and with each of the two missed
   -100 bp, 12-hour injections, D3.d32's own medians and injection arithmetic) is tabulated so that RESULTS describes the miss from the
   numbers. This reads S3 quotes (descriptive; nothing is decided or re-chosen); registered as a research/infrastructure line (the
   convention of D2 and D12 for post-run descriptive checks).
4. Vault openings. Most batches count one vault_open per run that reads S3 (B1, B3, B4, B6, B7, D12). D3 counted one for the batch
   although fix round 1 (and its post-run diagnostics, b_D3_diag.py) read S3 again. To follow the majority convention this script adds
   'vault opened: research_V0.11 D3 fix round 1' and, because item 3 reads S3, 'vault opened: research_V0.11 D3 fix round 2'. The
   coordinator may collapse them if one opening per batch is chosen (2.9's literal wording).
Single process (at most 2 allowed). No download. Outputs: out/D3/D3_fix2.json, out/D3/run_log_fix2.txt."""
import os, sys, json, time, math
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import b_D3 as D3

N_REPL = 8
SIG_WIN = 30
D32_SPAN = ('2026-10-29 18:00', '2026-10-30 14:00')       # hours shown around the two misses (UTC, hour starts)

def code_files():
    return [os.path.join(HERE, f) for f in ('b_D3_fix2.py', 'b_D3.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]

# ------------------------------------------------------------------ 1. D3.1 on expected values
def redeposit_events(df, p, lgd, freq, delay, fee_btc=D3.FEE_BTC, sig_win=SIG_WIN):
    """the re-deposit events of D3.sweep_replay (same S bookkeeping), with the driftless SD of each event's delay cost"""
    idx = df.index; P = df.P.values; cash = df.cash.values; btc = df.btc.values; K = df.contrib.values; n = len(df)
    chk = D3.check_days(idx, freq); bstar = fee_btc / (p * lgd)
    lr = np.r_[np.nan, np.diff(np.log(P))]
    S = 0.; ev = []
    for i in range(n):
        if S > 0 and btc[i] < S - 1e-12:
            Dd = S - btc[i]; j = min(i + delay, n - 1); dc = Dd * (P[i] - P[j])
            w = lr[max(1, i - sig_win + 1):i + 1]; w = w[np.isfinite(w)]
            sig = float(w.std(ddof=1)) if len(w) >= 2 else float('nan')
            ev.append(dict(date=str(idx[i].date()), S=S, deficit=Dd, P=float(P[i]), P_later=float(P[j]), days=int(j - i), dc=float(dc),
                           sd=float(Dd * P[i] * sig * math.sqrt(j - i)) if j > i else 0.))
            S = 0.
        if chk[i]:
            W_on = cash[i] + (btc[i] - S) * P[i]; E = W_on - K[i]
            x = min(max(E, 0.) / P[i], max(btc[i] - S, 0.))
            if x > bstar: S += x
    return ev

def d31_fix2(key, stored):
    lib.register().require(key)
    dfs = {nm: D3.d31_path(cap, mo, key)[0] for nm, cap, mo in D3.D31_PATHS}
    cells = []; maxdiff = 0.
    for c0 in stored['cells']:
        p, l, fq, dl = c0['p'], c0['lgd'], c0['freq'], c0['delay']
        c = dict(p=p, lgd=l, freq=fq, delay=dl, paths={})
        for nm, df in dfs.items():
            v = D3.sweep_replay(df, p, l, fq, dl)
            s = c0['paths'][nm]
            for k in ('n_sweeps', 'n_redeposits', 'max_actions_year', 'max_sweeps_year', 'loss_avoided', 'fees_sweep', 'fees_redeposit', 'delay_cost', 'ev'):
                maxdiff = max(maxdiff, abs(float(v[k]) - float(s[k])) / max(1., abs(float(s[k]))))
            E = redeposit_events(df, p, l, fq, dl)
            assert len(E) == v['n_redeposits'] and abs(sum(e['dc'] for e in E) - v['delay_cost']) <= 1e-6 * max(1., abs(v['delay_cost']))
            sd = math.sqrt(sum(e['sd'] ** 2 for e in E)); big = max(E, key=lambda e: abs(e['dc'])) if E else None
            ev_exp = v['loss_avoided'] - v['fees_sweep'] - v['fees_redeposit']
            years = sorted(v['actions_by_year'])
            c['paths'][nm] = dict(n_sweeps=v['n_sweeps'], n_redeposits=v['n_redeposits'], max_actions_year=v['max_actions_year'], max_sweeps_year=v['max_sweeps_year'],
                                  mean_actions_year=v['mean_actions_year'], years_over_4_actions=sum(1 for y in years if v['actions_by_year'][y] > 4),
                                  loss_avoided=v['loss_avoided'], fees=v['fees_sweep'] + v['fees_redeposit'], ev_expected=ev_exp,
                                  delay_cost_realized=v['delay_cost'], delay_cost_sd_driftless=sd, delay_cost_z=v['delay_cost'] / sd if sd > 0 else None,
                                  largest_event=dict(date=big['date'], dc=big['dc'], deficit_usd=big['deficit'] * big['P'], share_of_total=big['dc'] / v['delay_cost'] if v['delay_cost'] else None) if big else None,
                                  ev_realized=v['ev'], cond_never_below=v['cond_never_below'], cond_actions=v['cond_actions'],
                                  cond_ev_expected=ev_exp > 0, cond_ev_realized=v['cond_ev'])
        pv = c['paths'].values()
        c['met_expected'] = all(x['cond_never_below'] and x['cond_actions'] and x['cond_ev_expected'] for x in pv)
        c['met_registered'] = c0['met']
        cells.append(c)
    return dict(cells=cells, n_cells=len(cells), n_cells_met_expected=sum(c['met_expected'] for c in cells), reproduce_max_rel_diff=maxdiff,
                sigma_window_days=SIG_WIN)

# ------------------------------------------------------------------ 2. D3.3 seed replicates
def d33_fix2(key, stored):
    lib.register().require(key)
    import lib_engine as LE
    inp = D3.d33_inputs()
    p_ref = float(LE.engine_close('2025-12-08').iloc[-1]); fee_t = D3.FEE_BTC * p_ref
    out = dict(starts={}, n_repl=N_REPL); maxdiff = 0.
    for si, start in enumerate(('2014-01-01', '2022-01-01')):
        V = D3.d33_runs(key, inp, start); st = {}
        for cap in (85., 1000.):
            Vc = {k[0]: v for k, v in V.items() if k[1] == cap}
            s0 = D3.SEEDS['D3.3'] + 10 * si + (0 if cap < 500 else 1)
            reps = []
            for r in range(N_REPL + 1):
                b = D3.d33_boot(Vc, cap, s0 + 1000 * r, fee_t)
                reps.append(dict(seed=s0 + 1000 * r, cells=[dict(p=row['p'], lgd=row['lgd'], single_median=row['single']['median'], single_cvar5=row['single']['cvar5'],
                                                                   split={fl: dict(cagr_cost=v['cagr_cost'], cvar_improvement=v['cvar_improvement'], pays=v['pays'],
                                                                                   pays_with_transfer=v['with_transfer']['pays'], median=v['metrics']['median'], cvar5=v['metrics']['cvar5'])
                                                                          for fl, v in row['split'].items()}) for row in b['cells']],
                                 no_failure={k: v['cagr_median'] for k, v in b['no_failure'].items()}))
            # replicate 0 must reproduce the registered numbers
            sb = stored['starts'][start]['boot'][f'{cap:g}']
            for row, r0 in zip(sb['cells'], reps[0]['cells']):
                for fl, v in row['split'].items():
                    maxdiff = max(maxdiff, abs(v['cagr_cost'] - r0['split'][fl]['cagr_cost']), abs(v['metrics']['median'] - r0['split'][fl]['median']) / max(1., v['metrics']['median']))
            st[f'{cap:g}'] = reps
        out['starts'][start] = st
    out['reproduce_max_diff'] = maxdiff
    return out

# ------------------------------------------------------------------ 3. D3.2: the S3 composite gap behind the two misses
def hourly_injected(L, tau, dur_h, a_bp):
    """D3.d32_inject's hourly medians of the touched hours (vs Bitstamp and vs adjusted Binance) as full-length copies"""
    Q = L.Q; a0 = tau; b0 = tau + int(dur_h * 60); ha, hb = a0 // 60, (b0 - 1) // 60
    hbs = L.hbs.copy(); hbn = L.hbn.copy()
    hh_ = np.arange(ha, hb + 1); mins = hh_[:, None] * 60 + np.arange(60)[None, :]; msk = (mins >= a0) & (mins < b0)
    Xs = L.Gbs_h[ha:hb + 1].copy(); Xn = L.Gbn_h[ha:hb + 1].copy()
    Xs[msk] = D3.inj_factor(Xs[msk], a_bp); Xn[msk] = D3.inj_factor(Xn[msk], a_bp)
    hbs[ha:hb + 1] = D3.nanmed(Xs, 1, 30); hbn[ha:hb + 1] = D3.nanmed(Xn, 1, 30)
    # daily medians of the touched days
    da, db = a0 // 1440, (b0 - 1) // 1440
    dd_ = np.arange(da, db + 1); mins = dd_[:, None] * 1440 + np.arange(1440)[None, :]; msk = (mins >= a0) & (mins < b0)
    Ys = L.Gbs_d[da:db + 1].copy(); Yn = L.Gbn_d[da:db + 1].copy()
    Ys[msk] = D3.inj_factor(Ys[msk], a_bp); Yn[msk] = D3.inj_factor(Yn[msk], a_bp)
    return hbs, hbn, dict(days=[str(Q.day_t[d].date()) for d in dd_], dbs=D3.nanmed(Ys, 1, 720).tolist(), dbn=D3.nanmed(Yn, 1, 720).tolist())

def longest_run(b):
    best = cur = 0
    for x in b:
        cur = cur + 1 if x else 0; best = max(best, cur)
    return best

def d32_fix2():
    Q = D3.Quotes(); L = D3.L2a(Q)
    R = pd.read_csv(os.path.join(D3.OUTD, 'D3_2_injections.csv.gz'))
    miss = R[(R.Td == 20) & (R.Th == 50) & (~R.detected) & (R.amp.abs() >= 60) & (R.dur_h >= 12)]
    h0 = Q.hour_of(lib.T(D32_SPAN[0])); h1 = Q.hour_of(lib.T(D32_SPAN[1]))
    hrs = np.arange(h0, h1 + 1)
    out = dict(hours=[str(Q.hour_t[h])[:16] for h in hrs], natural=dict(hbs=L.hbs[hrs].tolist(), hbn=L.hbn[hrs].tolist()), injections=[])
    d0 = Q.hour_of(lib.T('2026-10-29')) // 24
    out['natural_daily'] = dict(days=[str(Q.day_t[d].date()) for d in range(d0, d0 + 3)], dbs=L.dbs[d0:d0 + 3].tolist(), dbn=L.dbn[d0:d0 + 3].tolist())
    for _, m in miss.iterrows():
        tau = int(m.tau); hbs, hbn, dly = hourly_injected(L, tau, int(m.dur_h), float(m.amp))
        up, dn = D3.l2a_hot(hbs[hrs], hbn[hrs], 50.)
        out['injections'].append(dict(start=str(Q.grid[tau]), end=str(Q.grid[tau] + pd.Timedelta(hours=int(m.dur_h))), amp=float(m.amp), dur_h=int(m.dur_h),
                                      hbs=hbs[hrs].tolist(), hbn=hbn[hrs].tolist(), hot_down=dn.tolist(), hot_up=up.tolist(),
                                      longest_down_run_h=longest_run(dn), longest_up_run_h=longest_run(up), daily=dly))
    nat_up, nat_dn = D3.l2a_hot(L.hbs[hrs], L.hbn[hrs], 50.)
    out['natural_hot_up'] = nat_up.tolist(); out['natural_longest_up_run_h'] = longest_run(nat_up)
    return out

# ------------------------------------------------------------------ the run
def main():
    D3._LOG[0] = os.path.join(D3.OUTD, 'run_log_fix2.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    run1 = json.load(open(os.path.join(D3.OUTD, 'D3.json')))
    sha_b = lib.sha256_file(os.path.join(HERE, 'b_D3.py')); sha_f1 = lib.sha256_file(os.path.join(HERE, 'b_D3_fix1.py'))
    D3.log('D3 fix round 2 start; PREREG', prereg[:16], '; b_D3.py', sha_b[:12], '; b_D3_fix1.py', sha_f1[:12])
    REG = lib.register(); K = {}
    arms = {a: (h, w) for a, h, w in D3.ARMS}
    h, w = arms['D3.1']
    K['D3.1'] = REG.register('deterministic', f'D3.1 {h}: {w} (batch D3)', dict(D3.arm_config('D3.1', prereg), fix='fix round 2: (iii) on expected values (D-D3-11); driftless delay-cost SD',
                             sigma_window_days=SIG_WIN, run1_key=run1['keys']['D3.1']), D3.WINDOW['D3.1'], code_files(), kind='variant',
                             note='fix round 2: rerun of D3.1 (same paths and replay) to read condition (iii) on expected values (D-D3-11) and to size the realized delay cost; counted (2.9, 2.14)')
    h, w = arms['D3.3']
    K['D3.3'] = REG.register('deterministic', f'D3.3 {h}: {w} (batch D3)', dict(D3.arm_config('D3.3', prereg), fix='fix round 2: 8 replicate seeds (registered seed + 1000 r) for Monte Carlo error',
                             n_repl=N_REPL, run1_key=run1['keys']['D3.3']), D3.WINDOW['D3.3'], code_files(), kind='variant',
                             note='fix round 2: 8 seed replicates of the D3.3 bootstrap for Monte Carlo error; decides nothing (the registered seed\'s verdict stands)')
    K['D3.2-check'] = REG.register('infrastructure', 'batch D3 fix round 2: descriptive check of the S3 composite gap of 2026-10-29/30 behind the two D3.2 misses; decides nothing',
                                   dict(span=D32_SPAN, source='D3_2_injections.csv.gz misses at 20/50'), ('2026-10-29', '2026-10-30'), code_files(), kind='research',
                                   note='post-run descriptive check (reads S3 quotes); decides nothing')
    REG.vault_open('D3 fix round 1'); REG.vault_open('D3 fix round 2')
    D3.log('registered', {k: v[:16] for k, v in K.items()}, '+ vault_open D3 fix round 1 (added now, per-run convention) and D3 fix round 2')
    A31 = d31_fix2(K['D3.1'], run1['D31']); D3.log('D3.1 rerun done', round(time.time() - t0), 's; reproduce max rel diff', A31['reproduce_max_rel_diff'])
    nmet = A31['n_cells_met_expected']
    REG.update(K['D3.1'], 'ran', n=A31['n_cells'])
    REG.update(K['D3.1'], 'passed' if nmet else 'failed', n=A31['n_cells'],
               note=f"fix round 2 (supersedes the (iii) reading of run 1; D-D3-11): {nmet} of {A31['n_cells']} cells meet the rule on both paths with (iii) on expected values; "
                    f"(iii) holds in {sum(all(x['cond_ev_expected'] for x in c['paths'].values()) for c in A31['cells'])}/{A31['n_cells']} cells, (ii) in "
                    f"{sum(all(x['cond_actions'] for x in c['paths'].values()) for c in A31['cells'])}/{A31['n_cells']}")
    A33 = d33_fix2(K['D3.3'], run1['D33']); D3.log('D3.3 replicates done', round(time.time() - t0), 's; replicate 0 reproduce max diff', A33['reproduce_max_diff'])
    prim = A33['starts']['2014-01-01']
    pays_by = []
    for cap, reps in prim.items():
        for ci, row in enumerate(reps[0]['cells']):
            for fl in row['split']:
                pays_by.append(sum(rp['cells'][ci]['split'][fl]['pays'] for rp in reps[1:]))
    REG.update(K['D3.3'], 'ran', n=N_REPL * 24,
               note=f"fix round 2: {N_REPL} replicate seeds, decides nothing; primary rows paying in all {N_REPL} replicates: {sum(x == N_REPL for x in pays_by)}, in some: "
                    f"{sum(0 < x < N_REPL for x in pays_by)}, in none: {sum(x == 0 for x in pays_by)}; replicate 0 reproduces the registered run (max diff {A33['reproduce_max_diff']:.1e})")
    A32 = d32_fix2(); D3.log('D3.2 S3 check done', round(time.time() - t0), 's')
    REG.update(K['D3.2-check'], 'ran', note='S3 hourly composite gap 2026-10-29 18:00..2026-10-30 14:00, natural and with the two missed -100 bp injections; decides nothing')
    res = dict(prereg_sha256=prereg, b_D3_sha256=sha_b, b_D3_fix1_sha256=sha_f1, keys=K, D31=A31, D33=A33, D32=A32, elapsed_s=time.time() - t0, prereg_after=lib.check_prereg())
    json.dump(D3.jsonable(res), open(os.path.join(D3.OUTD, 'D3_fix2.json'), 'w'), indent=1)
    D3.log('D3 fix round 2 done', round(time.time() - t0), 's')

if __name__ == '__main__':
    main()
