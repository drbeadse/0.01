"""9.9.6: the scenario engine's price paths (its forecast part). Two models give the same object (PathSet), so the decision engine can be
run with either one and the difference between two runs is the forecast alone:

  F0  the bot's existing path model (the R62 family behind horizons.py): a random walk with the EWMA volatility known now (half-life one
      day of 5-minute returns), no drift, normal steps; the high and the low inside each step are drawn from the Brownian bridge.
  F1  new: filtered historical simulation of whole paths, the method of allhz.py (whose bands kept 79.0%-80.4% inside the 80% band from a
      minute to two weeks): N past windows of the same length are sampled from the last 730 days (each window had ended before now), and
      each window's log path, highs and lows included, is divided by the volatility known at its start and multiplied by the volatility
      known now. 'Which level comes first' is then read from real paths, not from a formula.

The three states of a horizon (fixed in advance, the same for both models, stored with every forecast): up = the price at the end is at
least +K_SIGMA x sigma_h above the reference, down = at least K_SIGMA x sigma_h below it, range = between. sigma_h = the standard
deviation of the last 24 hours of 5-minute log returns x sqrt(steps), a number that does not depend on the model. Path archetypes split
every path into one class (they sum to 100%): quiet range, false breakout up/down (touched one side, ended back inside), trend up/down
(touched one side early and ended beyond it), range break up/down (stayed inside for the first half, then broke and ended beyond), up then
down and down then up (touched both sides; the first touch names it).

Every forecast carries its model, version, time, horizon, reference price, the volatility used, the thresholds, a digest of its inputs,
how long it is valid and a quality record: stale, missing or conflicting data put the planner in a safe mode decided in advance (no new
exposure); too few past windows or no volatility mean 'no probability' (shown as such, never guessed). Nothing here sends an order."""
import hashlib, math
import numpy as np

VERSION = {'F0': 'F0-gauss-ewma-1', 'F1': 'F1-fhs-paths-1'}
STEP_S = 300                  # one step = one 5-minute bar
K_SIGMA = .5                  # the three states: beyond +-0.5 sigma of the horizon
ROLL_DAYS = 730               # F1 learns from the windows that ended in the last two years (allhz: the calibrated choice)
MIN_SAMPLES = 200             # fewer eligible past windows: no probability
VOL_W_SHORT = 288             # the volatility window in 5-minute bars: 24 hours for horizons under a day
VOL_W_LONG = 8640             # 30 days for a day or more
F0_HALFLIFE = 288             # F0: EWMA half-life of one day (R62)
SIG_FLOOR = .2                # a past window's volatility below 0.2 x the median of the eligible ones is raised to it
REF_W = 288                   # sigma_h of the state thresholds: 24 hours of 5-minute returns
STALE_S = 900                 # the last bar older than 15 minutes: stale (the engine's data.dq_candles_max_s)
MISSING_MAX = .10             # more than 10% of the last 24 hours of bars missing: safe mode
CONFLICT_MAX = .01            # the exchange price and the bars more than 1% apart: safe mode
VALID_S = 3600                # a forecast is used for at most an hour; a new one is a new record
ARCH = ('quiet_range', 'false_up', 'false_down', 'trend_up', 'trend_down', 'break_up', 'break_down', 'up_then_down', 'down_then_up')
ARCH_HE = {'quiet_range': 'דשדוש שקט', 'false_up': 'פריצת שווא למעלה (חזר לטווח)', 'false_down': 'שבירת שווא למטה (חזר לטווח)',
           'trend_up': 'עלייה רציפה', 'trend_down': 'ירידה רציפה', 'break_up': 'דשדוש שנפרץ למעלה', 'break_down': 'דשדוש שנשבר למטה',
           'up_then_down': 'עלייה ואז ירידה', 'down_then_up': 'ירידה ואז התאוששות'}
STATE_HE = {'up': 'עלייה', 'down': 'ירידה', 'range': 'דשדוש'}


class Bars:
    """5-minute bars known up to now. t = the time the bar is complete (its close, seconds since 1970), h, l, c = its high, low and
    close. The log arrays and the volatility of each window are computed once."""

    def __init__(self, t, h, l, c):
        self.t = np.asarray(t, np.int64); self.h = np.asarray(h, float); self.l = np.asarray(l, float); self.c = np.asarray(c, float)
        self.lc = np.log(self.c); self.lh = np.log(self.h); self.ll = np.log(self.l); self._vol = {}; self._ewma = {}

    def __len__(self): return len(self.t)

    @classmethod
    def from_minutes(cls, t_open, o, h, l, c):
        """From 1-minute candles stamped with their open time (seconds): each 5-minute bar covers [k*300, (k+1)*300) and is complete at
        (k+1)*300. Only bars that hold at least one minute exist (a hole in the data is a hole here, so it can be seen)."""
        t_open = np.asarray(t_open, np.int64); k = t_open // STEP_S
        cut = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; end = np.r_[cut[1:], len(k)]
        hh = np.maximum.reduceat(np.asarray(h, float), cut); ll = np.minimum.reduceat(np.asarray(l, float), cut); cc = np.asarray(c, float)[end - 1]
        return cls((k[cut] + 1) * STEP_S, hh, ll, cc)

    def vol(self, w):
        """The volatility known at each bar: the standard deviation of the last w log returns, the bar's own return included."""
        if w not in self._vol:
            r = np.r_[np.nan, np.diff(self.lc)]; n = len(r); out = np.full(n, np.nan)
            if n > w:
                x = np.nan_to_num(r); cs = np.cumsum(np.r_[0., x]); cs2 = np.cumsum(np.r_[0., x * x]); ok = np.cumsum(np.r_[0., np.isfinite(r)])
                m_ = ok[w:] - ok[:-w]; s1 = cs[w:] - cs[:-w]; s2 = cs2[w:] - cs2[:-w]
                with np.errstate(invalid='ignore', divide='ignore'):
                    var = (s2 - s1 * s1 / m_) / (m_ - 1)
                v = np.sqrt(np.clip(var, 0, None)); v[m_ < max(5, w // 2)] = np.nan; out[w - 1:] = v
            self._vol[w] = out
        return self._vol[w]

    def ewma(self, halflife=F0_HALFLIFE):
        """F0's volatility: EWMA of squared 5-minute log returns (adjust=False), known at each bar."""
        if halflife not in self._ewma:
            import pandas as pd
            r = np.r_[0., np.diff(self.lc)]
            self._ewma[halflife] = np.sqrt(pd.Series(r * r).ewm(halflife=halflife, adjust=False).mean().to_numpy())
        return self._ewma[halflife]

    def idx_at(self, T):
        """The last bar complete at or before time T (seconds), -1 if none."""
        return int(np.searchsorted(self.t, int(T), side='right')) - 1


class PathSet:
    """N paths of n steps from the reference price at t0: c, h, l = log(price / ref) of each step's close, high and low (step 0 = now)."""

    def __init__(self, model, t0, i0, ref, n, c=None, h=None, l=None, sig=None, sig_ref=None, seed=None, samples=0, quality=None, note=None):
        self.model = model; self.version = VERSION.get(model, model); self.t0 = int(t0); self.i0 = int(i0); self.ref = float(ref); self.n = int(n)
        self.c, self.h, self.l = c, h, l; self.sig = sig; self.sig_ref = sig_ref; self.seed = seed; self.samples = int(samples)
        self.quality = quality or {}; self.note = note
        self.no_prob = c is None or sig_ref is None or not np.isfinite(sig_ref)
        self.N = 0 if c is None else int(c.shape[0])
        self.valid_until = self.t0 + min(VALID_S, self.n * STEP_S)

    @property
    def sig_h(self):
        return None if self.sig_ref is None else float(self.sig_ref * math.sqrt(max(self.n, 1)))

    def thresholds(self, k=K_SIGMA):
        s = self.sig_h
        if s is None or not np.isfinite(s): return None
        return dict(k=k, up=round(self.ref * math.exp(k * s), 2), down=round(self.ref * math.exp(-k * s), 2), sigma_h=round(s, 6))

    def digest(self, bars=None):
        """A short hash of what the forecast was made from: the model, the last known bar and the 24 hours before it, the settings."""
        h_ = hashlib.sha256(); h_.update(f'{self.version}|{self.t0}|{self.i0}|{self.n}|{self.N}|{self.seed}|{self.ref:.2f}'.encode())
        if bars is not None and self.i0 >= 0:
            a = max(0, self.i0 - REF_W + 1); h_.update(np.round(bars.c[a:self.i0 + 1], 2).tobytes())
        return h_.hexdigest()[:16]


def sig_ref_at(bars, i0):
    v = bars.vol(REF_W)[i0] if 0 <= i0 < len(bars) else np.nan
    return float(v) if np.isfinite(v) and v > 0 else None


def seed_of(t0, salt=0):
    """A fixed seed per decision time, so a decision can be computed again exactly (same data, same model, same settings)."""
    return int(hashlib.sha256(f'{int(t0)}|{salt}'.encode()).hexdigest()[:8], 16)


def quality(bars, i0, now=None, quote_mid=None):
    """The data the decision leans on: stale, missing, conflicting, too short. safe_mode: no new exposure (decided in advance)."""
    fl = []; now = int(now if now is not None else (bars.t[i0] if i0 >= 0 else 0))
    if i0 < 0 or len(bars) == 0: return dict(ok=False, safe_mode=True, no_prob=True, flags=[dict(k='none', why='אין נתוני מחיר')], age_s=None)
    age = now - int(bars.t[i0])
    if age > STALE_S: fl.append(dict(k='stale', why=f'הנר האחרון בן {age / 60:.0f} דקות'))
    a = bars.idx_at(bars.t[i0] - 86400); have = i0 - a; miss = max(0., 1. - have / 288.)
    if miss > MISSING_MAX: fl.append(dict(k='missing', why=f'חסרים {miss * 100:.0f}% מהנרות של 24 השעות האחרונות'))
    flat = int(np.sum((bars.h[max(0, i0 - 287):i0 + 1] - bars.l[max(0, i0 - 287):i0 + 1]) <= 0))
    if flat > 72: fl.append(dict(k='flat', why=f'{flat} נרות של 5 דקות בלי תנועה ב-24 השעות האחרונות (נתון ממולא?)'))
    if quote_mid:
        d_ = abs(float(quote_mid) / float(bars.c[i0]) - 1)
        if d_ > CONFLICT_MAX: fl.append(dict(k='conflict', why=f'המחיר בבורסה רחוק {d_ * 100:.1f}% מהנרות'))
    sr = sig_ref_at(bars, i0)
    if sr is None: fl.append(dict(k='novol', why='אין תנודתיות של 24 השעות האחרונות'))
    safe = any(f['k'] in ('stale', 'missing', 'conflict', 'flat') for f in fl)
    return dict(ok=not fl, safe_mode=safe, no_prob=sr is None, flags=fl, age_s=age, missing_pct=round(miss * 100, 1))


def f1_paths(bars, i0, n, N=1000, seed=None, roll_days=ROLL_DAYS, vol_w=None, now=None, quote_mid=None, ref=None):
    """F1: N past windows of n steps that had ended by bar i0, from the last roll_days, each scaled by vol now / vol at its start."""
    q = quality(bars, i0, now, quote_mid); sr = sig_ref_at(bars, i0) if i0 >= 0 else None
    w = vol_w or (VOL_W_LONG if n * STEP_S >= 86400 else VOL_W_SHORT); t0 = int(now if now is not None else bars.t[i0]); ref = float(ref or bars.c[i0])
    sig = bars.vol(w); seed = seed_of(t0, 1) if seed is None else seed
    s_lo = bars.idx_at(bars.t[i0] - roll_days * 86400) + 1; s_hi = i0 - n
    if s_hi < s_lo or not np.isfinite(sig[i0]):
        return PathSet('F1', t0, i0, ref, n, sig=None, sig_ref=sr, seed=seed, quality=dict(q, no_prob=True), note='אין מספיק חלונות עבר')
    cand = np.arange(s_lo, s_hi + 1); cand = cand[np.isfinite(sig[cand]) & (sig[cand] > 0) & ((bars.t[cand + n] - bars.t[cand]) == n * STEP_S)]   # whole windows only
    if len(cand) < MIN_SAMPLES:
        return PathSet('F1', t0, i0, ref, n, sig=None, sig_ref=sr, seed=seed, samples=len(cand), quality=dict(q, no_prob=True), note=f'רק {len(cand)} חלונות עבר')
    rng = np.random.default_rng(seed); pick = rng.choice(cand, size=N, replace=len(cand) < N)
    fl = SIG_FLOOR * float(np.median(sig[cand])); f = (float(sig[i0]) / np.maximum(sig[pick], fl)).astype(np.float32)
    ix = pick[:, None] + np.arange(n + 1)[None, :]; base = bars.lc[pick][:, None]
    c = ((bars.lc[ix] - base) * f[:, None]).astype(np.float32); h = ((bars.lh[ix] - base) * f[:, None]).astype(np.float32)
    l = ((bars.ll[ix] - base) * f[:, None]).astype(np.float32); h[:, 0] = 0.; l[:, 0] = 0.
    np.maximum(h, c, out=h); np.minimum(l, c, out=l)
    return PathSet('F1', t0, i0, ref, n, c, h, l, sig=float(sig[i0]), sig_ref=sr, seed=seed, samples=len(cand), quality=q)


def f0_paths(bars, i0, n, N=1000, seed=None, now=None, quote_mid=None, ref=None):
    """F0: a driftless random walk with the EWMA volatility known now; each step's high and low from the Brownian bridge (exact for a
    Brownian motion between two closes)."""
    q = quality(bars, i0, now, quote_mid); sr = sig_ref_at(bars, i0) if i0 >= 0 else None
    t0 = int(now if now is not None else bars.t[i0]); ref = float(ref or bars.c[i0]); seed = seed_of(t0, 0) if seed is None else seed
    s1 = float(bars.ewma()[i0]) if i0 >= 0 else float('nan')
    if not np.isfinite(s1) or s1 <= 0: return PathSet('F0', t0, i0, ref, n, sig=None, sig_ref=sr, seed=seed, quality=dict(q, no_prob=True), note='אין תנודתיות')
    rng = np.random.default_rng(seed); inc = (rng.standard_normal((N, n)) * s1).astype(np.float32)
    c = np.zeros((N, n + 1), np.float32); np.cumsum(inc, axis=1, out=c[:, 1:])
    a, b = c[:, :-1], c[:, 1:]; d2 = (b - a) ** 2; s2 = s1 * s1
    u1 = rng.random((N, n)); u2 = rng.random((N, n))
    h = np.zeros_like(c); l = np.zeros_like(c)
    h[:, 1:] = (a + b + np.sqrt(d2 - 2 * s2 * np.log(u1))) / 2; l[:, 1:] = (a + b - np.sqrt(d2 - 2 * s2 * np.log(u2))) / 2
    return PathSet('F0', t0, i0, ref, n, c, h, l, sig=s1, sig_ref=sr, seed=seed, samples=10 ** 9, quality=q)


def make(model, bars, i0, n, N=1000, seed=None, now=None, quote_mid=None, ref=None):
    return (f1_paths if model == 'F1' else f0_paths)(bars, i0, n, N=N, seed=seed, now=now, quote_mid=quote_mid, ref=ref)


def _first(mask):
    """The first step where mask is true in each row, n+1 when never (mask: N x (n+1))."""
    hit = mask.any(axis=1); out = np.where(hit, mask.argmax(axis=1), mask.shape[1]); return out


def classify(c, h, l, u, d):
    """Each path's end state and archetype for the thresholds u > 0 > d (log). Returns (state[N] in 0 up / 1 down / 2 range, arch[N])."""
    n = c.shape[1] - 1; end = c[:, -1]; tu = _first(h >= u); td = _first(l <= d)
    st = np.where(end >= u, 0, np.where(end <= d, 1, 2)); ar = np.zeros(len(end), np.int8)
    only_u = (tu <= n) & (td > n); only_d = (td <= n) & (tu > n); both = (tu <= n) & (td <= n)
    ar[only_u & (end < u)] = 1; ar[only_d & (end > d)] = 2
    late = n / 2.
    ar[only_u & (end >= u) & (tu <= late)] = 3; ar[only_d & (end <= d) & (td <= late)] = 4
    ar[only_u & (end >= u) & (tu > late)] = 5; ar[only_d & (end <= d) & (td > late)] = 6
    ar[both & (tu < td)] = 7; ar[both & (td < tu)] = 8
    ar[both & (td == tu)] = np.where(end[both & (td == tu)] >= 0, 8, 7)            # both inside one step: the end decides (rare)
    return st, ar


def summarize(ps, k=K_SIGMA):
    """The forecast record: the three states (they sum to 100%), the archetypes, quantiles of the end, the high and the low, and when the
    model has no valid probability, None with the reason."""
    th = ps.thresholds(k)
    out = dict(model=ps.model, version=ps.version, t0=ps.t0, i0=ps.i0, horizon_s=ps.n * STEP_S, steps=ps.n, ref=round(ps.ref, 2), thresholds=th,
               sigma=ps.sig, n_paths=ps.N, samples=ps.samples, seed=ps.seed, valid_until=ps.valid_until, quality=ps.quality, no_prob=bool(ps.no_prob or th is None))
    if out['no_prob']:
        out.update(probs=None, archetypes=None, why=ps.note or 'אין מספיק מידע להערכת הסתברות'); return out
    s = th['sigma_h']; u, d = k * s, -k * s; st, ar = classify(ps.c, ps.h, ps.l, u, d); N = float(len(st))
    out['probs'] = {nm: round(float(np.sum(st == i)) / N, 4) for i, nm in enumerate(('up', 'down', 'range'))}
    out['archetypes'] = {nm: round(float(np.sum(ar == i)) / N, 4) for i, nm in enumerate(ARCH)}
    qs = (.05, .25, .5, .75, .95)
    out['end_q'] = [round(ps.ref * math.exp(float(x)), 2) for x in np.quantile(ps.c[:, -1], qs)]
    out['high_q'] = [round(ps.ref * math.exp(float(x)), 2) for x in np.quantile(ps.h.max(axis=1), qs)]
    out['low_q'] = [round(ps.ref * math.exp(float(x)), 2) for x in np.quantile(ps.l.min(axis=1), qs)]
    return out


def realized(bars, i0, n, ref=None):
    """What really happened after bar i0 over n steps, in the PathSet layout (one path), or None when the data does not reach that far
    or has a hole (a missing bar makes the order of events unknown)."""
    if i0 < 0 or i0 + n >= len(bars) or bars.t[i0 + n] - bars.t[i0] != n * STEP_S: return None
    ref = float(ref or bars.c[i0]); lr = math.log(ref)
    c = (bars.lc[i0:i0 + n + 1] - lr)[None, :]; h = (bars.lh[i0:i0 + n + 1] - lr)[None, :].copy(); l = (bars.ll[i0:i0 + n + 1] - lr)[None, :].copy()
    h[:, 0] = c[:, 0]; l[:, 0] = c[:, 0]
    return c, h, l


def grade(fc, bars, k=K_SIGMA):
    """One forecast against its outcome: the realized state and archetype, the multi-class Brier score of the three states, the log score
    and the probability given to what happened. None while the outcome is not known yet."""
    if fc.get('no_prob') or not fc.get('probs'): return None
    r = realized(bars, fc['i0'], fc['steps'], fc['ref'])
    if r is None: return None
    s = fc['thresholds']['sigma_h']; st, ar = classify(r[0], r[1], r[2], k * s, -k * s)
    nm = ('up', 'down', 'range')[int(st[0])]; p = fc['probs']; o = {x: 1. if x == nm else 0. for x in ('up', 'down', 'range')}
    brier = sum((p[x] - o[x]) ** 2 for x in o); pr = max(p[nm], 1e-4)
    return dict(state=nm, archetype=ARCH[int(ar[0])], brier=round(brier, 5), log=round(-math.log(pr), 5), p_seen=p[nm],
                p_arch=(fc.get('archetypes') or {}).get(ARCH[int(ar[0])]))
