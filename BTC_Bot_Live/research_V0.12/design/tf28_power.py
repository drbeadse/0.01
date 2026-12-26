"""research_V0.12 design input (tf28.md, section 7): SYNTHETIC-ONLY size and power of the cross-frame test designs.

No market data is read: no store, no file of prices. The world W0 below is built from round numbers fixed before this script was written
(not fitted to anything): daily volatility 3%, a daily log-volatility AR(1) with phi 0.97 and shock SD 0.10, a fixed intraday volatility
profile, Student-t(4) minute shocks, zero drift, intra-minute excursions of 0.3 sigma. The candles of every frame are built from the
synthetic minutes by app/tf28.py's own resample/group (imported read-only; bytecode is off and the numba cache is redirected away from
app/ (NUMBA_CACHE_DIR, default a folder beside this script), so nothing is written under app/). The statistics are research_V0.11/lib_stats.py's unguarded stationary bootstrap and
Politis-White block (loaded with a stub `lib` module, so research_V0.11/lib.py is never imported and nothing is written there).

What it measures (all on W0):
  A  the joint null of a family of frames: correlation of the frame statistics, the one-sided 5% critical value of the max-t over
     frames from the joint stationary bootstrap, its Bonferroni and Sidak equivalents, and the effective number of tests M_eff;
     then the power of max-t, Bonferroni and the pooled statistic for a common effect, a one-frame effect and a gradient.
  B  phase pooling: the correlation of one frame's statistic across its phases (4h: 4 hourly anchors; 1d: 24) and the
     false-positive rate of "phase shopping" (pass if ANY phase passes) under a centred null, against the pooled statistic.
  C  the design effect of a binary reach endpoint (reach +0.5% within the candle) per frame: bootstrap variance over the
     binomial variance.
  D  conditioning on a trend state (counter-moves inside trends): the number of trend episodes and the design effect of a
     difference in a child-frame reach rate between trend states, by day-block and by episode-cluster resampling.
Output: tf28_power.json beside this file. Seeds fixed. Runtime: about one to three minutes on one core."""
import json, math, os, sys, time, types

os.environ.setdefault('NUMBA_CACHE_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '_numba_cache'))   # never app/__pycache__
sys.dont_write_bytecode = True
import numpy as np
from scipy import stats as sst

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.path.join(HERE, '..', '..', 'app'))
R11 = os.path.abspath(os.path.join(HERE, '..', '..', 'research_V0.11'))
sys.path.insert(0, APP)
import tf28 as TF                                                    # read-only import (no file written: see above)

_stub = types.ModuleType('lib'); _stub.guarded = lambda f: f          # lib_stats calls lib.guarded at import; the stub keeps lib.py unloaded
sys.modules['lib'] = _stub
sys.path.insert(0, R11)
import lib_stats as LS                                                # sb_indices, politis_white (unguarded helpers)

SEED = 20261222
X = .005                                                             # the owner's fixed move (move_policy.min_move_pct 0.5)
FR = ('15m', '30m', '1h', '2h', '3h', '4h', '6h', '12h', '1d')       # the hours-and-days family of tf28.md 6 (TF-MOVE-F)
NDAYS = 1461                                                         # four years: the length of S1i (2018-2021) and about S2
B = 2000


def world(seed, ndays=NDAYS, sig_d=.03, phi=.97, eta=.10, nu=4, exc=.3):
    rng = np.random.default_rng(seed)
    h = np.empty(ndays); h[0] = 0.
    for d in range(1, ndays): h[d] = phi * h[d - 1] + eta * rng.standard_normal()
    sd_day = sig_d * np.exp(h - h.var() / 2)
    mod = np.arange(1440); prof = 1. + .35 * np.cos(2 * np.pi * (mod - 15 * 60) / 1440.); prof /= np.sqrt((prof ** 2).mean())
    sig = (sd_day[:, None] / math.sqrt(1440.) * prof[None, :]).ravel()
    eps = rng.standard_t(nu, sig.size) / math.sqrt(nu / (nu - 2.))
    r = sig * eps; lc = 10.8 + np.cumsum(r); lo = np.r_[10.8, lc[:-1]]
    hi = np.maximum(lo, lc) + exc * sig * np.abs(rng.standard_normal(sig.size)); lw = np.minimum(lo, lc) - exc * sig * np.abs(rng.standard_normal(sig.size))
    em0 = int(np.datetime64('2018-01-01T00:00', 'm').astype(np.int64))
    em = em0 + np.arange(sig.size, dtype=np.int64)
    rv = (r.reshape(ndays, 1440) ** 2).sum(1)
    return dict(em=em, o=np.exp(lo), h=np.exp(hi), l=np.exp(lw), c=np.exp(lc), vs=np.full(sig.size, 10 ** 6, np.int64), rv=rv, em0=em0, sd_day=sd_day)


def sig_hat(rv, lam=.94):
    """EWMA of daily realized variance, known at the previous daily close (day d uses days < d)"""
    out = np.full(len(rv), np.nan); v = rv[:20].mean()
    for d in range(len(rv)):
        out[d] = math.sqrt(v); v = lam * v + (1 - lam) * rv[d]
    return out


def candles(W, name, offset=0):
    """the candles of `name`; offset > 0: the same length anchored `offset` minutes later (a phase of the grid)"""
    if offset == 0: return TF.resample(W['em'], W['o'], W['h'], W['l'], W['c'], W['vs'], name)
    rows = W.get('rows')
    if rows is None: rows = W['rows'] = TF.minute_rows(W['em'], W['o'], W['h'], W['l'], W['c'], W['vs'])
    L = TF.LEN_MIN[name]; k = (W['em'] - offset) // L
    G = TF.group(rows, k); G['t0'] = G['k'] * L + offset; G['t1'] = G['t0'] + L; return G


def per_day(W, R, name, sh, burn=60):
    """per candle: U = reach +X from the open; p = the reflection-rule probability from sigma-hat at the previous daily close;
    b = the expanding base rate of U (closed candles only); d = log score(p) - log score(b). Aggregated to the UTC day of the open."""
    o, h = np.asarray(R['o']), np.asarray(R['h']); t0 = np.asarray(R['t0'], np.int64)
    U = (h >= o * (1 + X)).astype(float); day = (t0 - W['em0']) // 1440
    ok = (day >= burn) & (day < NDAYS)
    sl = sh[np.clip(day, 0, NDAYS - 1)] * math.sqrt(TF.LEN_MIN[name] / 1440.)
    p = np.clip(2 * (1 - sst.norm.cdf(math.log1p(X) / sl)), 1e-4, 1 - 1e-4)
    cs = np.r_[0., np.cumsum(U)][:-1]; ns = np.arange(len(U)); b = np.clip(np.where(ns > 0, cs / np.maximum(ns, 1), .5), 1e-3, 1 - 1e-3)
    ls = lambda q: U * np.log(q) + (1 - U) * np.log(1 - q)
    d = ls(p) - ls(b)
    dd = day[ok] - burn; T = NDAYS - burn
    cnt = np.bincount(dd, minlength=T).astype(float); sd = np.bincount(dd, d[ok], minlength=T); su = np.bincount(dd, U[ok], minlength=T)
    with np.errstate(invalid='ignore'): md = np.where(cnt > 0, sd / cnt, np.nan)
    return dict(d=md, sumU=su, cnt=cnt, U=U[ok], day=dd, p_mean=float(U[ok].mean()))


def boot_joint(D, B=B, seed=SEED):
    D = np.asarray(D, float); m = np.nanmean(D, 0)
    blk = max(10., LS.politis_white(np.nanmean(D, 1)))
    idx = LS.sb_indices(D.shape[0], B, blk, seed=seed); Mb = LS._joint_means(D, idx)
    se = np.nanstd(Mb, 0, ddof=1); Z = (Mb - m) / se
    return dict(Z=Z, se=se, m=m, block=blk, R=np.corrcoef(Mb.T))


def power_mvn(R, mu, c_max, K, reps=200000, seed=SEED, hurdle=None):
    rng = np.random.default_rng(seed); Lc = np.linalg.cholesky(R + 1e-10 * np.eye(K))
    Tm = (rng.standard_normal((reps, K)) @ Lc.T) + np.asarray(mu)[None, :]
    one = np.ones(K); s = math.sqrt(one @ R @ one); Tp = Tm.sum(1) / s
    zb = sst.norm.ppf(1 - .05 / K)
    out = dict(maxt=float((Tm.max(1) > c_max).mean()), bonf=float((Tm.max(1) > zb).mean()), pooled=float((Tp > 1.6449).mean()))
    if hurdle: out.update(maxt_h=float((Tm.max(1) > max(c_max, hurdle)).mean()), pooled_h=float((Tp > hurdle).mean()))
    return out


def main():
    t_start = time.time(); res = dict(world=dict(ndays=NDAYS, sig_day=.03, phi=.97, eta=.10, t_df=4, intraday_amp=.35, excursion=.3, drift=0., X=X,
                                                 note='round numbers fixed a priori; not fitted to market data'), seed=SEED, B=B)
    W = world(SEED); sh = sig_hat(W['rv'])
    # ---- A: the family over frames
    per = {f: per_day(W, candles(W, f), f, sh) for f in FR}
    D = np.column_stack([per[f]['d'] for f in FR]); bj = boot_joint(D)
    K = len(FR); c_max = float(np.quantile(bj['Z'].max(1), .95)); zb = float(sst.norm.ppf(1 - .05 / K)); zs = float(sst.norm.ppf((1 - .05) ** (1 / K)))
    meff = float(.05 / (1 - sst.norm.cdf(c_max)))
    R = bj['R']; res['A'] = dict(frames=FR, block=round(bj['block'], 1), corr=np.round(R, 3).tolist(), c_max=round(c_max, 3), z_bonf=round(zb, 3), z_sidak=round(zs, 3), M_eff=round(meff, 2),
                                 adjacent_corr=[round(float(R[i, i + 1]), 3) for i in range(K - 1)], reach_rate=[round(per[f]['p_mean'], 3) for f in FR],
                                 t_reflection_vs_base_rate=[round(float(x), 1) for x in bj['m'] / bj['se']],
                                 note_t='W0 has volatility clustering, so a sigma-hat reflection forecast beats the static base rate by construction')
    grid = (1.5, 2., 2.5, 3., 3.5, 4.)
    pw = {}
    for mu in grid:
        pw[f'common_{mu}'] = power_mvn(R, [mu] * K, c_max, K, hurdle=3.8)
        one = [0.] * K; one[FR.index('1h')] = mu; pw[f'one_frame_{mu}'] = power_mvn(R, one, c_max, K, hurdle=3.8)
        grad = list(np.linspace(0, mu, K)); pw[f'gradient_0_to_{mu}'] = power_mvn(R, grad, c_max, K, hurdle=3.8)
    res['A']['power'] = pw
    # ---- B: phases
    resB = {}
    for f, step in (('4h', 60), ('1d', 60)):
        P = TF.LEN_MIN[f] // step; cols = []
        for j in range(P):
            R_ = candles(W, f, offset=j * step) if j else candles(W, f); cols.append(per_day(W, R_, f, sh)['d'])
        Dp = np.column_stack(cols); bp = boot_joint(Dp, seed=SEED + 1)
        Rp = bp['R']; off = Rp[~np.eye(P, dtype=bool)]; rho = float(off.mean())
        pooled_var = float((1 + (P - 1) * rho) / P)
        Zp = bp['Z']; pooled_Z = Zp.sum(1) / math.sqrt(np.ones(P) @ Rp @ np.ones(P))
        resB[f] = dict(phases=P, mean_offdiag_corr=round(rho, 3), min_offdiag_corr=round(float(off.min()), 3), var_pooled_over_one_phase=round(pooled_var, 3),
                       eff_independent_phases=round(1 / pooled_var, 2), null_fp_any_phase_5pct=round(float((Zp.max(1) > 1.6449).mean()), 3),
                       null_fp_pooled_5pct=round(float((pooled_Z > 1.6449).mean()), 3), null_fp_any_phase_at_t3_8=round(float((Zp.max(1) > 3.8).mean()), 4))
    res['B'] = resB
    # ---- C: design effect of the reach endpoint per frame (bootstrap variance of the pooled rate over the binomial variance)
    resC = {}
    T = NDAYS - 60; blk = 10.
    idx = LS.sb_indices(T, 1000, blk, seed=SEED + 2)
    for f in FR:
        su, cnt = per[f]['sumU'], per[f]['cnt']; p = su.sum() / cnt.sum(); n = cnt.sum()
        rb = su[idx].sum(1) / cnt[idx].sum(1); de = float(rb.var(ddof=1) / (p * (1 - p) / n))
        resC[f] = dict(n=int(n), rate=round(float(p), 4), design_effect=round(de, 2), n_eff=int(n / max(de, 1e-9)))
    res['C'] = dict(block_days=blk, frames=resC)
    # ---- D: trend state and counter-moves (child 1h and 4h in a 1d-parent trend; parent trend = sign of the 20-day log change known at
    #          the previous daily close). The null world has no drift, so the true difference is 0.
    dc = np.log(W['c'][1439::1440]); mom = np.full(NDAYS, np.nan); mom[21:] = dc[20:-1] - dc[:-21]       # day d: close of d-1 over close of d-21
    st = np.sign(mom); valid = np.isfinite(st) & (st != 0)
    runs = int(np.sum(np.diff(st[valid]) != 0) + 1); res_d = dict(trend_rule='sign of log(close[d-1] / close[d-21]), daily closes', episodes=runs, days=int(valid.sum()),
                                                                     mean_episode_days=round(float(valid.sum() / runs), 1))
    for f in ('1h', '4h'):
        U = per[f]['U']; dd = per[f]['day'] + 60; s = st[dd]; ok = np.isfinite(s) & (s != 0); U, dd, s = U[ok], dd[ok], s[ok]
        diff = U[s > 0].mean() - U[s < 0].mean(); n1, n2 = int((s > 0).sum()), int((s < 0).sum()); p = U.mean()
        v_iid = p * (1 - p) * (1 / n1 + 1 / n2)
        Tn = NDAYS; su_up = np.bincount(dd[s > 0], U[s > 0], minlength=Tn); c_up = np.bincount(dd[s > 0], minlength=Tn).astype(float)
        su_dn = np.bincount(dd[s < 0], U[s < 0], minlength=Tn); c_dn = np.bincount(dd[s < 0], minlength=Tn).astype(float)
        ix = LS.sb_indices(Tn, 1000, 10., seed=SEED + 3)
        with np.errstate(invalid='ignore', divide='ignore'): db = su_up[ix].sum(1) / c_up[ix].sum(1) - su_dn[ix].sum(1) / c_dn[ix].sum(1)
        db = db[np.isfinite(db)]
        # episode clusters: resample whole trend episodes
        epi = np.cumsum(np.r_[1, (np.diff(st) != 0).astype(int)]); e_of = epi[dd]; ue = np.unique(e_of)
        se_up = {e: (U[(e_of == e)].sum(), (e_of == e).sum(), s[e_of == e][0]) for e in ue}
        rng = np.random.default_rng(SEED + 4); dc_ = []
        keys = np.array(list(se_up.keys())); vals = np.array([se_up[k] for k in keys])
        for _ in range(1000):
            pick = vals[rng.integers(0, len(vals), len(vals))]
            up = pick[pick[:, 2] > 0]; dn = pick[pick[:, 2] < 0]
            if len(up) and len(dn): dc_.append(up[:, 0].sum() / up[:, 1].sum() - dn[:, 0].sum() / dn[:, 1].sum())
        dc_ = np.array(dc_)
        res_d[f] = dict(n_up=n1, n_down=n2, diff=round(float(diff), 4), se_iid=round(math.sqrt(v_iid), 5), se_dayblock=round(float(db.std(ddof=1)), 5),
                        se_episode=round(float(dc_.std(ddof=1)), 5), de_dayblock=round(float(db.var(ddof=1) / v_iid), 1), de_episode=round(float(dc_.var(ddof=1) / v_iid), 1))
    res['D'] = res_d
    res['secs'] = round(time.time() - t_start, 1)
    json.dump(res, open(os.path.join(HERE, 'tf28_power.json'), 'w'), indent=1)
    print(json.dumps({k: res[k] for k in ('A', 'B', 'C', 'D', 'secs')}, indent=1)[:6000])


if __name__ == '__main__':
    main()
