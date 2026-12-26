"""9.9: forward test F4 (PREREG_b part n, addendum 6), from R52c: a sharp fall of Binance open interest (the 7-day change as a z over 90
days, in the lowest fifth of the last 365 days) came near 10% bottoms in 2023, 2024 and 2025, and the 10 days after earned more than an
ordinary day. Three years only, and no history for 2018-2021, so it is tested forward, not traded.

Every day: the day's state, from the bot's own daily metrics (data/collect/metrics_daily.csv, backfilled from data.binance.vision from
2021-12), is written to data/forward/f4.jsonl before its outcome, with the close. When 10 days have passed the row gets its 10-day return
(0.3% a side). After 30 signal days are graded: pass = their mean above the mean of all recorded days, with t >= 2.4 on the difference.
Passing makes it a candidate rule for paper, not money. Nothing here trades."""
import json, math, os
import numpy as np, pandas as pd

RULE = dict(z_window=90, cut_window=365, quantile=.2, horizon=10, cost=.003, n=30, t=2.4)


def oi_daily(home):
    p = os.path.join(home, 'data', 'collect', 'metrics_daily.csv')
    if not os.path.exists(p): return None
    try:
        d = pd.read_csv(p, usecols=['t', 'oi']).dropna()
        s = pd.Series(d.oi.astype(float).values, index=pd.DatetimeIndex(pd.to_datetime(d.t.astype('int64'), unit='ms', utc=True)).floor('D'))      # 9.9.8: .floor on a Series raised and was swallowed: F4 never recorded a row
        return s[~s.index.duplicated(keep='last')].sort_index()
    except Exception: return None


def state(oi):
    """The signal for the day after the last OI day: z of the 7-day change, its cut (the lowest fifth of the last 365 days), in or out."""
    if oi is None or len(oi) < 200: return None
    ch = oi.pct_change(7); z = (ch - ch.rolling(RULE['z_window'], min_periods=60).mean()) / ch.rolling(RULE['z_window'], min_periods=60).std()
    cut = z.rolling(RULE['cut_window'], min_periods=180).quantile(RULE['quantile'])
    if not np.isfinite(z.iloc[-1]) or not np.isfinite(cut.iloc[-1]): return None
    return dict(oi_day=str(oi.index[-1].date()), z=round(float(z.iloc[-1]), 3), cut=round(float(cut.iloc[-1]), 3), signal=bool(z.iloc[-1] <= cut.iloc[-1]), oi_7d_pct=round(float(ch.iloc[-1] * 100), 2))


class F4:
    def __init__(self, home):
        self.home = home; self.dir = os.path.join(home, 'data', 'forward'); os.makedirs(self.dir, exist_ok=True); self.path = os.path.join(self.dir, 'f4.jsonl')

    def rows(self):
        out = []
        if os.path.exists(self.path):
            for ln in open(self.path, encoding='utf-8'):
                try: out.append(json.loads(ln))
                except Exception: pass
        return out

    def _write(self, rows):
        tmp = self.path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(tmp, self.path)

    def record(self, day, close, st):
        """One row a day, written before its outcome (the 10 days after it)."""
        if st is None or close is None: return False
        rows = self.rows()
        if any(r.get('day') == day for r in rows): return False
        rows.append(dict(day=day, close=round(float(close), 2), **st)); self._write(rows); return True

    def grade(self, closes):
        """Fill the 10-day return of every row whose 10 days have passed. closes: daily closes indexed by day."""
        rows = self.rows(); ch = False
        if closes is None or not len(closes): return rows
        ix = {str(t.date()): i for i, t in enumerate(closes.index)}; v = closes.values
        for r in rows:
            if r.get('fwd10_pct') is not None or r['day'] not in ix: continue
            i = ix[r['day']]; j = i + RULE['horizon']
            if j < len(v):
                r['fwd10_pct'] = round((float(v[j]) / float(v[i]) * (1 - RULE['cost']) / (1 + RULE['cost']) - 1) * 100, 3); ch = True
        if ch: self._write(rows)
        return rows

    def verdict(self, rows=None):
        rows = rows if rows is not None else self.rows(); g = [r for r in rows if r.get('fwd10_pct') is not None]; s = [r['fwd10_pct'] for r in g if r.get('signal')]
        out = dict(recorded=len(rows), graded=len(g), signal_days=sum(1 for r in rows if r.get('signal')), signal_graded=len(s))
        if len(s) < RULE['n']: out.update(state='אוסף', verdict=f"אוסף: {len(s)} מתוך {RULE['n']} ימי אות שנבדקו"); return out
        allm = float(np.mean([r['fwd10_pct'] for r in g])); m = float(np.mean(s)); sd = float(np.std(s, ddof=1)) or 1e-9; t = (m - allm) / (sd / math.sqrt(len(s)))
        out.update(state='נבדק', mean_signal_pct=round(m, 3), mean_all_pct=round(allm, 3), t=round(t, 2), verdict='עבר: מועמד לנייר' if (m > allm and t >= RULE['t']) else 'לא עבר')
        return out

    def view(self, closes=None, oi=None):
        rows = self.grade(closes) if closes is not None else self.rows()
        return dict(ok=True, now=state(oi) if oi is not None else None, verdict=self.verdict(rows), rows=rows[-30:][::-1], rule=RULE,
                    research='R52c: ירידה חדה בפוזיציות הפתוחות ב-7 ימים הופיעה ליד שפלים של 10% פי 2.31, 2.62 ו-1.87 ב-2023 עד 2025, ו-10 הימים אחרי הרוויחו 1.52% מול 0.74%. אבל הכלל החי (עם האיחור של הנתונים) על 2024-2026 נתן ‎-0.08% מול ‎+0.20% (דיווח בלבד). לכן מבחן קדימה, וציפייה נמוכה.')
