"""9.0 shared code: hourly features, path / direction / plan labels (numba), the six plans. Used by the research (r11_12.py) and copied
into the bot as app/pathmodel.py so the live engine and the research are the same code."""
import math
import numpy as np, pandas as pd
from numba import njit

PLANS = [(.005, .01, .015), (.005, .02, .02), (.01, .01, .02), (.01, .02, .02), (.02, .02, .03), (.02, .03, .03)]
TF, TH = 12, 48
PATHS = [(.01, 24), (.02, 48)]
DIRS = [4, 24]


def hourly(m):
    return m.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'volume': 'sum'}).dropna()


def features(h):
    c = h.close; lr = np.log(c).diff(); f = pd.DataFrame(index=h.index)
    for k in (1, 4, 24, 72, 168): f[f'r{k}'] = np.log(c / c.shift(k))
    f['v24'] = lr.rolling(24).std(); f['v168'] = lr.rolling(168).std(); f['vr'] = f.v24 / f.v168
    for k in (24, 168):
        mx = h.high.rolling(k).max(); mn = h.low.rolling(k).min(); f[f'pos{k}'] = (c - mn) / (mx - mn); f[f'ma{k}'] = c / c.rolling(k).mean() - 1
    f['vol'] = np.log((h.volume.rolling(24).mean() + 1e-9) / (h.volume.rolling(168).mean() + 1e-9))
    f = f.shift(1)                                                     # known at the open of the hour
    f['hs'] = np.sin(2 * np.pi * h.index.hour / 24); f['hc'] = np.cos(2 * np.pi * h.index.hour / 24)
    f['ws'] = np.sin(2 * np.pi * h.index.dayofweek / 7); f['wc'] = np.cos(2 * np.pi * h.index.dayofweek / 7)
    return f.replace([np.inf, -np.inf], np.nan)


@njit(cache=True)
def path_label(O, H, L, b, T):
    n = len(O); y = np.full(n, -1.)
    for i in range(n - T):
        up = O[i] * (1 + b); dn = O[i] * (1 - b)
        for j in range(i, i + T):
            hu = H[j] >= up; hd = L[j] <= dn
            if hu and hd: break                                        # both in one hour: unknown order, left out
            if hu: y[i] = 1.; break
            if hd: y[i] = 0.; break
    return y


@njit(cache=True)
def plan_label(O, H, L, C, off, tp, sl, Tf, Th, fee, slip):
    """Class (0 no fill, 1 target, 2 stop, 3 timeout), net result, and the hour index when the plan ends."""
    n = len(O); cls = np.full(n, -1); pnl = np.zeros(n); end = np.zeros(n, np.int64)
    for i in range(n - Tf - Th - 1):
        e = O[i] * (1 - off); fi = -1
        for j in range(i, i + Tf):
            if L[j] <= e: fi = j; break
        if fi < 0: cls[i] = 0; pnl[i] = 0.; end[i] = i + Tf; continue
        t_ = e * (1 + tp); s_ = e * (1 - sl); done = False
        for j in range(fi, fi + Th):
            if L[j] <= s_: cls[i] = 2; pnl[i] = (1 - sl) * (1 - slip) * (1 - fee) / (1 + fee) - 1; end[i] = j; done = True; break
            if j > fi and H[j] >= t_: cls[i] = 1; pnl[i] = (1 + tp) * (1 - fee) / (1 + fee) - 1; end[i] = j; done = True; break
        if not done:
            k = fi + Th - 1; cls[i] = 3; pnl[i] = C[k] / e * (1 - fee) / (1 + fee) - 1; end[i] = k
    return cls, pnl, end


def dir_label(O, C, h):
    n = len(O); y = np.full(n, np.nan); y[:n - h + 1] = (C[h - 1:] > O[:n - h + 1]).astype(float); return y


# ---- 9.2: the richer features and the two-model mean of research_9.2 (R12e). The same function serves the research and the live engine.
RICH_ON = ('mvrv', 'adr', 'hash')
RICH_MIN = 900                                                         # hours of history the rich features need


def onchain_frame(cm):
    """cm: the daily Coin Metrics frame (index = day, UTC). The three on-chain features of R12e that the free live source also has (exchange
    flows are not in it, so they are left out of the live model). A day's value is usable from two days after that day."""
    a = cm.AdrActCnt.astype(float); hs = cm.HashRate.astype(float)
    oc = pd.DataFrame(dict(mvrv=cm.CapMVRVCur.astype(float), adr=np.log(a.rolling(7).mean() / a.rolling(30).mean()), hash=np.log(hs.rolling(7).mean() / hs.rolling(30).mean())))
    oc.index = oc.index + pd.Timedelta(days=2); return oc.replace([np.inf, -np.inf], np.nan)


def features_rich(h, oc=None, ath0=0.):
    """The 17 features of 9.0 and 14 more (11 from price and volume, 3 on-chain). ath0: the highest close before the first row of h (the live engine passes a window, not all history)."""
    F = features(h); c = h.close; lr = np.log(c).diff()
    F['r336'] = np.log(c / c.shift(336)).shift(1); F['r720'] = np.log(c / c.shift(720)).shift(1)
    F['pk24'] = np.sqrt((np.log(h.high / h.low) ** 2).rolling(24).mean() / (4 * math.log(2))).shift(1); F['vov'] = F.v24.rolling(168).std() / F.v24.rolling(168).mean()
    F['volz'] = ((h.volume - h.volume.rolling(168).mean()) / h.volume.rolling(168).std()).shift(1)
    mx = h.high.rolling(720).max(); mn = h.low.rolling(720).min(); F['pos720'] = ((c - mn) / (mx - mn)).shift(1); F['hi30'] = (c / mx - 1).shift(1); F['lo30'] = (c / mn - 1).shift(1)
    F['ath'] = (c / np.maximum(c.cummax(), ath0) - 1).shift(1); F['up24'] = (lr > 0).rolling(24).sum().shift(1); F['dom'] = h.index.day
    for k in RICH_ON: F[k] = oc[k].reindex(h.index, method='ffill').values if oc is not None and k in oc else np.nan
    return F.replace([np.inf, -np.inf], np.nan)


def fit2(X, y, max_iter=150):
    """The two models of R12e: the same gradient boosting as 9.0, and a logistic regression on standardized features. The forecast is their mean."""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.impute import SimpleImputer
    keep = ~np.all(np.isnan(X), 0)                                     # a feature with no value at all (no on-chain file) is left out of both models
    g1 = HistGradientBoostingClassifier(max_iter=max_iter, learning_rate=.05, max_leaf_nodes=15, l2_regularization=1., min_samples_leaf=200, random_state=0).fit(X[:, keep], y)
    g2 = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(C=.1, max_iter=300)).fit(X[:, keep], y)
    return dict(hgb=g1, lr=g2, keep=keep)


def predict2(M2, X): X = X[:, M2['keep']]; return (M2['hgb'].predict_proba(X)[:, 1] + M2['lr'].predict_proba(X)[:, 1]) / 2


def hgb(multi=False):
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(max_iter=150, learning_rate=.05, max_leaf_nodes=15, l2_regularization=1., min_samples_leaf=200, random_state=0)


# ======================================================================================================================================
# 9.0: the live engine on top of the research code above. Every hour: the chance of each path (+b before -b), of each direction (up after
# h hours), and the expected value of six limit plans (buy below, target, stop). Every forecast is written before its outcome and graded
# when its time comes (Brier against the base rate), so the page always shows whether the engine knows anything. A planner places the best
# plan on PAPER (3 slots), in two accounts: one that obeys the lessons and one that does not, so the lessons themselves are measured.
# Lessons: for each plan and each market cell (volatility third x trend sign x 6-hour block) the whole history says whether the plan lost
# there (t <= -2 on daily means): "do not place then". A lesson is watched after it is adopted and retired when the trades it blocked
# would have made money. Regret: for every hour, what the best of the six plans would have made, against what was chosen.
# The pre-registered tests of this design (research_9.0: R11, R12, R12d, R16) did NOT pass at a 0.25% fee, so nothing here sends an order.
import json, os, pickle, threading, time, math
import harvest as HV

FEE_DEF = .0025; SLIP = .0005; EV_MIN = .0005; SLOTS = 3
RESEARCH = {'path0': dict(bss=-.46, t=-1.33), 'path1': dict(bss=-2.22, t=-3.57), 'dir0': dict(bss=.36, t=2.18), 'dir1': dict(bss=-.53, t=-1.52), 'dir0e': dict(bss=.49, t=3.37)}
NAMES = {'path0': 'מגיע ל-‎+1% לפני ‎-1% (24 שעות)', 'path1': 'מגיע ל-‎+2% לפני ‎-2% (48 שעות)', 'dir0': 'גבוה יותר בעוד 4 שעות', 'dir1': 'גבוה יותר בעוד 24 שעות', 'dir0e': 'גבוה יותר בעוד 4 שעות (המודל העשיר, 9.2)'}


def cell_of(v24, r168, hour, vt):
    return f"{int(np.searchsorted(vt, v24))}{int(r168 > 0)}{int(hour // 6)}"


CELL_HE = (['תנודתיות נמוכה', 'תנודתיות בינונית', 'תנודתיות גבוהה'], ['מגמת שבוע יורדת', 'מגמת שבוע עולה'], ['00-06', '06-12', '12-18', '18-24'])
def cell_text(c): return f"{CELL_HE[0][int(c[0])]}, {CELL_HE[1][int(c[1])]}, שעות {CELL_HE[2][int(c[2])]} UTC"


def resolve(p, bars):
    """A plan against the completed hours since it was placed. bars: [(t, o, h, l, c)] from the plan's own hour on.
    Same rules as plan_label: the buy rests TF hours; a stop and a target in one hour = the stop; no target in the fill hour."""
    e = p['o'] * (1 - p['off']); fee = p['fee']; fi = None
    for j, b in enumerate(bars[:TF]):
        if b[3] <= e: fi = j; break
    if fi is None: return dict(status='nofill', pnl=0., end=bars[TF - 1][0]) if len(bars) >= TF else dict(status='open', filled=False)
    tg = e * (1 + p['tp']); st = e * (1 - p['sl'])
    for j in range(fi, min(len(bars), fi + TH)):
        b = bars[j]
        if b[3] <= st: return dict(status='stop', pnl=(1 - p['sl']) * (1 - SLIP) * (1 - fee) / (1 + fee) - 1, end=b[0], entry=e)
        if j > fi and b[2] >= tg: return dict(status='target', pnl=(1 + p['tp']) * (1 - fee) / (1 + fee) - 1, end=b[0], entry=e)
    if len(bars) >= fi + TH: b = bars[fi + TH - 1]; return dict(status='timeout', pnl=b[4] / e * (1 - fee) / (1 + fee) - 1, end=b[0], entry=e)
    return dict(status='open', filled=True, entry=e)


def train(h, fee=FEE_DEF, scale=1., until=None, oc=None):
    """All the models from the hourly history (to 72 hours before `until`), the base rates, each plan's mean result per outcome, the
    volatility thirds, and the lesson table of the whole history. scale < 1 (short memory): every 2nd or 4th hour and fewer trees."""
    F = features(h); X = F.values; idx = h.index; O, H, L, C = (h[c].values.astype(np.float64) for c in ('open', 'high', 'low', 'close'))
    until = until or idx[-1]; ok = np.all(np.isfinite(X[:, :15]), 1) & (idx < until - pd.Timedelta(hours=72))
    step = 1 if scale >= 1 else (2 if scale >= .5 else 4); pick = np.zeros(len(idx), bool); pick[::step] = True; tr = ok & pick
    from sklearn.ensemble import HistGradientBoostingClassifier
    mk = lambda: HistGradientBoostingClassifier(max_iter=150 if scale >= 1 else 80, learning_rate=.05, max_leaf_nodes=15, l2_regularization=1., min_samples_leaf=200, random_state=0)
    M = dict(made=str(idx[-1]), fee=fee, n=int(tr.sum()), scale=scale, cols=list(F.columns), models={}, base={}, plan=[], ver=92)
    for k, (b, T) in enumerate(PATHS):
        _rcheck()                                                # V0.11 F3 fix round (FB-13): one model at a time, never beside the money step
        y = path_label(O, H, L, b, T); m_ = tr & (y >= 0); M['models'][f'path{k}'] = mk().fit(X[m_], y[m_]); M['base'][f'path{k}'] = float(y[m_].mean())
    for k, hh in enumerate(DIRS):
        _rcheck()
        y = dir_label(O, C, hh); m_ = tr & np.isfinite(y); M['models'][f'dir{k}'] = mk().fit(X[m_], y[m_]); M['base'][f'dir{k}'] = float(y[m_].mean())
    # 9.2 (R12e): the 4-hour direction again, on the rich features, as the mean of two models. In shadow, with its own live grade.
    try:
        FR = features_rich(h, oc); XR = FR.values; y = dir_label(O, C, DIRS[0]); m_ = tr & np.isfinite(y)
        M['rich'] = dict(model=fit2(XR[m_], y[m_], 150 if scale >= 1 else 80), cols=list(FR.columns), ath=float(h.close.max()), onchain=bool(oc is not None)); M['base']['dir0e'] = float(y[m_].mean())
    except Exception as e: M['rich'] = None; M['rich_error'] = f'{type(e).__name__}: {e}'[:200]
    v = X[ok, list(F.columns).index('v24')]; vt = np.quantile(v, [1 / 3, 2 / 3]); M['vt'] = [float(x) for x in vt]
    iv, ir = list(F.columns).index('v24'), list(F.columns).index('r168'); day = idx.floor('D').values; hrs = idx.hour.values
    cells = np.array([cell_of(X[i, iv], X[i, ir], hrs[i], vt) if ok[i] else '' for i in range(len(idx))])
    c4 = np.full(len(idx), np.nan); c4[:len(idx) - 3] = np.abs(C[3:] / O[:len(idx) - 3] - 1); tv = np.searchsorted(vt, np.nan_to_num(X[:, iv]))       # 9.1: quiet 4-hour windows per volatility third
    M['flat4'] = [float(np.mean(c4[ok & (tv == g_) & np.isfinite(c4)] <= .005)) for g_ in range(3)]
    lessons = []
    for j, (off, tp, sl) in enumerate(PLANS):
        _rcheck()
        cls, pn, _ = plan_label(O, H, L, C, off, tp, sl, TF, TH, fee, SLIP); m_ = tr & (cls >= 0)
        mdl = mk().fit(X[m_], cls[m_]); mp = [float(pn[m_ & (cls == c)].mean()) if (m_ & (cls == c)).any() else 0. for c in range(4)]
        M['plan'].append(dict(model=mdl, mean=mp, freq=[float((cls[m_] == c).mean()) for c in range(4)]))
        df = pd.DataFrame(dict(c=cells[ok & (cls > 0)], d=day[ok & (cls > 0)], p=pn[ok & (cls > 0)]))
        for c, g in df.groupby('c'):
            dm = g.groupby('d').p.mean()
            if len(dm) < 60 or dm.std() == 0: continue
            t = float(dm.mean() / dm.std() * math.sqrt(len(dm)))
            if t <= -2 or t >= 2: lessons.append(dict(plan=j, cell=c, days=int(len(dm)), mean_pct=round(float(g.p.mean()) * 100, 3), t=round(t, 2), kind='bad' if t < 0 else 'good'))
    M['lessons'] = lessons
    return M


class Engine:
    def __init__(self, home, log=None, clock=time.time, fee=FEE_DEF):
        self.home = home; self.path = f'{home}/state/path9.json'; self.mpath = f'{home}/state/path9_models.pkl'; self.log = log or (lambda *a: None)
        self.clock = clock; self.fee = fee; self.lock = threading.RLock(); self.M = None; self.oc_fn = None; self._oc = (None, None)
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        acc = lambda: dict(eq=1000., slots=[], trades=[], n=0, s=0., ss=0., wins=0, blocked=0)
        for k, v in (('last_hour', None), ('pending', []), ('score', {}), ('now', None), ('acc', dict(lessons=acc(), raw=acc())), ('lessons', []), ('lesson_watch', {}),
                     ('regret', dict(n=0, best=0., chosen=0., none_right=0, pend=[])), ('values', []), ('trained', None), ('hvh', {}), ('ath', 0.)):
            self.st.setdefault(k, v)
        try: self.M = pickle.load(open(self.mpath, 'rb'))
        except Exception: self.M = None

    def save(self):
        with self.lock:
            s = json.dumps(self.st, ensure_ascii=False, default=str); open(self.path + '.tmp', 'w', encoding='utf-8').write(s); os.replace(self.path + '.tmp', self.path)

    def need_train(self, now_ts):
        if self.M is None or self.M.get('ver') != 92: return True
        try: return (pd.Timestamp(now_ts) - pd.Timestamp(self.M['made'])) > pd.Timedelta(days=7)
        except Exception: return True

    def do_train(self, h, scale=1.):
        M = train(h, self.fee, scale, oc=self.onchain())
        with self.lock:
            self.M = M; pickle.dump(M, open(self.mpath + '.tmp', 'wb')); os.replace(self.mpath + '.tmp', self.mpath)
            old = {(l['plan'], l['cell']): l for l in self.st['lessons']}; new = []
            for l in M['lessons']:
                o = old.get((l['plan'], l['cell'])) or {}
                new.append(dict(l, adopted=o.get('adopted') or time.strftime('%Y-%m-%d', time.gmtime(self.clock())), retired=o.get('retired'), source='כל ההיסטוריה'))
            self.st['lessons'] = new; self.st['trained'] = dict(at=M['made'], n=M['n'], scale=M['scale'], lessons=len(new)); self.save()
        return dict(n=M['n'], lessons=len(M['lessons']))

    def onchain(self):
        """The on-chain features of the rich model (read once a day through oc_fn, which the engine sets); None when there is no file."""
        day = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        if self._oc[0] != day:
            try: self._oc = (day, self.oc_fn() if self.oc_fn else None)
            except Exception as e: self._oc = (day, None); self.log('engine9 onchain', f'{type(e).__name__}: {e}'[:160])
        return self._oc[1]

    def _xp(self, row):
        try:
            d = f'{self.home}/state/experience'; os.makedirs(d, exist_ok=True)
            with open(f"{d}/{time.strftime('%Y-%m', time.gmtime(self.clock()))}.jsonl", 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')
        except Exception: pass

    def xp(self, kind, **data):
        """9.0: the experience store: one line for every forecast, plan, outcome, AI decision and lesson, with the market cell of that moment."""
        self._xp(dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())), kind=kind, **data))

    def _bars(self, done, t0):
        d = done[done.index >= pd.Timestamp(t0)]
        return [(str(t), float(r.open), float(r.high), float(r.low), float(r.close)) for t, r in d.iterrows()]

    def _score(self, k, p, base, y):
        s = self.st['score'].setdefault(k, dict(n=0, bm=0., bb=0., hits=0, recent=[]))
        s['n'] += 1; s['bm'] += (p - y) ** 2; s['bb'] += (base - y) ** 2; s['hits'] += int((p >= .5) == (y == 1)); s['recent'] = (s['recent'] + [[round(p, 3), int(y), round(base, 3)]])[-200:]

    def _close(self, a, pl, r, blocked_cells):
        A = self.st['acc'][a]; A['eq'] += pl['size'] * r['pnl']
        if r['status'] != 'nofill':
            A['n'] += 1; A['s'] += r['pnl']; A['ss'] += r['pnl'] ** 2; A['wins'] += int(r['pnl'] > 0)
            A['trades'] = (A['trades'] + [dict(t=pl['t'], plan=pl['j'], cell=pl['cell'], entry=round(r.get('entry', 0), 1), result=r['status'], pnl=round(r['pnl'], 5), end=r['end'])])[-300:]
            if a == 'raw' and (pl['j'], pl['cell']) in blocked_cells:                       # what a lesson would have blocked, and how it ended
                w = self.st['lesson_watch'].setdefault(f"{pl['j']}|{pl['cell']}", dict(n=0, s=0.)); w['n'] += 1; w['s'] += r['pnl']

    def step(self, h, hv=None):
        """Once per completed hour. h: hourly bars with volume; the last row is the hour in progress."""
        if self.M is None or len(h) < 400: return None
        with self.lock:
            done = h.iloc[:-1]; last = str(done.index[-1])
            if self.st['last_hour'] == last: return None
            self.st['last_hour'] = last; M = self.M; t = h.index[-1]; o = float(h.open.iloc[-1])
            # 1. grade the forecasts whose time has come
            keep = []
            for p in self.st['pending']:
                bars = self._bars(done, p['t']); k = p['k']; y = None
                if k.startswith('path'):
                    b, T = PATHS[int(k[4:])]
                    for bb in bars[:T]:
                        hu = bb[2] >= p['o'] * (1 + b); hd = bb[3] <= p['o'] * (1 - b)
                        if hu and hd: y = -1; break
                        if hu: y = 1; break
                        if hd: y = 0; break
                    if y is None and len(bars) >= T: y = -1
                else:
                    hh = DIRS[int(k[3])]
                    if len(bars) >= hh: y = int(bars[hh - 1][4] > p['o'])
                if y is None: keep.append(p)
                elif y >= 0: self._score(k, p['p'], p['base'], y)
            self.st['pending'] = keep[-600:]
            # 2. the open plans of both paper accounts
            blocked = {(l['plan'], l['cell']) for l in self.st['lessons'] if l['kind'] == 'bad' and not l.get('retired')}
            for a in ('lessons', 'raw'):
                A = self.st['acc'][a]; still = []
                for pl in A['slots']:
                    r = resolve(pl, self._bars(done, pl['t']))
                    if r['status'] == 'open': pl['filled'] = r.get('filled', False); still.append(pl)
                    else: self._close(a, pl, r, blocked); self._xp(dict(t=last, kind='plan_outcome', account=a, plan=pl['j'], cell=pl['cell'], placed=pl['t'], **r))
                A['slots'] = still
            # 3. regret: the hours whose six plans are all known
            R = self.st['regret']; rp = []
            for q in R['pend']:
                bars = self._bars(done, q['t'])
                if len(bars) < TF + TH: rp.append(q); continue
                out = [resolve(dict(o=q['o'], off=a_, tp=b_, sl=c_, fee=self.fee), bars)['pnl'] for (a_, b_, c_) in PLANS]
                best = max(max(out), 0.); ch = out[q['j']] if q['j'] >= 0 else 0.
                R['n'] += 1; R['best'] += best; R['chosen'] += ch; R['none_right'] += int(max(out) <= 0)
            R['pend'] = rp[-200:]
            # 3b. 9.1: two hourly harvest ladders on paper, the same rule: plain, and with buys only when the 4-hour up-chance (made at the open
            #     of the hour that just ended) was at least 2 points above its base rate. Chosen after seeing R12d, so only this forward record counts.
            if hv and hv.get('vol') is not None:
                r_ = done.iloc[-1]; pv = self.st['now'] or {}; gd = bool(pv and pv['probs'].get('dir0', 0) >= pv['base'].get('dir0', 1) + .02)
                ge = bool(pv and pv['probs'].get('dir0e', 0) >= pv['base'].get('dir0e', 1) + .02)        # 9.2: the same gate from the rich model (R18e failed on history: forward only)
                for nm, g_ in (('plain', True), ('gated', gd)) + ((('gated_e', ge),) if pv and 'dir0e' in pv.get('probs', {}) or self.st['hvh'].get('gated_e') else ()):
                    L_ = HV.Ladder(state=self.st['hvh'][nm]) if self.st['hvh'].get(nm) else HV.Ladder(cash=1000., fee=self.fee + SLIP)
                    L_.step_bar(last, float(r_.high), float(r_.low), float(r_.close), 1., float(hv['vol']), bool(hv.get('gate', True)) and g_, float(hv.get('k') or 1.), float(hv.get('m') or 2.), float(hv.get('widen') or 1.))
                    self.st['hvh'][nm] = dict(L_.dump(), value=round(L_.value(float(r_.close)), 3), n_closed=len(L_.closed), n_open=len(L_.lots))
            # 4. the forecasts for the hour that just opened
            F = features(h.iloc[-400:]); x = F.values[-1:]
            if not np.all(np.isfinite(x[:, :15])): self.save(); return None
            pr = {k: float(m.predict_proba(x)[0, 1]) for k, m in M['models'].items()}
            if M.get('rich') and len(h) >= RICH_MIN:                                 # 9.2: the rich model's forecast, graded like the others
                try:
                    hw = h.iloc[-RICH_MIN:]; ath0 = max(float(M['rich'].get('ath') or 0.), float(self.st.get('ath') or 0.), float(h.close.iloc[:-RICH_MIN].max()) if len(h) > RICH_MIN else 0.)
                    xr = features_rich(hw, self.onchain(), ath0).values[-1:]; pr['dir0e'] = float(predict2(M['rich']['model'], xr)[0]); self.st['ath'] = max(ath0, float(hw.close.iloc[:-1].max()))
                except Exception as e: self.log('engine9 rich', f'{type(e).__name__}: {e}'[:160])
            for k, p in pr.items(): self.st['pending'].append(dict(t=str(t), k=k, p=round(p, 4), base=round(M['base'][k], 4), o=o))
            ev = []
            for j, P_ in enumerate(M['plan']):
                q = np.zeros(4); q[P_['model'].classes_.astype(int)] = P_['model'].predict_proba(x)[0]
                ev.append(dict(plan=j, off=PLANS[j][0], tp=PLANS[j][1], sl=PLANS[j][2], ev_pct=round(float(q @ np.array(P_['mean'])) * 100, 3), p_fill=round(float(1 - q[0]), 3),
                               p_target=round(float(q[1]), 3), p_stop=round(float(q[2]), 3), buy=round(o * (1 - PLANS[j][0]), 1), target=round(o * (1 - PLANS[j][0]) * (1 + PLANS[j][1]), 1),
                               stop=round(o * (1 - PLANS[j][0]) * (1 - PLANS[j][2]), 1)))
            cell = cell_of(float(F.v24.iloc[-1]), float(F.r168.iloc[-1]), t.hour, M['vt'])
            for e_ in ev: e_['lesson'] = 'bad' if (e_['plan'], cell) in blocked else ('good' if any(l['plan'] == e_['plan'] and l['cell'] == cell and l['kind'] == 'good' for l in self.st['lessons']) else None)
            # 5. the planner, on paper: the best plan above the threshold, in each account
            chosen = {}
            for a in ('lessons', 'raw'):
                A = self.st['acc'][a]; cand = sorted(ev, key=lambda e_: -e_['ev_pct'])
                if a == 'lessons':
                    nb = [e_ for e_ in cand if e_['lesson'] != 'bad']; A['blocked'] += int(bool(cand) and cand[0]['ev_pct'] / 100 > EV_MIN and cand[0]['lesson'] == 'bad'); cand = nb
                if cand and cand[0]['ev_pct'] / 100 > EV_MIN and len(A['slots']) < SLOTS:
                    e_ = cand[0]; A['slots'].append(dict(t=str(t), o=o, j=e_['plan'], off=e_['off'], tp=e_['tp'], sl=e_['sl'], fee=self.fee, size=A['eq'] / SLOTS, cell=cell, ev_pct=e_['ev_pct'], filled=False))
                    chosen[a] = e_['plan']
            R['pend'].append(dict(t=str(t), o=o, j=chosen.get('lessons', -1)))
            self.st['now'] = dict(t=str(t), open=o, cell=cell, cell_text=cell_text(cell), probs=pr, base=M['base'], plans=ev, chosen=chosen, flat4=round(M['flat4'][int(cell[0])], 3))
            v = [last[:16], round(self.st['acc']['lessons']['eq'], 3), round(self.st['acc']['raw']['eq'], 3), round(float(done.close.iloc[-1]), 1)]
            self.st['values'] = (self.st['values'] + [v])[-3000:]
            self._xp(dict(t=str(t), kind='forecast', open=o, cell=cell, probs={k: round(v_, 4) for k, v_ in pr.items()}, ev=[e_['ev_pct'] for e_ in ev], chosen=chosen,
                          feat={c: (None if not np.isfinite(F[c].iloc[-1]) else round(float(F[c].iloc[-1]), 5)) for c in ('r1', 'r24', 'r168', 'v24', 'vr', 'pos24', 'pos168')}))
            # 6. watch the lessons: retire one whose blocked trades would have made money
            for l in self.st['lessons']:
                w = self.st['lesson_watch'].get(f"{l['plan']}|{l['cell']}")
                if w and w['n'] >= 20 and w['s'] > 0 and not l.get('retired'):
                    l['retired'] = last[:10]; self._xp(dict(t=last, kind='lesson_retired', plan=l['plan'], cell=l['cell'], blocked=w['n'], sum_pct=round(w['s'] * 100, 2)))
            self.save(); return self.st['now']

    def skill(self):
        out = {}
        for k in NAMES:
            s = self.st['score'].get(k) or {}; n = s.get('n', 0)
            rc = [x for x in s.get('recent') or [] if len(x) == 3]; bm_ = sum((x[0] - x[1]) ** 2 for x in rc); bb_ = sum((x[2] - x[1]) ** 2 for x in rc)
            rb = None if len(rc) < 100 or not bb_ else round((1 - bm_ / bb_) * 100, 2); trust = 1. if rb is None else (1. if rb > 0 else 0.)      # 9.1: a forecast with no recent skill gets no weight
            out[k] = dict(name=NAMES[k], n=n, recent_bss_pct=rb, trust=trust, hit_pct=None if not n else round(s['hits'] / n * 100, 1), brier=None if not n else round(s['bm'] / n, 4), brier_base=None if not n else round(s['bb'] / n, 4),
                          bss_pct=None if not n or not s['bb'] else round((1 - s['bm'] / s['bb']) * 100, 2), research_bss_pct=RESEARCH[k]['bss'], research_t=RESEARCH[k]['t'],
                          now_pct=None if not self.st['now'] or k not in self.st['now']['probs'] else round(self.st['now']['probs'][k] * 100, 1), base_pct=None if not self.M or k not in self.M['base'] else round(self.M['base'][k] * 100, 1))
        return out

    def acc_view(self, a):
        A = self.st['acc'][a]; n = A['n']; mean = A['s'] / n if n else None; sd = math.sqrt(max(0., A['ss'] / n - mean ** 2)) if n > 1 else None
        return dict(eq=round(A['eq'], 2), trades=n, wins=A['wins'], mean_pct=None if mean is None else round(mean * 100, 3), t=None if not sd else round(mean / sd * math.sqrt(n), 2),
                    open=A['slots'], blocked=A['blocked'], recent=A['trades'][-25:][::-1])

    def view(self):
        with self.lock:
            R = self.st['regret']; les = []
            for l in self.st['lessons']:
                w = self.st['lesson_watch'].get(f"{l['plan']}|{l['cell']}") or {}
                les.append(dict(l, cell_text=cell_text(l['cell']), plan_text=f"קנייה ‎-{PLANS[l['plan']][0]*100:g}%, יעד ‎+{PLANS[l['plan']][1]*100:g}%, עצירה ‎-{PLANS[l['plan']][2]*100:g}%",
                                blocked_n=w.get('n', 0), blocked_sum_pct=round(w.get('s', 0.) * 100, 2)))
            return dict(ready=self.M is not None, trained=self.st['trained'], now=self.st['now'], skill=self.skill(), accounts={a: self.acc_view(a) for a in ('lessons', 'raw')},
                        lessons=sorted(les, key=lambda l: l['t']), fee_pct=self.fee * 100, values=self.st['values'][-1500:],
                        hvh={nm: {x: (self.st['hvh'].get(nm) or {}).get(x) for x in ('value', 'n_closed', 'n_open')} for nm in ('plain', 'gated', 'gated_e')},
                        rich=None if not self.M else (dict(on=True, onchain=self.M['rich'].get('onchain'), features=len(self.M['rich']['cols'])) if self.M.get('rich') else dict(on=False, error=self.M.get('rich_error'))),
                        regret=dict(n=R['n'], best_pct=None if not R['n'] else round(R['best'] / R['n'] * 100, 3), chosen_pct=None if not R['n'] else round(R['chosen'] / R['n'] * 100, 3),
                                    none_right_pct=None if not R['n'] else round(R['none_right'] / R['n'] * 100, 1)),
                        research=dict(R11='מתכנן לפי רווח צפוי: הפסיד בכל רמת עמלה (‎-0.26% לעסקה ב-0.25%)', R12='מסלול המחיר: בלי יכולת (‎-0.5%, ‎-2.2%)',
                                      R12d='כיוון ל-4 שעות: ‎+0.36%, t 2.18 (מתחת לשער); ל-24 שעות: בלי יכולת', R16='לקחים: לא עבר ב-0.25%; הקטין הפסד ב-0.1% וב-0.05%',
                                      R17='תנודות קטנות, 1 דקה עד יום: עמלת האיזון של הכלל הטוב ביותר מ-2022 היא 0.001% לצד או פחות, מול 0.25% שאתה משלם',
                                      R18x='קציר שעתי עם שער הכיוון ל-4 שעות (גישוש): 1,314 מול 1,369 בלי השער. לא עזר',
                                      R12e='9.2, מודל עשיר (31 תכונות, שני מודלים): כיוון ל-4 שעות ‎+0.49%, t 3.37. מובהק, אבל מתחת לשער של 1%; מסלול וכיוון ל-24 שעות: בלי יכולת',
                                      R18e='9.2, קציר שעתי עם שער מהמודל העשיר: 1,350 מול 1,369. לא עזר', R11b='9.2, מתכנן לפי רשימה לבנה: ב-0.25% אף תא לא נכנס לרשימה',
                                      R4b='9.2, מצבים דומים בשעות שהמודל העשיר מסמן: ‎-0.58% לעסקה'))

    def brief(self):
        """A short digest for the AI brain."""
        v = self.view(); return dict(now=v['now'], skill={k: {x: s[x] for x in ('name', 'n', 'bss_pct', 'recent_bss_pct', 'trust', 'research_bss_pct', 'now_pct', 'base_pct')} for k, s in v['skill'].items()},
                                     planner={a: {x: d[x] for x in ('eq', 'trades', 'mean_pct', 't', 'blocked')} for a, d in v['accounts'].items()}, regret=v['regret'],
                                     lessons_active=sum(1 for l in v['lessons'] if l['kind'] == 'bad' and not l.get('retired')), research=v['research'])


def _rcheck():
    """V0.11 F3 fix round (FB-13): between two units of this research work, wait while the engine's money step runs, and while the executors
    apply its plans (health.research_checkpoint: only in a research job's thread; elsewhere, and outside the engine, it returns at once)."""
    try:
        import health as _H
        _H.research_checkpoint()
    except Exception: pass
