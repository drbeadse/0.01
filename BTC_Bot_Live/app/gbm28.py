"""V0.03 (9.9.17: "no new prediction model was built"): a new forecasting model, judged like every source and given no vote by itself.

  what     the chance that tomorrow's daily close is above today's, from gradient-boosted trees (scikit-learn's HistGradientBoosting,
           shallow, regularised) on what the daily candles show: returns over 1 to 30 days, the day's range and inner structure (which
           edge came first, the deepest dip inside the day), the place of the close in its 7 and 30 day range, volatility and its change,
           distance to the 50 and 200 day averages, the weekday; and, when the bot has them, the fear and greed index and the funding
           rate, each a day late (what was known at that close).
  how      walk-forward by year: the model for a year is fitted only on the years before it (at least 3), so every forecast of the
           record is out of sample. The judge: the Brier score against the base rate the same past gives (skill = 1 - brier/brier_base),
           its t over the days of the hold year, and the hit rate. "alive" only when the hold year's skill is positive with t at the bar
           (superaudit.t_required of the one model); otherwise "not alive", reported as such.
  where    its forecast for today goes to the board of what each part thinks (consensus.py) as a graded row WITHOUT a vote (novote), as
           the 28-frame learner's rows do: it earns weight only through the board's own record and a lesson the user (or the authority)
           promotes. It never trades.
No network, no key. Writes state/gbm28.json."""
import os, json, time, math
import numpy as np, pandas as pd

P0 = dict(min_train_years=3, hold_days=365, vault_days=365, max_depth=3, learning_rate=.05, max_iter=200, l2=1.0, min_leaf=40, seed=7)


def t_required(n): return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)


def daily_from_store(S):
    b = S.bars('1d', limit=None, done_only=True)
    if not len(b['c']): return None
    idx = pd.to_datetime(b['t0'] * 60, unit='s', utc=True)
    d = pd.DataFrame(dict(o=b['o'], h=b['h'], l=b['l'], c=b['c'], ih=b['ih'], il=b['il'], dd_in=b['dd_in']), index=idx)
    return d[d.c > 0]


def features(d, extra=None):
    """one row per day, from that day's close and before (extra: {name: Series by day}, used a day late)"""
    c = d.c; lr = np.log(c).diff(); X = pd.DataFrame(index=d.index)
    for k in (1, 3, 7, 14, 30): X[f'r{k}'] = np.log(c / c.shift(k))
    X['range1'] = d.h / d.l - 1; X['body1'] = d.c / d.o - 1
    X['high_first'] = (d.ih < d.il).astype(float) if 'ih' in d else np.nan
    X['dip_in'] = d.dd_in if 'dd_in' in d else np.nan
    for w in (7, 30):
        hi = d.h.rolling(w).max(); lo = d.l.rolling(w).min(); X[f'pos{w}'] = (c - lo) / (hi - lo).replace(0, np.nan)
    X['vol7'] = lr.rolling(7).std(); X['vol30'] = lr.rolling(30).std(); X['volr'] = X.vol7 / X.vol30
    X['ma50'] = c / c.rolling(50).mean() - 1; X['ma200'] = c / c.rolling(200).mean() - 1; X['wd'] = d.index.weekday.astype(float)
    for k, s in (extra or {}).items():
        try:
            s = pd.Series(s).astype(float); s.index = pd.to_datetime(s.index, utc=True).normalize(); s = s[~s.index.duplicated(keep='last')].sort_index()
            X[k] = s.reindex(d.index.normalize(), method='ffill').shift(1).values
        except Exception: pass
    y = (c.shift(-1) > c).astype(float); y[c.shift(-1).isna()] = np.nan
    return X, y


def _model(P):
    from sklearn.ensemble import HistGradientBoostingClassifier as H
    return H(max_depth=P['max_depth'], learning_rate=P['learning_rate'], max_iter=P['max_iter'], l2_regularization=P['l2'], min_samples_leaf=P['min_leaf'], random_state=P['seed'])


def _score(p, b, y):
    bm = (p - y) ** 2; bb = (b - y) ** 2; d = bb - bm; n = len(y)
    t = float(d.mean() / (d.std(ddof=1) / math.sqrt(n))) if n > 2 and d.std(ddof=1) > 0 else None
    return dict(n=int(n), brier=round(float(bm.mean()), 5), brier_base=round(float(bb.mean()), 5), skill=round(float(1 - bm.mean() / bb.mean()), 4) if bb.mean() > 0 else None,
                t=round(t, 2) if t is not None else None, hit=round(float(((p >= .5) == (y == 1)).mean()) * 100, 1), base_up=round(float(y.mean()) * 100, 1))


def run(d, extra=None, P=None, out_path=None, now_day=None):
    """the walk-forward record and today's forecast. d: daily candles (o, h, l, c, and ih, il, dd_in when known)."""
    P = dict(P0, **(P or {})); t0 = time.time()
    if d is None or len(d) < 400 * 3: return dict(ok=False, why='מעט מדי ימים')
    X, y = features(d, extra); X = X[[c for c in X.columns if X[c].notna().mean() > .5]]; ok = X.notna().sum(axis=1) >= len(X.columns) - 3      # a series it does not have is left out
    end = d.index[-1] - pd.Timedelta(days=P['vault_days']); hold0 = end - pd.Timedelta(days=P['hold_days'])
    years = sorted({t.year for t in X.index}); y0 = X.index[0].year + int(P['min_train_years'])
    rec = []; by_year = {}
    for Y in [yy for yy in years if yy >= y0]:
        tr = (X.index.year < Y) & ok & y.notna() & (X.index <= end); te = (X.index.year == Y) & ok & y.notna() & (X.index <= end)
        if tr.sum() < 500 or te.sum() < 30: continue
        m = _model(P).fit(X[tr].values, y[tr].values); p = m.predict_proba(X[te].values)[:, 1]; b = np.full(len(p), float(y[tr].mean()))
        by_year[str(Y)] = _score(p, b, y[te].values)
        rec.append(pd.DataFrame(dict(p=p, b=b, y=y[te].values), index=X.index[te]))
    if not rec: return dict(ok=False, why='אין שנה עם מספיק ימי אימון')
    R = pd.concat(rec); H = R[(R.index > hold0) & (R.index <= end)]; F = R[R.index <= hold0]
    hold = _score(H.p.values, H.b.values, H.y.values) if len(H) > 30 else None; fit = _score(F.p.values, F.b.values, F.y.values) if len(F) > 30 else None
    bar = t_required(1); alive = bool(hold and hold['skill'] is not None and hold['skill'] > 0 and (hold['t'] or 0) >= bar and fit and (fit['skill'] or 0) > 0)
    # today: fitted on everything known (the vault days included: a forecast is about tomorrow, not a test)
    trn = ok & y.notna(); m = _model(P).fit(X[trn].values, y[trn].values); xl = X[ok].iloc[[-1]]
    today = dict(day=str(xl.index[-1].date()), p_up=round(float(m.predict_proba(xl.values)[:, 1][0]), 4), base=round(float(y[trn].mean()), 4))
    out = dict(ok=True, made=time.strftime('%Y-%m-%d %H:%M'), days=int(len(d)), features=list(X.columns), years=by_year, fit=fit, hold=hold, bar=bar, alive=alive,
               verdict='חי' if alive else 'לא חי', today=today, secs=round(time.time() - t0, 1),
               note='כל תחזית ברשומה היא מחוץ למדגם (מודל לכל שנה, מאומן רק על השנים שלפניה). הניקוד מול שיעור הבסיס. בלוח: נמדד, בלי קול.')
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True); tmp = out_path + '.tmp'; json.dump(out, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, out_path)
    return out


def sources(v, now=None, max_age_h=36.):
    """today's forecast as one row of the board (graded, no vote), while it is about a day that is still ahead"""
    if not v or not v.get('ok') or not v.get('today'): return []
    try: age = (pd.Timestamp(now or time.time(), unit='s', tz='UTC') - pd.Timestamp(v['today']['day'], tz='UTC')).total_seconds() / 3600.
    except Exception: age = 0.
    if age > max_age_h + 24: return []
    h = v.get('hold') or {}
    return [dict(src='gbm28', label='מודל עצים על הנרות היומיים', kind='prob', h=24., value=float(v['today']['p_up']), base=float(v['today']['base']), novote=True,
                 note=f"שנת המבחן: כושר {h.get('skill')}, t={h.get('t')} (רף {v.get('bar')}), פגיעה {h.get('hit')}%; {v.get('verdict')}")]
