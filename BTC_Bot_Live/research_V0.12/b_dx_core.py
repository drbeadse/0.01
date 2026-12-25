"""research_V0.12, batches DX-MD, DX-PD and DX-ST: what the three share (PREREG.md section 11, 2.2, 2.3, 2.7, 2.8).

  data      the Bitstamp minutes of 2013-01-01..2025-12-08 on batch CM's day axis (b_cm_core.minutes), sigma-hat per day known before the day opens, the
            intraday profile, the days that TF0 left in. No day of S3 is read: every array ends on 2025-12-08
  blocks    a day-block bootstrap (stationary, 2.8) of ratios of day sums. A statistic of candles is sum(y) / sum(n) over days; every phase and every overlapping
            window of a day enters its day, and the mean block is at least twice the candle's length, so the interval knows that they overlap
  causes    beside DX-PD's label, for what can make it depart without any structure: Roll's estimate of the bounce between bid and ask, and two yardsticks for a
            volatility that rises after falls. They decide nothing
  words     the lines that the result files share

Time axis: days since 2013-01-01 (l2_c1_frames.D0), 1,440 minutes each, prices as natural logs. EPS: levels are compared in logs, and a level that is met to the
cent counts as met; one cent is never smaller than 1e-8 of the price."""
import sys; sys.dont_write_bytecode = True
import math, os, warnings

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np
from numba import njit
import lib, lib_stats as LS
import b_cm as CM, b_cm_core as C

F, W, S = C.F, C.W, C.S
EPS = 1e-12; MOVE = C.MOVE; A17, A18, A22, AE = C.A17, C.A18, C.A22, C.AE
WINDOWS = {'S1i': (A18, A22), 'S2': (A22, AE)}; SPAN = ('2018-01-01', '2025-12-08'); STOP = CM.STOP
ROW = {'DX-MD': 1, 'DX-PD': 2, 'DX-ST': 3, 'DX-EX': 4, 'DX-HV': 5}                          # 2.8: the arm index of batch 8 is the row's position in section 11's table
B_DRAWS = C.B_DRAWS; NEEDS = ('TF0', 'HV', 'CM'); NOTE = 'descriptive: no alpha, no source, no rule'


# ------------------------------------------------------------------ data
def key(ctx): return next(iter(ctx.keys.values()))                                        # the registered key that lib's forecast functions ask for

def sigma(ctx):
    """(sigma-hat^2 of day d, known when d opens (2.5), on the days of the axis; the day of the first HAR forecast). The closes are those of the minutes stamped on each day ('utc0'), so
    that nothing of day d enters (L1) and no minute of 2025-12-09 is read. They matter only before the first HAR forecast (`switch`): from it on sigma-hat does not
    use closes"""
    x = C.day_inputs(AE, key(ctx), 'utc0')
    if not np.isfinite(x['hv'][A18:]).all(): raise RuntimeError('a day from 2018 on has no sigma-hat')
    return x['hv'], x['switch']

def days_left(ctx): return CM.left(ctx)[:AE]                                             # False on the days of a year that TF0.2 removed

def roll(lc, first, ok):
    """per window Roll's (1984) estimate of the bounce between bid and ask, in bp to each side: sqrt(-cov(r_t, r_t-1)) of the one-minute log returns, minutes without a trade as they are;
    None when the covariance is not negative. No upper limit of the bounce: a side of the last trade that tends to persist lowers it (a share rho of the sides kept reads 1 - rho times
    the bounce), a true reversal from minute to minute raises it. lc: the log closes of the minutes from day `first` on; ok: the days that count"""
    out = {}
    for k, (a, b) in WINDOWS.items():
        r = np.diff(lc[(a - first) * 1440 - 1:(b - first) * 1440]); m = np.repeat(ok[a:b], 1440); p = m[1:] & m[:-1]; x, y = r[1:][p], r[:-1][p]; c = float(np.mean((x - x.mean()) * (y - y.mean()))) if len(x) else 0.; out[k] = 1e4 * math.sqrt(-c) if c < 0 else None
    return out

def whole_minutes(day0, day1, missing):
    """True for every minute of the days [day0, day1) of the axis that the store holds. missing: how many the minutes of C.minutes lack; with none there is nothing to look up"""
    out = np.ones((day1 - day0) * 1440, bool)
    if missing:
        out[:] = False; st = lib.store()
        for y in range(day0, day1, 365): out[np.asarray(st.m1(C.D0 + y, C.D0 + min(y + 365, day1))['em'], np.int64) - (C.D0 + day0) * 1440] = True
    return out

def after_falls(lc, first, ok, held):
    """per window two yardsticks for a volatility that rises after falls within the day (the owner's session, decisions PATH-2 and PATH-R2 of 2026-12-25, 01:32 and 04:23 UTC; exactly the forms that the
    independent check measured on its worlds): the Pearson correlation of sign(r_h) x sqrt(|r_h|) with log RV(h+1) - log RV(h), the change (`r`), and with log RV(h+1), the level (`level`), over the same
    pairs of hours. The change alone misses a rise that fades within the hour: that rise is in RV(h) already. r_h: the log return of UTC hour h; RV: the sum of the squares of its twelve 5-minute log
    returns, plus 1e-14 inside the log. An hour with RV 0 or with a minute that the store does not hold is left out with both its pairs, so is an hour of a day that TF0 removed. Negative: the volatility
    rises after falls. {window: dict(r, level, pairs, hours_left_out)}, r and level None without a correlation. held: whole_minutes of the same days as lc"""
    out = {}
    for k, (a, b) in WINDOWS.items():
        x = np.diff(lc[(a - first) * 1440 - 1:(b - first) * 1440:5]).reshape(-1, 12); r = x.sum(1); v = (x * x).sum(1); on = (v > 0) & held[(a - first) * 1440:(b - first) * 1440].reshape(-1, 60).all(1); day = np.repeat(ok[a:b], 24)
        p = on[1:] & on[:-1] & day[1:] & day[:-1]; g = np.log(v + 1e-14); u, w, z = (np.sign(r) * np.sqrt(np.abs(r)))[:-1][p], (g[1:] - g[:-1])[p], g[1:][p]
        out[k] = dict(r=float(np.corrcoef(u, w)[0, 1]) if len(u) > 2 and u.std() > 0 and w.std() > 0 else None, level=float(np.corrcoef(u, z)[0, 1]) if len(u) > 2 and u.std() > 0 and z.std() > 0 else None, pairs=int(p.sum()), hours_left_out=int((day & ~on).sum()))
    return out

def share(cum, ver, d, e, LM):
    """the part of the profile's days that the minutes e .. e + LM after the open of day d cover (2.5): whole days count 1 each, the rest by the profile of d's
    refit. sigma_f^2 = sigma-hat^2 x share"""
    q, r = divmod(LM, 1440); return q + cum[ver[d], e + r] - cum[ver[d], e]

def window_of(day, end_min):
    """0 for S1i, 1 for S2, -1 for a candle that does not lie wholly inside one of them (the horizon rule, L11). day: the day it starts, end_min: its end"""
    return np.where((day >= A18) & (end_min <= A22 * 1440), 0, np.where((day >= A22) & (end_min <= AE * 1440), 1, -1))


# ------------------------------------------------------------------ the day-block bootstrap
def block_days(x, LM):
    """the mean block (2.7 F3): the largest of 10 days, twice the candle's length and Politis-White's length of the daily series x (empty days filled with its mean)"""
    x = np.asarray(x, float); m = np.isfinite(x); y = np.where(m, x, x[m].mean() if m.any() else 0.); return float(max(10., 2. * math.ceil(LM / 1440.), S.block_len(y, 10.)))

def draws(n, block, seed, B=B_DRAWS):
    """B x n: how often each day is drawn (lib_stats.sb_indices, 250 draws at a time)"""
    g = np.random.default_rng(seed); out = np.empty((B, n), np.float32)
    for a in range(0, B, 250):
        idx = LS.sb_indices(n, min(250, B - a), block, rng=g)
        for i, r in enumerate(idx): out[a + i] = np.bincount(r, minlength=n)
    return out

def ratios(num, den, wt):
    """columns of day sums -> {est, lo, hi, se}: sum(num) / sum(den) with the 5% and 95% points and the SD of its draws; NaN where nothing is counted"""
    num, den = (np.asarray(x, np.float32).reshape(len(x), -1) for x in (num, den)); den = np.broadcast_to(den, num.shape)
    with np.errstate(invalid='ignore', divide='ignore'), warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)                                     # a column without a single candle gives NaN, and that is meant
        est = num.sum(0, dtype=float) / den.sum(0, dtype=float); q = (wt @ num) / (wt @ den)
        lo, hi = np.nanquantile(q, (.05, .95), axis=0) if len(q) else (est * np.nan,) * 2; se = np.nanstd(q, axis=0, ddof=1)
    return dict(est=est, lo=lo, hi=hi, se=se)


# ------------------------------------------------------------------ words
def num(x, f='.3f'): return 'undefined' if x is None or not math.isfinite(x) else format(x, f)
def pct(x, d=1): return 'undefined' if x is None or not math.isfinite(x) else f'{100 * x:.{d}f}%'
def table(rows, cols):
    """a text table: cols = [(title, function of a row, width)]"""
    f = lambda c, w: str(c).rjust(w) if w > 0 else str(c).ljust(-w); return [' '.join(f(t, w) for t, _, w in cols).rstrip()] + [' '.join(f(g(r), w) for _, g, w in cols).rstrip() for r in rows]
STRICT = 'at a strict rule; weak structure can be missed'
PLANTS = ('a part of the moves, 0.5% of the minute variance, that turns back with a half-life of 30 minutes', 'the same with 2% and 2 hours', "a trend for 6 hours at a time that adds 2% to each minute's move", 'the same with 5%')
CLUSTERED = 'where it does, 2 to 3 bp can be enough for DX-PD'; ST_BOUNCE = '0 of 40 with a bounce of 1 to 8 bp'
def strict(k, n, k0, n0, draws):
    """how often a rule finds what was planted in synthetic worlds of the same length: k of n worlds per kind of PLANTS, k0 of n0 without structure. draws: how many random paths a world of the study had at most"""
    return f"  How strict: on synthetic worlds of the same length the rule departs in {k0} of {n0} without structure (a bounce between bid and ask of up to 3 bp to each side among them, in worlds whose volatility does not cluster within the day; {CLUSTERED}; of a volatility that rises after falls only a weak one, so the {k0} covers weak leverage only), and with a planted structure in " + '; '.join(f'{a} of {b} ({t})' for a, b, t in zip(k, n, PLANTS)) + f'. A small study: 20 to 200 worlds of a kind without structure, 20 of a planted kind, each world with at most {draws}; the run itself uses 2,000.'

# What can make DX-PD depart without any structure (the owner's session: decision 22, PATH-1, PATH-2, PATH-R1 and PATH-R2). The sentences have one form, whatever the numbers read: none of them rules a cause out.
# The counts and readings are those of the size study, of the two independent checks and of the repair after them, all of them on synthetic worlds of the real length
BOUNCES = 'where the volatility changes from day to day only, 3 bp in both windows 0 of 30, in a repeat 2 of 16; 1 bp with 8 bp 0 of 40; 3 bp with 8 bp 5 of 40; 5 bp in both 5 of 8; 8 bp in both 8 of 8; 5 bp with half of the sides kept 9 of 20; 8 bp with 65% kept 20 of 20; where it also clusters within the day, 3 bp in both 8 of 8; 2.5 bp 6 of 6; 2 bp 2 of 8; 1.5 bp 0 of 6; 1 bp with 8 bp 0 of 6; 3 bp when the bounce grows with the volatility 0 of 8, with its square root 0 of 6'
FALLS = "a correlation of 0.3 between a minute's fall and the next shock of the volatility: 0 or 1 of 12, depending on the random signs; 0.4: 8 of 12; 0.5: 12 of 12, all three with a half-life of the volatility of 2.3 hours; with 35 minutes 0.3: 2 of 6, 0.5: 6 of 6; with 10 minutes 0.5: 3 of 3; from day to day only, 0.4: 0 of 31, 0.7: 0 of 10; within the day and from day to day, 0.15 and 0.3: 0 of 14, 0.3 and 0.5: 1 of 20, 0.5 and 0.7: 8 of 8"
YARD = 'the correlation of an hour\'s return (its signed root) with the change of the log realized variance to the next hour'; LEVEL = 'with the level of the log realized variance of that next hour'; NEAR_ZERO = 'a value near zero does not rule this cause out'
YARD_WORLDS = 'the change reads -0.07 at 0.3, -0.10 at 0.4 and -0.13 at 0.5 when a rise of the volatility has a half-life of 2.3 hours; when it fades within the hour the change reads near zero (35 minutes, 0.5: 0.00 to -0.04) or positive (10 minutes, 0.5: +0.12 to +0.15), although the rule departs there'
LEVEL_WORLDS = 'the level reads at 0.5 -0.02 to -0.05 with a half-life of 10 minutes, -0.11 to -0.16 with 35 minutes, -0.13 to -0.16 with 2.3 hours and -0.07 to -0.10 with 11.5 hours (7 to 11 worlds each), and -0.015 to +0.017 without such a rise (93 worlds, 61 of them with a bounce)'
READ = f"in synthetic worlds, by the correlation between a minute's fall and the next shock of the volatility: {YARD_WORLDS}; {LEVEL_WORLDS}; no limit either way: the worlds are synthetic"
def _roll(est): return "Roll's estimate of it, to each side: " + ', '.join(f"{k} {'no estimate' if v is None else f'{v:.2f} bp'}" for k, v in est.items()) + ', read from the prices; too low when the side of the last trade tends to persist, so it is no upper limit'
def _falls(est):
    f = lambda q: ', '.join(f"{k} {'no estimate' if v[q] is None else format(v[q], '+.3f')}" for k, v in est.items()); return f"{YARD}: {f('r')}; {LEVEL}: {f('level')} (pairs of hours: {', '.join(f'{k} {v['pairs']}' for k, v in est.items())}); {NEAR_ZERO}"
def causes(roll_, falls):
    """the lines beside a label for which DX-PD departs, from roll() and after_falls(): the two causes, each with its numbers and with what the synthetic worlds say"""
    return [f"  a bounce between bid and ask could do this without any structure; {_roll(roll_)} (synthetic worlds without structure in which DX-PD's rule departs, by the bounce to each side: {BOUNCES}; which kind of volatility the prices read here have is not measured).",
            f"  a volatility that rises after falls within the day could do this without any structure as well; {_falls(falls)}.",
            f"    What these two numbers read {READ}.", f"    Synthetic worlds without structure in which DX-PD's rule departs, by strength: {FALLS}."]
def bounce_line(est): return f'  A bounce between bid and ask: {_roll(est)}. It decides no label.'
def falls_line(est): return f'  A volatility that rises after falls within the day: {_falls(est)}. They decide no label. What they read {READ}.'
def yes(x): return 'yes' if x else 'no'
def blocked(ctx): return None if ctx.gates['TF0'].get('passed') else STOP
def data_line(ctx): return 'Bitstamp minutes 2018-01-01..2025-12-08, windows S1i (2018-2021) and S2 (2022 to 2025-12-08); S3 (from 2025-12-09) was not read' + (f"; years left out by TF0: {ctx.gates['TF0']['years_removed_intraday']}" if ctx.gates['TF0'].get('years_removed_intraday') else '')


# ------------------------------------------------------------------ dry worlds
REVERT = ((.95, 10.), (.95, 10.)); GO_ON = ((.03, -60.), (.03, -60.)); NONE = ((0., 10.), (0., 10.))     # b_cm.planted_path: (share of the variance, minutes) in up and down states
def plant(*segments, **k):
    """a store from 2015-12-01 on with the structure `segments` in S1i and before, in S2 and (as in S2) after it; without quotes"""
    return CM.plant(*segments, *segments[-1:], quotes_=False, **k)

def gates(passed=True, pd=None, bad=(), **k):
    """the gate.json files that a dry run finds: TF0's (b_cm.tf0), HV's, CM's and DX-PD's"""
    return dict(CM.tf0(bad=bad, **k) if passed else dict(TF0=dict(passed=False, stop_reason=STOP)), HV=dict(passed=True), CM=dict(passed=True, cmr={}, structural_support='not yet known'), **{'DX-PD': dict(passed=True, departs=pd, five_minutes_per_window=None if pd is None else dict.fromkeys(WINDOWS, pd), volatility_after_falls={w: dict(r=-.05, level=-.06, pairs=1000, hours_left_out=0) for w in WINDOWS})})

def wtype(ctx): return 0 if ctx.dry is None else R.W_W0 if ctx.dry == 'W0' else R.W_PW


if __name__ == '__main__': print(__doc__)
