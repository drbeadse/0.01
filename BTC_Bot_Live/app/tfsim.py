"""9.9.1: the all-timeframes engine run every day (board rec 41): the research engine of R38/R39 (research_9.2 r9p) rebuilt for the product.
Nine time frames (1 minute to 1 year), in two modes (bound = the last completed calendar candle; free = a window of the same length
that ends the minute before, from any start minute), and seven methods, on the last 365 days of one-minute bars, at the real costs
(0.25% a side, 0.05% more on market orders, a short's borrow 0.03% a day, on paper). With the seconds recordings, once there are 7 days
of them, a tenth frame of 10 seconds runs the same way on the second bars.

Every resting order is walked along the full path, the jump from a close to the next open included (rec 33), and `pathwin.gap_check`
checks it independently: a run where a crossed level was not filled is marked as rejected. Nothing here places an order; the research
verdicts (R38, R39: from 1 minute to 4 hours every method lost most or all of the money) stay beside each row.
"""
import glob, json, os, time
import numpy as np, pandas as pd
from numba import njit
import pathwin as PW

TF = [('1m', 1), ('5m', 5), ('15m', 15), ('1h', 60), ('4h', 240), ('1d', 1440), ('1w', 10080), ('1mo', 43200), ('1y', 525600)]
NAME = {'10s': '10 שניות', '1m': 'דקה', '5m': '5 דקות', '15m': '15 דקות', '1h': 'שעה', '4h': '4 שעות', '1d': 'יום', '1w': 'שבוע', '1mo': 'חודש', '1y': 'שנה'}
MED = {'1m': .00047, '5m': .00121, '15m': .00202, '1h': .004, '4h': .00815, '1d': .01564, '1w': .05918, '1mo': .15017, '1y': 1.39159}   # R39 band x1 (before 2018)
METHODS = {'mom': 'מומנטום', 'mom_ls': 'מומנטום, שני כיוונים', 'brk': 'פריצה', 'brk_ls': 'פריצה, שני כיוונים', 'lh': 'קנייה נמוך, מכירה גבוה',
           'lh_ls': 'קנייה-מכירה, שני כיוונים', 'aligned': 'מיושר לטווח ארוך'}
FEE, SLIP, BORROW = .0025, .0005, .0003

def candle_id(ix, tf):
    if tf in ('1m',): return np.arange(len(ix), dtype=np.int64)
    E = pd.Timestamp('1970-01-01', tz='UTC')                              # minutes since 1970, whatever the index's time unit (pandas 3 may use us)
    if tf in ('5m', '15m', '1h', '4h', '1d'): return np.asarray((ix.floor({'5m': '5min', '15m': '15min', '1h': '1h', '4h': '4h', '1d': '1D'}[tf]) - E) // pd.Timedelta(minutes=1), dtype=np.int64)
    if tf == '1w': d = ix.normalize() - pd.to_timedelta(ix.dayofweek, unit='D'); return np.asarray((d - E) // pd.Timedelta(days=1), dtype=np.int64)
    if tf == '1mo': return (ix.year * 12 + ix.month).values.astype(np.int64)
    return ix.year.values.astype(np.int64)

def levels(o, h, l, c, ix, tf, n, mode):
    """Per minute: the frame's high, low and return known at the minute's open, and whether a new bound candle starts (market signals act then)."""
    N = len(c)
    if mode == 'free':
        H = pd.Series(h).rolling(n, min_periods=n).max().shift(1).values; L = pd.Series(l).rolling(n, min_periods=n).min().shift(1).values
        R = (pd.Series(c).shift(1) / pd.Series(c).shift(1 + n) - 1).values; new = np.ones(N, bool); return H, L, R, new
    cid = candle_id(ix, tf); df = pd.DataFrame(dict(cid=cid, o=o, h=h, l=l, c=c)); g = df.groupby('cid', sort=True).agg(o=('o', 'first'), h=('h', 'max'), l=('l', 'min'), c=('c', 'last'))
    prev = g.shift(1); m = prev.reindex(cid); H, L = m.h.values, m.l.values; R = (m.c / m.o - 1).values
    new = np.concatenate([[True], cid[1:] != cid[:-1]]); return H, L, R, new

@njit(cache=False)
def sim(o, h, l, c, H, L, R, new, band, method, ls, R24, fee, slip, borrow_min):
    """method 0 momentum, 1 breakout, 2 buy low / sell high, 3 aligned (2 with the long frame's momentum > 0). ls: a short of half the
    account (on paper). Returns the value path and, for the gap check, the long-side resting level per minute and whether it filled."""
    N = len(c); cash = 1000.; q = 0.; p = 0.; vals = np.empty(N); lev = np.full(N, np.nan); sd = np.zeros(N); kd = np.zeros(N); fl = np.zeros(N, np.bool_); trades = 0
    for i in range(N):
        pc = c[i - 1] if i > 0 else o[i]; top = max(pc, h[i]); bot = min(pc, l[i]); tgt = p; px = 0.; mkt = False
        if q < 0: cash -= -q * c[i] * borrow_min
        if method == 0:
            if new[i] and R[i] == R[i]:
                if R[i] > band: tgt = 1.
                elif R[i] < -band: tgt = -.5 if ls else 0.
            if tgt != p: px = o[i]; mkt = True
        elif method == 1:
            if H[i] == H[i] and L[i] == L[i]:
                if p <= 0.:
                    lev[i] = H[i]; sd[i] = 1; kd[i] = 1
                    if top >= H[i]: tgt = 1.; px = max(H[i], o[i]); mkt = True; fl[i] = True
                if tgt == p and p >= 0. and (ls or p > 0.) and bot <= L[i]:
                    tgt = -.5 if ls else 0.; px = min(L[i], o[i]); mkt = True
        else:
            ok = True
            if method == 3: ok = R24[i] == R24[i] and R24[i] > 0.
            if H[i] == H[i] and L[i] == L[i] and H[i] > L[i]:
                if p <= 0. and ok:
                    lev[i] = L[i]; sd[i] = 1; kd[i] = 2
                    if bot <= L[i] * (1 - slip): tgt = 1.; px = min(L[i], o[i]); fl[i] = True
                if tgt == p and p > 0. and top >= H[i] * (1 + slip): tgt = 0.; px = max(H[i], o[i])
                elif tgt == p and ls and p == 0. and top >= H[i] * (1 + slip): tgt = -.5; px = max(H[i], o[i])
                elif tgt == p and p < 0. and bot <= L[i] * (1 - slip): tgt = 0.; px = min(L[i], o[i])
        if tgt != p:
            e = cash + q * px; fp = px * (1 + slip) if (mkt and tgt > p) else (px * (1 - slip) if mkt else px)
            nq = tgt * e / fp; d = nq - q; cash -= d * fp + abs(d) * fp * fee; q = nq; p = tgt; trades += 1
        vals[i] = cash + q * c[i]
        if vals[i] <= 0.:
            for j in range(i, N): vals[j] = 0.
            return vals, lev, sd, kd, fl, trades
    return vals, lev, sd, kd, fl, trades

def _dd(v): v = np.asarray(v, float); v = np.maximum(v, 1e-9); return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1)

def run(m, days=365, frames=TF, extra=None):
    """m: one-minute bars with a UTC index (at least `days` plus a year of history for the year frame's free window)."""
    t0 = time.time(); m = m[['open', 'high', 'low', 'close']].dropna(); end = m.index[-1]; start = end - pd.Timedelta(days=days)
    o, h, l, c = (m[k].values.astype(float) for k in ('open', 'high', 'low', 'close')); ix = m.index; s0 = int(ix.searchsorted(start)); rows = []; rejected = 0
    hold = c[-1] / c[s0]; basket = .5 + .5 * hold
    for tf, n in list(frames) + list(extra or []):
        band = MED.get(tf, .001)
        for mode in ('bound', 'free'):
            if tf == '1m' and mode == 'free': continue                          # the same as bound for one minute
            H, L, R, new = levels(o, h, l, c, ix, tf, n, mode)
            R24 = (pd.Series(c).shift(1) / pd.Series(c).shift(1 + 24 * n) - 1).values
            for key, (meth, ls) in dict(mom=(0, False), mom_ls=(0, True), brk=(1, False), brk_ls=(1, True), lh=(2, False), lh_ls=(2, True), aligned=(3, False)).items():
                if key == 'aligned' and 24 * n > 2 * 525600: continue
                _rcheck()                                        # V0.11 F3 fix round (FB-13): one simulation at a time, never beside the money step
                v, lev, sd, kd, fl, tr = sim(o[s0:], h[s0:], l[s0:], c[s0:], H[s0:], L[s0:], R[s0:], new[s0:], band, meth, ls, R24[s0:], FEE, SLIP, BORROW / 1440)
                gap = None
                if meth in (1, 2, 3) and not ls:
                    kind = np.where(kd == 1, 'stop', np.where(kd == 2, 'limit', ''))
                    gap = PW.gap_check(lev, sd, kind, fl, o[s0:], h[s0:], l[s0:], c[s0:], slip_through=SLIP if meth != 1 else 0.)
                    rejected += int(gap > 0)
                fv = float(v[-1]); rows.append(dict(tf=tf, name=NAME.get(tf, tf), mode=mode, method=key, method_he=METHODS[key], final=round(fv, 1), dd=_dd(v[v > 0]) if (v > 0).any() else -100.,
                                                     trades_per_year=round(tr / days * 365, 1), btc_end=round(fv / c[-1], 6), vs_hold=round(fv / (1000 * hold) - 1, 4) * 100 if hold else None,
                                                     above_basket=bool(fv > 1000 * basket), outside_grid=gap, rejected=bool(gap) if gap is not None else False))
    return dict(ok=True, start=str(ix[s0])[:16], end=str(end)[:16], days=days, hold_final=round(1000 * hold, 1), basket_final=round(1000 * basket, 1),
                hold_btc=round(1000 / c[s0], 6), rows=rows, rejected=rejected, seconds_frame=bool(extra), took_s=round(time.time() - t0, 1),
                note='נייר בלבד, על 365 הימים האחרונים. ההחלטה נקבעת לפני הדקה, והביצוע הולך על כל המסלול כולל הקפיצה בין דקות. הבדיקה העצמאית "דקות מחוץ לרשת" חייבת לצאת 0.')

def seconds_bars(rec_dir, need_days=7):
    """The seconds recordings as one-second bars, once they cover `need_days` days (else None)."""
    fs = sorted(glob.glob(os.path.join(rec_dir or '', 'bitstamp', '*_trades1s.csv.gz')))
    if not fs: return None
    try: s = pd.concat([pd.read_csv(f, usecols=['t', 'h', 'l', 'c']) for f in fs]).dropna().sort_values('t').drop_duplicates('t')
    except Exception: return None
    if not len(s) or (s.t.iloc[-1] - s.t.iloc[0]) < need_days * 86400: return None
    b = pd.DataFrame(dict(open=s.c.shift(1).fillna(s.c).values, high=s.h.values, low=s.l.values, close=s.c.values), index=pd.to_datetime(s.t.values, unit='s', utc=True))
    return b

def run_seconds(b, window=10):
    """The 10-second frame on one-second bars: the band is the median 10-second move of the recordings' first day (no older data exists)."""
    if b is None or len(b) < 86400: return None
    c = b.close.values; first = c[:86400]; band = float(np.median(np.abs(first[window:] / first[:-window] - 1)))
    MED['10s'] = band; o, h, l = b.open.values, b.high.values, b.low.values; rows = []; rejected = 0
    for mode in ('free',):
        H = pd.Series(h).rolling(window).max().shift(1).values; L = pd.Series(l).rolling(window).min().shift(1).values; R = (pd.Series(c).shift(1) / pd.Series(c).shift(1 + window) - 1).values
        new = np.ones(len(c), bool); R24 = (pd.Series(c).shift(1) / pd.Series(c).shift(1 + 24 * window) - 1).values
        for key, (meth, ls) in dict(mom=(0, False), brk=(1, False), lh=(2, False)).items():
            v, lev, sd, kd, fl, tr = sim(o, h, l, c, H, L, R, new, band, meth, ls, R24, FEE, SLIP, BORROW / 86400)
            gap = None
            if meth in (1, 2):
                kind = np.where(kd == 1, 'stop', np.where(kd == 2, 'limit', '')); gap = PW.gap_check(lev, sd, kind, fl, o, h, l, c, slip_through=SLIP if meth != 1 else 0.); rejected += int(gap > 0)
            span_d = (b.index[-1] - b.index[0]).total_seconds() / 86400
            rows.append(dict(tf='10s', name=NAME['10s'], mode=mode, method=key, method_he=METHODS[key], final=round(float(v[-1]), 1), dd=_dd(v[v > 0]) if (v > 0).any() else -100.,
                             trades_per_year=round(tr / span_d * 365, 1), outside_grid=gap, rejected=bool(gap) if gap is not None else False))
    return dict(rows=rows, band=band, rejected=rejected, start=str(b.index[0])[:16], end=str(b.index[-1])[:16])

class TFSim:
    def __init__(self, home):
        self.dir = os.path.join(home, 'data', 'tfsim'); os.makedirs(self.dir, exist_ok=True); self.path = os.path.join(self.dir, 'latest.json')

    def step(self, m, rec_dir=None, today=None):
        """Once a day (a background job): the whole table again, and the seconds frame when the recordings cover 7 days."""
        today = today or time.strftime('%Y-%m-%d', time.gmtime()); cur = self.read()
        if cur.get('day') == today: return None
        out = run(m); sb = seconds_bars(rec_dir); sec = run_seconds(sb) if sb is not None else None
        out['seconds'] = sec or dict(ok=False, why='טווח השניות נוסף כשיש 7 ימים של הקלטות שניות')
        out['day'] = today; tmp = self.path + '.tmp'; json.dump(out, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False); os.replace(tmp, self.path); return out

    def read(self):
        try: return json.load(open(self.path, encoding='utf-8'))
        except Exception: return {}

    def view(self):
        v = self.read()
        if not v: return dict(ok=False, why='הטבלה נבנית פעם ביום ברקע, אחרי שיש מספיק נרות דקה (שנתיים)')
        best = sorted([r for r in v['rows'] if not r.get('rejected')], key=lambda r: -r['final'])[:5]
        v['best'] = best; v['research'] = 'R38 ו-R39: מדקה עד 4 שעות כל השיטות הפסידו את רוב הכסף בעמלה 0.25%. רק שבוע, חודש ושנה שרדו, ואף אחד לא הגיע ל-V7.'
        return v


def _rcheck():
    """V0.11 F3 fix round (FB-13): between two units of this research work, wait while the engine's money step runs, and while the executors
    apply its plans (health.research_checkpoint: only in a research job's thread; elsewhere, and outside the engine, it returns at once)."""
    try:
        import health as _H
        _H.research_checkpoint()
    except Exception: pass
