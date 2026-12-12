#!/usr/bin/env python3
"""7.7: every swing in real time, at seven sizes (0.5% to 20%), on the Bitstamp 1-minute closes the bot sees.
A turning point is known only after the price has moved the size away from it, so every leg is recorded with three times: where it
really started (the turning point), when that start could first be known (the confirmation), and where it ended.
For each size: what a follower that enters at the confirmation and leaves at the next confirmation would capture, after costs,
and how many legs were false starts (too short to pay a follower: under 2.5x the size).
History (2016 on) is recomputed once a day; the live legs are kept from the first start, with a snapshot of the market
before, during and after (volume, buyers' share and the order book from the recording, funding, fear & greed, macro events)."""
import json, os, threading, time
from collections import deque
import numpy as np, pandas as pd
import labk as K

TH = (.005, .01, .02, .03, .05, .10, .20)
COST = .003
MULT = 2.5


def mins(index): return (pd.DatetimeIndex(index).as_unit('s').asi8 // 60).astype(np.int64)


def legs_from(ct, pt, pp, ty):
    """Completed legs from consecutive turning points: start (point k), end (point k+1), the confirmation of each."""
    out = []
    for k in range(len(pt) - 1):
        a, b = pp[k], pp[k + 1]; up = ty[k] == -1
        out.append((int(pt[k]), float(a), int(ct[k]), int(pt[k + 1]), float(b), int(ct[k + 1]), 1 if up else -1, (b / a - 1) if up else (a / b - 1)))
    return out


def stats(L, th, cost=COST, years=None):
    """L: list of legs. amplitude = size of the leg (up: peak/trough-1; down: peak/trough-1 too, as a rise seen backwards).
    Follower capture per leg (long on up-legs, short on down-legs on paper): enters at the confirmation (th from the start) and leaves
    at the next confirmation (th from the end): (1+amp)/((1+th)^2)-1 minus two fees."""
    if not L: return None
    a = np.array([x[7] for x in L]); d = np.array([x[6] for x in L]); dur = np.array([(x[3] - x[0]) for x in L]); lag = np.array([x[2] - x[0] for x in L])
    cap = (1 + a) / (1 + th) ** 2 - 1 - 2 * cost; yrs = years or max((L[-1][3] - L[0][0]) / 525600, 1e-9)
    up = d == 1
    return dict(legs=int(len(L)), per_year=round(len(L) / yrs, 1), up_avg_pct=round(float(a[up].mean()) * 100, 2) if up.any() else None, down_avg_pct=round(float((1 - 1 / (1 + a[~up])).mean()) * 100, 2) if (~up).any() else None,
                med_minutes=int(np.median(dur)), med_confirm_minutes=int(np.median(lag)), false_start_pct=round(float((a < MULT * th).mean()) * 100, 1),
                follower_long_pct_year=round(float(cap[up].sum()) * 100 / yrs, 1) if up.any() else None, follower_win_pct=round(float((cap[up] > 0).mean()) * 100, 1) if up.any() else None,
                perfect_pct_year=round(float(a[up].sum() - 2 * cost * up.sum()) * 100 / yrs, 1) if up.any() else None, breakeven_amp_pct=round(((1 + th) ** 2 * (1 + 2 * cost) - 1) * 100, 2))


class Swings:
    def __init__(self, home, log=None, rec=None, forecasts=None, extra=None):
        self.home = home; self.dir = f'{home}/state/swings'; os.makedirs(self.dir, exist_ok=True); self.log = log or (lambda *a: None); self.rec = rec; self.fc = forecasts
        self.extra = extra or (lambda: {}); self.lock = threading.Lock(); self.busy = False; self.err = None
        self.hist = self._j('hist.json'); self.live = self._j('live.json') or {}; self.st = {}; self.last = None
        for th in TH:
            k = f'{th:g}'; s = self.live.get(k)
            if s: self.st[k] = np.array(s['st'], float)
        self.recent = {f'{th:g}': deque(self.live.get(f'{th:g}', {}).get('legs', []), maxlen=200) for th in TH}
        self.pivots = {f'{th:g}': list(self.live.get(f'{th:g}', {}).get('pivots', []))[-3:] for th in TH}
        self.last_tm = (self.live.get('_meta') or {}).get('last_tm')

    def _j(self, f):
        try: return json.load(open(f'{self.dir}/{f}', encoding='utf-8'))
        except Exception: return None

    def _save(self):
        o = {}
        for th in TH:
            k = f'{th:g}'
            if k in self.st: o[k] = dict(st=[float(x) for x in self.st[k]], legs=list(self.recent[k]), pivots=self.pivots[k], since=self.live.get(k, {}).get('since') or time.strftime('%Y-%m-%d %H:%M', time.gmtime()),
                                         count=self.live.get(k, {}).get('count', 0))
        o['_meta'] = dict(last_tm=getattr(self, 'last_tm', None)); self.live = o; p = f'{self.dir}/live.json'; json.dump(o, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(p + '.tmp', p)

    # ---- once a day
    def daily(self, m):
        if self.busy: return
        self.busy = True; t0 = time.time()
        try:
            i0 = int(m.index.searchsorted(pd.Timestamp('2016-01-01', tz='UTC'))); tm = mins(m.index[i0:]); c = np.ascontiguousarray(m['close'].values[i0:], dtype=np.float64)
            H = dict(made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), until=str(m.index[-1])[:16], sizes={}); legs_all = {}
            for th in TH:
                st = np.zeros(7); n = len(c) // 5 + 100; o = [np.zeros(n, np.int64), np.zeros(n, np.int64), np.zeros(n), np.zeros(n, np.int64)]
                K.k_zigzag(tm, c, th, st, *o); k = min(int(st[6]), n); L = legs_from(o[0][:k], o[1][:k], o[2][:k], o[3][:k]); legs_all[th] = L
                by = {}
                for y in range(2016, pd.Timestamp.now().year + 1):
                    a, b = pd.Timestamp(f'{y}-01-01', tz='UTC'), pd.Timestamp(f'{y + 1}-01-01', tz='UTC'); a_, b_ = int(a.timestamp() // 60), int(b.timestamp() // 60)
                    Ly = [x for x in L if a_ <= x[0] < b_]; yrs = min(1., (min(b_, int(tm[-1])) - a_) / 525600)
                    if Ly: by[str(y)] = stats(Ly, th, years=yrs)
                c22 = int(pd.Timestamp('2022-01-01', tz='UTC').timestamp() // 60)
                H['sizes'][f'{th:g}'] = dict(all=stats(L, th), until_2021=stats([x for x in L if x[0] < c22], th), from_2022=stats([x for x in L if x[0] >= c22], th), years=by)
                k_ = f'{th:g}'
                if k_ not in self.st:                               # the live zigzag continues from the end of the history
                    self.st[k_] = st.copy(); self.st[k_][6] = 0.; self.pivots[k_] = [[int(o[1][j]), float(o[2][j]), int(o[3][j]), int(o[0][j])] for j in range(max(0, k - 3), k)]
                    self.live.setdefault(k_, {})['since'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime())
            if self.fc is not None:
                try: H['swq'] = self.fc.swq_fit({th: legs_all[th] for th in self.fc.SWQ_X}, tm, c)
                except Exception as e: H['swq'] = dict(error=f'{type(e).__name__}: {e}'[:200])
            H['sec'] = round(time.time() - t0, 1); self.hist = H
            p = f'{self.dir}/hist.json'; json.dump(H, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(p + '.tmp', p)
            if not self.last_tm: self.last_tm = int(tm[-1])
            self._save(); self.log(f'swings: history of {len(TH)} sizes in {time.time() - t0:.0f}s')
        except Exception as e:
            import traceback; self.err = f'{type(e).__name__}: {e}'[:300]; self.log('swings daily', traceback.format_exc()[-600:])
        finally: self.busy = False

    # ---- every bar
    def step(self, m_tail):
        if self.busy or not self.st: return 0
        with self.lock:
            tm_all = mins(m_tail.index); c_all = m_tail.close.values.astype(np.float64); last = getattr(self, 'last_tm', None)
            if last is None: last = int(tm_all[-1]) - 5
            sel = tm_all > last
            if not sel.any(): return 0
            tm = tm_all[sel]; c = c_all[sel]; new = 0
            for th in TH:
                k = f'{th:g}'; st = self.st[k]; n = 64; o = [np.zeros(n, np.int64), np.zeros(n, np.int64), np.zeros(n), np.zeros(n, np.int64)]; st[6] = 0.
                K.k_zigzag(tm, c, th, st, *o); kk = min(int(st[6]), n)
                for j in range(kk):
                    piv = [int(o[1][j]), float(o[2][j]), int(o[3][j]), int(o[0][j])]   # [time, price, type, confirmed at]
                    prev = self.pivots[k][-1] if self.pivots[k] else None
                    if prev is not None:                                              # the leg from prev to this point is complete
                        up = prev[2] == -1; amp = (piv[1] / prev[1] - 1) if up else (prev[1] / piv[1] - 1)
                        leg = dict(start=prev[0], start_px=prev[1], confirmed=prev[3], end=piv[0], end_px=piv[1], end_confirmed=piv[3], dir=1 if up else -1,
                                   pct=round((piv[1] / prev[1] - 1) * 100, 3), amp=round(amp * 100, 3), minutes=piv[0] - prev[0], false_start=bool(amp < MULT * th),
                                   capture_pct=round(((1 + amp) / (1 + th) ** 2 - 1 - 2 * COST) * 100, 3))
                        if th >= .01: leg['snap'] = self._snap(prev, piv)
                        self.recent[k].append(leg); self.live.setdefault(k, {})['count'] = self.live.get(k, {}).get('count', 0) + 1; new += 1
                        if self.fc is not None and th in self.fc.SWQ_X:
                            try: self.fc.swq_resolve(th, prev, piv)
                            except Exception: pass
                    self.pivots[k] = (self.pivots[k] + [piv])[-3:]
                    if self.fc is not None and th in self.fc.SWQ_X:
                        try: self.fc.swq_on_confirm(th, piv, (self.extra() or {}).get('sig30'))
                        except Exception as e: self.log('swq', type(e).__name__, e)
            self.last_tm = int(tm[-1]); self.last = dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), minutes=int(sel.sum()), new_legs=new)
            if new or time.time() - getattr(self, '_saved', 0) > 600: self._save(); self._saved = time.time()
            return new

    def _snap(self, a, b):
        """Market around the leg: before the start (an hour), at the start's confirmation (the hour before it), before the end's confirmation."""
        o = {}
        if self.rec is not None:
            for nm, t0, t1 in (('before_start', a[0] - 60, a[0]), ('at_confirm', a[3] - 60, a[3]), ('before_end', b[3] - 60, b[3])):
                w = {}
                for ex in ('bitstamp', 'binance'):
                    try: w[ex] = self.rec.window(ex, t0 * 60, t1 * 60)
                    except Exception: w[ex] = None
                o[nm] = w
        try: o['context'] = self.extra() or {}
        except Exception: pass
        return o

    def view(self):
        cur = []; now = None
        for th in TH:
            k = f'{th:g}'; st = self.st.get(k)
            if st is None: continue
            pv = self.pivots[k][-1] if self.pivots[k] else None; d = int(st[0])
            ext, ext_t = (st[3], st[4]) if d == 1 else (st[1], st[2])
            o = dict(size=th * 100, dir=d, start=None if pv is None else time.strftime('%Y-%m-%d %H:%M', time.gmtime(pv[0] * 60)), start_px=None if pv is None else round(pv[1], 1),
                     confirmed=None if pv is None else time.strftime('%Y-%m-%d %H:%M', time.gmtime(pv[3] * 60)), extreme=round(float(ext), 1), extreme_at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(ext_t * 60)) if ext_t else None,
                     so_far_pct=None if pv is None else round((ext / pv[1] - 1) * 100, 2), turn_at=round(float(ext * (1 - th) if d == 1 else ext * (1 + th)), 1),
                     live_legs=self.live.get(k, {}).get('count', 0), since=self.live.get(k, {}).get('since'))
            if self.fc is not None and th in self.fc.SWQ_X:
                q = self.fc.swq_current(th)
                if q is None and d:                                   # no confirmation since the start: the same estimate for the open leg
                    try: q = self.fc.swq_predict(th, d, (self.extra() or {}).get('sig30'))
                    except Exception: q = None
                o['swq'] = q
            cur.append(o)
        legs = []
        for th in TH:
            k = f'{th:g}'
            for x in list(self.recent[k])[-15:]:
                legs.append(dict(size=th * 100, start=time.strftime('%m-%d %H:%M', time.gmtime(x['start'] * 60)), end=time.strftime('%m-%d %H:%M', time.gmtime(x['end'] * 60)), dir=x['dir'],
                                 pct=x['pct'], minutes=x['minutes'], confirm_lag=x['confirmed'] - x['start'], false_start=x['false_start'], capture_pct=x['capture_pct'],
                                 buy_share=(((x.get('snap') or {}).get('at_confirm') or {}).get('bitstamp') or {}).get('buy_share'), t=x['end']))
        legs.sort(key=lambda z: -z['t'])
        return dict(current=cur, recent=legs[:60], hist=self.hist, last=self.last, busy=self.busy, error=self.err, sizes=[t * 100 for t in TH], mult=MULT, cost_pct=COST * 100)
