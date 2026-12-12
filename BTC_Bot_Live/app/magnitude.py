"""V0.05: how big the next move will be, not which way. The size of bitcoin's moves clusters (a wild day is followed by wild days), and a
HAR model on realized volatility (Corsi 2009: yesterday, the last week, the last month) is the standard way to forecast it. Its direction,
from the same data, is a coin (research_V0.05: 0.55 points above the base rate, t=0.59); its size is not.

Two sources, written down in research_V0.05/PREREG.md before the vault was opened:
  mag_1d  will tomorrow's intraday volatility (the root of the summed squared one-minute log returns of the UTC day) be above its median
          of the last 60 days? (fit period 2018-2025, out of sample: right 67.9% against a base rate of 54.1%, t=15.8)
  mag_7d  will the volatility of the next 7 days be above the median of the last 60 days' 7-day volatility? (8.2 points, t=3.43 on
          non-overlapping weeks)
The model: a logistic regression on log(rv), log(mean rv 5 days), log(mean rv 22 days), refit every 90 rows on everything known then
(labels that ended by the fit day), from 730 rows on; the rows are fixed from 2016-01-01, so a past forecast never changes.

Alive, the same principle as the loop's L3 for a family with a starting point from history:
  (1) its out-of-sample history beats the base rate with t >= the board's bar for two sources (consensus._t_required(2));
  (2) the vault (the last 365 days before 2025-12-12, opened once, research_V0.05) agrees: VAULT below;
  (3) 14 live forecasts, written down here before their outcome, that do not contradict it (live t >= -1).
A weekly forecast counts as a seventh of a case a day (overlapping weeks), as on the board. It forecasts size, not direction: by itself
it cannot make money; it is context for the brain, the stamp and the risk card, and the rating's prediction area counts it apart
(at most 2 points). Nothing here places, sizes or cancels an order."""
import json, math, os, time
import numpy as np, pandas as pd

SPEC = dict(version='M1', written='2026-12-12', start='2016-01-01', median_days=60, refit_rows=90, min_train=730, live_min=14, live_t_floor=-1.,
            sources=dict(mag_1d=dict(h=1, he='התנודתיות של מחר מעל החציון של 60 הימים'),
                         mag_7d=dict(h=7, he='התנודתיות של 7 הימים הבאים מעל החציון של 60 הימים')))
# V0.06: context sources (research_V0.06 test 6): logged and graded forward like the others, weight 0, never 'alive' here and outside the
# count of sources that sets the bar (adding one does not move the bar the vault was opened with)
CTX_SOURCES = dict(mag_1d_cal=dict(h=1, cal=True, he='התנודתיות של מחר מעל החציון, עם לוח השבוע (סוף שבוע, יום שני): מבחן 6 של V0.06, הקשר בלבד'))
# the vault's one verdict per source (research_V0.05/out/vault.json, opened once on 2026-12-12 17:43 UTC; the bar 2.17 = four targets weighed before it)
VAULT = {'mag_1d': {'passed': True, 't': 5.59, 'edge_pts': 13.81, 'hit': 0.6713, 'base': 0.5331, 'n': 362, 'independent': 362.0, 'since': '2025-12-12', 'until': '2026-12-08'}, 'mag_7d': {'passed': False, 't': 1.95, 'edge_pts': 12.92, 'hit': 0.6685, 'base': 0.5393, 'n': 356, 'independent': 50.9, 'since': '2025-12-12', 'until': '2026-12-02'}}
COLS = ('rv1', 'rv5', 'rv22')


def _t_required(n):
    return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)


def daily_rv(S, cache_path=None, today_day=None, chunk_days=365):
    """Per complete UTC day from the store's minutes: the last close c and rv = sqrt(sum of squared one-minute log returns). Kept by day in
    cache_path, so a day is read once (the first run reads the history a year at a time: a 4 GB computer never holds all the minutes)."""
    old = pd.read_csv(cache_path, float_precision='round_trip') if cache_path and os.path.exists(cache_path) else pd.DataFrame(columns=['day', 'c', 'rv', 'n'])
    today_day = int(time.time() // 86400) if today_day is None else int(today_day)
    have = int(old.day.max()) if len(old) else None; prev_c = float(old.c.iloc[-1]) if len(old) else None
    row0 = S.con().execute('SELECT MIN(day) FROM m1day').fetchone()[0]
    if row0 is None: return _frame(old)
    d0 = int(row0) if have is None else have + 1; rows = []
    while d0 < today_day:
        d1 = min(today_day, d0 + chunk_days); m = S.m1(d0, d1)
        if len(m['em']):
            em = m['em']; lc = np.log(m['c'].astype(float)); day = em // 1440
            prev = np.r_[np.log(prev_c) if prev_c else lc[0], lc[:-1]]; r2 = (lc - prev) ** 2
            st = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1]; n = np.diff(np.r_[st, len(day)])
            s2 = np.add.reduceat(r2, st); last = m['c'][st + n - 1].astype(float)
            rows += [(int(day[a]), float(L), float(np.sqrt(v)), int(k)) for a, L, v, k in zip(st, last, s2, n)]
            prev_c = float(m['c'][-1])
        d0 = d1
    if rows: old = pd.concat([old, pd.DataFrame(rows, columns=old.columns)]).drop_duplicates('day', keep='last').sort_values('day')
    if cache_path and rows:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True); old.to_csv(cache_path + '.tmp', index=False, float_format='%.17g'); os.replace(cache_path + '.tmp', cache_path)
    return _frame(old)


def _frame(old):
    if not len(old): return pd.DataFrame(columns=['c', 'rv'])
    idx = pd.to_datetime(old.day.astype('int64') * 86400, unit='s', utc=True)
    d = pd.DataFrame(dict(c=old.c.astype(float).values, rv=old.rv.astype(float).values), index=idx)
    return d[(d.c > 0) & (d.rv > 0)]


def features(D, cal=False):
    rv = D.rv
    X = pd.DataFrame(dict(rv1=np.log(rv), rv5=np.log(rv.rolling(5).mean()), rv22=np.log(rv.rolling(22).mean())), index=D.index)
    if cal:          # V0.06 (research_V0.06 test 6 passed: weekend and Monday): is tomorrow a weekend day, is tomorrow a Monday (known today)
        dw = pd.Series(D.index.dayofweek, index=D.index); X['wknd'] = ((dw + 1) % 7 >= 5).astype(float); X['mon'] = (dw == 6).astype(float)
    return X


def target(D, h):
    """(y, thr, now): y[t] = the volatility of the h days after t above the median of the last 60 days of h-day volatility at t (NaN until
    known); thr = that median; now = the h-day volatility ending at t"""
    rv = D.rv
    now = rv if h == 1 else np.sqrt((rv ** 2).rolling(h).sum())
    thr = now.rolling(SPEC['median_days']).median(); fut = now.shift(-h)
    y = (fut > thr).astype(float).where(fut.notna() & thr.notna())
    return y, thr, now


def _logit(A, y, iters=100):
    w = np.zeros(A.shape[1])
    for _ in range(iters):
        z = 1 / (1 + np.exp(-A @ w)); g = A.T @ (y - z); H = (A * (z * (1 - z))[:, None]).T @ A + 1e-6 * np.eye(len(w)); w += np.linalg.solve(H, g)
        if np.abs(g).max() < 1e-9: break
    return w


def walk(D, h, cal=False):
    """Out-of-sample probabilities for every row from min_train on (refit every refit_rows rows, labels known by then only), and the HAR
    forecast of the next h days' volatility (least squares on the log), for display. The rows start at SPEC['start'] and the first row with
    all features: a later day never changes an earlier forecast."""
    X = features(D, cal); y, thr, now = target(D, h)
    ok = X.notna().all(1) & thr.notna() & (X.index >= pd.Timestamp(SPEC['start'], tz='UTC'))
    X, y, thr, now = X[ok], y[ok], thr[ok], now[ok]
    p = pd.Series(np.nan, index=X.index); pred = pd.Series(np.nan, index=X.index); N = len(X); R = SPEC['refit_rows']
    ly = np.log(now.shift(-h))                                       # the h-day volatility that follows (for the level forecast)
    i = SPEC['min_train']
    while i < N:
        n = i - h                                                    # rows whose label ended by row i (the fit day)
        k = y.iloc[:n].notna().values
        A = np.c_[np.ones(n), X.values[:n]][k]; w = _logit(A, y.iloc[:n].values[k])
        kl = np.isfinite(ly.iloc[:n].values); wl = np.linalg.lstsq(np.c_[np.ones(n), X.values[:n]][kl], ly.iloc[:n].values[kl], rcond=None)[0]
        te = slice(i, min(i + R, N)); B = np.c_[np.ones(te.stop - te.start), X.values[te]]
        p.iloc[te] = 1 / (1 + np.exp(-B @ w)); pred.iloc[te] = np.exp(B @ wl)
        i += R
    return pd.DataFrame(dict(p=p, y=y, thr=thr, now=now, pred=pred))


def grade(rows, h):
    """rows: DataFrame with p (probability) and y (outcome 0/1). Hit of the call (p > .5) minus the base rate of the same rows; a weekly
    row is a seventh of an independent case."""
    k = rows.p.notna() & rows.y.notna(); r = rows[k]
    if len(r) < 2: return dict(n=int(len(r)), independent=round(len(r) / h, 1), t=None)
    hit = ((r.p > .5).astype(float) == r.y).astype(float); base = max(r.y.mean(), 1 - r.y.mean()); d = hit - base
    sd = float(d.std(ddof=1)); n_ind = len(d) / h
    t = None if sd <= 0 else float(d.mean() / sd * math.sqrt(n_ind))
    if sd <= 0: t = 99. if d.mean() > 0 else (-99. if d.mean() < 0 else 0.)
    return dict(n=int(len(d)), independent=round(n_ind, 1), hit=round(float(hit.mean()), 4), base=round(float(base), 4),
                edge_pts=round(float((hit.mean() - base) * 100), 2), t=round(t, 2), since=str(r.index[0].date()), until=str(r.index[-1].date()))


class Magnitude:
    def __init__(self, home, log=None):
        self.home = home; self.log = log or (lambda *a: None)
        self.path = os.path.join(home, 'state', 'magnitude.jsonl'); self.out = os.path.join(home, 'state', 'magnitude.json')

    def read(self):
        if not os.path.exists(self.path): return []
        out = []
        for L in open(self.path, encoding='utf-8'):
            try: out.append(json.loads(L))
            except Exception: pass
        return out

    def write_today(self, src, row):
        """the forecast of the last complete day, once, before its outcome (a forecast already written is never replaced)"""
        have = {(x.get('src'), x.get('day')) for x in self.read()}
        if (src, row['day']) in have: return False
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, 'a', encoding='utf-8') as f: f.write(json.dumps(dict(src=src, made=round(time.time()), **row), ensure_ascii=False) + '\n')
        return True

    def run(self, D, vault=None, now=None):
        """D: daily_rv(). Writes today's forecasts, grades the history and the live record, and writes state/magnitude.json."""
        vault = VAULT if vault is None else vault; bar = _t_required(len(SPEC['sources'])); out = dict(ok=True, made=round(time.time() if now is None else now),
                    spec=dict(version=SPEC['version'], written=SPEC['written']), bar=bar, sources={}, alive=[])
        if D is None or len(D) < SPEC['min_train'] + 100: return dict(ok=False, why='אין מספיק ימים')
        logged = pd.DataFrame(self.read())
        for src, meta in SPEC['sources'].items():
            h = meta['h']; W = walk(D, h); last = W.index[-1]
            today = dict(day=str(last.date()), p=None if not np.isfinite(W.p.iloc[-1]) else round(float(W.p.iloc[-1]), 4), h=h,
                         thr_pct=round(float(W.thr.iloc[-1]) * 100, 3), pred_pct=None if not np.isfinite(W.pred.iloc[-1]) else round(float(W.pred.iloc[-1]) * 100, 3),
                         now_pct=round(float(W.now.iloc[-1]) * 100, 3))
            if today['p'] is not None: self.write_today(src, today)
            L = logged[logged.src == src] if len(logged) else pd.DataFrame()
            first_live = pd.Timestamp(L.day.min(), tz='UTC') if len(L) else pd.Timestamp(last.date(), tz='UTC') + pd.Timedelta(days=1)
            hist = grade(W[W.index < first_live], h)
            if len(L):
                lv = pd.DataFrame(dict(p=L.p.astype(float).values), index=pd.to_datetime(L.day.values).tz_localize('UTC'))
                lv['y'] = W.y.reindex(lv.index).values; live = grade(lv, h)
            else: live = dict(n=0, independent=0., t=None)
            vt = (vault or {}).get(src); why = []
            ok_h = hist.get('t') is not None and hist['t'] >= bar and hist.get('edge_pts', 0) > 0
            if not ok_h: why.append(f"ההיסטוריה מחוץ למדגם לא עוברת את הרף (t={hist.get('t')}, רף {bar})")
            ok_v = bool(vt and vt.get('passed'))
            if not ok_v: why.append('הכספת לא אישרה' if vt else 'הכספת עוד לא נפתחה')
            ok_l = live['n'] >= SPEC['live_min'] and (live.get('t') is None or live['t'] >= SPEC['live_t_floor'])
            if live['n'] < SPEC['live_min']: why.append(f"{live['n']} מתוך {SPEC['live_min']} תחזיות חיות שקיבלו ציון")
            elif not ok_l: why.append(f"התחזיות החיות סותרות את ההיסטוריה (t={live.get('t')}, רצפה {SPEC['live_t_floor']:g})")
            alive = bool(ok_h and ok_v and ok_l)
            out['sources'][src] = dict(he=meta['he'], h=h, today=today, history=hist, vault=vt, live=live, alive=alive,
                                       need=max(0, SPEC['live_min'] - int(live['n'])), why='; '.join(why) if why else 'חי: היסטוריה, כספת ו-14 ימים חיים')
            if alive: out['alive'].append(src)
        out['context'] = {}
        for src, meta in CTX_SOURCES.items():
            try:
                h = meta['h']; W = walk(D, h, cal=True); last = W.index[-1]
                today = dict(day=str(last.date()), p=None if not np.isfinite(W.p.iloc[-1]) else round(float(W.p.iloc[-1]), 4), h=h, pred_pct=None if not np.isfinite(W.pred.iloc[-1]) else round(float(W.pred.iloc[-1]) * 100, 3))
                if today['p'] is not None: self.write_today(src, today)
                L = logged[logged.src == src] if len(logged) else pd.DataFrame()
                first_live = pd.Timestamp(L.day.min(), tz='UTC') if len(L) else pd.Timestamp(last.date(), tz='UTC') + pd.Timedelta(days=1)
                hist = grade(W[W.index < first_live], h)
                if len(L):
                    lv = pd.DataFrame(dict(p=L.p.astype(float).values), index=pd.to_datetime(L.day.values).tz_localize('UTC')); lv['y'] = W.y.reindex(lv.index).values; live = grade(lv, h)
                else: live = dict(n=0, independent=0., t=None)
                out['context'][src] = dict(he=meta['he'], today=today, history=hist, live=live, weight=0)
            except Exception as e: out['context'][src] = dict(error=str(e)[:160])
        out['note'] = 'חוזה כמה המחיר יזוז, לא לאן. לבד הוא לא מרוויח: הוא הקשר למוח, לחותמת ולכרטיס הסיכון, ובדירוג הוא שורה נפרדת עד 2 נקודות.'
        os.makedirs(os.path.dirname(self.out), exist_ok=True)
        with open(self.out + '.tmp', 'w', encoding='utf-8') as f: json.dump(out, f, ensure_ascii=False, indent=1, default=str)
        os.replace(self.out + '.tmp', self.out)
        return out
