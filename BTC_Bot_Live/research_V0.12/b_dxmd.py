"""research_V0.12 batch DX-MD: the 0.5% move by frame (PREREG.md section 11, tf28.md TF-MOVE-D). Descriptive: 15 counted runs and one more for the other
settings together, no alpha, no rule, no S3.

  frames      5m to 3d, all phases of 2.2's grid, and 1w as rolling windows that start every day. A candle has to close inside its window (S1i, S2)
  moves       how often the price reaches +0.5% and -0.5% of the candle's open, which of them first, and after how many minutes (Kaplan-Meier)
  orders      a resting buy at the open, 0.25% and 0.5% below it, target 0.5% above its fill, sold at the candle's end otherwise (L4, L5, L8, L12): how often it fills,
              how often a filled order reaches its target, after how long, and what a fill earns at 0% fee and 2 bp a side
  strata      window, phase, sigma-hat tercile, hour of day (frames below a day), weekend
  proxy       what the candle's own fields say without minutes, against the minutes (L7)
  benchmarks  the two-barrier benchmark of 2.5 against the shuffled-minute benchmark (200 random orders per candle), per frame and by its own probability
  intervals   90%, from 5,000 draws of whole days in blocks of at least twice the candle's length: phases and rolling weeks that overlap stay together
              (the times: 500 draws)

  python3 -B b_dxmd.py                         the real run (needs out/run_ok_DX-MD.json and complete TF0, HV and CM)
  python3 -B b_dxmd.py --dry W0 --to DIR       the real length with all 200 random orders; the other worlds use fewer"""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np
import lib
import b_dx_core as X
import b_dxmd_core as M

C, CM = X.C, X.CM; FR = list(M.FRAMES); A = X.A18; DAYS = X.AE - A; NG = 6
COST = 4e-4; PERMS = 200; FEW = 8; PARTS = 4; BINS = 10; KM_DRAWS = 500; HELD0 = CM.HELD0
POINTS = (5, 15, 30, 60, 120, 240, 480, 720, 1440, 2880, 4320, 10080); SPANS = {'S1i and S2': (0, DAYS), 'S1i': (0, X.A22 - A), 'S2': (X.A22 - A, DAYS)}
BUYS = ('at the open', '0.25% below', '0.5% below'); CLOCKS = ['up 0.5%', 'down 0.5%'] + [f'fill of the buy {b}' for b in BUYS] + [f'fill to target, buy {b}' for b in BUYS]
SENS = {'registered': {}, 'trade-through 5 bp': dict(tt=5e-4), 'order live one minute later': dict(live=2), 'move of 0.3%': dict(x=.003), 'move of 0.8%': dict(x=.008)}
OTHER = 'DX-MD other settings'                                                             # one counted key for them all
ORDER = ('up_first', 'down_first', 'same_minute', 'up_first_of_ordered')                    # what a frame that TF0.3 excluded for ties does not get, with the orders

ARMS = [R.Arm(f'DX-MD {f}', 'descriptive', f"DX-MD {f}: how often and how fast a 0.5% move happens, and a resting buy's fill and target", '11', dict(entry='DX-MD', frame=f, minutes=L, phases=list(lib.phase_offsets(f)), move_pct=.5, buys_pct=[0, .25, .5], permutations=PERMS, windows=['S1i', 'S2']), X.SPAN, note=X.NOTE + ('; windows that start every day' if f == '1w' else '')) for f, L in M.FRAMES.items()] + [
    R.Arm(OTHER, 'descriptive', 'DX-MD other settings: moves of 0.3% and 0.8%, a trade-through of 5 bp, the order live one minute later', '11', dict(entry='DX-MD', frames=FR, settings=[k for k in SENS if k != 'registered'], windows=['S1i', 'S2']), X.SPAN, kind='variant', note='reading; not in the plan of 2.9 (D-V12-DX-MD-1)')]


# ------------------------------------------------------------------ inputs
_KEEP = {}
def perms(ctx): return PERMS if ctx.dry in (None, 'W0') else FEW

def inputs(ctx):
    hv, sw = X.sigma(ctx); s = np.sqrt(hv[A:X.AE]); q = CM.quotes(ctx); return dict(hv=hv, switch=sw, terciles=np.quantile(s, (1 / 3, 2 / 3)), half=q['half_bp'][:X.AE] * 1e-4, days_measured=q['days_measured'])

def profile(ctx):
    k = (ctx.dry, ctx.folder)
    if _KEEP.get('k') != k: _KEEP.update(k=k, v=C.profile(CM.bitstamp(ctx)['lc']))
    return _KEEP['v']

def candles(ctx, f):
    """the candles of a frame that count: their first minute on the day axis, their day (0 = 2018-01-01), the variance sigma_f^2 of 2.5 and their length"""
    LM = M.FRAMES[f]; o = lib.phase_offsets(f); step = o[1]; t0 = np.arange(A * 1440, X.AE * 1440, step); d = t0 // 1440; end = t0 + LM; ok = X.days_left(ctx); k = (X.window_of(d, end) >= 0) & ok[d] & ok[np.minimum((end - 1) // 1440, X.AE - 1)]
    t0, d = t0[k], d[k]; cum, ver = profile(ctx); return dict(LM=LM, step=step, t0=t0, day=d - A, v=ctx.r['inputs']['hv'][d] * X.share(cum, ver, d, t0 % 1440, LM))

def groups(ctx, f, c):
    """per candle its strata as numbers of one list, and the list: all, sigma-hat tercile, weekend, hour of the day (frames below a day), phase"""
    I = ctx.r['inputs']; t0, day, LM = c['t0'], c['day'], c['LM']; em = t0 + C.D0 * 1440; wk = ((em // 1440 + 3) % 7) >= 5                    # day 0 of the epoch was a Thursday
    ph = (em + (3 * 1440 if f == '1w' else 0)) % LM // c['step']; names = [('all', 'all')] + [('sigma-hat tercile', t) for t in ('low', 'middle', 'high')] + [('day', 'Monday to Friday'), ('day', 'weekend')]; G = [np.zeros(len(t0), np.int16), 1 + np.searchsorted(I['terciles'], np.sqrt(I['hv'][day + A]), 'right'), 4 + wk]
    if LM < 1440: names += [('hour (UTC)', f'{h:02d}') for h in range(24)]; G.append(NG + t0 % 1440 // 60)
    G.append(len(names) + ph); names += [('phase, minutes after the frame\'s own grid', str(int(p))) for p in lib.phase_offsets(f)]; return np.stack(G, 1).astype(np.int16), names

def weights(ctx, f, w, block, B=X.B_DRAWS): a, b = SPANS[w]; return X.draws(b - a, block, [ctx.seed(X.ROW['DX-MD'], X.wtype(ctx)), FR.index(f), list(SPANS).index(w)], B)

def run_scan(ctx, f, c, **k):
    P = CM.bitstamp(ctx); a = dict(x=X.MOVE, tt=CM.proxy(ctx, f)[1], live=1); a.update(k); return M.scan(P['lo'], P['lh'], P['ll'], P['lc'], P['tr'], c['t0'], c['LM'], a['x'], M.DS, a['tt'], a['live'], ctx.r['inputs']['half'][(c['t0'] + c['LM'] - 1) // 1440], COST)


# ------------------------------------------------------------------ one frame
STATS = {'up': (M.UP, M.N), 'down': (M.DN, M.N), 'up_first': (M.UPF, M.N), 'down_first': (M.DNF, M.N), 'same_minute': (M.TIE, M.N), 'neither': (None, M.N), 'both': (None, M.N), 'up_first_of_ordered': (M.UPF, None)}
def stats(E, open_=True):
    """from day sums (days x ... x NC) the numerators and denominators of the statistics, by name"""
    any_ = E[..., M.UPF] + E[..., M.DNF] + E[..., M.TIE]; out = {}
    for k, (a, b) in STATS.items(): out[k] = (E[..., M.N] - any_ if k == 'neither' else E[..., M.UP] + E[..., M.DN] - any_ if k == 'both' else E[..., a], E[..., b] if b is not None else E[..., M.UPF] + E[..., M.DNF])
    if not open_: out = {k: v for k, v in out.items() if k not in ORDER}
    for j in range(M.ND if open_ else 0): out.update({f'fill_{j}': (E[..., M.FI + j], E[..., M.N]), f'target_{j}': (E[..., M.TG + j], E[..., M.FI + j]), f'net_bp_{j}': (1e4 * E[..., M.NET + j], E[..., M.FI + j])})
    return out

def block_of(E, a, b, LM):
    """2.7 F3: the largest Politis-White length over the daily rates that the tables show, never below 10 days and twice the candle"""
    n = E[a:b, M.N]
    with np.errstate(invalid='ignore', divide='ignore'): return max(X.block_days(E[a:b, c] / n, LM) for c in (M.UP, M.DN, M.UPF, M.DNF, M.FI + 1, M.TG + 1, M.FI + 2, M.TG + 2))

def times(c, tu, td, f, g):
    """per clock the minutes until the event or until the candle's end, whether it happened, and which candles have the clock running"""
    LM = c['LM']; out = [(np.where(t >= 0, t + 1, LM), t >= 0, slice(None)) for t in (tu, td, *f.T)]
    for j in range(M.ND): k = f[:, j] >= 0; a, b = f[k, j].astype(int), g[k, j].astype(int); out.append((np.where(b >= 0, b - a, LM - 1 - a), b >= 0, k))
    return out

def on_quotes(rate, ratio):
    """B5.3's ratio is the fill rate by Bitstamp's minute trade-through over the one by CEX.IO's quote crossing (research_V0.11/out/B5/B5_3_haircut.json), so a rate measured on Bitstamp is divided by it"""
    return rate / ratio if ratio and rate is not None else None


def frame(ctx, f):
    c = candles(ctx, f); LM, day = c['LM'], c['day']; valid, tt = CM.proxy(ctx, f); open_ = f not in (ctx.gates['TF0'].get('frames_excluded_ties') or []); half = ctx.r['inputs']['half']; tu, td, fi, tg, net, fp, nv, fr = run_scan(ctx, f, c); G, names = groups(ctx, f, c)
    E = M.tally(day, G, tu, td, fi, tg, net, DAYS, len(names)); base = dict(arm=f'DX-MD {f}', frame=f); blocks = {w: block_of(E[0], a, b, LM) for w, (a, b) in SPANS.items()}; rows, T = [], []
    for w, (a, b) in SPANS.items():
        n = NG if w != 'S1i and S2' else len(names); wt = weights(ctx, f, w, blocks[w]); S = stats(E[:n, a:b].transpose(1, 0, 2), open_); q = {k: X.ratios(x, y, wt) for k, (x, y) in S.items()}
        for i in range(n): rows.append(dict(base, window=w, stratum=names[i][0], value=names[i][1], candles=int(E[i, a:b, M.N].sum()), **{k2: round(float(v[e][i]), 6 if 'net' not in k else 3) for k, v in q.items() for k2, e in ((k, 'est'), (k + '_low', 'lo'), (k + '_high', 'hi'))}))
        for name, (dur, ev, k) in zip(CLOCKS, times(c, tu, td, fi, tg)):
            if not open_ and name not in CLOCKS[:2]: continue
            cu, dr = M.km(dur, ev, day[k], a, b, LM, wt[:KM_DRAWS]); r = dict(base, window=w, clock=name, started=int(((day[k] >= a) & (day[k] < b)).sum()), events=int((ev & (day[k] >= a) & (day[k] < b)).sum()))
            for p in (.25, .5, .75): r[f'minutes_until_{int(100 * p)}pct'] = int(M.when(cu, p)) or None
            m = M.when(dr, .5); z = np.quantile(np.where(m > 0, m, np.inf), (.05, .95), method='nearest'); r.update(median_low=z[0], median_high=z[1])                              # the draws in which the half is not reached count as never
            for p in POINTS:
                if p <= LM: r.update({f'by_{p}': round(float(cu[p - 1]), 6), f'by_{p}_low': round(float(np.quantile(dr[:, p - 1], .05)), 6), f'by_{p}_high': round(float(np.quantile(dr[:, p - 1], .95)), 6)})
            T.append(r)
    # the proxy against the minutes
    first = np.where((tu >= 0) & (td >= 0), np.where(tu < td, 1, np.where(td < tu, 2, 3)), np.where(tu >= 0, 1, np.where(td >= 0, 2, 0))); PX = []
    for name, p, t in [('first passage', fp, first), ('first passage, the extreme that came first', nv, first)] + [(f'buy {b}', fr[:, j], np.where(tg[:, j] >= 0, 2, np.where(fi[:, j] >= 0, 1, 0))) for j, b in enumerate(BUYS)]:
        if not open_: continue
        both = (tu >= 0) & (td >= 0); on = both if 'came first' in name else np.ones(len(p), bool); dec = on & (p != 3); PX.append(dict(base, endpoint=name, among='candles that reached both' if 'came first' in name else 'all candles', candles=int(on.sum()), share_decided=dec.sum() / max(on.sum(), 1), share_undetermined=(on & (p == 3)).sum() / max(on.sum(), 1), right_when_decided=(p == t)[dec].mean() if dec.any() else None))
    # the other settings
    SE = []
    for name, k in SENS.items():
        if k.get('tt', 1.) <= tt or (name != 'registered' and not open_ and 'move' not in name): continue
        a = (tu, td, fi, tg, net) if not k else run_scan(ctx, f, c, **k)[:5]; e = M.tally(day, np.zeros((len(day), 1), np.int16), *a, DAYS, 1)[0]
        for w, (x, y) in SPANS.items(): S = stats(e[x:y].sum(0), open_); SE.append(dict(base, arm=OTHER if k else base['arm'], setting=name, window=w, **{q: round(float(u / v), 6) if v > 0 else None for q, (u, v) in S.items()}))
    late = int(lib._day(HELD0)) - C.D0 - A; h = E[0, late:].sum(0); g = ctx.gates['TF0'].get('fill_ratio_held_out', {}).get('ratio'); HO = [dict(base, buy=b, candles=int(h[M.N]), fill_rate_from_2025_07_01=h[M.FI + j] / h[M.N] if h[M.N] else None, held_out_ratio=g, divided_by_the_ratio=on_quotes(h[M.FI + j] / h[M.N] if h[M.N] else None, g)) for j, b in enumerate(BUYS) if open_]
    # the two-barrier benchmark per candle: day sums and bins of its own probability
    p = two_barrier(ctx, c, tt, fi); b = bins(p); z = np.zeros((4, BINS, 3)); act = np.stack([tu >= 0, td >= 0, first == 1, first == 2], 1)
    for o in range(4): z[o] = np.stack([np.bincount(b[:, o], x, BINS) for x in (np.ones(len(day)), p[:, o], act[:, o])], 1)
    TB = np.stack([np.bincount(day, x, DAYS) for x in p.T], 1)
    return dict(rows=rows, times=T, proxy=PX, sens=SE, held=HO, E=E[0], TB=TB, bins=z, blocks=blocks, candles=len(day), left_out_order=not open_, validated=valid, tt_bp=tt * 1e4, half_bp=float(half[A:].mean() * 1e4))

def two_barrier(ctx, c, tt, fi):
    """per candle P(up), P(down), P(up first), P(down first), P(fill) per d, and per d P(target within the time left after the actual fill minute), 0 without a fill"""
    lu, ld = math.log(1. + X.MOVE), -math.log(1. - X.MOVE); v = c['v']; P = [M.barrier(v, lu, ld)]; s = np.sqrt(2. * v); cum, ver = profile(ctx); d = c['day'] + A
    for x in M.DS: P.append(M.erfc_(-(math.log(1. - x) + math.log(1. - tt)) / s)[:, None])
    for j in range(M.ND):
        q = np.zeros(len(v)); k = np.flatnonzero((fi[:, j] >= 0) & (fi[:, j] < c['LM'] - 1)); m = c['t0'][k] % 1440 + fi[k, j] + 1; left = ctx.r['inputs']['hv'][d[k]] * (X.share(cum, ver, d[k], c['t0'][k] % 1440, c['LM']) - part(cum, ver, d[k], c['t0'][k] % 1440, m)); q[k] = M.erfc_((lu + math.log(1. + tt)) / np.sqrt(2. * np.maximum(left, 1e-300))); P.append(q[:, None])
    return np.concatenate([x.astype(np.float32) for x in P], 1)                             # 4 million candles of 5 minutes: single precision halves the memory

def part(cum, ver, d, a, b):
    """the share of the day's variance that the minutes a .. b after the open of day d hold; b may lie days later"""
    q, r = np.divmod(b, 1440); return q + cum[ver[d], r] - cum[ver[d], a]

def bins(p): return np.minimum((p[:, :4] * BINS).astype(np.uint8), BINS - 1)

def frames(ctx): CM.bitstamp(ctx); profile(ctx); return ctx.map(frame, FR)

def _shuffle(ctx, item):
    f, k = item; c = candles(ctx, f); tt = CM.proxy(ctx, f)[1]; n = perms(ctx); e = np.linspace(0, n, PARTS + 1).astype(int); P = CM.bitstamp(ctx); lu, ld = math.log(1. + X.MOVE), -math.log(1. - X.MOVE)
    return M.shuffled(P['lo'], P['lh'], P['ll'], P['lc'], P['tr'], c['t0'], c['day'], bins(M.barrier(c['v'], lu, ld).astype(np.float32)), c['LM'], X.MOVE, M.DS, tt, ctx.seed(X.ROW['DX-MD'], X.wtype(ctx)), int(e[k]), int(e[k + 1]), DAYS, BINS)

def shuffle(ctx):
    """200 random orders of the minutes of every candle: the outcomes as day sums and by bins of the two-barrier probability"""
    CM.bitstamp(ctx); profile(ctx); it = [(f, k) for f in FR for k in range(PARTS)]; x = ctx.map(_shuffle, it); n = np.diff(np.linspace(0, perms(ctx), PARTS + 1).astype(int)) / perms(ctx)
    return {f: dict(E=sum(w * x[i * PARTS + k][0] for k, w in enumerate(n)), B=sum(w * x[i * PARTS + k][1] for k, w in enumerate(n))) for i, f in enumerate(FR)}

def calibration(ctx):
    """per frame and window: what happened, the shuffled-minute benchmark and the two-barrier benchmark; their differences with day-block intervals"""
    rows, B = [], []; names = ['up', 'down', 'up_first', 'down_first'] + [f'fill_{j}' for j in range(M.ND)] + [f'target_{j}' for j in range(M.ND)]
    for f, r in zip(FR, ctx.r['frames']):
        E, T, S = r['E'], r['TB'], ctx.r['shuffle'][f]['E']; n = E[:, M.N]; act = [E[:, c] for c in (M.UP, M.DN, M.UPF, M.DNF, *range(M.FI, M.FI + 3), *range(M.TG, M.TG + 3))]; shu = [S[:, c] for c in (0, 1, 2, 3, *range(5, 11))]
        for w, (a, b) in SPANS.items():
            wt = weights(ctx, f, w, r['blocks'][w])
            for i, o in enumerate(names):
                if r['left_out_order'] and i > 1: continue
                q = i >= 7; x = {}; dr = {}
                for k, y, d in (('actual', act[i], act[i - 3] if q else n), ('shuffled', shu[i], shu[i - 3] if q else n), ('two_barrier', T[:, i], act[i - 3] if q else n)):
                    y, d = y[a:b].astype(np.float32), d[a:b].astype(np.float32); x[k] = float(y.sum(dtype=float) / d.sum(dtype=float)) if d.sum() > 0 else math.nan
                    with np.errstate(invalid='ignore', divide='ignore'): dr[k] = (wt @ y) / (wt @ d)
                row = dict(arm=f'DX-MD {f}', frame=f, window=w, outcome=o, **x)
                for k, u, v in (('two_barrier_less_shuffled', 'two_barrier', 'shuffled'), ('actual_less_shuffled', 'actual', 'shuffled'), ('actual_less_two_barrier', 'actual', 'two_barrier')): z = dr[u] - dr[v]; z = z[np.isfinite(z)]; row.update({k: x[u] - x[v], k + '_low': np.quantile(z, .05) if len(z) else math.nan, k + '_high': np.quantile(z, .95) if len(z) else math.nan})
                rows.append(row)
        for i, o in enumerate(names[:2] if r['left_out_order'] else names[:4]):
            for k in range(BINS):
                m, p, h = r['bins'][i, k]
                if m > 0: B.append(dict(arm=f'DX-MD {f}', frame=f, outcome=o, two_barrier_from=k / BINS, two_barrier_to=(k + 1) / BINS, candles=int(m), two_barrier=p / m, shuffled=ctx.r['shuffle'][f]['B'][i, k] / m, actual=h / m))
    return dict(rows=rows, bins=B)


# ------------------------------------------------------------------ the text
def hm(m):
    """minutes as a reader says them"""
    if m is None or not math.isfinite(m): return 'never'
    m = int(m); return f'{m} min' if m < 120 else f'{m / 60:.1f} h' if m < 2880 else f'{m / 1440:.1f} d'

def finish(ctx, r):
    FF, K = r['frames'], r['calibration']; rows = [x for f in FF for x in f['rows']]; tm = [x for f in FF for x in f['times']]; main = {x['frame']: x for x in rows if x['window'] == 'S1i and S2' and x['stratum'] == 'all'}; TF = lib.snap('tf28'); I = r['inputs']
    clock = lambda f, w, c: next((x for x in tm if x['frame'] == f and x['window'] == w and x['clock'] == c), {}); L = [main[f] for f in FR]; v = lambda x, k: X.pct(x.get(k, math.nan)); out_ = [f for f, y in zip(FR, FF) if y['left_out_order']]; bad = [f for f, y in zip(FR, FF) if not y['validated']]
    say = ['DX-MD: how often each frame makes a move of 0.5%, which side comes first and how long it takes. It describes the past and decides nothing.', X.data_line(ctx), '']
    for f in ('1h', '4h', '1d'):
        x = main[f]; t = clock(f, 'S1i and S2', 'up 0.5%')
        if f in out_: say.append(f"{f}: +0.5% in {v(x, 'up')} of the candles, -0.5% in {v(x, 'down')}; the order is not shown (TF0.3)."); continue
        say.append(f"{f}: +0.5% in {v(x, 'up')} of the candles, -0.5% in {v(x, 'down')}. First up {v(x, 'up_first')}, first down {v(x, 'down_first')}, neither {v(x, 'neither')}. Half of the candles are up 0.5% after: {hm(t['minutes_until_50pct'])}. A buy at the open that filled reached +0.5% before the candle ended in {v(x, 'target_0')} of the cases and earned {X.num(x['net_bp_0'], '+.1f')} bp a fill (0% fee, 2 bp a side).")
    if out_: say.append(f"Left out of everything that needs the order of two events, because too many candles have their high and low in one minute (TF0.3): {', '.join(out_)}.")
    if bad: say.append(f"Proxy not validated (TF0.4), fills need 5 bp instead of 1 bp: {', '.join(bad)}.")
    txt = list(say) + ['', 'How often, S1i and S2 together, all phases. "same minute" = both levels first reached in one minute, so the order is not known:'] + X.table(L, [('frame', lambda x: x['frame'], -5), ('candles', lambda x: x['candles'], 9), ('+0.5%', lambda x: v(x, 'up'), 7), ('90% interval', lambda x: f"{v(x, 'up_low')} to {v(x, 'up_high')}", 16), ('-0.5%', lambda x: v(x, 'down'), 7), ('90% interval', lambda x: f"{v(x, 'down_low')} to {v(x, 'down_high')}", 16),
        *[(t, (lambda k: lambda x: v(x, k) if k in x else '-')(k), 11) for t, k in (('up first', 'up_first'), ('down first', 'down_first'), ('same minute', 'same_minute'), ('neither', 'neither'))]])
    txt += ['', 'How long: the time after which a quarter and half of all candles have reached the level ("never" = fewer do before the candle ends), and the share that has within an hour:'] + X.table(FR, [('frame', str, -5)] + [(t, (lambda c, k: lambda f: hm(clock(f, 'S1i and S2', c)[k]))(c, k), 9) for c, s in (('up 0.5%', '+'), ('down 0.5%', '-')) for t, k in ((s + ' 25%', 'minutes_until_25pct'), (s + ' 50%', 'minutes_until_50pct'))] + [(t, (lambda c: lambda f: X.pct(clock(f, 'S1i and S2', c).get('by_60', math.nan)) if M.FRAMES[f] >= 60 else '-')(c), 11) for t, c in (('+ within 1h', 'up 0.5%'), ('- within 1h', 'down 0.5%'))])
    txt += ['', "A resting buy decided at the candle's open, target 0.5% above its fill, sold at the candle's end otherwise. fills = of all orders; target = of the filled orders; net = the mean of a filled order in bp at 0% fee and 2 bp a side",
            '(a resting order pays the 2 bp here by convention; the half-spread is added only when the position is sold at the end):'] + X.table([x for x in L if x['frame'] not in out_], [('frame', lambda x: x['frame'], -5)] + [(t, (lambda k, g: lambda x: g(x[k]))(f'{k}_{j}', g), z) for j, b in enumerate(('open', '-0.25%', '-0.5%')) for t, k, g, z in ((b + ' fills', 'fill', X.pct, 13), ('target', 'target', X.pct, 7), ('net', 'net_bp', lambda y: X.num(y, '+.1f'), 6))])
    txt += ['', 'From the fill to the target: the time after which a quarter and half of the filled orders are at their target (Kaplan-Meier, orders whose candle ended first are censored there):'] + X.table([f for f in FR if f not in out_], [('frame', str, -5)] + [(f'{b} {p}%', (lambda c, k: lambda f: hm(clock(f, 'S1i and S2', c)[k]))(CLOCKS[5 + j], f'minutes_until_{p}pct'), 11) for j, b in enumerate(('open', '-0.25%', '-0.5%')) for p in (25, 50)])
    W2 = {(x['frame'], x['window']): x for x in rows if x['stratum'] == 'all'}
    txt += ['', 'The two windows apart:'] + X.table(FR, [('frame', str, -5)] + [(t + ' ' + w, (lambda k, w: lambda f: X.pct(W2[f, w][k]) if k in W2[f, w] else '-')(k, w), 13) for t, k in (('+0.5%', 'up'), ('-0.5%', 'down'), ('up first', 'up_first'), ('target', 'target_0')) for w in ('S1i', 'S2')])
    H = {(x['frame'], x['value']): x for x in rows if x['window'] == 'S1i and S2' and x['stratum'] == 'sigma-hat tercile'}
    txt += ['', 'By the volatility forecast of the day (a third of the days each; the limits come from the whole span, so this describes and does not forecast):'] + X.table(FR, [('frame', str, -5)] + [(f'{t} {k}', (lambda k, s: lambda f: X.pct(H[f, k][s]))(k, s), 13) for t, s in (('+0.5%', 'up'), ('-0.5%', 'down')) for k in ('low', 'middle', 'high')])
    k_ = {(x['frame'], x['outcome']): x for x in K['rows'] if x['window'] == 'S1i and S2'}; o_ = ('up', 'up_first', 'target_0')
    txt += ['', f"The benchmarks of 2.5 beside what happened: 'shuffled' = the candle's own minutes in {perms(ctx)} random orders, 'barrier' = a driftless Brownian motion with the forecast volatility. A gap between the two is an error of the barrier formula, not a structure of the market:"] + X.table(FR, [('frame', str, -5)] + [(f'{t} {w}', (lambda o, w: lambda f: X.pct(k_[f, o][w]) if (f, o) in k_ else '-')(o, w), 16) for t, o in zip(('up', 'up 1st', 'target'), o_) for w in ('actual', 'shuffled', 'two_barrier')])
    px = {(x['frame'], x['endpoint']): x for f in FF for x in f['proxy']}
    txt += ['', "The candle's own fields without its minutes (L7): the share of candles they decide, and how often the extreme that came first names the right side when both levels were reached:"] + X.table([f for f in FR if f not in out_], [('frame', str, -5), ('decide the order', lambda f: X.pct(px[f, 'first passage']['share_decided']), 16), ('right', lambda f: X.pct(px[f, 'first passage']['right_when_decided'], 2), 8), ('decide the buy at -0.5%', lambda f: X.pct(px[f, 'buy 0.5% below']['share_decided']), 23), ('right', lambda f: X.pct(px[f, 'buy 0.5% below']['right_when_decided'] if px[f, 'buy 0.5% below']['right_when_decided'] is not None else math.nan, 2), 8),
        ('first extreme is right', lambda f: X.pct(x if (x := px[f, 'first passage, the extreme that came first']['right_when_decided']) is not None else math.nan), 22)])
    txt += ['', f"Half-spread of a sale at the candle's end: measured on {I['days_measured']} days, {C.HALF_DEFAULT} bp on the others. An order is live from the candle's second minute; a minute without a trade fills nothing. Intervals: whole days in blocks, all phases of a day together.",
            'Files: DX-MD_moves.csv (all strata), DX-MD_times.csv, DX-MD_calibration.csv, DX-MD_bins.csv, DX-MD_proxy.csv, DX-MD_settings.csv, DX-MD_fills_from_2025_07.csv.']
    left = X.days_left(ctx)[A:X.AE]; ind = lambda f, a, b: float(left[a:b].sum()) * 1440 / M.FRAMES[f]
    J = dict(windows={k: [str(np.datetime64(int(C.D0 + A + d), 'D')) for d in (a, b - 1)] for k, (a, b) in SPANS.items()}, cost_bp_both_sides=COST * 1e4, permutations=perms(ctx), terciles_of_sigma_hat=I['terciles'], days_with_a_measured_half_spread=I['days_measured'], first_day_of_the_har_forecast=I['switch'],
             frames={f: dict(minutes=M.FRAMES[f], candles=y['candles'], independent_candles={w: ind(f, a, b) for w, (a, b) in SPANS.items()}, sample={w: lib.VERDICT_EN.get(s := TF.sample_verdict(ind(f, a, b)), s) for w, (a, b) in SPANS.items()}, mean_block_days=y['blocks'], trade_through_bp=y['tt_bp'], label='' if y['validated'] else 'proxy not validated', order_left_out=y['left_out_order']) for f, y in zip(FR, FF)})
    files = {'DX-MD_RESULTS.txt': '\n'.join(txt) + '\n', 'DX-MD_moves.csv': rows, 'DX-MD_times.csv': tm, 'DX-MD_calibration.csv': K['rows'], 'DX-MD_bins.csv': K['bins'], 'DX-MD_proxy.csv': [x for f in FF for x in f['proxy']], 'DX-MD_settings.csv': [x for f in FF for x in f['sens']], 'DX-MD_fills_from_2025_07.csv': [x for f in FF for x in f['held']], 'DX-MD.json': J}
    out = {f'DX-MD {f}': R.Outcome('ran', n=y['candles'], note='descriptive' + ('; order endpoints left out (TF0.3)' if y['left_out_order'] else '') + ('' if y['validated'] else '; proxy not validated')) for f, y in zip(FR, FF)}
    out[OTHER] = R.Outcome('ran', n=sum(y['candles'] for y in FF), note='descriptive: DX-MD_settings.csv')
    dev = [dict(id='D-V12-DX-MD-1', what=f"one key that the plan of 2.9 does not list: '{OTHER}' (moves of 0.3% and 0.8%, a trade-through of 5 bp, the order live one minute later)", why='other readings of the text are printed and therefore counted (G8); the family is descriptive and has no bar, so nothing else moves')]
    return R.Result({k: x for k, x in files.items() if len(x)}, out, say, gate=dict(passed=True, order_left_out=out_, proxy_not_validated=bad), deviations=dev)

WORLDS = {
    'W0': R.World(CM.full_world, gates=X.gates(), about='W0 over the real span, 200 random orders; the run that measures time, memory and disk'),
    'PW-revert': R.World(X.plant(X.REVERT, X.REVERT), gates=X.gates(), about='moves turn back: no quotes, so 2.2 bp throughout'),
    'PW-gates': R.World(X.plant(X.NONE, X.NONE), gates=X.gates(bad=('15m', '4h'), years_removed_intraday=[2023], frames_excluded_ties=['5m']), about='TF0 removed a year, excluded 5m for ties and did not validate 15m and 4h'),
    'PW-calm': R.World(X.plant(trend=10 ** 6), gates=X.gates(), about='hardly any volatility: frames without a single 0.5% move or fill'),
    'TF0-failed': R.World(None, gates=X.gates(passed=False), about='TF0 did not pass: nothing runs')}

BATCH = R.Batch('DX-MD', b=8, script=__file__, arms=ARMS, steps=[('inputs', inputs), ('frames', frames), ('shuffle', shuffle), ('calibration', calibration)], finish=finish, s3=False, needs=X.NEEDS, blocked=X.blocked, worlds=WORLDS, planned={'descriptive': 16}, about='DX-MD: the 0.5% move by frame')

if __name__ == '__main__': sys.exit(R.main(BATCH))
