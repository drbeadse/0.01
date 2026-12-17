"""9.9.3 batch C5 (adaptive-intelligence report, proposal D): the expectation-vs-reality monitor. On every 5-minute bar it asks, for the
moves that just finished over the last 1 hour, 4 hours and 1 day: where does the realized move fall in the band the model gave at the
start of that window? That place is the PIT (probability integral transform): 0.5 = in the middle, below 0.05 = a fall the model put in
its lowest 5%, above 0.95 = a rise in its top 5%. A calibrated model gives PITs spread evenly between 0 and 1.

  R53  (rangemodel.py, passed at 1 h and 4 h): the EWMA volatility of hourly moves (lambda 0.94) known at the start of the window, and the
       standardized moves of the 365 days before it. The PIT is the share of those past moves below this one (exact, no normal assumption).
       The 1-day row uses the same recipe at 24 hours, which was not part of R53's test (marked as such).
  R62  (horizons.py, did not pass): the one-minute EWMA volatility (half-life one day) at the start, and the two quantiles of the horizon
       (the rolling 365-day ones when the engine has them, else the fixed ones); the PIT assumes a normal shape between them (approximate).

What it gives: plan['surprise']['pit'] and ['extreme'] (in the field the engine batch C3 made for the downside-surprise hook, with the C3
keys unchanged), the market-state machine's input (statemachine.py), a rolling log (state/surprise/log.jsonl, the last keep_days days),
a Telegram alert when a move falls beyond alert_pit (1%) at either end (once per horizon and side per cooldown_h hours) and the page
'בטיחות וסיכון'. It moves no money: research (evidence/analog, H5) showed that a surprise predicts higher volatility (x1.13-1.56 over 24
hours) but not the direction, and every one of 16 ways of cutting exposure after it lowered V7's return. Switches: config.json "surprise"."""
import bisect, json, math, os, threading, time
import numpy as np, pandas as pd

DEF = dict(on=True, alert=True, alert_pit=.01, extreme_pit=.05, cooldown_h=6., keep_days=30)
HZ = (1, 4, 24)
NAME = {1: '1h', 4: '4h', 24: '1d'}
LAM = .94


def ewma_sigma(r, lam=LAM):
    s2 = float(np.var(r[:min(500, len(r))])) if len(r) else 0.; out = np.empty(len(r))
    for i, x in enumerate(r): s2 = lam * s2 + (1 - lam) * x * x; out[i] = math.sqrt(s2)
    return out


def ncdf(x): return .5 * (1. + math.erf(x / math.sqrt(2.)))


class R53Pools:
    """R53's arrays for a series of complete hourly closes (labels = the hour's start, as rangemodel.hourly makes them): the log closes,
    the EWMA sigma and, per horizon, the standardized h-hour moves z[i] = (lc[i+h] - lc[i]) / (sg[i] sqrt h)."""
    def __init__(self, hc):
        hc = hc[~hc.index.duplicated(keep='last')].sort_index(); self.t = hc.index; self.lc = np.log(hc.values.astype(float))
        r = np.r_[0., np.diff(self.lc)]; r[~np.isfinite(r)] = 0.; self.sg = ewma_sigma(r); self.z = {}
        for h in HZ:
            z = np.full(len(self.lc), np.nan)
            if len(self.lc) > h: z[:-h] = (self.lc[h:] - self.lc[:-h]) / (self.sg[:-h] * math.sqrt(h))
            self.z[h] = z
        self.ts = pd.DatetimeIndex(self.t).as_unit('s').asi8 if len(self.t) else np.empty(0, np.int64)      # 9.9.8: seconds whatever the unit of the index (pandas 3: every ts was 1)

    def known_at(self, ts):
        """Row of the last hourly close known at unix time ts (the close of the hour labelled L is known at L + 1 hour); -1 if none."""
        return int(np.searchsorted(self.ts, ts - 3600, side='right')) - 1

    def pit(self, h, ts0, move, min_pool=2000):
        """PIT of a log move over h hours that started at ts0: the share of the 365 days of matured standardized moves before ts0 below it."""
        j = self.known_at(ts0)
        if j < 0 or not self.sg[j] > 0: return None
        pool = self.z[h][max(0, j - 24 * 365 - h):max(0, j - h)]; pool = pool[np.isfinite(pool)]
        if len(pool) < min_pool: return None
        zz = move / (self.sg[j] * math.sqrt(h)); ps = np.sort(pool)
        lo = np.searchsorted(ps, zz, 'left'); hi = np.searchsorted(ps, zz, 'right')
        return dict(pit=float((lo + hi) / 2. / len(ps)), z=round(float(zz), 3), sigma_pct=round(float(self.sg[j] * math.sqrt(h)) * 100, 3), n=int(len(ps)))

    def vol_pct(self, days=365):
        """The percentile of the latest sigma among the last `days` days of hourly sigmas (0..1); None with less than 100 days."""
        n = 24 * days; s = self.sg[-n - 1:-1]
        if len(s) < 24 * 100: return None
        return float(np.mean(s < self.sg[-1]))


def r62_pit(closes, h_min, move, q=None):
    """R62's PIT (approximate): z = move / (sigma_1m x sqrt(h)) against a normal through its 10% and 90% quantiles of z."""
    c = np.asarray(closes, float); c = c[np.isfinite(c) & (c > 0)]
    if len(c) < 200 or q is None: return None
    r = np.diff(np.log(c)); s = pd.Series(r * r).ewm(halflife=1440, adjust=False).mean().values[-1]
    if not s > 0: return None
    sg = math.sqrt(s); z = move / (sg * math.sqrt(h_min)); q10, q90 = float(q[0]), float(q[1])
    if not q90 > q10: return None
    mu = (q10 + q90) / 2.; sd = (q90 - q10) / (2 * 1.2815515655446004)
    return dict(pit=float(ncdf((z - mu) / sd)), z=round(float(z), 3), approx=True)


class Monitor:
    def __init__(self, home, cfg=None, clock=time.time, notify=None, log=None):
        self.home = home; self.clock = clock; self.notify = notify or (lambda t: None); self.log = log or (lambda *a: None)
        self.dir = os.path.join(home, 'state', 'surprise'); os.makedirs(self.dir, exist_ok=True); self.lpath = os.path.join(self.dir, 'log.jsonl')
        self.apath = os.path.join(self.dir, 'alerts.json'); self.cfg = dict(DEF); self.cfg.update({k: v for k, v in (cfg or {}).items() if k in DEF})
        self.lock = threading.Lock(); self.pools = None; self.pkey = None; self.last = None
        try: self.alerts = json.load(open(self.apath, encoding='utf-8'))
        except Exception: self.alerts = {}

    def _pools(self, m):
        k = m.index[-1].floor('1h')
        if self.pkey != k or self.pools is None:
            ix = m.index if m.index.tz is not None else m.index.tz_localize('UTC')
            tail = pd.Series(m.close.values[-24 * 60 * 820:], index=ix[-24 * 60 * 820:])
            hc = tail.resample('1h').last().dropna().iloc[:-1]                  # complete hours only
            self.pools = R53Pools(hc); self.pkey = k
        return self.pools

    def step(self, m, bar=None, r62q=None):
        """The monitor for the bar whose last minute is m's last row. r62q: {h_min: (q10, q90, ...)} (rolling R62) or None (fixed)."""
        if not self.cfg.get('on', True) or m is None or len(m) < 24 * 60 * 30: return None
        with self.lock:
            P = self._pools(m); now_t = m.index[-1]; px = float(m.close.iloc[-1]); ts_now = int(now_t.timestamp()) + 60
            closes = m.close.values; ix = m.index; out = dict(t=str(now_t)[:16], px=round(px, 2), pit={}, extreme=[], strong=[])
            try:
                import horizons as HZM
                Qf = HZM.Q
            except Exception: Qf = {}
            for h in HZ:
                t0 = now_t - pd.Timedelta(hours=h); k0 = int(ix.searchsorted(t0, side='right')) - 1
                if k0 < 0: continue
                p0 = float(closes[k0]); mv = math.log(px / p0) if p0 > 0 else None
                if mv is None: continue
                row = dict(ret_pct=round((math.exp(mv) - 1) * 100, 3), from_px=round(p0, 2))
                a = P.pit(h, int(t0.timestamp()) + 60, mv)
                if a: row['r53'] = round(a['pit'], 4); row['r53_z'] = a['z']; row['r53_sigma_pct'] = a['sigma_pct']
                hm = h * 60; q = None
                if r62q and (r62q.get(hm) or r62q.get(str(hm))): q = tuple((r62q.get(hm) or r62q.get(str(hm)))[:2])
                elif hm in Qf: q = Qf[hm]
                b = r62_pit(closes[max(0, k0 - 5999):k0 + 1], hm, mv, q)
                if b: row['r62'] = round(b['pit'], 4)
                if h == 24: row['note'] = 'R53 ב-24 שעות לא נבדק (R53 עבר ב-1 וב-4 שעות)'
                out['pit'][NAME[h]] = row
                p_ = row.get('r53')
                if p_ is not None:
                    e = float(self.cfg['extreme_pit']); s_ = float(self.cfg['alert_pit'])
                    if p_ < e: out['extreme'].append(f'{NAME[h]}_down')
                    elif p_ > 1 - e: out['extreme'].append(f'{NAME[h]}_up')
                    if p_ < s_: out['strong'].append(f'{NAME[h]}_down')
                    elif p_ > 1 - s_: out['strong'].append(f'{NAME[h]}_up')
            out['vol_pct'] = None if P.vol_pct() is None else round(P.vol_pct(), 3); out['r53_sigma_1h_pct'] = round(float(P.sg[-1]) * 100, 3) if len(P.sg) else None
            self.last = out; self._log(out); self._alert(out)
            return out

    def _alert(self, out):
        if not self.cfg.get('alert', True) or not out.get('strong'): return
        now = self.clock(); cd = float(self.cfg['cooldown_h']) * 3600; sent = False
        for k in out['strong']:
            if now - float(self.alerts.get(k) or 0) < cd: continue
            h, side = k.split('_'); r = out['pit'].get(h) or {}
            self.alerts[k] = now; sent = True
            try:
                self.notify(f"📉 צפוי מול קרה: התנועה של {({'1h': 'השעה', '4h': '4 השעות', '1d': 'היום'}).get(h, h)} האחרונה ({r.get('ret_pct', 0):+.2f}%) "
                            f"{'נמוכה' if side == 'down' else 'גבוהה'} מ-{(1 - r['r53'] if side == 'up' else r['r53']) * 100:.1f}% מהמקרים לפי R53 (PIT {r['r53']:.3f}). "
                            "מידע בלבד: הפתעה מנבאת תנודתיות גבוהה יותר, לא כיוון. אף פקודה לא משתנה בגלל זה.")
            except Exception: pass
        if sent:
            try: json.dump(self.alerts, open(self.apath, 'w', encoding='utf-8'))
            except Exception: pass

    def _log(self, out):
        try:
            rec = dict(t=out['t'], px=out['px'], **{h: {k: v for k, v in r.items() if k in ('ret_pct', 'r53', 'r62')} for h, r in out['pit'].items()}, ex=out['extreme'])
            with open(self.lpath, 'a', encoding='utf-8') as f: f.write(json.dumps(rec) + '\n')
            keep = int(self.cfg['keep_days']) * 288
            if os.path.getsize(self.lpath) > keep * 2 * 160:
                ls = open(self.lpath, encoding='utf-8').read().splitlines()[-keep:]
                open(self.lpath, 'w', encoding='utf-8').write('\n'.join(ls) + '\n')
        except Exception as e: self.log('surprise log', type(e).__name__)

    def rows(self, n=None):
        out = []
        try:
            for l in open(self.lpath, encoding='utf-8'):
                try: out.append(json.loads(l))
                except Exception: pass
        except Exception: pass
        return out[-n:] if n else out

    def view(self):
        """The last bar, the share of bars in each tail per horizon over the log (a calibrated model: about 5% each), and the extremes."""
        rows = self.rows(); cal = {}
        for h in ('1h', '4h', '1d'):
            v = [r[h]['r53'] for r in rows if isinstance(r.get(h), dict) and r[h].get('r53') is not None]
            if v:
                a = np.asarray(v); cal[h] = dict(n=len(v), low5=round(float(np.mean(a < .05)) * 100, 1), high5=round(float(np.mean(a > .95)) * 100, 1), mid50=round(float(np.mean((a > .25) & (a < .75))) * 100, 1))
        ex = [r for r in rows if r.get('ex')][-30:][::-1]
        return dict(cfg=self.cfg, last=self.last, calibration=cal, extremes=ex, n=len(rows), alerts={k: time.strftime('%Y-%m-%d %H:%M', time.gmtime(v)) for k, v in self.alerts.items()},
                    note='PIT: איפה נפלה התנועה בפס של המודל (0.5 באמצע). בכיול טוב, 5% מהנרות מתחת ל-0.05 ו-5% מעל 0.95. מידע בלבד, לא משנה פקודות.')
