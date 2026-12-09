#!/usr/bin/env python3
"""7.7: the forecast board. Every forecast the bot makes is graded the same way, over the last 30, 90 and 365 days and in each market
state: Brier score (mean squared error of a probability), log loss, the score of the honest naive forecast (the share of rises seen
before the forecast was made: "climatology"), skill = how much better than that (percent, can be negative), and calibration
(forecasts of about 60% should come true about 60% of the time).

New kind of forecast here: swing quality. When a swing of 2% (or 5%) is confirmed (the price has moved that far from its turning point),
what is the chance it carries on to 2.5 times that size before turning back? 2.5x is roughly where a follower that enters at the
confirmation starts to make money after costs. The estimate is the share of earlier legs (same direction, same volatility third)
that did, counted only from legs that had ended before; it is written down when the swing is confirmed and graded when it ends.
Range, touch-level and account-band forecasts come from the existing prediction ledger (predlog) and keep their own checks."""
import json, math, os, threading, time
import numpy as np, pandas as pd

SWQ_X = (.02, .05)
MULT = 2.5
WIN = (30, 90, 365)
STATE_NAMES = ['ירידה חדה', 'ירידה', 'דשדוש', 'עלייה', 'עלייה חזקה']


def brier(p, o): p = np.asarray(p, float); o = np.asarray(o, float); return float(((p - o) ** 2).mean()) if len(p) else None


def logloss(p, o):
    p = np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4); o = np.asarray(o, float); return float(-(o * np.log(p) + (1 - o) * np.log(1 - p)).mean()) if len(p) else None


def calib(p, o, bins=10):
    p = np.asarray(p, float); o = np.asarray(o, float); out = []
    for k in range(bins):
        a, b = k / bins, (k + 1) / bins; m = (p >= a) & ((p < b) if k < bins - 1 else (p <= b))
        if m.sum(): out.append(dict(lo=round(a * 100), hi=round(b * 100), n=int(m.sum()), said=round(float(p[m].mean()) * 100, 1), came=round(float(o[m].mean()) * 100, 1)))
    return out


def climatology(made, due, o, prior=.5):
    """For each forecast: the share of earlier forecasts of the same kind that had resolved before it was made (prior 0.5, weight 2)."""
    made = np.asarray(made, 'datetime64[s]'); due = np.asarray(due, 'datetime64[s]'); o = np.asarray(o, float)
    order = np.argsort(due); ds = due[order]; cs = np.concatenate([[0.], np.cumsum(o[order])]); j = np.searchsorted(ds, made, side='left')
    return (cs[j] + 2 * prior) / (j + 2)


def score(df, p='p', o='outcome'):
    """df: made, due, p, outcome (graded rows). Brier, climatology Brier, skill, log loss, hit, calibration."""
    if not len(df): return None
    cl = climatology(df.made.values, df.due.values, df[o].values); b = brier(df[p], df[o]); bc = brier(cl, df[o])
    return dict(n=int(len(df)), brier=round(b, 4), brier_naive=round(bc, 4), skill_pct=None if not bc else round((1 - b / bc) * 100, 1), logloss=round(logloss(df[p], df[o]), 4),
                hit_pct=round(float(((df[p] > .5) == (df[o] > .5)).mean()) * 100, 1), said_pct=round(float(df[p].mean()) * 100, 1), came_pct=round(float(df[o].mean()) * 100, 1),
                verdict='מוקדם מדי' if len(df) < 30 else ('טוב מהתחזית הנאיבית' if b < bc - 2 * np.std((df[p].values - df[o].values) ** 2) / math.sqrt(len(df)) else 'לא טוב מהתחזית הנאיבית'))


class Forecasts:
    SWQ_X = SWQ_X

    def __init__(self, home, log=None):
        self.home = home; self.dir = f'{home}/state/forecasts'; os.makedirs(self.dir, exist_ok=True); self.log = log or (lambda *a: None); self.lock = threading.Lock()
        self.model = self._j('swq_model.json') or {}; self.cur = {}

    def _j(self, f):
        try: return json.load(open(f'{self.dir}/{f}', encoding='utf-8'))
        except Exception: return None

    # ---- swing quality
    @staticmethod
    def _sig30(tm, c):
        s = pd.Series(c, index=pd.to_datetime(tm * 60, unit='s', utc=True)).resample('1D').last().dropna(); lr = np.log(s).diff()
        return lr.rolling(30).std().shift(1)

    def swq_fit(self, legs_by_x, tm, c):
        """Walk-forward record on history and the table used live. legs: (start_t, start_px, start_conf_t, end_t, end_px, end_conf_t, dir, amp)."""
        sig = self._sig30(tm, c); sd = (sig.index.as_unit('s').asi8 // 86400); out = {}; model = {}
        for X, L in legs_by_x.items():
            if not L: continue
            A = np.array([[x[2], x[5], x[6], x[7]] for x in L], float)          # confirmation of start, confirmation of end, dir, amp
            day = (A[:, 0] // 1440).astype(np.int64); j = np.clip(np.searchsorted(sd, day, side='right') - 1, 0, len(sig) - 1); s_ = sig.values[j]
            y = (A[:, 3] >= MULT * X).astype(float); rows = []; t18 = pd.Timestamp('2018-01-01', tz='UTC').timestamp() / 60; cy = None; fin = np.isfinite(s_)
            for k in range(len(A)):
                if A[k, 0] < t18: continue
                yr = pd.Timestamp(A[k, 0] * 60, unit='s').year
                if yr != cy:                                                   # volatility thirds from legs that ended before the year began
                    cy = yr; ys = pd.Timestamp(f'{yr}-01-01', tz='UTC').timestamp() / 60; qv = s_[(A[:, 1] < ys) & fin]
                    q1, q2 = np.quantile(qv, [1 / 3, 2 / 3]) if len(qv) > 30 else (np.inf, np.inf)
                    bks = np.where(fin, (s_ > q1).astype(int) + (s_ > q2).astype(int), 1)
                past = A[:, 1] < A[k, 0]                                       # legs that had ended before this one was confirmed
                if past.sum() < 50: continue
                same = past & (A[:, 2] == A[k, 2]) & (bks == bks[k]); base = past & (A[:, 2] == A[k, 2])
                p = (y[same].sum() + 1) / (same.sum() + 2); b0 = (y[base].sum() + 1) / (base.sum() + 2)
                rows.append((A[k, 0], A[k, 1], p, b0, y[k], A[k, 2]))
            R = pd.DataFrame(rows, columns=['made', 'due', 'p', 'base', 'outcome', 'dir'])
            if len(R):
                R['made'] = pd.to_datetime(R.made * 60, unit='s'); R['due'] = pd.to_datetime(R.due * 60, unit='s')
                b = brier(R.p, R.outcome); bb = brier(R.base, R.outcome)
                out[f'{X:g}'] = dict(n=int(len(R)), brier=round(b, 4), brier_dir_only=round(bb, 4), skill_vs_dir_only_pct=round((1 - b / bb) * 100, 1), score=score(R), calibration=calib(R.p, R.outcome),
                                     carried_on_pct=round(float(R.outcome.mean()) * 100, 1), since='2018-01-01')
            qv = s_[np.isfinite(s_)]; q1, q2 = np.quantile(qv, [1 / 3, 2 / 3]); tab = {}
            for d in (1, -1):
                for b_ in (0, 1, 2):
                    m = (A[:, 2] == d) & (np.where(np.isfinite(s_), (s_ > q1).astype(int) + (s_ > q2).astype(int), 1) == b_)
                    tab[f'{d}_{b_}'] = [int(y[m].sum()), int(m.sum())]
            model[f'{X:g}'] = dict(q1=float(q1), q2=float(q2), tab=tab, made=time.strftime('%Y-%m-%d', time.gmtime()))
        self.model = model; p = f'{self.dir}/swq_model.json'; json.dump(model, open(p, 'w'), ensure_ascii=False)
        return out

    def swq_predict(self, X, d, sig30):
        m = self.model.get(f'{X:g}')
        if not m: return None
        b_ = 1 if sig30 is None or not np.isfinite(sig30) else int(sig30 > m['q1']) + int(sig30 > m['q2']); k, n = m['tab'].get(f'{d}_{b_}', [0, 0])
        kd = sum(m['tab'][f'{d}_{x}'][0] for x in (0, 1, 2)); nd = sum(m['tab'][f'{d}_{x}'][1] for x in (0, 1, 2))
        return dict(p=round((k + 1) / (n + 2), 4), base=round((kd + 1) / (nd + 2), 4), bucket=b_, n=n)

    def _ledger(self):
        try: return pd.read_csv(f'{self.dir}/swq.csv', dtype={'key': str, 'made': str, 'due': str})
        except Exception: return pd.DataFrame(columns=['key', 'X', 'made', 'due', 'dir', 'p', 'base', 'bucket', 'start_px', 'outcome', 'amp'])

    def _save_ledger(self, d):
        p = f'{self.dir}/swq.csv'; d.to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p)

    def swq_on_confirm(self, X, piv, sig30):
        """piv = [turning point minute, price, type (-1 trough: an up-leg starts), confirmed at]. Writes the forecast before the outcome exists."""
        d = 1 if piv[2] == -1 else -1; pr = self.swq_predict(X, d, sig30)
        if pr is None: return None
        row = dict(key=f'swq{X:g}_{piv[3]}', X=X, made=time.strftime('%Y-%m-%d %H:%M', time.gmtime(piv[3] * 60)), due='', dir=d, p=pr['p'], base=pr['base'], bucket=pr['bucket'], start_px=piv[1], outcome=np.nan, amp=np.nan)
        with self.lock:
            L = self._ledger()
            if row['key'] not in set(L.key.astype(str)): L = pd.concat([L, pd.DataFrame([row])], ignore_index=True); self._save_ledger(L)
        self.cur[f'{X:g}'] = dict(row, target_px=round(piv[1] * (1 + MULT * X) if d == 1 else piv[1] / (1 + MULT * X), 1)); return row

    def swq_resolve(self, X, prev, piv):
        up = prev[2] == -1; amp = (piv[1] / prev[1] - 1) if up else (prev[1] / piv[1] - 1); key = f'swq{X:g}_{prev[3]}'
        with self.lock:
            L = self._ledger(); m = L.key.astype(str) == key; L['outcome'] = pd.to_numeric(L.outcome, errors='coerce'); L['amp'] = pd.to_numeric(L.amp, errors='coerce')
            if m.any() and L.loc[m, 'outcome'].isna().any():
                L.loc[m, 'outcome'] = 1. if amp >= MULT * X else 0.; L.loc[m, 'amp'] = round(amp * 100, 3); L.loc[m, 'due'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(piv[3] * 60)); self._save_ledger(L)

    def swq_current(self, X):
        return self.cur.get(f'{X:g}')

    # ---- the board
    def board(self, states=None, now=None):
        now = pd.Timestamp(now) if now is not None else pd.Timestamp.now(tz='UTC')
        now = now.tz_convert('UTC').tz_localize(None) if now.tzinfo else now
        out = dict(made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), windows=list(WIN), dir=[], swq=[], range=[], mc=[], notes=[])
        try: P = pd.read_csv(f'{self.home}/state/predictions.csv')
        except Exception: P = pd.DataFrame()
        st = None
        if states is not None and len(states):
            st = states.copy(); st.index = pd.DatetimeIndex(st.index).tz_localize(None) if pd.DatetimeIndex(st.index).tz is not None else pd.DatetimeIndex(st.index); st.index = st.index.normalize()
        def by_windows(G, p='p'):
            o = {}
            for w in WIN:
                g = G[G.made >= now - pd.Timedelta(days=w)]; o[str(w)] = score(g, p) if len(g) else None
            o['all'] = score(G, p) if len(G) else None; return o
        def by_state(G, p='p'):
            if st is None or not len(G): return None
            s_ = st.reindex(G.made.dt.normalize()).values; o = []
            for k in range(5):
                g = G[s_ == k]
                if len(g): o.append(dict(state=k, name=STATE_NAMES[k], **score(g, p)))
            return o
        if len(P):
            P['made'] = pd.to_datetime(P.made, errors='coerce', utc=True, format='ISO8601').dt.tz_localize(None); P['due'] = pd.to_datetime(P.due, errors='coerce', utc=True, format='ISO8601').dt.tz_localize(None)
            G = P[(P.kind == 'dir') & P.outcome.notna()].copy()
            for h, g in G.groupby('h'):
                g = g.sort_values('made'); out['dir'].append(dict(h=int(h), windows=by_windows(g), states=by_state(g), calibration=calib(g.p, g.outcome), waiting=int(((P.kind == 'dir') & (P.h == h) & P.outcome.isna()).sum())))
            R = P[(P.kind == 'range') & P.outcome.notna()].copy() if {'rule', 'set', 'side', 'prob'} <= set(P.columns) else P.iloc[:0]
            for (rule, set_), g in (R.groupby(['rule', 'set']) if len(R) else []):
                rows = []
                for w in WIN + (None,):
                    gg = g if w is None else g[g.made >= now - pd.Timedelta(days=w)]
                    if not len(gg): continue
                    lv = [dict(side=s, prob=int(pr), n=int(len(x)), came=round(float(x.outcome.mean()) * 100, 1)) for (s, pr), x in gg.groupby(['side', 'prob'])]
                    rows.append(dict(window='all' if w is None else str(w), windows=int(gg.made.nunique()), gap=round(float(np.mean([abs(x['came'] - x['prob']) for x in lv])), 2), levels=lv))
                out['range'].append(dict(rule=rule, set=set_, by_window=rows))
            M = P[(P.kind == 'mc') & P.outcome.notna()] if 'prob' in P.columns else P.iloc[:0]
            for h, g in M.groupby('h'):
                out['mc'].append(dict(h=int(h), band=float(g.prob.iloc[-1]), by_window={('all' if w is None else str(w)): (lambda gg: None if not len(gg) else dict(n=int(len(gg)), coverage=round(float(gg.outcome.mean()) * 100, 1)))(g if w is None else g[g.made >= now - pd.Timedelta(days=w)]) for w in WIN + (None,)}))
        S = self._ledger()
        if len(S):
            S['made'] = pd.to_datetime(S.made, errors='coerce', format='ISO8601'); S['due'] = pd.to_datetime(S.due, errors='coerce', format='ISO8601'); S['outcome'] = pd.to_numeric(S.outcome, errors='coerce'); g_all = S[S.outcome.notna()]
            for X, g in g_all.groupby('X'):
                g = g.copy(); out['swq'].append(dict(X=float(X), windows=by_windows(g), states=by_state(g), calibration=calib(g.p, g.outcome), waiting=int(((S.X == X) & S.outcome.isna()).sum()),
                                                     vs_dir_only=None if not len(g) else dict(brier=round(brier(g.p, g.outcome), 4), brier_dir_only=round(brier(g.base, g.outcome), 4))))
            for X in SWQ_X:
                if not any(abs(x['X'] - X) < 1e-9 for x in out['swq']): out['swq'].append(dict(X=X, windows=None, waiting=int(((S.X == X) & S.outcome.isna()).sum())))
        try: out['history'] = json.load(open(f'{self.home}/state/predictions_history.json', encoding='utf-8'))
        except Exception: out['history'] = None
        try: out['swq_history'] = (json.load(open(f'{self.home}/state/swings/hist.json', encoding='utf-8')) or {}).get('swq')
        except Exception: out['swq_history'] = None
        out['current_swq'] = {k: v for k, v in self.cur.items()}
        out['notes'] = ['כל תחזית נרשמת לפני שהתוצאה קיימת ונבדקת כשמגיע זמנה.', 'Brier: ממוצע ריבוע הטעות של ההסתברות (0 מושלם, 0.25 = תמיד 50%).',
                        'התחזית הנאיבית: אחוז העליות שנראה לפני שהתחזית נעשתה. מיומנות = כמה Brier טוב ממנה, באחוזים.',
                        'תחזיות יומיות חופפות זו לזו, אז 30 תחזיות של 30 יום הן ראיה של כחודשיים, לא של 30 חודשים.']
        return out
