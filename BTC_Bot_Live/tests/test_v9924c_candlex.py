"""9.9.24: what a candle did inside (app/candlex.py), on the example the upgrade was asked for, written here minute by minute:
an hour that opens at 80,000 and ends at 60,000. Its four 15-minute children: a low at 72,000; a low at 70,000; a rise to 76,000
(closing at 75,500); and the fourth, which falls to 65,000, rises to 73,000 and falls to 60,000. By hand:
    the hour: the high (80,000) is printed in minute 0, the low (60,000) in minute 59, so the high came first; open -> low = -25.00%
    the fourth child's three real legs: 75,500 -> 65,000 = -13.907%;  65,000 -> 73,000 = +12.308%;  73,000 -> 60,000 = -17.808%
Held here: those numbers; the children as stored and as built; 5 minutes and 1 minute nest, 10 minutes do not and are anchored and
marked; the same candle comes out of every layer; a tie inside one minute is '?' unless seconds were recorded; the order is measured
and not taken from the colour; any window, any moment in all 28 frames; the sequence statistics look only at closed children.
Synthetic minutes only: no internet, no keys, no real orders."""
import os, sys, gzip, tempfile
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import tf28 as TF, histstore as HS, candlex as CX, pathwin as PW
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def near(a, b, tol=5e-4): return a is not None and abs(a - b) <= tol

# ---------------------------------------------------------------- the hour, minute by minute (the close of each minute; a minute opens at the close before it)
T0 = int(np.datetime64('2026-03-10T14:00', 'm').astype(np.int64)); ANCH = {-1: 80000., 0: 79500., 12: 72000., 14: 73000., 25: 70000., 29: 71500., 40: 76000., 44: 75500., 49: 65000., 54: 73000., 59: 60000.}
ks = sorted(ANCH); close = np.round(np.interp(np.arange(60), ks, [ANCH[k] for k in ks]), 2); opn = np.r_[80000., close[:-1]]; hi = np.maximum(opn, close); lo = np.minimum(opn, close); em = T0 + np.arange(60, dtype=np.int64)
pre = T0 - 120 + np.arange(120, dtype=np.int64); post = T0 + 60 + np.arange(120, dtype=np.int64)       # two quiet hours before and after, inside the hour's range
tmp = tempfile.mkdtemp(); S = HS.Store(os.path.join(tmp, 'data', 'hist', 'btc.sqlite'))
S.ingest(np.r_[pre, em, post], np.r_[np.full(120, 80000.), opn, np.full(120, 60000.)], np.r_[np.full(120, 80000.), hi, np.full(120, 60000.)], np.r_[np.full(120, 80000.), lo, np.full(120, 60000.)], np.r_[np.full(120, 80000.), close, np.full(120, 60000.)], np.ones(300), 'test')
S.derive(full=True); H = int(TF.cid(np.array([T0]), '1h')[0]); row = S.one('1h', H); s = CX.structure(row)

check('1a. the hour: open 80,000, high 80,000 in minute 0, low 60,000 in minute 59, so the high came first', row['o'] == 80000. and row['h'] == 80000. and row['l'] == 60000. and row['ih'] == T0 and row['il'] == T0 + 59 and s['first'] == 'high' and s['tie'] is False and s['basis'] == 'דקות')
check('1b. open -> low = -25.00%; nothing above the open; the three real legs are open -> high (0), high -> low (-25%), low -> close (0)', s['down'] == -25. and s['up'] == 0. and [l['pct'] for l in s['legs']] == [0., -25., 0.] and s['body'] == -25. and s['high_pos'] == 0. and near(s['low_pos'], 59 / 60), s['legs'])
check('1c. inside it, measured: the largest rise from a price already printed is 65,000 -> 73,000 (+12.308%), and the deepest fall is the whole -25%', near(s['rise_inside'], 12.3077) and near(s['fall_inside'], 25.), (s['rise_inside'], s['fall_inside']))

# ---------------------------------------------------------------- 2. parent -> its four 15-minute children
D = CX.decompose(S, '1h', H, ladder=['15m', '5m', '1m'], depth=3, pick=[[4], 'all', None]); ch = D['children']
check('2a. four stored children that nest; their lows and highs are the ones in the story', D['nested'] and D['child'] == '15m' and len(ch) == 4 and [c['s']['l'] for c in ch] == [72000., 70000., 71500., 60000.] and [c['s']['h'] for c in ch] == [80000., 73000., 76000., 75500.] and ch[2]['s']['c'] == 75500.)
check('2b. each child from the parent\'s open: the lows stand at -10%, -12.5%, -10.625%, -25%; the third child\'s high at -5%', [c['from_parent_open']['l'] for c in ch] == [-10., -12.5, -10.625, -25.] and ch[2]['from_parent_open']['h'] == -5. and ch[3]['from_parent_open']['o'] == -5.625)
check('2c. who made what: the first child holds the parent\'s high, the fourth its low; new lows in the first, second and fourth; the third made neither',
      [c['made_high'] for c in ch] == [True, False, False, False] and [c['made_low'] for c in ch] == [False, False, False, True] and [c['new_low'] for c in ch] == [True, True, False, True] and not any(c['new_high'] for c in ch) and D['code'] == 'DHl Dl U DL', D['code'])
c4 = ch[3]; p4 = c4['sub']['path']; legs4 = [l['pct'] for l in p4['legs']]
check('2d. the fourth child, read from its minutes: 75,500 -> 65,000 = -13.907%, 65,000 -> 73,000 = +12.308%, 73,000 -> 60,000 = -17.808%',
      c4['picked'] and len(legs4) == 3 and near(legs4[0], -13.9073) and near(legs4[1], 12.3077) and near(legs4[2], -17.8082) and [q['px'] for q in p4['points']] == [75500., 65000., 73000., 60000.] and p4['points'][0].get('also') == 'high' and p4['points'][-1].get('also') == 'close', legs4)
check('2e. and in which minute each turn was printed: the low of 65,000 in minute 49, the peak of 73,000 in minute 54, the low of 60,000 in minute 59', [q['t'] - T0 for q in p4['points']] == [45, 49, 54, 59] and c4['sub']['s']['first'] == 'high')
check('2f. only the child that was asked for (the fourth) is opened further', [('sub' in c) for c in ch] == [False, False, False, True])

# ---------------------------------------------------------------- 3. inside the fourth: 5 minutes and 1 minute nest; 10 minutes do not
sub = c4['sub']; k5 = sub['children']; C4 = int(TF.cid(np.array([T0 + 45]), '15m')[0])
check('3a. the fourth child\'s three 5-minute children: lows 65,000 / 65,000 / 60,000 and highs 75,500 / 73,000 / 73,000; the first made its high, the third its low', sub['nested'] and sub['child'] == '5m' and [k['s']['l'] for k in k5] == [65000., 65000., 60000.] and [k['s']['h'] for k in k5] == [75500., 73000., 73000.]
      and [k['made_high'] for k in k5] == [True, False, False] and [k['made_low'] for k in k5] == [False, False, True] and sub['code'] == 'DHl U DL', sub['code'])
k1 = k5[0]['sub']
check('3b. and their minutes (the third layer): five one-minute children each, read as stored', all('sub' in k for k in k5) and k1['nested'] and k1['child'] == '1m' and len(k1['children']) == 5 and k1['children'][4]['s']['l'] == 65000. and k1['children'][4]['made_low'] and k1['children'][0]['s']['first'] == '?')
D10 = CX.decompose(S, '15m', C4, ladder=['10m', '5m'], depth=2, pick='all'); k10 = D10['children']
check('3c. 10 minutes do not nest in 15: the children are built from the parent\'s own open, marked nested = False, and the last one is marked partial (5 minutes)',
      D10['nested'] is False and len(k10) == 2 and [k['s']['t0'] - T0 for k in k10] == [45, 55] and [k['s']['t1'] - T0 for k in k10] == [55, 60] and [k['partial'] for k in k10] == [False, True] and k10[0]['s']['l'] == 65000. and k10[0]['s']['h'] == 75500. and k10[1]['s']['l'] == 60000.)
check('3d. the calendar\'s own 10-minute candles would have cut that quarter of an hour differently (14:40-14:50, 14:50-15:00): that is why they are not used as its children',
      not TF.nests('15m', '10m') and int(TF.bounds('10m', TF.cid(np.array([T0 + 45]), '10m'))[0][0]) == T0 + 40 and k10[0]['sub']['nested'] is False and len(k10[0]['sub']['children']) == 2)
m4 = CX.minutes(S, T0 + 45, T0 + 60); r4 = S.one('15m', C4); from1 = CX.path_rows(m4, r4, 1); from5 = CX.path_rows(S.bars('5m', T0 + 45, T0 + 60, limit=None), r4, 1)
check('3e. the same path comes out of the 5-minute layer and of the 1-minute layer', [(q['t'], q['px'], q['kind']) for q in from1['points']] == [(q['t'], q['px'], q['kind']) for q in from5['points']] and [l['pct'] for l in from5['legs']] == legs4)
same = all(TF.merge(S.bars(c, T0, T0 + 60, limit=None), '1h')[f][0] == row[f] for c in ('5m', '10m', '15m', '30m') for f in ('o', 'h', 'l', 'c', 'ih', 'il', 'lbh', 'hbl', 'dd_in', 'ru_in', 'vs'))
check('3f. and the hour itself is the same hour, field by field, whether it is built from 5, 10, 15 or 30 minutes', same)

# ---------------------------------------------------------------- 4. the hour's own path, deeper and deeper
P1 = CX.path(S, '1h', H, depth=1); P2 = CX.path(S, '1h', H, depth=2); P3 = CX.path(S, '1h', H, depth=3); px = lambda P: [q['px'] for q in P['points']]
check('4a. depth 1: the largest counter-move inside the fall is the 65,000 -> 73,000 rise: 80,000 -> 65,000 -> 73,000 -> 60,000', px(P1) == [80000., 65000., 73000., 60000.] and P1['read_from'] == '1m' and P1['known'], px(P1))
check('4b. depth 2 adds the 70,000 -> 76,000 rise before it', px(P2) == [80000., 70000., 76000., 65000., 73000., 60000.], px(P2))
check('4c. depth 3 is the whole story as it was told: 72,000, then 70,000, up to 76,000, down to 65,000, up to 73,000, down to 60,000', px(P3) == [80000., 72000., 73000., 70000., 76000., 65000., 73000., 60000.] and [q['t'] - T0 for q in P3['points']] == [0, 12, 14, 25, 40, 49, 54, 59], px(P3))
check('4d. no percentage was chosen to find those turns', 'min_pct' not in open(os.path.join(APP, 'candlex.py'), encoding='utf-8').read() and near(P3['legs'][0]['pct'], -10.) and near(P3['legs'][3]['pct'], 8.5714))

# ---------------------------------------------------------------- 5. the order is measured, not taken from the colour; a tie is not guessed
g_em = T0 + 600 + np.arange(5, dtype=np.int64); g_c = np.array([104., 101., 97., 99., 100.5]); g_o = np.r_[100., g_c[:-1]]; S.ingest(g_em, g_o, np.maximum(g_o, g_c), np.minimum(g_o, g_c), g_c, np.ones(5), 'test'); S.derive()
g = S.one('5m', int(TF.cid(g_em[:1], '5m')[0])); gs = CX.structure(g); old = PW.path_points(np.array([g['o']]), np.array([g['h']]), np.array([g['l']]), np.array([g['c']]))
check('5a. a green candle that made its HIGH first: measured as high first; the old walk (low first because it closed up) had it the other way round', gs['colour'] == 'up' and gs['first'] == 'high' and [l['pct'] for l in gs['legs']] == [4., round((97 / 104 - 1) * 100, 4), round((100.5 / 97 - 1) * 100, 4)] and old.tolist() == [100., 97., 104., 100.5], gs['legs'])
t_em = np.array([T0 + 700], np.int64); S.ingest(t_em, [100.], [103.], [96.], [101.], [1.], 'test'); S.derive(); tr = CX.row_of(S, '1m', int(t_em[0])); ts = CX.structure(tr); tp = CX.path(S, '1m', int(t_em[0]))
check('5b. inside one minute the order of the high and the low is not known: \'?\', both orders are given, and no path is drawn', ts['first'] == '?' and ts['legs'] is None and len(ts['legs_if_high_first']) == 3 and len(ts['legs_if_low_first']) == 3 and tp['known'] is False and tp['legs'] == [] and 'ends' in tp)
rec = os.path.join(tmp, 'rec'); os.makedirs(os.path.join(rec, 'bitstamp')); day = str(np.datetime64(int(t_em[0]), 'm').astype('datetime64[D]')); t_s = int(t_em[0]) * 60
with gzip.open(os.path.join(rec, 'bitstamp', f'{day}_trades1s.csv.gz'), 'wt') as f: f.write('t,o,h,l,c,v\n' + f'{t_s + 5},100,100,96,97,1\n{t_s + 30},97,103,97,102,1\n{t_s + 50},102,102,101,101,1\n')
ts2 = CX.structure(tr, rec)
check('5c. unless that minute\'s seconds were recorded: then the low (second 5) is known to have come before the high (second 30)', CX.sec_order(rec, int(t_em[0])) == 'low' and ts2['first'] == 'low' and ts2['basis'] == 'שניות מוקלטות' and CX.sec_order(rec, int(t_em[0]) + 1) is None and CX.sec_order(None, int(t_em[0])) is None)
f_em = np.array([T0 + 705], np.int64); S.ingest(f_em, [100.], [100.], [100.], [100.], [0.], 'test'); S.derive(); fs = CX.structure(CX.row_of(S, '1m', int(f_em[0])))
check('5d. a flat minute has nothing to order; an empty candle says only that it is empty', fs['first'] == 'high' and fs['basis'] == 'נר שטוח' and CX.structure(dict(o=5., h=5., l=5., c=5., n=0, t0=0, t1=60, ih=-1, il=-1, tie=0)).get('empty') is True)

# ---------------------------------------------------------------- 6. any window, any anchor, one moment in all 28 frames
w = CX.window(S, T0 + 20, T0 + 50); m = (em >= T0 + 20) & (em < T0 + 50)
check('6a. the candle of any span of minutes (14:20-14:50 is no calendar candle): open, high, low, close and the order inside, from the minutes', w['o'] == opn[20] and w['h'] == hi[m].max() == 76000. and w['l'] == lo[m].min() == 65000. and w['c'] == close[49] and w['ih'] == T0 + 40 and w['il'] == T0 + 49 and w['n'] == 30 and CX.structure(w)['first'] == 'high')
big = CX.window(S, T0 - 90, T0 + 150); pc = CX.pieces(S, T0 - 90, T0 + 150)
check('6b. a long window is put together from the fewest stored candles (minutes at the ends, whole hours between) and is the same candle', big['o'] == 80000. and big['l'] == 60000. and big['ih'] == T0 - 90 and big['il'] == T0 + 59 and big['n'] == 240 and len(pc['o']) == 30 + 3 + 30 and near(big['ru_in'] * 100, 12.3077))
A = CX.anchored(S, T0 + 7, T0 + 60, 20)
check('6c. candles of any length from any start (20 minutes from 14:07): 14:07, 14:27, 14:47 (the last one 13 minutes)', A['t0'].tolist() == [T0 + 7, T0 + 27, T0 + 47] and A['t1'].tolist() == [T0 + 27, T0 + 47, T0 + 60] and A['o'][0] == opn[7] and A['l'].tolist() == [lo[7:27].min(), lo[27:47].min(), 60000.] and A['n'].tolist() == [20, 20, 13])
cmp_ = CX.compare(S, T0 + 50); r = {x['tf']: x for x in cmp_['rows']}
check('6d. one moment (14:50) in all 28 frames, each candle only as far as that minute: the hour so far has high 80,000, low 65,000, the high first', len(cmp_['rows']) == 28 and cmp_['px'] == close[50] and r['1h']['h'] == 80000. and r['1h']['l'] == 65000. and r['1h']['first'] == 'high' and near(r['1h']['elapsed'], 51 / 60)
      and r['15m']['o'] == 75500. and r['15m']['l'] == 65000. and r['5m']['t0'] == T0 + 50 and r['1m']['first'] == '?' and r['1d']['minutes'] == 120 + 51 and r['8Y']['l'] == 65000.)
check('6e. nothing after that minute is in it (the 60,000 low came later); frames that agree are counted: the three that began at 14:50 are rising, the other 25 are below their open', all(x['l'] >= 65000. for x in cmp_['rows'] if not x.get('empty')) and cmp_['agree']['of'] == 28 and cmp_['agree']['below_open'] == 25 and cmp_['agree']['above_open'] == 3 and cmp_['agree']['high_first'] == 25 and cmp_['agree']['unknown'] == 3
      and [x['tf'] for x in cmp_['rows'] if x['from_open'] > 0] == ['1m', '5m', '10m'], cmp_['agree'])
check('6f. the last stored minute is the default moment', CX.compare(S)['t'] == S.last_min())

# ---------------------------------------------------------------- 7. sequences, wicks, context: counted over a whole frame, and only from what is closed
rng = np.random.default_rng(3); n = 300 * 1440; e2 = int(np.datetime64('2024-01-01', 'm').astype(np.int64)) + np.arange(n, dtype=np.int64); ret = rng.normal(0, .0006, n)
hr = (e2 // 60) % 2 == 0; q = (e2 % 60) // 15; ret = np.where(hr & (q == 0), np.abs(ret), ret); ret = np.where(hr & (q > 0), np.abs(ret) * .6, ret)      # in every even hour the first quarter rises and so does the rest
c2 = 40000 * np.exp(np.cumsum(ret)); o2 = np.r_[40000., c2[:-1]]; h2 = np.maximum(o2, c2) * (1 + rng.random(n) * 3e-4); l2 = np.minimum(o2, c2) * (1 - rng.random(n) * 3e-4)
S2 = HS.Store(os.path.join(tmp, 's2', 'btc.sqlite')); S2.ingest(e2, o2, h2, l2, c2, np.ones(n), 'test'); S2.derive(full=True)
P = S2.frame('1h'); C = S2.frame('15m'); q1 = CX.seq_stats(P, C, '1h', '15m', 1); rows = {x['pattern']: x for x in q1['rows']}; up_rows = [x for k, x in rows.items() if k.startswith('U')]
check('7a. after a first quarter that rose, the rest of the hour rose far more often than after one that fell (the series was built that way), and every whole hour is counted once',
      q1['ok'] and q1['parents'] == 300 * 24 and sum(x['n'] for x in q1['rows']) <= q1['parents'] and min(x['rest_close_up_pct'] for x in up_rows) > 70 and max(x['rest_close_up_pct'] for k, x in rows.items() if k.startswith('D')) < 60 and sum(q1['high_in_child']) == q1['parents'], {k: (x['n'], x['rest_close_up_pct']) for k, x in rows.items()})
C3 = {k: v.copy() for k, v in C.items()}; later = ((C3['t0'] % 60) // 15) >= 2; C3['h'][later] *= 1.5; C3['c'][later] *= 1.4; q1b = CX.seq_stats(P, C3, '1h', '15m', 1); q2 = CX.seq_stats(P, C, '1h', '15m', 2)
check('7b. the pattern is made of closed children only: changing what the third and fourth quarters did moves no hour to another pattern', {x['pattern']: x['n'] for x in q1b['rows']} == {x['pattern']: x['n'] for x in q1['rows']} and q1b['rows'][0]['rest_high'] != q1['rows'][0]['rest_high'])
check('7c. two children seen: the patterns have two marks, and the high was "already made" more often than with one', all(len(x['pattern'].split()) == 2 for x in q2['rows']) and q2['parents'] == q1['parents'] and np.average([x['high_already_made_pct'] for x in q2['rows']], weights=[x['n'] for x in q2['rows']]) > np.average([x['high_already_made_pct'] for x in q1['rows']], weights=[x['n'] for x in q1['rows']]))
check('7d. a frame that does not nest has no fixed sequence of children, and says so', CX.seq_stats(S2.frame('15m'), S2.frame('10m'), '15m', '10m', 1)['ok'] is False)
W = CX.wick_stats(P, '1h'); A = CX.arrays(P); kn = A['first'] != 0
check('7e. wicks and the order of the ends over the frame: the shares add up, and "green = low first" is checked against the minutes, not assumed', W['ok'] and W['n'] == 7200 and W['green'] + W['red'] + W['flat'] == 7200 and W['first']['high_first'] + W['first']['low_first'] + W['first']['unknown'] == 7200
      and near(W['first']['colour_rule_right_pct'], float((((A['first'] == -1) & (A['body'] > 0)) | ((A['first'] == 1) & (A['body'] < 0))).sum() / (kn & (A['body'] != 0)).sum() * 100), .01) and 50 < W['first']['colour_rule_right_pct'] < 100 and sum(W['high_pos_hist']) == int(kn.sum()), W['first'])
i = 100; lg = (A['leg1'][i], A['leg2'][i], A['leg3'][i]); e1, e2_ = (A['h'][i], A['l'][i]) if A['first'][i] == 1 else (A['l'][i], A['h'][i])
check('7f. the three real legs of a candle multiply back to its open -> close', abs((1 + lg[0]) * (1 + lg[1]) * (1 + lg[2]) - A['c'][i] / A['o'][i]) < 1e-12 and lg[0] == e1 / A['o'][i] - 1 and lg[1] == e2_ / e1 - 1)
X = CX.context_stats(P, 5, '1h'); cs = X['cases']
check('7g. a candle against the five before it: above their highs, below their lows or inside, and each candle is in exactly one case', X['ok'] and cs['closed_above_prev_highs']['n'] + cs['closed_below_prev_lows']['n'] + cs['inside']['n'] == X['n'] == 7200 - 6 and cs['wider_than_prev']['n'] + cs['narrower_than_prev']['n'] == X['n'])
out = os.path.join(tmp, 'state', 'candlex'); B = CX.build(S2, out)
check('7h. build writes one file per frame under safe names (m1 and mo1 apart) and a summary of all 28; frames with too few candles are marked "not decided"', len(B['frames']) == 28 and not any('error' in v for v in B['frames'].values()) and all(os.path.exists(os.path.join(out, TF.SAFE[nm] + '.json')) for nm in TF.NAMES)
      and os.path.exists(os.path.join(out, 'summary.json')) and B['frames']['1Y']['verdict'] == 'לא הוכרע' and B['frames']['1h']['verdict'] == 'נמדד' and B['frames']['1m']['high_first_pct'] is None and B['frames']['1h']['colour_rule_right_pct'] == W['first']['colour_rule_right_pct'], [k for k, v in B['frames'].items() if 'error' in v][:3])
src = open(os.path.join(APP, 'candlex.py'), encoding='utf-8').read()
check('7i. candlex places no order, opens no socket and takes no order from a candle\'s colour', not any(w in src for w in ('livebot', 'cexapi', 'urllib', 'socket')) and 'path_points' not in src)
print('FAILED: ' + str(len(fails)) + ': ' + ' | '.join(fails) if fails else 'ALL PASS'); sys.stdout.flush(); os._exit(1 if fails else 0)
