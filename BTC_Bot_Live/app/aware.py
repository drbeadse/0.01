#!/usr/bin/env python3
"""Second-by-second market awareness.
It reads every public trade and the top of the order book, updates its view once a second, and grades its own forecasts
only when they mature. It never places a trade: decisions stay with the core bot on closed 5-minute bars.

Tested fact behind the design (20 months of minutes, out of sample): direction hit rate 50.0-51.4% at 1m-4h, with edges far
below trading costs, while the size of the coming move is predictable (80% ranges covered 79.9-80.1%).
So direction is shown with an honest confidence label, and the range is the main forecast."""
import json, math, os, threading, time, datetime as dt
from collections import deque
import numpy as np
from sklearn.linear_model import LogisticRegression as LR

N = 6 * 3600                       # seconds kept in the ring; forecasts reach 4 hours
HOR = {'1m': (60, 20), '5m': (300, 60), '15m': (900, 60), '1h': (3600, 300), '4h': (14400, 900)}   # horizon seconds, sampling step
HNAME = {'1m': 'דקה', '5m': '5 דקות', '15m': '15 דקות', '1h': 'שעה', '4h': '4 שעות'}
TFS = {'1m': 1, '5m': 5, '15m': 15, '1h': 60, '4h': 240, '1d': 1440}
FN = ['r10s', 'r1m', 'r5m', 'r15m', 'r1h', 'volx', 'vr', 'hs', 'hc', 'f1', 'f5', 'bi', 'spr']       # flow and book are learned live
PRICE_FN = ['r1m', 'r5m', 'r15m', 'r1h', 'volx', 'vr', 'hs', 'hc']
SHRINK = .5
MAXR = 3000


def sig(z):
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


def clip(x, a):
    return max(-a, min(a, x)) if x == x else 0.


class Aware:
    def __init__(self, home, notify=None):
        self.home, self.notify = home, notify
        self.lock = threading.RLock()
        self.px = np.full(N, np.nan); self.pt = np.full(N, -1, dtype=np.int64)
        self.bv = np.zeros(N); self.sv = np.zeros(N); self.tn = np.zeros(N); self.ft = np.full(N, -1, dtype=np.int64)
        self.last = None; self.tlast = None; self.minute = None; self.last_t = 0.
        self.mc = deque(maxlen=46080); self.mv = deque(maxlen=46080)
        self.bid = self.ask = self.bi = self.spr = None; self.bi_t = 0; self.bis = []; self.sps = []
        self.w = {h: np.zeros(len(FN) + 1) for h in HOR}; self.G = {h: np.full(len(FN) + 1, 100.) for h in HOR}
        self.R = {h: deque(maxlen=MAXR) for h in HOR}; self.P = {h: deque() for h in HOR}
        self.k = {h: 1.28 for h in HOR}; self.base = {h: .5 for h in HOR}; self.offline = {}; self.stats = {h: None for h in HOR}
        self.next_s = {h: 0 for h in HOR}; self.dirty = {h: True for h in HOR}
        self.pretrained = False; self.loaded_w = False
        self.events = deque(maxlen=50); self.cool = {}; self.tf_state = {}; self.tf_pend = {}; self.prev_f5 = deque(maxlen=300); self.book_t = 0; self.ext = {}
        self.state = None; self.target = None
        os.makedirs(f'{home}/state', exist_ok=True); os.makedirs(f'{home}/data/collect', exist_ok=True)
        self.sf = f'{home}/state/aware.json'; self.ef = f'{home}/state/events.csv'; self.saved = 0
        self._load()

    # ---------- persistence ----------
    def _load(self):
        try:
            o = json.load(open(self.sf, encoding='utf-8'))
            for h in HOR:
                if len(o['w'][h]) == len(FN) + 1:
                    self.w[h] = np.array(o['w'][h]); self.G[h] = np.array(o['G'][h]); self.loaded_w = True
                self.R[h] = deque([tuple(r) for r in o['R'][h]], maxlen=MAXR); self.P[h] = deque(o['P'][h]); self.k[h] = o['k'][h]; self.base[h] = o['base'][h]
        except Exception:
            pass
        try:
            for l in open(self.ef, encoding='utf-8').read().splitlines()[-50:]:
                a = l.split('\t', 2)
                if len(a) == 3: self.events.appendleft({'t': a[0], 'major': a[1] == '1', 'text': a[2]})
        except Exception:
            pass

    def _save(self, now):
        if now - self.saved < 60: return
        self.saved = now
        o = {'w': {h: self.w[h].round(5).tolist() for h in HOR}, 'G': {h: self.G[h].round(3).tolist() for h in HOR}, 'R': {h: list(self.R[h]) for h in HOR},
             'P': {h: list(self.P[h]) for h in HOR}, 'k': self.k, 'base': self.base}
        try:
            tmp = self.sf + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(o, f)
            os.replace(tmp, self.sf)
        except Exception:
            pass

    # ---------- inputs ----------
    def seed(self, ts, closes, vols):
        """Past one-minute bars, oldest first."""
        with self.lock:
            self.mc.clear(); self.mv.clear(); self.mc.extend(float(x) for x in closes); self.mv.extend(float(x) for x in vols)
            self.minute = int(ts[-1]) + 60 if len(ts) else None

    def on_trade(self, p, a, side):
        s = int(time.time()); i = s % N
        with self.lock:
            if self.ft[i] != s: self.ft[i] = s; self.bv[i] = self.sv[i] = self.tn[i] = 0.
            self.tn[i] += 1
            if side == 1: self.sv[i] += a
            else: self.bv[i] += a
            self.last = p; self.last_t = time.time()

    def on_book(self, bids, asks):
        try:
            b = [(float(x[0]), float(x[1])) for x in bids[:10]]; a = [(float(x[0]), float(x[1])) for x in asks[:10]]
        except Exception:
            return
        if not b or not a: return
        B, A = sum(x[1] for x in b), sum(x[1] for x in a); mid = (b[0][0] + a[0][0]) / 2
        with self.lock:
            self.bid, self.ask = b[0][0], a[0][0]; self.bi = (B - A) / (B + A) if B + A > 0 else 0.; self.spr = (a[0][0] - b[0][0]) / mid * 1e4; self.bi_t = time.time()
            self.bis.append(self.bi); self.sps.append(self.spr)

    def set_target(self, x):
        """Exposure target of the core bot, used for the market phase text and for a target-change event."""
        with self.lock:
            if self.target is not None and x is not None and x != self.target:
                self.ev('target', f'יעד החשיפה של הבוט השתנה: {self.target:.0f}% ← {x:.0f}%', True, 60)
            self.target = x

    def ev(self, key, text, major=False, cool=600):
        now = time.time()
        if now - self.cool.get(key, 0) < cool: return
        self.cool[key] = now
        t = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        self.events.appendleft({'t': t, 'major': major, 'text': text})
        try:
            with open(self.ef, 'a', encoding='utf-8') as f: f.write(f'{t}\t{1 if major else 0}\t{text}\n')
        except Exception:
            pass
        if major and self.notify: self.notify('🔔 ' + text)

    # ---------- pretraining on past minutes ----------
    def pretrain(self, ts, close, vol):
        """Fits price-only weights on past minutes and measures them on a held-out final part. Flow and book weights stay 0 and are learned live."""
        c = np.log(np.asarray(close, float)); v = np.asarray(vol, float); ts = np.asarray(ts, np.int64); n = len(c)
        if n < 40 * 1440: return
        r = np.diff(c, prepend=np.nan)
        s1 = _roll_std(r, 60, 30)
        Z = {}
        for L, nm in [(1, 'r1m'), (5, 'r5m'), (15, 'r15m'), (60, 'r1h')]:
            d = c - _shift(c, L); Z[nm] = np.clip(d / (s1 * math.sqrt(L)), -4, 4)
        Z['volx'] = np.clip(np.log(_roll_std(r, 5, 3) / s1), -3, 3)
        Z['vr'] = np.clip(np.log1p(_roll_sum(v, 5)) - np.log1p(_roll_mean(v, 240) * 5), -3, 3)
        hh = ((ts % 86400) / 3600.); Z['hs'] = np.sin(2 * np.pi * hh / 24); Z['hc'] = np.cos(2 * np.pi * hh / 24)
        X = np.column_stack([Z[k] for k in PRICE_FN]); X[~np.isfinite(X)] = np.nan
        out = {}; k_ = {}; W_ = {}
        for h, (sec, _) in HOR.items():
            H = sec // 60; y = _shift(c, -H) - c; ok = ~np.isnan(X).any(1) & ~np.isnan(y) & (y != 0)
            cut = n - 15 * 1440; tr = np.where(ok[:cut - H])[0]; te = np.where(ok[cut:])[0] + cut
            step = max(1, H // 5)
            if len(tr) < 5000 or len(te) < 500: continue
            m = LR(C=.1, max_iter=300).fit(X[tr[::step]], (y[tr[::step]] > 0).astype(int)); p = m.predict_proba(X[te])[:, 1]; yy = (y[te] > 0).astype(float); b = float((y[tr] > 0).mean()); ps = b + SHRINK * (p - b)
            b0 = ((b - yy) ** 2).mean(); out[h] = {'hit': round(float(((ps > .5) == (yy > .5)).mean()) * 100, 1), 'skill': round(float((1 - ((ps - yy) ** 2).mean() / b0) * 100), 2), 'days': 15}
            rec = np.where(ok)[0][-30 * 1440:]; ab = np.abs(y[rec]) / (s1[rec] * math.sqrt(H)); k_[h] = float(np.quantile(ab[np.isfinite(ab)], .8))
            all_ = np.where(ok)[0]; a_ = all_[::step]; m2 = LR(C=.1, max_iter=300).fit(X[a_], (y[a_] > 0).astype(int)); W_[h] = (m2.intercept_[0], m2.coef_[0], float((y[all_] > 0).mean()))
        with self.lock:
            self.offline = out
            for h, ko in k_.items():
                if len(self.R[h]) < 300: self.k[h] = ko
            if not self.loaded_w:
                for h, (i_, co, b) in W_.items():
                    w = np.zeros(len(FN) + 1); w[0] = i_
                    for nm, x in zip(PRICE_FN, co): w[FN.index(nm) + 1] = x
                    self.w[h] = w; self.base[h] = b
            self.pretrained = True

    # ---------- per-second update ----------
    def _sum(self, arr, t, s):
        i = np.arange(t - s + 1, t + 1) % N; m = self.ft[i] >= t - s + 1
        return float(arr[i][m].sum())

    def _back(self, t, L):
        i = (t - L) % N
        if self.pt[i] == t - L: return float(self.px[i])
        m = L // 60
        if m >= 1 and len(self.mc) >= m: return self.mc[-m]
        return float('nan')

    def _features(self, t, p, s1, volx, vr, hrs):
        f = {}
        for L, nm in [(10, 'r10s'), (60, 'r1m'), (300, 'r5m'), (900, 'r15m'), (3600, 'r1h')]:
            b = self._back(t, L); sg = s1 * math.sqrt(L / 60.)
            f[nm] = clip(math.log(p / b) / sg, 4) if b == b and sg > 0 else 0.
        B1, S1, B5, S5 = self._sum(self.bv, t, 60), self._sum(self.sv, t, 60), self._sum(self.bv, t, 300), self._sum(self.sv, t, 300)
        f.update(volx=clip(volx, 3), vr=clip(vr, 3), hs=math.sin(2 * math.pi * hrs / 24), hc=math.cos(2 * math.pi * hrs / 24),
                 f1=(B1 - S1) / (B1 + S1) if B1 + S1 > 0 else 0., f5=(B5 - S5) / (B5 + S5) if B5 + S5 > 0 else 0.,
                 bi=(self.bi or 0.) if time.time() - self.bi_t < 10 else 0., spr=clip((self.spr or 0.) / 5., 3))
        return f, dict(B1=B1, S1=S1, B5=B5, S5=S5)

    def _score(self, t):
        for h in HOR:
            q = self.P[h]
            while q and q[0]['due'] <= t:
                s = q.popleft(); i = s['due'] % N
                if self.pt[i] != s['due']: continue          # the price of that exact second is missing: drop it rather than guess
                p1 = float(self.px[i]); y = math.log(p1 / s['p0'])
                if y == 0: continue
                yy = 1 if y > 0 else 0; x = np.array(s['x']); p = s['p']
                hit = 1 if (p > .5) == (yy == 1) else 0; inb = 1 if s['low'] <= p1 <= s['high'] else 0
                self.R[h].append((hit, round((p - yy) ** 2, 5), round((s['base'] - yy) ** 2, 5), inb, yy, round(abs(y) / s['sg'], 4) if s['sg'] > 0 else 0.))
                self.dirty[h] = True
                g = (sig(float(self.w[h] @ x)) - yy) * x + 1e-4 * self.w[h]; self.G[h] += g * g; self.w[h] -= .05 * g / np.sqrt(self.G[h])
                try:
                    with open(f"{self.home}/state/nowcast_{time.strftime('%Y-%m', time.gmtime(t))}.csv", 'a', encoding='utf-8') as f:
                        f.write(f"{s['t']},{h},{s['p0']},{round(s['raw'], 4)},{round(p, 4)},{round(s['base'], 4)},{s['due']},{p1},{hit},{inb}\n")
                except Exception:
                    pass

    def _stat(self, h):
        if not self.dirty[h] and self.stats[h]: return self.stats[h]
        self.dirty[h] = False; R = self.R[h]; n = len(R); sec, step = HOR[h]; ne = n * min(1., step / sec)
        if n == 0:
            self.stats[h] = dict(n=0, n_eff=0, hit=None, skill=None, cov=None, z=None, status=f'אוסף מדגם (0/200)'); return self.stats[h]
        a = np.array(R); hit = float(a[:, 0].mean()); bp = float(a[:, 1].mean()); b0 = float(a[:, 2].mean()); cov = float(a[:, 3].mean()); skill = (1 - bp / b0) * 100 if b0 > 0 else 0.
        z = (hit - .5) / math.sqrt(.25 / max(ne, 1))
        if n >= 50: self.base[h] = float(a[-MAXR:, 4].mean())
        if n >= 300: self.k[h] = float(np.quantile(a[:, 5], .8))
        st = f'אוסף מדגם ({int(ne)}/200)' if ne < 200 else ('יתרון מדוד' if skill > 0 and z >= 2 else 'אין יתרון מוכח')
        self.stats[h] = dict(n=n, n_eff=int(ne), hit=round(hit * 100, 1), skill=round(skill, 2), cov=round(cov * 100, 1), z=round(z, 2), status=st)
        return self.stats[h]

    def _trend(self, p):
        out = []; mc = np.array(self.mc)
        for tf, m in TFS.items():
            a = mc[::-m][:39][::-1]
            if len(a) < 26: out.append(dict(tf=tf, state=None)); continue
            a = np.r_[a, p]; ma = a[-20:].mean(); prev = a[-25:-5].mean(); st = 'עולה' if p > ma and ma > prev else ('יורד' if p < ma and ma < prev else 'מעורב')
            sd = float(np.std(np.diff(np.log(a[-21:])), ddof=1)); out.append(dict(tf=tf, state=st, ret_pct=round((p / a[-2] - 1) * 100, 3), z=round(clip(math.log(p / ma) / (sd * math.sqrt(10)), 9), 2) if sd > 0 else 0.))
        return out

    def _phase(self, tf):
        m = {x['tf']: x.get('state') for x in tf}; v = lambda s: 1 if s == 'עולה' else (-1 if s == 'יורד' else 0)
        sh = v(m.get('5m')) + v(m.get('15m')); md = v(m.get('1h')) + v(m.get('4h')); lg = v(m.get('1d'))
        if self.target is not None: lg += 1 if self.target >= 75 else (-1 if self.target <= 25 else 0)
        if sh >= 1 and md >= 1 and lg >= 1: return 'עלייה רחבה בכל הטווחים'
        if sh <= -1 and md <= -1 and lg <= -1: return 'ירידה רחבה בכל הטווחים'
        if sh <= -1 and md + lg >= 2: return 'תיקון בתוך מגמת עלייה'
        if sh >= 1 and md + lg <= -2: return 'התאוששות בתוך מגמת ירידה'
        if sh >= 1 and md <= 0: return 'עלייה קצרה ללא אישור בטווח הבינוני'
        if sh <= -1 and md >= 0: return 'ירידה קצרה ללא אישור בטווח הבינוני'
        return 'דשדוש ללא כיוון ברור'

    def _close_minute(self, t):
        mi = t - t % 60
        if self.minute is None: self.minute = mi; return
        while self.minute < mi:
            m0 = self.minute; end = m0 + 59; i = end % N; p = float(self.px[i]) if self.pt[i] == end else (self.mc[-1] if self.mc else float('nan'))
            ii = np.arange(m0, m0 + 60) % N; ok = self.ft[ii] >= m0; b, s, c = float(self.bv[ii][ok].sum()), float(self.sv[ii][ok].sum()), int(self.tn[ii][ok].sum())
            if p == p: self.mc.append(p); self.mv.append(b + s)
            if mi - m0 <= 120:
                bi = sum(self.bis) / len(self.bis) if self.bis else ''; sp = sum(self.sps) / len(self.sps) if self.sps else ''; self.bis, self.sps = [], []
                try:
                    with open(f'{self.home}/data/collect/micro_1min.csv', 'a', encoding='utf-8') as f: f.write(f'{m0},{p},{b:.6f},{s:.6f},{c},{bi},{sp}\n')
                except Exception:
                    pass
            self.minute = m0 + 60

    def tick(self, now):
        t = int(now)
        with self.lock:
            if self.last is None: return None
            if now - self.last_t > 180:
                # no live trades: do not extend the last price, so forecasts that come due now are dropped instead of being graded on a stale price
                self.tlast = t
                if self.state: self.state = dict(self.state, stale=True, summary='אין עסקאות חיות מעל 3 דקות. התחזיות מושהות ולא נספרות.')
                return self.state
            if self.tlast is None: self.tlast = t - 1
            for s in range(max(self.tlast + 1, t - 900), t + 1): self.px[s % N] = self.last; self.pt[s % N] = s
            self.tlast = t; p = self.last
            self._close_minute(t); self._score(t)
            mc = np.fromiter(self.mc, float);
            if len(mc) < 90: return None
            r = np.diff(np.log(mc[-300:])); s1 = float(np.std(r[-60:], ddof=1)); s5 = float(np.std(r[-5:], ddof=1)); ratio = s5 / s1 if s1 > 0 else 1.
            mv = np.fromiter(self.mv, float); vr = math.log1p(mv[-5:].sum()) - math.log1p(mv[-240:].mean() * 5); hrs = (t % 86400) / 3600.
            f, fl = self._features(t, p, s1, math.log(ratio) if ratio > 0 else 0., vr, hrs); x = np.array([1.] + [f[k] for k in FN])
            H = []
            for h, (sec, step) in HOR.items():
                raw = sig(float(self.w[h] @ x)); b = self.base[h]; q = b + SHRINK * (raw - b); sg = s1 * math.sqrt(sec / 60.); k = self.k[h]; lo, hi = p * math.exp(-k * sg), p * math.exp(k * sg)
                if t >= self.next_s[h]:
                    self.next_s[h] = t - t % step + step; self.P[h].append(dict(t=t, due=t + sec, p0=p, raw=raw, p=q, base=b, low=lo, high=hi, sg=sg, x=[round(float(v), 5) for v in x]))
                s = self._stat(h); d = 'עלייה' if q >= .55 else ('ירידה' if q <= .45 else 'ללא כיוון')
                H.append(dict(h=h, name=HNAME[h], p_up=round(q * 100, 1), dir=d, low=round(lo, 2), high=round(hi, 2), move_pct=round((math.exp(k * sg) - 1) * 100, 3), offline=self.offline.get(h), **s))
            tf = self._trend(p); phase = self._phase(tf); self._events(t, p, f, ratio, tf, mc)
            h24, l24 = float(mc[-1440:].max()), float(mc[-1440:].min()); nb = self.bi if time.time() - self.bi_t < 10 else None
            parts = [f'מצב: {phase}.']
            parts.append(f"תנודתיות {'גבוהה מהרגיל' if ratio >= 1.5 else ('נמוכה מהרגיל' if ratio <= .67 else 'רגילה')} (פי {ratio:.1f}).")
            if abs(f['f5']) >= .15: parts.append(f"ב-5 הדקות האחרונות {'הקונים' if f['f5'] > 0 else 'המוכרים'} מובילים ({abs(f['f5']) * 100:.0f}%).")
            if nb is not None and abs(nb) >= .25: parts.append(f"בספר הפקודות יותר {'ביקוש' if nb > 0 else 'היצע'}.")
            good = [x_['name'] for x_ in H if x_['status'] == 'יתרון מדוד']
            parts.append(f"יש יתרון מדוד בכיוון ל: {', '.join(good)}." if good else 'בכיוון אין כרגע יתרון מוכח באף אופק קצר.')
            mv1 = next(x_ for x_ in H if x_['h'] == '1h')['move_pct']; parts.append(f'הטווח הצפוי לשעה הקרובה (80%): ±{mv1:.2f}%.')
            self.state = dict(t=t, stale=False, price=p, summary=' '.join(parts), phase=phase, horizons=H, tf=tf, vol=dict(ratio=round(ratio, 2), rv1h_pct=round(s1 * math.sqrt(60) * 100, 3)),
                              flow=dict(buy1=round(fl['B1'], 3), sell1=round(fl['S1'], 3), imb1=round(f['f1'] * 100, 1), imb5=round(f['f5'] * 100, 1), buy5=round(fl['B5'], 3), sell5=round(fl['S5'], 3), trades1=int(self._sum(self.tn, t, 60))),
                              book=dict(imb=None if nb is None else round(nb * 100, 1), spread_bp=None if self.spr is None else round(self.spr, 2), bid=self.bid, ask=self.ask),
                              levels=dict(h24=round(h24, 2), l24=round(l24, 2), from_h24_pct=round((p / h24 - 1) * 100, 2), from_l24_pct=round((p / l24 - 1) * 100, 2)), events=list(self.events)[:30], pretrained=self.pretrained)
            self._save(now)
            return self.state

    def _events(self, t, p, f, ratio, tf, mc):
        if ratio >= 2.5: self.ev('vol', f'פרץ תנודתיות: פי {ratio:.1f} מהשעה האחרונה', False, 900)
        for nm, tt in (('r1m', 'דקה'), ('r5m', '5 דקות')):
            z = f[nm]
            if abs(z) >= 3.5: self.ev('sharp' + nm, f"תנועה חדה ב{tt}: {'עלייה' if z > 0 else 'ירידה'} ({abs(z):.1f} סטיות תקן)", abs(z) >= 4, 300)
        self.prev_f5.append(f['f5'])
        if len(self.prev_f5) == 300 and abs(f['f5']) > .3 and abs(self.prev_f5[0]) > .3 and f['f5'] * self.prev_f5[0] < 0: self.ev('flow', f"היפוך זרימה: {'מוכרים לקונים' if f['f5'] > 0 else 'קונים למוכרים'}", False, 600)
        if abs(f['bi']) > .5:
            if self.book_t == 0: self.book_t = t
            elif t - self.book_t >= 30: self.ev('book', f"לחץ {'ביקוש' if f['bi'] > 0 else 'היצע'} מתמשך בספר הפקודות", False, 900)
        else: self.book_t = 0
        for x in tf:
            k = x['tf']; s = x.get('state')
            if k not in ('15m', '1h', '4h', '1d') or s is None: continue
            o = self.tf_state.get(k)
            if o is None: self.tf_state[k] = s; continue
            if s == o: self.tf_pend.pop(k, None); continue
            a = self.tf_pend.get(k)
            if not a or a[0] != s: self.tf_pend[k] = (s, t); continue
            if t - a[1] >= 30:
                self.tf_state[k] = s; self.tf_pend.pop(k, None); self.ev('tf' + k, f'שינוי מגמה ב-{k}: {o} ← {s}', k in ('4h', '1d'), 1800)
        d = mc[-1440:]
        if len(d) == 1440:
            if p > d.max(): self.ev('h24', f'שבירת שיא 24 שעות: {p:,.0f}$', False, 3600)
            if p < d.min(): self.ev('l24', f'שבירת שפל 24 שעות: {p:,.0f}$', False, 3600)
        e = self.ext
        fn = (e.get('funding_now') or {}).get('binance')
        if fn is not None and abs(fn) >= 30: self.ev('fund', f"מימון קיצוני: {fn:.1f}% שנתי ({'לונגים משלמים' if fn > 0 else 'שורטים משלמים'})", True, 28800)
        oi = e.get('oi_1h_pct')
        if oi is not None and abs(oi) >= 3: self.ev('oi', f"קפיצה בפוזיציות הפתוחות: {oi:+.1f}% בשעה", False, 3600)


def _shift(a, k):
    o = np.full(len(a), np.nan)
    if k > 0: o[k:] = a[:-k]
    elif k < 0: o[:k] = a[-k:]
    return o


def _roll_sum(a, w):
    a = np.nan_to_num(a); c = np.cumsum(np.r_[0., a]); o = c[w:] - c[:-w]
    return np.r_[np.full(w - 1, np.nan), o]


def _roll_mean(a, w):
    return _roll_sum(a, w) / w


def _roll_std(a, w, mp):
    x = np.nan_to_num(a); c1 = np.cumsum(np.r_[0., x]); c2 = np.cumsum(np.r_[0., x * x]); nn = np.cumsum(np.r_[0., ~np.isnan(a)])
    idx = np.arange(1, len(a) + 1); lo = np.maximum(idx - w, 0); n = nn[idx] - nn[lo]; s1 = c1[idx] - c1[lo]; s2 = c2[idx] - c2[lo]
    with np.errstate(invalid='ignore', divide='ignore'):
        v = (s2 - s1 * s1 / n) / (n - 1)
    v = np.where(n >= mp, np.sqrt(np.maximum(v, 0)), np.nan)
    return v
