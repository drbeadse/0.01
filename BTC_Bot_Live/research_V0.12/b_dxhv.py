"""research_V0.12 batch DX-HV: how long the harvest ladder's orders wait, how long its lots are held, and how many fills a day it has (PREREG.md section 11, tf28.md TF-HV-D).
Descriptive: 1 counted run and one more for the other settings and readings together, no alpha, no rule, no S3.

  ladder     section 7's shared construction, taken from batch HV (b_hv_core: inputs, bars, R3 gate; lib_engine.harvest_port), from 2014-01-01 so that it is not empty when the scored days
             begin on 2018-01-01; 0% fee and 2 bp a side; the lot rule at an account of 1,000 USD (a sleeve of 500 USD), as HV1 ran it
  times      from placement to fill and from fill to target, Kaplan-Meier, in units of 1h, 4h, 1d and 1w (b_dxhv_core.py says what an order, a wait and a holding are). Waiting has three clocks: one price,
             the next lot (cut when a lot is sold first), and the next purchase whatever is sold in between; the last one also counted once per purchase
  fills      buys and lots sold per day, for 1 to 20 lots: section 12's TWF reads its expected fill rate here, before its plan
  intervals  90%, from 5,000 draws of whole days in blocks (at least 10 days, and as long as the lots open per day call for)

  python3 -B b_dxhv.py                         the real run (needs out/run_ok_DX-HV.json and complete TF0, HV and CM)
  python3 -B b_dxhv.py --dry W0 --to DIR       the real length"""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np, pandas as pd
import lib
import b_dx_core as X, b_hv_core as C, b_dxhv_core as H, b_hv as HV

CM = X.CM; FEE25, PT = C.FEE25, C.PT; WIN = C.WINDOWS; OTHER = 'DX-HV other settings'; NS = tuple(range(1, 21)); FLOORS = (.003, .005, .008); HELD0 = '2025-07-01'; BOX = 730
ARMS = [R.Arm('DX-HV', 'descriptive', 'DX-HV: waiting and holding times of the harvest ladder by frame, lots open per day, fills per day by lot count', '11', dict(entry='DX-HV', ladder='section 7, open gate, 1,000 USD account', fee=0., cost_a_side=C.COST, units=list(H.UNITS), lots=list(NS), windows=['S1i', 'S2']), X.SPAN, note=X.NOTE),
        R.Arm(OTHER, 'descriptive', 'DX-HV other settings: smaller accounts, 0.25% fee, R3 gate, fixed k m widen, start in 2018, other trade-through, floors, what fills were worth on their day, one wait per purchase', '11', dict(entry='DX-HV', settings=['85 USD', '250 USD', 'fee 0.25%', 'R3 gate', 'k m widen fixed', 'start 2018', 'trade-through 1 and 10 bp', 'floors', 'worth of the fills', 'one wait per purchase'], windows=['S1i', 'S2']), X.SPAN, kind='variant', note='reading; not in the plan of 2.9 (D-V12-DX-HV-1)')]
SETTINGS = {'registered': {}, 'account of 250 USD': dict(size=250.), 'account of 85 USD': dict(size=85.), '0.25% fee and its own k, m, widen and floor': dict(fee=FEE25), 'no buy while the R3 gate is closed': dict(gated=True), 'k, m, widen fixed at 1, 2, 1': dict(fixed=True), 'started empty on 2018-01-01': dict(start='2018-01-01'), 'trade-through 1 bp': dict(fill='bp1'), 'trade-through 10 bp': dict(fill='p10')}
TWF_ASSUMED = dict(fills_a_day=.28, lots=20, fills_in_the_box=200, paired_fills_for_half_power=(120, 270))          # what section 12 writes before this batch


# ------------------------------------------------------------------ inputs
_KEEP = {}
def bars(ctx, hi):
    if _KEEP.get('k') != (ctx.dry, ctx.folder): _KEEP.clear(); _KEEP.update(k=(ctx.dry, ctx.folder), B=C.Bars(C.engine_input(), hi))
    return _KEEP['B']

def inputs(ctx):
    """batch HV's inputs: the bars against the store's minutes, the volatility, the meta gate, k, m and widen of each January, the R3 gate per day"""
    if ctx.gates['TF0'].get('stale_minutes_excluded_from', C.STALE_MIN) != C.STALE_MIN: raise RuntimeError('TF0 excludes stale quotes from another age on than this batch')
    I = C.engine_input(); bad, n = C.bars_differ(I['b5'])
    if bad: raise RuntimeError(f'{bad} of {n} bars differ from the 5-minute bars of the store')
    if I['idx'][-1] > C.Z: raise RuntimeError('the bars hold days of S3')
    hi = C.harvest_inputs(I, (0., FEE25)); _KEEP.clear(); B = C.Bars(I, hi); _KEEP.update(k=(ctx.dry, ctx.folder), B=B); g, ref = C.gates(B, ctx.keys[OTHER]); q, b, _ = C.reference(B, ctx.keys[OTHER], budget=ref['budget_usd']); ref = dict(ref, **thin(B, q, b, 20, C_REF, fee=FEE25))
    return dict(hi=hi, gated=g['primary'].gated, ref=ref, bars=n, last_day=str(B.days[-1].date()))

C_REF = 1000.                                                      # the money of the R3 gate's reference ladder before it is doubled (HV-B)
def thin(B, r, b, n, start, **k):
    """of a ladder with n lots at every day's close: its money, how often that was doubled, and what thin bars did to it over the whole run: fills cut to 10% of a bar's volume, and bars that refused an order because
    that is less than a fifth of it. The money has to hold n lots of the exchange minimum at every day's close, later ones included; all that it then changes in an earlier fill goes through these thin bars"""
    return dict(budget_usd=b, budget_doubled=int(round(math.log2(b / start))), fills_cut_since_2014=int(r['daily'].capped.sum()), refusals_since_2014=H.order_log(B, r, b, n=n, **k)[2])

def removed(ctx): return tuple(int(y) for y in ctx.gates['TF0'].get('years_removed_intraday') or ())
def rate_of(rows, k): return 'undefined' if rows.get(k) is None else f"{X.num(rows[k])} ({X.num(rows[k + '_low'])} to {X.num(rows[k + '_high'])})"


# ------------------------------------------------------------------ what is measured on one ladder
def blocks(T, rem):
    """the mean block per window: Politis-White's length of the fills and of the lots open per day, never below 10 days"""
    out = {}
    for w, (a, z) in WIN.items(): t = T[C.scored(T.index, rem) & (T.index >= a) & (T.index <= z)]; out[w] = max(X.block_days((t.buys + t.sells).to_numpy(float), 5), X.block_days(t.open.to_numpy(float), 5)) if len(t) > 30 else 10.
    return out

def weights(ctx, w, n, block): return X.draws(n, block, [ctx.seed(X.ROW['DX-HV'], X.wtype(ctx)), list(WIN).index(w), n])

def rates(T, wt, lots=None):
    """fills per day and lots open of the rows of T. A fill is a buy or a lot sold; the parts into which a thin bar cuts a sale are not counted again"""
    f = (T.buys + T.sells).to_numpy(float); n = len(T); o = dict(days=n, buys=int(T.buys.sum()), lots_sold=int(T.sells.sum()), fills=int(f.sum()), days_with_a_fill=int((f > 0).sum()), taker_buys=int(T.taker.sum()), fills_cut_by_the_volume_cap=int(T.capped.sum()))
    if not n: return o
    q = X.ratios(np.stack([f, f > 0, T.open], 1), np.ones((n, 1)), wt); top = T.N.to_numpy(float) if lots is None else np.full(n, float(lots))
    for i, k in enumerate(('fills_a_day', 'share_of_days_with_a_fill', 'lots_open')): o.update({k: float(q['est'][i]), k + '_low': float(q['lo'][i]), k + '_high': float(q['hi'][i])})
    return dict(o, fills_in_730_days=o['fills_a_day'] * BOX, share_of_days_without_a_lot=float((T.open == 0).mean()), share_of_days_with_all_lots_bought=float(((T.open >= top) & (top > 0)).mean()), lots_allowed=float(np.nanmean(top)), share_of_days_on_which_no_lot_is_allowed=float((top == 0).mean()))

def part(T, w, rem): a, z = WIN[w]; return T[C.scored(T.index, rem) & (T.index >= a) & (T.index <= z)]

GROUPS = (('all', 0, 99), ('1st lot', 0, 1), ('2nd to 5th', 1, 5), ('6th to 20th', 5, 99))
def clocks(ctx, B, r, log, bl, rem, groups=GROUPS):
    """rows with the times (three clocks of waiting, the last one also once per purchase, and one of holding): per window and by how many lots the ladder held"""
    A, W_, _ = log; A = A[A.how == 1]; L = r['lots']; rows = []; end = np.where(L.closed, L.bar1, r['e'] - 1).astype(np.int64); buy, got, one = H.next_buy(r, W_.placed)
    T_ = (('order', A.placed, A.ended, A.cause == H.FILLED, A.lots, dict(moved=A.cause == H.MOVED, withdrawn=A.cause == H.GONE)), ('next lot', W_.placed, W_.ended, W_.cause == H.FILLED, W_.lots, dict(cut_by_a_sale=W_.cause == H.SOLD, withdrawn=W_.cause == H.GONE)),
          ('next purchase', W_.placed, buy, got, W_.lots, {}), ('once', W_.placed[one], buy[one], got[one], W_.lots[one], {}), ('holding', L.bar0, end, L.closed, rung(L), {}))
    for w, win in WIN.items():
        nd = (win[1] - win[0]).days + 1; wt = weights(ctx, w, nd, bl[w])
        for name, s, e, ev, lots, cuts in T_:
            k, d, v, day, left = H.spans(B, s, e, ev, win, rem); g = np.asarray(lots)[k]; cut = {x: H.spans(B, s, e, y, win, rem)[2] for x, y in cuts.items()}                       # a cut after the window's end is none of this window
            for gn, a, z in groups:
                u = (g >= a) & (g < z); o = dict(arm=OTHER if name == 'once' else 'DX-HV', window=w, time=name, lot=gn, **H.times(d[u], v[u], day[u], wt))
                for q in H.QS:
                    m = o.get(f'q{int(100 * q)}_min'); o.update({f'q{int(100 * q)}_in_{x}': None if m is None or not math.isfinite(m) else m / y for x, y in H.UNITS.items()})
                o.update({x: int(cut[x][u].sum()) if x in cut else None for x in ('moved', 'cut_by_a_sale', 'withdrawn')}, share_filled=float(v[u].mean()) if u.any() else None); o['cut_by_the_end_of_the_window'] = o['n'] - o['events'] - sum(int(x[u].sum()) for x in cut.values())
                for h, m in H.HORIZON.items():
                    y = u & (left >= m); x = X.ratios(np.bincount(day[y], v[y] & (d[y] <= m), nd), np.bincount(day[y], minlength=nd).astype(float), wt) if name == 'holding' and y.any() else None
                    o.update({f'n_{h}': int(y.sum()) if name == 'holding' else None, f'within_{h}': None if x is None else float(x['est'][0]), f'within_{h}_low': None if x is None else float(x['lo'][0]), f'within_{h}_high': None if x is None else float(x['hi'][0])})
                rows.append(o)
    return rows

def rung(L):
    """how many lots were open when each lot was bought"""
    a, b, c = L.bar0.to_numpy(np.int64), L.bar1.to_numpy(np.int64), L.closed.to_numpy(bool); gone = np.sort(b[c]); return np.arange(len(L)) - np.searchsorted(gone, a, side='right')

def floors(B, r, rem, fee=0.):
    """how often a lot's target distance is the floor and not m x volatility, at three floors: over the lots bought and over the days"""
    m, v = B.k[fee][1], B.vol; ev = r['events']; b = ev[ev.side > 0]; i = b.bar.to_numpy(np.int64); last = np.r_[np.flatnonzero(np.diff(B.day)), len(B.day) - 1]; rows = []
    for w in WIN:
        a, z = WIN[w]; k = C.scored(pd.DatetimeIndex(b.day), rem) & np.asarray((b.day >= a) & (b.day <= z)); d = last[np.asarray(C.scored(B.days, rem) & (B.days >= a) & (B.days <= z))]; j = i[k]
        for f in FLOORS: rows.append(dict(arm=OTHER, window=w, floor=f, lots=len(j), share_of_lots=float((m[j] * v[j] <= f).mean()) if len(j) else None, days=len(d), share_of_days=float((m[d] * v[d] <= f).mean()) if len(d) else None))
    return rows


# ------------------------------------------------------------------ steps
def main(ctx):
    """the registered ladder: the orders behind its fills, the times, the lots open"""
    r0 = ctx.r['inputs']; B = bars(ctx, r0['hi']); rem = removed(ctx); r, b = H.ladder(B, ctx.keys['DX-HV']); T = C.table(B, r, b); log = H.order_log(B, r, b); bl = blocks(T, rem); rows, opened, years = [], [], []
    for w in WIN:
        t = part(T, w, rem); rows.append(dict(arm='DX-HV', window=w, **rates(t, weights(ctx, w, len(t), bl[w]) if len(t) else None)))
        n = np.bincount(t.open.to_numpy(np.int64), minlength=21) if len(t) else np.zeros(21, int); opened.append(dict(arm='DX-HV', window=w, days=len(t), mean=float(t.open.mean()) if len(t) else None, **{f'p{p}': float(np.percentile(t.open, p)) if len(t) else None for p in (10, 50, 90)}, most=int(t.open.max()) if len(t) else None, **{f'days_with_{i}': int(x) for i, x in enumerate(n)}))
    for y, t in T[C.scored(T.index, rem)].groupby(T.index[C.scored(T.index, rem)].year): years.append(dict(arm='DX-HV', year=int(y), **{k: v for k, v in rates(t, X.draws(len(t), min(bl['S1i+S2'], 60.), [ctx.seed(X.ROW['DX-HV'], X.wtype(ctx)), int(y)], 1000)).items()}))
    late = T[C.scored(T.index, rem) & (T.index >= C.T(HELD0))]
    return dict(rates=rows, opened=opened, years=years, blocks=bl, clocks=clocks(ctx, B, r, log, bl, rem), refused=log[2], floors=floors(B, r, rem), late=dict(days=len(late), fills=int((late.buys + late.sells).sum())), orders=len(log[0]), lots=len(r['lots']))

def by_lots(ctx):
    """fills per day with n lots at every day's close, n = 1 to 20, with and without the R3 gate; at 20 lots what the fills were worth on their own day"""
    B = bars(ctx, ctx.r['inputs']['hi']); rem = removed(ctx); share = B.of_day(ctx.r['inputs']['gated']); bl = ctx.r['main']['blocks']; rows, plan, late = [], [], {}
    for g, s in ((False, None), (True, share)):
        for n in NS:
            r, b = H.with_lots(B, ctx.keys[OTHER if g else 'DX-HV'], n, share=s); T = C.table(B, r, b); mo = thin(B, r, b, n, H.LOT * n, share=s)
            for w in WIN: t = part(T, w, rem); rows.append(dict(arm=OTHER if g else 'DX-HV', lots=n, r3_gate=g, window=w, **mo, **rates(t, weights(ctx, w, len(t), bl[w]) if len(t) else None, n)))
            if g: continue
            t = T[C.scored(T.index, rem) & (T.index >= C.T(HELD0))]; late[n] = dict(days=len(t), fills=int((t.buys + t.sells).sum()))
            if n == 20:
                V = H.worth(B, r, b, {'0%': C.COST, '0.25%': C.COST + FEE25})
                if not np.allclose(V['0%'], T.x, atol=1e-9): raise RuntimeError("the fills' worth is not the ladder's return less that of its coins")
                for w in WIN: t = part(T, w, rem); v = V.reindex(t.index); f = t.buys + t.sells; plan.append(dict(arm=OTHER, window=w, lots=n, days=len(t), fills=int(f.sum()), days_with_a_fill=int((f > 0).sum()), worth_points_a_year_at_0_fee=float(v['0%'].mean()) * PT if len(t) else None, worth_points_a_year_at_0_25_fee=float(v['0.25%'].mean()) * PT if len(t) else None))
    return dict(rows=rows, plan=plan, late=late)

def settings(ctx):
    B = bars(ctx, ctx.r['inputs']['hi']); rem = removed(ctx); bl = ctx.r['main']['blocks']; rows = []
    for name, a in SETTINGS.items():
        a = dict(a); s = B.of_day(ctx.r['inputs']['gated']) if a.pop('gated', False) else None; r, b = H.ladder(B, ctx.keys[OTHER if name != 'registered' else 'DX-HV'], share=s, **a); T = C.table(B, r, b); log = H.order_log(B, r, b, share=s, **{k: v for k, v in a.items() if k in ('fee', 'fixed', 'fill')}); ck = {(x['window'], x['time']): x for x in clocks(ctx, B, r, log, bl, rem, GROUPS[:1])}
        for w in WIN:
            t = part(T, w, rem); q = rates(t, weights(ctx, w, len(t), bl[w]) if len(t) else None); o = dict(arm=OTHER if name != 'registered' else 'DX-HV', setting=name, window=w, **q)
            for k in WORD: x = ck[w, k]; o.update({f'{k.replace(" ", "_")}_n': x['n'], f'{k.replace(" ", "_")}_median_min': x.get('q50_min')})
            o.update({f'lots_closed_within_{h}': ck[w, 'holding'][f'within_{h}'] for h in H.HORIZON}); rows.append(o)
    return rows


# ------------------------------------------------------------------ the text
def span(m):
    if m is None or (isinstance(m, float) and math.isnan(m)): return 'undefined'
    return 'not reached' if not math.isfinite(m) else f'{m:.0f} min' if m < 120 else f'{m / 60:.1f} h' if m < 1440 else f'{m / 1440:.1f} d'
def with_ci(x, k): return 'undefined' if x.get(k) is None else f"{span(x.get(k))} ({span(x.get(k + '_low'))} to {span(x.get(k + '_high'))})"
def unit(v): return '-' if v is None else f'{v:.3g}' if v < 1000 else f'{v:.0f}'
WORD = {'order': 'placement to fill, one price', 'next lot': 'placement to fill, next lot', 'next purchase': 'placement to next purchase', 'once': '... once per purchase', 'holding': 'fill to target'}

# synthetic daily series through X.block_days and X.draws, with one block length for both as in blocks(), before any real run
TOO_NARROW = 'They are too narrow, because the windows hold few independent blocks of days: in simulations with windows of 161 and 274 days these intervals covered 77% to 88%; with windows as long as here (1,438 and 2,899 days) 70% to 89% for the fills a day and 60% to 82% for the lots open, which change slowly. The intervals of the times were not simulated.'

def money(N, ref):
    """the lines on the money of the ladders with N lots and of the R3 gate's reference ladder: whether it was doubled, and what thin bars cut"""
    L = list({(x['lots'], x['r3_gate']): x for x in N}.values()); q = lambda X_: [sum(x[k] for x in X_) for k in ('fills_cut_since_2014', 'refusals_since_2014')]; a, b = q(L), q([ref])
    def one(g): X_ = [x for x in L if x['r3_gate'] == g]; up = sorted(x['lots'] for x in X_ if x['budget_doubled']); return f"{next(x['budget_usd'] for x in X_ if x['lots'] == 20):,.0f} USD at 20 lots, " + ('never doubled' if not up else 'doubled for every N' if len(up) == len(NS) else 'doubled for N = ' + ', '.join(str(x) for x in up))
    return [f"Money of these ladders: 50 USD a lot, doubled until every lot holds the exchange minimum at every day's close. Open ladder (the last three columns): {one(False)}. With the R3 gate: {one(True)}. Reference ladder of that gate: {ref['budget_usd']:,.0f} USD, {f'doubled from {C_REF:,.0f} USD' if ref['budget_doubled'] else 'never doubled'}.",
            f"Bars too thin for them, from 2014 on: {a[0]} fills cut to 10% of the bar's volume and {a[1]} bars that refused a resting order in the {len(L)} ladders, {b[0]} and {b[1]} in the reference ladder." + (' The money was chosen with the prices of the whole period, and a larger lot meets the cap more often: a later price can so have changed earlier fills of these ladders and, through the reference ladder, earlier states of the gate.' if sum(a) + sum(b) else '')]

def finish(ctx, r):
    M, N, S = r['main'], r['by_lots'], r['settings']; Kk = {(x['window'], x['time'], x['lot']): x for x in M['clocks']}; Rr = {x['window']: x for x in M['rates']}; NN = {(x['lots'], x['r3_gate'], x['window']): x for x in N['rows']}; rem = removed(ctx); valid = CM.proxy(ctx, '5m')[0]; ratio = ctx.gates['TF0'].get('fill_ratio_held_out', {}).get('ratio')
    late = {} if not ratio or not M['late']['days'] else {k: dict(v, fills_a_day=v['fills'] / v['days'], divided_by_the_ratio=v['fills'] / v['days'] / ratio) for k, v in [('the 1,000 USD account', M['late'])] + [(f'{n} lot{"s" if n > 1 else ""}', N['late'][n]) for n in (1, 4, 20)]}
    say = ['DX-HV: how long the harvest ladder waits and holds, and how many fills a day it has. It describes and decides nothing.',
           "Bitstamp 5-minute bars, windows S1i (2018-2021) and S2 (2022 to 2025-12-08); section 7's ladder from 2014 on, 0% fee and 2 bp a side, 1,000 USD account; S3 (from 2025-12-09) was not read" + (f'; years left out by TF0: {list(rem)}' if rem else '') + '.', '']
    for w in ('S1i', 'S2'):
        q, nx, n1, nl, h = Rr[w], Kk[w, 'next purchase', 'all'], Kk[w, 'once', 'all'], Kk[w, 'next lot', 'all'], Kk[w, 'holding', 'all']
        if not q['days']: say.append(f'{w}: no day left.'); continue
        say.append(f"{w}: {q['fills']} fills in {q['days']} days ({q['buys']} buys, {q['lots_sold']} lots sold), {rate_of(q, 'fills_a_day')} a day; {X.num(q['lots_open'], '.1f')} lots open on average." + (f" How long the owner waits: after the first order for a lot the next purchase comes within {span(nx.get('q50_min'))} in half of the cases, whatever is sold in between; counted once per purchase, within {span(n1.get('q50_min'))} (the clock 'next lot' reads {span(nl.get('q50_min'))}; of its {nl['n']} waits {nl['events']} ended with a purchase, {nl['cut_by_a_sale']} with a sale before it, {nl['withdrawn']} because no order may rest, and {nl['cut_by_the_end_of_the_window']} went on past the window's end). Half of the lots reach their target within {span(h.get('q50_min'))}; {X.pct(h['within_1d'])} within a day, {X.pct(h['within_1w'])} within a week, {X.pct(h['within_1M'])} within 30 days." if h['n'] and nx['n'] else ' Nothing was bought.'))
    x = NN[20, False, 'S1i+S2']; g = NN[20, True, 'S1i+S2']; few = [NN[n, False, 'S1i+S2'] for n in (1, 2, 4, 8)]
    if x['days']: say.append(f"For TWF (section 12), S1i and S2 together, open ladder: " + ', '.join(f"{X.num(y['fills_a_day'])} fills a day at {y['lots']} lot{'s' if y['lots'] > 1 else ''}" for y in few) + f", {rate_of(x, 'fills_a_day')} at 20 lots, which is {X.num(x['fills_in_730_days'], '.0f')} fills in its 730-day box; with the R3 gate {X.num(g['fills_a_day'])}. Its text assumes about 0.28 a day at 20 lots.")
    if not valid: say.append('Proxy not validated (TF0.4): every fill here is a fill in Bitstamp trades that CEX.IO need not have shown.')
    txt = list(say) + ['', 'What is counted: a fill is a buy or a lot sold. Waiting has three clocks; each starts at the close that places an order and stops at a purchase:',
        "  'one price'      the registered time from placement to fill. It is cut off when the ladder moves its price by more than 0.5% or takes it away because no order may rest.",
        "  'next lot'       from the first order for a lot to its purchase, over every new price. It is cut off when a lot is sold first, because another lot is then the next one, and when no order may rest.",
        "  'next purchase'  from the same first orders until the ladder buys again, whatever is sold or taken away in between; only the window's end cuts it (or a year left out by TF0), and time without a resting order counts once the wait has begun. This one answers how long the owner waits from the first order on: the time before it, in which all lots are bought or no order may rest, is in no clock and is long for a small account. A new wait starts after every purchase, every sale and every stretch without an order, so they overlap.",
        "  '... once per purchase'  the same, only from the first order after each purchase. The two differ, because a wait in which lots are sold is counted again from each sale; which of them is longer depends on the path.",
        "Kaplan-Meier takes a cut for a matter of chance. The cuts of the first two clocks are not a matter of chance: a price is moved with the volatility and with new highs, and a lot is sold because the price rose. Those two so say how long a purchase would take if nothing were moved, sold or taken away;",
        "they are no forecast of the next purchase. How many each cut ends stands in the table 'how they end'. Where few orders are still being watched, one fill moves a curve to 100%: read the 75%, the 90% and the last columns of the first two clocks only together with that table.",
        'A price rests from the bar after the close that sets it; a fill needs the bar to trade 0.05% through the price. Times are up to 5 minutes long (end of the bar). Intervals 90%.', TOO_NARROW, '',
        'TIMES (Kaplan-Meier): the time within which 25%, 50%, 75% and 90% have ended with a fill:'] + X.table([Kk[w, t, 'all'] for w in WIN for t in WORD], [('window', lambda x: x['window'], -7), ('time', lambda x: WORD[x['time']], -28), ('n', lambda x: x['n'], 6), ('filled', lambda x: x['events'], 6), ('25%', lambda x: span(x.get('q25_min')), 12), ('50%', lambda x: with_ci(x, 'q50_min'), 36), ('75%', lambda x: span(x.get('q75_min')), 12), ('90%', lambda x: span(x.get('q90_min')), 12)])
    txt += ['', 'The same medians in units of the frames:'] + X.table([Kk[w, t, 'all'] for w in WIN for t in WORD], [('window', lambda x: x['window'], -7), ('time', lambda x: WORD[x['time']], -28)] + [(u, (lambda u: lambda x: unit(x[f'q50_in_{u}']))(u), 9) for u in H.UNITS])
    txt += ['', 'The curves: the share that has ended with a fill within ... (undefined: nothing was watched for so long):'] + X.table([Kk[w, t, 'all'] for w in WIN for t in WORD], [('window', lambda x: x['window'], -7), ('time', lambda x: WORD[x['time']], -28)] + [(n, (lambda p: lambda x: X.pct(x.get(f'by_{p}', math.nan)))(p), 9) for p, n in zip(H.POINTS, ('5 min', '1h', '4h', '1d', '1w', '30 d', '90 d', '365 d'))])
    no = lambda v: '-' if v is None else v
    txt += ['', 'How they end (withdrawn: no order may rest, because all lots are bought, the meta gate is closed or the cash is too small; window over: still waiting when the window ended):'] + X.table([Kk[w, t, 'all'] for w in WIN for t in ('order', 'next lot', 'next purchase', 'once')], [('window', lambda x: x['window'], -7), ('time', lambda x: WORD[x['time']], -28), ('n', lambda x: x['n'], 6), ('bought', lambda x: x['events'], 7), ('price moved', lambda x: no(x['moved']), 11), ('a lot sold first', lambda x: no(x['cut_by_a_sale']), 16), ('withdrawn', lambda x: no(x['withdrawn']), 9), ('window over', lambda x: x['cut_by_the_end_of_the_window'], 11)]) + ['Buys that were taken at the market because the price was already below the level: ' + ', '.join(f"{w} {Rr[w]['taker_buys']}" for w in WIN) + '.']
    txt += ['', 'LOTS. Closed within a day, a week and 30 days, among the lots that could be watched for so long:'] + X.table([Kk[w, 'holding', g_] for w in WIN for g_, *_ in GROUPS], [('window', lambda x: x['window'], -7), ('lot', lambda x: x['lot'], -12)] + [(f'{h} (n)', (lambda h: lambda x: '-' if x[f'within_{h}'] is None else f"{X.pct(x[f'within_{h}'])} ({X.pct(x[f'within_{h}_low'])} to {X.pct(x[f'within_{h}_high'])}, {x[f'n_{h}']})")(h), 32) for h in H.HORIZON])
    txt += ['', 'Lots open at the end of the day:'] + X.table([(x, Rr[x['window']]) for x in M['opened']], [('window', lambda x: x[0]['window'], -7), ('days', lambda x: x[0]['days'], 5), ('mean', lambda x: X.num(x[0]['mean'], '.1f'), 9), ('median', lambda x: X.num(x[0]['p50'], '.0f'), 9), ('10% to 90%', lambda x: f"{X.num(x[0]['p10'], '.0f')} to {X.num(x[0]['p90'], '.0f')}", 22), ('most', lambda x: x[0]['most'] if x[0]['most'] is not None else '-', 5), ('no lot', lambda x: X.pct(x[1].get('share_of_days_without_a_lot')), 9), ('all lots bought', lambda x: X.pct(x[1].get('share_of_days_with_all_lots_bought')), 15), ('lots allowed', lambda x: X.num(x[1].get('lots_allowed'), '.1f'), 12)])
    txt += ['', "FILLS PER DAY BY LOT COUNT N (for section 12's TWF: paired fills are buys and lots sold; the number of lots is fixed at every close, 50 USD a lot or more so that the exchange minimum always fits):"] + X.table(NS, [('N', lambda n: n, 3)] + [(f'{w}', (lambda w: lambda n: rate_of(NN[n, False, w], 'fills_a_day') if NN[n, False, w]['days'] else '-')(w), 23) for w in WIN] + [('in 730 days', lambda n: X.num(NN[n, False, 'S1i+S2'].get('fills_in_730_days'), '.0f'), 11), ('with the R3 gate', lambda n: X.num(NN[n, True, 'S1i+S2'].get('fills_a_day')), 16), ('days with all bought', lambda n: X.pct(NN[n, False, 'S1i+S2'].get('share_of_days_with_all_lots_bought')), 20),
        ('money, USD', lambda n: f"{NN[n, False, 'S1i+S2']['budget_usd']:,.0f}", 10), ('fills cut', lambda n: NN[n, False, 'S1i+S2']['fills_cut_since_2014'], 9), ('bars that refused', lambda n: NN[n, False, 'S1i+S2']['refusals_since_2014'], 17)]) + money(N['rows'], r['inputs']['ref'])
    small = [next(x for x in S if x['setting'] == 'account of 85 USD' and x['window'] == w) for w in ('S1i', 'S2')]; a = TWF_ASSUMED; txt += [f"Section 12 assumed {a['fills_a_day']} fills a day at {a['lots']} lots (about {a['fills_in_the_box']} in 730 days) and gives {a['paired_fills_for_half_power'][0]} to {a['paired_fills_for_half_power'][1]} paired fills for a power of 50%. Which N applies depends on the money in the sleeve: the lots that the rule allowed are in the next table. An account of 85 USD, the one nearest to a small account, was allowed " + ' and '.join(f"{X.num(x.get('lots_allowed'), '.1f')} lots on average in {x['window']}" for x in small) + '.']
    J = {(x['setting'], x['window']): x for x in S}
    txt += ['', 'OTHER SETTINGS of the same ladder:'] + X.table([J[s, w] for s in SETTINGS for w in ('S1i', 'S2')], [('setting', lambda x: x['setting'], -45), ('window', lambda x: x['window'], -6), ('fills a day', lambda x: X.num(x.get('fills_a_day')), 11), ('lots allowed', lambda x: X.num(x.get('lots_allowed'), '.1f'), 12), ('days without', lambda x: X.pct(x.get('share_of_days_on_which_no_lot_is_allowed')), 12), ('lots open', lambda x: X.num(x.get('lots_open'), '.1f'), 9), ('one price', lambda x: span(x['order_median_min']), 11), ('next lot', lambda x: span(x['next_lot_median_min']), 11), ('next purchase', lambda x: span(x['next_purchase_median_min']), 13), ('holding', lambda x: span(x['holding_median_min']), 11), ('closed in 1d', lambda x: X.pct(x['lots_closed_within_1d']), 12), ('1w', lambda x: X.pct(x['lots_closed_within_1w']), 9), ('1M', lambda x: X.pct(x['lots_closed_within_1M']), 9)])
    txt += ["(one price, next lot, next purchase, holding: medians; 'days without': days on which the money does not hold one lot of the exchange minimum)", '', "How often a lot's target is the floor and not m times the volatility:"] + X.table(M['floors'], [('window', lambda x: x['window'], -7), ('floor', lambda x: X.pct(x['floor']), 6), ('of the lots', lambda x: X.pct(x['share_of_lots']), 11), ('of the days', lambda x: X.pct(x['share_of_days']), 11)])
    if late:
        txt += ['', f"Sensitivity (TF0.4): from {HELD0} on CEX.IO's quotes showed fewer fills than Bitstamp's trades (B5.3: Bitstamp / CEX.IO = {ratio:.3f} at 4 hours). Fills a day from then on, as measured and divided by it: " + '; '.join(f"{k} {X.num(x['fills_a_day'])} and {X.num(x['divided_by_the_ratio'])}" for k, x in late.items()) + '.']
    txt += ['', 'FOR THE PLAN OF THE NEXT PROGRAMME, DECIDES NOTHING. At 20 lots: the fills, the days with at least one, and what the fills were worth at the end of their own UTC day (their sum, in points a year of the sleeve; 2 bp a side with either fee, the same fills).', "At the 0% fee this is HV1's daily match in other words (the return less that of the coins held since the day before) for a ladder with 20 fixed lots; only the split between the two fees is new:"] + X.table(N['plan'], [('window', lambda x: x['window'], -7), ('fills', lambda x: x['fills'], 6), ('days with a fill', lambda x: x['days_with_a_fill'], 16), ('all days', lambda x: x['days'], 8), ('worth, 0% fee', lambda x: X.num(x['worth_points_a_year_at_0_fee'], '+.2f'), 13), ('worth, 0.25% fee', lambda x: X.num(x['worth_points_a_year_at_0_25_fee'], '+.2f'), 16)])
    txt += ['', f"Checked in this run: {r['inputs']['bars']} bars equal the store's minutes; every fill of every ladder is explained by an order that was derived from the ladder's state ({M['orders']} orders, {M['lots']} lots, {M['refused']} fills refused on bars too thin for a fifth of a lot).",
            'Files: DX-HV_times.csv (all windows, by lot, with intervals), DX-HV_fills_by_lots.csv, DX-HV_by_year.csv, DX-HV_lots_open.csv, DX-HV_settings.csv, DX-HV_floors.csv, DX-HV_next_programme.csv, DX-HV.json.']
    J3 = lambda x: None if not x['days'] else [x['fills_a_day'], x['fills_a_day_low'], x['fills_a_day_high']]
    JS = dict(windows={k: [str(a.date()), str(z.date())] for k, (a, z) in WIN.items()}, ladder='section 7 through b_hv_core, from 2014-01-01, open gate', cost_a_side=C.COST, mean_block_days=M['blocks'], label='' if valid else 'proxy not validated', fills_a_day_by_lots={str(n): {w: J3(NN[n, False, w]) for w in WIN} for n in NS}, fills_a_day_by_lots_with_the_r3_gate={str(n): {w: J3(NN[n, True, w]) for w in WIN} for n in NS}, reads='buys and lots sold; estimate, 5% and 95% point', assumed_by_section_12=TWF_ASSUMED, from_2025_07_01=late, held_out_ratio=ratio, reference_of_the_r3_gate=r['inputs']['ref'])
    files = {'DX-HV_RESULTS.txt': '\n'.join(txt) + '\n', 'DX-HV_times.csv': M['clocks'], 'DX-HV_fills_by_lots.csv': N['rows'], 'DX-HV_by_year.csv': M['years'], 'DX-HV_lots_open.csv': M['opened'], 'DX-HV_settings.csv': S, 'DX-HV_floors.csv': M['floors'], 'DX-HV_next_programme.csv': N['plan'], 'DX-HV.json': JS}
    lab = '' if valid else '; proxy not validated'; out = {'DX-HV': R.Outcome('ran', n=Rr['S1i+S2']['fills'], note='descriptive' + lab), OTHER: R.Outcome('ran', n=len(S) + len(N['rows']) // 2, note='descriptive: DX-HV_settings.csv, DX-HV_next_programme.csv' + lab)}
    dev = [dict(id='D-V12-DX-HV-1', what=f"one key in 'descriptive' that the plan of 2.9 does not list: '{OTHER}' (accounts of 250 and 85 USD, the 0.25% fee, the R3 gate, k, m and widen fixed, a start in 2018, a trade-through of 1 and 10 bp, the target floors, the worth of the fills, the wait for the next purchase counted once per purchase)", why='other readings are printed and therefore counted (G8); no bar of the frozen power table moves'),
           dict(id='D-V12-DX-HV-2', what="the time from placement to fill is measured by three clocks: for one price (cut off when the ladder moves it or no order may rest), for the next lot over every new price (cut off when a lot is sold first or no order may rest), and from the same first orders to the next purchase, whatever is sold or withdrawn in between. The number of waits that each cut ends is printed. The third clock starts anew after every purchase, every sale and every stretch without an order; the same wait counted once per purchase stands beside it under the extra key. Both start at the first order; the time before it, in which no order may rest, is in no clock", why="section 11 does not say whether a price that the ladder moves is a new placement. Neither cut is a random one (a price moves with the volatility and with new highs, a lot is sold because the price rose), so the first two clocks are no forecast; the third answers how long the owner waits. The first two were confirmed by the owner's session on 2026-12-25 at 04:52 UTC, the third was added after the independent check, before any real run"),
           dict(id='D-V12-DX-HV-3', what="a table for the plan of the next programme: at 20 lots the fills, the days with at least one fill, and the fills' worth at the end of their own UTC day at the 0% and the 0.25% fee", why="asked for by the owner's session on 2026-12-25 at 00:40 UTC, before any real run; it stands under the extra key, chooses nothing and decides nothing")]
    return R.Result({k: v for k, v in files.items() if len(v)}, out, say, gate=dict(passed=True, decides=False, proxy_validated=valid, twf_reads='DX-HV.json: fills_a_day_by_lots', tables=['DX-HV_fills_by_lots.csv', 'DX-HV_times.csv']), deviations=dev)


# ------------------------------------------------------------------ dry worlds
WORLDS = {
    'W0': R.World(HV.world(HV.full), gates=X.gates(), about='W0 over the real span of the store; the run that measures time, memory and disk'),
    'PW-falls': R.World(HV.world(HV.planted(('2015-12-01', 'cycle', .03, -.001), ('2020-01-01', 'cycle', .03, .0008), ('2022-01-01', 'cycle', .03, -.001), ('2024-01-01', 'cycle', .03, .0008), peaks=True)), gates=X.gates(bad=('5m',)), about='long falls that fill the ladder and close the R3 gate; the proxy is not validated'),
    'PW-small': R.World(HV.world(HV.planted(('2015-12-01', 'dips', .01, 0.), thin=4000)), gates=X.gates(), about='small dips and thin volume in every second year: fills are cut and refused'),
    'PW-still': R.World(HV.world(HV.STILL), gates=X.gates(years_removed_intraday=[2020]), about='a fall that fills the ladder, then no movement: no fill in S2; TF0 removed a year'),
    'PW-dear': R.World(HV.world(HV.pw(sigma=.03, start=6e7)), gates=X.gates(), about='a price at which 500 USD hold no lot: nothing is bought under the lot rule'),
    'TF0-failed': R.World(None, gates=X.gates(passed=False), about='TF0 did not pass: nothing runs')}

BATCH = R.Batch('DX-HV', b=8, script=__file__, arms=ARMS, steps=[('inputs', inputs), ('main', main), ('by_lots', by_lots), ('settings', settings)], finish=finish, s3=False, needs=X.NEEDS, blocked=X.blocked, worlds=WORLDS, planned={'descriptive': 2}, about='DX-HV: waiting and holding times of the harvest ladder, fills per day by lot count')

if __name__ == '__main__': sys.exit(R.main(BATCH))
