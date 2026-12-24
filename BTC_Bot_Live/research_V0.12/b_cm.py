"""research_V0.12 batch CM: counter-moves inside trends across frames (PREREG.md section 8 with CM-b and CM-c of section 16; 2.3, 2.5-2.9, 2.13, 2.14).

  CMQ   does the trend state T20 sharpen the forecast of a counter-move's depth? 4h and 12h, Holm over the two (S-U). Uncentred (CM-b). Beside: 1d and
        1w under T12, counted readouts
  CMR   after a counter-move of 0.5%, does the trend resume more than a matched control says? 1h and 4h, rises in down states (R-up, predicted
        negative) and falls in up states (F-down, predicted positive). Every event counts once (CM-c); the registered daily average is printed
        beside. The two 4h arms are tested (S-S: Holm over the two and pooled t >= the seen bar of out/power.csv); the two 1h arms lie below the power
        gate and are estimates. Counted readings: entry one minute earlier; the same statistic on candles whose minutes are shuffled
  CMD   descriptive, no alpha: Q1 frequency, R1d (CMR's endpoint for 1d under T12), Q3 (does a resting buy at -0.5% reach +0.5% less often in a
        falling trend?), and the census of counter-move depth per frame

Statistics, bars and families are L2's (b_cm_core.py; power.csv). Windows S1i and S2; S3 kills only (2.3) and is read for the six arms of CMQ and CMR and
for nothing else. Two conditions of the owner's session (2026-12-24, before the run) can only take a pass away: it has to hold with T20 from the 00:00 closes too
(D-V12-CM-3), and for CMR under the floor with a half-spread of 2.2 bp throughout as well (D-V12-CM-2). Binance minutes are a data-integrity check (2.7 F10). Nothing here creates a source, a rule or an order: a CMQ pass is written into
gate.json, and its forward record is made in batch FW (2.10).

gate.json, read by FW and DX: passed (the batch is complete), cmq and cmr {arm: outcome}, cmq_sources (frames whose weight-0 source record FW makes, slot 3 of
the sources pool), cmq_4h_for_cml_f, structural_support.

  python3 -B b_cm.py                           the real run (needs out/run_ok_CM.json and a complete TF0)
  python3 -B b_cm.py --dry W0 --to DIR         the real length with all 200 permutations; the PW worlds start in 2015 and use fewer"""
import sys; sys.dont_write_bytecode = True
import csv, json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np
from numba import njit
import lib, lib_stats as LS
import b_cm_core as C
import v12_worlds as VW

F, FR = C.F, C.FR
STOP = 'not run: data defect'; EP_MIN = 30; F6_NOTE = 'isolated (F6): no neighbour frame supports it; creates nothing'; SUPPORT = 'structural support: not yet known'
CMQ_ARMS = {'CMQ-4h': 4, 'CMQ-12h': 12}; CMQ_READ = {'CMQ-1d-T12': 24, 'CMQ-1w-T12': 168}; TESTED = ('CMQ-4h', 'CMQ-12h', 'CMR-4h R-up', 'CMR-4h F-down')
CMR_ARMS = {f"CMR-{h}h {'R-up' if s > 0 else 'F-down'}": (h, s) for h, s in F.CMR_ARMS}                             # 2.8's order of the arms
PAIRS = (('P1', '1h', 1, 'T20'), ('P2', '4h', 4, 'T20'), ('P3', '1d', 24, 'T12')); SIDES = (('R-up', 1), ('F-down', -1))
CENSUS = ('5m', '10m', '15m', '30m', '1h', '2h', '3h', '4h', '6h', '10h', '12h', '1d', '2d', '3d', '1w', '2w', '3w', '1M', '2M', '4M', '6M'); REPORTED_ONLY = ('2M', '4M', '6M'); UNDECIDED = ('1Y', '2Y', '3Y', '4Y', '6Y', '8Y')
SHORT_STATE = CENSUS[:11]                                                               # the frames below a day take T20, the others T12, as the registered pairs do
QUANT = (.1, .25, .5, .75, .9, .95); PERMS = 200; FEW = 8; PARTS = 4; CEX0 = '2024-09-30'; HELD0 = '2025-07-01'
S12 = ('2018-01-01', '2025-12-08'); FULLW = ('2018-01-01', '2026-12-08')
A_SEED = {'CMQ-4h': 1, 'CMQ-12h': 2, **{a: 3 + i for i, a in enumerate(CMR_ARMS)}, **{f'CMD-Q1 {p} {s}': 11 + 2 * i + j for i, (p, *_) in enumerate(PAIRS) for j, (s, _) in enumerate(SIDES)},
          'CMD-R1d R-up': 17, 'CMD-R1d F-down': 18, **{f'CMD-Q3 {p}': 19 + i for i, (p, *_) in enumerate(PAIRS)}}        # 2.8's seed table (the census draws nothing)


# ------------------------------------------------------------------ the arms (2.9)
def arms():
    B33 = dict(retest_of='B3.3', seen=True); note = 'event-level estimand, a new endpoint; no rule; earlier: R50, R48, F2'; cmr = dict(entry='CMR', move_pct=.5, weight='every event once (CM-c)', windows=['S1i', 'S2', 'S3 kill-only'])
    a = [R.Arm(k, 'F-DIST', f'{k} counter-move depth: quantiles by trend state against blind quantiles, {h}h under T20', 'CMQ', dict(entry='CMQ', hours=h, state='T20', taus=19, centred=False), FULLW, seen=False, note='related: B7.6') for k, h in CMQ_ARMS.items()]
    a += [R.Arm(k, 'F-DIST', f"{k} counter-move depth under T12, {'1d' if h == 24 else '1w'}", 'CMQ', dict(entry='CMQ', hours=h, state='T12', taus=19), S12, kind='variant', seen=False, note='readout, descriptive: too few T12 episodes to test; related: B7.6') for k, h in CMQ_READ.items()]
    a += [R.Arm(k, 'F-SLEEVE', f"{k} trend resumption after a {'rise in a down state' if s > 0 else 'fall in an up state'}, {h}h under T20", 'CMR', dict(cmr, hours=h, side=s, entry_lag=2), FULLW, note=note, **B33) for k, (h, s) in CMR_ARMS.items()]
    a += [R.Arm(f'{k} entry+1', 'F-SLEEVE', f'{k}: entry at the open of minute tau + 1 (zero latency)', 'CMR', dict(cmr, hours=h, side=s, entry_lag=1), S12, kind='variant', note='reading; ' + note, **B33) for k, (h, s) in CMR_ARMS.items()]
    a += [R.Arm(f'{k} shuffled', 'F-SLEEVE', f'{k}: the same statistic on candles with shuffled minutes', 'CMR', dict(cmr, hours=h, side=s, entry_lag=2, permutations=PERMS), S12, kind='variant', note='readout; ' + note, **B33) for k, (h, s) in CMR_ARMS.items()]
    d = lambda k, name, **c: R.Arm(k, 'descriptive', f'{k} {name}', 'CMD', dict(entry='CMD', **c), S12, kind='variant', note='readout, descriptive: no alpha')
    a += [d(f'CMD-Q1 {p} {s}', f'rate of the 0.5% counter-move, {f} under {t}, against shuffled minutes', frame=f, state=t, side=x, permutations=PERMS) for p, f, _, t in PAIRS for s, x in SIDES]
    a += [d(f'CMD-R1d {s}', "CMR's endpoint for 1d under T12", frame='1d', state='T12', side=x) for s, x in SIDES]
    a += [d(f'CMD-Q3 {p}', f'resting buy at -0.5% that fills: is +0.5% reached later, {f}, down less up state of {t}', frame=f, state=t, permutations=PERMS) for p, f, _, t in PAIRS]
    a += [d(f'CMD-C {lib.snap("tf28").SAFE[f]}', f'census of counter-move depth, {f}', frame=f) for f in CENSUS]
    return a + [R.Arm('CMQ other readings', 'F-DIST', 'CMQ: other readings printed beside (T20 from 00:00 closes)', 'CMQ', dict(readings=['T20 from utc0 closes']), S12, kind='variant', seen=False, note='reading; not in the plan of 2.9 (D-V12-CM-1)'),
                R.Arm('CMR other readings', 'F-SLEEVE', 'CMR: other readings printed beside (daily average, T20 from 00:00 closes, each floor alone)', 'CMR', dict(readings=['daily average', 'T20 from utc0 closes', 'half-spread 2.2 bp throughout alone', 'measured half-spread alone']), S12, kind='variant', note='reading; not in the plan of 2.9 (D-V12-CM-1)', **B33),
                R.Arm('CM Binance check', 'deterministic', 'CMQ and CMR on Binance minutes: same sign as on Bitstamp', '8', dict(check='2.7 F10', source='binance'), S12, note='data-integrity check; no kill')]
ARMS = arms(); census_id = lambda f: f'CMD-C {lib.snap("tf28").SAFE[f]}'


# ------------------------------------------------------------------ inputs
_KEEP = {}
def bitstamp(ctx, s3=False):
    """the Bitstamp minutes on the day axis up to 2025-12-08 (kept for the next step of the same process), or up to 2026-12-08 inside ctx.s3"""
    if s3: return C.minutes(0, C.ND)
    k = (ctx.dry, ctx.folder)
    if _KEEP.get('k') != k: _KEEP.update(k=k, P=C.minutes(0, C.AE))
    return _KEEP['P']

def cut(P): return {k: v[:C.AE * 1440] if isinstance(v, np.ndarray) else v for k, v in P.items()}

def left(ctx):
    """the days of the axis that stay in the intraday endpoints: a year of S1i or S2 with more than 5% of minutes without a trade leaves (TF0.2)"""
    y = (np.arange(C.ND) + C.D0).astype('datetime64[D]').astype('datetime64[Y]').astype(int) + 1970; return ~np.isin(y, [int(x) for x in ctx.gates['TF0'].get('years_removed_intraday') or []])

def proxy(ctx, frame):
    """TF0.4 for one frame: (validated, trade-through as a fraction)"""
    p = ctx.gates['TF0']['proxy'][frame]; return bool(p['validated']), float(p['trade_through_bp']) * 1e-4

def perms(ctx): return PERMS if ctx.dry in (None, 'W0') else FEW

def days(ctx):
    """sigma-hat, T20 and T12 per day; the days of S3 are read inside the vault and may not change an earlier day"""
    key = ctx.keys['CMQ-4h']; a = C.day_inputs(C.AE + 1, key); u = C.day_inputs(C.AE + 1, key, 'utc0')
    with ctx.s3('daily closes and RV5 for sigma-hat and T20 of the S3 days'): b = C.day_inputs(C.ND, key)
    n = C.AE + 1; k = slice(C.A17, n); drift = float(np.max(np.abs(b['hv'][k] / a['hv'][k] - 1.)))
    if not (np.isfinite(a['hv'][k]).all() and np.isfinite(b['hv'][C.A17:]).all()): raise RuntimeError('a day from 2017 on has no sigma-hat')
    if drift > 1e-9 or not np.array_equal(a['t20'][:n], b['t20'][:n]): raise RuntimeError('reading S3 changed a state or a sigma-hat of an earlier day')
    out = dict(hv=np.r_[a['hv'], b['hv'][n:]], t20=np.r_[a['t20'], b['t20'][n:]], t12=a['t12'][:C.AE], hv_utc0=u['hv'][:C.AE], t20_utc0=u['t20'][:C.AE], switch=a['switch'])
    out['days_t20_differs'] = int((out['t20'][C.SCR] != out['t20_utc0'][C.SCR]).sum()); return out

def quotes(ctx):
    """the measured CEX.IO half-spread in bp per day (2.6: from 2024-09-30 on; the mean over the minutes whose quote changed within 15 minutes, TF0.5), 2.2 where none is measured"""
    h = np.full(C.ND, C.HALF_DEFAULT); q = lib.cex_quotes(CEX0, '2025-12-09'); n = 0
    if len(q):
        q = q[(q.stale_min < ctx.gates['TF0'].get('stale_minutes_excluded_from', 15)) & np.isfinite(q.half_spread) & (q.half_spread >= 0)]; d = np.asarray(lib.epoch_day(q.index)) - C.D0; g = q.half_spread.groupby(d).mean() * 1e4; h[g.index.to_numpy(int)] = g.to_numpy(float); n = len(g)
    return dict(half_bp=h, days_measured=n)


# ------------------------------------------------------------------ CMQ and CMR: the daily series
def closed_states(st):
    """both states have closed candles before the first refit (2018-01-01): without them a conditional quantile does not exist"""
    x = st[C.A17:C.A18 - 1]; return bool((x > 0).any() and (x < 0).any())

def cmq(ctx):
    d = ctx.r['days']; out = {}
    with ctx.s3('Bitstamp minutes for the S3 check of CMQ-4h and CMQ-12h'): P = bitstamp(ctx, True)
    out['data'] = dict(minutes_missing=P['missing'], minutes_from_2017_without_a_trade=int((~P['tr'][C.A17 * 1440:C.AE * 1440]).sum()))
    out['main'] = C.cmq_series(P, d['hv'], d['t20'], CMQ_ARMS.values()) if closed_states(d['t20']) else None; P = cut(P); hv = d['hv'][:C.AE]
    out['utc0'] = C.cmq_series(P, d['hv_utc0'], d['t20_utc0'], CMQ_ARMS.values()) if closed_states(d['t20_utc0']) else None
    out['t12'] = C.cmq_series(P, hv, d['t12'], CMQ_READ.values(), partial=True); out['quantiles'] = {k: C.quantile_table(P, hv, d['t20'][:C.AE], h) for k, h in CMQ_ARMS.items()} if out['main'] else {}
    return out

def cmr(ctx):
    d = ctx.r['days']; hv = d['hv'][:C.AE]; pick = lambda ev: [C.cmr_arm(ev[h], s) for h, s in CMR_ARMS.values()]
    with ctx.s3('Bitstamp minutes for the S3 check of the four CMR arms'): P = bitstamp(ctx, True)
    out = dict(main=pick({h: C.cmr_events(P, d['hv'], d['t20'], h) for h in F.CMR_L})); P = cut(P)
    out['entry1'] = pick({h: C.cmr_events(P, hv, d['t20'][:C.AE], h, lag=1, nd=C.AE) for h in F.CMR_L}); out['utc0'] = pick({h: C.cmr_events(P, d['hv_utc0'], d['t20_utc0'], h, nd=C.AE) for h in F.CMR_L})
    e = C.cmr_events(P, hv, d['t12'], 24, nd=C.AE); out['r1d'] = [C.cmr_arm(e, s) for _, s in SIDES]; return out

def binance(ctx):
    """the six arms on Binance minutes from 2018-01-01 (the burn-in before it is Bitstamp's), with Bitstamp's sigma-hat and states: a check of the data, not a replication"""
    d = ctx.r['days']; P = C.minutes(0, C.AE, 'binance', splice=bitstamp(ctx), start=C.A18)
    if P is None: return None
    hv, st = d['hv'][:C.AE], d['t20'][:C.AE]; return dict(cmq=C.cmq_series(P, hv, st, CMQ_ARMS.values()) if closed_states(st) else None, cmr=[C.cmr_arm(C.cmr_events(P, hv, st, h, nd=C.AE), s) for h, s in CMR_ARMS.values()], missing=P['missing'], first=P['first'])


# ------------------------------------------------------------------ the shuffled minutes, CMD-Q1 and CMD-Q3 per candle
def frame_args(ctx, i):
    P, d = bitstamp(ctx), ctx.r['days']; _, f, h, t = PAIRS[i]; LM, step = C.FRAMES[h]; return P, d['hv'][:C.AE], d['t20' if t == 'T20' else 't12'][:C.AE], LM, step, proxy(ctx, f)[1]

def _part(ctx, item):
    i, k = item; P, hv, st, LM, step, tt = frame_args(ctx, i); n = perms(ctx); e = np.linspace(0, n, PARTS + 1).astype(int)
    h, f, r, T = C.shuffled(P['lo'], P['lh'], P['ll'], P['lc'], P['tr'], np.sqrt(hv), st, LM, step, C.A17, C.A18, C.AE, F.LAST, C.MOVE, tt, ctx.seed(11 + 2 * i), int(e[k]), int(e[k + 1]), i < 2); return h.astype(np.uint8), f.astype(np.uint8), r.astype(np.uint8), T

def shuffle(ctx):
    """200 random orders of the minutes of every candle: counts per candle for CMD-Q1 and Q3, and CMR's statistic per permutation"""
    x = ctx.map(_part, [(i, k) for i in range(len(PAIRS)) for k in range(PARTS)]); out = []
    for i in range(len(PAIRS)): q = x[i * PARTS:(i + 1) * PARTS]; out.append(dict(hit=sum(a[0].astype(np.uint16) for a in q), fill=sum(a[1].astype(np.uint16) for a in q), reach=sum(a[2].astype(np.uint16) for a in q), T=np.concatenate([a[3] for a in q])))
    return dict(n=perms(ctx), frames=out)

def per_day(x, on, q):
    """day sums of a per-candle array over the candles `on`, on the day axis"""
    v = np.zeros(C.ND); v[C.A17:C.AE] = np.where(on, x, 0.).reshape(-1, q).sum(1); return v

def cluster(ctx, k, stat, st, w, on):
    """an episode-cluster bootstrap (whole runs of one state, cut at the window's edges) of a statistic of day indices; {est, se, lo, hi, episodes}"""
    a, b = C.WIN[w].start, C.WIN[w].stop; x = st[a:b]; run = np.cumsum(np.r_[0, (x[1:] != x[:-1]) | np.isin(np.arange(a + 1, b), [C.A22])]); i = np.flatnonzero(on[a:b])
    if not len(i): return dict(est=math.nan, se=math.nan, lo=math.nan, hi=math.nan, episodes=0)
    r = LS.cluster_boot(lambda j: stat(a + i[j]), run[i], B=C.B_DRAWS, seed=ctx.seed(A_SEED[k]), key=ctx.keys[k]); return dict(est=r['est'], se=r['se'], lo=r['ci90'][0], hi=r['ci90'][1], episodes=r['clusters'])

def some(n):
    """a denominator: a rate over no candle or no fill is undefined, not zero"""
    return float(n) if n > 0 else math.nan

def rate(y, k):
    def f(i): n = k[i].sum(); return y[i].sum() / n if n > 0 else math.nan
    return f

def r1d_rows(ctx, ok):
    """CMD-R1d: CMR's endpoint for 1d under T12, estimates and intervals only"""
    st = np.r_[ctx.r['days']['t12'], np.zeros(C.ND - C.AE, np.int64)]; R1 = []
    for (name, side), a in zip(SIDES, ctx.r['cmr']['r1d']):
        k = f'CMD-R1d {name}'; y, m = np.where(ok, a['Y'], 0.), np.where(ok, a['K'], 0.)
        for w in ('screen', 'S1i', 'S2'):
            z = C.WIN[w]; e, se = C.ratio(y[z], m[z]); lo, hi = C.ci90(e, se); r = cluster(ctx, k, rate(y, m), st, w, m > 0); c = some(m[z].sum())
            R1.append(dict(arm=k, frame='1d', state='T12', direction=name, predicted='negative' if side > 0 else 'positive', window=w, events=int(m[z].sum()), days_with_events=int((m[z] > 0).sum()), episodes=r['episodes'], mean_sigma_rem=e, se=se, ci90_low=lo, ci90_high=hi, cluster_se=r['se'], cluster_ci90_low=r['lo'], cluster_ci90_high=r['hi'],
                           mean_bp=np.where(ok, a['B'], 0.)[z].sum() / c, dropped_without_an_entry=int(np.where(ok, a['drop'], 0.)[z].sum()), no_control_yet=int(np.where(ok, a['early'], 0.)[z].sum())))
    return R1

def cmd(ctx):
    ok = left(ctx); cum, ver = C.profile(bitstamp(ctx)['lc']); Q1, Q3 = [], []; n = ctx.r['shuffle']['n']; excluded = ctx.gates['TF0'].get('frames_excluded_ties') or []
    for i, (p, f, h, t) in enumerate(PAIRS):
        P, hv, st, LM, step, tt = frame_args(ctx, i); q = 1440 // step; use, hit, fill, reach, p1, p3 = C.candles(P['lo'], P['lh'], P['ll'], P['lc'], P['tr'], hv, st, cum, ver, LM, step, C.A17, C.A18, C.AE, F.LAST, C.MOVE, tt); s = ctx.r['shuffle']['frames'][i]
        valid, _ = proxy(ctx, f); base = dict(pair=p, frame=f, state=t, proxy='proxy validated' if valid else 'proxy not validated'); sx = np.r_[st, np.zeros(C.ND - C.AE, np.int64)]; good = np.repeat(ok[C.A17:C.AE], q)
        for name, side in SIDES:
            k = f'CMD-Q1 {p} {name}'; on = (use == (2 if side > 0 else 1)) & good; day = lambda x: per_day(x, on, q); N, A, B, T2 = day(np.ones(len(use))), day(hit), day(s['hit'] / n), day(p1)
            for w in ('screen', 'S1i', 'S2'):
                z = C.WIN[w]; r = cluster(ctx, k, rate(A - B, N), sx, w, N > 0); m = some(N[z].sum())
                Q1.append(dict(arm=k, **base, direction=name, window=w, candles=int(N[z].sum()), episodes=r['episodes'], rate=A[z].sum() / m, shuffled_minutes=B[z].sum() / m, two_barrier=T2[z].sum() / m, difference=r['est'], se=r['se'], ci90_low=r['lo'], ci90_high=r['hi'], less_two_barrier=(A - T2)[z].sum() / m))
        if f in excluded: continue
        k = f'CMD-Q3 {p}'; have = (fill > 0) & (s['fill'] > 0) & good; bench = s['reach'] / np.maximum(s['fill'], 1); U = {}
        for nm, v in (('up', 1), ('down', 2)): on = have & (use == v); U[nm] = {a: per_day(x, on, q) for a, x in (('N', np.ones(len(use))), ('R', reach), ('B', bench), ('T', p3))}; U[nm]['fills'] = per_day(fill, (use == v) & good, q); U[nm]['cand'] = per_day(np.ones(len(use)), (use == v) & good, q)
        def diff(y): return lambda i: rate(y('down'), U['down']['N'])(i) - rate(y('up'), U['up']['N'])(i)
        for w in ('screen', 'S1i', 'S2'):
            z = C.WIN[w]; r = cluster(ctx, k, diff(lambda a: U[a]['R'] - U[a]['B']), sx, w, U['up']['N'] + U['down']['N'] > 0); x = np.arange(C.ND)[z]; row = dict(arm=k, **base, window=w, trade_through_bp=tt * 1e4, difference_down_less_up=r['est'], se=r['se'], ci90_low=r['lo'], ci90_high=r['hi'], episodes=r['episodes'], less_two_barrier=diff(lambda a: U[a]['R'] - U[a]['T'])(x))
            for nm in ('up', 'down'): c = U[nm]; m = some(c['N'][z].sum()); row.update({f'fills_{nm}': int(c['fills'][z].sum()), f'fill_rate_{nm}': c['fills'][z].sum() / some(c['cand'][z].sum()), f'reached_{nm}': c['R'][z].sum() / m, f'shuffled_{nm}': c['B'][z].sum() / m, f'two_barrier_{nm}': c['T'][z].sum() / m})
            row['fills_without_a_benchmark'] = int(sum((U[a]['fills'] - U[a]['N'])[z].sum() for a in U)); Q3.append(row)
        late = slice(int(lib._day(HELD0)) - C.D0, C.AE); g = ctx.gates['TF0'].get('fill_ratio_held_out', {}).get('ratio'); x = sum(U[a]['fills'][late].sum() for a in U) / some(sum(U[a]['cand'][late].sum() for a in U))
        for row in Q3[-3:]: row.update(fill_rate_from_2025_07_01=x, held_out_fill_ratio=g, fill_rate_times_the_ratio=x * g if g else None)
    return dict(Q1=Q1, Q3=Q3, R1d=r1d_rows(ctx, ok), excluded=list(excluded))


# ------------------------------------------------------------------ CMD-C: the census
def census(ctx):
    """per frame the depth of the counter-move inside a candle (dd_in in an up state, ru_in in a down state) over sigma-hat_P, stored candles (offset 0) of S1i and S2 that close
    inside their window, by window, year and volatility tercile (terciles of the daily sigma-hat over the screen span); and the frame of candlex.decompose's
    ladder whose single candle holds the whole counter-move"""
    TF = lib.snap('tf28'); d = ctx.r['days']; ok = left(ctx); lo, hi = '2018-01-01', '2025-12-09'; G = {}; hv = d['hv']; s = np.sqrt(hv[C.SCR]); ter = np.quantile(s, (1 / 3, 2 / 3))
    def rows_of(f):
        if f not in G:
            if f == '1m': M = lib.minutes(lo, hi, frame=False); r = TF.minute_rows(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], M['flag'])
            else: r = lib.frame28(f, lo, hi, log=None)
            k = np.asarray(r['n']) > 0; G[f] = {c: np.asarray(r[c])[k] for c in ('t0', 't1', 'dd_in', 'ru_in')}
        return G[f]
    out = []
    for f in CENSUS:
        r = rows_of(f); day = r['t0'] // 1440 - C.D0; end = r['t1'] - C.D0 * 1440; w = np.where((day >= C.A18) & (end <= C.A22 * 1440), 1, np.where((day >= C.A22) & (end <= C.AE * 1440), 2, 0)); k = w > 0
        n1, n2 = int((w == 1).sum()), int((w == 2).sum()); lab = {a: lib.VERDICT_EN[TF.sample_verdict(b)] for a, b in (('S1i', n1), ('S2', n2))}; lad = TF.ladder(f, 3); hold = []
        if not all(TF.nests(f, c) for c in lad): raise RuntimeError(f'the ladder of {f} does not nest')
        cid = TF.cid(r['t0'], f)
        for c in lad if len(cid) else ():                                                                   # a child candle holds the whole counter-move when its own depth equals the parent's (tf28: merge = resample)
            x = rows_of(c); j = np.searchsorted(cid, TF.cid(x['t0'], f)); j2 = np.minimum(j, len(cid) - 1); inside = cid[j2] == TF.cid(x['t0'], f); m = {}
            for q in ('dd_in', 'ru_in'): v = np.zeros(len(cid)); np.maximum.at(v, j2[inside], x[q][inside]); m[q] = v >= r[q] * (1. - 1e-12)
            hold.append(m)
        yr = r['t0'].astype('datetime64[m]').astype('datetime64[Y]').astype(int) + 1970; dd = np.clip(day, 0, C.AE - 1); z = np.sqrt(hv[dd] * TF.LEN_MIN[f] / 1440.); tc = np.searchsorted(ter, np.sqrt(hv[dd]), 'right'); keep = k & ok[dd]
        for state in ('T20', 'T12'):
            st = d['t20'][dd] if state == 'T20' else d['t12'][dd]; main = (state == 'T20') == (f in SHORT_STATE)
            for name, v, q in (('fall inside a rise', 1, 'dd_in'), ('rise inside a fall', -1, 'ru_in')):
                on = keep & (st == v); groups = [('S1i and S2', on), ('S1i', on & (w == 1)), ('S2', on & (w == 2))] + [(str(y), on & (yr == y)) for y in C.YEARS] + [(f'sigma-hat tercile {i + 1}', on & (tc == i)) for i in range(3)]
                for g, o in groups:
                    n = int(o.sum())
                    if not n: continue
                    x = r[q][o] / z[o]; m = lib.VERDICT_EN[TF.sample_verdict(n)]
                    if m == 'undecided': out.append(dict(arm=census_id(f), frame=f, state=state, reading='registered pairing' if main else 'other state', direction=name, group=g, candles=n, label=m)); continue
                    share = [float(h[q][o].mean()) for h in hold]; out.append(dict(arm=census_id(f), frame=f, state=state, reading='registered pairing' if main else 'other state', direction=name, group=g, candles=n, label='reported only' if f in REPORTED_ONLY else m,
                        **{f'depth_over_sigma_q{int(a * 100)}': b for a, b in zip(QUANT, np.quantile(x, QUANT))}, depth_over_sigma_mean=x.mean(), depth_pct_median=100 * np.median(r[q][o]), child_frames=list(lad), share_inside_one_child=[round(a, 6) for a in share], share_across_children_of_the_first_level=1. - share[0] if share else None))
        out.append(dict(arm=census_id(f), frame=f, group='candles per window', candles=n1 + n2, label=f"S1i {n1} {lab['S1i']}, S2 {n2} {lab['S2']}"))
    out += [dict(arm='', frame=f, group='candles per window', label='not decided: too few candles; nothing computed') for f in UNDECIDED]; return dict(rows=out)


# ------------------------------------------------------------------ tests
def enough(a, ok):
    """what an arm lacks for a test: an event in every phase of the screen span and in S1i and S2 (l2_c2_gates: a phase or a window without an event has no mean); None = nothing"""
    k = np.where(ok, a['KP'], 0.)
    if (k[:, C.SCR].sum(1) <= 0).any(): return 'a phase without an event'
    return 'a window without an event' if any(k[:, C.WIN[w]].sum() <= 0 for w in C.Z_SCREEN) else None

def window_rows(kind, x, ok):
    """per window and year: the estimate and its fixed-b SE of one member"""
    out = {}; year = lambda y: slice(int(lib._day(f'{y}-01-01')) - C.D0, min(int(lib._day(f'{y + 1}-01-01')) - C.D0, C.AE))
    for w, z in {**C.WIN, **{str(y): year(y) for y in C.YEARS}}.items():
        if kind == 'CMQ':
            i = np.isfinite(x['D'][z]) & ok[z]; a, b = x['D'][z][i], x['L'][z][i]
            if not len(a): out[w] = dict(est=math.nan, se=math.nan, g=math.nan, g_se=math.nan, days=0); continue
            e, se = C.fixed(a); g = a.mean() / b.mean(); out[w] = dict(est=e, se=se, g=float(g), g_se=C.fixed(a - g * b, b.mean())[1], days=len(a))
        else: y, k = np.where(ok, x['Y'], 0.)[z], np.where(ok, x['K'], 0.)[z]; e, se = C.ratio(y, k); out[w] = dict(est=e, se=se, events=int(k.sum()), days=int((k > 0).sum()), bp=float(np.where(ok, x['B'], 0.)[z].sum() / k.sum()) if k.sum() else math.nan, dropped=int(np.where(ok, x['drop'], 0.)[z].sum()), no_control_yet=int(np.where(ok, x['early'], 0.)[z].sum()))
    return out

def cmq_stats(ser, st, ok, seed, members=(0, 1)):
    ep, ml = C.runs(st, ok); lo = min(ep.values()); r = C.cmq_family(ser, max(10., 2. * ml), ok, seed); c, t, s = C.gate('CMQ', r, lo); return dict(r=r, c=c, t=t, test=C.family_test('CMQ', r, s, members), ep=ep, ml=ml, win=[window_rows('CMQ', x, ok) for x in ser], phases=s['phm'], phase_t=s['phm'] / s['phs'])

def cmr_stats(arms_, st, ok, seed, members):
    ep, ml = C.runs(st, ok); lo = min(ep.values()); lack = [enough(a, ok) for a in arms_]; out = dict(ep=ep, ml=ml, lack=lack, win=[window_rows('CMR', a, ok) for a in arms_], r=None)
    if not any(lack):
        r = C.cmr_family(arms_, max(10., 2. * ml), ok, seed); c, t, s = C.gate('CMR', r, lo); out.update(r=r, c=c, t=t, test=C.family_test('CMR', r, s, members), phases=s['phm'], phase_t=s['phm'] / s['phs'])
    return out

def power(ctx):
    """what out/power.csv fixes: labels, bars, procedure, and the powers printed beside"""
    with open(ctx.pinned('power.csv'), encoding='utf-8') as f: rows = [x for x in csv.DictReader(f) if x['arm'] in (*CMQ_ARMS, *CMR_ARMS) and x['kind'] in ('arm', 'reading')]
    num = lambda x: float(x) if x not in ('', None) else None; out = {}
    for x in rows:
        a = out.setdefault(x['arm'], dict(reading={}, dispersion={}))
        if x['kind'] == 'arm': a.update(label=x['label'], procedure=x['primary_procedure'], added_t=x['added_t_of_3'], seen_bar=num(x['seen_bar']), bar_N=int(float(x['bar_N'])), t_dsr=num(x['t_dsr']), t_floor=num(x['t_dsr_at_the_1_over_n_floor']), power=num(x['power_at_delta_star']), mde80=num(x['mde80']), delta=num(x['delta_star']), half=num(x['dispersion_at_power_0_5']))
        elif x['reading'].startswith('dispersion '): a['dispersion'][float(x['reading'].split()[1])] = num(x['power_at_delta_star'])
        elif x['reading'] in ('uncentred', 'event-weighted', 'daily average, centred'): a['reading'][x['reading']] = (num(x['power_at_delta_star']), num(x['mde80']))
    tested = tuple(k for k in (*CMQ_ARMS, *CMR_ARMS) if out[k]['label'] == 'test')
    if tested != TESTED or any(out[k]['procedure'] != 'holm' or out[k]['added_t'] not in ('False', '') for k in tested): raise RuntimeError('power.csv names other tests or another procedure than this batch was written for')
    with open(ctx.pinned('L2C_single_tests.csv'), encoding='utf-8') as f: fac = [x for x in csv.DictReader(f) if x['family'] == 'CMQ' and x['reading'] == 'uncentred']
    for k in CMQ_ARMS: out[k]['size'] = {x['world_type']: dict(factor=float(x['kappa']), factor_holm=float(x['kappa_holm_level']), size=float(x['size_single_bootstrap'])) for x in fac if x['member'] == k}
    with open(ctx.pinned('L2C.json'), encoding='utf-8') as f: nul = json.load(f)['frame_families']['CMR']['event_weighted_null_mean']['by_member']
    for k in CMR_ARMS: out[k]['null_mean'] = {w: (v['event_weighted'], v['daily_average']) for w, v in nul[k].items()}
    return out

def tests(ctx):
    d, q, e = ctx.r['days'], ctx.r['cmq'], ctx.r['cmr']; ok = left(ctx); m = (2, 3); pad = lambda st: np.r_[st, np.zeros(C.ND - len(st), np.int64)]; T = dict(power=power(ctx), discount=R.discount()); s1, s3 = ctx.seed(1), ctx.seed(3)
    T['cmq'] = cmq_stats(q['main'], d['t20'], ok, s1) if q['main'] else None; T['cmq_utc0'] = cmq_stats(q['utc0'], pad(d['t20_utc0']), ok, s1) if q['utc0'] else None
    ep, ml = C.runs(pad(d['t12']), ok); T['t12'] = dict(ep=ep, ml=ml, rows={})
    for k, x in zip(CMQ_READ, q['t12']):
        o = ok & ~x['gap']
        if o[C.SCR].any(): r = C.cmq_family([x], max(10., 2. * ml, 2. * CMQ_READ[k] / 24.), o, s1); T['t12']['rows'][k] = dict(win=window_rows('CMQ', x, o), disp=r['disp'][0], block=r['block'], est=r['m'][0, 0, 0], se=math.sqrt(r['v'][0, 0]), undefined_days=int(x['gap'][C.SCR].sum()), phases=[float(v) for v in r['ph'][0, :, 0][np.isfinite(r['ph'][0, :, 0])]])
    T['cmr'] = cmr_stats(e['main'], d['t20'], ok, s3, m); T['cmr_utc0'] = cmr_stats(e['utc0'], pad(d['t20_utc0']), ok, s3, m); T['cmr_entry1'] = cmr_stats(e['entry1'], d['t20'], ok, s3, m); T['daily'] = None
    if T['cmr']['r']: r = C.cmr_daily(e['main'], max(10., 2. * T['cmr']['ml']), ok, s3); c, t, s = C.gate('CMR', r, min(T['cmr']['ep'].values())); T['daily'] = dict(r=r, c=c, t=t, test=C.family_test('CMR', dict(r, zk=daily_draws(e['main'], ok, r, s3)), s, m), s3_se=[daily_se(a, C.WIN['S3']) for a in e['main']])
    h = ctx.r['quotes']['half_bp']; T['half'] = [float((h * np.where(ok, a['K'], 0.))[C.SCR].sum() / max(np.where(ok, a['K'], 0.)[C.SCR].sum(), 1.)) for a in e['main']]
    T['stepm'] = {}; T['pbo'] = None                                                     # cross-checks, printed only (2.8)
    for fam, x, k in (('CMQ', T['cmq'], (0, 1)), ('CMR', T['cmr'], m)):
        if x and x['r']: side = np.ones(2) if fam == 'CMQ' else F.CMR_SIDE; y = LS.stepm((x['r']['series'] * side)[:, list(k)], B=C.B_DRAWS, seed=s1 if fam == 'CMQ' else s3, mean_block=x['r']['block'], key=ctx.keys[list(CMQ_ARMS if fam == 'CMQ' else CMR_ARMS)[k[0]]]); T['stepm'][fam] = {a: y[a] for a in y if a in ('p', 'p_adj', 'padj', 'reject')}
    if T['cmr']['r']: T['pbo'] = float(LS.pbo_cscv(T['cmr']['r']['series'] * F.CMR_SIDE, key=ctx.keys['CMR-4h R-up'])['pbo'])
    b = ctx.r['binance']; T['binance'] = None if b is None else dict(cmq=[window_rows('CMQ', x, ok)['screen'] for x in b['cmq']] if b['cmq'] else None, cmr=[window_rows('CMR', x, ok)['screen'] for x in b['cmr']], missing=b['missing'])
    return T

def daily_se(a, z):
    """the fixed-b standard error of the daily average over the days z that have an event"""
    k = a['K'][z] > 0; x = a['Y'][z][k] / a['K'][z][k]; i = np.zeros(len(k))
    if not k.any(): return math.nan
    i[k] = x - x.mean(); return C.fixed(i, k.mean())[1]

def daily_draws(arms_, ok, r, seed):
    """the resampled daily averages of CMR less their sample means (the reading beside)"""
    idx = LS.sb_indices(C.NSC, C.B_DRAWS, r['block'], seed); out = []
    for j, a in enumerate(arms_):
        k = np.where(ok, a['K'], 0.)[C.SCR]
        with np.errstate(invalid='ignore', divide='ignore'): x = np.where(k > 0, a['Y'][C.SCR] / k, np.nan)
        out.append(np.nanmean(x[idx], 1) - r['m'][j, 0])
    return np.array(out).T


# ------------------------------------------------------------------ verdicts (G7; 2.3's S3 rule)
FLOORS = {'the floor in basis points': 'measured', 'the floor with 2.2 bp throughout': 'fixed'}        # a pass needs both (D-V12-CM-2)

def s3_check(est, se, side, disc):
    """the S3 rule for one arm: the point estimate must have the claimed sign; a zero or the opposite sign kills, the opposite sign by more than one standard error is also
    'contradicted in S3'; without an event there is no check"""
    d = dict(s3_estimate=est, s3_se=se, s3_discount_t=disc['t'], s3_discount_t_newey_west=disc['nw'], s3_within_1se=None)
    if not math.isfinite(est): return dict(d, s3_t=math.nan, s3='S3 kill not applicable', ok=None)
    t = est * side / se if se > 0 else math.nan; good = est * side > 0; return dict(d, s3_t=t, s3_within_1se=None if not math.isfinite(t) else 'yes' if abs(t) < 1. else 'no', s3='same sign' if good else 'contradicted in S3' if -est * side > se else 'zero or opposite sign', ok=good)

def s3_words(x):
    """the S3 rule in the log, with 'S3' once: 'S3 same sign', 'contradicted in S3', 'S3 kill not applicable'"""
    return x['s3'] if 'S3' in x['s3'] else 'S3 ' + x['s3']

def s3_near(x):
    """the line for the results document beside a pass whose S3 mean says little (decided by the owner's session on 2026-12-24, before CM ran), or None"""
    return 'the S3 mean lies within one standard error of zero' if x['outcome'] == 'pass' and x.get('s3_within_1se') == 'yes' else None

MILD = {'gain of at least 2%', 'the S3 rule', *FLOORS}                                    # parts of the rule that can fail although the state did sharpen the forecast
def fail_words(x):
    """section 8's sentence for a CMQ fail, after the parts that are not met: it is registered for every fail, and as a statement it is untrue when Holm is met. None
    without a part that is not met"""
    if x['outcome'] != 'fail' or not x['why'].startswith('not met: '): return None
    return x['why'] + '; the trend state adds nothing to sigma-hat for counter-move depth at this frame' + (' (registered wording for every fail; the Holm test itself was passed)' if set(x['why'][9:].split(', ')) <= MILD else '')

def verdict(fam, tested, parts, episodes, opposite, neighbour, proxy_ok=True, lack=None):
    """the outcome of one arm by section 8's partition, read in this order: not applicable (fewer than 30 episodes of a state in a window, or nothing to test on), estimate (below
    the power gate), inconclusive (CMQ: S1i and S2 of opposite sign), fail (a part of the rule is not met), not applicable: proxy not validated (CMR: the
    rest of the rule is met but the floor in basis points rests on a proxy that TF0.4 did not validate), isolated (F6), pass. parts: {name: met}"""
    if lack: return 'not applicable', lack
    if episodes < EP_MIN: return 'not applicable', f'fewer than {EP_MIN} episodes of a state in a window'
    if not tested: return 'estimate', 'below the power gate: an estimate with its interval, not a test'
    if fam == 'CMQ' and opposite: return 'inconclusive', 'S1i and S2 have opposite signs'
    bad = [k for k, v in parts.items() if not v]
    if bad: return 'fail', 'not met: ' + ', '.join(bad)
    if fam == 'CMR' and not proxy_ok: return 'not applicable', 'proxy not validated: no claim in basis points'
    return ('pass', 'every part of the rule is met') if neighbour else ('isolated', F6_NOTE)

def no_s3(parts): return {k: v for k, v in parts.items() if k != 'the S3 rule'}

def cmq_rows(ctx, T, X=None):
    """CMQ's table: one row per member. X: another reading's statistics in place of the registered ones (no S3)"""
    x = T['cmq'] if X is None else X; out = []                                          # {} = the reading does not exist: not applicable, never the registered numbers
    for j, (k, h) in enumerate(CMQ_ARMS.items()):
        p = T['power'][k]; f = f'{h}h'; r0 = dict(arm=k, frame=f, state='T20', label=p['label'], proxy='proxy validated' if proxy(ctx, f)[0] else 'proxy not validated')
        if not x: out.append(dict(r0, outcome='not applicable', why='a trend state without a closed candle before 2018-01-01')); continue
        w, r, t = x['win'][j], x['r'], x['test']; c = {a: bool(v[j]) for a, v in x['c'].items()}; g = w['screen']['g']; s3 = s3_check(w['S3']['est'], w['S3']['se'], 1., T['discount']) if X is None else None
        parts = {'Holm at 5%': bool(t['holm_reject'][j]), 'sign in S1i and S2': c['windows'], 'phase consistency (F5)': c['phases'], 'gain of at least 2%': c['hurdle']}
        if s3: parts['the S3 rule'] = s3.pop('ok') is not False
        judge = lambda q: verdict('CMQ', p['label'] == 'test', q, min(x['ep'].values()), w['S1i']['est'] * w['S2']['est'] < 0, c['neighbour']); v, why = judge(parts); lo, hi = C.ci90(g, w['screen']['g_se']); n = x['phases'][j]; n = n[np.isfinite(n)]
        out.append(dict(r0, outcome=v, outcome_without_the_s3_rule=judge(no_s3(parts))[0], why=why, gain=g, gain_ci90_low=lo, gain_ci90_high=hi, gain_S1i=w['S1i']['g'], gain_S2=w['S2']['g'], difference=w['screen']['est'], se=float(r['v'][j, 0]) ** .5, t_fixed_b=float(x['t'][j]), T_bootstrap=t['T'][j], p_bootstrap=t['p'][j], p_holm=t['holm'][j], p_maxt=t['maxt_p'][j], p_pooled=t['pooled_p'], **(s3 or {}),
            phases_right=int((n > 0).sum()), phases=len(n), lowest_phase_t=float(np.nanmin(x['phase_t'][j])), neighbour_supports=c['neighbour'], **{f'episodes_{a}_{b}': e for (a, b), e in x['ep'].items()}, mean_episode_days=x['ml'], block_days=float(r['block']), dispersion=float(r['disp'][j, 2]), dispersion_sd=float(r['disp'][j, 0]), dispersion_loss=float(r['disp'][j, 1]),
            **{f'l2c_{a}_{w_}': b for w_, v_ in p['size'].items() for a, b in v_.items()}, power_at_delta=p['reading']['uncentred'][0], delta=p['delta'], mde80=p['reading']['uncentred'][1], power_at_dispersion_030=p['dispersion'][.3], power_at_dispersion_055=p['dispersion'][.55], power_at_dispersion_080=p['dispersion'][.8], dispersion_of_power_half=p['half'], bar_N_printed_only=p['bar_N']))
    return out

def floor_bp(half): return 2. * (2. + half)

def strict(rows, other):
    """a pass has to hold with T20 from the 00:00 closes too: the engine's close lies one minute inside a candle that opens at 00:00 (D-V12-CM-3). `other`: the
    same arms under that reading, before the S3 rule. Changes a pass only, in place"""
    for x, y in zip(rows, other):
        x['outcome_with_the_00_00_closes'] = y['outcome']
        if x['outcome'] == 'pass' and y['outcome'] != 'pass': x.update(outcome='fail', why=f"a look-ahead of one minute is not ruled out: with T20 from the 00:00 closes the outcome is '{y['outcome']}'")
    return rows

def cmr_rows(ctx, T, X=None, daily=False, floors=('measured', 'fixed')):
    """CMR's table. X, daily, floors: a reading (other statistics, the registered daily average, one of the two floors alone) judged by the same rule"""
    x = T['cmr'] if X is None else X; out = []; z = T['daily'] if daily else x
    for j, (k, (h, side)) in enumerate(CMR_ARMS.items()):
        p = T['power'][k]; f = f'{h}h'; w = x['win'][j]; sg = -1. if side > 0 else 1.; valid = proxy(ctx, f)[0]; hb = T['half'][j]; fl = dict(measured=floor_bp(hb), fixed=floor_bp(C.HALF_DEFAULT)); lack = next((v for v in x['lack'] if v), None); ep = min(x['ep'].values())
        r0 = dict(arm=k, frame=f, state='T20', direction='rise in a down state' if side > 0 else 'fall in an up state', predicted='negative' if side > 0 else 'positive', label=p['label'], proxy='proxy validated' if valid else 'proxy not validated')
        if lack or not z: e, se = w['screen']['est'], w['screen']['se']; lo, hi = C.ci90(e, se); v, why = verdict('CMR', p['label'] == 'test', {}, ep, False, False, valid, lack or 'no daily average'); out.append(dict(r0, outcome=v, why=why, mean_sigma_rem=e, se=se, ci90_low=lo, ci90_high=hi, events=w['screen']['events'])); continue
        r, t = z['r'], z['test']; c = {a: bool(v[j]) for a, v in z['c'].items()}; e = float(r['m'][j, 0]); se = math.sqrt(float(r['v'][j])); lo, hi = C.ci90(e, se); bp = float(r['x'][j, 0]) * sg; read = X is not None or len(floors) < 2
        s3 = None if X is not None else s3_check(float(r['m'][j, 3]), z['s3_se'][j] if daily else w['S3']['se'], sg, T['discount'])
        parts = {'Holm at 5%': bool(t['holm_reject'][j]), 'the seen bar': bool(z['t'][j] >= p['seen_bar']), 'sign in S1i and S2': c['windows'], 'phase consistency (F5)': c['phases'], 'at least 0.10 sigma_rem': e * sg >= .10, **{a: bp >= fl[b] for a, b in FLOORS.items() if b in floors}}
        if s3: parts['the S3 rule'] = s3.pop('ok') is not False
        judge = lambda q: verdict('CMR', p['label'] == 'test', q, ep, False, c['neighbour'], valid); v, why = judge(parts); n = z['phases'][j] if not daily else r['ph'][j, :, 0] * sg; n = n[np.isfinite(n)]; tested = p['label'] == 'test'
        row = dict(r0, outcome=v, outcome_without_the_s3_rule=judge(no_s3(parts))[0], why=why, mean_sigma_rem=e, ci90_low=lo, ci90_high=hi, se=se, mean_S1i=float(r['m'][j, 1]), mean_S2=float(r['m'][j, 2]), t_fixed_b_claimed_side=float(z['t'][j]), seen_bar=p['seen_bar'], t_dsr_at_the_floor=p['t_floor'], bar_of_3_8=3.8, bar_N=p['bar_N'], mean_bp_claimed_side=bp, floor_bp=fl['measured'], half_spread_bp=hb, floor_bp_with_2_2_throughout=fl['fixed'],
            mean_bp_after_the_5bp_haircut=None if valid else bp - 5., **(s3 or {}), phases_right=int((n > 0).sum()), phases=len(n), neighbour_supports=c['neighbour'], block_days=float(r['block']), **{f'episodes_{a}_{b}': q for (a, b), q in x['ep'].items()}, events=w['screen']['events'], mean_sigma_rem_bp=float(r['x'][j, 1]) * 1e4)
        if tested: row.update(T_bootstrap=t['T'][j], p_bootstrap=t['p'][j], p_holm=t['holm'][j], p_maxt=t['maxt_p'][j], p_pooled=t['pooled_p'])
        if not read and not daily: row.update({f'{b}_{a}': w[a][b] for b in ('dropped', 'no_control_yet') for a in ('S1i', 'S2', 'S3')}, power_at_delta=p['reading']['event-weighted'][0], delta=p['delta'], mde80=p['reading']['event-weighted'][1], power_registered_daily_average=p['power'], power_centred_without_SR=p['reading']['daily average, centred'][0], structural_support='not yet known')
        out.append(row)
    return out

def tables(ctx, T):
    """the deciding tables of CMQ and CMR, a pass checked against the 00:00 closes, and the same tables under the 00:00 closes"""
    U, UM = cmq_rows(ctx, T, T['cmq_utc0'] or {}), cmr_rows(ctx, T, T['cmr_utc0']); return strict(cmq_rows(ctx, T), U), strict(cmr_rows(ctx, T), UM), U, UM

def shuffled_rows(ctx, T):
    """CMR on shuffled minutes: the mean and the spread of the 200 values per arm, and how many are at least as far on the claimed side as the real one"""
    out = []; sh = ctx.r['shuffle']
    for j, (k, (h, side)) in enumerate(CMR_ARMS.items()):
        X = sh['frames'][0 if h == 1 else 1]['T'][:, 1 if side > 0 else 0]; sg = -1. if side > 0 else 1.
        for w, a in (('screen', X.sum(1)), ('S1i', X[:, 0]), ('S2', X[:, 1])):
            y = a[:, 0] / np.where(a[:, 1] > 0, a[:, 1], np.nan); y = y[np.isfinite(y)]; e = T['cmr']['win'][j][w]['est'] if w != 'screen' or not T['cmr']['r'] else float(T['cmr']['r']['m'][j, 0]); one = len(y) == 0
            out.append(dict(arm=f'{k} shuffled', window=w, permutations=len(y), real=e, shuffled_mean=None if one else y.mean(), shuffled_sd=None if one else y.std(ddof=1), shuffled_q05=None if one else np.quantile(y, .05), shuffled_q95=None if one else np.quantile(y, .95), real_less_shuffled=None if one else e - y.mean(), shuffled_as_far_or_farther=int((y * sg >= e * sg).sum())))
    return out

REG = {'pass': 'passed', 'fail': 'failed', 'isolated': 'failed', 'not applicable': 'not applicable', 'inconclusive': 'ran', 'estimate': 'ran'}

def finish(ctx, r):
    T = r['tests']; O = R.Outcome; Q, M, U, UM = tables(ctx, T); D = r['cmd']; files = {'CMQ.csv': Q, 'CMR.csv': M, 'CMD_Q1.csv': D['Q1'], 'CMD_R1d.csv': D['R1d'], 'CMD_Q3.csv': D['Q3'], 'CMD_census.csv': r['census']['rows']}; out = {}; say = []; num = lambda x, f='+.4f': 'undefined' if x is None or not math.isfinite(x) else format(x, f)
    # windows, years, phases
    wrow = lambda k, w, x: dict(arm=k, window=w, **x, **(dict(s3_discount_t=T['discount']['t'], s3_discount_t_newey_west=T['discount']['nw']) if w == 'S3' else {})); files['CMQ_windows.csv'] = [wrow(k, w, v) for k, j in zip(CMQ_ARMS, range(2)) if T['cmq'] for w, v in T['cmq']['win'][j].items()] + [wrow(k, w, v) for k, x in T['t12']['rows'].items() for w, v in x['win'].items() if w != 'S3']
    files['CMR_windows.csv'] = [wrow(k, w, v) for j, k in enumerate(CMR_ARMS) for w, v in T['cmr']['win'][j].items()]
    files['CM_phases.csv'] = [dict(arm=k, phase=i, mean=v, t=u) for fam, names in (('cmq', CMQ_ARMS), ('cmr', CMR_ARMS)) if T[fam] and T[fam]['r'] for j, k in enumerate(names) for i, (v, u) in enumerate(zip(T[fam]['phases'][j], T[fam]['phase_t'][j])) if np.isfinite(v)]
    # readings beside
    files['CMQ_readings.csv'] = [dict(reading='T20 from the 00:00 closes, every input stamped before t0 (L1)', **x) for x in U]
    V = [('the registered daily average (CM-c: beside)', cmr_rows(ctx, T, daily=True)), ('T20 from the 00:00 closes, every input stamped before t0 (L1)', UM), ('the floor with 2.2 bp throughout alone, as in L2.P', cmr_rows(ctx, T, floors=('fixed',))), ('the floor with the measured half-spread alone', cmr_rows(ctx, T, floors=('measured',))), ('entry at the open of minute tau + 1', cmr_rows(ctx, T, T['cmr_entry1']))]
    files['CMR_readings.csv'] = [dict(reading=n, **x, **({f'mean_without_an_effect_{w}': v[1] for w, v in T['power'][x['arm']]['null_mean'].items()} if 'daily average' in n else {})) for n, v in V for x in v]; S = shuffled_rows(ctx, T); files['CMR_shuffled.csv'] = S
    # the family tests
    fam = lambda x, names, m: None if not (x and x['r']) else dict(members=[list(names)[i] for i in m], primary='holm', block_days=x['r']['block'], T=[x['test']['T'][i] for i in m], p=[x['test']['p'][i] for i in m], holm=[x['test']['holm'][i] for i in m], holm_rejects=[bool(x['test']['holm_reject'][i]) for i in m], max_t_p=[x['test']['maxt_p'][i] for i in m], pooled_T=x['test']['pooled_T'], pooled_p=x['test']['pooled_p'], correlation=x['test']['corr'], draws=C.B_DRAWS)
    dq = r['days']; files['CM_tests.json'] = dict(CMQ=fam(T['cmq'], CMQ_ARMS, (0, 1)), CMR=fam(T['cmr'], CMR_ARMS, (2, 3)), stepm=T['stepm'], pbo_of_the_four_CMR_arms_information_only=T['pbo'], s3_discount=T['discount'], data=dict(**r['cmq']['data'], sigma_hat_is_har_from=dq['switch'], days_on_which_t20_differs_between_the_two_closes=dq['days_t20_differs'], half_spread_days_measured=r['quotes']['days_measured'], years_removed_by_TF0=ctx.gates['TF0'].get('years_removed_intraday'), permutations=r['shuffle']['n']))
    # Binance
    B = T['binance']; rows = []
    for names, mine, his in ((CMQ_ARMS, T['cmq'] and [x['screen'] for x in T['cmq']['win']], B and B['cmq']), (CMR_ARMS, [x['screen'] for x in T['cmr']['win']], B and B['cmr'])):
        for j, k in enumerate(names):
            a, b = (mine[j]['est'] if mine else math.nan), (his[j]['est'] if his else math.nan); same = None if not (math.isfinite(a) and math.isfinite(b)) else a * b > 0; rows.append(dict(arm=k, bitstamp=a, binance=b, binance_se=his[j]['se'] if his else math.nan, same_sign=same, flag='' if same else 'not compared' if same is None else 'data defect flagged: the venues differ in sign'))
    files['CM_binance.csv'] = rows; flags = [x['arm'] for x in rows if x['same_sign'] is False]
    # outcomes and lines
    for x in Q:
        k = x['arm']; v = x['outcome']; w = (T['cmq'] or {}).get('win'); out[k] = O(REG[v], t=x.get('t_fixed_b'), n=w[list(CMQ_ARMS).index(k)]['screen']['days'] if w else None, note=('' if v in ('pass', 'fail') else v + ': ' if v != 'not applicable' else '') + x['why'])
        say.append(f"{k}: {v.upper()} ({x['why']})" + ('' if 'gain' not in x else f". Gain {x['gain']:+.2%}, 90% interval {x['gain_ci90_low']:+.2%} to {x['gain_ci90_high']:+.2%} (S1i {x['gain_S1i']:+.2%}, S2 {x['gain_S2']:+.2%}); Holm p {num(x['p_holm'], '.4f')}, max-t p {num(x['p_maxt'], '.4f')}, t {num(x['t_fixed_b'], '+.2f')}; {s3_words(x)}, t {num(x['s3_t'], '+.2f')} beside the discount {x['s3_discount_t']:.3f} ({x['s3_discount_t_newey_west']:.3f} with Newey-West); phases {x['phases_right']} of {x['phases']}; fewest episodes {min(T['cmq']['ep'].values())}"))
        if 'gain' in x: say.append(f"  {k}: dispersion of the differential {x['dispersion']:.3f} of the benchmark's loss; power at the effect of interest {x['power_at_delta']:.2f} at the scatter of L2's worlds (0.026 to 0.034), {x['power_at_dispersion_030']:.4f} at 0.30, {x['power_at_dispersion_055']:.4f} at 0.55, {x['power_at_dispersion_080']:.4f} at 0.80, 0.5 at {x['dispersion_of_power_half']:.3f}. N {x['bar_N_printed_only']} is printed only; L2.C's size factors {x['l2c_factor_PW']:.3f} on PW and {x['l2c_factor_W0']:.3f} on W0, not applied; {x['proxy']}")
        say += [f"  {k}: {w}" for w in (fail_words(x), s3_near(x)) if w]
    for k, x in T['t12']['rows'].items(): s = x['win']['screen']; lo, hi = C.ci90(s['g'], s['g_se']); out[k] = O('ran', t=x['est'] / x['se'], n=s['days'], note=f"gain {s['g']:+.4f}, 90% {lo:+.4f} to {hi:+.4f}; fewest T12 episodes {min(T['t12']['ep'].values())}"); say.append(f"{k} (readout): gain {s['g']:+.2%}, 90% interval {lo:+.2%} to {hi:+.2%}; fewest episodes of a state in a window {min(T['t12']['ep'].values())}; {x['undefined_days']} days without a closed candle of the state")
    for k in CMQ_READ:
        if k not in out: out[k] = O('not applicable', note='no closed candle of a state'); say.append(f'{k} (readout): not applicable, no closed candle of a state')
    for j, x in enumerate(M):
        k = x['arm']; v = x['outcome']; note = f"{'' if v in ('pass', 'fail', 'not applicable') else v + ': '}{x['why']}; {num(x['mean_sigma_rem'])} sigma_rem"; out[k] = O(REG[v], t=x.get('t_fixed_b_claimed_side'), n=x['events'], note=note)
        say.append(f"{k}: {v.upper()} ({x['why']}). Mean {num(x['mean_sigma_rem'])} sigma_rem (predicted {x['predicted']}), 90% interval {num(x['ci90_low'])} to {num(x['ci90_high'])}, {x['events']:,} events" + ('' if 'seen_bar' not in x else f"; {x['mean_bp_claimed_side']:+.1f} bp on the claimed side (floors {x['floor_bp']:.1f} measured, {x['floor_bp_with_2_2_throughout']:.1f} with 2.2 bp throughout); S1i {x['mean_S1i']:+.4f}, S2 {x['mean_S2']:+.4f}; t {x['t_fixed_b_claimed_side']:+.2f} against the seen bar {x['seen_bar']:.2f} (beside: {x['t_dsr_at_the_floor']:.2f} at the 1/n floor, 3.8)" + (f", Holm p {num(x['p_holm'], '.4f')}, max-t p {num(x['p_maxt'], '.4f')}" if 'p_holm' in x else '')
                   + f"; {s3_words(x)}, t {num(x['s3_t'], '+.2f')} beside the discount {x['s3_discount_t']:.3f} ({x['s3_discount_t_newey_west']:.3f} with Newey-West); dropped without an entry S1i {x['dropped_S1i']}, S2 {x['dropped_S2']}, S3 {x['dropped_S3']}; no control yet S1i {x['no_control_yet_S1i']}, S2 {x['no_control_yet_S2']}, S3 {x['no_control_yet_S3']}; {x['proxy']}"))
        say += [f"  {k}: {w}" for w in (s3_near(x),) if w]
        if 'power_at_delta' in x: say.append(f"  {k}: power at 0.15 sigma_rem {x['power_at_delta']:.4f}" + (f" (registered daily average {x['power_registered_daily_average']:.4f}; its centred reading {x['power_centred_without_SR']:.1%}, without world SR: part of the registered power is the lean of the statistic)" if x['label'] == 'test' else '') + f'; {SUPPORT}')
        s = next(y for y in S if y['arm'] == f'{k} shuffled' and y['window'] == 'screen'); say.append(f"  {k}: on shuffled minutes {num(s['shuffled_mean'])} (5% to 95%: {num(s['shuffled_q05'])} to {num(s['shuffled_q95'])}); {s['shuffled_as_far_or_farther']} of {s['permutations']} permutations are as far on the claimed side"); out[f'{k} shuffled'] = O('ran', n=s['permutations'], note=f"mean {num(s['shuffled_mean'])}, real {num(s['real'])}")
        e = V[4][1][j]; out[f'{k} entry+1'] = O('ran', t=e.get('t_fixed_b_claimed_side'), n=e['events'], note=f"mean {num(e['mean_sigma_rem'])} sigma_rem"); a = V[0][1][j]; say.append(f"  {k}: beside, entry one minute earlier {num(e['mean_sigma_rem'])}; registered daily average {num(a['mean_sigma_rem'])} (without an effect it is {', '.join(f'{v[1]:+.3f} on {w}' for w, v in T['power'][k]['null_mean'].items())})")
    bare = lambda x: x.get('outcome_without_the_s3_rule', x['outcome']); differ = lambda a, b, n: [f"{x['arm']} would be '{bare(y)}' and not '{bare(x)}' with {n}" for x, y in zip(a, b) if bare(x) != bare(y)]      # like with like: S3 is not read for the 00:00 closes
    changed = [t for n, v in V[:4] for t in differ(M, v, n)] + differ(Q, U, V[1][0])
    say.append('Readings beside: ' + ('; '.join(changed) + ' (before the S3 rule; a pass needs the 00:00 closes and both floors too, every other reading only stands beside)' if changed else 'none would change an outcome before the S3 rule')); say.append('F2 runs on the owner\'s machine as an existing forward record of the same idea; research does not read it')
    out['CMQ other readings'] = O('ran', n=len(U)); out['CMR other readings'] = O('ran', n=sum(len(v) for _, v in V[:4])); out['CM Binance check'] = O('ran' if B is None else 'failed' if flags else 'passed', n=len(rows), note='no Binance minutes' if B is None else 'data defect flagged, no kill: ' + ', '.join(flags) if flags else 'same sign for every arm compared')
    say.append('Binance check: ' + out['CM Binance check'].note)
    for rows_, kind in ((D['Q1'], 'Q1'), (D['Q3'], 'Q3'), (D['R1d'], 'R1d')):
        for x in rows_:
            if x['window'] != 'screen': continue
            e = x['difference'] if kind == 'Q1' else x['difference_down_less_up'] if kind == 'Q3' else x['mean_sigma_rem']; n = x['candles'] if kind == 'Q1' else x['fills_up'] + x['fills_down'] if kind == 'Q3' else x['events']; out[x['arm']] = O('ran', t=e / x['se'] if x['se'] and x['se'] > 0 else None, n=n, note=f"{num(e)}, 90% {num(x['ci90_low'])} to {num(x['ci90_high'])}")
            say.append(f"{x['arm']} (descriptive, {x['frame']} under {x['state']}): " + (f"rate {num(x['rate'], '.1%')}, shuffled minutes {num(x['shuffled_minutes'], '.1%')} (two-barrier {num(x['two_barrier'], '.1%')}), difference {num(e)}" if kind == 'Q1' else f"reached {num(x['reached_down'], '.1%')} in down states and {num(x['reached_up'], '.1%')} in up states, less shuffled minutes, down less up {num(e)}" if kind == 'Q3' else f"mean {num(e)} sigma_rem (predicted {x['predicted']})") + f", 90% interval {num(x['ci90_low'])} to {num(x['ci90_high'])}; {x['episodes']} episodes" + (f"; {x['proxy']}" if kind != 'R1d' else f"; dropped without an entry {x['dropped_without_an_entry']}, no control yet {x['no_control_yet']}"))
    for p, f, *_ in PAIRS:
        if f'CMD-Q3 {p}' not in out: out[f'CMD-Q3 {p}'] = O('archived', note='not run: frame excluded by TF0.3 (ties)'); say.append(f'CMD-Q3 {p}: not run, {f} is excluded from fill-then-reach endpoints by TF0.3 (ties)')
    for f in CENSUS: c = [x for x in r['census']['rows'] if x['frame'] == f]; tot = next(x for x in c if x['group'] == 'candles per window'); out[census_id(f)] = O('ran', n=tot['candles'], note=tot['label'])
    say.append(f'CMD-C census: {len(CENSUS)} frames in CMD_census.csv ({", ".join(REPORTED_ONLY)} reported only, {", ".join(UNDECIDED)} not decided); no threshold may be set from it')
    passed = [x['frame'] for x in Q if x['outcome'] == 'pass']
    if passed: files['CMQ_source_quantiles.json'] = {x['arm']: dict(zip(('quantiles', 'candles_up', 'candles_down'), r['cmq']['quantiles'][x['arm']]), unit='depth / (sigma-hat x sqrt(hours / 24))', candles='2017-01-01 to 2025-12-08') for x in Q if x['outcome'] == 'pass'}; say.append(f"CMQ pass at {', '.join(passed)}: batch FW makes one weight-0 source record 'counter-move depth quantiles by trend state' (sources pool, slot 3)")
    if any(x['outcome'] == 'pass' for x in M): say.append(f'A CMR pass creates no source, no rule and no forward record; it can only motivate a later, separately registered money test. {SUPPORT}')
    gate = dict(passed=True, cmq={x['arm']: x['outcome'] for x in Q}, cmr={x['arm']: x['outcome'] for x in M}, cmq_sources=passed, cmq_4h_for_cml_f='4h' in passed, structural_support='not yet known', binance_flags=flags)
    dev = [dict(id='D-V12-CM-1', what="three keys that the plan of 2.9 does not list: 'CMQ other readings' and 'CMR other readings' (the registered daily average, T20 from the 00:00 closes, each of the two floors alone) and 'CM Binance check'", why='other readings of the text are printed and therefore counted (G8); the bars, families and N of out/power.csv were fixed before and do not move (2.8)'),
           dict(id='D-V12-CM-2', what="a CMR pass has to hold under two floors in basis points: with the half-spread measured from 2024-09-30 on, and with 2.2 bp throughout as L2.P sized it", why='2.6 does not say which half-spread holds on the days without quotes; decided by the owner\'s session on 2026-12-24 at 11:48 UTC, before CM ran; it can only take a pass away'),
           dict(id='D-V12-CM-3', what="a pass of CMQ or CMR has to hold with T20 and sigma-hat from the last minute stamped before 00:00 as well, before the S3 rule", why='the engine close (L10) lies one minute inside a candle that opens at 00:00 (L1); decided by the owner\'s session on 2026-12-24 at 11:48 UTC, before CM ran; it can only take a pass away')]
    return R.Result(files, out, say, gate=gate, deviations=dev)


# ------------------------------------------------------------------ dry worlds
@njit(cache=False)
def planted_path(z, u, seg, par, sig):
    """minute log closes, highs and lows with a volatility of `sig` a day in every 5 minutes of every state, so that sigma-hat sees no difference between states, but with a
    structure that depends on T20: par[segment, 0 up 1 down] = (share of the 5-minute variance, minutes): a component that reverts within the minutes
    (positive) or a drift that lasts them (negative)"""
    n = len(z); nd = n // 1440; lc = np.empty(n); lh = np.empty(n); ll = np.empty(n); dc = np.zeros(nd); X = 0.; M = 0.; T = 0.; p = 0.; v = sig * sig / 288.; s = sig / math.sqrt(1440.)
    for d in range(nd):
        up = d >= 21 and dc[d - 1] > dc[d - 21]; a, t = par[seg[d], 0 if up else 1]; phi = math.exp(-1. / abs(t)); sm = math.sqrt(a * v / (2. * (1. - phi ** 5)) * (1. - phi * phi)); sd = math.sqrt(a * v / 25. * (1. - phi * phi)); sx = math.sqrt((1. - a) * v / 5.)
        for m in range(d * 1440, d * 1440 + 1440):
            if t < 0: X += M; M = 0.; T = phi * T + sd * z[m, 1]; X += T + sx * z[m, 0]
            else: T = 0.; X += sx * z[m, 0]; M = phi * M + sm * z[m, 1]
            c = X + M; r = c - p; lc[m] = c; lh[m] = p + .5 * (r + math.sqrt(r * r - 2. * s * s * math.log(u[m, 0]))); ll[m] = p + .5 * (r - math.sqrt(r * r - 2. * s * s * math.log(u[m, 1]))); p = c
        dc[d] = p
    return lc, lh, ll

def as_store(lc, lh, ll, day0, rng, start=30000., notrade=.01):
    """log arrays as the store's minutes in cents; a share of the minutes has no trade and stays at the close before it"""
    c, h, l = (np.maximum(np.round(start * np.exp(x), 2), .01) for x in (lc, lh, ll)); n = len(c); tr = rng.random(n) >= notrade; tr[0] = True; c = c[np.maximum.accumulate(np.where(tr, np.arange(n), 0))]; o = np.r_[start, c[:-1]]
    h = np.where(tr, np.maximum(h, np.maximum(o, c)), c); l = np.where(tr, np.minimum(l, np.minimum(o, c)), c); vs = rng.integers(1, 60, n) * 10 ** 7; vs[~tr] = 0
    return dict(em=day0 * 1440 + np.arange(n, dtype=np.int64), o=o, h=h, l=l, c=c, vs=vs.astype(np.int64), flag=(~tr).astype(np.uint8))

START = lib._day('2015-12-01'); REVERT = ((.95, 10.), (.6, 90.)); FLIP = ((.03, -60.), (.6, 60.))
def plant(*segments, trend=0, other=False, quotes_=True):
    """a store from 2015-12-01 on: `segments` = the structure in S1i and before, in S2, in S3. trend: instead of it trends that turn every `trend` days, so that the state hardly changes"""
    def build(ctx, folder):
        nd = VW.DAY1 + 1 - START; g = np.random.default_rng(ctx.seed(0, R.W_PW)); z, u = g.standard_normal((nd * 1440, 2)), 1. - g.random((nd * 1440, 2)); day = START + np.arange(nd); seg = np.where(day < C.D0 + C.A22, 0, np.where(day < C.D0 + C.AE, 1, 2))
        if trend: v, m = (.015, .008) if trend < nd else (.005, .004); r = v / math.sqrt(1440.) * z[:, 0] + np.repeat(np.where(np.arange(nd) // trend % 2 == 0, m, -m), 1440) / 1440.; lc = np.cumsum(r); p = lc - r; lh, ll = np.maximum(p, lc) + 2e-4 * np.abs(z[:, 1]), np.minimum(p, lc) - 2e-4 * np.abs(z[:, 1])
        else: lc, lh, ll = planted_path(z, u, seg, np.array(segments), .03)
        del z, u; M = as_store(lc, lh, ll, START, g); k = M['em'] >= lib._day('2017-08-17') * 1440; bn = {c: M[c][k] * 1.0004 for c in 'ohlc'}; bn['em'] = M['em'][k]
        if other: N = VW.minutes('PW', VW.words(ctx.seed(1, R.W_PW)), START, VW.DAY1 + 1); bn = {c: N[c][k] for c in ('em', *'ohlc')}
        VW.store(folder, M, dict(binance=bn, **(dict(zip(('cex_bid', 'cex_ask'), VW.quotes(M, g)) ) if quotes_ else {})), derive=False)
    return build

def full_world(ctx, folder):
    """the real span with a W0 path: the run that measures time, memory and disk"""
    M = VW.minutes('W0', VW.words(ctx.seed(0, R.W_W0)), VW.DAY0, VW.DAY1 + 1, start=30000., tick=1., cut_ends=True); g = np.random.default_rng(ctx.seed(1, R.W_W0)); q = VW.quotes(M, g, stale=[(700, 40), (50000, 300)]); k = (M['em'] >= lib._day('2017-08-17') * 1440) & (M['em'] < lib._day('2026-12-01') * 1440)
    bn = {c: M[c][k] * 1.0004 for c in 'ohlc'}; bn['em'] = M['em'][k]; VW.store(folder, M, dict(cex_bid=q[0], cex_ask=q[1], binance=bn), derive=False)

REACH = ('5m', '10m', '15m', '30m', '1h', '2h', '3h', '4h', '6h', '10h', '12h', '1d', '2d', '3d', '1w')
def tf0(bad=(), **k): return dict(TF0=dict(dict(passed=True, stop_reason=None, years_removed_intraday=[], frames_excluded_ties=[], proxy={f: dict(validated=f not in bad, label='' if f not in bad else 'proxy not validated', trade_through_bp=5 if f in bad else 1) for f in REACH}, stale_minutes_excluded_from=15, fill_ratio_held_out={'from': HELD0, 'ratio': 1.07}), **k))
WORLDS = {
    'W0': R.World(full_world, gates=tf0(), about='W0 over the real span of the store, 200 permutations; the run to measure time, memory and disk'),
    'PW-pass': R.World(plant(REVERT, REVERT, REVERT), gates=tf0(), about='counter-moves revert, faster in up states: CMQ and CMR-4h meet their rules'),
    'PW-s3': R.World(plant(REVERT, REVERT, FLIP), gates=tf0(), about='the same until 2025-12-08, the reverse in S3: the S3 rule rejects'),
    'PW-flip': R.World(plant(REVERT, FLIP, FLIP), gates=tf0(), about='the structure turns round in 2022: windows of opposite sign'),
    'PW-few': R.World(plant(trend=300), gates=tf0(), about='trends of 300 days: fewer than 30 episodes, not applicable'),
    'PW-one': R.World(plant(trend=10 ** 6), gates=tf0(), about='one long rise: no down state, so there is nothing to test on'),
    'PW-gates': R.World(plant(REVERT, REVERT, REVERT, other=True, quotes_=False), gates=tf0(bad=('1h', '4h'), years_removed_intraday=[2023], frames_excluded_ties=['1d']), about='TF0 removed a year and a frame and did not validate 1h and 4h; no quotes; another path as Binance'),
    'TF0-failed': R.World(None, gates=dict(TF0=dict(passed=False, stop_reason=STOP)), about='TF0 did not pass: nothing runs')}

BATCH = R.Batch('CM', b=6, script=__file__, arms=ARMS, steps=[('days', days), ('quotes', quotes), ('cmq', cmq), ('cmr', cmr), ('binance', binance), ('shuffle', shuffle), ('cmd', cmd), ('census', census), ('tests', tests)], finish=finish, s3=('days', 'cmq', 'cmr'), needs=('TF0',),
                blocked=lambda ctx: None if ctx.gates['TF0'].get('passed') else STOP, worlds=WORLDS, planned={'F-DIST': 5, 'F-SLEEVE': 13, 'descriptive': 32, 'deterministic': 1}, about='CM: counter-moves inside trends')

if __name__ == '__main__': sys.exit(R.main(BATCH))
