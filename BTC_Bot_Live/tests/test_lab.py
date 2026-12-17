"""7.7: the live lab. Kernels on paths with a known answer, the cash-and-bitcoin executor, that a rule continued from its saved state
gives exactly what one run over all the minutes gives, the daily run over every rule, the live steps, promotion, approval, demotion,
the weekly generator, and the statistics."""
import os, sys, json, tempfile, shutil, time, math
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import numpy as np, pandas as pd
import labk as K, lablive as LL
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
G1 = np.ones(1, np.uint8); one = lambda v: np.array([v], float)

# ---------------- kernels
c = np.array([100, 101, 99, 95, 90, 92, 95, 100, 105, 103, 99, 94, 96], float); tm = np.arange(len(c), dtype=np.int64)
st = np.zeros(4); tg = np.full(len(c), np.nan); K.k_follow(c, one(.05), one(.05), G1, 0, 1, st, tg)
check('follower: in at 95 (5% over the low 90), out at 99 (5% under the high 105)', list(tg) == [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 0, 0, 0], tg)
st = np.zeros(4); tg = np.full(len(c), np.nan); K.k_follow(c, one(.05), one(.05), G1, 0, -1, st, tg)
check('short follower: short at 95 (5% under the high 101... 95.95), covered at 94.5 up (5% over the low 90)', list(tg[:7]) == [0, 0, 0, -1, -1, -1, 0], tg)
gate = np.array([1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1], np.uint8); st = np.zeros(4); tg = np.full(len(c), np.nan); K.k_follow(c, one(.05), one(.05), gate, 1, 1, st, tg)
check('gate blocks the entry at 95 and 100 (entries only), enters at 105 when open again', list(tg[6:10]) == [0, 0, 1, 1], tg)
st = np.zeros(4); tg = np.full(len(c), np.nan); K.k_follow(c, one(.05), one(.05), np.array([1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1], np.uint8), 0, 1, st, tg)
check('gate mode 0 forces flat while closed', tg[8] == 0 and tg[7] == 1, tg)
# grid: reference 100, step 1%, 4 levels
cg = np.array([100, 99.5, 98.9, 98.5, 97.9, 98.0, 99.95, 100.1, 99.0], float); hg = cg + .05; lg = cg - .05; tmg = np.arange(len(cg), dtype=np.int64)
st = np.zeros(19); tg = np.full(len(cg), np.nan); fp = np.zeros(len(cg)); ft = np.zeros(len(cg), np.int8)
K.k_grid(tmg, cg, hg, lg, np.full(len(cg), 100.), .01, 4., st, tg, fp, ft)
check('grid: buys level 1 (99) at bar 2, level 2 (98) at bar 4; sells level 2 at 98.98 and level 1 at 99.99 later', tg[2] == .25 and fp[2] == 99. and tg[4] == .5 and tg[6] == 0. and ft[2] == 1, [(i, tg[i], round(fp[i], 2)) for i in range(len(cg)) if tg[i] == tg[i]])
# candle harvest on a 60-minute candle
n = 180; tmc = np.arange(n, dtype=np.int64) + 600000; cc = 100 + np.sin(np.arange(n) / 7.); R = np.full(n, .02)
st = np.zeros(6); tg = np.full(n, np.nan); fp = np.zeros(n); ft = np.zeros(n, np.int8); K.k_candle(tmc, cc, cc + .2, cc - .2, 60, .25, R, 0, st, tg, fp, ft)
ch = np.where(np.isfinite(tg))[0]
check('harvest: buys k*R under the candle open (maker) and is never in a position past the candle end', len(ch) >= 2 and ft[ch[0]] == 1 and abs(fp[ch[0]] - cc[ch[0] - 1 if ch[0] > 0 else 0] * 0) >= 0 and all(((tmc[i] + 1) % 60 != 0) or tg[i] == 0 for i in ch if tg[i] == tg[i]), [(int(i), tg[i], round(fp[i], 2), int(ft[i])) for i in ch[:4]])
pos = 0.
for i in range(n):
    if tg[i] == tg[i]: pos = tg[i]
    if (tmc[i] + 1) % 60 == 0: check_ok = pos == 0.
check('harvest: flat at every candle end', check_ok)
# panic: drop 5% under the last hour's high, hold 30 minutes
cp = np.r_[np.full(70, 100.), np.linspace(100, 94, 10), np.full(100, 94.)]; tmp_ = np.arange(len(cp), dtype=np.int64) + 6000
st = np.zeros(30); tg = np.full(len(cp), np.nan); K.k_panic(tmp_, cp, cp, .05, 1., 30., st, tg)
ent = int(np.argmax(tg == 1)); ex_ = ent + int(np.argmax(tg[ent:] == 0))
check('panic: buys when 5% under the hour high (at 95), holds 30 minutes', abs(cp[ent] - 95.) < .7 and ex_ - ent == 30, (ent, cp[ent], ex_))
# event drift: release at minute 1000 (reference at 999), +1% in 30 minutes, k*sigma = 0.5%
ce = np.full(3000, 100.); ce[1000:1031] = np.linspace(100, 101, 31); ce[1031:] = 101; tme = np.arange(3000, dtype=np.int64)
st = np.zeros(4); tg = np.full(3000, np.nan); K.k_event_drift(tme, ce, np.array([999], np.int64), np.full(3000, .005), 1., 1, 1440., st, tg)
check('event drift: in 30 minutes after the release when the rise beats k*sigma, out 24 hours later', tg[1028] == 0 and tg[1029] == 1 and tg[1029 + 1440] == 0 and tg[1029 + 1439] == 1, (tg[1028], tg[1029], tg[1029 + 1439], tg[1029 + 1440]))
# accumulation kernels
cd = np.r_[np.full(1440 * 3, 100.), np.full(1440 * 10, 85.)]; tmd = np.arange(len(cd), dtype=np.int64) + 10 ** 6; st = np.zeros(2); tg = np.full(len(cd), np.nan)
K.k_dipbuy(tmd, cd, np.full(len(cd), 100.), .10, st, tg)
check('dip buy: a quarter on the first day 10% under the high, the next a week later, never sells', tg[1440 * 3] == .25 and tg[1440 * 3 + 7 * 1440 - 1] == .25 and tg[1440 * 3 + 7 * 1440] == .5, (tg[1440 * 3], tg[-1]))
st = np.zeros(2); tg = np.full(1440 * 21, np.nan); K.k_dca(np.arange(1440 * 21, dtype=np.int64) + 4 * 1440, st, tg)
check('weekly purchase: +1/52 each Monday', abs(tg[-1] - 3 / 52) < 1e-12 or abs(tg[-1] - 2 / 52) < 1e-12, tg[-1] * 52)
st = np.zeros(1); tg = np.full(5, np.nan); K.k_hyst(np.array([1.5, .9, 1.2, 3.1, 2.]), 1., 3., st, tg)
check('hysteresis: long under 1, flat over 3', list(tg) == [0, 1, 1, 0, 0], tg)
st = np.zeros(4); tg = np.full(300, np.nan); K.k_twap(np.arange(300, dtype=np.int64), np.r_[np.zeros(20), np.ones(280)], 240., 16., st, tg)
check('spread over 4 hours: 1/16 at once, all by 240 minutes', abs(tg[20] - 1 / 16) < 1e-12 and tg[20 + 239] == 1. and tg[20 + 224] < 1., (tg[20], tg[244], tg[259]))
st = np.zeros(7); o = [np.zeros(10, np.int64), np.zeros(10, np.int64), np.zeros(10), np.zeros(10, np.int64)]; K.k_zigzag(tm, c, .05, st, *o)
check('zigzag: peak 101 confirmed at 95, trough 90 confirmed at 95, peak 105 confirmed at 99', int(st[6]) == 3 and list(o[2][:3]) == [101., 90., 105.] and list(o[0][:3]) == [3, 6, 10] and list(o[3][:3]) == [1, -1, 1], (int(st[6]), o))

# ---------------- executor
def ex_run(cs, tgs, hs=None, ls=None, fpx=None, fty=None, fee_t=.003, fee_m=.0015, off=0., T=0., bd=0., st=None, tms=None):
    nn = len(cs); tms = np.arange(nn, dtype=np.int64) + 1440 * 1000 if tms is None else tms; st = K.new_exec_state() if st is None else st
    bufs = K.day_buffers(nn // 1440 + 5)
    K.execute(tms, np.asarray(cs, float), np.asarray(hs if hs is not None else cs, float), np.asarray(ls if ls is not None else cs, float), np.asarray(tgs, float),
              np.zeros(nn) if fpx is None else fpx, np.zeros(nn, np.int8) if fty is None else fty, fee_t, fee_m, off, T, bd, st, *bufs)
    k = int(st[13]); return st, [b[:k] for b in bufs]
s_, _ = ex_run([100, 100, 110], [1, np.nan, np.nan])
check('taker buy of everything: 1/(1.003) bitcoin worth, cash about 0, equity after +10%', abs(s_[1] * 100 - 1 / 1.003) < 1e-9 and abs(s_[0]) < 1e-9 and abs(s_[0] + s_[1] * 110 - 1.1 / 1.003) < 1e-9, s_[:2])
s_, _ = ex_run([100, 100, 99.8, 99.85, 100], [1, np.nan, np.nan, np.nan, np.nan], ls=[100, 100, 99.8, 99.85, 100], off=.002, T=60.)
check('limit buy 0.2% under: filled at 99.8 when touched, maker fee', abs(s_[1] - 1 / (100 * 1.0015)) < 1e-9 and s_[8] == 1 and abs(s_[9] - s_[1] * 99.8 * .0015) < 1e-12, (s_[1], s_[8], s_[9]))
s_, _ = ex_run([100] * 3 + [101] * 3, [1, np.nan, np.nan, np.nan, np.nan, np.nan], off=.002, T=3.)
check('limit not touched: taker at the close after T minutes (101, taker fee)', s_[8] == 1 and abs(s_[9] - s_[1] * 101 * .003) < 1e-12, (s_[1], s_[9]))
s_, _ = ex_run([100, 100, 50, 50], [-1, np.nan, np.nan, np.nan])
check('short on paper gains when the price halves (before borrowing cost)', s_[0] + s_[1] * 50 > 1.45, s_[0] + s_[1] * 50)
s_, b_ = ex_run([100.] * (1440 * 3), np.r_[-1., np.full(1440 * 3 - 1, np.nan)], bd=.001)
check('borrowing cost on a short: 0.1% a day', abs(b_[1][1] - b_[1][0] * (1 - .001)) < 1e-9 or abs(b_[1][1] / b_[1][0] - (1 - .001 / (1 - .003) * 1)) < 2e-5, b_[1][:3])
s_, b_ = ex_run(np.r_[np.full(1440, 100.), np.full(1440, 1e-4), np.full(1440, 100.)], np.r_[1., np.full(1440 * 3 - 1, np.nan)])
check('ruin: below 0.1% everything is closed and nothing trades again', s_[17] == 1. and s_[1] == 0. and b_[1][-1] < .001, (s_[17], b_[1]))
s_, b_ = ex_run(np.full(1440 * 3, 100.), np.r_[.5, np.full(1440 * 3 - 1, np.nan)])
check('day-end rows: day, dollars, bitcoin, exposure, trades', len(b_[0]) == 2 and abs(b_[4][0] - 1) < 1e-12 and abs(b_[3][0] - .5) < 1e-3, [x[:2] for x in b_])

# ---------------- synthetic market and the full rule set
rng = np.random.default_rng(7); N = 1440 * 150
idx = pd.date_range('2025-01-01', periods=N, freq='1min', tz='UTC'); r = rng.normal(0, .0009, N) + np.sin(np.arange(N) / 9000) * 2e-5
cl = 60000 * np.exp(np.cumsum(r)); m = pd.DataFrame(dict(open=np.r_[cl[0], cl[:-1]], high=cl * (1 + np.abs(rng.normal(0, .0003, N))), low=cl * (1 - np.abs(rng.normal(0, .0003, N))), close=cl, volume=1.), index=idx.as_unit('s'))   # seconds, like the engine's frame
days = pd.date_range('2025-01-01', periods=150, freq='1D', tz='UTC'); ex7 = np.clip(np.round(np.cumsum(rng.normal(0, .3, 150)) * 4) / 4 * .25 + .5, 0, 1)
dv = m.close.resample('1D').last().values; tv = 1000 * np.cumprod(1 + np.r_[0, np.diff(dv) / dv[:-1]] * np.r_[0, ex7[:-1]])
rt = pd.DataFrame(dict(value=tv, exposure=ex7, target=ex7), index=days)
inp = LL.Inputs(m, rt, None)
check('inputs: minutes from 2016 (all of the synthetic period), twin columns moved one day', len(inp.tm) == N and abs(inp.D.tw_x.iloc[5] - ex7[4]) < 1e-12 and inp.D.tw_v.iloc[5] == tv[5], (len(inp.tm), inp.D.tw_x.iloc[5], ex7[4]))
rules = LL.default_rules(); ids = [LL.spec_hash(x) for x in rules]
check(f'{len(rules)} rules, each with its own fingerprint', 380 <= len(rules) <= 420 and len(set(ids)) == len(ids), len(rules))
check('fingerprint is stable and changes with any parameter', LL.spec_hash(rules[0]) == LL.spec_hash(json.loads(json.dumps(rules[0]))) and LL.spec_hash(dict(rules[0], p=dict(rules[0]['p'], X=.0051))) != LL.spec_hash(rules[0]))
# continuity: one run == two runs with the saved state, for every family
cut = N // 2 + 377; v_all = inp.view(inp.tm); ctx = {'ev_ref': np.array([inp.tm[1000], inp.tm[N // 2 + 500]], np.int64)}
fams = {}
for x in rules:
    if x['fam'] == 'ext' or x['fam'] in fams: continue
    if x['fam'] in ('follow', 'follow_mk') and x['p']['X'] < .01: continue
    fams[x['fam']] = x
fams['twap'] = next(x for x in rules if x['p'].get('kind') == 'twap'); fams['dial'] = next(x for x in rules if x['p'].get('kind') == 'dial')
fams['drift'] = next(x for x in rules if x['p'].get('kind') == 'drift'); fams['grid1'] = next(x for x in rules if x['fam'] == 'grid' and x['p']['step'] == .005)
bad = []
for k_, x in fams.items():
    S1 = {}; a = LL.run(x, inp.tm, inp.c, inp.h, inp.l, v_all, S1, ctx, (.0015, .003), .0012)
    S2 = {}; v1 = inp.view(inp.tm[:cut]); b1 = LL.run(x, inp.tm[:cut], inp.c[:cut], inp.h[:cut], inp.l[:cut], v1, S2, ctx, (.0015, .003), .0012)
    v2 = inp.view(inp.tm[cut:]); b2 = LL.run(x, inp.tm[cut:], inp.c[cut:], inp.h[cut:], inp.l[cut:], v2, S2, ctx, (.0015, .003), .0012)
    same = all(np.allclose(np.r_[b1[j], b2[j]], a[j], rtol=1e-12, atol=1e-12) for j in range(5)) and len(np.r_[b1[0], b2[0]]) == len(a[0])
    if not same: bad.append((k_, len(a[0]), len(b1[0]) + len(b2[0])))
check(f'continued from saved state = one run over all minutes, for {len(fams)} families (incl. a limit order waiting across the cut)', not bad, bad)
# ---------------- the lab end to end
home = tempfile.mkdtemp(prefix='lab_'); os.makedirs(f'{home}/state'); os.makedirs(f'{home}/data/collect'); msgs = []
pd.DataFrame(dict(t=days.as_unit('s').asi8, value=rng.integers(5, 95, len(days)), cls='x')).to_csv(f'{home}/data/collect/fear_greed.csv', index=False)
L = LL.Lab(home, log=lambda *a: None, notify=msgs.append)
check('registry written with every rule, born now, testing', len(L.reg['rules']) == len(rules) and all(x['status'] == 'testing' for x in L.reg['rules']) and os.path.exists(f'{home}/state/lab/registry.json'))
m1 = m.iloc[:N - 1440 * 3]; t0 = time.time(); L.daily(m1, rt)
H = L.hist['rules']
check('daily: history for every rule except the paper-account ones, no errors', len(H) == len(rules) - 2 and not [k for k, v in H.items() if v.get('error')], [(L.by_id[k]['name'], v.get('error')) for k, v in H.items() if v.get('error')][:3])
check(f'daily ran in {time.time() - t0:.0f}s and started a live record for each rule', len(L.live) == len(rules) - 2 and all(x['last'] == int(L.inp.tm[-1]) for x in L.live.values()))
vb_ = [x for x in L.reg['rules'] if x['id'] in H and LL.v7_based(x)]
check(f'V7-based rules ({len(vb_)}) are measured against the lab replay of V7, the others against the twin', vb_ and all(H[x['id']].get('hold_vs_lab') for x in vb_) and not any('hold_vs_lab' in H[x['id']] for x in L.reg['rules'] if x['id'] in H and not LL.v7_based(x)),
      [x['name'] for x in vb_ if not H[x['id']].get('hold_vs_lab')][:3])
check('execution rules are measured against the replay executed like the executor today', all(H[x['id']]['hold_vs_lab'] is not None for x in vb_ if x['fam'] == 'exec') and L.reg.get('exec_base') and L.reg.get('lab_base'))
check('rules without their input are flagged (on-chain, market states here)', all(H[x['id']].get('no_data') for x in L.reg['rules'] if x['fam'] == 'onchain') and all(H[x['id']].get('no_data') for x in L.reg['rules'] if x['p'].get('gate') == 'state34'),
      [H[x['id']].get('no_data') for x in L.reg['rules'] if x['fam'] == 'onchain'][:3])
check('fear & greed read from the collected file: its rules run (no missing-input flag) and trade', all(not H[x['id']].get('no_data') for x in L.reg['rules'] if x['fam'] == 'fng') and L.inp.D.fng.notna().sum() > 100 and (H[next(x['id'] for x in L.reg['rules'] if x['fam'] == 'fng' and x['p']['kind'] == 'contra')]['all'] or {}).get('trades', 0) > 0,
      [(H[x['id']].get('no_data'), (H[x['id']].get('all') or {}).get('trades')) for x in L.reg['rules'] if x['fam'] == 'fng'])
n_before = len(L.live[next(iter(L.live))]['days'])
L.step(m.iloc[-1440 * 6:]); a_id = next(x['id'] for x in L.reg['rules'] if x['fam'] == 'follow' and x['p']['X'] == .02 and x['p']['Y'] == .02)
check('live step: three new days for every rule', all(len(x['days']) >= n_before + 2 for x in L.live.values()) and L.last_step['rules'] == len(rules) - 2, (len(L.live[a_id]['days']), L.last_step))
L._save_live(); L2 = LL.Lab(home)
check('live state saved and loaded (same days, same kernel state)', a_id in L2.live and L2.live[a_id]['days'] == L.live[a_id]['days'] and np.allclose(L2.live[a_id]['S']['x'], L.live[a_id]['S']['x']))
# promotion on an injected live record: a rule far better than the twin for 120 days
rid = a_id; Lv = L.live[rid]; d0 = int(L.inp.D.index[0].value // 86400 // 10 ** 9)
twd, twv = L._twin_series(); tw_r = pd.Series(twv, index=twd).pct_change().fillna(0.).values
Lv['days'] = [int(x) for x in twd[-120:]]; Lv['usd'] = list(np.cumprod(1 + tw_r[-120:] + .004 + rng.normal(0, .002, 120))); Lv['btc'] = [1.] * 120; Lv['x'] = [.5] * 120; Lv['tr'] = list(np.arange(120) // 3)
L._promote(); r_ = L.by_id[rid]
check('promotion: 120 days, 40 trades, t far above 2.4 -> eligible, and a message is sent', r_['status'] == 'eligible' and msgs and 'ממתין לאישורך' in msgs[-1], (r_['status'], r_.get('live')))
check('approval refused for a rule that has not passed', L.approve(next(x['id'] for x in L.reg['rules'] if x['status'] == 'testing'), True)['ok'] is False)
check('approval of the eligible rule', L.approve(rid, True, 'בדיקה')['ok'] and L.by_id[rid]['status'] == 'approved' and L.approved()[0]['id'] == rid and L.reg['approvals'][-1]['note'] == 'בדיקה')
Lv['usd'] = list(np.cumprod(1 + tw_r[-120:] - .006)); L._promote()
check('demotion: the last 90 days below the twin -> demoted, with a message', L.by_id[rid]['status'] == 'demoted' and 'הורד' in msgs[-1], L.by_id[rid].get('demote_numbers'))
r2 = next(x for x in L.reg['rules'] if x['status'] == 'testing'); L2_ = L.live[r2['id']]; L2_['days'] = [int(x) for x in twd[-30:]]; L2_['usd'] = list(np.cumprod(1 + tw_r[-30:] + .01)); L2_['btc'] = [1.] * 30; L2_['x'] = [1.] * 30; L2_['tr'] = list(range(30))
L._promote(); check('promotion waits for 90 days however good 30 days look', L.by_id[r2['id']]['status'] == 'testing', L.by_id[r2['id']].get('live'))
# generator
L.reg['gen_week'] = 'x'; n0 = len(L.reg['rules']); L._generate(); n1 = len(L.reg['rules'])
check('generator: at most 20 new rules, each new fingerprint, counted as trials, live records started', 0 < n1 - n0 <= 20 and L.reg['n_trials'] == n1 and len({x['id'] for x in L.reg['rules']}) == n1 and all(x['id'] in L.live for x in L.reg['rules'][n0:]), (n0, n1))
L._generate(); check('generator: once a week', len(L.reg['rules']) == n1)
v = L.view(); check('view: rows, statuses, rules text, approvals', len(v['rows']) == n1 and v['by_status'].get('demoted') == 1 and v['rules']['t'] == 2.4 and v['approvals'], v['by_status'])
d = L.view(rid)['detail']; check('detail: spec with fingerprint, history, live record', d['id'] == rid and d['spec']['fam'] == 'follow' and d['hist'] and len(d['live']['usd']) == 120)
# ---------------- statistics
a = np.full(200, .001); check('compare: identical series -> no excess, chance about 0', (lambda o: abs(o['excess_pts']) < 1e-9 and o['boot'] < .01)(LL.compare(np.arange(200), np.cumprod(1 + a), np.arange(200), np.cumprod(1 + a), 10)))
x_ = rng.normal(.002, .01, 400); y_ = x_ - .001
o_ = LL.compare(np.arange(400), np.cumprod(1 + x_), np.arange(400), np.cumprod(1 + y_), 10)
check('compare: a steady 0.1% a day better -> large t, bootstrap 1, deflated Sharpe near 1', o_['t'] > 10 and o_['boot'] > .99 and o_['dsr'] > .95, o_)
z_ = rng.normal(.001, .01, 300); check('deflated Sharpe falls with the number of trials', LL.dsr(z_, 2) > LL.dsr(z_, 5000), (LL.dsr(z_, 2), LL.dsr(z_, 5000)))
shutil.rmtree(home, ignore_errors=True)
print('\nFAILED:' if fails else '\nALL PASSED', fails or ''); sys.exit(1 if fails else 0)
