"""V0.11 stage 2, batch S2F: B7.5-4h, a second 80% band for the next 4 hours, written down forward beside R53 (enforce.band_pid: off | shadow; there is no
'on'). Weight 0: no plan, target, order, limit, lesson or alert reads anything this module computes (tests/test_v011_s2f.py looks for a reader).

What it is. The conformal PID band with a scorecaster of the V0.11 research (research_V0.11/PREREG.md B7.5, b7_forecasts._pid; Angelopoulos, Candes and
Tibshirani 2023), ported unchanged. Every hour: z = the next 4 hours' move over (the EWMA volatility x 2); c, q10, q90 = quantiles of the last 365 days' closed z
(R53's recipe); the band is c -+ q, where q follows the misses: a tracker with step ETA, an integrator, and a regression of |z - c| on the volatility, the last
three closed misses and the weekend. A miss counts only once its 4 hours have closed.

What the research found (in sample, L1). It was V0.11's only statistical pass, and it held at one of the four 4-hour phases (origins 00, 04, .. UTC). At the other
three, and pooled over the four, it failed: misses still come together and the interval score is 0.3% better than R53's. The chance that forward data settle it is
3% to 12% (pooled). So this log is forward-descriptive: it can show, it cannot approve.

What is scored (PREREG-2, decision O2 (b)): the interval score of the 80% band against R53's at the same origins, pooled over the four phases (hour of the origin
modulo 4). Each phase, the coverage and P(miss after miss) are descriptive. A band enters the log only when it was written within LATE_S of its origin, before
its outcome could be known; a band that was not written in time is counted as missing and never filled in later.

This log is the bot's own. It is not the research vault's record vault_2026_B7_5-4h, which starts only after a dated amendment of PREREG.md section 28 (O1 (b)).

Files (data/bandpid/, a folder of its own: the age of data/ranges is how the bot knows that R53's log is alive): log.jsonl, one row per origin when it is written;
scores.jsonl, one row when its 4 hours closed. Nothing here trades, reads a key or opens the network."""
import bisect, collections, hashlib, json, math, os, time
import numpy as np, pandas as pd

H = 4                           # the horizon, in hours; also the number of phases
ALPHA = .2
SPEC = dict(name='B7.5-4h', model='conformal PID with scorecaster on R53 standardized 4-hour moves', horizon_h=H, alpha=ALPHA, lam=.94, var0=500, pool_h=8760, min_pool=2000, warm_h=2880,
            eta=.005 / (2 * math.exp(-.5 * 1.2815515655446004 ** 2) / math.sqrt(2 * math.pi)), KI=10., T=93006, refit=24, min_pairs=1000, ridge=1e-8,
            score='interval score of the 80% band (log return), against R53 at the same origins, pooled over the 4 four-hour phases (PREREG-2 O2 (b))')
SPEC_ID = hashlib.sha256(json.dumps(SPEC, sort_keys=True).encode()).hexdigest()[:12]
CSAT = 2 / math.pi * (math.ceil(SPEC['KI'] * math.log(SPEC['T'])) - 1 / math.log(SPEC['T']))
LATE_S = 900.                   # a band written later than this after its origin is not a forward record (policy.PARAMS band_pid.late_s)
FIRST = pd.Timestamp('2016-01-01', tz='UTC')          # the research's first hour: the tracker is warmed on the same hours
# the research's numbers, pooled over the phases (research_V0.11/RESULTS.md 2.8; in sample)
RESEARCH = dict(label='מחקר (בתוך המדגם)', windows={'2018-2021': dict(n=34731, is_pid=.0563, is_r53=.0565, vs_pct=-.30, pmm=.202), '2022 עד 8.12.2025': dict(n=34509, is_pid=.0382, is_r53=.0383, vs_pct=-.27, pmm=.224)},
                phases='עבר רק בפאזה של 00 UTC. נכשל בפאזות 01, 02 ו-03 ובאיחוד של ארבעתן', power='3% עד 12%')
NOTE = ('תיעוד קדימה בלבד, משקל 0 בכל החלטה: הבוט לא קורא את הפס הזה בשום מקום. במחקר הוא עבר רק באחת מארבע הפאזות ונכשל באיחוד שלהן, והסיכוי שהנתונים קדימה '
        'יכריעו הוא 3% עד 12%. לכן זה תיאור ולא ראיה, ואף הצעה לא תיכתב ממנו.')


def _q(srt, p):
    """the p quantile of a sorted list (linear, as numpy)"""
    x = p * (len(srt) - 1); i = int(x); return srt[i] if i + 1 >= len(srt) else srt[i] + (x - i) * (srt[i + 1] - srt[i])


def interval_score(y, lo, hi, a=ALPHA): return (hi - lo) + 2 / a * max(lo - y, 0.) + 2 / a * max(y - hi, 0.)


class Pid4:
    """the forecaster, one closed hour at a time: step(close, weekend) -> the band of this origin (c, q, q10, q90 in units of z, sig = the volatility of 4 hours), or
    None while the pool is short. The first SPEC['var0'] returns seed the volatility, so warm() takes the history at once."""

    def __init__(self):
        self.i = -1; self.c0 = None; self.s2 = None; self.r = collections.deque(maxlen=H + 1); self.sg = collections.deque(maxlen=H + 4); self.z = collections.deque(); self.srt = []; self.zq = collections.deque()
        self.pend = collections.deque(); self.qt = None; self.E = 0.; self.nup = 0; self.integ = 0.; self.m = (0., 0., 0.); self.XX = np.zeros((6, 6)); self.Xy = np.zeros(6); self.beta = np.zeros(6); self.active = False; self.npairs = 0

    def warm(self, closes, weekend):
        c = np.asarray(closes, float); r = np.r_[0., np.diff(np.log(c))]; self.s2 = float(np.var(r[:SPEC['var0']])); o = None
        for x, w in zip(c.tolist(), weekend): o = self.step(x, w)
        return o

    def _close(self, p, z):
        """the 4 hours of origin p closed with the standardized move z: its miss, then the regression's pair"""
        if p['q'] is None: return
        s = abs(z - p['c']); err = 1. if s > p['q'] else 0.; self.qt += SPEC['eta'] * (err - ALPHA); self.E += err - ALPHA; self.nup += 1
        lim = math.pi / 2 * .999; self.integ = SPEC['KI'] * math.tan(min(lim, max(-lim, self.E * math.log(self.nup + 1.) / (CSAT * (self.nup + 1.))))); self.m = (err, self.m[0], self.m[1])
        x = p['x']; self.Xy += x * s; self.XX += np.outer(x, x); self.npairs += 1
        if self.npairs >= SPEC['min_pairs'] and (self.npairs % SPEC['refit'] == 0 or not self.active):
            self.beta = np.linalg.solve(self.XX + SPEC['ridge'] * np.eye(6), self.Xy)
            if not self.active: self.qt -= float(self.XX[0] @ self.beta) / self.npairs; self.active = True

    def step(self, close, weekend):
        self.i += 1; i = self.i; r = 0. if self.c0 is None else math.log(close / self.c0); self.c0 = close
        self.s2 = SPEC['lam'] * self.s2 + (1 - SPEC['lam']) * r * r; self.r.append(r); self.sg.append(math.sqrt(self.s2)); z = None
        if i >= H and self.sg[-1 - H] > 0: z = math.fsum(list(self.r)[-H:]) / (self.sg[-1 - H] * math.sqrt(H))          # the move that started 4 hours ago
        if i >= H: self.zq.append(z)
        # the pool: a sample enters two hours after it closed and leaves 365 days later (the research's purge)
        if len(self.zq) > 2:
            v = self.zq.popleft(); self.z.append(v)
            if v is not None: bisect.insort(self.srt, v)
        if len(self.z) > SPEC['pool_h']:
            v = self.z.popleft()
            if v is not None: del self.srt[bisect.bisect_left(self.srt, v)]
        while self.pend and self.pend[0]['i'] + H <= i:
            p = self.pend.popleft()
            if z is not None: self._close(p, z)
        if i < SPEC['warm_h']: return None
        sg = self.sg[-1]; x = np.array([1., 100. * sg, *self.m, 1. if weekend else 0.]); o = dict(i=i, x=x, q=None, c=None)
        if len(self.srt) >= SPEC['min_pool'] and sg > 0:
            a, c, b = _q(self.srt, .1), _q(self.srt, .5), _q(self.srt, .9)
            if self.qt is None: self.qt = (b - a) / 2
            o.update(c=c, q=max(0., self.qt + self.integ + (float(x @ self.beta) if self.active else 0.)), q10=a, q90=b, sig=sg * math.sqrt(H))
        self.pend.append(o); return o if o['q'] is not None else None


def grid(m):
    """the closes of the complete hours of a minute frame (its index = the start of each minute), labelled by the moment each hour ended; an hour without a trade
    carries the close before it"""
    ix = m.index if m.index.tz is not None else m.index.tz_localize('UTC'); end = ix[-1] + pd.Timedelta(minutes=1)
    s = pd.Series(np.asarray(m.close.values, float), index=ix).resample('1h').last().ffill(); s.index = s.index + pd.Timedelta(hours=1); return s[s.index <= end]


def _rows(p):
    out = []
    try:
        with open(p, encoding='utf-8') as f:
            for ln in f:
                try: out.append(json.loads(ln))
                except Exception: pass
    except OSError: pass
    return out


def _iso(t): return pd.Timestamp(t).strftime('%Y-%m-%d %H:%M')


class Log:
    def __init__(self, home, clock=time.time, late_s=LATE_S):
        self.late_s = float(late_s)
        self.dir = os.path.join(home, 'data', 'bandpid'); os.makedirs(self.dir, exist_ok=True); self.p = os.path.join(self.dir, 'log.jsonl'); self.ps = os.path.join(self.dir, 'scores.jsonl'); self.clock = clock
        self.f = None; self.last = None; self.now = None; self.open = {}; self.t0 = None; self.wrote = None

    def _append(self, p, rows):
        with open(p, 'a', encoding='utf-8') as f: f.write(''.join(json.dumps(r) + '\n' for r in rows))

    def tick(self, m):
        """after each new hour: the hours that closed since the last call go through the forecaster in their order, the bands whose 4 hours closed are scored, and the
        band of the newest origin is written. m: the bot's minutes (the first call warms the tracker on all of them). Returns the row written, or None."""
        g = grid(m if self.f is None else m.iloc[-60 * 24 * 40:])
        if self.f is None:
            g = g[g.index >= FIRST]
            if len(g) < SPEC['warm_h'] + SPEC['pool_h'] // 4: return None
            f = Pid4(); o = f.warm(g.values, (g.index.dayofweek >= 5).tolist()); self.f = f; self.t0 = _iso(g.index[0]); done = {r['t'] for r in _rows(self.ps)}; L = _rows(self.p); self.open = {r['t']: r for r in L if r['t'] not in done}; self.wrote = L[-1]['t'] if L else None
        else:
            if g.index[0] > self.last + pd.Timedelta(hours=1): self.f = None; return self.tick(m)          # a hole longer than the minutes at hand: again from the history
            n = g[g.index > self.last]
            if not len(n): return None
            o = None
            for t, x in n.items(): o = self.f.step(float(x), t.dayofweek >= 5)
        self.last = g.index[-1]; self._score(g); t = _iso(self.last); late = float(self.clock()) - self.last.timestamp()
        if o is None: return None
        px = float(g.iloc[-1]); P = lambda v: round(px * math.exp(v * o['sig']), 2)
        r = dict(t=t, phase=self.last.hour % H, px=round(px, 2), late_s=round(late), sig=round(o['sig'], 8), pid=[P(o['c'] - o['q']), P(o['c'] + o['q'])], r53=[P(o['q10']), P(o['q90'])], spec=SPEC_ID, start=self.t0)
        self.now = r
        if not 0 <= late <= self.late_s or (self.wrote is not None and t <= self.wrote): return None          # not a forward record: shown, never logged
        self._append(self.p, [r]); self.open[t] = r; self.wrote = t; return r

    def _score(self, g):
        out = []
        for t in sorted(self.open):
            r = self.open[t]; e = pd.Timestamp(t, tz='UTC') + pd.Timedelta(hours=H)
            if e > self.last: continue
            del self.open[t]
            if e not in g.index: continue                       # closed while the bot was off, longer ago than the minutes at hand
            y = math.log(float(g[e]) / r['px']); s = dict(t=t, phase=r['phase'], y=round(y, 8))
            for k in ('pid', 'r53'): lo, hi = (math.log(v / r['px']) for v in r[k]); s['is_' + k] = round(interval_score(y, lo, hi), 8); s['miss_' + k] = int(y < lo or y > hi)
            out.append(s)
        if out: self._append(self.ps, out)

    def view(self):
        S = _rows(self.ps); L = _rows(self.p); a = card(S); a.update(ok=True, mode='shadow', now=self.now, waiting=len(L) - len(S), first=L[0]['t'] if L else None, last=L[-1]['t'] if L else None, spec=SPEC_ID, research=RESEARCH, note=NOTE, weight=0)
        if L:          # every hour since the first row, up to the last one whose time to be written has passed
            t0 = pd.Timestamp(L[0]['t'], tz='UTC'); end = max(pd.Timestamp(L[-1]['t'], tz='UTC'), pd.Timestamp(float(self.clock()) - self.late_s, unit='s', tz='UTC').floor('1h')); a['missing'] = int((end - t0) / pd.Timedelta(hours=1)) + 1 - len(L)
        return a


def _part(S):
    if not S: return dict(n=0)
    p, q = (float(np.mean([r[k] for r in S])) for k in ('is_pid', 'is_r53')); o = dict(n=len(S), is_pid=round(p, 5), is_r53=round(q, 5), vs_pct=round((p / q - 1) * 100, 2) if q > 0 else None)
    T = {r['t']: r for r in S}; D = pd.Timedelta(hours=H); nx = {t: T.get(_iso(pd.Timestamp(t) + D)) for t in T}          # each phase is a chain of its own: the band after this one starts when this one closed
    for k in ('pid', 'r53'):
        o['cover_' + k] = round((1 - float(np.mean([r['miss_' + k] for r in S]))) * 100, 1); a = [nx[t]['miss_' + k] for t, r in T.items() if r['miss_' + k] and nx[t]]; o['pmm_' + k] = round(float(np.mean(a)) * 100, 1) if a else None; o['nmm_' + k] = len(a)
    return o


def card(S):
    """the forward score so far: pooled over the phases (the registered endpoint) and each phase (descriptive)"""
    return dict(pooled=_part(S), phases=[dict(_part([r for r in S if r['phase'] == p]), phase=p) for p in range(H)], days=len({r['t'][:10] for r in S}))
