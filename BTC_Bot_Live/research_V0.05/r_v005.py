"""V0.05: the run research_V0.05/PREREG.md registered (committed before the vault was opened). Public market data only: the store
data/hist/btc.sqlite (read-only), Binance's daily BTCUSDT metric files and funding history (data.binance.vision, cached under
data/research_cache, not in git). No key, no account data.
Usage: python research_V0.05/r_v005.py [fit] [vault]      Writes research_V0.05/out/."""
import os, sys, io, json, glob, time, zipfile, urllib.request, importlib.util, concurrent.futures as cf
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(here)
sys.path.insert(0, os.path.join(ROOT, 'app')); sys.path.insert(0, os.path.join(ROOT, 'tests'))
os.environ['BOT_NO_CONTINUE'] = '1'
import histstore as HS, magnitude as MG
OUT = os.path.join(here, 'out'); CACHE = os.path.join(ROOT, 'data', 'research_cache')
VAULT0 = pd.Timestamp('2025-12-12', tz='UTC'); VIS = 'https://data.binance.vision/data/futures/um'
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def put(name, v):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, indent=1, default=lambda x: x.item() if hasattr(x, 'item') else str(x))
def t_req(n): return MG._t_required(n)


# ---------------------------------------------------------------- data
def minutes_close():
    S = HS.Store(HS.path_of(ROOT), ro=True); m = S.m1()
    return pd.Series(m['c'].astype(float), index=pd.to_datetime(m['em'] * 60, unit='s', utc=True)), S


def fetch(urls_paths, workers=16):
    def one(x):
        u, p = x
        if os.path.exists(p): return 1
        try: urllib.request.urlretrieve(u, p + '.tmp'); os.replace(p + '.tmp', p); return 1
        except Exception: return 0
    with cf.ThreadPoolExecutor(workers) as ex: return sum(ex.map(one, urls_paths))


def metrics(until):
    d = os.path.join(CACHE, 'metrics'); os.makedirs(d, exist_ok=True)
    days = pd.date_range(pd.Timestamp('2020-09-01'), pd.Timestamp(until).tz_localize(None) if pd.Timestamp(until).tzinfo else pd.Timestamp(until), freq='D')
    got = fetch([(f'{VIS}/daily/metrics/BTCUSDT/BTCUSDT-metrics-{x:%Y-%m-%d}.zip', os.path.join(d, f'BTCUSDT-metrics-{x:%Y-%m-%d}.zip')) for x in days])
    rows = []
    for f in sorted(glob.glob(os.path.join(d, '*.zip'))):
        try: z = zipfile.ZipFile(f); rows.append(pd.read_csv(io.BytesIO(z.read(z.namelist()[0]))))
        except Exception: pass
    M = pd.concat(rows); M['t'] = pd.to_datetime(M['create_time'], utc=True, format='mixed'); M = M.set_index('t').sort_index()
    for k in ('sum_open_interest', 'count_toptrader_long_short_ratio', 'sum_toptrader_long_short_ratio', 'count_long_short_ratio', 'sum_taker_long_short_vol_ratio'):
        M[k] = pd.to_numeric(M[k], errors='coerce')
    log('metrics files', got, 'of', len(days))
    return M


def funding():
    d = os.path.join(CACHE, 'funding'); os.makedirs(d, exist_ok=True)
    mon = pd.period_range('2020-01', pd.Timestamp.now().strftime('%Y-%m'), freq='M')
    fetch([(f'{VIS}/monthly/fundingRate/BTCUSDT/BTCUSDT-fundingRate-{p}.zip', os.path.join(d, f'BTCUSDT-fundingRate-{p}.zip')) for p in mon])
    rows = []
    for f in sorted(glob.glob(os.path.join(d, '*.zip'))):
        z = zipfile.ZipFile(f); x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
        if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
        rows.append(x.iloc[:, [0, 2]])
    F = pd.concat(rows); F.columns = ['t', 'rate']; F['t'] = pd.to_datetime(F.t.astype('int64'), unit='ms', utc=True); F['rate'] = F.rate.astype(float)
    return F.drop_duplicates('t').set_index('t').rate.sort_index()


def positioning(M, fund, lr):
    D = pd.DataFrame({'oi': M.sum_open_interest.resample('1D').last(), 'tt_acc': M.count_toptrader_long_short_ratio.resample('1D').last(),
                      'tt_pos': M.sum_toptrader_long_short_ratio.resample('1D').last(), 'ls_acc': M.count_long_short_ratio.resample('1D').last(),
                      'taker': M.sum_taker_long_short_vol_ratio.resample('1D').mean()})
    D['fund'] = fund.resample('1D').sum()
    F = pd.DataFrame(index=D.index)
    F['oi_chg7'] = np.log(D.oi).diff(7); F['tt_acc'] = D.tt_acc; F['tt_pos'] = D.tt_pos; F['ls_acc'] = D.ls_acc
    F['taker1'] = D.taker; F['taker7'] = D.taker.rolling(7).mean(); F['fund1'] = D.fund; F['fund7'] = D.fund.rolling(7).sum()
    F['tt_minus_ls'] = np.log(D.tt_pos) - np.log(D.ls_acc); F['oi_px_div'] = np.log(D.oi).diff(7) - lr.rolling(7).sum().reindex(D.index)
    return (F - F.rolling(180, min_periods=90).mean()) / F.rolling(180, min_periods=90).std()


def rank_ic(x, y, h):
    k = x.notna() & y.notna(); xs, ys = x[k].iloc[::h], y[k].iloc[::h]
    if len(xs) < 10: return dict(n=int(len(xs)), ic=None, t=None)
    ic = xs.rank().corr(ys.rank()); n = len(xs); t = ic * np.sqrt((n - 2) / max(1e-12, 1 - ic ** 2))
    return dict(n=int(n), ic=round(float(ic), 3), t=round(float(t), 2))


# ---------------------------------------------------------------- the fit period (the search, before the vault)
def fit_part(c, S):
    out = {}; c0 = c[c.index < VAULT0]; dc = c0.resample('1D').last().dropna(); lr = np.log(dc).diff()
    M = metrics(VAULT0 - pd.Timedelta(days=1)); fund = funding()
    Z = positioning(M[M.index < VAULT0], fund[fund.index < VAULT0], lr); rows = []
    for h in (1, 7, 30):
        y = lr.rolling(h).sum().shift(-h).reindex(Z.index)
        for col in Z.columns: rows.append(dict(h=h, f=col, **rank_ic(Z[col], y, h)))
    rows.sort(key=lambda r: -abs(r['t'] or 0)); out['positioning'] = dict(tests=len(rows), bar=round(float(__import__('scipy.stats', fromlist=['norm']).norm.ppf(1 - .025 / len(rows))), 2), rows=rows)
    log('positioning: best', rows[0], 'bar', out['positioning']['bar'])
    fy = fund.groupby(fund.index.year).agg(['sum', 'count', lambda s: float((s < 0).mean())]); fy.columns = ['sum', 'n', 'neg_share']
    out['carry'] = dict(per_year={str(k): dict(yield_pct=round(float(v['sum']) * 100, 2), n=int(v['n']), neg_share=round(float(v['neg_share']), 3)) for k, v in fy.iterrows()},
                        annualized_all_pct=round(float(fund.mean() * 3 * 365 * 100), 2))
    D = MG.daily_rv(S, os.path.join(CACHE, 'rv.csv')); Dfit = D[D.index < VAULT0]
    mag = {}
    for src, m in MG.SPEC['sources'].items():
        W = MG.walk(Dfit, m['h']); mag[src] = MG.grade(W[W.index + pd.Timedelta(days=m['h']) < VAULT0], m['h'])
    out['magnitude_fit'] = mag; log('magnitude fit', mag)
    put('fit.json', out); return out


# ---------------------------------------------------------------- the vault (once)
def vault_part(c, S):
    out = dict(opened=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), vault_from=str(VAULT0.date()), bar=t_req(4))
    D = MG.daily_rv(S, os.path.join(CACHE, 'rv.csv')); last = D.index[-1]; out['vault_until'] = str(last.date())
    for key, src in (('V1', 'mag_1d'), ('V2', 'mag_7d')):
        h = MG.SPEC['sources'][src]['h']; W = MG.walk(D, h)
        g = MG.grade(W[(W.index >= VAULT0) & (W.index + pd.Timedelta(days=h) <= last)], h)
        g['passed'] = bool(g.get('t') is not None and g['t'] >= out['bar'] and g.get('edge_pts', 0) > 0); out[key] = dict(src=src, **g); log(key, src, g)
    dc = c.resample('1D').last().dropna(); lr = np.log(dc).diff()
    M = metrics(last); cr = M.count_long_short_ratio.resample('1D').mean(); z = (cr - cr.rolling(180, min_periods=90).mean()) / cr.rolling(180, min_periods=90).std()
    y7 = lr.rolling(7).sum().shift(-7).reindex(z.index); zz = z[z.index >= VAULT0]; r3 = rank_ic(zz, y7.reindex(zz.index), 7)
    r3['passed'] = bool(r3.get('t') is not None and r3['ic'] < 0 and r3['t'] <= -3.14)          # chosen among 30 tests: the bar of PREREG
    out['V3'] = dict(src='crowd_contra', bar=-3.14, **r3); log('V3', out['V3'])
    try:
        sp = importlib.util.spec_from_file_location('r4', os.path.join(ROOT, 'research_V0.04', 'r_v004.py')); r4 = importlib.util.module_from_spec(sp); sp.loader.exec_module(r4)
        home, E, mm, pr, I_, F_ = r4.engine_on_real_minutes(); import loop as LP
        a = E.decide_v7(mm, pr, '2016-01-01', I_, F_, hist=True)['days']['value'].astype(float)
        n = E.decide_v7(mm, pr, '2016-01-01', I_, F_, hist=True, no_rf=True)['days']['value'].astype(float)
        ix = a.index if a.index.tz is not None else a.index.tz_localize('UTC'); a.index = ix; n.index = n.index if n.index.tz is not None else n.index.tz_localize('UTC')
        k = a.index >= VAULT0; out['V4'] = dict(what='V7 בלי ריבית מול V7, בכספת', **LP.Loop.vs_bench(n[k], a[k], 10000))
    except Exception as e: out['V4'] = dict(error=f'{type(e).__name__}: {e}'[:300])
    log('V4', out['V4'])
    put('vault.json', out); return out


if __name__ == '__main__':
    parts = [a for a in sys.argv[1:] if a in ('fit', 'vault')] or ['fit', 'vault']
    c, S = minutes_close()
    if 'fit' in parts: fit_part(c, S)
    if 'vault' in parts: vault_part(c, S)
