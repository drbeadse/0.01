"""9.9.24: the order every percentage is computed in (app/costs.py, app/measure.py) and the stamp (app/stamp.py).
Held here: step 1 (gross), step 2 (net of the cost for the order's size), step 3 (what two mechanical orders would have taken) equal
a plain recomputation; no percentage comes from outside (the candidates are quantiles of the fit period and the choice is made there);
doubling the market's moves doubles the chosen percentage; a fee above the moves gives None, not a number; data after "now" and the
vault change nothing; a target reached in the very minute of the fill is not counted; a larger order costs more; the census of legs;
the stamp's arithmetic, and that it only records.
Synthetic minutes only: no internet, no keys, no real orders."""
import os, sys, tempfile, json, math
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import tf28 as TF, histstore as HS, candlex as CX, costs as CO, measure as ME, stamp as SP, superaudit as SUA
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def near(a, b, tol=1e-9): return a is not None and b is not None and abs(a - b) <= tol

# ---------------------------------------------------------------- 1. the cost
C0 = CO.Costs(); CM = CO.Costs(.0025, 'בדיקה', {10: .0002, 100: .0003, 1000: .0008, 10000: .003})
check('1a. with nothing measured: 0.25% in + 0.25% out = 0.50%, plus the assumed slippage of the side that takes the market, and it is marked assumed',
      near(C0.fee_in + C0.fee_out, .005) and near(C0.limit_exit(100), .0055) and near(C0.market_exit(100), .006) and near(C0.rest_both(100), .005) and C0.measured is False and all(r['assumed'] for r in C0.table()) and 'מונח' in C0.view()['note'])
rt = [CM.limit_exit(u) for u in (10, 100, 300, 1000, 5000, 10000, 40000)]
check('1b. a larger order costs more: the cost rises with the size, between the recorded sizes and past the largest one', all(b > a for a, b in zip(rt[:-1], rt[1:])) and near(CM.slippage(100), .0003) and .0003 < CM.slippage(300) < .0008 and near(CM.slippage(40000), .006) and CM.measured, [round(x * 100, 4) for x in rt])
check('1c. an order that rests at its price pays the fee only; one that takes the market pays the slippage too', near(CM.round_trip(1000, 'limit', 'limit'), .005) and near(CM.round_trip(1000, 'market', 'limit'), .0058) and near(CM.round_trip(1000, 'market', 'market'), .0066))
st = dict(fees=[.002, .003], costs=[dict(mode='live', fee_rate=x) for x in (.0016, .0018, .0017, .0030, .0017)])
b1 = CO.build(tempfile.mkdtemp(), live_state=st); b2 = CO.build(tempfile.mkdtemp(), live_state=dict(fees=[.002, .003])); b3 = CO.build(tempfile.mkdtemp())
check('1d. the fee is what the account really paid (the median of its fills), else what the exchange declares, else 0.25%', near(b1.fee_in, .0017) and 'מילויים' in b1.fee_src and near(b2.fee_in, .002) and b2.fee_src == 'הבורסה' and near(b3.fee_in, .0025) and b3.measured is False)
ev = dict(exchanges=[dict(exchange='cex', days=9, rows=5000, sizes=[dict(usd=10., median_bp=1.5, p90_bp=4., too_deep_pct=0.), dict(usd=100., median_bp=2., p90_bp=5., too_deep_pct=0.), dict(usd=1000., median_bp=6., p90_bp=15., too_deep_pct=1.), dict(usd=10000., median_bp=40., p90_bp=90., too_deep_pct=70.)])])
b4 = CO.build(tempfile.mkdtemp(), exec_view=ev); v4 = b4.view(); b5 = CO.from_view(json.loads(json.dumps(v4)))
check('1e. the slippage is the recorded order book\'s (a size the book was too thin for in most recordings is left out), and it survives a save and a load', b4.measured and near(b4.slippage(1000), .0006) and 10000. not in b4.slip and near(b5.limit_exit(1000), b4.limit_exit(1000)) and b5.measured and v4['days_recorded'] == 9)
au = CO.audit(C0); names = {(r['module'], r['name']) for r in au['rows']}
check('1f. the audit lists the old fixed costs beside the measured one, and the old modules were not edited', ('tfengine.py', 'COST_RT') in names and ('missed.py', 'NEED') in names and len(au['rows']) >= 10 and len(au['fixed_targets']) == 5 and next(r for r in au['rows'] if r['name'] == 'COST_RT' and r['module'] == 'tfengine.py')['fixed_pct'] == .6)
check('1g. the bar is the super engine\'s own rule for the number of things tried', all(ME.t_required(n) == SUA.t_required(n) for n in (2, 9, 25, 224, 276, 5000)))

# ---------------------------------------------------------------- 2. steps 1-3 on arrays, against a plain recomputation
rng = np.random.default_rng(11); n = 6000; a = .012; up = rng.uniform(.5 * a, 1.5 * a, n); body = rng.normal(0, .004, n); body = np.minimum(body, up - 1e-9); fe, he = 4000, 5500
def plain(up, body, fe, he, cl, cm):
    cand = np.unique(np.percentile(up[:fe], ME.QP)); cand = cand[cand > 0]; tq = ME.t_required(len(cand)); best = None
    for p in cand:
        x = np.array([(p - cl) if u > p else (b - cm) for u, b in zip(up[:fe], body[:fe])]); lb = x.mean() - tq * x.std(ddof=1) / math.sqrt(len(x))
        if best is None or lb > best[0]: best = (lb, p, x.mean())
    lb, p, mf = best; xh = np.array([(p - cl) if u > p else (b - cm) for u, b in zip(up[fe:he], body[fe:he])]); return p, lb, mf, xh.mean(), xh.mean() / (xh.std(ddof=1) / math.sqrt(len(xh))), len(cand)
p_, lb_, mf_, mh_, th_, nc_ = plain(up, body, fe, he, C0.limit_exit(100), C0.market_exit(100)); R = ME.real_open(up, body, fe, he, C0, 100., 3.0)
check('2a. step 3: the percentage chosen in the fit period, its lower bound there, and its mean and t in the hold period equal a plain loop over the candles',
      near(R['p'], round(p_ * 100, 4)) and near(R['fit']['lower_bound'], round(lb_ * 100, 4)) and near(R['fit']['mean_net'], round(mf_ * 100, 4)) and near(R['hold']['mean_net'], round(mh_ * 100, 4)) and near(R['hold']['t'], round(th_, 2)) and R['candidates'] == nc_, (R['p'], R['fit'], R['hold']))
check('2b. the percentage is one of the fit period\'s own quantiles: nothing was handed in from outside', any(near(R['p'], round(float(q) * 100, 4)) for q in np.percentile(up[:fe], ME.QP)) and 'p' not in ME.real_open.__code__.co_varnames[:ME.real_open.__code__.co_argcount])
check('2c. with a clear edge the verdict is alive and the percentage is realizable; the hit rate and the cost for this size are given', R['verdict'] == 'חי' and R['realizable'] == R['p'] and R['hit_pct'] is not None and near(R['cost_pct'], .55) and R['assumed'] is True and R['hold']['n'] == 1500)
Z = CO.Costs(0., 'אפס', {10: 0., 100: 0., 1000: 0., 10000: 0.}); R1 = ME.real_open(up, body, fe, he, Z, 100., 3.0); R2 = ME.real_open(up * 2, body * 2, fe, he, Z, 100., 3.0)
check('2d. a market that moves twice as much gives twice the percentage (no fixed number is hiding anywhere)', near(R2['p'], 2 * R1['p'], 1e-3) and near(R2['hold']['mean_net'], 2 * R1['hold']['mean_net'], 1e-3) and near(R2['hold']['t'], R1['hold']['t']), (R1['p'], R2['p']))
BIG = CO.Costs(.011, 'עמלה גדולה'); R3 = ME.real_open(up, body, fe, he, BIG, 100., 3.0)
check('2e. a fee above the moves themselves (1.1% a side against rises of 0.6%-1.8%): the answer is None and the verdict is dead, not a smaller number', R3['realizable'] is None and R3['verdict'] == 'מת' and R3['hold']['mean_net'] < 0 and 'אין אחוז בר-מימוש' in R3['why'], R3['why'])
flat = rng.normal(0, .004, n); upf = np.abs(rng.normal(0, .003, n)) + np.maximum(flat, 0); R4 = ME.real_open(upf, flat, fe, he, C0, 100., 3.0)
check('2f. a market with no edge after the cost: None', R4['realizable'] is None and R4['verdict'] in ('מת', 'לא הוכרע'), (R4['verdict'], R4['hold']))
R5 = ME.real_open(up[:60], body[:60], 40, 60, C0, 100., 3.0); R6 = ME.real_open(up, body, fe, he, C0, 100., 3.0, width=50)
check('2g. too few candles is "not decided", never alive; overlapping windows count as the windows that do not overlap (6,000 windows 50 wide are 120 samples)', R5['verdict'] == 'לא הוכרע' and R5['realizable'] is None and near(R6['fit']['n_eff'], 80.) and near(R6['hold']['n_eff'], 30.) and R6['hold']['t'] < R['hold']['t'] / 3 and R6['hold']['se'] > 1.4 * R['hold']['se'])
up2 = up.copy(); body2 = body.copy(); up2[he:] *= 9; body2[he:] -= .5
check('2h. what lies after the hold period (the vault, the future) changes nothing', ME.real_open(up2, body2, fe, he, C0, 100., 3.0) == R)
A = dict(o=np.full(n, 100.), up=up, down=-np.abs(rng.normal(0, .005, n)), body=body, rng=up + .003, c=100 * (1 + body)); G = ME.gross(A, None, he); N = ME.net(A, C0, 100., he); RC = ME.recurring(A, C0, 100., he)
check('2i. step 1 is gross (no cost in it) and step 2 is the same distribution moved down by the cost of this order size', near(G['up']['p50'], round(float(np.percentile(up[:he], 50)) * 100, 4)) and G['n'] == he and near(N['up_after_cost']['p50'], round((float(np.percentile(up[:he], 50)) - .0055) * 100, 4), 1e-4)
      and near(N['up_beats_cost_pct'], round(float((up[:he] > .0055).mean()) * 100, 2)) and N['cost_limit_exit_pct'] == .55 and N['assumed'] is True)
check('2j. the percentages reached again and again, with no target forced: the rise 90% of the candles reached is their 10th percentile', [r['reached_by_pct'] for r in RC] == [50, 80, 90, 95] and near(RC[2]['up'], round(float(np.percentile(up[:he], 10)) * 100, 4)) and near(RC[2]['up_net'], round((float(np.percentile(up[:he], 10)) - .0055) * 100, 4)) and RC[0]['up'] > RC[3]['up'])
HT = ME.hit_table(A, C0, 100., he); row = HT[len(HT) // 2]; pp = row['p'] / 100
check('2k. the hit table: for each measured percentage, how often it was reached and what selling there (or else at the close) made', near(row['hit_pct'], round(float((up[:he] > pp).mean()) * 100, 2), .05) and all(HT[i]['hit_pct'] >= HT[i + 1]['hit_pct'] for i in range(len(HT) - 1)))

# ---------------------------------------------------------------- 3. the pull-back entry, minute by minute
mo = np.array([100., 100., 100., 99.2, 99.4, 99.3, 100., 100., 100.]); mh = np.array([100., 100., 100.2, 103., 99.5, 99.45, 100.4, 100.4, 100.1]); ml = np.array([99.8, 99.6, 99.3, 98., 99.2, 99.1, 99.9, 99.95, 99.9])
fill, mx = ME._pull(np.array([0, 6]), np.array([6, 9]), mo, mh, ml, np.array([.005, .01, .03]))
check('3a. a buy limit 1% under the open is filled in the first minute that trades under it (minute 3), and the high of THAT minute (103) is not counted: only later minutes (99.5)',
      fill.tolist() == [[True, True, False], [False, False, False]] and mx[0, 1] == 99.5 and mx[0, 0] == 103. and np.isnan(mx[0, 2]) and np.isnan(mx[1, 0]))
o_ = np.array([100., 100.]); c_ = np.array([99.3, 100.1]); T4 = lambda x: np.tile(x, (4, 1)) if x.ndim == 2 else np.tile(x, 4)
RP = ME.real_pull(T4(o_), T4(c_), None, T4(fill[:, 1:2]), T4(mx[:, 1:2]), np.array([.01]), 4, 8, Z, 100., 3.0, np.array([.02])); RQ = ME.real_pull(T4(o_), T4(c_), None, T4(fill), T4(mx), np.array([.005, .01, .03]), 4, 8, Z, 100., 3.0, np.array([.004, .02]))
check('3b. so at 1% under the open a 2% target counts as missed although the fill minute printed 103: the trade ends at the close (99.3 / 99 - 1 = +0.303%), and a candle with no fill is no trade (0), not a loss',
      RP['kind'] == 'pull' and RP['fill_pct'] == 50. and RP['hit_of_filled_pct'] == 0. and near(RP['mean_net_per_trade_hold'], .303, 1e-3) and near(RP['hold']['mean_net'], .1515, 1e-3) and RP['verdict'] == 'לא הוכרע' and RP['realizable'] is None and RQ['candidates'] == 6, RP)
e, tt, lo = ME._hit_scan(np.array([0, 6]), np.array([6, 9]), mo, mh, ml, .025, 0); e1, tt1, lo1 = ME._hit_scan(np.array([0, 6]), np.array([6, 9]), mo, mh, ml, .025, 4)
check('3c. the time to a target and the lowest price on the way: reached in minute 3 after a low of 98; entering 4 minutes late misses it', tt.tolist() == [3, -1] and lo[0] == 98. and e[0] == 100. and tt1.tolist() == [-1, -1] and e1[0] == 99.4 and np.isnan(e1[1]))

# ---------------------------------------------------------------- 4. the census of legs
px = np.r_[np.linspace(100, 107, 50), np.linspace(107, 104, 30)[1:], np.linspace(104, 118, 80)[1:], np.linspace(118, 100, 60)[1:], np.linspace(100, 101, 20)[1:], np.linspace(101, 96, 30)[1:], np.linspace(96, 99, 10)[1:]]
Mz = dict(em=1000 + np.arange(len(px), dtype=np.int64), h=px, l=px); L = ME.legs(Mz, .02); BM = ME.big_moves(Mz, CO.Costs(.005, 't', {10: 0., 100: 0.}), 100.)
check('4a. the legs of the market at a 2% reversal: +7%, -2.8%, +13.46%, -18.64% (the 1% bounce inside the fall is under the reversal size and does not cut it)', [round(x['pct'], 2) for x in L[:4]] == [7., -2.8, 13.46, -18.64] and L[0]['t0'] == 1000 and L[0]['t1'] == 1049, [round(x['pct'], 2) for x in L])
r2 = next(r for r in BM['rows'] if r['costs'] == 2); bins = {b['size']: b for b in r2['bins']}
check('4b. counted by size: one rise of 5%-10% and one above 10%, one fall above 10%, at a reversal of two round-trip costs', r2['reversal_pct'] == 2. and bins['5%-10%']['rises'] == 1 and bins['מעל 10%']['rises'] == 1 and bins['מעל 10%']['falls'] == 1 and bins['2%-5%']['falls'] == 1 and r2['legs'] == len(L), bins)
check('4c. the reversal sizes are multiples of the measured cost, not fixed percentages', [r['reversal_pct'] for r in BM['rows']] == [1., 2., 4., 10., 20.] and BM['round_trip_pct'] == 1.)

# ---------------------------------------------------------------- 5. end to end on a store: 28 frames, the vault is not read, the future changes nothing
rng = np.random.default_rng(5); nd = 900; n = nd * 1440; em = int(np.datetime64('2023-01-01', 'm').astype(np.int64)) + np.arange(n, dtype=np.int64); ret = rng.normal(0, .0005, n); hr = (em // 60) % 24
ret = np.where((em % 1440) < 240, np.abs(ret) * .9, ret)                     # every day rises in its first four hours (an edge on the 4-hour and day frames that survives the cost)
c = 30000 * np.exp(np.cumsum(ret - ret.mean() * .6)); o = np.r_[30000., c[:-1]]; h = np.maximum(o, c) * (1 + rng.random(n) * 2e-4); l = np.minimum(o, c) * (1 - rng.random(n) * 2e-4)
tmp = tempfile.mkdtemp(); S = HS.Store(os.path.join(tmp, 'a', 'btc.sqlite')); S.ingest(em, o, h, l, c, np.ones(n), 't'); S.derive(full=True); out = os.path.join(tmp, 'state', 'measure')
SM = ME.run(S, C0, out, log=lambda *a: None); F = SM['frames']
check('5a. all 28 frames are measured, each in its own file under a safe name, in the order gross -> net -> realizable', len(F) == 28 and not [k for k, v in F.items() if 'error' in v] and all(os.path.exists(os.path.join(out, TF.SAFE[k] + '.json')) for k in TF.NAMES) and len(SM['order']) == 3 and SM['bar'] == ME.t_required(SM['cells']),
      [(k, v.get('error')) for k, v in F.items() if 'error' in v][:2])
full = json.load(open(os.path.join(out, 'h4.json'), encoding='utf-8')); last = S.last_min()
check('5b. the last 365 days are in the vault and are not read: fit + hold end a year before the last minute', full['n_vault_unread'] >= 365 * 6 - 2 and full['n_fit'] + full['n_hold'] + full['n_vault_unread'] == full['candles'] and SM['vault_from'] == CX._iso(last + 1 - 365 * 1440) and full['hold_until'] <= SM['vault_from'])
check('5c. each frame carries the three steps: gross quantiles, the net of them at four order sizes, and the proposals with their verdicts', set(full['net']) == {'10', '100', '1000', '10000'} and full['gross']['up']['p50'] > 0 and set(full['real']['open']) == {'10', '100', '1000', '10000'} and set(full['real']['pull']) == {'10', '100', '1000', '10000'}
      and all(x['verdict'] in ME.VERDICTS for x in full['real']['open'].values()) and full['net']['10000']['cost_limit_exit_pct'] > full['net']['10']['cost_limit_exit_pct'] and 'by_year' in full['gross'] and 'by_vol' in full['gross'])
check('5d. the short frames have no realizable percentage here (a minute moves far less than the cost), and that is said in words', F['1m']['realizable'] is False and F['5m']['realizable'] is False and F['1m']['net']['up_beats_cost_pct'] < 1 and all(x['realizable'] is None for x in F['1m']['real']['open'].values()) and 'אין אחוז בר-מימוש' in F['1m']['real']['open']['100']['why'])
rz = ME.realizable(SM, '1m', 250.); rz2 = ME.realizable(SM, '4h', 250.)
check('5e. asking for a frame and an order size: the size is read at the next measured size up (250$ at 1,000$), and no number comes back unless the verdict is alive', rz['best'] is None and rz['size_read_at'] == 1000. and 'אין אחוז בר-מימוש' in rz['why'] and (rz2['best'] is None or rz2['best']['verdict'] == 'חי'))
check('5f. the long frames are also measured on rolling windows with their honest sample size; frames of years stay "not decided"', F['1w']['rolling'] is not None and F['1w']['rolling'].get('n_eff') is not None and F['1w']['rolling']['n_eff'] < 80 and all(x['verdict'] == 'לא הוכרע' for x in F['1M']['real']['open'].values()) and F['1Y']['ok'] is False and 'נרות' in F['1Y']['why'] and not F['8Y'].get('realizable'))
rb = full.get('robust') or {}
check('5g. the sensitivity sweep: other fees, more slippage, order sizes, volatility levels, years, a late entry; how many cells stay positive and the fee at which the result is zero', rb.get('ok') and {c_['kind'] for c_ in rb['cells']} >= {'cost', 'size', 'vol', 'year', 'delay'} and 0 <= rb['passed'] <= rb['of'] and rb['fee_breakeven_side_pct'] is not None and len([c_ for c_ in rb['cells'] if c_['kind'] == 'cost']) == 15)
S2 = HS.Store(os.path.join(tmp, 'b', 'btc.sqlite')); cut = n - 200 * 1440; c2 = c.copy(); c2[cut:] = c2[cut:] * np.linspace(1, 3, n - cut); o2 = np.r_[30000., c2[:-1]]; h2 = h.copy(); l2 = l.copy(); h2[cut:] = np.maximum(o2, c2)[cut:] * 1.0001; l2[cut:] = np.minimum(o2, c2)[cut:] * .9999; S2.ingest(em, o2, h2, l2, c2, np.ones(n), 't'); S2.derive(full=True)
S3 = HS.Store(os.path.join(tmp, 'c', 'btc.sqlite')); S3.ingest(em[:cut], o[:cut], h[:cut], l[:cut], c[:cut], np.ones(cut), 't'); S3.derive(full=True); T = int(em[cut - 1])
key = lambda r: (r['real']['open'], r['gross']['up'], r['n_fit'], r['n_hold'], r.get('robust', {}).get('passed'))
r_a = ME.frame_report(S, '4h', C0, None, T); r_b = ME.frame_report(S2, '4h', C0, None, T); r_c = ME.frame_report(S3, '4h', C0, None, T)
check('5h. a proposal written at a moment T is the same whatever came after T (a different future, or none at all)', key(r_a) == key(r_b) == key(r_c))
MV = SM['moves']
check('5i. the census of legs is part of the run, before the vault only', MV['ok'] and len(MV['rows']) == 5 and MV['rows'][0]['legs'] > MV['rows'][-1]['legs'] and MV['years'] < 1.5)
class Rp:
    def __init__(s): s.st = dict(opens=[]); s.version = '9.9.24'; s.saved = 0; s.clock = lambda: 1.8e9
    def can_open(s): return not any(o.get('version') == s.version for o in s.st['opens'])
    def save(s): s.saved += 1
rp = Rp(); v1 = ME.vault_once(S, SM, rp); v2 = ME.vault_once(S, SM, rp)
check('5j. the vault is scored through the one register the bot has, once per version: a second opening is refused', v1['ok'] and rp.saved == 1 and rp.st['opens'][0]['kind'] == 'measure28' and v2['ok'] is False and 'פעם אחת' in v2['why'] and len(rp.st['opens']) == 1)
g = ME.grade(S, SM)
check('5k. grading a summary against what happened after it was written runs on the candles since then only', g['ok'] and g['since'] == CX._iso(last) and g['rows'] == [] and ME.grade(S, None)['ok'] is False)

# ---------------------------------------------------------------- 5v. the venue: the same pair of orders on CEX.IO's own bid and ask
vem = np.arange(100, 110, dtype=np.int64) * 1                         # two 5-minute candles: minutes 100..104 and 105..109
VV = dict(em=vem, ao=np.array([100., 100.2, 100.4, 101.2, 101., 200., 199., 198., 198.5, 198.]), al=np.array([99.9, 100.1, 100.3, 101., 100.9, 199.5, 197., 197.5, 198., 197.8]),
          bo=np.array([99.9, 100.1, 100.3, 101.1, 100.9, 199.8, 198.8, 197.8, 198.3, 197.8]), bh=np.array([100., 100.3, 101.1, 101.3, 101., 199.9, 198.9, 198.4, 198.6, 198.]), bc=np.array([99.95, 100.2, 101., 101.1, 100.95, 199., 197.9, 198.2, 198.4, 197.9]))
CV = CO.Costs(.0025, 't', {10: 0., 100: 0., 1000: 0., 10000: 0.}); vo = ME.venue_check(VV, '5m', 'open', .01, 0., 100., CV, 100, 110, dict(hold_min=2))
check('5v1. open entry on the venue: bought at the ASK at the open (100), the 1% target is reached when the BID trades at 101 (minute 2: +1% - 0.5% fees); the second candle never reaches it and is sold at the BID at its close (197.9 / 200 - 1 - 0.5%)',
      vo['ok'] and vo['n'] == 2 and vo['fills'] == 2 and vo['hit_pct'] == 50. and near(vo['mean_net'], ((.01 - .005) + (197.9 / 200 - 1 - .005)) / 2 * 100, 1e-3) and vo['enough'] is True and near(vo['spread_p50_pct'], float(np.median(VV['ao'] / VV['bo'] - 1)) * 100, 1e-3), vo)
vp = ME.venue_check(VV, '5m', 'pull', .004, .005, 100., CV, 100, 110, dict(hold_min=2))
check('5v2. pull-back entry on the venue: a resting buy 0.5% under the ask at the open; the first candle never trades there (no trade = 0); the second is filled at 199 in minute 6 and its target (199 * 1.004 = 199.796) must come from a LATER minute: none, so it ends at the bid close',
      vp['ok'] and vp['n'] == 2 and vp['fills'] == 1 and vp['hit_pct'] == 0. and near(vp['mean_net'], (0. + (197.9 / 199. - 1 - .005)) / 2 * 100, 1e-3), vp)
vh = ME.venue_check(dict(VV, em=np.r_[vem[:3], vem[4:]], **{k: np.r_[VV[k][:3], VV[k][4:]] for k in ('ao', 'al', 'bo', 'bh', 'bc')}), '5m', 'open', .01, 0., 100., CV, 100, 110, dict(hold_min=1, venue_cover=.9)); vn = ME.venue_check(None, '5m', 'open', .01, 0., 100., CV, 100, 110)
check('5v3. a candle with a missing minute is not judged (under the cover); a candle whose first minute is missing is never judged; no venue minutes: said, not guessed', (vh.get('n') in (None, 1)) and not vn['ok'] and 'CEX.IO' in vn['why']
      and not ME.venue_check(dict(VV, em=vem + 1), '5m', 'open', .01, 0., 100., CV, 100, 112, dict(hold_min=1, venue_cover=.5)).get('n', 0) > 1, (vh, vn))
xa = dict(realizable=1.2, verdict='חי', p=1.2, hold=dict(mean_net=.4, t=5.)); ME.venue_apply(xa, dict(ok=True, enough=True, mean_net=.15, n=80, t=2.))
xb = dict(realizable=1.2, verdict='חי', p=1.2, hold=dict(mean_net=.4, t=5.), why='x'); ME.venue_apply(xb, dict(ok=True, enough=True, mean_net=-.05, n=80, t=-1.))
xc = dict(realizable=1.2, verdict='חי', p=1.2, hold=dict(mean_net=.4, t=5.)); ME.venue_apply(xc, dict(ok=True, enough=False, mean_net=-.05, n=7)); xd = dict(realizable=1.2, verdict='חי', hold=dict(mean_net=.4)); ME.venue_apply(xd, dict(ok=False, why='אין'))
check('5v4. the lower of the two decides: positive on the venue -> the percent stays and the edge recorded is the lower one; enough candles and not positive -> the percent is withdrawn (back to "interesting", paper only); too few candles -> said, and it stays as judged',
      xa['realizable'] == 1.2 and xa['edge_min'] == .15 and xb['realizable'] is None and xb['realizable_before_venue'] == 1.2 and xb['verdict'] == 'מעניין' and 'CEX.IO' in xb['why'] and xc['realizable'] == 1.2 and 'edge_min' not in xc and 'לא נבדק' in xc['venue_note'] and 'לא נבדק' in xd['venue_note'])
alive0 = [(k, u) for k, v in F.items() for u, x in ((v.get('real') or {}).get('open') or {}).items() if x.get('realizable') is not None]; tv = last + 1 - 365 * 1440; kk = (em >= tv - 500 * 1440) & (em < tv + 100 * 1440)
def with_venue(spread):
    S.con().execute('DELETE FROM alt_day'); S.con().commit(); S.ingest_alt('cex_bid', em[kk], o[kk] * (1 - spread / 2), h[kk] * (1 - spread / 2), l[kk] * (1 - spread / 2), c[kk] * (1 - spread / 2)); S.ingest_alt('cex_ask', em[kk], o[kk] * (1 + spread / 2), h[kk] * (1 + spread / 2), l[kk] * (1 + spread / 2), c[kk] * (1 + spread / 2))
    return ME.frame_report(S, alive0[0][0], C0, None, last)['real']['open'][alive0[0][1]]
x_t = with_venue(.0002) if alive0 else {}; x_w = with_venue(.05) if alive0 else {}
check('5v5. end to end: a frame that passed on the long history is run again on the venue\'s bid and ask in its hold period (never in the vault). A tight spread keeps the percent; a wide one withdraws it', bool(alive0) and 'venue' not in F[alive0[0][0]]['real']['open'][alive0[0][1]]
      and x_t['venue']['ok'] and x_t['venue']['enough'] and x_t['realizable'] is not None and x_t['edge_min'] <= x_t['hold']['mean_net'] and x_t['venue']['to'] == CX._iso(tv)
      and x_w['realizable'] is None and x_w['realizable_before_venue'] == x_t['realizable'] and x_w['verdict'] == 'מעניין', (alive0[:3], x_t.get('venue'), x_w.get('venue')))
S.con().execute('DELETE FROM alt_day'); S.con().commit()
ev_v = SP.evidence(dict(bar=3., frames={'1d': dict(ok=True, real=dict(open={'100': dict(x_t, assumed=True)}))}), '1d', 100.) if alive0 else {}
check('5v6. the stamp reads the LOWER edge (venue or long history)', bool(alive0) and ev_v.get('mean_net') == x_t['edge_min'])

# ---------------------------------------------------------------- 6. the stamp
ev = dict(verdict='חי', realizable=1.2, p=1.2, hit_pct=40., mean_net=.21, t=4.2, t_req=3.85, n=300, n_eff=300, robust=dict(passed=18, of=20, worst_net=-.02), cost_assumed=False, store_ok=True, tf='1d', usd=100.)
s1 = SP.make(ev); s2 = SP.make(dict(ev, t=1.9, verdict='לא הוכרע', realizable=None, mean_net=.05)); s3 = SP.make({}); s4 = SP.make(dict(ev, lessons_against=['L7'])); s5 = SP.make(dict(ev, cost_assumed=True, store_ok=False))
check('6a. the score is the written sum: evidence 40 + edge 20 + robust 18 + sample 10 + quality 10 = 98 -> A, ready', s1['score'] == 98 and s1['grade'] == 'A' and s1['ready'] and s1['parts'] == dict(evidence=40., edge=20., robust=18., sample=10., quality=10.))
check('6b. t under the bar and no realizable percentage: 40 * 1.9 / 3.85 + 0 + 18 + 10 + 10 = 58 -> C, not ready, and the reasons are listed', s2['score'] == 58 and s2['grade'] == 'C' and not s2['ready'] and any('רף' in w for w in s2['why']) and any('בר-מימוש' in w for w in s2['why']))
s6 = SP.make(dict(ev, n=6, n_eff=6))
check('6b2. a high t on 6 independent candles earns no evidence points and no sample points: 0 + 20 + 18 + 0 + 10 = 48 -> C, and the small sample is the reason', s6['parts']['evidence'] == 0. and s6['parts']['sample'] == 0. and s6['score'] == 48 and s6['grade'] == 'C' and not s6['ready'] and any('מדגם קטן' in w for w in s6['why']), s6)
check('6c. nothing measured -> D with score 0; an active lesson against it -> not ready whatever the grade; assumed slippage and an unchecked store cost 10 points', s3['grade'] == 'D' and s3['score'] == 0 and not s3['ready'] and s4['grade'] == 'A' and not s4['ready'] and s5['score'] == 88 and any('מונח' in w for w in s5['why']))
PS = SP.for_plan(SM, store_ok=True, lessons=dict(blocks=[dict(id='L1', sleeve='swing')])); od = SP.for_order(PS, 'swing', 37.); oc = SP.for_order(PS, 'core', 5000.)
check('6d. the plan carries a stamp for every sleeve at every measured size; an order takes its sleeve\'s stamp at its own size (37$ at 100$, 5,000$ at 10,000$)', set(PS['by_sleeve']) >= {'core', 'bid', 'swing', 'harvest', 'lab'} and set(PS['by_sleeve']['core']['by_size']) == {'10', '100', '1000', '10000'}
      and od['size_read_at'] == 100. and oc['size_read_at'] == 10000. and od['lessons_against'] == ['L1'] and oc['lessons_against'] == [] and od['usd'] == 37. and od['tf'] == '1w' and oc['tf'] == '1d')
check('6e. a frame that is not alive can never give a ready stamp', all(not x['ready'] for s in PS['by_sleeve'].values() for x in s['by_size'].values() if x['realizable'] is None) and SP.for_order(None, 'core', 10.)['grade'] == 'D' and SP.for_order(PS, 'nosuch', 10.)['ready'] is False)
src = open(os.path.join(APP, 'stamp.py'), encoding='utf-8').read(); imp = [x.strip() for x in src.splitlines() if x.startswith(('import ', 'from '))]
check('6f. the stamp records and never blocks: standard library only, no order code, and it says so in the plan', imp == ['import time'] and PS['records_only'] is True and not any(w in src.split('"""', 2)[2] for w in ('cexapi', 'import livebot', 'halt', 'pauses')))
ms = open(os.path.join(APP, 'measure.py'), encoding='utf-8').read()
check('6g. measure.py takes its cost from costs.py only and places no order', 'import tf28 as TF, candlex as CX, costs as CO' in ms and not any(w in ms for w in ('COST_RT', 'livebot', 'cexapi', 'urllib', 'FEE =', 'NEED')))
print('FAILED: ' + str(len(fails)) + ': ' + ' | '.join(fails) if fails else 'ALL PASS'); sys.stdout.flush(); os._exit(1 if fails else 0)
