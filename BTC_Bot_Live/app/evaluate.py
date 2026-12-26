"""9.9.3 batch C5 (audit v2 stage 3.1, section 8): ONE evaluation harness. Every claim that something is better goes through here, with
the engine's own functions on the minute history, so the research and the live code cannot drift apart.

  replay       chronological, with the engine's own code: hist_all_build (every frozen paper account from a start, 1,000$), decide_v7
               (hist=True: V7's day table and ledger) and decide_rt (the real-money twin), all from data known at each decision;
  benchmarks   the 4 of section 8: V7 itself, holding (bought on the first day at 0.25%), the 200-day moving average (in when yesterday's
               close is above its 200-day mean, 0.25% a side) and 50/50 rebalanced monthly;
  metrics      final from 1,000$, CAGR, max drawdown and its longest stretch, Sharpe, Sortino, Calmar, per year;
  per regime   causal regimes (30-day volatility tercile against the trailing 3 years, trend = above the 100-day mean, both from yesterday):
               V7's mean daily return, holding's, the excess and its t;
  walk-forward the periods 2018-2021 and 2022+ (harness.PERIODS) and every calendar year, each against the 4 benchmarks;
  bootstrap    a block bootstrap (blocks of 30 days) of the Sharpe difference of two accounts: the 90% interval and P(diff <= 0);
  DSR          the deflated Sharpe ratio (normal denominator, Bailey & Lopez de Prado) with the GLOBAL trial counter of this folder,
               state/research_budget.json: every evaluation registers its trial (name + a hash of what was tested) before it is scored, and
               the DSR deflates by the number of distinct trials ever run here, so trying many ideas costs significance.
It generalizes the audit's run_baseline.py and analyze.py; 'python app/evaluate.py baseline' runs it on this folder's history and
compares every number with the audit's (app/eval_baseline_v991.json, evidence/baseline/baseline.json): pass = all within 0.1.

usage: python -X utf8 app/evaluate.py baseline [--home BOT_FOLDER] [--ctx ctx.pkl] [--out DIR] [--ref baseline.json] [--tol 0.1] [--no-hist]
OMP_NUM_THREADS=1 is set before numpy is imported. Measured here: about 4 minutes and at most 1.9 GB of memory; never run by the engine itself."""
import os
for _k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ.setdefault(_k, '1')
import sys, json, math, time, hashlib, pickle
import numpy as np, pandas as pd

FEE = .0025
STARTS = ('2016-01-01', '2018-01-01', '2022-01-01')
PERIODS = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2100-01-01'))
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, 'eval_baseline_v991.json')


# ---------------------------------------------------------------- metrics (analyze.py, unchanged numerics)
def stats(v):
    v = v.dropna(); r = v.pct_change().dropna(); yrs = max((v.index[-1] - v.index[0]).days / 365.25, 1e-9)
    dd = (v / v.cummax() - 1); mdd = float(dd.min())
    under = dd < 0; best = cur = 0
    for u in under.values: cur = cur + 1 if u else 0; best = max(best, cur)
    sh = float(r.mean() / r.std() * math.sqrt(365)) if r.std() > 0 else None
    neg = r[r < 0]; so = float(r.mean() / neg.std() * math.sqrt(365)) if len(neg) > 2 and neg.std() > 0 else None
    cagr = float((v.iloc[-1] / v.iloc[0]) ** (1 / yrs) - 1)
    return dict(final=round(float(v.iloc[-1] / v.iloc[0] * 1000), 1), cagr=round(cagr * 100, 1), max_dd=round(mdd * 100, 1), dd_days=int(best),
                sharpe=None if sh is None else round(sh, 2), sortino=None if so is None else round(so, 2), calmar=None if mdd == 0 else round(cagr / -mdd, 2))


def yearly(v):
    v = v.dropna(); out = {}
    for y in sorted(set(v.index.year)):
        q = v[v.index.year == y]
        if len(q) > 20: out[str(y)] = round(float(q.iloc[-1] / q.iloc[0] - 1) * 100, 1)
    return out


# ---------------------------------------------------------------- the 4 benchmarks (decided at the close of day D, earning D -> D+1)
def bench_5050(px, start):
    p = px[px.index >= start]; cash, btc = 500., 500 / p.iloc[0] * (1 - FEE); v = []; last_m = p.index[0].month
    for t, x in p.items():
        if t.month != last_m:
            tot = cash + btc * x; want = tot / 2 / x; d_ = want - btc; cash -= d_ * x + abs(d_ * x) * FEE; btc = want; last_m = t.month
        v.append(cash + btc * x)
    return pd.Series(v, index=p.index)


def bench_ma(px, start, n=200):
    ma = px.rolling(n, min_periods=n).mean(); sig = (px > ma).astype(float).shift(1)
    p = px[px.index >= start]; s = sig.reindex(p.index).fillna(0.); r = p.pct_change().fillna(0.); trade = s.diff().abs().fillna(s.iloc[0])
    return 1000 * (1 + s * r - trade * FEE).cumprod()


def hold(px, start): p = px[px.index >= start]; return 1000 * (1 - FEE) * p / p.iloc[0]


def regimes(c):
    """Causal regimes from daily closes: '<vol tercile>/<trend>' known at the close of the day before."""
    lr = np.log(c).diff(); vol30 = lr.rolling(30, min_periods=30).std()
    terc = vol30.rolling(3 * 365, min_periods=365).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)
    vreg = pd.cut(terc, [-.01, 1 / 3, 2 / 3, 1.01], labels=['vol_low', 'vol_mid', 'vol_high']).astype(str).shift(1)
    treg = pd.Series(np.where(c > c.rolling(100, min_periods=100).mean(), 'up', 'down'), index=c.index).shift(1)
    return (vreg + '/' + treg).where(vreg.notna() & treg.notna() & (vreg != 'nan'))


def by_regime(a, b, REG):
    ra = a.pct_change(); rb = b.pct_change(); rg = REG.reindex(a.index); rows = {}
    for g in sorted(set(rg.dropna())):
        msk = (rg == g) & ra.notna() & rb.notna(); n = int(msk.sum())
        if n < 30: continue
        ex = (ra - rb)[msk]
        rows[g] = dict(days=n, v7_ann=round(float(ra[msk].mean() * 365 * 100), 1), hold_ann=round(float(rb[msk].mean() * 365 * 100), 1),
                       excess_ann=round(float(ex.mean() * 365 * 100), 1), t_excess=round(float(ex.mean() / ex.std() * math.sqrt(n)), 2) if ex.std() > 0 else None)
    return rows


def walk_forward(acc, periods=PERIODS, keys=('v7', 'hold', 'ma200', '5050')):
    """Every period and every calendar year: the metrics of each account restarted at the period's first day (so periods do not share a path)."""
    out = {}
    idx = next(iter(acc.values())).index
    folds = list(periods) + [(str(y), f'{y}-01-01', f'{y + 1}-01-01') for y in sorted(set(idx.year))]
    for name, a, b in folds:
        row = {}
        for k in keys:
            v = acc.get(k)
            if v is None: continue
            q = v[(v.index >= pd.Timestamp(a, tz='UTC')) & (v.index < pd.Timestamp(b, tz='UTC'))].dropna()
            if len(q) > 20: row[k] = {x: y for x, y in stats(q).items() if x in ('final', 'cagr', 'max_dd', 'sharpe')}
        if row: out[name] = row
    return out


def block_bootstrap(ra, rb, B=4000, L=30, seed=1):
    """Sharpe(a) - Sharpe(b) of daily returns with blocks of L days resampled B times: (diff, 5%, 95%, P(diff <= 0))."""
    ra = np.asarray(ra, float); rb = np.asarray(rb, float); n = len(ra); rng = np.random.default_rng(seed)
    sh = lambda x: x.mean() / x.std() * np.sqrt(365)
    d0 = sh(ra) - sh(rb); ds = np.empty(B)
    for i in range(B):
        st = rng.integers(0, n - L, size=n // L + 1); ix = np.concatenate([np.arange(x, x + L) for x in st])[:n]; ds[i] = sh(ra[ix]) - sh(rb[ix])
    return dict(diff=round(float(d0), 2), lo90=round(float(np.percentile(ds, 5)), 2), hi90=round(float(np.percentile(ds, 95)), 2), p_le0=round(float(np.mean(ds <= 0)), 3), days=n)


# ---------------------------------------------------------------- DSR and the global trial counter
def budget_path(home): return os.path.join(home, 'state', 'research_budget.json')


def register_trial(home, name, spec):
    """Records a trial BEFORE it is scored: name, sha256 of its spec, time. The same spec twice counts once. Returns the number of
    distinct trials in this folder (the n of the DSR)."""
    p = budget_path(home); os.makedirs(os.path.dirname(p), exist_ok=True)
    try: B = json.load(open(p, encoding='utf-8'))
    except Exception: B = dict(trials=[], note='every evaluation of an idea in this folder, registered before it was scored (evaluate.py)')
    h = hashlib.sha256(json.dumps(spec, sort_keys=True, default=str).encode()).hexdigest()
    if not any(t.get('hash') == h for t in B['trials']): B['trials'].append(dict(name=str(name)[:120], hash=h, t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())))
    B['n'] = len(B['trials'])
    tmp = p + '.tmp'; json.dump(B, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, p)
    return B['n']


def n_trials(home):
    try: return int(json.load(open(budget_path(home), encoding='utf-8')).get('n') or 0)
    except Exception: return 0


def dsr(excess, n, sr_var=None):
    """Deflated Sharpe ratio of daily excess returns after n trials (normal denominator; sr_var = variance of the trials' Sharpe ratios,
    default 1/T). The probability that the true Sharpe is above the best that n trials of pure noise would show."""
    from statistics import NormalDist
    ex = np.asarray(excess, float); ex = ex[np.isfinite(ex)]; T = len(ex)
    if T < 30 or ex.std() == 0: return None
    N = NormalDist(); sr = ex.mean() / ex.std(); v = max(sr_var or 0., 1. / T); e = .5772156649; k = max(int(n), 2)
    sr0 = math.sqrt(v) * ((1 - e) * N.inv_cdf(1 - 1. / k) + e * N.inv_cdf(1 - 1. / (k * math.e)))
    return float(N.cdf((sr - sr0) * math.sqrt(T - 1)))


def evaluate_series(home, name, spec, v, bench, start=None):
    """The one call for a new idea: registers it, then scores its value series v against the 4 benchmarks (dict name -> series):
    metrics, per year, walk-forward, bootstrap against each benchmark, DSR of the excess over V7 with the global n."""
    n = register_trial(home, name, spec); acc = dict(bench, idea=v); out = dict(name=name, n_trials=n, stats=stats(v), years=yearly(v), walk_forward=walk_forward(acc, keys=('idea',) + tuple(bench)))
    r = pd.DataFrame({k: s.pct_change() for k, s in acc.items()}).dropna(); out['bootstrap'] = {}
    for b in bench:
        out['bootstrap'][b] = block_bootstrap(r['idea'].values, r[b].values)
    if 'v7' in bench: out['dsr_vs_v7'] = None if dsr((r['idea'] - r['v7']).values, n) is None else round(dsr((r['idea'] - r['v7']).values, n), 3)
    return out


# ---------------------------------------------------------------- the replay with the engine's own code
def engine_ctx(home, ctx=None):
    os.environ['BOT_HOME'] = home; sys.path.insert(0, os.path.join(home, 'app')); argv = sys.argv; sys.argv = ['engine.py']
    try: import engine as E
    finally: sys.argv = argv
    m = E.load_base()
    if ctx:
        c = pickle.load(open(ctx, 'rb')); pr, I_, F = c['pr'], c['I'], c['F']
    else:
        pr = E.prep(m, '2026-11-01'); I_ = E.light_I(m, pr); F = E.W4.forecast(I_['b5'], '1d')
    E.CUR.update(m=m, pr=pr, I=I_, F=F, day=pr['day'])
    return E, m, pr, I_, F


def baseline(home, ctx=None, out=None, hist=True, log=print):
    """Section 1 of the audit again, with this folder's code: returns the dict of baseline.json."""
    t0 = time.time(); E, m, pr, I_, F = engine_ctx(home, ctx); log('loaded', round(time.time() - t0, 1)); R = {}
    c = pr['d'].close.astype(float); c = c[~c.index.duplicated(keep='last')]; REG = regimes(c)
    for st in (STARTS if hist else ()):
        H = E.hist_all_build(st); idx = pd.to_datetime(H['dates'], utc=True); acc = {a['key']: pd.Series(a['values'], index=idx, dtype=float) for a in H['accounts']}
        t_ = pd.Timestamp(st, tz='UTC'); acc['5050'] = bench_5050(c, t_).reindex(idx).ffill(); acc['ma200'] = bench_ma(c, t_).reindex(idx).ffill(); acc['hold_check'] = hold(c, t_).reindex(idx).ffill()
        R[st] = {k: dict(stats(v), years=yearly(v)) for k, v in acc.items()}
        R.setdefault('walk_forward', {})[st] = walk_forward(acc)
        if st == '2016-01-01': R['regimes_2016'] = by_regime(acc['v7'], acc['hold'], REG)
        if st == '2022-01-01':
            r = pd.DataFrame({k: v.reindex(idx).pct_change() for k, v in acc.items() if k in ('v7', 'hold', 'ma200', 'v6c', 'v7s', 'v7n')}).dropna()
            R['bootstrap_2022'] = {f'v7_vs_{b}': block_bootstrap(r['v7'].values, r[b].values) for b in ('hold', 'ma200', 'v6c', 'v7s', 'v7n') if b in r}
        log('hist', st, round(time.time() - t0, 1))
    r7 = E.decide_v7(m, pr, '2016-01-01', I_, F, hist=True); dd_ = r7['days']; L = r7['L']
    tgt = dd_.target.dropna() if 'target' in dd_ else pd.Series(dtype=float)
    R['v7_exposure'] = dict(mean_target=round(float(tgt.mean()) * 100, 1), share_days_target0=round(float((tgt == 0).mean()) * 100, 1), share_days_target_le25=round(float((tgt <= .25).mean()) * 100, 1),
                            target_changes=int((tgt.diff().abs() > 1e-9).sum()), orders=int(len(L)), usd_traded=round(float(L.usd.abs().sum()), 0) if 'usd' in L else None,
                            by_track={str(k): int(v) for k, v in L.track.value_counts().items()} if 'track' in L else None, round_trips=int(len(r7['RT'])))
    rt = E.decide_rt(m, pr, I_, F, '2016-01-01', 1000.); rtd = rt['days']
    if 'value' in rtd: R['real_twin_2016'] = dict(stats(rtd.value.astype(float)), years=yearly(rtd.value.astype(float)))
    R['_finals'] = dict(v7_2016=round(float(dd_['value'].iloc[-1]), 2), rt_2016=round(float(rtd['value'].iloc[-1]), 2))
    if out:
        os.makedirs(out, exist_ok=True); pickle.dump(dict(days=r7['days'], L=r7['L'], RT=r7['RT'], O=r7.get('orders')), open(f'{out}/v7_2016.pkl', 'wb'))
        pickle.dump(dict(days=rt['days'], L=rt['L']), open(f'{out}/rt_2016.pkl', 'wb'))
    log('v7/rt', round(time.time() - t0, 1))
    R['r53'] = r53_check(E.RGM.hourly(m)); log('r53', round(time.time() - t0, 1))
    R['n_trials'] = register_trial(home, 'baseline (evaluate.py)', dict(kind='baseline', starts=STARTS))
    return R


def r53_check(hc):
    """R53 (the only forecast in use) re-run causally on hourly closes from 2018: coverage, conditional coverage, independence, width."""
    hc = hc.astype(float); hc = hc[~hc.index.duplicated(keep='last')]
    r = np.log(hc).diff().fillna(0.).values; lam = .94; s2 = float(np.var(r[:500])); sg = np.empty(len(r))
    for i, x in enumerate(r): s2 = lam * s2 + (1 - lam) * x * x; sg[i] = math.sqrt(s2)
    F = {}
    for h in (1, 4):
        fut = pd.Series(r)[::-1].rolling(h).sum()[::-1].shift(-1).values
        z = pd.Series(fut / (sg * math.sqrt(h))); zk = z.shift(h + 1)
        qs = {q: zk.rolling(24 * 365, min_periods=24 * 300).quantile(q).values for q in (.1, .25, .75, .9)}
        raw = pd.Series(fut).shift(h + 1); rq = {q: raw.rolling(24 * 365, min_periods=24 * 300).quantile(q).values for q in (.1, .9)}
        t = hc.index; ok = (t >= pd.Timestamp('2018-01-01', tz='UTC')) & np.isfinite(fut) & np.isfinite(qs[.1])
        lo = qs[.1] * sg * math.sqrt(h); hi = qs[.9] * sg * math.sqrt(h); hit = (fut >= lo) & (fut <= hi)
        lo5 = qs[.25] * sg * math.sqrt(h); hi5 = qs[.75] * sg * math.sqrt(h); hit5 = (fut >= lo5) & (fut <= hi5)
        nh = (fut >= rq[.1]) & (fut <= rq[.9])
        def isc(l_, u_, y, a=.2): return (u_ - l_) + 2 / a * np.maximum(l_ - y, 0) + 2 / a * np.maximum(y - u_, 0)
        S = isc(lo, hi, fut); SN = isc(rq[.1], rq[.9], fut)
        hv = pd.Series(sg).rolling(24 * 365, min_periods=24 * 100).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True).values
        out = dict(cov80=round(float(hit[ok].mean()) * 100, 2), cov50=round(float(hit5[ok].mean()) * 100, 2), width80_pct=round(float(np.mean((np.exp(hi) - np.exp(lo))[ok])) * 100, 3),
                   naive_cov80=round(float(nh[ok].mean()) * 100, 2), interval_score=round(float(np.mean(S[ok])) * 1e4, 2), naive_interval_score=round(float(np.mean(SN[ok])) * 1e4, 2))
        by = {}
        for name, msk in (('2018-2021', ok & (t < pd.Timestamp('2022-01-01', tz='UTC'))), ('2022-', ok & (t >= pd.Timestamp('2022-01-01', tz='UTC'))),
                          ('vol_low', ok & (hv < 1 / 3)), ('vol_mid', ok & (hv >= 1 / 3) & (hv < 2 / 3)), ('vol_high', ok & (hv >= 2 / 3))):
            if msk.sum() > 100: by[name] = round(float(hit[msk].mean()) * 100, 2)
        out['cov80_by'] = by
        if h == 1:
            m_ = ~hit[ok]; a = m_[:-1]; b = m_[1:]; out['p_miss_after_hit'] = round(float(b[~a].mean()) * 100, 1); out['p_miss_after_miss'] = round(float(b[a].mean()) * 100, 1)
        F[f'{h}h'] = out
    return F


def compare(R, ref, tol=.1, path=''):
    """Every numeric leaf of ref against R: [(path, ref value, new value)] for those further apart than tol (or missing)."""
    bad = []
    if isinstance(ref, dict):
        for k, v in ref.items():
            if k.startswith('_'): continue
            if not isinstance(R, dict) or k not in R: bad.append((path + '/' + k, 'missing', None)); continue
            bad += compare(R[k], v, tol, path + '/' + k)
    elif isinstance(ref, (int, float)) and not isinstance(ref, bool):
        if not isinstance(R, (int, float)) or abs(float(R) - float(ref)) > tol + 1e-9: bad.append((path, ref, R))
    elif ref != R and ref is not None: bad.append((path, ref, R))
    return bad


def leaves(o):
    if isinstance(o, dict): return sum(leaves(v) for k, v in o.items() if not k.startswith('_'))
    return 1 if isinstance(o, (int, float)) and not isinstance(o, bool) else 0


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog='evaluate.py'); ap.add_argument('cmd', choices=['baseline']); ap.add_argument('--home', default=os.path.dirname(HERE))
    ap.add_argument('--ctx', default=None); ap.add_argument('--out', default=None); ap.add_argument('--ref', default=REF); ap.add_argument('--tol', type=float, default=.1)
    ap.add_argument('--no-hist', action='store_true'); a = ap.parse_args(argv)
    R = baseline(os.path.abspath(a.home), a.ctx, a.out, hist=not a.no_hist)
    ref = json.load(open(a.ref, encoding='utf-8'))
    if a.no_hist: ref = {k: v for k, v in ref.items() if not k[:4].isdigit() and k != 'regimes_2016'}
    bad = compare(R, ref, a.tol); n = leaves(ref)
    if a.out: json.dump(R, open(os.path.join(a.out, 'baseline.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(dict(finals=R.get('_finals'), n_trials=R.get('n_trials'), compared=n, outside_tol=len(bad), first=bad[:20]), ensure_ascii=False, indent=1))
    print('BASELINE REPRODUCED' if not bad else 'BASELINE DIFFERS', f'({n - len(bad)} of {n} numbers within {a.tol})')
    return 0 if not bad else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
