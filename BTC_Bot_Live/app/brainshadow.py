"""8.2: the continuous brain, in shadow only. Every hour it looks for the 200 most similar past hours (7 known-before features plus the hour
and the weekday, from 2016 up to 30 days ago), and plans from them: a buy limit at the analogs' 25th-percentile low of the next 4 hours,
a target at their median high, and an exit after 4 hours. It trades (on paper) only when the analogs' own result after costs is above zero.
This is the rule of the pre-registered test R4 (14ז), which failed on 2022+ history; it runs here so that the live result is measured too,
as one family of the closed loop. It never sends an order."""
import json, os, threading, time
import numpy as np, pandas as pd

K = 200; WIN = 4; COST = .003; EPS = .0005; GAP_D = 30


def features(h):
    """h: hourly bars (open, high, low, close), UTC index. Features known at the open of each hour."""
    lr = np.log(h.close).diff(); f = pd.DataFrame(index=h.index)
    f['v7'] = lr.rolling(168).std(); f['v1'] = lr.rolling(24).std()
    f['m7'] = h.close / h.close.rolling(168).mean() - 1; f['m30'] = h.close / h.close.rolling(720).mean() - 1
    mx = h.high.rolling(168).max(); mn = h.low.rolling(168).min(); f['pos'] = (h.close - mn) / (mx - mn)
    f = f.shift(1)
    f['hs'] = np.sin(2 * np.pi * h.index.hour / 24); f['hc'] = np.cos(2 * np.pi * h.index.hour / 24)
    f['ws'] = np.sin(2 * np.pi * h.index.dayofweek / 7); f['wc'] = np.cos(2 * np.pi * h.index.dayofweek / 7)
    return f


def outcomes(h):
    """For every hour: the next WIN one-hour sub-bars' lows and highs and the close at the end, relative to the hour's open."""
    O = h.open.values; H = h.high.values; L = h.low.values; C = h.close.values; n = len(h); idx = np.arange(max(0, n - WIN + 1))
    SL = np.full((n, WIN), np.nan); SH = np.full((n, WIN), np.nan); SC = np.full(n, np.nan)
    if len(idx):
        for j in range(WIN): SL[idx, j] = L[idx + j] / O[idx] - 1; SH[idx, j] = H[idx + j] / O[idx] - 1
        SC[idx] = C[idx + WIN - 1] / O[idx] - 1
    return SL, SH, SC


def plan_net(SL, SH, SC, a, b):
    """Net result of 'buy at a, target b, exit at the window close' on each row (a < 0 and b relative to the window open)."""
    k = SL.shape[0]; out = np.full(k, np.nan); fill = SL <= a - EPS; fi = np.where(fill.any(1), fill.argmax(1), -1)
    for j in range(WIN):
        sel = fi == j
        if not sel.any(): continue
        later = SH[sel, j + 1:]; hit = (later >= b + EPS).any(1) if later.shape[1] else np.zeros(sel.sum(), bool)
        ex = np.where(hit, b, SC[sel]); out[sel] = (1 + ex) * (1 - COST) / ((1 + a) * (1 + COST)) - 1
    out[fi < 0] = 0.
    return out


class Brain:
    def __init__(self, home, log=None, clock=time.time, cash=1000.):
        self.home = home; self.path = f'{home}/state/brain_shadow.json'; self.log = log or (lambda *a: None); self.clock = clock; self.lock = threading.Lock()
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('cash', cash), ('start', cash), ('pos', None), ('plan', None), ('trades', []), ('equity', []), ('last_hour', None), ('plans', 0), ('skipped', 0)):
            self.st.setdefault(k, v)
        self.F = self.SL = self.SH = self.SC = None; self.idx = None; self.mu = self.sd = None

    def save(self):
        s = json.dumps(self.st, ensure_ascii=False, default=str); open(self.path + '.tmp', 'w', encoding='utf-8').write(s); os.replace(self.path + '.tmp', self.path)

    def load_pool(self, h):
        """Features and outcomes of every past hour (rebuilt when new hours arrive; about 95 000 hours from 2016, a few MB)."""
        h = h[h.index >= '2015-10-01']; self.F = features(h); self.SL, self.SH, self.SC = outcomes(h); self.idx = h.index
        ok = (self.F.index >= '2016-01-01'); X = self.F[ok].values; self.mu = np.nanmean(X, 0); self.sd = np.nanstd(X, 0); self.sd[self.sd == 0] = 1.

    def make_plan(self, t):
        """The plan for the hour that opens at t, from the 200 most similar hours up to 30 days before it."""
        if self.F is None or t not in self.F.index: return None
        x = self.F.loc[t].values
        if not np.all(np.isfinite(x)): return None
        cut = t - pd.Timedelta(days=GAP_D); m = (self.idx >= pd.Timestamp('2016-01-01', tz='UTC')) & (self.idx < cut) & np.all(np.isfinite(self.F.values), 1) & np.isfinite(self.SC)
        P = np.where(m)[0]
        if len(P) < K: return None
        Z = (self.F.values[P] - self.mu) / self.sd; z = (x - self.mu) / self.sd; dist = np.nansum((Z - z) ** 2, 1); nn = P[np.argpartition(dist, K)[:K]]
        lowmin = np.nanmin(self.SL[nn], 1); highmax = np.nanmax(self.SH[nn], 1)
        a = float(np.quantile(lowmin, .25)); b = float(np.median(highmax)); exp = float(np.nanmean(plan_net(self.SL[nn], self.SH[nn], self.SC[nn], a, b)))
        return dict(t=str(t), a=round(a, 5), b=round(b, 5), exp_pct=round(exp * 100, 3), trade=bool(exp > 0 and b > a), analogs=K)

    def step(self, h):
        """h: hourly bars up to now (the last row may be the hour in progress). Resolves the open window with completed hours, then plans
        the new hour when flat. Returns events."""
        ev = []
        with self.lock:
            done = h.iloc[:-1] if len(h) > 1 else h.iloc[:0]                                   # completed hours only
            if not len(done): return ev
            last = str(done.index[-1])
            if self.st['last_hour'] == last: return ev
            self.st['last_hour'] = last
            p = self.st['pos']
            if p:                                                                              # walk the completed hours of the window
                t0 = pd.Timestamp(p['t']); W = done[(done.index >= t0)].iloc[:WIN]; O = p['open']
                for j, (tt, r) in enumerate(W.iterrows()):
                    if j < p.get('seen', 0): continue
                    p['seen'] = j + 1
                    if not p.get('filled') and r.low / O - 1 <= p['a'] - EPS:
                        p['filled'] = True; p['fill_j'] = j; p['entry'] = O * (1 + p['a']); ev.append(('fill', p['entry']))
                    elif p.get('filled') and j > p.get('fill_j', 99) and r.high / O - 1 >= p['b'] + EPS:
                        self._close(p, O * (1 + p['b']), 'יעד', str(tt)); ev.append(('target', O * (1 + p['b']))); p = None; break
                if p and p.get('seen', 0) >= WIN:
                    if p.get('filled'): self._close(p, float(W.close.iloc[-1]), 'סוף חלון', str(W.index[-1])); ev.append(('exit', float(W.close.iloc[-1])))
                    else: self.st['trades'].append(dict(t=p['t'], result='לא התמלא', pnl=0.)); ev.append(('nofill', None))
                    p = None
                self.st['pos'] = p
            if self.st['pos'] is None and len(h):
                t = h.index[-1]
                try:
                    if self.F is None or t not in self.F.index: self.load_pool(h)
                    pl = self.make_plan(t)
                except Exception as e: pl = None; self.log('brain shadow', f'{type(e).__name__}: {e}')
                self.st['plan'] = pl; self.st['plans'] += 1
                if pl and pl['trade']: self.st['pos'] = dict(t=str(t), open=float(h.open.iloc[-1]), a=pl['a'], b=pl['b'], exp_pct=pl['exp_pct'], seen=0, filled=False); ev.append(('plan', pl))
                else: self.st['skipped'] += 1
            px = float(h.close.iloc[-1]); v = self.value(px); self.st['equity'].append([last, round(v, 4)]); self.st['equity'] = self.st['equity'][-3000:]
            self.st['trades'] = self.st['trades'][-500:]; self.save()
        return ev

    def _close(self, p, px, why, t):
        net = px * (1 - COST) / (p['entry'] * (1 + COST)) - 1; self.st['cash'] *= (1 + net)
        self.st['trades'].append(dict(t=p['t'], exit_t=t, entry=round(p['entry'], 2), exit=round(px, 2), result=why, pnl=round(net, 6), exp_pct=p.get('exp_pct')))

    def value(self, px):
        p = self.st['pos']
        if p and p.get('filled'): return self.st['cash'] * (px * (1 - COST)) / (p['entry'] * (1 + COST))
        return self.st['cash']

    def view(self):
        with self.lock:
            tr = [x for x in self.st['trades'] if x.get('result') != 'לא התמלא']; pn = [x['pnl'] for x in tr]
            n = len(pn); mean = sum(pn) / n if n else None; sd = (sum((x - mean) ** 2 for x in pn) / (n - 1)) ** .5 if n > 1 else None
            return dict(value=round(self.st['equity'][-1][1], 2) if self.st['equity'] else self.st['cash'],
                        start=self.st['start'], plan=self.st['plan'], pos=self.st['pos'], plans=self.st['plans'], skipped=self.st['skipped'], trades=n,
                        wins=sum(1 for x in pn if x > 0), mean_pct=None if mean is None else round(mean * 100, 3), t=None if not sd else round(mean / sd * n ** .5, 2),
                        recent=self.st['trades'][-30:][::-1], equity=self.st['equity'][-500:], test='R4 (14ז) נכשל על 2022 ואילך: רץ בצל כדי למדוד גם בזמן אמת')
