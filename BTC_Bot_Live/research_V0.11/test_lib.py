"""research_V0.11 acceptance checks of batch L (PREREG section 3: A1-A4, A6-A8, A10, and the unit-test parts of A9) and the validations
of the statistics that 2.8 requires ("each validated in batch L against a published worked example or a known closed form").
A5 (gap_verify_added_direction_notes-H4) and the power table of A9 are run by b_L.py. Run: python3 test_lib.py [names...]
Each check returns dict(ok=bool, ...); the results go to out/L/acceptance.json (merged by name)."""
import os, sys, json, time, re, glob, tempfile
sys.dont_write_bytecode = True
os.environ.setdefault('OMP_NUM_THREADS', '2'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '2'); os.environ.setdefault('NUMBA_NUM_THREADS', '2')   # at most 2 cores
import numpy as np, pandas as pd
import lib, lib_engine as LE, lib_stats as LS

RES = {}
KEY = None          # a key in a throw-away register, set by main() for each check: the guarded entry points refuse to run without one
def check(fn):
    RES[fn.__name__] = fn; return fn

def _rel(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float); return float(np.nanmax(np.abs(a - b) / np.maximum(np.abs(a), 1e-12))) if len(a) else 0.

# ------------------------------------------------------------------ A1: hooks are neutral
@check
def A1():
    out = dict(cases=[])
    for ex in ('cex0', 'cex25'):
        for kw in (dict(short=0., no_rf=True), dict(short=None, no_rf=False)):
            f = LE._run(ex, frozen=True, capital=1000., **{k: v for k, v in kw.items() if v is not None})
            h = LE._run(ex, X={}, capital=1000., min_rule='fixed', **kw)
            r = _rel(f['days'].value.values, h['days'].value.values)
            out['cases'].append(dict(ex=ex, cfg='V7ns' if kw['short'] == 0. else 'V7', max_rel=r, ledger_equal=bool(f['L'].equals(h['L'])), ok=r < 1e-9))
    # bid_mask: ones == V7ns, zeros == v7z (85 USD, price-dependent minimum, the default)
    I = LE.inputs()['I']; ones = pd.Series(1., index=I['idx']); zeros = pd.Series(0., index=I['idx'])
    v = LE._run('cex0', short=0., no_rf=True, capital=85.); vm1 = LE._run('cex0', X=dict(bid_mask=ones), short=0., no_rf=True, capital=85.)
    z = LE._run('cex0', short=0., no_rf=True, capital=85., share=0.); vm0 = LE._run('cex0', X=dict(bid_mask=zeros), short=0., no_rf=True, capital=85.)
    r1 = _rel(v['days'].value.values, vm1['days'].value.values); r0 = _rel(z['days'].value.values, vm0['days'].value.values)
    out['bid_mask_ones_vs_V7ns'] = r1; out['bid_mask_zeros_vs_v7z'] = r0
    # deposit hook: monthly 25 USD through X['dep'] == the frozen simulate's monthly=25 (dep_full.py's sanity check)
    fm = LE._run('cex0', frozen=True, short=0., no_rf=True, capital=85., monthly=25.)
    hd = LE._run('cex0', X=dict(dep=LE.deposit_bars(LE.monthly_deposits('2014-01-01', 25.))), short=0., no_rf=True, capital=85., min_rule='fixed')
    out['deposit_hook_vs_frozen_monthly'] = _rel(fm['days'].value.values, hd['days'].value.values)
    out['ok'] = all(c['ok'] for c in out['cases']) and r1 < 1e-9 and r0 < 1e-9 and out['deposit_hook_vs_frozen_monthly'] < 1e-9
    return out

@check
def A1_value_percentile_hook():
    """hook (iii): the identity patch of the C9b source transformation leaves E0 unchanged (onchain_build.py's neutral check)"""
    d = LE.reduced_inputs(check_neutral=True); return dict(max_abs_E0_diff=d, ok=d == 0.0)

# ------------------------------------------------------------------ A2: V7ns reproduces the charter's numbers
@check
def A2():
    r = LE._run('cex0', short=0., no_rf=True, capital=1000., min_rule='fixed')
    v = r['days'].value; v = v[(v.index >= lib.T('2014-01-01')) & (v.index <= lib.T('2025-12-08'))]; x = v.pct_change().dropna()
    c, m = LS.cagr(x) * 100, LS.maxdd(x) * 100
    out = dict(cagr=c, maxdd=m, cagr_ok=abs(c - 71.) <= 2., maxdd_ok=abs(m + 65.5) <= 1.5)
    p = os.path.join(lib.SCRATCH, 'extra/goal_feasibility/out/series.pkl')
    if os.path.exists(p):
        S = pd.read_pickle(p)['V7ns']
        for rule in ('fixed', 'price'):
            r85 = LE._run('cex0', short=0., no_rf=True, capital=85., min_rule=rule); q = r85['days'].value.pct_change()
            j = pd.concat([q.rename('a'), S['ret'].rename('b')], axis=1).dropna(); j = j[j.index >= lib.T('2014-01-02')]
            out[f'corr_85_{rule}'] = float(j.corr().iloc[0, 1]); out[f'corr_85_{rule}_n'] = int(len(j))
        out['corr_ok'] = out['corr_85_fixed'] >= .999
        out['series_pkl'] = 'present (compared with the fixed 10 USD minimum it was built with; the price-dependent minimum is reported beside it)'
    else:
        out['corr_ok'] = True; out['series_pkl'] = 'absent'
    out['ok'] = out['cagr_ok'] and out['maxdd_ok'] and out['corr_ok']
    return out

@check
def A2b():
    """S0 warm-up: V7ns from 2011-08-18; the first S0 day with a valid target and the usable span"""
    r = LE._run('cex0', short=0., no_rf=True, capital=1000., start='2011-08-18', min_rule='fixed')
    D = r['days']; tg = D.target.dropna(); tg = tg[(tg.index >= lib.S0[0]) & (tg.index <= lib.S0[1])]
    first = tg.index[0] if len(tg) else None
    span = int((lib.S0[1] - first).days) + 1 if first is not None else 0
    E = r['E'].dropna() if hasattr(r['E'], 'dropna') else None
    # the first day the target's ML part (frozen reverse_bot_v2.gal_targets, quarterly refits needing 400 history rows, 300 labels and two
    # classes) is active: before it the target is the trend rule alone (E = (rule + ml.fillna(rule)) / 2 in reverse_bot_v3.build)
    M = LE.W7.V.M; I = LE.inputs()['I']; idx = I['idx']
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]; px = pd.concat([pre, I['d'].close])
    first_ml = None
    for a in pd.date_range(pd.Timestamp(idx[0].strftime('%Y-%m-%d'), tz='UTC'), px.index[-1] + pd.Timedelta(days=92), freq='QS'):
        hist = px[px.index < a]
        if len(hist) < 400: continue
        y = M.labels(hist.values, .2); ok_ = ~np.isnan(y)
        if ok_.sum() < 300 or len(set(y[ok_])) < 2: continue
        seg = idx[idx >= a]
        if len(seg): first_ml = seg[0]; break
    ml_span = int((lib.S0[1] - first_ml).days) + 1 if first_ml is not None else 0
    return dict(first_target_day=str(first.date()) if first is not None else None, usable_days=span, s0_checks='run' if span >= 365 else 'not run: S0 too short for the warm-up',
                first_E_bar=str(E.index[0]) if E is not None and len(E) else None, first_ml_day=str(first_ml.date()) if first_ml is not None else None,
                s0_days_with_ml=ml_span, note='before first_ml_day the S0 target is the trend rule alone (the engine fallback); the S0 span with the full target is s0_days_with_ml',
                ok=True)

# ------------------------------------------------------------------ A3, A3b, A3c: realized volatility and the HAR port
@check
def A3():
    D = lib.rv1_daily(); c = pd.read_csv(os.path.join(lib.ROOT, 'data/research_cache/rv.csv')); c.index = pd.to_datetime(c.day * 86400, unit='s', utc=True)
    j = pd.concat([D.rv.rename('a'), c.rv.rename('b')], axis=1).dropna(); j = j[(j.a > 0) & (j.b > 0)]
    d = (j.a - j.b).abs() / j.b
    return dict(common_days=int(len(j)), median_abs_rel=float(d.median()), max_abs_rel=float(d.max()), ok=float(d.median()) < .01)

@check
def A3b():
    MG = lib.snap('magnitude'); D = lib.rv1_daily(); out = {}
    for h in (1, 7):
        w = MG.walk(D, h, cal=True).pred.dropna(); hb = lib.har_benchmark(h, 'rv1', smear=False, key=KEY).pred.reindex(w.index)
        out[f'h{h}_max_rel'] = _rel(w.values, hb.values); out[f'h{h}_n'] = int(len(w))
    out['ok'] = out['h1_max_rel'] < 1e-9 and out['h7_max_rel'] < 1e-9
    return out

@check
def A3c():
    R = lib.rv5_daily(); fr = lib.frame('5m', cols=('t0', 'c', 'n'))
    t0 = np.asarray(fr['t0'], np.int64); c = np.asarray(fr['c'], float); day = t0 // 1440
    r = np.r_[np.nan, np.diff(np.log(c))]; s = pd.Series(r ** 2).groupby(day).sum(min_count=1)
    s.index = pd.to_datetime(s.index * 86400, unit='s', utc=True)
    j = pd.concat([R.rv5.rename('a'), s.rename('b')], axis=1).dropna(); j = j[(j.index > j.index[0]) & (j.a > 0) & (j.b > 0) & (j.index <= lib.LAST_FULL)]
    d = (j.a - j.b).abs() / j.b
    return dict(common_days=int(len(j)), median_abs_rel=float(d.median()), p99_abs_rel=float(d.quantile(.99)), ok=float(d.median()) < .01)

# ------------------------------------------------------------------ A4: size of the joint tests, fixed-b table, Kaplan-Meier
def _null_family(rng, T=500, k=20, rho=.5, phi=.1):
    c = rng.standard_normal(T); E = np.sqrt(rho) * c[:, None] + np.sqrt(1 - rho) * rng.standard_normal((T, k))
    X = np.empty_like(E); X[0] = E[0]
    for t in range(1, T): X[t] = phi * X[t - 1] + np.sqrt(1 - phi ** 2) * E[t]
    return X

@check
def A4():
    sims = 100; B = 1000; rej = dict(stepm=0, spa=0, mcs05=0, mcs10=0)
    for s in range(sims):
        rng = np.random.default_rng(lib.SEED0 + 4000 + s); D = _null_family(rng)
        if LS.stepm(D, B=B, seed=s, mean_block=10, key=KEY)['reject'].any(): rej['stepm'] += 1
        if LS.spa(D, B=B, seed=s, mean_block=10, key=KEY)['p'] < .05: rej['spa'] += 1
        Lx = 1. + _null_family(rng); m = LS.mcs(Lx, alpha=.05, B=B, seed=s, mean_block=10, key=KEY)
        rej['mcs05'] += int(len(m['included']) < 20); rej['mcs10'] += int(np.sum(m['p'] < .10) > 0)
    fw = {k: v / sims for k, v in rej.items()}
    # DM-HLN size: 2,000 null pairs of correlated losses, h = 1 and 7 (overlapping 7-day targets)
    rng = np.random.default_rng(lib.SEED0 + 4999); r1 = r7 = 0; nd = 2000
    for s in range(nd):
        e = rng.standard_normal((507, 2)); d1 = e[:500, 0] ** 2 - e[:500, 1] ** 2
        c_ = np.cumsum(np.r_[np.zeros((1, 2)), e], 0); e7 = c_[7:507] - c_[:500]; d7 = e7[:, 0] ** 2 - e7[:, 1] ** 2
        r1 += LS.dm_hln(d1, 1, key=KEY)['p_one'] < .05; r7 += LS.dm_hln(d7, 7, key=KEY)['p_one'] < .05
    dm = dict(size_h1=r1 / nd, size_h7=r7 / nd)
    # fixed-b: the simulated Bartlett b = 0.1 limit against the Kiefer-Vogelsang polynomial, to two decimals
    # lib's Bartlett fixed-b critical values are the Kiefer-Vogelsang (2005) polynomial; at b = 0.1 they must reproduce the table values
    # to two decimals (1.42, 1.87, 2.26, 2.74). The Monte Carlo limit is computed beside them as a cross-check and reported.
    # batch L fix round: the 99% row of the polynomial was corrected (lib_stats.KV_BARTLETT, D-L4), so the 99% table value is 2.75. The
    # table values come from the same recollection as the polynomial (a circular check, as the verifier noted); the independent check is
    # the simulated fixed-b limit: |polynomial - limit| <= 0.03 at every level (the limit sits about 0.02 below at 95-99%).
    KV_B01 = {.9: 1.42, .95: 1.87, .975: 2.26, .99: 2.75}
    sim = LS.fixedb_cv_sim('bartlett', .1, reps=400000, T=1000, seed=11)
    fb = {str(lv): dict(lib=round(LS.kv_cv(.1, lv), 4), table_2dp=KV_B01[lv], monte_carlo=round(sim[min(sim, key=lambda z: abs(z - lv))], 4)) for lv in KV_B01}
    fb_ok = all(round(LS.kv_cv(.1, lv), 2) == KV_B01[lv] for lv in KV_B01) and LS.fixedb_t(np.random.default_rng(1).standard_normal(500), key=KEY)['cv95'] == LS.kv_cv(.1, .95)
    fb_mc_maxdiff = max(abs(v['lib'] - v['monte_carlo']) for v in fb.values()); fb_mc_ok = fb_mc_maxdiff <= .03
    fb_old99 = round(2.3263 + 4.0571 * .1 + .6551 * .01 - .6704 * .001, 4)    # the first version's 99% row, for the record
    # Kaplan-Meier: hand example (times 1,2,2,3,4,5,5,6; events 1,1,0,1,0,1,1,0) -> S = 0.875, 0.75, 0.6, 0.2 at t = 1, 2, 3, 5
    km = LS.kaplan_meier([1, 2, 2, 3, 4, 5, 5, 6], [1, 1, 0, 1, 0, 1, 1, 0], key=KEY)
    km_ok = np.allclose(km.S.values, [.875, .75, .6, .2]) and list(km.t.values) == [1, 2, 3, 5]
    ok = fw['stepm'] <= .07 and fw['spa'] <= .07 and fw['mcs05'] <= .07 and dm['size_h1'] <= .07 and dm['size_h7'] <= .07 and fb_ok and fb_mc_ok and km_ok
    return dict(fwer=fw, sims=sims, B=B, dm=dm, fixedb_bartlett_b01=fb, fixedb_ok=fb_ok, fixedb_mc_maxdiff=fb_mc_maxdiff, fixedb_mc_ok=fb_mc_ok, fixedb_first_99_row_at_b01=fb_old99,
                km=km.to_dict('list'), km_ok=bool(km_ok),
                note='MCS validated at alpha 0.05 (A4 asks for <= 7%); the entries use the 90% MCS, whose nominal error is 10% (mcs10 is reported)', ok=bool(ok))

@check
def A4_power_of_tests():
    """the same family tests detect a planted effect (a known-direction sanity check of the joint tests)"""
    rng = np.random.default_rng(lib.SEED0 + 4100); D = _null_family(rng); D[:, 0] += .25
    st = LS.stepm(D, B=1000, seed=1, mean_block=10, key=KEY); sp = LS.spa(D, B=1000, seed=1, mean_block=10, key=KEY)
    Lx = 1. + _null_family(rng); Lx[:, 0] += .4; m = LS.mcs(Lx, alpha=.10, B=1000, seed=1, mean_block=10, key=KEY)
    ok = bool(st['reject'][0]) and sp['p'] < .05 and (0 not in m['included'])
    return dict(stepm_rejects_member0=bool(st['reject'][0]), spa_p=sp['p'], mcs_excludes_worse=bool(0 not in m['included']), ok=ok)

@check
def stats_closed_forms():
    """validations of the other statistics against closed forms or worked examples"""
    out = {}
    rng = np.random.default_rng(lib.SEED0 + 7)
    # fixed-b Bartlett LRV through partial sums equals the lag formula
    x = rng.standard_normal(300); M = 30.; v = LS.lrv(x, M, 'bartlett'); xc = x - x.mean(); S = np.cumsum(xc); T_ = len(x)
    # Kiefer-Vogelsang: Bartlett with M integer: (2/(T M)) sum S_t^2 - (2/(T M)) sum S_t S_{t+M} (S_T = 0)
    v2 = 2 / (T_ * M) * np.sum(S[:-1] ** 2) - 2 / (T_ * M) * np.sum(S[:T_ - int(M) - 1] * S[int(M):T_ - 1])
    out['bartlett_partial_sums'] = dict(lag=v, partial=float(v2), ok=abs(v - v2) < 1e-9 * max(1, abs(v)))
    # DeLong AUC equals the Mann-Whitney U / (m n)
    y = rng.random(400) < .3; p = rng.random(400) + .3 * y
    from scipy.stats import mannwhitneyu
    U = mannwhitneyu(p[y], p[~y]).statistic; d = LS.delong(y, p, key=KEY)
    out['delong_auc'] = dict(delong=d['auc'], mw=float(U / (y.sum() * (~y).sum())), ok=abs(d['auc'] - U / (y.sum() * (~y).sum())) < 1e-12)
    # PAV equals sklearn's isotonic regression
    from sklearn.isotonic import IsotonicRegression
    z = rng.random(200); yy = (rng.random(200) < z).astype(float); o = np.argsort(z)
    out['pav'] = dict(ok=bool(np.allclose(LS.pav(yy[o]), IsotonicRegression().fit(z[o], yy[o]).predict(z[o]))))
    # CRPS from 99 quantiles vs the closed form for a normal forecast
    from scipy.stats import norm
    yv = rng.standard_normal(2000); Q = np.tile(norm.ppf(LS.TAUS), (2000, 1)); cq = LS.crps_quantiles(yv, Q).mean()
    cf = np.mean(yv * (2 * norm.cdf(yv) - 1) + 2 * norm.pdf(yv) - 1 / np.sqrt(np.pi))
    out['crps'] = dict(quantile=float(cq), closed=float(cf), rel=float(abs(cq - cf) / cf), ok=abs(cq - cf) / cf < .02)
    # interval score: worked example (l=0, u=1, alpha 0.2: y=1.5 -> 1 + 10*0.5 = 6; y=0.5 -> 1)
    out['interval_score'] = dict(ok=bool(np.allclose(LS.interval_score([1.5, .5, -.1], [0, 0, 0], [1, 1, 1], .2), [6., 1., 2.])))
    # Kupiec and Christoffersen: hand-computed example
    h = np.array([0] * 90 + [1] * 10); k = LS.kupiec(h, .05, key=KEY); lr = -2 * (90 * np.log(.95) + 10 * np.log(.05) - 90 * np.log(.9) - 10 * np.log(.1))
    c = LS.christoffersen(h, .05, key=KEY)
    out['kupiec'] = dict(lr=k['lr'], hand=float(lr), ok=abs(k['lr'] - lr) < 1e-9)
    out['christoffersen'] = dict(p_hit_after_hit=c['p_hit_after_hit'], ok=abs(c['p_hit_after_hit'] - 1.) < 1e-12 and c['lr_ind'] > 0)
    # PBO: pure noise ~ 0.5; one strong arm ~ 0
    M0 = rng.standard_normal((1600, 8)); M1 = M0.copy(); M1[:, 0] += .3
    p0, p1 = LS.pbo_cscv(M0, key=KEY)['pbo'], LS.pbo_cscv(M1, key=KEY)['pbo']
    out['pbo'] = dict(noise=p0, signal=p1, ok=.2 < p0 < .8 and p1 < .05)
    # Ledoit-Wolf: equal Sharpe (same distribution, independent) -> p not small; HAC SE close to the iid closed form (Memmel)
    a = rng.standard_normal(1500) * .01 + .0005; b = rng.standard_normal(1500) * .01 + .0005
    lw = LS.ledoit_wolf_sharpe(a, b, B=300, block=5, seed=1, key=KEY)
    sr1, sr2 = a.mean() / a.std(), b.mean() / b.std(); se_iid = np.sqrt((2 + .5 * (sr1 ** 2 + sr2 ** 2)) / 1500)
    out['ledoit_wolf'] = dict(se_hac=lw['se_ann'] / np.sqrt(365), se_iid=float(se_iid), p_two=lw['p_two'], ok=abs(lw['se_ann'] / np.sqrt(365) / se_iid - 1) < .25)
    # Politis-White: an iid series gets a short block, an AR(0.9) series a long one
    ar = np.zeros(3000); e = rng.standard_normal(3000)
    for t in range(1, 3000): ar[t] = .9 * ar[t - 1] + e[t]
    out['politis_white'] = dict(iid=LS.politis_white(e), ar09=LS.politis_white(ar), ok=LS.politis_white(e) < 3 and LS.politis_white(ar) > 10)
    # paired bootstrap: identical series -> est 0, p ~ 0.5 not significant; a shrunk lower tail -> significant
    r = LS.synth_returns(rng, 1500) if hasattr(LS, 'synth_returns') else rng.standard_t(4, 1500) * .02
    pb0 = LS.paired_boot(r, r, 'cvar', B=500, seed=1, mean_block=10, key=KEY); rr = np.where(r < 0, r * .7, r); pb1 = LS.paired_boot(rr, r, 'cvar', B=500, seed=1, mean_block=10, key=KEY)
    out['paired_boot'] = dict(same_est=pb0['est'], shrunk_t=pb1['t'], shrunk_p=pb1['p'], ok=pb0['est'] == 0 and pb1['p'] < .05)
    # river detectors: no alarm on a constant stream, an alarm after a step
    det = {}
    for nm, D_ in LS.DETECTORS.items():
        if nm in ('DDM', 'EDDM'):
            s0 = (rng.random(3000) < .1).astype(float); s1 = np.r_[(rng.random(1500) < .1), (rng.random(1500) < .6)].astype(float)
        else:
            s0 = rng.normal(0, 1, 3000); s1 = np.r_[rng.normal(0, 1, 1500), rng.normal(3 if nm != 'PageHinkley' else 5, 1, 1500)]
        d0 = D_(); a0 = sum(d0.update(v) for v in s0); d1 = D_(); fired = [i for i, v in enumerate(s1) if d1.update(v)]
        first = next((i for i in fired if i >= 1500), None)
        det[nm] = dict(alarms_no_change=int(a0), first_alarm_after_step=first, ok=(first is not None and first < 1500 + 400))
    out['detectors'] = det; out['detectors_ok'] = all(v['ok'] for v in det.values())
    out['ok'] = all(v.get('ok', True) for k, v in out.items() if isinstance(v, dict) and 'ok' in v) and out['detectors_ok']
    return out

# ------------------------------------------------------------------ A6: the trial wrapper refuses an unregistered call
@check
def A6():
    """the trial wrapper (2.9, methodology-R7): every backtest and forecast-evaluation entry point of lib, lib_engine and lib_stats refuses a
    call without a key and with an unregistered key, runs after registration, a rerun is registered again; a batch script that reaches
    for the unguarded implementations is refused by lib.audit_raw_calls (run by check_snapshot)"""
    out = {}
    G = lib.all_guarded()
    with lib.temp_register() as R:
        refused_none, refused_bad = {}, {}
        for nm, f in sorted(G.items()):
            try: f(); refused_none[nm] = False
            except lib.UnregisteredTrial: refused_none[nm] = True
            except Exception: refused_none[nm] = False
            try: f(key='0' * 64); refused_bad[nm] = False
            except lib.UnregisteredTrial: refused_bad[nm] = True
            except Exception: refused_bad[nm] = False
        k = R.register('test_family', 'A6 unit test', dict(x=1), ('2014-01-01', '2014-02-01'))
        r = LE.run('cex0', short=0., no_rf=True, capital=85., start='2025-01-01', key=k); ran_backtest = len(r['days']) > 0
        d = np.random.default_rng(1).standard_normal(300) + .2
        ran_forecast = LS.dm_hln(d, 1, key=k)['stat'] > 0 and bool(np.isfinite(lib.scored(pd.Series(d, index=pd.date_range('2022-01-01', periods=300, tz='UTC')), lib.S2, 1, key=k)).all())
        k2 = R.register('test_family', 'A6 unit test', dict(x=1), ('2014-01-01', '2014-02-01'))
        rerun_counted = k2 == k and any(x.get('note') == 'rerun' for x in R.T.rows())
    # the audit of batch scripts: a script with raw calls is refused, a clean one passes, b_L.py passes
    tmp = tempfile.mkdtemp(prefix='rv011_audit_', dir=os.path.join(lib.SCRATCH, 'rL'))
    bad_src = "import lib, lib_engine as LE, lib_stats as LS\nr = LE._run('cex0')\nt = LS._dm_hln([1, 2], 1)\nf = LS.dm_hln.__wrapped__\nfrom lib_stats import _stepm\n"
    good_src = "import lib, lib_stats as LS\nk = lib.register().register('F-VOL', 'x', {}, ())\nt = LS.dm_hln([1., 2., 3.], 1, key=k)\n"
    found = {}
    for nm, src in (('bad', bad_src), ('good', good_src)):
        fp = os.path.join(tmp, f'probe_{nm}.py'); open(fp, 'w').write(src)
        try: lib.audit_raw_calls(fp, force=True); found[nm] = 'passed'
        except lib.UnregisteredTrial as e: found[nm] = 'refused: ' + str(e)[:300]
    try: lib.audit_raw_calls(os.path.join(lib.HERE, 'b_L.py')); found['b_L.py'] = 'passed'
    except lib.UnregisteredTrial as e: found['b_L.py'] = 'refused: ' + str(e)[:200]
    import shutil; shutil.rmtree(tmp, ignore_errors=True)
    out.update(guarded_entry_points=sorted(G), n_guarded=len(G), refused_without_key=all(refused_none.values()), refused_unregistered_key=all(refused_bad.values()),
               not_refused=[n for n in G if not (refused_none[n] and refused_bad[n])], ran_backtest_after_register=ran_backtest, ran_forecast_after_register=bool(ran_forecast),
               rerun_registered_again=rerun_counted, audit=found)
    want = {'lib.har_benchmark', 'lib.scored', 'lib_engine.run', 'lib_engine.run_short', 'lib_engine.sleeve_crashbuy', 'lib_engine.sleeve_ladder', 'lib_engine.harvest_sleeve',
            'lib_engine.rangebid_pair'} | {'lib_stats.' + n for n in LS.GUARDED_NAMES}
    out['ok'] = (set(G) == want and out['refused_without_key'] and out['refused_unregistered_key'] and ran_backtest and bool(ran_forecast) and rerun_counted
                 and found['bad'].startswith('refused') and found['good'] == 'passed' and found['b_L.py'] == 'passed')
    return out

# ------------------------------------------------------------------ A7: label closure
@check
def A7():
    out = {}; days = pd.date_range('2020-01-01', periods=400, freq='D', tz='UTC'); rng = np.random.default_rng(1)
    X = rng.standard_normal((400, 2)); y = X @ np.array([.5, -.3]) + .1 * rng.standard_normal(400); H = 7
    refits = days[200::30]
    def poison(arr, H_):
        # a pair whose outcome closes after the first refit time: origin = refit - H + 1 day; give it an absurd label
        a = arr.copy(); i = int(np.flatnonzero(days == refits[0] - pd.Timedelta(days=H_ - 1))[0]); a[i] = 1e6 if a.dtype.kind == 'f' else a[i]; return a, i
    yp, i = poison(y, H)
    p0, _ = LS.wf_ols(days, X, y, H, refits, key=KEY); p1, _ = LS.wf_ols(days, X, yp, H, refits, key=KEY)
    m = (days >= refits[0]) & (days < refits[1]); out['wf_ols'] = bool(np.allclose(p0[m], p1[m]))
    yb = (y > 0).astype(float); ybp = yb.copy(); ybp[i] = 1 - yb[i]
    q0 = LS.wf_logit(days, X, yb, H, refits, key=KEY); q1 = LS.wf_logit(days, X, ybp, H, refits, key=KEY); out['wf_logit'] = bool(np.allclose(q0[m], q1[m]))
    pp = 1 / (1 + np.exp(-X[:, 0])); out['wf_platt'] = bool(np.allclose(LS.wf_platt(days, pp, yb, H, refits, key=KEY)[m], LS.wf_platt(days, pp, ybp, H, refits, key=KEY)[m]))
    out['wf_isotonic'] = bool(np.allclose(LS.wf_isotonic(days, pp, yb, H, refits, key=KEY)[m], LS.wf_isotonic(days, pp, ybp, H, refits, key=KEY)[m]))
    b0 = LS.wf_base_rate(days, yb, H, key=KEY); b1 = LS.wf_base_rate(days, ybp, H, key=KEY); j = int(np.flatnonzero(days == refits[0])[0]); out['wf_base_rate'] = bool(b0[j] == b1[j])
    zq = y.copy(); zq2 = zq.copy(); zq2[i] = -1e6; out['wf_quantile_pool'] = bool(LS.wf_quantile_pool(days, zq, H, .01, key=KEY)[j] == LS.wf_quantile_pool(days, zq2, H, .01, key=KEY)[j])
    # closed_pairs itself: a pair is usable iff origin + H <= refit
    out['closed_pairs'] = bool(lib.closed_pairs(days[10], days[[2, 3, 4]], 7).tolist() == [True, True, False])
    # the HAR port: magnitude's row rule fits rows [0, i - h): the label of row i - h closes after the fit day
    out['har_rows'] = 'fit on rows [0, i - h), as magnitude.walk (checked exactly by A3b)'
    # scorers refuse an origin later than window_end - H
    raised = False
    try: lib.check_origins(pd.DatetimeIndex([lib.T('2025-12-05')]), 7, lib.S2[1])
    except ValueError: raised = True
    out['scorer_raises'] = raised; out['scored_drops_late_origins'] = bool(len(lib.scored(pd.Series(1., index=pd.date_range('2025-11-20', '2025-12-08', tz='UTC')), lib.S2, 7, key=KEY)) == 12)
    covered = set(LS.FIT_FUNCTIONS)
    out['ok'] = all(out[k] for k in covered) and out['closed_pairs'] and raised and out['scored_drops_late_origins']
    return out

# ------------------------------------------------------------------ A8: the snapshot
@check
def A8():
    ok_hash = lib.check_snapshot()
    for m in ('magnitude', 'execlearn', 'trials', 'histstore', 'replayvenue'): lib.snap(m)
    bad = [n for n in lib.SNAP_MODULES if n in sys.modules and not os.path.abspath(sys.modules[n].__file__).startswith(lib.SNAP)]
    app_on_path = any(os.path.abspath(p or '.') == os.path.join(lib.ROOT, 'app') for p in sys.path)
    return dict(hashes_match=ok_hash, modules_outside_snapshot=bad, app_on_sys_path=app_on_path, ok=ok_hash and not bad and not app_on_path)

# ------------------------------------------------------------------ A9 (unit-test part): dsr always with var_sr
@check
def A9_dsr():
    raised = False
    try: LS.dsr(.05, 1000, 10, 0., 3., None)
    except ValueError: raised = True
    v = LS.dsr(.05, 1000, 10, 0., 3., 1e-3)
    TR = lib.snap('trials'); direct = TR.Trials.dsr(.05, 1000, 10, skew=0., kurt=3., var_sr=1e-3)
    # every .dsr( call in research_V0.11/*.py passes var_sr
    calls = []
    for f in glob.glob(os.path.join(lib.HERE, '*.py')):
        src = open(f, encoding='utf-8').read()
        for mm in re.finditer(r'\.dsr\(([^)]*)\)', src):
            calls.append((os.path.basename(f), 'var_sr' in mm.group(1) or mm.group(1).count(',') >= 5))
    bad = [c for c in calls if not c[1]]
    return dict(raises_without_var_sr=raised, value=v, equals_trials_dsr=v == direct, calls=len(calls), calls_without_var_sr=bad, ok=raised and v == direct and not bad)

@check
def A9_power_table():
    p = os.path.join(lib.OUT, 'power.csv'); h = os.path.join(lib.OUT, 'power.sha256')
    if not (os.path.exists(p) and os.path.exists(h)): return dict(ok=False, why='power.csv not written yet')
    P = pd.read_csv(p); want = open(h).read().split()[0]
    import lib_power as LP, pickle
    T_ = pickle.load(open(os.path.join(lib.OUT, 'L', 'templates.pkl'), 'rb')); LP.build_arms(T_['rates'], T_['metric_ratio'])
    arms = set(a['arm'] for a in LP.ARMS); have = set(P.arm[P.kind == 'arm'])
    return dict(rows=int(len(P)), arms=len(have), missing=sorted(arms - have), hash_ok=lib.sha256_file(p) == want, nonrejection_rows=int((P.kind == 'nonrejection').sum()),
                ok=lib.sha256_file(p) == want and arms == have and len(arms) == 124)

# ------------------------------------------------------------------ A10: the synthetic replay book
@check
def A10():
    _, _, B, _ = lib.replay_book('2024-09-29', '2026-12-10', rows=False); q = lib.cex_quotes()
    j = B.reindex(q.index)
    cover = int(j.bid.notna().sum()); eq = bool(np.array_equal(j.bid.values, q.bid.values) and np.array_equal(j.ask.values, q.ask.values))
    pre = B[B.index < q.index[0]]; m = lib.minutes('2024-09-29', '2024-10-01'); mc = m.close.reindex(pre.index)
    pad_ok = bool(mc.notna().all() and np.allclose(pre.bid.values, mc.values * (1 - 2.2e-4)) and np.allclose(pre.ask.values, mc.values * (1 + 2.2e-4)))
    book, trades, _, _ = lib.replay_book('2025-03-03', '2025-03-04')
    RV = lib.snap('replayvenue'); LB = lib.snap('livebot')
    v = RV.ReplayVenue(book, trades, limits=LB.Limits({'baseMin': .00026, 'quoteMin': 10.}), fm=0., ft=0., bal={'USD': 1000., 'BTC': 0.})
    t0 = book[0][0]; v.step(t0 + 60); qd = v._quote()
    o1 = v.place('a10-1', 'buy', 'Limit', .001, price=qd['bid'], extra={'postOnly': True}); o2 = v.place('a10-2', 'buy', 'Limit', .001, price=qd['ask'] * 1.001)
    for k in range(1, 240): v.step(t0 + 60 + 60 * k)
    st = {c: v.ords[c]['status'] for c in ('a10-1', 'a10-2')}
    accepted = o1['status'] in ('open', 'filled') and o2['status'] == 'filled'
    return dict(quote_minutes=int(len(q)), covered=cover, bid_ask_identical=eq, pre_quote_pad_ok=pad_ok, venue_orders=st, venue_accepts=accepted,
                book_cols=list(RV.BOOK_COLS), trade_cols=list(RV.TRADE_COLS), ok=eq and cover == len(q) and pad_ok and accepted)

def main(names=None):
    global KEY
    p = os.path.join(lib.OUT, 'L', 'acceptance.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    try: old = json.load(open(p))
    except Exception: old = {}
    for n, fn in RES.items():
        if names and n not in names: continue
        t0 = time.time()
        try:
            with lib.temp_register() as TR_:
                KEY = TR_.register('unit_test', f'test_lib.{n}', dict(check=n), ())
                r = fn()
        except Exception as e:
            import traceback; r = dict(ok=False, error=repr(e), trace=traceback.format_exc()[-2000:])
        r['seconds'] = round(time.time() - t0, 1); old[n] = r
        print(n, 'OK' if r.get('ok') else 'FAIL', r['seconds'], 's', flush=True)
        json.dump(old, open(p, 'w'), indent=1, default=str)
    return old

if __name__ == '__main__':
    main(sys.argv[1:] or None)
