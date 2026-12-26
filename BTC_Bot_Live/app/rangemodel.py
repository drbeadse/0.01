"""9.9 (board rec 5, test R53 passed): one model for every short horizon. For the next 1 and 4 hours: the volatility now (EWMA of hourly
moves, lambda 0.94) times the quantiles of the last 365 days' standardized moves. On history (research_9.9/r99d.json) the 10-90% band
held 80.0% / 80.2% (1 hour) and 79.7% / 80.0% (4 hours) of outcomes in 2018-2021 / from 2022, and the 25-75% band 50.1% to 50.4%.
It is a range, never a direction. Every band shown is written down once (data/ranges/log.jsonl) and graded when its hour has passed,
so the page shows the live coverage beside the research's. Nothing here trades.

9.9.3 (audit R6, v3 Q10, v2 stage 4.1; research_safety.forecasts, display and shadow only: no order reads any of it):
  at_horizon  each recorded band keeps the minute of its price ('at'); the live grade compares it with the close h hours after that
              minute (close_at from the minute candles). 9.9.2 graded the close of the hourly bin h bins after the label, about h
              hours and 55 minutes after the band was made: 62.6% coverage reported for bands that held 76.6% (evidence/rmt.py);
  tercile     an additional band: the same R53 recipe with the 365-day pool restricted to hours whose own volatility tercile (the
              EWMA sigma's percentile in its previous 365 days) equals the current one. Feasibility (audit E4 e4d): every tercile
              inside 78.5-81.5% at 1 and 4 hours in both periods (R53 itself: 77.7-82.6, 75.7-84.8 at 4h), interval score not
              worse; the clustering of misses is not solved (P(miss after miss) 24-29%). Recorded in data/ranges/log_t.jsonl and
              graded live beside R53; R53 stays the band that is shown first."""
import bisect, json, math, os, time
import numpy as np, pandas as pd

SAFE = dict(at_horizon=True, tercile=True)
RESEARCH_T = {'1h': dict(terciles_2018=(79.6, 80.03, 79.39), terciles_2022=(80.56, 79.84, 79.89), r53_2018=(77.76, 80.56, 82.11), r53_2022=(77.68, 80.7, 82.97)),
              '4h': dict(terciles_2018=(81.02, 80.38, 78.91), terciles_2022=(80.19, 79.71, 79.58), r53_2018=(76.39, 80.08, 83.32), r53_2022=(75.68, 80.98, 84.8))}

HORIZONS = (1, 4); LAM = .94; QS = (.1, .25, .75, .9)
RESEARCH = {'1h': dict(band80=(80.02, 80.15), band50=(50.13, 50.36)), '4h': dict(band80=(79.74, 79.98), band50=(50.13, 50.19))}


def hourly(m):
    ix = m.index if m.index.tz is not None else m.index.tz_localize('UTC')
    return pd.Series(m.close.values, index=ix).resample('1h').last().dropna()


def ewma_sigma(r, lam=LAM):
    s2 = float(np.var(r[:min(500, len(r))])) if len(r) else 0.; out = np.empty(len(r))
    for i, x in enumerate(r): s2 = lam * s2 + (1 - lam) * x * x; out[i] = math.sqrt(s2)
    return out


def bands(hc, now_px=None):
    """hc: hourly closes (at least ~400 days). Returns {h: dict(q10, q25, q75, q90 prices, sigma_pct)} for the hour after the last close."""
    if hc is None or len(hc) < 24 * 400: return None
    hc = hc.iloc[-24 * 800:]
    r = np.log(hc).diff().fillna(0.).values; sg = ewma_sigma(r); px = float(now_px or hc.iloc[-1]); out = {}
    for h in HORIZONS:
        fut = pd.Series(r)[::-1].rolling(h).sum()[::-1].shift(-1).values; z = fut / (sg * math.sqrt(h))
        past = z[-24 * 365 - h - 1:-h - 1]; past = past[np.isfinite(past)]
        if len(past) < 2000: continue
        q = np.quantile(past, QS); s = sg[-1] * math.sqrt(h)
        out[h] = dict(zip(('q10', 'q25', 'q75', 'q90'), [round(px * math.exp(v * s), 2) for v in q]), sigma_pct=round(s * 100, 3), px=round(px, 2))
    return out


def vol_terciles(sg, start, yr=24 * 365, min_n=2400):
    """9.9.3: for every hour i >= start, the tercile (0 low, 1 mid, 2 high) of sg[i] among the previous yr-1 values (-1 with fewer than
    min_n). A sorted sliding window, so the cost is one insert and one removal an hour."""
    n = len(sg); out = np.full(n, -1, int); start = max(1, int(start))
    w = sorted(sg[max(0, start - yr + 1):start].tolist())
    for i in range(start, n):
        if len(w) >= min_n: out[i] = min(2, int(bisect.bisect_left(w, sg[i]) / len(w) * 3))
        bisect.insort(w, sg[i]); j = i - yr + 1
        if j >= 0:
            k = bisect.bisect_left(w, sg[j])
            if k < len(w) and w[k] == sg[j]: del w[k]
    return out


def bands_tercile(hc, now_px=None, min_pool=500):
    """9.9.3 (Q10): R53 with quantiles from the hours of the same volatility tercile as now (audit E4 e4d, variant T)."""
    if hc is None or len(hc) < 24 * 400: return None
    hc = hc.iloc[-24 * 800:]
    r = np.log(hc).diff().fillna(0.).values; sg = ewma_sigma(r); n = len(r); yr = 24 * 365; px = float(now_px or hc.iloc[-1]); out = {}
    terc = vol_terciles(sg, max(1, n - yr - max(HORIZONS) - 3)); c = int(terc[-1])
    if c < 0: return None
    for h in HORIZONS:
        fut = pd.Series(r)[::-1].rolling(h).sum()[::-1].shift(-1).values; z = fut / (sg * math.sqrt(h))
        a, b = n - 1 - h - 1 - yr, n - 1 - h - 1; zz = z[max(0, a):b]; tt = terc[max(0, a):b]
        pool = zz[(tt == c) & np.isfinite(zz)]
        if len(pool) < min_pool: continue
        q = np.quantile(pool, QS); s_ = sg[-1] * math.sqrt(h)
        out[h] = dict(zip(('q10', 'q25', 'q75', 'q90'), [round(px * math.exp(v * s_), 2) for v in q]), sigma_pct=round(s_ * 100, 3), px=round(px, 2), tercile=c, pool=int(len(pool)))
    return out or None


def down_surprise(hc, h=4, q=.05):
    """9.9.3 (D1 hook): is the last h-hour move below the q quantile (5%) of R53's standardized h-hour moves? The same model as bands():
    the move from the close h hours back to the last value of hc, over the EWMA volatility known at its start, against the quantile of
    the last 365 days' moves. Returns None without ~400 days of hourly closes."""
    if hc is None or len(hc) < 24 * 400: return None
    hc = hc.iloc[-24 * 800:]
    r = np.log(hc).diff().fillna(0.).values; sg = ewma_sigma(r)
    fut = pd.Series(r)[::-1].rolling(h).sum()[::-1].shift(-1).values; z = fut / (sg * math.sqrt(h))
    past = z[-24 * 365 - h - 1:-h - 1]; past = past[np.isfinite(past)]
    if len(past) < 2000: return None
    thr = float(np.quantile(past, q)); s0 = float(sg[-1 - h]) * math.sqrt(h)
    mv = float(np.log(hc.iloc[-1] / hc.iloc[-1 - h])); zl = mv / s0 if s0 > 0 else 0.
    return dict(down=bool(zl < thr), z=round(zl, 3), thr=round(thr, 3), ret_pct=round((math.exp(mv) - 1) * 100, 3),
                level_px=round(float(hc.iloc[-1 - h]) * math.exp(thr * s0), 2), start=str(hc.index[-1 - h]), q=q, h=h)


class Ranges:
    def __init__(self, home, clock=time.time):
        self.dir = os.path.join(home, 'data', 'ranges'); os.makedirs(self.dir, exist_ok=True); self.log = os.path.join(self.dir, 'log.jsonl'); self.clock = clock; self.last = None
        self.log_t = os.path.join(self.dir, 'log_t.jsonl'); self.last_t = None

    def rows(self, which=None):
        out = []; p = self.log_t if which == 't' else self.log
        if os.path.exists(p):
            for ln in open(p, encoding='utf-8'):
                try: out.append(json.loads(ln))
                except Exception: pass
        return out

    def record(self, hc, at=None):
        """Once per new hourly close: the bands for the next 1 and 4 hours, written before the outcome exists.
        9.9.3: at = the minute of the last price in hc (kept as 'at', so the grade is h hours after it); also the tercile band."""
        if hc is None or not len(hc): return None
        t = str(hc.index[-1])
        if self.last == t: return None
        b = bands(hc)
        if not b: return None
        rows = self.rows()
        if rows and rows[-1].get('t') == t: self.last = t; return None
        ex = dict(at=str(pd.Timestamp(at))[:16]) if (at is not None and SAFE.get('at_horizon')) else {}
        with open(self.log, 'a', encoding='utf-8') as f:
            for h, v in b.items(): f.write(json.dumps(dict(t=t, h=h, **v, **ex)) + '\n')
        self.last = t
        if SAFE.get('tercile') and self.last_t != t:
            try:
                bt = bands_tercile(hc)
                if bt:
                    with open(self.log_t, 'a', encoding='utf-8') as f:
                        for h, v in bt.items(): f.write(json.dumps(dict(t=t, h=h, model='R53t', **v, **ex)) + '\n')
                self.last_t = t
            except Exception: pass
        return b

    def grade(self, hc, close_at=None, which=None):
        """Coverage of the recorded bands whose hours have passed: all, and the last 30 days.
        9.9.3 (R6): with close_at (a minute close lookup) a row with 'at' is graded at at + h hours, the horizon of the band."""
        rows = self.rows(which); res = {}
        if not rows or hc is None or not len(hc): return res
        s = hc.copy(); s.index = s.index.astype(str); lut = dict(zip(s.index, s.values)); ix = list(s.index); pos = {t: i for i, t in enumerate(ix)}
        for h in HORIZONS:
            g = []
            for r in rows:
                if r['h'] != h: continue
                if close_at is not None and r.get('at') and SAFE.get('at_horizon'):
                    te = pd.Timestamp(r['at'], tz='UTC') + pd.Timedelta(hours=h)
                    if te > pd.Timestamp(ix[-1], tz='UTC') + pd.Timedelta(hours=1): continue
                    y = close_at(te)
                    if y is None: continue
                    g.append((r['t'], r['q10'] <= y <= r['q90'], r['q25'] <= y <= r['q75'])); continue
                if r['t'] not in pos: continue
                j = pos[r['t']] + h
                if j >= len(ix): continue
                y = lut[ix[j]]; g.append((r['t'], r['q10'] <= y <= r['q90'], r['q25'] <= y <= r['q75']))
            if not g: res[f'{h}h'] = dict(n=0); continue
            cut = pd.Timestamp(ix[-1]) - pd.Timedelta(days=30); last30 = [x for x in g if pd.Timestamp(x[0]) >= cut]
            f = lambda xs, k: round(sum(1 for x in xs if x[k]) / len(xs) * 100, 1) if xs else None
            res[f'{h}h'] = dict(n=len(g), band80_pct=f(g, 1), band50_pct=f(g, 2), n30=len(last30), band80_30d=f(last30, 1), band50_30d=f(last30, 2))
        return res

    def view(self, hc, close_at=None):
        b = bands(hc) if hc is not None else None
        o = dict(ok=bool(b), now={f'{h}h': v for h, v in (b or {}).items()}, live=self.grade(hc, close_at), research=RESEARCH, test='R53',
                 note='טווח, לא כיוון: 80% מהמקרים בתוך פס 10-90 ו-50% בתוך פס 25-75, במחקר ובחי')
        if SAFE.get('tercile'):
            try: bt = bands_tercile(hc) if hc is not None else None
            except Exception: bt = None
            o.update(now_t={f'{h}h': v for h, v in (bt or {}).items()}, live_t=self.grade(hc, close_at, which='t'), research_t=RESEARCH_T,
                     note_t='פס נוסף, בצל: אותו מתכון עם קוונטילים מהשעות שבאותו שליש תנודתיות כמו עכשיו. בבדיקת ההיתכנות כל שליש בין 78.5% ל-81.5%; ההתקבצות של הפספוסים לא נפתרה.')
        return o
