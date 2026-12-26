"""research_V0.12 batch DX-EX: execution by frame on CEX.IO quotes (PREREG.md section 11, tf28.md TF-EXEC-D; a re-measure of V0.11's B5.3 and B5.4 on the same windows).
Descriptive: 5 counted runs and one more for the other settings and readings together, no alpha, no rule, no S3.

  orders     a resting buy and a resting sell at the start of every UTC hour: at the quote ('join'), 2 bp and 5 bp away from it. Each rests for one candle of 5m, 15m, 1h, 4h or 1d; the longer
             frames so have every phase of the hourly grid, pooled and each one printed
  fills      by two rules: the other side of the CEX.IO quotes comes through the price, or Bitstamp trades through it (1 bp). b_dxex_core.py says which field of a minute each step reads
  measured   the fill curve to the candle's end (Kaplan-Meier), the share filled within the candle, the minutes to the fill, the markout of a filled order at the candle's end and one candle
             later, the drift of an unfilled one, and what it costs to rest for one candle, beside B5.4's drift after core decisions
  price      the registered order is priced at the open of the hour and live one minute later, as in B5.2 and B5.3. Beside it stands an order priced from the open of its first live minute: that is
             the bot's own order, which is live within seconds of the quote that gives its price
  windows    fit (2024-09-30..2025-06-30) and held (2025-07-01..2025-12-08), never pooled. Minutes with a stale or a missing quote are out (TF0.5)
  intervals  90%, from 5,000 draws of whole days in blocks of at least 10 days and twice the longest reach of an order (the curves: 500 draws). The windows hold few blocks, so they cover less than 90%:
             the text says how much

The table is what the paper twins may adopt as measured. Files hold statistics only: no price, no order, no minute.

  python3 -B b_dxex.py                         the real run (needs out/run_ok_DX-EX.json and complete TF0, HV and CM)
  python3 -B b_dxex.py --dry W0 --to DIR       the real length"""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np
import lib
import b_dx_core as X, b_dxmd_core as M, b_dxex_core as Q
import v12_worlds as VW

CM = X.CM; FR = list(Q.FRAMES); KM_DRAWS = 500; POINTS = (1, 2, 5, 10, 15, 30, 60, 120, 240, 480, 720, 1440); SPAN = ('2024-09-30', '2025-12-08'); OTHER = 'DX-EX other settings'
SEEN = dict(retest_of='B5.3', seen=True)
ARMS = [R.Arm(f'DX-EX {f}', 'F-EXEC', f'DX-EX {f}: fills, markouts and the cost of an order that rests on CEX.IO for one candle', '11', dict(entry='DX-EX', frame=f, minutes=L, orders=list(Q.ORDERS), sides=list(Q.SIDES), rules=list(Q.RULES), placement='every UTC hour', windows=['fit', 'held']), SPAN,
              note='also a re-test of B5.4; new: rest by frame, markouts at the candle end, cost of resting', **SEEN) for f, L in Q.FRAMES.items()] + [
        R.Arm(OTHER, 'F-EXEC', 'DX-EX other settings: one minute later, 5 bp and no trade-through, stale minutes in, other forms of the cost, the scatter between policies', '11', dict(entry='DX-EX', frames=FR, settings=['price from the first live minute', 'live one minute later', 'trade-through 5 bp', 'trade-through 0', 'stale minutes kept', 'cost forms', 'policy scatter'], windows=['fit', 'held']), SPAN, kind='variant', note='reading; not in the plan of 2.9 (D-V12-DX-EX-1)', **SEEN)]
SETTINGS = {'registered': {}, 'price from the open of the first live minute': dict(at=1), 'live one minute later': dict(live=2), 'Bitstamp trade-through 5 bp': dict(tt=5e-4), "Bitstamp beyond the price by any amount (B5.3's rule)": dict(tt=0.), 'stale minutes kept': dict(stale=True)}

# what V0.11 published for the same orders (out/B5/RESULTS_B5.md), both sides together: orders, share filled within 240 minutes by Bitstamp and by quotes, median minutes of the filled ones
B53 = {('fit', 'join'): (13134, .9566, .9549, 1, 1), ('fit', '2 bp'): (13134, .9378, .9350, 2, 2), ('fit', '5 bp'): (13134, .9074, .9041, 4, 4), ('held', 'join'): (7720, .9461, .8908, 1, 5), ('held', '2 bp'): (7720, .9237, .8683, 2, 8), ('held', '5 bp'): (7720, .8889, .8229, 5, 15)}
B54 = {'5m': (.98, -3.08, 4.72), '15m': (3.55, -3.74, 10.63), '1h': (2.55, -7.81, 13.24), '4h': (27.25, 2.42, 53.00), '1d': (90.48, 18.13, 165.68)}      # drift in bp after V7ns target changes at the frame's length, 95% interval


# ------------------------------------------------------------------ inputs
_KEEP = {}
def data(ctx):
    """the minutes and the placements, kept for the next step of the same process: nothing of them enters a checkpoint"""
    k = (ctx.dry, ctx.folder)
    if _KEEP.get('k') != k:
        D = Q.load(ctx.gates['TF0'].get('stale_minutes_excluded_from', TF0_STALE)); left = X.days_left(ctx)[Q.DAY0 - X.C.D0:Q.DAY1 - X.C.D0]; _KEEP.clear(); _KEEP.update(k=k, D=D, left=left, t0=Q.placements(D, left))
    return _KEEP['D'], _KEEP['t0'], _KEEP['left']
TF0_STALE = 15
PRICES = {'hour': 'open of the hour, live one minute later (registered)', 'live': 'open of the first live minute'}      # in the order of the argument `at`, 0 and 1

def placed(ctx, tt, live=1, stale=False, at=0):
    """the orders of every hour with their fill minutes, once per setting"""
    D, t0, left = data(ctx); k = ('orders', tt, live, stale, at)
    if stale: D = dict(D, on=D['has']); t0 = Q.placements(D, left)
    t0 = alive(D, t0, at)
    if k not in _KEEP: _KEEP[k] = Q.orders(D, t0, live, tt, at=at)
    return (D, t0, *_KEEP[k])

def alive(D, t0, at):
    """the hours whose order can be priced: the quote of the minute that gives the price is fresh (placements() has seen to it for at = 0)"""
    t = t0[t0 + at < len(D['on'])]; return t[D['on'][t + at]]

def counts(ctx):
    """how many minutes and orders the rules leave out, per window; per frame and price: the orders left out for a missing minute, and those that count in the fill rate but have no mark at the candle's end, or none one
    candle later (stale quote)"""
    D, t0, left = data(ctx); out = {}; hit, gap = Q.passed(D, t0, Q.orders(D, t0, last=0)[0])
    for w, (a, b) in Q.WINDOWS.items():
        s = slice(a * 1440, b * 1440); h = np.arange(a * 1440, b * 1440, 60); has = D['has'][s]; o = dict(days=b - a, minutes=len(has), without_a_quote=int((~has).sum()), stale=int((has & ~D['on'][s]).sum()), bitstamp_without_a_trade=int((~D['tr'][s]).sum()), hours=len(h), hours_with_an_order=int(np.isin(h, t0).sum()), hours_with_an_order_live=int(np.isin(h, alive(D, t0, 1)).sum()))
        for f, LM in Q.FRAMES.items(): o[f] = {p: lost(D, alive(D, t0, at), LM, list(Q.WINDOWS).index(w)) for at, p in enumerate(PRICES)}
        u = (t0 >= a * 1440) & (t0 < b * 1440); o['passed_when_live'] = {k: dict(share=float(hit[:, j][:, u].mean()) if u.any() else None, by_bp=float(gap[:, j][:, u][hit[:, j][:, u]].mean()) if hit[:, j][:, u].any() else None) for j, k in enumerate(Q.ORDERS)}
        out[w] = o
    return out

def lost(D, t0, LM, i):
    m = Q.member(D, t0, LM) == i; n = int((Q.inside(t0, LM) == i).sum()); t = t0[m]; k = len(t); e1, e2 = (int((~D['on'][t + j * LM - 1]).sum()) for j in (1, 2)); q = lambda x, y: x / y if y else None
    return dict(hours_with_an_order=n, left_out_for_a_missing_minute=n - k, without_a_mark=e1, without_a_mark_one_candle_later=e2, share_left_out=q(n - k, n), share_without_a_mark=q(e1, k), share_without_a_mark_one_candle_later=q(e2, k))


# ------------------------------------------------------------------ one frame
def strata(f, t0):
    """[(name, value)] and per order the numbers: both sides, each side, and the phases of the hourly grid (frames longer than an hour)"""
    n = max(Q.FRAMES[f] // 60, 1); z = np.zeros(len(t0), np.int64); names = [('all', 'both sides'), ('side', 'buy'), ('side', 'sell')]; G = [(None, z), (0, z + 1), (1, z + 2)]
    if n > 1: names += [('phase, hours after the frame\'s own grid', str(h)) for h in range(n)]; G.append((None, 3 + t0 // 60 % n))
    return names, G

def with_ratio(S):
    """the statistics and, for the Bitstamp rule, its fill rate over that of the quotes. S: group, offset, rule, ..., column"""
    s = Q.stats(S)
    with np.errstate(invalid='ignore', divide='ignore'): r = s[:, :, 1:2, ..., 0] / s[:, :, 0:1, ..., 0]
    return np.concatenate([s, np.concatenate([np.full_like(r, np.nan), r], 2)[..., None]], -1)
NAMES = Q.STATS + ('fill_rate_over_that_of_the_quotes',)

def block_of(E, a, b, LM):
    """2.7 F3: the longest Politis-White length over the daily fill rates and shortfalls that the tables show, never below 10 days and twice the reach of an order (its candle and the next one)"""
    S = Q.stats(E[0][:, :, a:b]); return max(X.block_days(S[j, r, :, c], 2 * LM) for j in range(len(Q.OFFS)) for r in range(2) for c in (0, 7) if np.isfinite(S[j, r, :, c]).any()) if np.isfinite(S[..., 0]).any() else 10.

def frame(ctx, f, at=0):
    """one frame. at = 1: the order is priced from the open of its first live minute, and its minutes count from there"""
    LM = Q.FRAMES[f]; valid, tt = CM.proxy(ctx, f); D, t0, P, k = placed(ctx, tt, at=at); w = Q.member(D, t0, LM); x = Q.results(D, t0, LM, P, k); names, G = strata(f, t0); day = t0 // 1440; ratio = ctx.gates['TF0'].get('fill_ratio_held_out', {}).get('ratio')
    E = Q.day_sums(x, day, w >= 0, G, len(names), Q.DAYS); base = dict(arm=OTHER if at else f'DX-EX {f}', frame=f, price=list(PRICES)[at]); rows, curves, blocks = [], [], {}
    for i, (nm, (a, b)) in enumerate(Q.WINDOWS.items()):
        blocks[nm] = bl = block_of(E, a, b, LM); wt = X.draws(b - a, bl, [ctx.seed(X.ROW['DX-EX'], X.wtype(ctx)), FR.index(f), i]); e = E[:, :, :, a:b]; est = with_ratio(e.sum(3)); u = w == i
        dr = with_ratio(np.einsum('bd,gordc->gorbc', wt, e.astype(np.float32), optimize=True).astype(float)); dr = np.where(np.isfinite(dr), dr, np.nan)
        for g, (s, v) in enumerate(names):
            for j, o in enumerate(Q.ORDERS):
                for r, rule in enumerate(Q.RULES):
                    T = e[g, j, r].sum(0); row = dict(base, window=nm, rule=rule, order=o, stratum=s, value=v, orders=int(T[0]), filled=int(T[1]), with_a_mark=int(T[2]))
                    for c, stat in enumerate(NAMES): row.update({stat: est[g, j, r, c], stat + '_low': qt(dr[g, j, r, :, c], .05), stat + '_high': qt(dr[g, j, r, :, c], .95)})
                    if g < 3: q = np.concatenate([k[z][j][u, r] for z in ((0, 1) if g == 0 else (g - 1,))]); q = q[(q > 0) & (q < LM)] + 1 - at; row['median_minutes_of_the_filled'] = float(np.median(q)) if len(q) else None
                    if rule == 'bitstamp' and nm == 'held' and ratio: row['fill_rate_divided_by_the_ratio'] = est[g, j, r, 0] / ratio
                    rows.append(row)
        for g, (s, v) in enumerate(names[:3]):
            for j, o in enumerate(Q.ORDERS):
                for r, rule in enumerate(Q.RULES):
                    q = np.concatenate([k[z][j][u, r] for z in ((0, 1) if g == 0 else (g - 1,))]); d = np.concatenate([day[u]] * (2 if g == 0 else 1)); hit = (q > 0) & (q < LM); c = dict(base, window=nm, rule=rule, order=o, side=v, orders=len(q)); curves.append(c)
                    if not len(q): continue
                    cu, de = M.km(np.where(hit, q + 1 - at, LM - at), hit, d, a, b, LM - at, wt[:KM_DRAWS])
                    for p in (.25, .5, .75): c[f'minutes_until_{int(100 * p)}pct'] = int(M.when(cu, p)) or None
                    z = M.when(de, .5); z = np.quantile(np.where(z > 0, z, np.inf), (.05, .95), method='nearest'); c.update(median_low=z[0], median_high=z[1])                    # draws in which the half never fills count as never
                    for p in POINTS:
                        i_ = min(p, LM - at) - 1                                                          # the last point is the candle's end
                        if p <= LM: c.update({f'by_{p}': round(float(cu[i_]), 6), f'by_{p}_low': round(float(np.quantile(de[:, i_], .05)), 6), f'by_{p}_high': round(float(np.quantile(de[:, i_], .95)), 6)})
    return dict(rows=rows, curves=curves, blocks=blocks, validated=valid, tt_bp=tt * 1e4, orders=int((w >= 0).sum()) * 2 * len(Q.OFFS))

def qt(x, p): x = x[np.isfinite(x)]; return float(np.quantile(x, p)) if len(x) else math.nan
def frames(ctx): return dict(counts=counts(ctx), frames=[frame(ctx, f) for f in FR], live=[frame(ctx, f, 1) for f in FR])


# ------------------------------------------------------------------ other settings, V0.11's own numbers, the scatter
def settings(ctx):
    rows = []
    for name, a in SETTINGS.items():
        for f in FR:
            LM = Q.FRAMES[f]; tt = CM.proxy(ctx, f)[1]
            if 'tt' in a and a['tt'] == tt: continue
            D, t0, P, k = placed(ctx, **dict(dict(tt=tt), **a)); w = Q.member(D, t0, LM); x = Q.results(D, t0, LM, P, k); E = Q.day_sums(x, t0 // 1440, w >= 0, [(None, np.zeros(len(t0), np.int64))], 1, Q.DAYS)
            for nm, (i, j) in Q.WINDOWS.items():
                S = Q.stats(E[0][:, :, i:j].sum(2))
                for o in range(len(Q.ORDERS)):
                    for r in range(2):
                        if 'tt' in a and r == 0: continue                                                   # the quotes know no trade-through
                        rows.append(dict(arm=f'DX-EX {f}' if not a else OTHER, setting=name, frame=f, window=nm, rule=Q.RULES[r], order=Q.ORDERS[o], orders=int(E[0][o, r, i:j, 0].sum()), **{c: float(v) for c, v in zip(Q.STATS, S[o, r])}))
    return rows

def again(ctx):
    """V0.11's B5.3 made again with its own construction (240 whole minutes, stale ones in, Bitstamp beyond the price by any amount, no look at the day's place in TF0): the same orders have to give the same
    shares. A difference says that quotes, prices or minutes are not read as they were then"""
    D = data(ctx)[0]; has = D['has']; q = np.flatnonzero(has); rows = []
    if not len(q): return rows
    c = np.r_[0, np.cumsum(has)]; t = np.arange(q[0], q[-1] - 240); t = t[(t % 60 == 0) & has[t]]; t = t[c[t + 241] - c[t + 1] == 240]; P, k = Q.orders(dict(D, on=has, tr=D['tr11']), t, 1, 0., 240)
    for nm, (a, b) in Q.WINDOWS.items():
        u = (t >= a * 1440) & (t + 240 < b * 1440)
        for j, o in enumerate(Q.ORDERS):
            z = k[:, j][:, u].reshape(-1, 2); n, fa, fb, ma, mb = B53[nm, o]; md = lambda y: float(np.median(y[y > 0])) if (y > 0).any() else None
            rows.append(dict(arm=OTHER, window=nm, order=o, orders=len(z), orders_V011=n, bitstamp=float((z[:, 1] > 0).mean()) if len(z) else None, bitstamp_V011=fa, quotes=float((z[:, 0] > 0).mean()) if len(z) else None, quotes_V011=fb, median_minutes_bitstamp=md(z[:, 1]), median_minutes_bitstamp_V011=ma, median_minutes_quotes=md(z[:, 0]), median_minutes_quotes_V011=mb))
            y = rows[-1]; y['same'] = bool(len(z) == n and abs(y['bitstamp'] - fa) < 6e-5 and abs(y['quotes'] - fb) < 6e-5 and y['median_minutes_bitstamp'] == ma and y['median_minutes_quotes'] == mb)
    return rows

def policies(ctx): return pairs(ctx, 0) + pairs(ctx, 1)
def pairs(ctx, at):
    """every pair of the 16 policies of this batch (three orders for each of five lengths, and a trade at once), per side, rule and window: how much the difference of their shortfalls on the same decisions
    moves from day to day. Both of a pair are read on the hours in which both exist. at = 1: the orders are priced from the open of their first live minute, as a twin's are"""
    S, W = {}, {}; F0 = [(f, o) for f in FR for o in Q.ORDERS]
    for f in FR:
        LM = Q.FRAMES[f]; D, t0, P, k = placed(ctx, CM.proxy(ctx, f)[1], at=at); day = t0 // 1440; x = Q.results(D, t0, LM, P, k); W[f] = Q.member(D, t0, LM)
        for j, o in enumerate(Q.ORDERS): S[f, o] = np.where(x['m1'][None, :, None], x['sf'][:, j], np.nan)                    # side, order, rule
        S['at once'] = np.where(x['once_ok'], x['once'], np.nan)[..., None].repeat(2, -1)
    rows = []; lab = lambda p: 'at once' if p == 'at once' else f'{p[1]} for {p[0]}'; P = F0 + ['at once']
    for i, a in enumerate(P):
        for b in P[i + 1:]:
            for wi, nm in enumerate(Q.WINDOWS):
                u = W[a[0]] == wi
                if b != 'at once': u = u & (W[b[0]] == wi)
                for s, side in enumerate(Q.SIDES):
                    for r, rule in enumerate(Q.RULES): rows.append(dict(arm=OTHER, price=list(PRICES)[at], policy=lab(a), against=lab(b), window=nm, side=side, rule=rule, **Q.scatter(S[a][s][u, r], S[b][s][u, r], day[u])))
    return rows


# ------------------------------------------------------------------ the text
ROUNDING = "  Buys 2 or 5 bp away only: the price can lie one rounding error above its step of 0.1 USD, and an ask exactly at that step then counts as through it. V0.11 has it too and it was kept, so that B5.3 can be made again; on two synthetic worlds it made up to 0.07 percentage points of the fills of a cell and up to 0.14 of its buys."
# daily shares of 48 orders whose level follows the day's volatility, 161 and 274 days, through X.block_days and X.draws; synthetic series only, before any real run
FEW_BLOCKS = 'The intervals are too narrow, because the windows hold few independent blocks of days: in simulations with windows this short these intervals covered 77% to 88%, not 90% (daily shares of filled orders; a second set gave 75% to 88%); the more one day is like the day before, the less.'
def ci(x, k, d=1): return 'undefined' if math.isnan(x[k]) else f"{X.num(x[k], f'+.{d}f')} ({X.num(x[k + '_low'], f'+.{d}f')} to {X.num(x[k + '_high'], f'+.{d}f')})"
def pc(x, k): return 'undefined' if math.isnan(x[k]) else f"{X.pct(x[k])} ({X.pct(x[k + '_low'])} to {X.pct(x[k + '_high'])})"
def mins(m): return 'never' if m is None or not math.isfinite(m) else f'{int(m)} min' if m < 120 else f'{m / 60:.1f} h'

def med(x): return '-' if x['median_minutes_of_the_filled'] is None else mins(x['median_minutes_of_the_filled'])
def half(m): return 'fewer than half of them in time' if m is None else f'half of all orders within {mins(m)}'
def after(x):
    a = [] if math.isnan(x['markout_close_bp']) else [f"a filled one was worth {X.num(x['markout_close_bp'], '+.1f')} bp at the candle's end"]
    if math.isfinite(x['drift_unfilled_bp']): a.append(f"an unfilled one had missed {X.num(x['drift_unfilled_bp'], '+.1f')} bp")
    t = ', '.join(a); return t[:1].upper() + t[1:] + '. ' if t else ''

def finish(ctx, r):
    FF = r['frames']['frames']; CN = r['frames']['counts']; rows = [x for f in FF + r['frames']['live'] for x in f['rows']]; cur = [x for f in FF + r['frames']['live'] for x in f['curves']]; sc = r['policies']; ag = r['again']; se = r['settings']; g = ctx.gates['TF0'].get('fill_ratio_held_out', {}).get('ratio')
    A = {(x['frame'], x['window'], x['rule'], x['order'], x['value'], x['price']): x for x in rows}; K = {(x['frame'], x['window'], x['rule'], x['order'], x['side'], x['price']): x for x in cur}; bad = [f for f, y in zip(FR, FF) if not y['validated']]; both = 'both sides'; cells = [(f, o, p) for f in FR for o in Q.ORDERS for p in PRICES]
    ok = sum(x['same'] for x in ag); same = bool(ag) and ok == len(ag); check = f"V0.11's B5.3 made again from the same minutes: {ok} of {len(ag)} cells equal the published numbers" + ('.' if same else ". THIS TABLE IS NOT TO BE ADOPTED until the others are explained (they stand in the table of B5.3 below).")
    bp = lambda v: X.num(v if v is None else round(v, 1) + 0., '+.1f')                              # a rounded zero has no minus sign
    say = ['DX-EX: how orders that rest in the CEX.IO book fill, by the length of the candle they rest for. It measures an execution table and decides nothing.',
           'CEX.IO best bid and ask and Bitstamp trades by minute, 2024-09-30..2025-12-08, in two windows that are never pooled: fit (to 2025-06-30) and held (from 2025-07-01). S3 (from 2025-12-09) was not read' + (f"; years left out by TF0: {ctx.gates['TF0']['years_removed_intraday']}" if ctx.gates['TF0'].get('years_removed_intraday') else '') + '.'] + ([] if same else [check]) + ['']
    for nm in Q.WINDOWS:
        for f in ('1h', '4h', '1d'):
            x, y, v = A[f, nm, 'quotes', 'join', both, 'hour'], A[f, nm, 'bitstamp', 'join', both, 'hour'], A[f, nm, 'quotes', 'join', both, 'live']; c = K[f, nm, 'quotes', 'join', both, 'hour']
            if not x['orders']: say.append(f'{nm}, {f}: no order.'); continue
            say.append(f"{nm}, {f}, orders at the quote: filled before the candle ended in {X.pct(x['fill_rate'])} of the cases by the quotes and in {X.pct(y['fill_rate'])} by Bitstamp's trades; {half(c['minutes_until_50pct'])}. {after(x)}Shortfall against the mid at the decision {bp(x['shortfall_bp'])} bp; priced when it goes live (the bot's own order) {X.pct(v['fill_rate'])} filled, {bp(v['shortfall_bp'])} bp; a trade at once {bp(x['at_once_bp'])} bp.")
    def pw(w): q = CN[w]['passed_when_live']['join']; return f'no order in {w}' if q['share'] is None else f"{X.pct(q['share'])} of the orders in {w}, by {X.num(q['by_bp'] if q['by_bp'] is None else round(q['by_bp'], 1) + 0., '.1f')} bp on average" if q['share'] else f'none of the orders in {w}'
    say.append(f"Two prices stand side by side. 'hour' is the registered one: priced at the open of the hour and live one minute later (L12), as in B5.2 and B5.3, which this batch measures again. By then the market may have gone through the price of an order at the quote ({pw('fit')}; {pw('held')}); such an order is filled at its own price, which can make resting look worse than it is for an order that is live within seconds.")
    say.append("'live' is priced from the open of its first live minute. A twin copies this one, because the bot's own order is live within seconds of the quote that gives its price.")
    if same: say.append(check)
    if bad: say.append(f"Proxy not validated (TF0.4), Bitstamp's trades have to go 5 bp instead of 1 bp through the price: {', '.join(bad)}.")
    txt = list(say) + ['', 'Signs: a markout is good for the order when positive; a drift, a cost and a shortfall are bad when positive. All in bp, before any fee; intervals 90%, from whole days in blocks.', FEW_BLOCKS, 'Orders are placed at every UTC hour, both sides together here; an order of 4h or 1d so covers every phase of the hourly grid (each phase, and each side: DX-EX_table.csv).']
    head = [('frame', lambda x: x['frame'], -5), ('order', lambda x: x['order'], -5), ('price', lambda x: x['price'], -5)]
    for nm in Q.WINDOWS:
        T = [A[f, nm, 'quotes', o, both, p] for f, o, p in cells]
        if not any(x['orders'] for x in T): txt += ['', f'WINDOW {nm.upper()}: no order.']; continue
        B = lambda x: A[x['frame'], nm, 'bitstamp', x['order'], both, x['price']]; k = lambda x: K[x['frame'], nm, 'quotes', x['order'], both, x['price']]
        q_ = lambda k: ', '.join(f"{f} " + ' and '.join(X.pct(CN[nm][f][p][k], 2) for p in PRICES) for f in FR)
        out_ = f"  Orders 'hour' and 'live'. Left out because a minute of the candle has no quote: {q_('share_left_out')}. In the fill rate but without a mark at the candle's end (stale quote), so not in the numbers in bp: {q_('share_without_a_mark')}; without a mark one candle later, so not in that column: {q_('share_without_a_mark_one_candle_later')}."
        txt += ['', f'WINDOW {nm.upper()}. How many fill before the candle ends, by quotes and by Bitstamp trades, and after how many minutes, counted from the minute that gives the price ("half of all" = never when fewer fill).',
                "'passed' = the market was through the price before the order was live; 'if refused' = the share filled (quotes) when a passed order counts as refused, as a post-only order would be:"] + X.table(T, head + [('orders', lambda x: x['orders'], 7), ('passed', lambda x: X.pct(x['passed_before_live']), 7), ('filled, quotes', lambda x: pc(x, 'fill_rate'), 24), ('if refused', lambda x: X.pct(x['fill_rate_if_passed_are_refused']), 10), ('filled, Bitstamp', lambda x: pc(B(x), 'fill_rate'), 24), ('ratio', lambda x: X.num(B(x)['fill_rate_over_that_of_the_quotes']), 6),
            ('half of all', lambda x: mins(k(x).get('minutes_until_50pct')), 11), ('median of the filled', lambda x: med(x), 20), ('same, Bitstamp', lambda x: med(B(x)), 14)]) + [out_, ROUNDING]
        txt += ['', f"Window {nm}, fills by quotes. What happens afterwards: the markout of a filled order at the candle's end and one candle later, and how far the price had gone from an unfilled one at the candle's end.",
                "  A markout starts from the order's own price. The drift starts from the mid at the open of the hour, for both prices: for 'live' it so holds one minute of market movement from before the order exists:"] + X.table(T, head + [('markout at the end', lambda x: ci(x, 'markout_close_bp'), 24), ('one candle later', lambda x: ci(x, 'markout_one_candle_later_bp'), 24), ('drift, unfilled', lambda x: ci(x, 'drift_unfilled_bp'), 26)]) + [out_]
        txt += ['', f"Window {nm}, fills by quotes. What it costs to rest for one candle, in three forms, and what a trade at once costs.",
                "  'as written' = P(no fill) x drift - markout of the filled: the registered reading (tf28.md). It is no mean per order: the markout of the filled stands at full weight, whatever share fills. The drift in it starts from the mid at the open of the hour for 'live' too.",
                "  'shortfall' = price against the mid at the decision (the open of the hour, for both prices and for a trade at once), what did not fill trades at the quote at the candle's end. This is the form that the paper twins may adopt: it alone has one value per order and one reference for every policy.",
                "              For the row 'live', and for a trade at once, both of which take their price a minute after that mid, it holds one minute of market movement. In rows of both sides that minute cancels between the buy and the sell of an hour; on one side alone it adds noise.",
                "  'per order' = the first form with the markout times P(fill). 'at once' = the quote of the next minute. 'B5.4' = V0.11's drift in the trade's direction after core decisions, 95% interval:"] + X.table(T, head + [('as written', lambda x: ci(x, 'cost_as_written_bp'), 24), ('per order', lambda x: ci(x, 'cost_weighted_bp'), 24), ('shortfall', lambda x: ci(x, 'shortfall_bp', 2), 25), ('at once', lambda x: X.num(x['at_once_bp'], '+.2f'), 8), ('B5.4', lambda x: '{:+.1f} ({:+.1f} to {:+.1f})'.format(*B54[x['frame']]) if x['order'] == 'join' and x['price'] == 'hour' else '', 26)]) + [out_]
    txt += ['', "B5.4's line is the drift after the bot's own core decisions, which had a direction; the orders here are placed every hour on both sides, so their mean drift says nothing about a decision.",
            'The fill curve (Kaplan-Meier) of orders that rest for a day, by quotes: the share filled within ... minutes. A shorter candle cuts the same curve at its own end. This is the table for the paper twins; both rules, sides and the intervals are in DX-EX_curve.csv. The orders are those of the rows 1d above, with the same ones left out:'] + X.table([K['1d', nm, 'quotes', o, both, p] for nm in Q.WINDOWS for o in Q.ORDERS for p in PRICES if K['1d', nm, 'quotes', o, both, p]['orders']], [('window', lambda x: x['window'], -6), ('order', lambda x: x['order'], -5), ('price', lambda x: x['price'], -5)] + [(str(p), (lambda p: lambda x: X.pct(x.get(f'by_{p}', math.nan)))(p), 7) for p in POINTS])
    txt += ['', "Buys and sells apart, orders at the quote, fills by quotes (the orders of the tables above, with the same ones left out):"] + X.table([(f, nm, p) for nm in Q.WINDOWS for f in FR for p in PRICES if A[f, nm, 'quotes', 'join', both, p]['orders']], [('window', lambda x: x[1], -6), ('frame', lambda x: x[0], -5), ('price', lambda x: x[2], -5)] + [(f'{t}, {s}', (lambda k, s, h: lambda x: h(A[x[0], x[1], 'quotes', 'join', s, x[2]][k]))(k, s, h), 16) for t, k, h in (('filled', 'fill_rate', X.pct), ('markout', 'markout_close_bp', lambda v: X.num(v, '+.1f')), ('shortfall', 'shortfall_bp', lambda v: X.num(v, '+.2f'))) for s in Q.SIDES])
    txt += ['', "The same construction as V0.11's B5.3 (4 hours, stale minutes in, Bitstamp beyond the price by any amount; its minutes count one less than the ones above), beside what was published then:"] + X.table(ag, [('window', lambda x: x['window'], -6), ('order', lambda x: x['order'], -5), ('orders', lambda x: x['orders'], 7), ('published', lambda x: x['orders_V011'], 9), ('Bitstamp', lambda x: X.num(x['bitstamp'], '.4f'), 9), ('published', lambda x: X.num(x['bitstamp_V011'], '.4f'), 9), ('quotes', lambda x: X.num(x['quotes'], '.4f'), 9), ('published', lambda x: X.num(x['quotes_V011'], '.4f'), 9), ('same', lambda x: X.yes(x['same']), 5)])
    J = {(x['setting'], x['frame'], x['window'], x['rule'], x['order']): x for x in se}; val = lambda s, f, nm, rl, k, h: h(J[s, f, nm, rl, 'join'][k]) if (s, f, nm, rl, 'join') in J else '-'
    txt += ['', 'Other settings, orders at the quote (all orders and frames: DX-EX_settings.csv):'] + X.table([(s, nm, rl) for s in SETTINGS for nm in Q.WINDOWS for rl in Q.RULES if any((s, f, nm, rl, 'join') in J and J[s, f, nm, rl, 'join']['orders'] for f in FR)], [('setting', lambda x: x[0], -54), ('window', lambda x: x[1], -6), ('fills by', lambda x: x[2], -8)] + [(f'filled {f}', (lambda f: lambda x: val(*x[:1], f, *x[1:], 'fill_rate', X.pct))(f), 10) for f in FR] + [(f'shortfall {f}', (lambda f: lambda x: val(*x[:1], f, *x[1:], 'shortfall_bp', lambda v: X.num(v, '+.2f')))(f), 13) for f in ('1h', '4h', '1d')])
    LV = {tuple(x[c] for c in ('window', 'side', 'policy', 'against')): x for x in sc if x['rule'] == 'quotes' and x['price'] == 'live'}; lv = lambda x: LV[tuple(x[c] for c in ('window', 'side', 'policy', 'against'))]
    near = [x for x in sc if x['rule'] == 'quotes' and x['price'] == 'hour' and x['days'] and (x['against'] == 'at once' or x['policy'].split(' for ')[1] == x['against'].split(' for ')[-1])]
    txt += ['', 'FOR THE PLAN OF THE NEXT PROGRAMME, DECIDES NOTHING. The difference of the shortfalls of two policies on the same decisions, in bp: the standard deviation of its UTC-day means and their correlation from one day to the next. Fills by quotes; policies of the same candle and',
            f"each against a trade at once. The last three columns are for orders priced from the open of their first live minute, as a twin's are. All {len(sc)} rows (120 pairs of 16 policies, both sides, rules, windows and prices): DX-EX_policy_scatter.csv:"] + X.table(near, [('window', lambda x: x['window'], -6), ('side', lambda x: x['side'], -4), ('policy', lambda x: x['policy'], -12), ('against', lambda x: x['against'], -12), ('days', lambda x: x['days'], 5), ('mean', lambda x: X.num(x['mean_of_days_bp'], '+.2f'), 8), ('SD of the days', lambda x: X.num(x['sd_of_days_bp'], '.2f'), 14), ('lag 1', lambda x: X.num(x['lag1'], '+.2f'), 7),
            ('mean, live', lambda x: X.num(lv(x)['mean_of_days_bp'], '+.2f'), 11), ('SD, live', lambda x: X.num(lv(x)['sd_of_days_bp'], '.2f'), 9), ('lag 1, live', lambda x: X.num(lv(x)['lag1'], '+.2f'), 11)])
    s = lambda w: f"{w}: {CN[w]['stale']} of {CN[w]['minutes']} minutes with a stale quote, {CN[w]['without_a_quote']} without a quote, {CN[w]['hours'] - CN[w]['hours_with_an_order']} of {CN[w]['hours']} hours without an order ({CN[w]['hours'] - CN[w]['hours_with_an_order_live']} without an order 'live')"
    txt += ['', "Which field of a minute each step reads, and why nothing looks ahead. 'hour': the price is the open of bid or ask at the hour, the order is live from the next minute on, so a fill needs a later minute than the price (L12).",
            "'live': the price is the open of that next minute, and the fill may come in that same minute. Nothing looks ahead here either, because a minute's open comes before its high and its low; but the minute of latency that L12 asks for is not there: it is the bot's own order, live within seconds of its quote.",
            "For both: a mark is the close of the last minute. Whether a quote is stale (no change for 15 minutes or more) is known when its minute ends. The two minutes that an order 'hour' needs are over before it is live; an order 'live' is left out when its own first minute turns out stale, which nobody knows at that minute's open.",
            'How many: ' + '; '.join(s(w) for w in Q.WINDOWS) + '.',
            "Fills by quotes are the careful rule: the other side has to come through the price, so a place in the queue is not needed; a trade at the price that leaves the quote where it is does not count. The program charges 2 bp a side, and the 0.25% fee where it applies, on every fill alike, resting or not (2.6); neither is added here.",
            'The two fill rules differ for three reasons at least: Bitstamp has to trade beyond the price and not only quote it, the two venues trade at slightly different prices (the order is priced from CEX.IO), and a minute without a Bitstamp trade fills nothing.',
            (f"Bitstamp's rule in the held window: B5.3's ratio is Bitstamp's fill rate over that of the quotes ({g:.3f}), so a Bitstamp rate is divided by it (column fill_rate_divided_by_the_ratio); the ratio measured here stands in the first table." if g else ''),
            'Files: DX-EX_table.csv (every frame, order, rule, side and phase), DX-EX_curve.csv, DX-EX_settings.csv, DX-EX_B5_3_again.csv, DX-EX_policy_scatter.csv, DX-EX.json.']
    JS = dict(windows={k: [str(np.datetime64(Q.DAY0 + d, 'D')) for d in (a, b - 1)] for k, (a, b) in Q.WINDOWS.items()}, left_out=CN, placement='every UTC hour', price_step_usd=Q.TICK, price=PRICES, a_twin_copies=dict(price='live', cost='shortfall_bp'), registered_reading=dict(price='hour', cost='cost_as_written_bp'), may_be_adopted=same, fields=dict(price="open of bid and ask at the hour ('live': of the next minute)", live_from="the next minute ('live': the same minute that gives the price)", drift_and_shortfall_from="mid of the opens at the hour ('live' and a trade at once: so with one minute of market movement from before the price)", markout_from='the price of the order', quotes='ask low below a buy, bid high above a sell', bitstamp='low at or below a buy less the trade-through, high mirrored, minutes with a trade', mark="mid of the closes of the candle's last minute", end="ask close for a buy, bid close for a sell"),
              frames={f: dict(minutes=Q.FRAMES[f], mean_block_days=y['blocks'], trade_through_bp=y['tt_bp'], label='' if y['validated'] else 'proxy not validated') for f, y in zip(FR, FF)})
    files = {'DX-EX_RESULTS.txt': '\n'.join(x for x in txt if x is not None) + '\n', 'DX-EX_table.csv': rows, 'DX-EX_curve.csv': cur, 'DX-EX_settings.csv': se, 'DX-EX_B5_3_again.csv': ag, 'DX-EX_policy_scatter.csv': sc, 'DX-EX.json': JS}
    out = {f'DX-EX {f}': R.Outcome('ran', n=y['orders'], note='descriptive' + ('' if y['validated'] else '; proxy not validated')) for f, y in zip(FR, FF)}; out[OTHER] = R.Outcome('ran', n=len(se) + len(sc), note='descriptive: DX-EX_settings.csv, DX-EX_policy_scatter.csv')
    dev = [dict(id='D-V12-DX-EX-1', what=f"one key in F-EXEC that the plan of 2.9 does not list: '{OTHER}' (the price from the first live minute, one more minute of latency, a Bitstamp trade-through of 5 bp and of any amount, stale minutes kept, three other forms of the cost, V0.11's B5.3 made again)", why='other readings are printed and therefore counted (G8). The bars of L2 are fixed in power.csv and do not move; the N that is printed for TWF grows by one'),
           dict(id='D-V12-DX-EX-2', what="the expected cost of resting is printed in three forms: as tf28.md writes it (the registered reading), with the markout weighted by P(fill), and as a shortfall against the mid at the decision, beside a trade at once. The paper twins may adopt the shortfall", why="section 11 names the cost without a formula; the draft's formula is no mean per order. Fixed by the owner's session on 2026-12-25 at 04:52 UTC, before any real run"),
           dict(id='D-V12-DX-EX-3', what="a table for the plan of the next programme: the standard deviation of the UTC-day means and their lag-1 correlation for the difference of every pair of policies, per side: 960 rows for orders priced at the open of the hour, and the same 960 pairs again for orders priced from the open of their first live minute (column price of DX-EX_policy_scatter.csv, 1,920 rows; in the text three more columns)", why="the first 960 were asked for by the owner's session on 2026-12-25 at 00:40 UTC, the 960 for the second price were added because a twin copies that order and were accepted at 06:00 UTC, both before any real run; the table stands under the extra key, chooses nothing and decides nothing"),
           dict(id='D-V12-DX-EX-4', what="beside every registered row stands the row of an order priced from the open of its first live minute, and the share filled when an order that the market has passed before it is live counts as refused; a twin copies the row 'live'", why="L12 and B5.2 price an order one minute before it is live; the bot's own order is live within seconds of its quote. Fixed by the owner's session on 2026-12-25 at 04:52 UTC, before any real run; the rows stand under the extra key")]
    return R.Result({k: x for k, x in files.items() if len(x)}, out, say, gate=dict(passed=True, decides=False, proxy_not_validated=bad, b5_3_made_again=same, may_be_adopted=same, tables=['DX-EX_table.csv', 'DX-EX_curve.csv']), deviations=dev)


# ------------------------------------------------------------------ dry worlds
def world(sigma=.03, lag=0, stale=((700, 40), (50000, 300)), drop=None, half=.5, start=60000., gap=.3):
    """a short store from 2024-09-01 on with a PW path and quotes that follow it"""
    def build(ctx, folder):
        d0 = lib._day('2024-09-01'); M_ = VW.minutes('PW', VW.words(ctx.seed(0, R.W_PW)), d0, lib._day('2025-12-20'), sigma=sigma, start=start); g = np.random.default_rng(ctx.seed(1, R.W_PW)); q = VW.quotes(M_, g, lag=lag, stale=stale, half_bp=half, gap_bp=gap, drop_day=drop and lib._day(drop)); VW.store(folder, M_, dict(cex_bid=q[0], cex_ask=q[1]), derive=False)
    return build

WORLDS = {
    'W0': R.World(CM.full_world, gates=X.gates(), about='W0 over the real span of the store, quotes that follow it; the run that measures time, memory and disk'),
    'PW-lag': R.World(world(lag=4, drop='2025-03-03', stale=((700, 40), (50000, 300), (400000, 3000)), gap=3.), gates=X.gates(), about='quotes four minutes late and up to some bp away, long stale stretches, a day without quotes: the two fill rules differ'),
    'PW-calm': R.World(world(sigma=2e-5, half=8., gap=0.), gates=X.gates(), about='hardly any volatility and a wide spread: no order fills, so nothing has a markout'),
    'PW-gates': R.World(world(), gates=X.gates(bad=('15m', '4h'), years_removed_intraday=[2025]), about='TF0 removed 2025: the held window is empty; 15m and 4h not validated: 5 bp'),
    'TF0-failed': R.World(None, gates=X.gates(passed=False), about='TF0 did not pass: nothing runs')}

BATCH = R.Batch('DX-EX', b=8, script=__file__, arms=ARMS, steps=[('frames', frames), ('settings', settings), ('again', again), ('policies', policies)], finish=finish, s3=False, needs=X.NEEDS, blocked=X.blocked, worlds=WORLDS, planned={'F-EXEC': 6}, about='DX-EX: execution by frame on CEX.IO quotes')

if __name__ == '__main__': sys.exit(R.main(BATCH))
