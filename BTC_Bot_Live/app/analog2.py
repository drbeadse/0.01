"""V0.03 (9.9.17: "a second version of similar states"): the nearest past days by the shape of the candles, not by the research vector
of analog.py, which failed every test it had (H1 to H5).

  what     for today, the 100 past days whose daily-candle shape was most like today's (the same features as gbm28: returns over 1 to
           30 days, the day's range and inner structure, the place in the 7 and 30 day range, volatility and its change, the distance to
           the 50 and 200 day averages; standardised on the training years), and the share of them whose next day closed higher.
  how      walk-forward by year, as gbm28: the neighbours of a day of year Y come only from the years before it. Judged by the Brier score
           against the base rate, its t over the hold year (superaudit.t_required of the one model) and the hit rate.
  where    a graded row on the board without a vote (novote), like gbm28 and the 28-frame learner. analog.py stays as it was (context).
No network, no key. Writes state/analog2.json."""
import os, json, time
import numpy as np, pandas as pd
import gbm28 as G

P0 = dict(k=100, min_train_years=3, hold_days=365, vault_days=365)


def _knn_p(Xtr, ytr, Xte, k):
    from sklearn.neighbors import KNeighborsClassifier as K
    mu = np.nanmean(Xtr, 0); sd = np.nanstd(Xtr, 0); sd[sd == 0] = 1.
    A = np.nan_to_num((Xtr - mu) / sd); B = np.nan_to_num((Xte - mu) / sd)
    m = K(n_neighbors=int(min(k, len(A))), weights='uniform').fit(A, ytr.astype(int))
    pr = m.predict_proba(B); return pr[:, list(m.classes_).index(1)] if 1 in m.classes_ else np.zeros(len(B))


def run(d, extra=None, P=None, out_path=None):
    P = dict(P0, **(P or {})); t0 = time.time()
    if d is None or len(d) < 400 * 3: return dict(ok=False, why='מעט מדי ימים')
    X, y = G.features(d, extra); X = X[[c for c in X.columns if c not in ('wd',) and X[c].notna().mean() > .5]]; ok = X.notna().sum(axis=1) >= len(X.columns) - 3
    end = d.index[-1] - pd.Timedelta(days=P['vault_days']); hold0 = end - pd.Timedelta(days=P['hold_days']); y0 = X.index[0].year + int(P['min_train_years'])
    rec = []; by_year = {}
    for Y in sorted({t.year for t in X.index}):
        if Y < y0: continue
        tr = (X.index.year < Y) & ok & y.notna() & (X.index <= end); te = (X.index.year == Y) & ok & y.notna() & (X.index <= end)
        if tr.sum() < 500 or te.sum() < 30: continue
        p = _knn_p(X[tr].values, y[tr].values, X[te].values, P['k']); b = np.full(len(p), float(y[tr].mean()))
        by_year[str(Y)] = G._score(p, b, y[te].values); rec.append(pd.DataFrame(dict(p=p, b=b, y=y[te].values), index=X.index[te]))
    if not rec: return dict(ok=False, why='אין שנה עם מספיק ימי אימון')
    R = pd.concat(rec); H = R[(R.index > hold0) & (R.index <= end)]; F = R[R.index <= hold0]
    hold = G._score(H.p.values, H.b.values, H.y.values) if len(H) > 30 else None; fit = G._score(F.p.values, F.b.values, F.y.values) if len(F) > 30 else None
    bar = G.t_required(1); alive = bool(hold and hold['skill'] is not None and hold['skill'] > 0 and (hold['t'] or 0) >= bar and fit and (fit['skill'] or 0) > 0)
    trn = ok & y.notna(); xl = X[ok].iloc[[-1]]
    today = dict(day=str(xl.index[-1].date()), p_up=round(float(_knn_p(X[trn].values, y[trn].values, xl.values, P['k'])[0]), 4), base=round(float(y[trn].mean()), 4))
    out = dict(ok=True, made=time.strftime('%Y-%m-%d %H:%M'), k=P['k'], years=by_year, fit=fit, hold=hold, bar=bar, alive=alive, verdict='חי' if alive else 'לא חי', today=today,
               secs=round(time.time() - t0, 1), note='השכנים של כל יום רק מהשנים שלפניו. בלוח: נמדד, בלי קול. analog.py (הגרסה הראשונה) נשאר הקשר בלבד.')
    if out_path:
        os.makedirs(os.path.dirname(out_path), exist_ok=True); tmp = out_path + '.tmp'; json.dump(out, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, out_path)
    return out


def sources(v, now=None):
    r = G.sources(v, now)
    for x in r: x.update(src='analog2', label='מצבים דומים 2 (לפי צורת הנרות)', note=x['note'].replace('שנת המבחן', 'שנת המבחן (100 שכנים)'))
    return r
