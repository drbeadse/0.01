"""V0.06: the runs research_V0.06/PREREG.md registered (committed before any of them). Public market data only: the store
data/hist/btc.sqlite (read-only), Binance funding, daily metrics and premium-index klines from data.binance.vision (cached under
data/research_cache, not in git), frozen/cm_btc.csv. No key, no account data.
Usage: python research_V0.06/r_v006.py [t4] [t5] [t6] [t7]      Writes research_V0.06/out/ (and counts the vault opening in a trials file)."""
import os, sys, io, json, glob, time, zipfile, math, importlib.util
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(here)
sys.path.insert(0, os.path.join(ROOT, 'app')); sys.path.insert(0, os.path.join(ROOT, 'tests'))
os.environ['BOT_NO_CONTINUE'] = '1'
import histstore as HS, magnitude as MG, trials as TR
OUT = os.path.join(here, 'out'); CACHE = os.path.join(ROOT, 'data', 'research_cache')
VAULT0 = pd.Timestamp('2025-12-12', tz='UTC'); VIS = 'https://data.binance.vision/data/futures/um'
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def put(name, v):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, indent=1, default=lambda x: x.item() if hasattr(x, 'item') else str(x))
def _r5():
    sp = importlib.util.spec_from_file_location('r5', os.path.join(ROOT, 'research_V0.05', 'r_v005.py')); r5 = importlib.util.module_from_spec(sp); sp.loader.exec_module(r5); return r5
def periods(s):
    s = s.copy(); s.index = s.index if s.index.tz is not None else s.index.tz_localize('UTC')
    return {'before': s[s.index < VAULT0], 'vault': s[s.index >= VAULT0]}
def count_vault(why):
    """the opening of the old vault is a trial (state/trials.jsonl of this research run's own register: research_V0.06/out/trials.jsonl)"""
    T = TR.Trials(OUT); T.path = os.path.join(OUT, 'trials.jsonl'); T._rows = None
    T.add('vault_open', 'vault_2025', f'vault opened: research_V0.06 {why}', 'research', status='ran', key=f'research_V0.06|{why}')


def stats(v):
    """CAGR, max drawdown, daily CVaR(5%), from a daily value series"""
    v = v.dropna().astype(float)
    if len(v) < 30: return dict(n=len(v))
    r = v.pct_change().dropna(); yrs = (v.index[-1] - v.index[0]).days / 365.25
    q = r.quantile(.05)
    return dict(n=len(v), cagr_pct=round(((v.iloc[-1] / v.iloc[0]) ** (1 / yrs) - 1) * 100, 2) if yrs > 0 else None,
                mdd_pct=round(float((v / v.cummax() - 1).min() * 100), 2), cvar5_pct=round(float(r[r <= q].mean() * 100), 3), vol_pct=round(float(r.std() * math.sqrt(365) * 100), 2))


# ---------------------------------------------------------------- test 4: the range buy at a quarter size, or none (frozen V7)
def t4():
    r4mod = importlib.util.spec_from_file_location('r4', os.path.join(ROOT, 'research_V0.04', 'r_v004.py')); r4 = importlib.util.module_from_spec(r4mod); r4mod.loader.exec_module(r4)
    home, E, mm, pr, I_, F_ = r4.engine_on_real_minutes()
    V = {}
    for k, share in (('full', 1.), ('quarter', .25), ('none', 0.)):
        d = E.decide_v7(mm, pr, '2016-01-01', I_, F_, hist=True, no_rf=True, short=0., share=share)['days']['value'].astype(float); V[k] = d; log('t4', k, len(d))
    out = dict(what='V7 ספוטי (בלי ריבית ובלי שורט), קניית טווח מלאה / רבע / בלי, בקוד הקפוא על הדקות האמיתיות', bar='MDD וגם CVaR נמוכים מהמלא, ו-CAGR לא יותר מנקודה מתחתיו, בשתי התקופות')
    for per in ('before', 'vault'):
        S = {k: stats(periods(v)[per]) for k, v in V.items()}; out[per] = S
    def ok(k):
        return all(out[p][k].get('mdd_pct') is not None and out[p][k]['mdd_pct'] > out[p]['full']['mdd_pct'] and out[p][k]['cvar5_pct'] > out[p]['full']['cvar5_pct']
                   and out[p][k]['cagr_pct'] >= out[p]['full']['cagr_pct'] - 1. for p in ('before', 'vault'))
    out['passed'] = dict(quarter=ok('quarter'), none=ok('none')); count_vault('t4'); put('t4_range_buy.json', out); log('t4', out['passed']); return out, home, E, mm, pr, I_, F_


# ---------------------------------------------------------------- test 5: a volatility cap from the forecast range (approximation)
def t5(E=None, mm=None, pr=None, I_=None, F_=None):
    if E is None:
        r4mod = importlib.util.spec_from_file_location('r4', os.path.join(ROOT, 'research_V0.04', 'r_v004.py')); r4 = importlib.util.module_from_spec(r4mod); r4mod.loader.exec_module(r4)
        _, E, mm, pr, I_, F_ = r4.engine_on_real_minutes()
    r = E.decide_v7(mm, pr, '2016-01-01', I_, F_, hist=True, no_rf=True, short=0.); D = r['days'].copy()
    D.index = D.index if D.index.tz is not None else D.index.tz_localize('UTC')
    S = HS.Store(HS.path_of(ROOT), ro=True); RV = MG.daily_rv(S, os.path.join(CACHE, 'rv.csv'))
    RV.index = RV.index if RV.index.tz is not None else RV.index.tz_localize('UTC')
    W = MG.walk(RV, 1)                                   # the walk-forward forecast range of mag_1d (made before each day)
    fc = W['pred'].astype(float)                       # the HAR forecast of the next day's volatility, out of sample
    fc.index = fc.index if fc.index.tz is not None else fc.index.tz_localize('UTC')
    c = RV['c'].astype(float); rb = c.pct_change()
    val = D['value'].astype(float); expo = None
    for col in ('exposure', 'expo', 'btc_share'):
        if col in D: expo = D[col].astype(float); break
    if expo is None and 'btc' in D: expo = (D['btc'].astype(float) * c.reindex(D.index, method='ffill')) / val
    if expo is None: expo = (val.pct_change() / rb.reindex(val.index)).clip(0, 1)            # last resort: implied from the returns (flagged)
    expo = expo.reindex(rb.index, method='ffill').fillna(0.).clip(0, 1)
    cap = fc.rolling(365, min_periods=180).median().shift(1); k = (cap / fc).clip(upper=1.).reindex(rb.index).fillna(1.)
    e0 = expo.shift(1).fillna(0.); e1 = (expo * k).shift(1).fillna(0.)
    base = (1 + e0 * rb).cumprod(); capd = (1 + e1 * rb - (e1.diff().abs().fillna(0.) * .0025)).cumprod()
    out = dict(what='קירוב (לא הקוד הקפוא): החשיפה היומית של V7 הספוטי כפול min(1, תקרה/תחזית), עלות 0.25% על השינוי', bar='MDD ו-ES(5%) נמוכים, ו-IR מול V7 הספוטי לפחות -0.2, בשתי התקופות')
    for per in ('before', 'vault'):
        b = periods(base)[per]; x = periods(capd)[per]
        if len(b) < 60: out[per] = dict(n=len(b)); continue
        ex = x.pct_change() - b.pct_change(); ir = float(ex.mean() / ex.std() * math.sqrt(365)) if ex.std() > 0 else None
        out[per] = dict(base=stats(b), cap=stats(x), ir_vs_base=None if ir is None else round(ir, 3))
    ok = all(isinstance(out[p].get('cap'), dict) and out[p]['cap']['mdd_pct'] > out[p]['base']['mdd_pct'] and out[p]['cap']['cvar5_pct'] > out[p]['base']['cvar5_pct']
             and (out[p]['ir_vs_base'] or -9) >= -.2 for p in ('before', 'vault'))
    out['passed'] = bool(ok); count_vault('t5'); put('t5_vol_cap.json', out); log('t5', out['passed']); return out


# ---------------------------------------------------------------- test 6: additions to the HAR
def qlike(rv2, f2): return rv2 / f2 - np.log(rv2 / f2) - 1


def dm(d, lag=5):
    """Diebold-Mariano on the loss difference d (base - candidate: positive = the candidate is better), Newey-West HAC"""
    d = np.asarray(d, float); d = d[np.isfinite(d)]; n = len(d)
    if n < 100: return None, None
    m = d.mean(); e = d - m; g0 = e @ e / n; s = g0
    for k in range(1, lag + 1): s += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k] / n)
    t = m / math.sqrt(max(s, 1e-20) / n); from statistics import NormalDist as ND
    return t, 2 * (1 - ND().cdf(abs(t)))


def t6():
    S = HS.Store(HS.path_of(ROOT), ro=True); RV = MG.daily_rv(S, os.path.join(CACHE, 'rv.csv'))
    RV.index = RV.index if RV.index.tz is not None else RV.index.tz_localize('UTC'); RV = RV[RV.index >= pd.Timestamp('2016-01-01', tz='UTC')]
    lv = np.log(RV['rv'].astype(float).clip(lower=1e-5) ** 2); r = np.log(RV['c'].astype(float)).diff()
    X = pd.DataFrame(dict(d=lv, w=lv.rolling(5).mean(), m=lv.rolling(22).mean()), index=RV.index)
    r5 = _r5(); F = r5.funding(); fd = F.resample('1D').sum(); fd.index = fd.index.tz_convert('UTC') if fd.index.tz is not None else fd.index.tz_localize('UTC')
    M = r5.metrics(RV.index[-1]); oi = M.sum_open_interest.resample('1D').last(); cr = M.count_long_short_ratio.resample('1D').mean()
    for s_ in (oi, cr): s_.index = s_.index.tz_convert('UTC') if s_.index.tz is not None else s_.index.tz_localize('UTC')
    cm = pd.read_csv(os.path.join(ROOT, 'frozen', 'cm_btc.csv'), usecols=['time', 'TxCnt']); cm['time'] = pd.to_datetime(cm['time'], utc=True); tx = cm.set_index('time').TxCnt.astype(float)
    sd = r.rolling(60, min_periods=30).std()
    C = {'weekend': pd.Series((RV.index.dayofweek >= 5).astype(float), index=RV.index).shift(-1),      # tomorrow is a weekend day (known today)
         'monday': pd.Series((RV.index.dayofweek == 6).astype(float), index=RV.index),                  # tomorrow is Monday
         'jump': (r.abs() > 3 * sd.shift(1)).astype(float),
         'abs_funding': fd.abs().reindex(RV.index),
         'oi_change': np.log(oi).diff().reindex(RV.index),
         'crowd_z': ((cr - cr.rolling(180, min_periods=90).mean()) / cr.rolling(180, min_periods=90).std()).reindex(RV.index),
         'txcnt_change': np.log(tx).diff().reindex(RV.index)}
    y = lv.shift(-1)                                     # tomorrow's log variance
    def walk(cols):
        D = pd.concat([X] + [cols] if cols is not None else [X], axis=1); D['y'] = y; D = D.replace([np.inf, -np.inf], np.nan).dropna(); P = pd.Series(np.nan, index=D.index)      # infinities (log of a missing 0) are dropped: see RESULTS
        for i in range(730, len(D), 90):
            tr = D.iloc[:i]; te = D.iloc[i:i + 90]; A = np.c_[np.ones(len(tr)), tr.drop(columns='y').values]
            b, *_ = np.linalg.lstsq(A, tr.y.values, rcond=None); res = tr.y.values - A @ b; s2 = res.var()
            P.iloc[i:i + 90] = np.c_[np.ones(len(te)), te.drop(columns='y').values] @ b + s2 / 2
        return P.dropna(), D.y
    out = dict(what='תוספות ל-HAR של log-variance, כל מועמד לבד, התאמה כל 90 ימים בהליכה קדימה; QLIKE מול ה-HAR לבד; DM עם HAC', bar_p=round(.05 / 7, 5), candidates={})
    for name, s_ in C.items():
        s_ = s_.rename(name); pc, yy = walk(s_.to_frame()); pb, _ = walk(None)
        ix = pc.index.intersection(pb.index); rv2 = np.exp(yy.reindex(ix)); fb = np.exp(pb.reindex(ix)); fc_ = np.exp(pc.reindex(ix))
        d = (qlike(rv2, fb) - qlike(rv2, fc_)); res = {}
        for per in ('before', 'vault'):
            dd = periods(d)[per]; t, p = dm(dd.values)
            res[per] = dict(n=int(len(dd)), mean_gain=None if not len(dd) else round(float(dd.mean()), 5), t=None if t is None else round(t, 3), p=None if p is None else round(p, 6))
        res['passed'] = bool(all(res[x]['p'] is not None and res[x]['p'] < .05 / 7 and res[x]['mean_gain'] > 0 for x in ('before', 'vault')))
        out['candidates'][name] = res; log('t6', name, res)
    count_vault('t6'); put('t6_har.json', out); return out


# ---------------------------------------------------------------- test 7: funding and premium as a tail signal
def premium():
    d = os.path.join(CACHE, 'premium'); os.makedirs(d, exist_ok=True); r5 = _r5()
    mon = pd.period_range('2020-01', pd.Timestamp.now().strftime('%Y-%m'), freq='M')
    r5.fetch([(f'{VIS}/monthly/premiumIndexKlines/BTCUSDT/1d/BTCUSDT-1d-{p}.zip', os.path.join(d, f'BTCUSDT-1d-{p}.zip')) for p in mon])
    rows = []
    for f in sorted(glob.glob(os.path.join(d, '*.zip'))):
        try:
            z = zipfile.ZipFile(f); x = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), header=None)
            if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
            rows.append(x.iloc[:, [0, 4]])
        except Exception: pass
    if not rows: return pd.Series(dtype=float)
    P = pd.concat(rows); P.columns = ['t', 'c']; P['t'] = pd.to_datetime(P.t.astype('int64'), unit='ms', utc=True); return P.drop_duplicates('t').set_index('t').c.astype(float).sort_index()


def t7():
    S = HS.Store(HS.path_of(ROOT), ro=True); RV = MG.daily_rv(S, os.path.join(CACHE, 'rv.csv')); RV.index = RV.index if RV.index.tz is not None else RV.index.tz_localize('UTC')
    c = RV['c'].astype(float)
    fwd_min = pd.Series([c.iloc[i + 1:i + 31].min() if i + 31 <= len(c) else np.nan for i in range(len(c))], index=c.index)
    dd30 = (fwd_min / c - 1) <= -.10
    r5 = _r5(); fd = r5.funding().resample('1D').sum(); fd.index = fd.index.tz_convert('UTC') if fd.index.tz is not None else fd.index.tz_localize('UTC')
    sig = {'funding_7d': fd.rolling(7).mean(), 'premium': premium().rolling(7).mean()}
    out = dict(what='P(ירידה של 10% ומעלה ב-30 הימים הבאים) בעשירון העליון (מדורג על העבר בלבד) מול שאר הימים; t על בלוקים לא חופפים של 30 יום', bar='הפרש 10 נקודות ומעלה, t>=2.5, בשתי התקופות', signals={})
    for name, s_ in sig.items():
        if not len(s_.dropna()): out['signals'][name] = dict(error='אין נתונים'); continue
        s_ = s_.reindex(c.index); top = s_.expanding(min_periods=180).rank(pct=True).shift(0) >= .9
        res = {}
        for per in ('before', 'vault'):
            k = periods(pd.Series(1, index=c.index))[per].index; T = top.reindex(k); Y = dd30.reindex(k); ok = T.notna() & Y.notna() & s_.reindex(k).notna()
            blk = pd.Series(np.arange(len(k)) // 30, index=k)[ok]; T = T[ok].astype(bool); Y = Y[ok].astype(float)
            a = Y[T].groupby(blk[T]).mean(); b = Y[~T].groupby(blk[~T]).mean()
            if len(a) < 3 or len(b) < 3: res[per] = dict(n_top=int(T.sum()), n_blocks_top=len(a)); continue
            diff = a.mean() - b.mean(); se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)); t = diff / se if se > 0 else None
            res[per] = dict(p_top=round(float(a.mean()) * 100, 1), p_rest=round(float(b.mean()) * 100, 1), diff_pts=round(float(diff) * 100, 1), t=None if t is None else round(t, 2), blocks_top=len(a))
        res['passed'] = bool(all(isinstance(res.get(x), dict) and res[x].get('t') is not None and res[x]['diff_pts'] >= 10 and res[x]['t'] >= 2.5 for x in ('before', 'vault')))
        out['signals'][name] = res; log('t7', name, res)
    count_vault('t7'); put('t7_tail.json', out); return out


if __name__ == '__main__':
    parts = [a for a in sys.argv[1:] if a in ('t4', 't5', 't6', 't7')] or ['t6', 't7', 't4', 't5']
    E_ = None
    if 't6' in parts: t6()
    if 't7' in parts: t7()
    if 't4' in parts: _, *E_ = t4()
    if 't5' in parts: t5(*(E_[1:] if E_ else []))
