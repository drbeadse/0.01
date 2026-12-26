#!/usr/bin/env python3
"""research_V0.12 design input for design/power.md: OUTCOME-FREE power and size computations.

Reads no market data, no price, no return series, no outcome of any batch. Every series below is synthetic (fixed round-number worlds,
written before this script ran, not fitted to anything), and the only external numbers are constants printed in research_V0.11 result
files and quoted in power.md (tracking SDs of published pairs from out/D5/RESULTS_D5.md "Inputs"; the placebo SD of out/D6/RESULTS_D6.md;
window lengths of PREREG 2.3). research_V0.11/lib.py and lib_stats.py are imported read-only (bytecode writing is switched off; only the
unguarded helpers kv_cv, fixedb_cv_sim (cached file, read only), _fixedb_t, cvar, dsr and lib.synthetic are used). Nothing is registered in
any trial register: these computations choose a design, not an arm, and read no outcome (power.md section 9).

Sections (each writes one key of power_md_sims.json):
  A  analytic MDE of a mean daily difference under the V0.11 money rule and under simpler designs; years needed per effect size
  B  the t-equivalent of the DSR >= 0.95 bar at the V0.11 family N (lib_stats.dsr through the trials snapshot)
  C  matched-risk endpoint: a vol-target overlay on a trend core; noise of (arm - twin) vs (arm - fixed-fraction twin); power of the
     V0.11-type intersection rule vs the one-endpoint matched test; common random numbers across planted effects
  D  minute data for risk: daily squared downside return vs realized downside semivariance from 288 five-minute returns, for the
     matched-risk downside endpoint; equivalent sample-size gain
  E  cross-frame null correlation of a counter-move statistic ("rise within a fall") on synthetic minutes; n_eff, GLS pooling gain,
     max-t critical value vs Bonferroni
  F  forward vault: LD-OBF group-sequential (26 looks, 28-day grid) and mSPRT (app/seqtest.py form, r = 0.1, e >= 20) power by 6, 12
     and 24 months, with the calendar floor; harm detection
  G  cross-asset replication: correlation of the matched-risk estimate across K synthetic assets; n_eff
Run: OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice -n 10 python3 power_md_sims.py [sections]   (about 30-60 seconds in all, one core)"""
import os, sys, json, math, time
sys.dont_write_bytecode = True
import numpy as np
from scipy import stats as sst
from scipy.signal import lfilter

HERE = os.path.dirname(os.path.abspath(__file__))
R11 = os.path.abspath(os.path.join(HERE, '..', '..', 'research_V0.11'))
sys.path.insert(0, R11)
import lib, lib_stats as LS                        # read-only use (see the docstring)

OUT = os.path.join(HERE, 'power_md_sims.json')
SEED = 20261222
Zq = sst.norm.ppf
KV95 = float(LS.kv_cv(.1, .95))
_FB = LS.fixedb_cv_sim('bartlett', .1)             # cached quantiles (read only)
_FBL = np.array(sorted(_FB)); _FBV = np.array([_FB[k] for k in _FBL])
def fb_cv(alpha): return float(np.interp(1 - alpha, _FBL, _FBV))

def fb_t(X, b=.1):
    """fixed-b (Bartlett, b = 0.1) t of the mean of each row: the Kiefer-Vogelsang partial-sum form (exact for integer M)"""
    X = np.atleast_2d(np.asarray(X, float)); R_, T = X.shape; M = int(round(b * T)); m = X.mean(1); Xc = X - m[:, None]; S = np.cumsum(Xc, 1)
    v = 2 / (T * M) * (S[:, :-1] ** 2).sum(1) - 2 / (T * M) * (S[:, :T - M - 1] * S[:, M:T - 1]).sum(1)
    return m / np.sqrt(np.maximum(v, 1e-300) / T)

def cvar_t(ra, rb, lag=10, a=.05):
    """t of CVaR_a(ra) - CVaR_a(rb) with the influence-function HAC SE (as research_V0.11/lib_power._dcvar_t), row by row"""
    out = np.empty(ra.shape[0]); dif = np.empty(ra.shape[0])
    for i in range(ra.shape[0]):
        x = []
        for r in (ra[i], rb[i]):
            q = np.quantile(r, a); I = r <= q; es = r[I].mean(); x.append(((r * I - q * (I - a)) / a - es, es))
        z = x[0][0] - x[1][0]; n = len(z); zc = z - z.mean(); v = zc @ zc / n
        for k in range(1, lag + 1): v += 2 * (1 - k / (lag + 1)) * (zc[k:] @ zc[:-k]) / n
        dif[i] = x[0][1] - x[1][1]; out[i] = dif[i] / math.sqrt(max(v, 1e-300) / n)
    return out, dif

# ------------------------------------------------------------------ constants quoted from research_V0.11 (power.md section 1)
SIG_D = dict(placebo=0.00493, short_half=0.00633 / 2, V7=0.00633, v7q=0.00717, v7z=0.00940)      # daily SD of candidate - V7ns
SIG_ANN = {k: v * math.sqrt(365) * 100 for k, v in SIG_D.items()}                                    # points a year
DAYS = dict(S1=2922, S2=1438, S12=4360)

def sec_A():
    zb = Zq(.8)
    def solve(f, lo=0., hi=20.):
        for _ in range(80):
            mid = (lo + hi) / 2
            if f(mid) < .8: lo = mid
            else: hi = mid
        return (lo + hi) / 2
    y1, y2, y12 = DAYS['S1'] / 365, DAYS['S2'] / 365, DAYS['S12'] / 365
    P = lambda ir, y, c: sst.norm.cdf(ir * math.sqrt(y) - c)
    des = {
        'V011: t>=3.8 in S1 and in S2': solve(lambda ir: P(ir, y1, 3.8) * P(ir, y2, 3.8)),
        'V011 + DSR (t~4.1, N 77) in S2': solve(lambda ir: P(ir, y1, 3.8) * P(ir, y2, 4.1)),
        'pooled S1+S2, t>=3.8': solve(lambda ir: P(ir, y12, 3.8)),
        'S2 only, one-sided 5%': solve(lambda ir: P(ir, y2, Zq(.95))),
        'pooled S1+S2, one-sided 5%, m=1': solve(lambda ir: P(ir, y12, Zq(.95))),
        'pooled S1+S2, Holm m=3': solve(lambda ir: P(ir, y12, Zq(1 - .05 / 3))),
        'pooled S1+S2, Holm m=6': solve(lambda ir: P(ir, y12, Zq(1 - .05 / 6))),
        'pooled S1+S2, two-sided 5%': solve(lambda ir: P(ir, y12, Zq(.975))),
    }
    mde = {k: dict(IR=round(v, 3), **{f'pts_{s}': round(v * SIG_ANN[s], 1) for s in SIG_ANN}) for k, v in des.items()}
    years = {}
    for s, sa in SIG_ANN.items():
        for d in (1, 2, 3, 5, 10):
            ir = d / sa
            years[f'{s}|{d}'] = dict(one_sided_5=round(((Zq(.95) + zb) / ir) ** 2, 1), holm3=round(((Zq(1 - .05 / 3) + zb) / ir) ** 2, 1),
                                    hurdle38=round(((3.8 + zb) / ir) ** 2, 1))
    # the ceiling of an intersection rule whose second condition is "point estimate of the annual mean return difference >= -1 point"
    ceil = {}
    for s in ('placebo', 'V7', 'v7z'):
        for lab, y in (('S2', y2), ('S1+S2', y12), ('vault 730 d', 2.0)):
            se = SIG_ANN[s] / math.sqrt(y)
            ceil[f'{s}|{lab}'] = {f'true {mu:+g}': round(float(sst.norm.cdf((mu + 1) / se)), 3) for mu in (0, -1, -1.4, -2.8, -5.3)}
    # Holm / Bonferroni one-sided critical values and the MDE factor relative to one arm
    holm = {m: dict(z=round(Zq(1 - .05 / m), 3), mde_factor=round((Zq(1 - .05 / m) + zb) / (Zq(.95) + zb), 3)) for m in (1, 2, 3, 4, 6, 10, 16, 33)}
    return dict(sig_ann=SIG_ANN, mde=mde, years=years, iut_ceiling=ceil, holm=holm,
                one_vs_two_sided=dict(factor=round((Zq(.95) + zb) / (Zq(.975) + zb), 3), days_factor=round(((Zq(.95) + zb) / (Zq(.975) + zb)) ** 2, 3)))

def sec_B():
    out = {}
    n = DAYS['S2']
    for N in (3, 37, 68, 77, 100, 150, 300):
        for sk, ku in ((0., 3.), (2., 20.)):
            lo, hi = 0., 10.
            for _ in range(60):
                t = (lo + hi) / 2
                v = LS.dsr(t / math.sqrt(n), n, N, sk, ku, 1. / n)
                if v < .95: lo = t
                else: hi = t
            out[f'N{N}|skew{sk:g}|kurt{ku:g}'] = round((lo + hi) / 2, 3)
    return dict(n=n, t_for_dsr95=out)

# ------------------------------------------------------------------ synthetic BTC-like daily world (round numbers fixed a priori)
W0 = dict(phi=.97, cv=.5, sig=.0355, nu=4, burn=300, note='daily log-vol AR(1) phi 0.97, CV(sigma) 0.5, mean daily sigma 3.55% '
          '(68%/yr, hold arithmetic from RESULTS_L.md L.5), Student-t(4) shocks; trend core 0.5*(p>MA20)+0.5*(p>MA100); overlay '
          'lambda = min(1, 0.9 sigma_bar / EWMA(0.94) sigma-hat); matched twin f*_t = expanding exposure-weighted mean of lambda (sum lambda e / sum e), lagged')

def daily_world(nw, n, rng, drift, cv=.5, phi=.97, sig=.0355, nu=4, burn=300, z=None, eta=None):
    N = n + burn; s_h = math.sqrt(math.log(1 + cv ** 2))
    if eta is None: eta = rng.normal(0, s_h * math.sqrt(1 - phi ** 2), (nw, N))
    h = lfilter([1.], [1., -phi], eta, axis=1)
    sigma = sig * np.exp(h - s_h ** 2 / 2)
    if z is None: z = rng.standard_t(nu, (nw, N)) / math.sqrt(nu / (nu - 2))
    r = np.clip(drift + sigma * z, -.8, None)
    return r, sigma

def ma(x, w):
    c = np.cumsum(x, 1); o = np.full(x.shape, np.nan); o[:, w - 1:] = c[:, w - 1:] - np.concatenate([np.zeros((x.shape[0], 1)), c[:, :-w]], 1); return o / w

def core_and_overlay(r, sig=.0355):
    lp = np.cumsum(np.log1p(r), 1)
    e = .5 * (lp > ma(lp, 20)) + .5 * (lp > ma(lp, 100)); e = np.concatenate([np.zeros((r.shape[0], 1)), e[:, :-1]], 1)    # decided at t-1
    v = lfilter([.06], [1., -.94], np.concatenate([np.full((r.shape[0], 1), sig ** 2), r[:, :-1] ** 2], 1), axis=1)       # EWMA of r_{t-1}^2
    v = v / (1 - .94 ** np.arange(1, r.shape[1] + 1))[None, :] * 1.0
    lam = np.minimum(1., .9 * sig / np.sqrt(np.maximum(v, 1e-12)))
    num = np.cumsum(lam * e, 1); den = np.cumsum(e, 1)                     # exposure-weighted: the matched twin holds the arm's mean exposure
    f = np.where(den > 0, num / np.maximum(den, 1e-12), 1.); f = np.concatenate([np.ones((r.shape[0], 1)), f[:, :-1]], 1)
    return e, lam, f

def cagr(r): return (np.exp(np.log1p(r).sum(1) * 365 / r.shape[1]) - 1) * 100

def sec_C():
    rng = np.random.default_rng(SEED + 3); out = {}
    for scen, drift in (('history-like drift 0.15%/day', .0015), ('central-like drift 0.05%/day', .0005)):
        for n, nw in ((730, 1000), (1438, 1000), (4360, 400)):
            r, sigma = daily_world(nw, n, rng, drift); e, lam, f = core_and_overlay(r)
            sl = slice(-n, None); r, e, lam, f = r[:, sl], e[:, sl], lam[:, sl], f[:, sl]
            rb = e * r; ra = lam * e * r; rm = f * e * r
            dp = ra - rb; dm = ra - rm
            fx = (lam * e).sum(1, keepdims=True) / np.maximum(e.sum(1, keepdims=True), 1e-12)   # ex-post window match (exposures only)
            dx = ra - fx * e * r
            row = dict(worlds=nw, days=n, mean_exposure_core=round(float(e.mean()), 3), mean_lambda_long=round(float((lam * (e > 0)).sum() / (e > 0).sum()), 3),
                       sd_plain_pts=round(float(np.median(dp.std(1)) * math.sqrt(365) * 100), 2), sd_matched_pts=round(float(np.median(dm.std(1)) * math.sqrt(365) * 100), 2),
                       mean_plain_pts=round(float(np.median(dp.mean(1)) * 365 * 100), 2), mean_matched_pts=round(float(np.median(dm.mean(1)) * 365 * 100), 2),
                       cagr_core=round(float(np.median(cagr(rb))), 1), cagr_overlay=round(float(np.median(cagr(ra))), 1), cagr_matched=round(float(np.median(cagr(rm))), 1))
            row['sd_matched_expost_pts'] = round(float(np.median(dx.std(1)) * math.sqrt(365) * 100), 2); row['mean_matched_expost_pts'] = round(float(np.median(dx.mean(1)) * 365 * 100), 2)
            row['days_factor_matched_vs_plain'] = round((row['sd_matched_pts'] / row['sd_plain_pts']) ** 2, 3)
            tcv, dcv = cvar_t(ra, rb); cvb = np.array([LS.cvar(x) for x in rb])
            row['cvar_cut_vs_core_pct'] = round(float(np.median(dcv / np.abs(cvb))) * 100, 1); row['cvar_t_vs_core_median'] = round(float(np.median(tcv)), 2)
            tcm, dcm = cvar_t(ra, rm); cvm = np.array([LS.cvar(x) for x in rm])
            row['cvar_diff_vs_matched_pct'] = round(float(np.median(dcm / np.abs(cvm))) * 100, 1)
            pw = {}
            for dlt in (0, 1, 2, 3, 5, 10, 15, 20):                     # planted timing edge in points a year, the SAME worlds for every delta (CRN)
                add = dlt / 100 / 365
                ret_ok = (dp + add).mean(1) * 365 * 100 >= -1
                iut = (tcv >= Zq(.95)) & ret_ok; iut38 = (tcv >= 3.8) & ret_ok
                tm = fb_t(dm + add); tx = fb_t(dx + add)
                pw[f'{dlt}'] = dict(iut_v011_like=round(float(iut.mean()), 3), iut_with_3p8=round(float(iut38.mean()), 3),
                                    return_condition_alone=round(float(ret_ok.mean()), 3),
                                    matched_one_sided=round(float((tm >= KV95).mean()), 3), matched_holm3=round(float((tm >= fb_cv(.05 / 3)).mean()), 3),
                                    matched_expost_one_sided=round(float((tx >= KV95).mean()), 3))
            row['power'] = pw
            out[f'{scen}|{n}'] = row
    # CRN illustration: Monte Carlo SE of a power DIFFERENCE between two planted effects, same worlds vs independent worlds
    return dict(world=W0, cells=out)

def sec_D():
    rng = np.random.default_rng(SEED + 4); M = 288; out = {}
    u = np.sqrt(1 + .6 * np.cos(2 * np.pi * (np.arange(M) + .5) / M)); u = u / np.sqrt((u ** 2).mean())
    for cv, pj in ((.3, 0.), (.5, 0.), (.5, .05), (.8, .05)):
        n = 1438; burn = 300; N = n + burn; nw = 150; res = dict(t_daily=[], t_rs=[], t_rv=[], t_daily_plain=[], t_rs_plain=[]); lrr = dict(daily=[], rs=[])
        for w in range(nw):
            s_h = math.sqrt(math.log(1 + cv ** 2)); h = lfilter([1.], [1., -.97], rng.normal(0, s_h * math.sqrt(1 - .97 ** 2), N)); sigma = .0355 * np.exp(h - s_h ** 2 / 2)
            z = rng.standard_t(4, (N, M)) / math.sqrt(2.) * u[None, :] / math.sqrt(M)
            x = sigma[:, None] * z
            if pj > 0:
                J = rng.random(N) < pj; slot = rng.integers(0, M, N); x[np.arange(N)[J], slot[J]] += rng.normal(0, 1., J.sum()) * sigma[J]
            r = x.sum(1)
            e, lam, f = core_and_overlay(r[None, :]); e, lam, f = e[0, -n:], lam[0, -n:], f[0, -n:]
            r = r[-n:]; x = x[-n:]
            Dd = np.minimum(r, 0) ** 2; RS = (np.minimum(x, 0) ** 2).sum(1); RV2 = (x ** 2).sum(1) / 2
            wm = (f * e) ** 2 - (lam * e) ** 2              # matched-risk downside endpoint: twin scaled by f* minus the overlay
            wp = e ** 2 - (lam * e) ** 2                    # plain endpoint (V0.11's d_t): twin minus the overlay
            t = fb_t(np.vstack([wm * Dd, wm * RS, wm * RV2, wp * Dd, wp * RS]))
            for k, v in zip(('t_daily', 't_rs', 't_rv', 't_daily_plain', 't_rs_plain'), t): res[k].append(v)
            for k_, y_ in (('daily', wm * Dd), ('rs', wm * RS)):                 # long-run variance / marginal variance (Bartlett, M = 0.1 n)
                yc = y_ - y_.mean(); M_ = int(.1 * n); v0 = yc @ yc / n; lr = v0 + 2 * sum((1 - k / (M_ + 1)) * (yc[k:] @ yc[:-k]) / n for k in range(1, M_ + 1)); lrr[k_].append(lr / v0)
        row = {k: dict(mean=round(float(np.mean(v)), 2), sd=round(float(np.std(v)), 2)) for k, v in res.items()}
        row['sample_size_gain_rs_vs_daily_matched'] = round((row['t_rs']['mean'] / row['t_daily']['mean']) ** 2, 2) if row['t_daily']['mean'] > 0 else None
        row['sample_size_gain_rv_vs_daily_matched'] = round((row['t_rv']['mean'] / row['t_daily']['mean']) ** 2, 2) if row['t_daily']['mean'] > 0 else None
        row['sample_size_gain_rs_vs_daily_plain'] = round((row['t_rs_plain']['mean'] / row['t_daily_plain']['mean']) ** 2, 2)
        row['lrv_over_var_daily'] = round(float(np.median(lrr['daily'])), 1); row['lrv_over_var_rs'] = round(float(np.median(lrr['rs'])), 1)
        row['effective_days_daily'] = round(n / row['lrv_over_var_daily'], 0); row['effective_days_rs'] = round(n / row['lrv_over_var_rs'], 0)
        row['power_matched_daily_one_sided'] = round(float(np.mean(np.array(res['t_daily']) >= KV95)), 3)
        row['power_matched_rs_one_sided'] = round(float(np.mean(np.array(res['t_rs']) >= KV95)), 3)
        out[f'cv{cv}|jumps{pj}'] = dict(worlds=nw, days=n, **row)
    return dict(note='S2 length, 288 five-minute returns a day, intraday U-shape, Student-t(4) shocks, optional jumps N(0, sigma_t^2) on 5%/10% of days; '
                     'endpoint = mean of w_t x DS_t, w = (f* e)^2 - (lambda e)^2 (matched) or e^2 - (lambda e)^2 (plain); DS_t = min(r_t,0)^2 (daily), '
                     'RS-_t (realized downside semivariance) or RV_t/2', cells=out)

def sec_E():
    rng = np.random.default_rng(SEED + 5); days = 730; Mn = days * 1440; P = 150
    child = (5, 15, 30, 60, 120, 240, 360, 720, 1440); parent = (15, 60, 120, 240, 720, 1440, 1440, 2880, 10080)
    tr, tf, tc = [], [], []
    prof = np.sqrt(1 + .35 * np.cos(2 * np.pi * (np.arange(1440) + .5) / 1440)); prof /= np.sqrt((prof ** 2).mean())
    for p in range(P):
        s_h = math.sqrt(math.log(1.25)); h = lfilter([1.], [1., -.97], rng.normal(0, s_h * math.sqrt(1 - .97 ** 2), days)); sd = .03 * np.exp(h - s_h ** 2 / 2)
        m = (rng.standard_t(4, (days, 1440)) / math.sqrt(2.) * prof[None, :] / math.sqrt(1440) * sd[:, None]).ravel()
        rowr, rowf, rowc = [], [], []
        for c, pa in zip(child, parent):
            Lc = Mn // pa * pa; x = m[:Lc]
            rc = x.reshape(-1, c).sum(1); rp = x.reshape(-1, pa).sum(1); k = pa // c
            prev_par = np.repeat(np.r_[np.nan, rp[:-1]], k)                     # direction of the previous parent candle
            nxt = np.r_[rc[1:], np.nan]
            ev_rf = (prev_par < 0) & (rc > 0) & np.isfinite(nxt)                # a rise within a fall
            ev_fr = (prev_par > 0) & (rc < 0) & np.isfinite(nxt)                # a fall within a rise
            for ev, lst in ((ev_rf, rowr), (ev_fr, rowf)):
                y = nxt[ev]; lst.append(y.mean() / (y.std(ddof=1) / math.sqrt(len(y))))
            y = nxt[np.isfinite(nxt)] * np.sign(rc[np.isfinite(nxt)]); rowc.append(y.mean() / (y.std(ddof=1) / math.sqrt(len(y))))
        tr.append(rowr); tf.append(rowf); tc.append(rowc)
    out = {}
    for name, T in (('rise_within_fall', np.array(tr)), ('fall_within_rise', np.array(tf)), ('lag1_continuation', np.array(tc))):
        Rm = np.corrcoef(T.T); K = len(child); one = np.ones(K)
        try: gls = float(one @ np.linalg.solve(Rm, one))
        except np.linalg.LinAlgError: gls = float('nan')
        mx = T.max(1)
        out[name] = dict(sd_of_t=[round(float(v), 3) for v in T.std(0)], mean_offdiag_corr=round(float((Rm.sum() - K) / (K * (K - 1))), 3),
                         adjacent_corr=[round(float(Rm[i, i + 1]), 3) for i in range(K - 1)], n_eff_equicorr=round(float(K ** 2 / Rm.sum()), 2),
                         gls_pooling_gain=round(gls, 2), maxt_cv95=round(float(np.quantile(mx, .95)), 3), bonferroni_cv95=round(float(Zq(1 - .05 / K)), 3),
                         corr=[[round(float(v), 3) for v in row] for row in Rm])
    events = {}
    return dict(paths=P, days=days, child_min=child, parent_min=parent, stats=out,
                note='null world: zero drift, daily log-vol AR(1) (phi 0.97, CV 0.5), intraday U-shape, t(4) minute shocks; event = child candle against '
                     'the previous parent candle; outcome = the next child candle return; t with iid SE (null outcomes are serially uncorrelated here)')

# ------------------------------------------------------------------ forward vault: LD-OBF boundaries and the mSPRT
def obf_bounds(alpha, looks, rng, paths=400000):
    t = np.arange(1, looks + 1) / looks
    spend = 2 - 2 * sst.norm.cdf(Zq(1 - alpha / 2) / np.sqrt(t))
    inc = rng.standard_normal((paths, looks)); S = np.cumsum(inc, 1); Zk = S / np.sqrt(np.arange(1, looks + 1))
    alive = np.ones(paths, bool); b = np.empty(looks); prev = 0.
    for k in range(looks):
        target = (spend[k] - prev) * paths; z = np.sort(Zk[alive, k])[::-1]
        idx = int(round(target)); b[k] = z[idx - 1] if idx >= 1 else max(z[0] + 1e-6, 8.)
        if idx < 1: b[k] = 10.
        alive &= ~(Zk[:, k] >= b[k]); prev = spend[k]
    return b

def sec_F():
    rng = np.random.default_rng(SEED + 6); out = {}
    look_days = 28 * np.arange(1, 27)                     # days 28..728 (the 2.10 grid inside a 730-day box)
    bnd = {a: obf_bounds(a, 26, rng) for a in (.05, .025, .0125)}
    out['bounds_z_alpha05_first3_last3'] = [round(float(v), 3) for v in list(bnd[.05][:3]) + list(bnd[.05][-3:])]
    paths = 20000; n = np.arange(1, 729); r2 = .01; yk = look_days / 365.
    res = {}
    for ir in (-5., -3., -2., -1., 0., .25, .5, 1., 1.5, 2., 3., 4.):
        mu = ir / math.sqrt(365)
        S = np.cumsum(rng.standard_normal((paths, 728)) + mu, 1)
        Zl = S[:, look_days - 1] / np.sqrt(look_days)
        row = {}
        for a, b in bnd.items():
            cross = Zl >= b[None, :]
            first = np.where(cross.any(1), cross.argmax(1), 99)
            crossf = cross & (look_days >= 196)[None, :]       # calendar floor: no pass before day 196
            firstf = np.where(crossf.any(1), crossf.argmax(1), 99)
            for lab, dmax in (('6m', 182), ('12m', 364), ('24m', 728)):
                kmax = int(np.searchsorted(look_days, dmax, side='right'))
                row[f'gst_a{a}_{lab}'] = round(float((firstf < kmax).mean()), 4)
            row[f'gst_a{a}_noFloor_24m'] = round(float((first < 26).mean()), 4)
        # the return harm bound of 2.10 (one-sided 95% UCB of the annual mean below -1 point at any look), known-variance form:
        # stop at look k if Z_k < -1.866 - m sqrt(y_k), m = 1 point / (the family's annual tracking SD in points)
        for lab_s, sa in (('sd18', 17.96), ('sd9', 9.42)):
            m_ = 1. / sa; stop = Zl < (-1.866 - m_ * np.sqrt(yk))[None, :]
            fs = np.where(stop.any(1), stop.argmax(1), 99)
            for lab, dmax in (('6m', 182), ('12m', 364), ('24m', 728)):
                kmax = int(np.searchsorted(look_days, dmax, side='right'))
                row[f'harm_bound_{lab_s}_{lab}'] = round(float((fs < kmax).mean()), 4)
        # mSPRT of app/seqtest.py with known variance (s = 1, tau = r s, r = 0.1), read daily from day 28: pass at L >= 20 and S > 0;
        # the same e-process read in the harm direction: kill at L >= 20 and S < 0
        logL = -.5 * np.log1p(n * r2)[None, :] + r2 * S ** 2 / (2 * (1 + n * r2))[None, :]
        big = (logL >= math.log(20)) & (n[None, :] >= 28)
        fh = np.where((big & (S > 0)).any(1), (big & (S > 0)).argmax(1), 9999)
        fk = np.where((big & (S < 0)).any(1), (big & (S < 0)).argmax(1), 9999)
        for lab, dmax in (('6m', 182), ('12m', 364), ('24m', 728)):
            row[f'msprt_pass_{lab}'] = round(float((fh < dmax).mean()), 4); row[f'msprt_kill_{lab}'] = round(float((fk < dmax).mean()), 4)
        res[f'IR {ir:g}'] = row
        del S, logL, big
    out['by_IR'] = res
    out['check_vs_D5_noFloor_24m_IR123'] = [res['IR 1']['gst_a0.05_noFloor_24m'], res['IR 2']['gst_a0.05_noFloor_24m'], res['IR 3']['gst_a0.05_noFloor_24m']]
    out['paths'] = paths
    return out

def sec_G():
    rng = np.random.default_rng(SEED + 7); out = {}
    K = 6; n = 1438; nw = 400; burn = 300; N = n + burn
    for lab, rz, rh in (('crypto-like rho_r 0.75, rho_vol 0.8', .75, .8), ('mid rho_r 0.5, rho_vol 0.5', .5, .5), ('traditional rho_r 0.15, rho_vol 0.3', .15, .3)):
        s_h = math.sqrt(math.log(1.25)); es = s_h * math.sqrt(1 - .97 ** 2)
        c_eta = rng.normal(0, es, (nw, 1, N)); i_eta = rng.normal(0, es, (nw, K, N)); eta = math.sqrt(rh) * c_eta + math.sqrt(1 - rh) * i_eta
        tdf = lambda sh: rng.standard_t(4, sh) / math.sqrt(2.)
        z = math.sqrt(rz) * tdf((nw, 1, N)) + math.sqrt(1 - rz) * tdf((nw, K, N))
        est = np.empty((nw, K)); estp = np.empty((nw, K))
        for k in range(K):
            r, sig = daily_world(nw, n, rng, .0008, eta=eta[:, k, :], z=z[:, k, :]); e, lam, f = core_and_overlay(r)
            r, e, lam, f = r[:, -n:], e[:, -n:], lam[:, -n:], f[:, -n:]
            est[:, k] = fb_t(lam * e * r - f * e * r); estp[:, k] = fb_t(lam * e * r - e * r)
        Rm = np.corrcoef(est.T); Rp = np.corrcoef(estp.T); one = np.ones(K)
        out[lab] = dict(assets=K, worlds=nw, days=n, mean_corr_matched=round(float((Rm.sum() - K) / (K * (K - 1))), 3), n_eff_matched=round(float(K ** 2 / Rm.sum()), 2),
                        gls_gain_matched=round(float(one @ np.linalg.solve(Rm, one)), 2), mean_corr_plain=round(float((Rp.sum() - K) / (K * (K - 1))), 3),
                        n_eff_plain=round(float(K ** 2 / Rp.sum()), 2))
    return out

def sec_H():
    """arithmetic only (no simulation, no data): forward MDE80 from section F, goal-derived effects of interest, per-frame event MDEs"""
    R = json.load(open(OUT)); F = R['F']['by_IR']; out = {}
    irs = [k for k in F if float(k.split()[1]) >= 0]; grid = sorted(float(k.split()[1]) for k in irs)
    def mde(col, target=.8):
        pts = [(g, F[f'IR {g:g}'][col]) for g in grid]
        for (g0, p0), (g1, p1) in zip(pts[:-1], pts[1:]):
            if p0 < target <= p1: return round(g0 + (g1 - g0) * (target - p0) / (p1 - p0), 2)
        return None
    out['forward_MDE80_IR'] = {f'{c}': mde(c) for c in ('gst_a0.05_12m', 'gst_a0.05_24m', 'gst_a0.025_12m', 'gst_a0.025_24m', 'gst_a0.0125_24m', 'msprt_pass_12m', 'msprt_pass_24m')}
    out['forward_MDE80_pts'] = {c: {s: (round(v * SIG_ANN[s], 1) if v else None) for s in SIG_ANN} for c, v in out['forward_MDE80_IR'].items()}
    # the fixed-fraction line from D7.3 (printed: cap 1 annual mean 68.1%, SD 53.4%, log drift 53.9%) and a central row (V7ns CAGR 22%,
    # goal_feasibility.md Q1 central 20-25%): log growth g(c) = c mu - c^2 s^2 / 2
    s2h = .534 ** 2 / 2; line = {}
    for lab, g1 in (('history (D7.3)', .539), ('central (V7ns CAGR 22%)', math.log(1.22))):
        mu = g1 + s2h; line[lab] = {f'cap {c}': dict(log_growth_pts=round((c * mu - c * c * s2h) * 100, 1), cagr_pts=round((math.exp(c * mu - c * c * s2h) - 1) * 100, 1),
                                                    cost_vs_cap1_cagr_pts=round((math.exp(g1) - math.exp(c * mu - c * c * s2h)) * 100, 1)) for c in (1., .85, .75, .5)}
    out['fixed_fraction_line'] = line
    # goal-derived effects of interest (power.md section 4) and their power under the best honest designs
    zb = Zq(.8); fam = {
        'F-RISK overlay, +1 pt/yr at matched risk (sd_match 12.6, synthetic sec C)': (1., 12.6),
        'F-RISK overlay, +1.5 pt/yr at matched risk': (1.5, 12.6),
        'F-FALLBACK, +2.0 pts/yr (V0.11 delta*: 75% of the 2.7-pt C9b gap)': (2., SIG_ANN['v7z']),
        'F-SHORT short vs none, +2.4 pts/yr (goal central lower end), sd V7-V7ns': (2.4, SIG_ANN['V7']),
        'F-SHORT short vs none, +9 pts/yr (goal history row)': (9., SIG_ANN['V7']),
        'F-SHORT variant vs unscaled short, +1 pt/yr, sd (V7-V7ns)/2': (1., SIG_ANN['short_half']),
        'F-MULTI, +2 pts/yr at matched risk, sd V7-V7ns': (2., SIG_ANN['V7']),
        'any timing variant at the placebo floor, +2 pts/yr': (2., SIG_ANN['placebo'])}
    pw = {}
    for k, (d, sd) in fam.items():
        ir = d / sd
        pw[k] = dict(IR=round(ir, 3), insample_S12_one_sided=round(float(sst.norm.cdf(ir * math.sqrt(DAYS['S12'] / 365) - Zq(.95))), 3),
                     insample_S12_v011_two_windows_3p8=round(float(sst.norm.cdf(ir * math.sqrt(DAYS['S1'] / 365) - 3.8) * sst.norm.cdf(ir * math.sqrt(DAYS['S2'] / 365) - 3.8)), 4),
                     years_80pct_one_sided=round(((Zq(.95) + zb) / ir) ** 2, 0))
    out['goal_effects'] = pw
    # per-frame event MDE (one-sided 5%, 80%): sigma per candle = 3.55% x sqrt(len / 1 day) (daily sigma from hold's printed CAGR 49.32% and
    # Sharpe 0.93, RESULTS_L.md L.5: sigma solves 0.93 s = ln(1.4932) + s^2 / 2 -> 0.679 a year); events = 1/4 of the child candles (a rise
    # within a fall); K = 9 frames tested by max-t (section E cv 2.33) or pooled
    sd_day = .679 / math.sqrt(365); ev = {}
    for name, mins in (('5m', 5), ('15m', 15), ('1h', 60), ('4h', 240), ('12h', 720), ('1d', 1440), ('1w', 10080), ('1M', 43830)):
        sc = sd_day * math.sqrt(mins / 1440); n12 = DAYS['S12'] * 1440 / mins; ne = n12 / 4; n24f = 730 * 1440 / mins / 4
        ev[name] = dict(sigma_candle_pct=round(sc * 100, 3), candles_S12=int(n12), events_S12=int(ne), mde80_bp_S12=round((Zq(.95) + zb) * sc / math.sqrt(ne) * 1e4, 2),
                        mde80_bp_S12_maxt9=round((2.33 + zb) * sc / math.sqrt(ne) * 1e4, 2), events_fwd_24m=int(n24f), mde80_bp_fwd_24m=round((Zq(.95) + zb) * sc / math.sqrt(n24f) * 1e4, 2))
    out['event_mde'] = dict(sd_day=round(sd_day, 5), frames=ev, note='iid events; a design effect (clustering inside a parent candle) multiplies the MDE by its square root')
    return out

SECTIONS = dict(A=sec_A, B=sec_B, C=sec_C, D=sec_D, E=sec_E, F=sec_F, G=sec_G, H=sec_H)

def check():
    rng = np.random.default_rng(1); X = rng.standard_normal((3, 1438)) + .05
    mine = fb_t(X); ref = [LS._fixedb_t(x)['t'] for x in X]
    return dict(fb_t_vs_lib_max_abs_diff=float(np.max(np.abs(mine - np.array(ref)))), kv95=KV95, fb_cv_0p05_over_3=fb_cv(.05 / 3))

if __name__ == '__main__':
    want = sys.argv[1:] or list(SECTIONS)
    R = json.load(open(OUT)) if os.path.exists(OUT) else {}
    R['check'] = check(); print('check', R['check'])
    for s in want:
        t0 = time.time(); R[s] = SECTIONS[s](); R[s]['runtime_s'] = round(time.time() - t0, 1)
        print(s, 'done', R[s]['runtime_s'], 's'); json.dump(R, open(OUT, 'w'), indent=1)
    R['written_utc'] = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()); json.dump(R, open(OUT, 'w'), indent=1)
