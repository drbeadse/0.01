"""9.9.1: one model for every horizon (board rec 5), the path table (the map's "which comes first, the target or the stop") and the models
weighed by their live score (the map's "many models: a weight for each by its live score").

R62 (research_9.9/PREREG_b.md part n, addendum 7; r99h.py) tested the simplest single model: one volatility from one-minute returns
(EWMA, half-life one day), scaled by the square root of the horizon, with two calibrated numbers per horizon from 2016-12 to 2017.
It did NOT pass: only 1 minute kept the 80% coverage in both periods; from hours up the band is too narrow (1 day 2022+: 69.5%), and the
path table missed by up to 18.5 points. So nothing here decides anything: the product keeps R53 (1 and 4 hours, passed) and the future
map (days to a month), shows R62 beside them, and records every model's band before its outcome, grades it after, and weighs the models
by their live interval score (lower is better). The weights change what is shown, never an order.

9.9.3 (audit v3 Q9/E4 b, v2 N11 / stage 4.2, R6; research_safety.forecasts, display and shadow only):
  rolling      R62 recalibrated on a rolling window: the two quantiles of each horizon from the last 365 days of matured z (the
               outcome h minutes later over sigma x sqrt(h)), refreshed daily (rolling_q). The fixed 2016-12..2017 calibration is why R62
               failed; rolling brought 1 hour to 1 day back to about 79.7-79.8% with a lower interval score (E4 e4b). Recorded and
               graded as its own model, 'R62r';
  nested       the shown (combined) bands are reconciled across horizons: a longer horizon's band contains every shorter one's
               (the 10% quantile does not rise and the 90% quantile does not fall as the horizon grows), 0 violations by construction;
  at           R53's own rows are graded from the minute of their price ('at'), the same horizon as the band (R6);
  conditional  every graded model gets the miss clustering (P(miss after miss), Christoffersen's independence test) and an overlap-
               aware standard error of its coverage (predlog.cond_coverage / se_overlap).
"""
import json, math, os, time
import numpy as np, pandas as pd

SAFE = dict(rolling=True, nested=True, at=True, conditional=True)

Q = {1: (-1.0966, 1.104), 5: (-0.8902, 0.9064), 15: (-0.821, 0.8504), 60: (-0.7724, 0.8511), 240: (-0.7398, 0.8822),
     1440: (-0.769, 1.0523), 10080: (-0.595, 1.3983), 43200: (-0.3711, 2.0345)}                           # r99h.json, calibration year only
R62_COVERAGE = {1: (81.34, 82.96), 5: (79.85, 76.45), 15: (79.39, 74.15), 60: (79.36, 73.59), 240: (77.31, 72.14),
                1440: (74.79, 69.52), 10080: (69.49, 67.09), 43200: (63.04, 63.68)}                       # 2018-2021, 2022+
PATH = {60: {'0.5/1': ([37.21, 14.37, 48.42], [43.59, 17.39, 39.02]), '1/1': ([12.87, 15.61, 71.52], [18.77, 19.77, 61.46]),
             '1/0.5': ([11.78, 39.33, 48.89], [16.42, 44.63, 38.95]), '1/2': ([13.19, 3.54, 83.28], [19.51, 5.38, 75.11]),
             '2/1': ([1.99, 15.92, 82.09], [4.77, 20.45, 74.78])},
        240: {'0.5/1': ([40.13, 14.7, 45.17], [46.19, 19.32, 34.48]), '1/1': ([13.88, 16.11, 70.01], [20.74, 22.26, 57.0]),
              '1/0.5': ([12.9, 39.14, 47.96], [17.96, 47.29, 34.76]), '1/2': ([14.18, 3.98, 81.85], [21.67, 6.36, 71.97]),
              '2/1': ([1.92, 16.35, 81.73], [5.53, 23.24, 71.23])},
        1440: {'0.5/1': ([46.96, 14.88, 38.17], [51.89, 23.02, 25.08]), '1/1': ([18.06, 16.17, 65.77], [24.82, 27.23, 47.94]),
               '1/0.5': ([17.53, 37.38, 45.09], [20.86, 52.59, 26.56]), '1/2': ([18.24, 3.71, 78.05], [25.62, 7.77, 66.6]),
               '2/1': ([3.61, 16.65, 79.74], [7.48, 28.26, 64.27])}}                                       # (calibration year, 2022+): up first, down first, neither
NAME = {1: 'דקה', 5: '5 דקות', 15: '15 דקות', 60: 'שעה', 240: '4 שעות', 1440: 'יום', 10080: 'שבוע', 43200: 'חודש'}
LIVE_H = (5, 15, 60, 240, 1440, 10080, 43200)                      # recorded live (the loop runs every few minutes; 1 minute is shown, not recorded)
MODELS = {'R62': 'מודל אחד לכל האופקים (R62, לא עבר)', 'R53': 'טווח השעה וה-4 שעות (R53, עבר)', 'future': 'מפת העתיד (פס 10-90 משוער מ-5/25)',
          'R62r': 'R62 עם כיול מתגלגל של 365 ימים (צל)', 'R53t': 'R53 לפי שליש תנודתיות (צל)'}
ALPHA = .2                                                          # the 10-90 band: interval score with alpha 0.2
RESULT = dict(test='R62', passed=False, part_a=False, part_b=False,
              text='לא עבר. פס 10-90 מכסה 80% רק בדקה, בשתי התקופות. משעה ומעלה הפס צר מדי (יום מ-2022: 69.5%), וטבלת המסלול טעתה עד 18.5 נקודות. לכן הטווחים המוצגים הם של R53 ושל מפת העתיד, ו-R62 מוצג לידם ונמדד.')

def cadence(h): return max(5, h // 4)                               # minutes between two records of the same horizon

def sigma(closes, halflife=1440):
    """The one-minute volatility known now: EWMA of squared log returns of one-minute closes (as in R62)."""
    c = np.asarray(closes, float); c = c[np.isfinite(c) & (c > 0)]
    if len(c) < 200: return None
    r = np.diff(np.log(c)); s = pd.Series(r * r).ewm(halflife=halflife, adjust=False).mean().values[-1]
    return float(math.sqrt(s)) if s > 0 else None

def rolling_q(closes, index, horizons=tuple(Q), days=365, halflife=1440, min_n=200):
    """9.9.3: R62's two quantiles per horizon from the last `days` of matured outcomes: z = log(close[t+h] / close[t]) / (sigma_t x
    sqrt(h)), sigma = EWMA of squared one-minute log returns (half-life one day) on all the closes given, starts every h // 10 minutes,
    an outcome only where the close exactly h minutes later exists. Returns {h: (q10, q90, n)}."""
    ix = pd.DatetimeIndex(index); ep = pd.Timestamp('1970-01-01', tz=ix.tz) if ix.tz is not None else pd.Timestamp('1970-01-01')
    C = np.asarray(closes, float); ts = np.asarray((ix - ep) // pd.Timedelta(seconds=1), dtype=np.int64)          # seconds, whatever the index's unit
    ok = np.isfinite(C) & (C > 0); C, ts = C[ok], ts[ok]
    if len(C) < 3000: return {}
    lr = np.diff(np.log(C), prepend=np.log(C[0])); lr[0] = 0.
    sig = np.sqrt(pd.Series(lr * lr).ewm(halflife=halflife, adjust=False).mean().values); end = ts[-1]; out = {}
    for h in horizons:
        st = max(1, h // 10); t0 = end - (days * 1440 + h) * 60
        i = np.arange(int(np.searchsorted(ts, t0)), len(C), st); tgt = ts[i] + 60 * h; j = np.searchsorted(ts, tgt)
        keep = j < len(ts); keep[keep] = ts[j[keep]] == tgt[keep]; i, j = i[keep], j[keep]
        g = sig[i] * math.sqrt(h); good = g > 0
        z = np.log(C[j[good]] / C[i[good]]) / g[good]
        if len(z) < min_n: continue
        out[h] = (round(float(np.quantile(z, .1)), 4), round(float(np.quantile(z, .9)), 4), int(len(z)))
    return out


def bands(px, sig, horizons=tuple(Q), q=None):
    """q (9.9.3): {h: (a, b, ...)} quantiles to use instead of R62's fixed ones (rolling_q)."""
    if not px or not sig: return {}
    out = {}
    for h in horizons:
        if q is not None and h not in q: continue
        a, b = (q[h][0], q[h][1]) if q is not None else Q[h]; sh = sig * math.sqrt(h); lo, hi = px * math.exp(a * sh), px * math.exp(b * sh)
        out[h] = dict(lo=round(lo, 2), hi=round(hi, 2), width_pct=round((hi / lo - 1) * 100, 3), name=NAME[h])
    return out

def future_q10_q90(q05, q25, q75, q95):
    """The future map gives 5/25/75/95: the 10th and 90th percentiles by linear interpolation in normal z (an estimate, labelled)."""
    w = (1.6449 - 1.2816) / (1.6449 - .6745)
    return q05 + w * (q25 - q05), q95 - w * (q95 - q75)

def interval_score(lo, hi, y, px):
    """Gneiting-Raftery interval score of a 10-90 band, in % of the price at the time: width plus 10x any miss. Lower is better."""
    s = (hi - lo) + (2 / ALPHA) * max(lo - y, 0.) + (2 / ALPHA) * max(y - hi, 0.)
    return s / px * 100

def path_table():
    rows = []
    for h, d in PATH.items():
        for k, (cal, t22) in d.items():
            up, dn = k.split('/'); err = max(abs(a - b) for a, b in zip(cal, t22))
            rows.append(dict(h=h, name=NAME[h], up_sigma=float(up), down_sigma=float(dn), predicted=cal, seen_2022=t22, max_error=round(err, 1), ok=err <= 4))
    return rows

def target_first(h, up_sigma, down_sigma):
    """What happened from 2022 (not a forecast that passed): the share of starts where +up sigma came before -down sigma within h."""
    d = PATH.get(h) or {}; k = f'{up_sigma:g}/{down_sigma:g}'
    if k not in d: return None
    u, dn, nn = d[k][1]; return dict(up_first=u, down_first=dn, neither=nn, source='מה שקרה מ-2022 (R62 חלק ב)', passed=False)

class Horizons:
    def __init__(self, home, clock=time.time):
        self.dir = os.path.join(home, 'data', 'horizons'); os.makedirs(self.dir, exist_ok=True); self.log = os.path.join(self.dir, 'bands.jsonl')
        self.clock = clock; self._last = {}; self._rows = None; self._mt = None

    def rows(self):
        mt = os.path.getmtime(self.log) if os.path.exists(self.log) else None
        if self._rows is not None and mt == self._mt: return self._rows
        out = []
        if mt is not None:
            for ln in open(self.log, encoding='utf-8'):
                try: out.append(json.loads(ln))
                except Exception: pass
        self._rows, self._mt = out, mt; return out

    def _write(self, rows):
        with open(self.log, 'a', encoding='utf-8') as f:
            for r in rows: f.write(json.dumps(r) + '\n')

    def record(self, t, px, sig):
        """R62's band for every live horizon whose cadence came due: written before the outcome exists (t = a UTC minute, 'YYYY-MM-DD HH:MM')."""
        if not px or not sig: return []
        T = pd.Timestamp(t, tz='UTC') if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t); new = []
        for h in LIVE_H:
            slot = T.floor(f'{cadence(h)}min')
            if self._last.get(('R62', h)) == slot: continue
            if not self._last: self._seed()
            if self._last.get(('R62', h)) == slot: continue
            b = bands(px, sig, (h,))[h]; new.append(dict(t=str(T)[:16], slot=str(slot)[:16], h=h, model='R62', px=round(px, 2), lo=b['lo'], hi=b['hi'])); self._last[('R62', h)] = slot   # t = when it was made (graded from t); slot = dedup only
        if new: self._write(new)
        return new

    def record_model(self, model, t, px, bands_by_h):
        """Another model's 10-90 band (the future map), with the same cadence, so every model is graded on the same footing."""
        T = pd.Timestamp(t, tz='UTC') if pd.Timestamp(t).tzinfo is None else pd.Timestamp(t); new = []
        if not self._last: self._seed()
        for h, (lo, hi) in bands_by_h.items():
            slot = T.floor(f'{cadence(h)}min')
            if self._last.get((model, h)) == slot or not lo or not hi: continue
            new.append(dict(t=str(T)[:16], slot=str(slot)[:16], h=int(h), model=model, px=round(px, 2), lo=round(float(lo), 2), hi=round(float(hi), 2))); self._last[(model, h)] = slot
        if new: self._write(new)
        return new

    def _seed(self):
        for r in self.rows():
            try: self._last[(r['model'], r['h'])] = pd.Timestamp(r.get('slot') or r['t'], tz='UTC').floor(f"{cadence(int(r['h']))}min")
            except Exception: pass
        self._last.setdefault(('_', 0), None)

    def grade(self, close_at, r53_rows=None, days=90, r53t_rows=None):
        """close_at(ts) -> the close at that UTC minute (or None). Every model's band whose horizon has passed: coverage and interval score,
        all and the last `days` days; R53's own rows (data/ranges) are read in too, for 1 and 4 hours (9.9.3: from their 'at' minute, with
        their own price, and the tercile rows as model R53t)."""
        now = pd.Timestamp(self.clock(), unit='s', tz='UTC'); cut = now - pd.Timedelta(days=days); g = {}; seq = {}
        allr = list(self.rows())
        for mdl, rr in (('R53', r53_rows), ('R53t', r53t_rows)):
            for r in (rr or []):
                try:
                    h = int(r['h']) * 60; at_ = r.get('at') if SAFE.get('at') else None
                    allr.append(dict(t=str(pd.Timestamp(at_ or r['t']))[:16], h=h, model=mdl, px=(float(r['px']) if at_ and r.get('px') else None), lo=float(r['q10']), hi=float(r['q90'])))
                except Exception: pass
        for r in allr:
            T = pd.Timestamp(r['t'], tz='UTC') if pd.Timestamp(r['t']).tzinfo is None else pd.Timestamp(r['t']); end = T + pd.Timedelta(minutes=int(r['h']))
            if end > now: continue
            y = close_at(end); px = r.get('px') or close_at(T)
            if y is None or not px: continue
            k = (r['model'], int(r['h'])); x = g.setdefault(k, dict(n=0, inside=0, below=0, above=0, score=0., n90=0, inside90=0, score90=0.))
            ins = r['lo'] <= y <= r['hi']; sc = interval_score(r['lo'], r['hi'], y, px)
            x['n'] += 1; x['inside'] += ins; x['below'] += y < r['lo']; x['above'] += y > r['hi']; x['score'] += sc
            if T >= cut: x['n90'] += 1; x['inside90'] += ins; x['score90'] += sc
            seq.setdefault(k, []).append((T, 1. if ins else 0.))
        out = {}
        for (m, h), x in g.items():
            out.setdefault(h, {})[m] = dict(n=x['n'], coverage=round(x['inside'] / x['n'] * 100, 1) if x['n'] else None,
                                            below=round(x['below'] / x['n'] * 100, 1) if x['n'] else None, above=round(x['above'] / x['n'] * 100, 1) if x['n'] else None,
                                            score=round(x['score'] / x['n'], 4) if x['n'] else None, n90=x['n90'],
                                            coverage90=round(x['inside90'] / x['n90'] * 100, 1) if x['n90'] else None, score90=round(x['score90'] / x['n90'], 4) if x['n90'] else None)
            if SAFE.get('conditional') and x['n'] >= 10:
                import predlog as PL_
                hs = [v for _, v in sorted(seq[(m, h)], key=lambda z: z[0])]; lag = max(0, int(math.ceil(h / cadence(h))) - 1)
                cc = PL_.cond_coverage(hs, .8); se = PL_.se_overlap(hs, lag)
                out[h][m].update(cond=cc, coverage_se=None if se is None else round(se * 100, 2), overlap_lag=lag)
        return out

    @staticmethod
    def weights(graded_h, min_n=20):
        """The models of one horizon weighed by their live interval score of the last 90 days (inverse score; a model with fewer than
        min_n graded bands gets no weight yet). One model alone gets 1."""
        sc = {m: v['score90'] for m, v in (graded_h or {}).items() if v.get('n90', 0) >= min_n and v.get('score90')}
        if not sc: return {}
        inv = {m: 1. / s for m, s in sc.items()}; tot = sum(inv.values()); return {m: round(v / tot, 3) for m, v in inv.items()}

    @staticmethod
    def combine(bands_now, w):
        """The shown band of a horizon: the weighted mean of the models' 10th and 90th percentiles (quantile averaging)."""
        ms = [m for m in w if m in bands_now]
        if not ms: return None
        tw = sum(w[m] for m in ms); lo = sum(w[m] * bands_now[m][0] for m in ms) / tw; hi = sum(w[m] * bands_now[m][1] for m in ms) / tw
        return dict(lo=round(lo, 2), hi=round(hi, 2), models=ms, weights={m: round(w[m] / tw, 3) for m in ms})

    @staticmethod
    def nest(by_h):
        """9.9.3 (N11): cross-horizon reconciliation of the shown bands {h: dict(lo, hi)}: going up in horizon, the low is never above a
        shorter horizon's low and the high never below its high (nested, monotone quantiles). Marks every band it moved."""
        lo_m = hi_m = None; out = {}
        for h in sorted(by_h):
            b = by_h[h]
            if not b: out[h] = b; continue
            lo, hi = float(b['lo']), float(b['hi']); lo2 = lo if lo_m is None else min(lo, lo_m); hi2 = hi if hi_m is None else max(hi, hi_m)
            out[h] = dict(b, lo=round(lo2, 2), hi=round(hi2, 2), **({'nested_from': dict(lo=b['lo'], hi=b['hi'])} if (lo2 != lo or hi2 != hi) else {}))
            lo_m, hi_m = lo2, hi2
        return out

    @staticmethod
    def violations(by_h):
        """The number of pairs of horizons whose bands are not nested (a longer band not containing a shorter one)."""
        hs = sorted(h for h in by_h if by_h[h]); n = 0
        for i, a in enumerate(hs):
            for b in hs[i + 1:]:
                n += by_h[b]['lo'] > by_h[a]['lo'] + 1e-9 or by_h[b]['hi'] < by_h[a]['hi'] - 1e-9
        return n

    def view(self, px, sig, close_at, r53_rows=None, r53_now=None, future_now=None, r53t_rows=None, r53t_now=None, q_roll=None):
        b = bands(px, sig) if px and sig else {}; gr = self.grade(close_at, r53_rows, r53t_rows=r53t_rows) if close_at else {}; rows = []
        br = bands(px, sig, q=q_roll) if (px and sig and q_roll and SAFE.get('rolling')) else {}
        for h in Q:
            now_m = {}
            if h in b: now_m['R62'] = (b[h]['lo'], b[h]['hi'])
            if h in br: now_m['R62r'] = (br[h]['lo'], br[h]['hi'])
            if r53_now and h in r53_now: now_m['R53'] = r53_now[h]
            if r53t_now and h in r53t_now: now_m['R53t'] = r53t_now[h]
            if future_now and h in future_now: now_m['future'] = future_now[h]
            w = self.weights(gr.get(h)); comb = self.combine(now_m, w) if w else None
            rows.append(dict(h=h, name=NAME[h], now={m: dict(lo=v[0], hi=v[1]) for m, v in now_m.items()}, graded=gr.get(h, {}), weights=w, combined=comb,
                             r62_research=dict(cov_2018=R62_COVERAGE[h][0], cov_2022=R62_COVERAGE[h][1], ok=abs(R62_COVERAGE[h][0] - 80) <= (5 if h >= 10080 else 3) and abs(R62_COVERAGE[h][1] - 80) <= (5 if h >= 10080 else 3))))
        nested_v = None
        if SAFE.get('nested'):
            cb = {r['h']: r['combined'] for r in rows if r.get('combined')}; nested_v = dict(before=self.violations(cb)); nb = self.nest(cb)
            for r in rows:
                if r['h'] in nb: r['combined'] = nb[r['h']]
            nested_v['after'] = self.violations(nb)
        return dict(ok=bool(b), px=px, sigma_1m_pct=round(sig * 100, 4) if sig else None, rows=rows, path=path_table(), models=MODELS, result=RESULT, nested=nested_v,
                    q_roll={int(k): v for k, v in (q_roll or {}).items()} if SAFE.get('rolling') else None,
                    note='המשקלות נקבעים לפי ציון הטווח החי של 90 הימים האחרונים (רוחב הפס ועוד פי 10 מכל החטאה), אחרי 20 טווחים שנבדקו לפחות. הם משנים רק את מה שמוצג, לא פקודה.')
