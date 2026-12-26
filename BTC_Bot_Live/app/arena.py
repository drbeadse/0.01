"""9.9.18: the arena. Paper accounts that really differ, compete, change all the time, and are judged so that luck does not win.

Why: the picture of the orders page showed V3..V7 entering and leaving at the same minute and price. They are versions of one method.
The loop measured ten of them against V7 and learned nothing from it. The arena replaces "more versions" with different ways of
thinking, on the hourly bars, each one free to be long, flat or SHORT (so a fall is a chance to earn, not only a time to wait).

What every account sees first: the market's state, three ways, on three horizons (a day, a week, a month): UP, DOWN or RANGE (the
move over the horizon against what the volatility makes normal). Nothing here assumes the market only rises or falls.

The kinds of thinking (each a small rule with its own numbers, all decided from closed bars only):
  trend     with the state of its horizon: long in UP, short in DOWN, out in RANGE
  range     inside a RANGE: buys under the middle, sells above it, leaves when the range breaks
  breakout  enters where the price leaves the channel of the last n bars
  regime3   one account, three behaviours: trend rules in UP and DOWN, range rules in RANGE
  volcalm   size by calm: more when the volatility is low, less when it is high
  dip       buys a sharp fall when the long state is not DOWN, for a fixed time
  fade      against an extreme move, until it cools
  clock     the hours of the week that paid over the last months (looked up only from the past)

Always changing: every day (and at once when an account is retired) the weak leave, the strong get children with one number moved,
two strong ones of different kinds are joined into a regime3, and new random ones enter. Every account is replayed on the history
before it is allowed in.

The judge, so that luck does not win:
  * three stretches of time. FIT (older history): the only part breeding may look at. HOLD (the last 180 days): never used for breeding,
    only for judging. LIVE (after the account was born): the real forward record;
  * the bar rises with the number of accounts ever tried: a champion needs t >= sqrt(2 ln N) + 0.5 on HOLD (the best of N accounts with
    no edge reaches about sqrt(2 ln N) by luck alone), a positive FIT, and 14 LIVE days that do not contradict it (t > -1);
  * t is taken on daily sums, after costs: 0.3% of every change of position, and the cost of carrying a short;
  * an account that moves like a better one (correlation 0.9 and more) is a copy and does not count.
Two tables, kept apart: profit after costs, and being right (how often the side it took was the side the next day went, against how
often the market did that anyway).

The engine that builds on the engines (meta): it keeps, for every state of the market (27 cells: day state x week state x volatility
third), what each account earned in that state until now, and at every bar stands where the account with the best record IN THE
CURRENT STATE stands; when none has a positive record there, it stays out. It only uses what was known at each bar. Its replay over
FIT is not evidence (the accounts were bred there); HOLD and LIVE are.

Plans: each leading account says what it sees, where it stands, since when, and what would prove it wrong; when its side changes the
plan is closed with what happened. The share of plans that ended in profit is kept by kind.

9.9.19, wider and deeper:
  * not only the price. Eleven daily series the bot already collects (arenadata.py: on-chain value and exchange flows, fear and greed,
    funding, open interest, the takers' ratio, the large accounts' ratio, implied volatility, the S&P 500, the dollar, the VIX), each as
    a z-score against its own last year and usable only from the day after its date. Five kinds read them: value, mood, crowd, flow, macro;
  * a kind the arena puts together by itself (compose): an entry (one of eleven, six of them from the data above), a filter by the
    market's state (one of seven), an exit (after a time, on the opposite signal, or when the state ends), long only or both sides.
    About fifteen thousand different accounts, most of which nobody wrote by hand. Every new one raises the judge's bar;
  * the lessons of the state: before new accounts enter, each kind's record in the market's CURRENT state is read (from FIT only),
    and newcomers are drawn more from the kinds that earned in this state;
  * all the time, not once a day: every hour an account whose live record broke (t under -2 after 10 days, or 20% under its own top)
    leaves at once and another enters;
  * a wider competition: beside profit and being right, in how many of the market's states the account did not lose, and one overall
    score (profit, a smaller fall, being right, breadth). The champion's rule stays the one fixed before any result.

Paper only. The meta account is a voter on the board (consensus.py), so through the one decision it can move the real core by its
earned weight, and it is a family of the loop judged against V7. Nothing else here reaches an order."""
import json, os, time, math
import numpy as np, pandas as pd

COST = .003; CARRY_H = .00005; HOLD_DAYS = 180; HIST_DAYS = 1150; POP = 48; LIVE_MIN_DAYS = 14; STATE_K = .75
HORIZONS = (24, 168, 720); STATE_HE = {1: 'עלייה', -1: 'ירידה', 0: 'דשדוש'}; HZ_HE = {24: 'יום', 168: 'שבוע', 720: 'חודש'}
KIND_HE = dict(gen='כלל שהזירה מחוללת בעצמה', value='שווי על השרשרת', mood='נגד הפחד והחמדנות', crowd='נגד הקהל בחוזים', flow='זרימה לבורסות', macro='מניות ודולר', compose='הרכבה של הזירה', trend='מגמה', range='טווח', breakout='פריצה', regime3='שלושה מצבים', volcalm='גודל לפי שקט', dip='קנייה בנפילה', fade='נגד קיצון', clock='שעות השבוע', meta='המנוע שמעל המנועים')
GRID = dict(
    trend=dict(n=(24, 48, 96, 168, 336, 720), k=(.5, .75, 1., 1.5), short=(0, 1)),
    range=dict(n=(24, 48, 96, 168, 336), a=(.75, 1., 1.5, 2.), k=(.75, 1., 1.5), short=(0, 1)),
    breakout=dict(n=(24, 48, 96, 168, 336, 720), short=(0, 1)),
    regime3=dict(n=(48, 96, 168, 336), k=(.5, .75, 1.), a=(.75, 1., 1.5), short=(0, 1)),
    volcalm=dict(n=(48, 168, 336, 720), tv=(.3, .4, .5, .7)),
    dip=dict(n=(6, 12, 24, 48), drop=(.03, .05, .08), hold=(12, 24, 72, 168)),
    fade=dict(n=(12, 24, 48, 96), z=(1.5, 2., 2.5, 3.), short=(0, 1)),
    clock=dict(look=(26, 52, 104), top=(12, 24, 48), short=(0, 1)),
    # 9.9.19: kinds that read something other than the price (each needs its series; see NEEDS)
    value=dict(a=(.5, 1., 1.5), short=(0, 1)), mood=dict(a=(.5, 1., 1.5), short=(0, 1)), crowd=dict(src=('fund', 'top', 'taker'), a=(1., 1.5, 2.), short=(0, 1)),
    flow=dict(a=(1., 1.5, 2.), short=(0, 1)), macro=dict(a=(.5, 1., 1.5), short=(0, 1)),
    # V0.03 (9.9.17, 9.9.19: "building blocks the arena writes itself"): a rule generated from primitives, not one of the written entries
    gen=dict(p1=('z', 'state', 'pos', 'x:fng', 'x:fund', 'x:oi'), n1=(12, 24, 48, 168, 336), t1=(-1.5, -.5, .5, 1.5), join=('and', 'or'),
             p2=('z', 'state', 'pos', 'vol', 'x:fng', 'x:fund'), n2=(24, 168, 720), t2=(-1., 0., 1.), hold=(24, 72, 168), short=(0, 1)),
    # ... and the kind the arena puts together by itself
    compose=dict(entry=('mom', 'rev', 'brk', 'dipx', 'calm', 'cheap', 'fear', 'crowdx', 'riskon', 'outflow', 'oiup'), n=(12, 24, 48, 168, 336), th=(.5, 1., 1.5),
                 filt=('any', 'with_week', 'not_against_month', 'range_week', 'with_day', 'lowvol', 'highvol', 'fear_zone', 'greed_zone', 'crowd_calm', 'risk_on'), exit=('time', 'flip', 'state'), hold=(24, 72, 168), short=(0, 1)),
)
NEEDS = dict(value=('mvrv',), mood=('fng',), flow=('exflow',), macro=('spx', 'dxy'), crowd=())
ENTRY_NEEDS = dict(cheap='mvrv', fear='fng', crowdx='fund', riskon='spx', outflow='exflow', oiup='oi')
FILT_NEEDS = dict(fear_zone='fng', greed_zone='fng', crowd_calm='fund', risk_on='spx')      # V0.03 (9.9.18.5): filters that read something other than the price
ENTRY_HE = dict(mom='מומנטום', rev='היפוך אחרי תנועה', brk='פריצת ערוץ', dipx='נפילה חדה', calm='שוק שקט', cheap='זול על השרשרת', fear='פחד', crowdx='הקהל בצד השני', riskon='מניות עולות ודולר יורד', outflow='מטבעות יוצאים מהבורסות', oiup='פוזיציות פתוחות גדלות')
FILT_HE = dict(any='בכל מצב', with_week='רק עם מגמת השבוע', not_against_month='לא נגד מגמת החודש', range_week='רק בדשדוש שבועי', with_day='רק עם מגמת היום', lowvol='רק בתנודתיות נמוכה', highvol='רק בתנודתיות גבוהה', fear_zone='רק כשהפחד גבוה מהרגיל', greed_zone='רק כשתאוות הבצע גבוהה מהרגיל', crowd_calm='רק כשהמימון נמוך מהרגיל', risk_on='רק כשמניות ארה"ב מעל הרגיל')
EXIT_HE = dict(time='יציאה אחרי זמן קבוע', flip='יציאה באות ההפוך', state='יציאה כשהמצב נגמר')


# ---------------------------------------------------------------- the market, as every account sees it
class Market:
    """Arrays every rule needs, from hourly bars (close of bar t is the last thing known at t)."""
    def __init__(self, h, extra=None):
        h = h.iloc[-(HIST_DAYS * 24 + 800):]; self.idx = pd.DatetimeIndex(h.index); c = h['close'].astype(float); self.c = c.values; self.lc = np.log(self.c)
        self.r = np.r_[0., np.diff(self.lc)]; self.s = pd.Series(self.r).rolling(720, min_periods=168).std().values; self._z = {}; self._cs = pd.Series(self.c); self._roll = {}
        self.T = len(self.c); self.day = self.idx.floor('D'); self.how = (self.idx.dayofweek.values * 24 + self.idx.hour.values).astype(int)
        # the volatility third (low, middle, high) against the LAST YEAR only, as known at each bar. 9.9.18 took the thirds from the whole
        # sample, the future included: a test that changes the last prices and compares earlier positions found it (tests/test_v9919.py)
        vs = pd.Series(self.s); q1 = vs.rolling(8760, min_periods=1000).quantile(1 / 3).values; q2 = vs.rolling(8760, min_periods=1000).quantile(2 / 3).values
        with np.errstate(invalid='ignore'): self.volt = np.where(self.s <= q1, 0, np.where(self.s <= q2, 1, 2)).astype(int)
        self.cell = (self.state(24) + 1) * 9 + (self.state(168) + 1) * 3 + self.volt
        self.x = {}                                                            # 9.9.19: the series that are not the price, as hourly z-scores
        if extra:
            import arenadata as AD
            for nm, s in extra.items():
                try:
                    z = AD.hourly_z(s, self.day, nm)
                    if np.isfinite(z[-HOLD_DAYS * 24:]).mean() > .8 and np.isfinite(z).mean() > .5: self.x[nm] = z
                except Exception: continue
        self.have = set(self.x)

    def kinds(self):
        """The kinds this market can run: all the price kinds, and each data kind whose series is here."""
        return [k for k in GRID if all(n in self.have for n in NEEDS.get(k, ())) and (k != 'crowd' or self.have & {'fund', 'top', 'taker'})]

    def z(self, n):
        """The move over n bars in units of what the volatility makes normal for n bars."""
        if n not in self._z:
            d = np.full(self.T, np.nan); d[n:] = self.lc[n:] - self.lc[:-n]
            with np.errstate(invalid='ignore', divide='ignore'): self._z[n] = d / (self.s * math.sqrt(n))
        return self._z[n]

    def state(self, n, k=STATE_K):
        z = self.z(n); return np.where(z > k, 1, np.where(z < -k, -1, 0)).astype(int)

    def roll(self, kind, n):
        key = (kind, n)
        if key not in self._roll:
            R = self._cs.rolling(n, min_periods=max(2, n // 2)); self._roll[key] = dict(mean=lambda: pd.Series(self.lc).rolling(n, min_periods=max(2, n // 2)).mean().values, max=lambda: R.max().shift(1).values, min=lambda: R.min().shift(1).values)[kind]()
        return self._roll[key]

    def now(self):
        """The state now, on the three horizons, in words."""
        out = {}
        for n in HORIZONS:
            z = self.z(n)[-1]; s = int(self.state(n)[-1]); out[HZ_HE[n]] = dict(state=s, he=STATE_HE[s], z=None if not np.isfinite(z) else round(float(z), 2))
        return dict(t=str(self.idx[-1]), price=float(self.c[-1]), horizons=out, vol_third=('נמוכה', 'בינונית', 'גבוהה')[int(self.volt[-1])], cell=int(self.cell[-1]))


def _ffill(sig):
    """Carry the last given signal forward (nan = keep what was)."""
    s = np.asarray(sig, dtype=float); idx = np.where(np.isfinite(s), np.arange(len(s)), 0); np.maximum.accumulate(idx, out=idx); out = s[idx]; out[~np.isfinite(out)] = 0.; return out


def position(M, g):
    """The position of genome g at every bar, in [-1, 1], decided from bars up to and including that bar."""
    k = g['kind']; p = g['p']; sh = bool(p.get('short'))
    if k == 'trend':
        z = M.z(p['n']); pos = np.where(z > p['k'], 1., np.where(z < -p['k'], -1. if sh else 0., 0.))
    elif k in ('range', 'regime3'):
        n = p['n']; z = M.z(n); d = (M.lc - M.roll('mean', n)) / (M.s * math.sqrt(n)); a = p['a']
        rng = _ffill(np.where(d < -a, 1., np.where(d > a, -1. if sh else 0., np.where(np.abs(d) < a / 3, 0., np.nan)))); inr = np.abs(z) <= p['k']
        pos = np.where(inr, rng, 0.) if k == 'range' else np.where(inr, rng, np.where(z > p['k'], 1., -1. if sh else 0.))
    elif k == 'breakout':
        n = p['n']; hi = M.roll('max', n); lo = M.roll('min', n); pos = _ffill(np.where(M.c > hi, 1., np.where(M.c < lo, -1. if sh else 0., np.nan)))
    elif k == 'volcalm':
        vol = pd.Series(M.r).rolling(p['n'], min_periods=p['n'] // 2).std().values * math.sqrt(8760)
        with np.errstate(invalid='ignore', divide='ignore'): pos = np.clip(p['tv'] / vol, 0., 1.)
    elif k == 'dip':
        n = p['n']; ret = np.full(M.T, np.nan); ret[n:] = M.c[n:] / M.c[:-n] - 1; sig = ((ret <= -p['drop']) & (M.z(720) > -STATE_K)).astype(float)
        pos = pd.Series(sig).rolling(int(p['hold']), min_periods=1).max().values
    elif k == 'fade':
        z = M.z(p['n']); pos = _ffill(np.where(z > p['z'], -1. if sh else 0., np.where(z < -p['z'], 1., np.where(np.abs(z) < p['z'] / 2, 0., np.nan))))
    elif k == 'clock':
        s = pd.Series(M.r).shift(-1)                                             # the return of the hour that FOLLOWS each bar, by hour of the week
        past = s.groupby(M.how).transform(lambda x: x.shift(1).rolling(int(p['look']), min_periods=int(p['look']) // 2).mean()).values      # only weeks already finished
        df = pd.DataFrame(dict(v=past, w=np.arange(M.T) // 168)); rk = df.groupby('w')['v'].rank(ascending=False).values; rb = df.groupby('w')['v'].rank(ascending=True).values
        pos = np.where((rk <= p['top']) & (past > 0), 1., np.where((rb <= p['top']) & (past < 0) & sh, -1., 0.))
    elif k in ('value', 'mood', 'flow', 'crowd'):
        z = M.x.get(dict(value='mvrv', mood='fng', flow='exflow').get(k) or p.get('src')); a = p['a']
        if z is None: pos = np.zeros(M.T)
        elif k == 'crowd' and p.get('src') == 'taker': pos = _ffill(np.where(z > a, 1., np.where(z < -a, -1. if sh else 0., np.where(np.abs(z) < a / 3, 0., np.nan))))     # takers buying: with them
        else: pos = _ffill(np.where(z < -a, 1., np.where(z > a, -1. if sh else 0., np.where(np.abs(z) < a / 3, 0., np.nan))))      # cheap / fear / coins leaving / crowd short: buy
    elif k == 'macro':
        s = M.x.get('spx'); d = M.x.get('dxy')
        if s is None or d is None: pos = np.zeros(M.T)
        else: r = s - d; pos = _ffill(np.where(r > p['a'], 1., np.where(r < -p['a'], -1. if sh else 0., np.where(np.abs(r) < p['a'] / 3, 0., np.nan))))
    elif k == 'compose':
        pos = _compose(M, p, 1)
        if sh: pos = np.clip(pos - _compose(M, p, -1), -1., 1.)
    elif k == 'gen':
        pos = _gen(M, p, 1)
        if sh: pos = np.clip(pos - _gen(M, p, -1), -1., 1.)
    else: pos = np.zeros(M.T)
    pos = np.nan_to_num(np.asarray(pos, dtype=float)); pos[:800] = 0.; return np.clip(pos, -1., 1.)


def _prim(M, name, n):
    """V0.03: one primitive of a generated rule, as a number at every bar (known at that bar)"""
    if name == 'z': return M.z(n)
    if name == 'state': return M.state(n).astype(float)
    if name == 'pos':                                              # the place of the close in its range of n bars, -1 (low) to 1 (high)
        hi = M.roll('max', n); lo = M.roll('min', n)
        with np.errstate(invalid='ignore', divide='ignore'): return 2. * (M.c - lo) / (hi - lo) - 1.
    if name == 'vol': return M.volt.astype(float) - 1.
    if name.startswith('x:'):
        x = M.x.get(name[2:]); return np.full(M.T, np.nan) if x is None else x
    return np.full(M.T, np.nan)


def _gen(M, p, side):
    """V0.03: a generated rule: (primitive 1 against its threshold) and/or (primitive 2 against its), mirrored for the short side, held
    for its hours. A series that is not here gives no entry (the account does nothing and is culled)."""
    with np.errstate(invalid='ignore'):
        a = _prim(M, p['p1'], int(p['n1'])) * side; b = _prim(M, p['p2'], int(p['n2'])) * side
        A = np.nan_to_num(a > float(p['t1'])).astype(bool); B = np.nan_to_num(b > float(p['t2'])).astype(bool)
        on = (A & B) if p['join'] == 'and' else (A | B)
    return pd.Series(on.astype(float)).rolling(int(p['hold']), min_periods=1).max().values


def _entry(M, e, n, th, side):
    """One entry signal for the long side (side=1), or its mirror for the short side (side=-1). A boolean array."""
    z = M.z(n)
    if e == 'mom': return z * side > th
    if e == 'rev': return z * side < -th
    if e == 'brk': return (M.c > M.roll('max', n)) if side > 0 else (M.c < M.roll('min', n))
    if e == 'dipx':
        ret = np.full(M.T, np.nan); ret[n:] = M.c[n:] / M.c[:-n] - 1; return ret * side <= -.03 * th * 2
    if e == 'calm': return (M.volt == 0) if side > 0 else np.zeros(M.T, dtype=bool)
    x = M.x.get(ENTRY_NEEDS.get(e))
    if x is None: return np.zeros(M.T, dtype=bool)
    if e == 'riskon':
        d = M.x.get('dxy'); return ((x - d) * side > th) if d is not None else np.zeros(M.T, dtype=bool)
    if e == 'oiup': return (x > th) & (M.z(n) * side > 0)                       # new positions opening, in the direction the price is going
    return x * side < -th                                                       # cheap / fear / crowd on the other side / coins leaving


def _filter(M, f, side):
    if f == 'with_week': return M.state(168) == side
    if f == 'not_against_month': return M.state(720) != -side
    if f == 'range_week': return M.state(168) == 0
    if f == 'with_day': return M.state(24) == side
    if f == 'lowvol': return M.volt == 0
    if f == 'highvol': return M.volt == 2
    if f in FILT_NEEDS:                                            # V0.03: a series an hour late, as a z-score; without it the filter lets nothing through
        x = M.x.get(FILT_NEEDS[f])
        if x is None: return np.zeros(M.T, dtype=bool)
        with np.errstate(invalid='ignore'):
            return np.nan_to_num(x < -1.) .astype(bool) if f == 'fear_zone' else np.nan_to_num(x > 1.).astype(bool) if f == 'greed_zone' else np.nan_to_num(x < 0.).astype(bool) if f == 'crowd_calm' else np.nan_to_num(x > 0.).astype(bool)
    return np.ones(M.T, dtype=bool)


def _compose(M, p, side):
    """The position (0..1) of one side of a composed account: its entry, inside its filter, held by its exit."""
    with np.errstate(invalid='ignore'):
        sig = np.nan_to_num(_entry(M, p['entry'], int(p['n']), float(p['th']), side)).astype(bool); f = _filter(M, p['filt'], side); on = sig & f
        if p['exit'] == 'time': return pd.Series(on.astype(float)).rolling(int(p['hold']), min_periods=1).max().values
        if p['exit'] == 'flip':
            opp = np.nan_to_num(_entry(M, p['entry'], int(p['n']), float(p['th']), -side)).astype(bool); return _ffill(np.where(on, 1., np.where(opp, 0., np.nan)))
        return _ffill(np.where(on, 1., np.where(~f, 0., np.nan)))


def net(M, pos):
    """What a position earns bar by bar after costs: it is held over the NEXT bar; every change costs 0.3%; a short pays its carry."""
    out = np.zeros(M.T); out[1:] = pos[:-1] * (np.exp(M.r[1:]) - 1); turn = np.abs(np.diff(np.r_[0., pos])); out -= turn * COST; out[1:] -= np.maximum(-pos[:-1], 0.) * CARRY_H; return out


def daily(M, x): return pd.Series(x, index=M.day).groupby(level=0).sum()


def tstat(d):
    d = np.asarray(d, dtype=float); n = len(d); sd = d.std(ddof=1) if n > 2 else 0.
    return 0. if n < 10 or sd <= 0 else float(d.mean() / sd * math.sqrt(n))


def _fv(v): return v if isinstance(v, str) else f'{v:g}'


def gid(g): return g['kind'] + ':' + ','.join(f'{k}={_fv(g["p"][k])}' for k in sorted(g['p']))


def describe(g):
    p = g['p']
    if g['kind'] == 'gen':
        return f"כלל מחולל: {p['p1']}({p['n1']}) > {p['t1']:g} {'וגם' if p['join'] == 'and' else 'או'} {p['p2']}({p['n2']}) > {p['t2']:g}, החזקה {p['hold']} שעות" + (', גם שורט' if p.get('short') else '')
    if g['kind'] == 'compose':
        return (f"הרכבה: {ENTRY_HE[p['entry']]} ({p['n']} שעות, סף {p['th']:g}), {FILT_HE[p['filt']]}, " + (f"יציאה אחרי {p['hold']} שעות" if p['exit'] == 'time' else EXIT_HE[p['exit']]) + (', גם שורט' if p.get('short') else ''))
    return KIND_HE.get(g['kind'], g['kind']) + ' (' + ', '.join(f'{k}={_fv(v)}' for k, v in sorted(p.items())) + ')'


def random_genome(rng, kind=None, M=None, weights=None):
    """A new account. M: the market (only kinds and entries whose data is here). weights: {kind: weight} from the lessons of the state."""
    kinds = M.kinds() if M is not None else [k for k in GRID if k not in NEEDS and k != 'compose'] + ['compose']
    if kind is None:
        w = np.array([float((weights or {}).get(k, 1.)) for k in kinds]); w = w / w.sum(); kind = kinds[int(rng.choice(len(kinds), p=w))]
    p = {k: v[int(rng.integers(len(v)))] for k, v in GRID[kind].items()}
    if kind == 'compose' and M is not None:
        ok = [e for e in GRID['compose']['entry'] if ENTRY_NEEDS.get(e) is None or ENTRY_NEEDS[e] in M.have]; p['entry'] = ok[int(rng.integers(len(ok)))]
        if FILT_NEEDS.get(p['filt']) and FILT_NEEDS[p['filt']] not in M.have:          # V0.03: a filter whose series is not here is drawn again
            okf = [f for f in GRID['compose']['filt'] if FILT_NEEDS.get(f) is None or FILT_NEEDS[f] in M.have]; p['filt'] = okf[int(rng.integers(len(okf)))]
    if kind == 'crowd' and M is not None:
        ok = [s for s in GRID['crowd']['src'] if s in M.have]; p['src'] = ok[int(rng.integers(len(ok)))] if ok else p['src']
    return dict(kind=kind, p=p)


def mutate(rng, g):
    """A child: one number moved one step on its grid."""
    p = dict(g['p']); ks = [k for k in GRID[g['kind']] if not (g['kind'] == 'compose' and k == 'entry') and k != 'src']; k = ks[int(rng.integers(len(ks)))]; vals = list(GRID[g['kind']][k]); i = vals.index(p[k]) if p[k] in vals else 0
    if isinstance(vals[0], str): p[k] = vals[int(rng.integers(len(vals)))]       # a word (a filter, an exit): any other one
    else: j = min(len(vals) - 1, max(0, i + (1 if rng.random() < .5 else -1))); p[k] = vals[j]
    return dict(kind=g['kind'], p=p)


def cross(rng, a, b):
    """Two strong accounts of different kinds joined into one that behaves by the state: the trend parent's horizon and bar, the range parent's band."""
    G = GRID['regime3']; near = lambda vals, x: min(vals, key=lambda v: abs(v - x))
    return dict(kind='regime3', p=dict(n=near(G['n'], a['p'].get('n', 168)), k=near(G['k'], a['p'].get('k', .75)), a=near(G['a'], b['p'].get('a', 1.)), short=int(bool(a['p'].get('short') or b['p'].get('short')))))


def t_required(n_tested): return round(math.sqrt(2 * math.log(max(2, int(n_tested)))) + .5, 2)


def score(M, g, born=None):
    """Everything the judge needs about one genome."""
    _rcheck()                                                    # V0.11 F3 fix round (FB-13): one genome at a time, never beside the money step
    pos = position(M, g); x = net(M, pos); d = daily(M, x); t_end = M.day[-1]; hold0 = t_end - pd.Timedelta(days=HOLD_DAYS); fit0 = t_end - pd.Timedelta(days=HIST_DAYS)
    fit = d[(d.index >= fit0) & (d.index < hold0)]; hold = d[d.index >= hold0]; out = dict(id=gid(g), kind=g['kind'], p=g['p'], text=describe(g), born=born)
    def part(s):
        if len(s) < 10: return dict(n=int(len(s)), t=0., ret_pct=0., dd_pct=0.)
        v = np.cumprod(1 + s.values); return dict(n=int(len(s)), t=round(tstat(s.values), 2), ret_pct=round(float(v[-1] - 1) * 100, 2), dd_pct=round(float((v / np.maximum.accumulate(v) - 1).min()) * 100, 2))
    out['fit'] = part(fit); out['hold'] = part(hold)
    if born:
        lv = d[d.index > pd.Timestamp(born).tz_localize(d.index.tz) if d.index.tz is not None and pd.Timestamp(born).tzinfo is None else d.index > pd.Timestamp(born)]; out['live'] = part(lv)
    out['fitness'] = round(out['fit']['t'] + out['fit']['dd_pct'] / 25., 3)                # the breeding score: FIT only (a 25% drawdown costs one unit of t)
    out['trades_per_week'] = round(float(np.abs(np.diff(pos)).sum() / max(1, M.T / 168)), 1); out['pos_now'] = round(float(pos[-1]), 2); out['short_share'] = round(float((pos < 0).mean()), 2)
    # being right, apart from earning: the side held against what the next 24 hours did, in HOLD, against how often the market rose anyway
    f24 = np.full(M.T, np.nan); f24[:-24] = M.lc[24:] - M.lc[:-24]; hm = (M.day >= hold0) & np.isfinite(f24) & (pos != 0)
    if hm.sum() >= 100:
        hit = float((np.sign(pos[hm]) == np.sign(f24[hm])).mean()); up = float((f24[(M.day >= hold0) & np.isfinite(f24)] > 0).mean()); base = float(np.where(pos[hm] > 0, up, 1 - up).mean())
        out['right'] = dict(n=int(hm.sum()), hit_pct=round(hit * 100, 1), base_pct=round(base * 100, 1), skill_pts=round((hit - base) * 100, 1))
    else: out['right'] = None
    return out, pos, d


META = dict(written='2026-12-03', t_min=1.5, n_min=100, switch_margin=.5)


def meta_run(M, P, X):
    """The meta account, from what each account earned so far in each state. P, X: positions and net returns (G x T).
    Rules, fixed before any result of this version (the first version, which re-chose every hour by the plain mean, lost 74% in HOLD on
    the real history: it changed accounts all day and paid for every change):
      * it chooses once a day, at the first bar of the day, and then follows that account's own position until the next day;
      * an account can be chosen only with at least 100 bars of record in the current state and a t of that record of 1.5 or more
        (a mean above zero is not enough: with 48 accounts one of them is above zero in every state by luck);
      * it leaves the account it follows only for one whose t in this state is higher by 0.5, or when its own record falls under the bar;
      * with no account over the bar it stays out.
    Only what was known at each bar is used: the return of a bar enters the record after the decision of that bar."""
    G, T = X.shape; s1 = np.zeros((G, 27)); s2 = np.zeros((G, 27)); cnt = np.zeros((G, 27)); pos = np.zeros(T); pick = np.full(T, -1); cell = M.cell; cur = -1; dayv = M.day.values
    def tt(c):
        n = cnt[:, c]; m = s1[:, c] / np.maximum(n, 1); v = s2[:, c] / np.maximum(n, 1) - m * m
        with np.errstate(invalid='ignore', divide='ignore'): t_ = np.where((n >= META['n_min']) & (v > 0), m / np.sqrt(np.maximum(v, 1e-18)) * np.sqrt(n), -9.)
        return t_
    for t in range(800, T):
        if t == 800 or dayv[t] != dayv[t - 1]:
            tv = tt(cell[t]); b = int(np.argmax(tv))
            if cur >= 0 and tv[cur] < META['t_min']: cur = -1
            if tv[b] >= META['t_min'] and (cur < 0 or tv[b] >= tv[cur] + META['switch_margin']): cur = b
        if cur >= 0: pos[t] = P[cur, t]; pick[t] = cur
        c0 = cell[t - 1]; x = X[:, t]; s1[:, c0] += x; s2[:, c0] += x * x; cnt[:, c0] += 1
    return pos, pick, tt(cell[-1]), cnt


class Arena:
    def __init__(self, home, log=None, clock=time.time):
        self.home = home; self.path = os.path.join(home, 'state', 'arena.json'); self.plans = os.path.join(home, 'state', 'arena_plans.jsonl'); self.log = log or (lambda *a: None); self.clock = clock
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('gen', 0), ('tested', 0), ('pop', []), ('day', None), ('retired', []), ('open_plans', {}), ('started', None)): self.st.setdefault(k, v)
        self.out = None

    def inject(self, genomes):
        """9.9.22: put accounts in the inbox; they enter at the next breeding (at most 12 wait)"""
        self.st['inbox'] = ((self.st.get('inbox') or []) + [dict(kind=g['kind'], p=dict(g['p'])) for g in genomes if g.get('kind') in GRID])[-12:]; self.save(); return len(self.st['inbox'])

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False, default=str)
        os.replace(self.path + '.tmp', self.path)

    def _seen(self, gs):
        """The judge's bar depends on how many DIFFERENT accounts were ever tried (an account that comes back is not a new try)."""
        S = set(self.st.get('seen') or []); S.update(gid(g) for g in gs); self.st['seen'] = sorted(S); self.st['tested'] = len(S)

    # ---- breeding (FIT only)
    def breed(self, M, day):
        rng = np.random.default_rng(1000 + int(self.st['gen'])); pop = [dict(kind=g['kind'], p=g['p'], born=g.get('born'), parent=g.get('parent')) for g in self.st['pop']]
        if not pop:
            ks = M.kinds(); pop = [dict(random_genome(rng, ks[i % len(ks)], M), born=day, parent='התחלה') for i in range(POP)]; self._seen(pop)
        S = [score(M, g, g.get('born')) for g in pop]; order = sorted(range(len(pop)), key=lambda i: -S[i][0]['fitness']); keep = []; kept_d = []
        t_end = M.day[-1]; hold0 = t_end - pd.Timedelta(days=HOLD_DAYS)
        for i in order:                                                        # elites, without copies (compared on FIT only)
            d = S[i][2]; d = d[d.index < hold0]
            if S[i][0]['fitness'] <= 0 and len(keep) >= 4: continue
            if any(len(d) > 50 and abs(float(np.corrcoef(d.values[-len(e):], e.values[-len(d):])[0, 1])) >= .9 for e in kept_d if len(e) > 50 and d.std() > 0 and e.std() > 0): continue
            keep.append(pop[i]); kept_d.append(d)
            if len(keep) >= POP // 3: break
        gone = [dict(id=gid(pop[i]), text=describe(pop[i]), day=day, fit_t=S[i][0]['fit']['t'], why='חלש או העתק של חזק ממנו') for i in order if pop[i] not in keep]
        have = {gid(g) for g in keep}; new = []
        def add(g, parent):
            if gid(g) in have: return
            have.add(gid(g)); new.append(dict(g, born=day, parent=parent))
        for g in (self.st.pop('inbox', None) or []):                             # 9.9.22: accounts proposed from outside (ideas.py); checked there, judged here like any other
            if g.get('kind') in M.kinds() and not (g['kind'] == 'compose' and ENTRY_NEEDS.get(g['p'].get('entry')) and ENTRY_NEEDS[g['p']['entry']] not in M.have): add(dict(kind=g['kind'], p=dict(g['p'])), 'הצעה של מודל השפה')
        for g in keep[:POP // 3]: add(mutate(rng, g), 'ילד של ' + describe(g))
        W = self.lessons(M, pop, S); self.st['lessons'] = dict(day=day, cell=int(M.cell[-1]), weights={k: round(float(v), 3) for k, v in W.items()})
        tr = [g for g in keep if g['kind'] in ('trend', 'breakout')]; rg = [g for g in keep if g['kind'] in ('range', 'fade', 'dip')]
        for _ in range(POP // 6):
            if tr and rg: add(cross(rng, tr[int(rng.integers(len(tr)))], rg[int(rng.integers(len(rg)))]), 'צירוף של שני חזקים')
        tries = 0
        while len(keep) + len(new) < POP and tries < 600: add(random_genome(rng, None, M, W), 'חדש, מהסוגים שהרוויחו במצב הנוכחי'); tries += 1
        self.st['pop'] = keep + new; self._seen(new); self.st['gen'] += 1; self.st['day'] = day; self.st['retired'] = (self.st['retired'] + gone)[-60:]
        self.st['started'] = self.st['started'] or day; return dict(kept=len(keep), new=len(new), retired=len(gone))

    def lessons(self, M, pop, S):
        """What each kind earned in the market's CURRENT state, read from FIT only (so the judge's stretch stays unseen). Returns the
        weight each kind gets when newcomers are drawn: between 0.5 and 3, more for the kinds that earned here."""
        t_end = M.day[-1]; hold0 = t_end - pd.Timedelta(days=HOLD_DAYS); m = (M.day < hold0) & (M.cell == M.cell[-1]); by = {}
        if m.sum() < 200: return {k: 1. for k in M.kinds()}
        for g, s in zip(pop, S):
            x = net(M, s[1])[m]; by.setdefault(g['kind'], []).append(float(x.mean()) / (float(x.std()) + 1e-12) * math.sqrt(len(x)))
        return {k: float(min(3., max(.5, 1. + .5 * max(by.get(k) or [0.])))) for k in M.kinds()}

    def cull(self, M, rows, day):
        """Every hour: an account whose LIVE record broke leaves at once, and a new one takes its place (drawn by the lessons of the state)."""
        rng = np.random.default_rng(5000 + int(self.st['gen']) * 100 + len(self.st['retired'])); out = 0; have = {gid(g) for g in self.st['pop']}
        W = (self.st.get('lessons') or {}).get('weights') or {}
        for i, r in enumerate(rows):
            lv = r.get('live') or {}
            if int(lv.get('n') or 0) >= 10 and (float(lv.get('t') or 0) < -2 or float(lv.get('dd_pct') or 0) < -20):
                for _ in range(50):
                    g = random_genome(rng, None, M, W)
                    if gid(g) not in have: break
                self.st['retired'] = (self.st['retired'] + [dict(id=r['id'], text=r['text'], day=day, fit_t=r['fit']['t'], why=f"נשבר בזמן אמת: חי t={lv.get('t')}, ירידה {lv.get('dd_pct')}%")])[-60:]
                self.st['pop'][i] = dict(g, born=day, parent='החליף חשבון שנשבר'); have.add(gid(g)); self._seen([g]); out += 1
        return out

    # ---- one step (every hour): judge, meta, plans
    def step(self, h, day=None, extra=None):
        M = Market(h, extra); day = day or str(M.day[-1].date()); bred = None; culled = 0
        if self.st['day'] != day or not self.st['pop']: bred = self.breed(M, day)
        pop = self.st['pop']; S = [score(M, g, g.get('born')) for g in pop]
        if bred is None:
            culled = self.cull(M, [s[0] for s in S], day)
            if culled: pop = self.st['pop']; S = [score(M, g, g.get('born')) for g in pop]
        rows = [s[0] for s in S]; P = np.vstack([s[1] for s in S]); X = np.vstack([net(M, p) for p in P])
        t_end = M.day[-1]; hold0 = t_end - pd.Timedelta(days=HOLD_DAYS); need = t_required(self.st['tested'])
        for r, g in zip(rows, pop):
            lv = r.get('live') or {}; r['parent'] = g.get('parent'); live_days = int(lv.get('n') or 0)
            r['champion'] = bool(r['fit']['t'] > 0 and r['hold']['t'] >= need and live_days >= LIVE_MIN_DAYS and float(lv.get('t') or 0) > -1)
            r['why'] = ('אלוף: עבר את הרף על ימים שלא שימשו לבחירה, והימים החיים לא סותרים' if r['champion'] else
                        f"HOLD t={r['hold']['t']} מתחת לרף {need}" if r['hold']['t'] < need else 'FIT שלילי' if r['fit']['t'] <= 0 else f'{live_days} מתוך {LIVE_MIN_DAYS} ימים חיים' if live_days < LIVE_MIN_DAYS else 'הימים החיים סותרים')
        mp, pick, tcell, cnt = meta_run(M, P, X); mx = net(M, mp); md = daily(M, mx); mh = md[md.index >= hold0]; started = self.st['started'] or day
        ml = md[md.index > (pd.Timestamp(started).tz_localize(md.index.tz) if md.index.tz is not None else pd.Timestamp(started))]
        def part(s):
            if len(s) < 5: return dict(n=int(len(s)), t=0., ret_pct=round(float(np.prod(1 + s.values) - 1) * 100, 2) if len(s) else 0., dd_pct=0.)
            v = np.cumprod(1 + s.values); return dict(n=int(len(s)), t=round(tstat(s.values), 2), ret_pct=round(float(v[-1] - 1) * 100, 2), dd_pct=round(float((v / np.maximum.accumulate(v) - 1).min()) * 100, 2))
        hold_bh = daily(M, np.r_[0., np.exp(M.r[1:]) - 1]); hb = hold_bh[hold_bh.index >= hold0]
        cnow = int(M.cell[-1]); best = int(np.argmax(tcell)); used = rows[int(pick[-1])] if pick[-1] >= 0 else None
        meta = dict(pos_now=round(float(mp[-1]), 2), follows=None if used is None else used['text'], follows_kind=None if used is None else used['kind'], hold=part(mh), live=part(ml), started=started,
                    value=round(float(1000 * np.prod(1 + ml.values)), 2) if len(ml) else 1000., holding_hold_pct=round(float(np.prod(1 + hb.values) - 1) * 100, 2),
                    experience=dict(bars_in_state=int(cnt[best, cnow]), best_in_state=rows[best]['text'], its_t_in_state=round(float(tcell[best]), 2), bar=META['t_min']),
                    why=('עומד בחוץ: לאף חשבון אין רשומה מעל הרף במצב הנוכחי של השוק' if used is None else "עומד כמו [" + used['text'] + "]: לו הרשומה הטובה ביותר במצב הנוכחי"))
        mlive_days = int(meta['live']['n']); meta['champion'] = bool(meta['hold']['t'] >= need and mlive_days >= LIVE_MIN_DAYS and meta['live']['t'] > -1)
        meta['judge'] = ('עבר את השופט: רשאי להצביע בלוח' if meta['champion'] else f"לא עבר את השופט (HOLD t={meta['hold']['t']}, הרף {need}; {mlive_days} ימים חיים): נייר בלבד, לא מצביע בלוח ולא משפיע על כסף")
        hm = M.day >= hold0                                                    # breadth: in how many of the market's states (seen at least 50 hours in HOLD) the account did not lose
        cells = [c for c in np.unique(M.cell[hm]) if (M.cell[hm] == c).sum() >= 50]
        for i, r in enumerate(rows):
            xs = X[i][hm]; cs = M.cell[hm]; okc = sum(1 for c in cells if xs[cs == c].sum() >= 0); r['states'] = dict(ok=int(okc), of=len(cells)); sk = (r.get('right') or {}).get('skill_pts') or 0.
            r['overall'] = round(r['hold']['t'] + r['hold']['dd_pct'] / 25. + sk / 5. + 2. * okc / max(1, len(cells)), 2)
        kinds = {}
        for r in rows:
            k = kinds.setdefault(r['kind'], dict(kind=r['kind'], he=KIND_HE[r['kind']], n=0, best_hold_t=-9., hold_pos=0, champions=0)); k['n'] += 1; k['best_hold_t'] = max(k['best_hold_t'], r['hold']['t']); k['hold_pos'] += int(r['hold']['ret_pct'] > 0); k['champions'] += int(r['champion'])
        profit = sorted(rows, key=lambda r: -r['hold']['t']); right = sorted([r for r in rows if r.get('right')], key=lambda r: -r['right']['skill_pts'])
        overall = sorted(rows, key=lambda r: -r['overall']); now_best = sorted(range(len(rows)), key=lambda i: -tcell[i])[:3]
        best_row = profit[0] if profit else None
        self._plans(M, rows, P, meta, mp); self.st['last'] = dict(t=str(M.idx[-1]), meta_value=meta['value'], best_id=best_row['id'] if best_row else None); self.save()
        self.out = dict(ok=True, t=str(M.idx[-1]), market=M.now(), gen=self.st['gen'], tested=self.st['tested'], t_required=need, population=len(pop), bred=bred,
                        champions=[r for r in rows if r['champion']], profit=profit[:12], right=right[:12], overall=overall[:12], culled=culled,
                        now_best=[dict(text=rows[i]['text'], t_in_state=round(float(tcell[i]), 2), pos_now=rows[i]['pos_now']) for i in now_best if tcell[i] > -9],
                        data=sorted(M.have), kinds_available=M.kinds(), lessons=self.st.get('lessons'), space=sum(int(np.prod([len(v) for v in GRID[k].values()])) for k in M.kinds()), kinds=sorted(kinds.values(), key=lambda k: -k['best_hold_t']), meta=meta,
                        retired=self.st['retired'][-8:][::-1], plans=self.plan_view(), holding_hold_pct=meta['holding_hold_pct'],
                        best=None if best_row is None else dict(text=best_row['text'], hold=best_row['hold'], live=best_row.get('live'), value=round(1000 * (1 + (best_row.get('live') or {}).get('ret_pct', 0.) / 100), 2)),
                        rules=dict(cost_pct=COST * 100, hold_days=HOLD_DAYS, live_min_days=LIVE_MIN_DAYS, state_k=STATE_K))
        return self.out

    # ---- plans: what each leader sees, where it stands, what would prove it wrong; closed with what happened
    def _plans(self, M, rows, P, meta, mp):
        O = self.st['open_plans']; px = float(M.c[-1]); t = str(M.idx[-1]); lead = sorted(range(len(rows)), key=lambda i: -rows[i]['hold']['t'])[:6]; closed = []
        items = [(rows[i]['id'], rows[i]['text'], rows[i]['kind'], float(P[i, -1])) for i in lead] + [('meta', KIND_HE['meta'], 'meta', float(mp[-1]))]
        for pid, text, kind, pos in items:
            side = 1 if pos > .05 else (-1 if pos < -.05 else 0); o = O.get(pid)
            if o and o['side'] != side:
                ret = (px / o['px'] - 1) * o['side'] - COST; closed.append(dict(id=pid, text=o['text'], kind=o['kind'], side=o['side'], opened=o['t'], closed=t, px_in=o['px'], px_out=px, ret_pct=round(ret * 100, 2), right=bool(ret > 0),
                                                                              saw=o.get('saw'), wrong_if=o.get('wrong_if'))); O.pop(pid); o = None
            if o is None and side != 0:
                s24, s168 = M.now()['horizons'][HZ_HE[24]]['he'], M.now()['horizons'][HZ_HE[168]]['he']
                O[pid] = dict(side=side, px=px, t=t, text=text, kind=kind, saw=f'יום: {s24}, שבוע: {s168}',
                              wrong_if=('המחיר יורד' if side > 0 else 'המחיר עולה') + f' {max(1.5, 2 * float(M.s[-1]) * math.sqrt(24) * 100):.1f}% מהכניסה בלי שהחשבון החליף צד')
        for k in [k for k in O if k not in {i[0] for i in items}]: O.pop(k)
        if closed:
            os.makedirs(os.path.dirname(self.plans), exist_ok=True)
            with open(self.plans, 'a', encoding='utf-8') as f:
                for c in closed: f.write(json.dumps(c, ensure_ascii=False) + '\n')

    def plan_view(self):
        done = []
        try:
            with open(self.plans, encoding='utf-8') as f:
                for ln in f:
                    try: done.append(json.loads(ln))
                    except Exception: continue
        except OSError: pass
        by = {}
        for c in done:
            b = by.setdefault(c['kind'], dict(kind=c['kind'], he=KIND_HE.get(c['kind'], c['kind']), n=0, right=0, sum_pct=0.)); b['n'] += 1; b['right'] += int(c['right']); b['sum_pct'] = round(b['sum_pct'] + c['ret_pct'], 2)
        return dict(open=[dict(id=k, **v, side_he={1: 'בפנים (קנוי)', -1: 'שורט'}[v['side']]) for k, v in self.st['open_plans'].items()], closed=done[-12:][::-1], by_kind=list(by.values()), n_closed=len(done))

    def view(self): return self.out or dict(ok=False, why='הזירה תיבנה בשעה הקרובה', gen=self.st['gen'], tested=self.st['tested'])


def _rcheck():
    """V0.11 F3 fix round (FB-13): between two units of this research work, wait while the engine's money step runs, and while the executors
    apply its plans (health.research_checkpoint: only in a research job's thread; elsewhere, and outside the engine, it returns at once)."""
    try:
        import health as _H
        _H.research_checkpoint()
    except Exception: pass
