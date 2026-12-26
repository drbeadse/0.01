"""tests of batch CM (b_cm.py, b_cm_core.py): python3 -B tests_b/test_cm.py [group ...]. Synthetic data only.
  l2        on L2 worlds (PW, W0) the statistics, the conditions and the family test equal L2's own functions (l2_c2_frames, l2_c1_gates, l2_c2_gates)
  opens     with the minute's own open the kernels equal slow reference code; entry lag 2 and 1, dropped events, events without a control yet, the
            control two days late
  leaks     what may not move an earlier value does not (L1, L2, L10, the closed labels), and a resting buy fills and reaches by L4 and L5
  shuffle   the shuffled minutes: exact probabilities on made candles, no change where the order does not matter, blocks of permutations
  inputs    sigma-hat, T20 and T12 from a small store; missing minutes; the Binance splice; a cut cache file of lib stops the step days
  census    'one child holds the whole counter-move' against candlex.decompose; the table of a short store against tf28's rows
  rule      the pass rules part by part, at their limits
  spreads   the half-spread of CMR's floor
  whole     the steps tests and finish on made day sums: the family of Holm, the words of the log, the counts, one outcome per arm
  verdicts  every branch of the outcome functions, the S3 rule, the floor, removed days, the family test's p-values
  batch     the arms of 2.9, the seeds of 2.8, the bars of power.csv, S3 only where it is declared, the refusals"""
import sys; sys.dont_write_bytecode = True
import contextlib, json, math, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bt import check, group, end, raises, folder, lib, R
import numpy as np
import b_cm as B, b_cm_core as C, v12_worlds as VW

F, FR, G, K, P2 = C.F, C.FR, C.G, C.K, C.FR.P
same = lambda a, b, tol=0.: bool(np.array_equal(np.isnan(a := np.asarray(a, float)), np.isnan(b := np.asarray(b, float))) and np.nanmax(np.abs(a - b), initial=0.) <= tol)
ALL = np.ones(C.ND, bool)


# ------------------------------------------------------------------ the statistics of L2 (what L2.C and L2.P sized)
def l2():
    for name, wt, cell, w in (('PW', P2.W_PW, 5, 3), ('W0', P2.W_W0, 0, 1)):
        lc, lh, ll, tr = P2.minute_path('CMR', wt, cell, w, F.NDW); hv, st = F.daily_inputs(C.W.hourly_rv5(lc, FR.ND2), lc[1439::1440]); a = dict(FR.cmq(lc, lh, ll, hv, st, np.random.default_rng(1), w)); b = FR.cmr(lc, lh, ll, hv, st, np.random.default_rng(1), w)
        n = C.ND * 1440; P = dict(lo=np.r_[0., lc[:n - 1]], lh=lh[:n], ll=ll[:n], lc=lc[:n]); hv, st = hv[:C.ND], st[:C.ND]; ep, ml = C.runs(st); fl = max(10., 2. * ml); e = F.episodes(st)
        check(f'{name}: episodes and their mean length', min(ep.values()) == e[0] and abs(ml - e[1]) < 1e-12 and [ep[k] for k in (('S1i', 'up'), ('S1i', 'down'), ('S2', 'up'), ('S2', 'down'))] == list(FR.episode_counts(st)))
        ser = C.cmq_series(P, hv, st, F.CMQ_L); q = C.cmq_family(ser, fl, ALL, 1); check(f'{name}: CMQ equals l2_c2_frames.cmq', all(same(q[k], a['CMQ_' + k]) for k in ('m', 'v', 'ph', 'C', 'block')), q['m'][:, 0, 0].tolist()); check(f'{name}: the dispersion equals L2\'s', same(q['disp'][:, 2], a['CMQ_disp'][:, 3], 1e-12) and same(q['disp'][:, 0], a['CMQ_disp'][:, 0], 1e-12))
        ev = {h: C.cmr_events(P, hv, st, h) for h in F.CMR_L}; arms = [C.cmr_arm(ev[h], s) for h, s in F.CMR_ARMS]; r = C.cmr_family(arms, fl, ALL, 3); check(f'{name}: CMR, every event once, equals l2_c2_frames.ratio_family', all(same(r[k], b['CME_' + k]) for k in ('m', 'v', 'ph', 'C', 'block', 'x')), r['m'][:, 0].tolist())
        d = C.cmr_daily(arms, fl, ALL, 3); check(f'{name}: the daily average equals l2_c2_frames.cmr', all(same(d[k], b['CMR_' + k]) for k in ('m', 'v', 'ph', 'C', 'block', 'x'))); check(f'{name}: window tables give the same standard errors', np.allclose([B.daily_se(x, C.SCR) ** 2 for x in arms], d['v'], rtol=1e-9) and np.allclose([B.window_rows('CMR', x, ALL)['screen']['se'] ** 2 for x in arms], r['v'], rtol=1e-9) and np.allclose([[y['S3']['est'], y['S1i']['est']] for y in (B.window_rows('CMQ', x, ALL) for x in ser)], q['m'][:, 0, [3, 1]], rtol=1e-9)); check(f'{name}: dropped events equal L2\'s', same([x['drop'][C.SCR].sum() for x in arms], b['CMR_drop']))
        x = C.losses(*F.candle_depths(*F.hour_blocks(lc[:n], lh[:n], ll[:n]), 12), np.sqrt(hv) * math.sqrt(.5), st, 12, 24, C.A17, C.A18, F.REFIT, F.TAUS); y = F.cmq_losses(*F.candle_depths(*F.hour_blocks(lc[:n], lh[:n], ll[:n]), 12), np.sqrt(hv) * math.sqrt(.5), st, 12, C.A17, C.A18, F.REFIT, F.TAUS); check(f'{name}: the losses written for any start grid equal cmq_losses at 24 starts a day', same(x, y))
        if name == 'W0':                                                               # S3 only kills: other minutes there move S3's own means and nothing else
            i = C.AE * 1440; X = {k: v.copy() for k, v in P.items()}; [X[k].__setitem__(slice(i, None), X[k][i:] * 1.5) for k in X]; q2 = C.cmq_family(C.cmq_series(X, hv, st, F.CMQ_L), fl, ALL, 1); r2 = C.cmr_family([C.cmr_arm(ev2[h], s) for ev2 in [{h: C.cmr_events(X, hv, st, h) for h in F.CMR_L}] for h, s in F.CMR_ARMS], fl, ALL, 3); w = [0, 1, 2, 4]
            check('S3 minutes change the means of S3 alone', all(same(y[k], z[k]) for y, z in ((q, q2), (r, r2)) for k in ('v', 'ph', 'C', 'block', 'zk')) and same(q['m'][..., w], q2['m'][..., w]) and same(r['m'][..., w], r2['m'][..., w]) and not same(r['m'], r2['m']) and not same(q['m'], q2['m']))
        # the conditions and the t of the pass rule, and the family test, against the classes that made power.csv
        for fam, z, A, mem in (('CMQ', q, a, (0, 1)), ('CMR', r, {k.replace('CME', 'CMR'): v for k, v in b.items() if not k.startswith('CMR_')}, (2, 3))):
            A = {k: np.asarray(v, float)[None] for k, v in A.items()}; A['cells'] = np.zeros(1, np.int64); fa = G.Family(fam, A, np.zeros(1, np.int64), np.zeros(1, np.int64), centred=False); s = fa.at(0.); c, t = fa.conditions(s); c1, t1, s1 = C.gate(fam, z, min(ep.values()))
            check(f'{name}: {fam} conditions and t equal l2_c1_gates.Family', same(t[0], t1) and all(np.array_equal(c[k][0], c1[k]) for k in c)); T = C.family_test(fam, z, s1, mem); side = F.CMR_SIDE if fam == 'CMR' else 1.; rej = K.family_tests((s['M'][:, :, 0] / s['sb']), (z['zk'] * side / s['sb'])[None], np.array([math.sqrt((s['V'][0][np.ix_(mem, mem)] / np.outer(s['sb'][0][list(mem)], s['sb'][0][list(mem)])).sum())]), mem)
            check(f'{name}: {fam} Holm, max-t and pooled as l2_c2_gates.family_tests, Holm p-values agree with the decision', np.array_equal(T['holm_reject'][list(mem)], rej['holm'][0]) and np.array_equal(T['maxt_reject'][list(mem)], rej['maxt'][0]) and T['pooled_reject'] == rej['pooled'][0, 0] and np.array_equal(T['holm'][list(mem)] <= .05, rej['holm'][0]) and not T['holm_reject'][[i for i in range(len(T['p'])) if i not in mem]].any())
            sd = z['zk'].std(0) / s['sb'][0] if fam == 'CMQ' else z['zk'].std(0) / s['sb'][0]; check(f'{name}: {fam} the resampled means have the variance of L2\'s bootstrap', bool((np.abs(sd - 1.) < .08).all()), np.round(sd, 3).tolist())


# ------------------------------------------------------------------ kernels against slow reference code
def toy(nd, seed, gap=True, sig=.03):
    """minutes with gaps between the close and the next open, and some without a trade"""
    g = np.random.default_rng(seed); n = nd * 1440; s = sig / math.sqrt(1440.); a = g.standard_normal(n) * s * .3 * gap; b = g.standard_normal(n) * s; tr = g.random(n) > .05; a[~tr] = 0.; b[~tr] = 0.
    lc = np.cumsum(a + b); lo = lc - b; u, v = np.abs(g.standard_normal((2, n))) * s * .5 * tr; return dict(lo=lo, lc=lc, lh=np.maximum(lo, lc) + u, ll=np.minimum(lo, lc) - v, tr=tr)

def slow_events(P, sig, st, LM, step, a17, a18, nd, last, lag):
    """the text of section 8, candle by candle; {(state, event day, phase): [y less control, bp, sigma_rem, count]}, dropped per state, without a control yet per state"""
    out = {}; drop = np.zeros(2); early = np.zeros(2); past = []; mv = .005; lo, lh, ll, lc = (P[k] for k in ('lo', 'lh', 'll', 'lc'))
    for d in range(a17, nd):
        today = []; s = 0 if st[d] > 0 else 1; T = {}
        for dd, ss, dc, v in past:
            if dd <= d - 2 and ss == s: t = T.setdefault(dc, [0., 0.]); t[0] += v[0]; t[1] += v[1]
        for q in range(1440 // step):
            t0 = d * 1440 + q * step; t1 = t0 + LM
            if t1 > len(lc): break
            end = lc[t1 - 1]; m = np.arange(LM - lag); y = (end - lo[t0 + m + lag]) / (sig[d] * np.sqrt((LM - m - lag) / 1440.))
            for dc in range(10): k = m * 10 // LM == dc; today.append((d, s, dc, (y[k].sum(), float(k.sum()))))
            if d < a18 or (last[d] and t1 > (d + 1) * 1440): continue
            hit = np.flatnonzero(ll[t0:t1] <= lo[t0] + math.log(1 - mv)) if s == 0 else np.flatnonzero(lh[t0:t1] >= lo[t0] + math.log(1 + mv))
            if not len(hit): continue
            tau = int(hit[0])
            if t0 + tau + lag > t1 - 1: drop[s] += 1; continue
            c = T.get(tau * 10 // LM)
            if not c or not c[1]: early[s] += 1; continue
            sr = sig[d] * math.sqrt((LM - tau - lag) / 1440.); v = (end - lo[t0 + tau + lag]) / sr - c[0] / c[1]; e = out.setdefault((s, (t0 + tau + 1) // 1440, t0 % LM // step), np.zeros(4)); e += v, v * sr * 1e4, sr, 1.
        past += today
    return out, drop, early

def opens():
    nd = 16; P = toy(nd, 5); g = np.random.default_rng(6); st = np.repeat(np.where(g.random(nd) > .5, 1, -1), 1); st[:6] = 1, -1, 1, -1, 1, -1; sig = .02 + .02 * g.random(nd); last = np.zeros(nd, bool); last[[10, nd - 1]] = True
    for LM, step, lag in ((60, 5, 2), (60, 5, 1), (240, 60, 2), (1440, 60, 2)):
        Y, Bp, S, N, D, E = C.events(P['lo'], P['lh'], P['ll'], P['lc'], sig, st, LM, step, 1, 5, nd, last, .005, lag); r, dr, ea = slow_events(P, sig, st, LM, step, 1, 5, nd, last, lag); ok = int(N.sum()) == int(sum(v[3] for v in r.values())) > 0
        for (s, d, k), v in r.items(): ok &= bool(np.allclose((Y[s, d, k], Bp[s, d, k], S[s, d, k], N[s, d, k]), v, rtol=0, atol=1e-8))
        check(f'events of {LM} minutes, entry {lag} minutes after the hit, equal the slow code', ok and np.array_equal(D.sum(1), dr) and np.array_equal(E.sum(1), ea), f'{int(N.sum())} events, {dr} dropped')
    # a state that appears for the first time on day 9: its first two days have no control; those events are counted, and every hit is somewhere
    late = np.where(np.arange(nd) < 9, 1, -1); Y, _, _, N, D, E = C.events(P['lo'], P['lh'], P['ll'], P['lc'], sig, late, 240, 60, 1, 5, nd, last, .005, 2); r, dr, ea = slow_events(P, sig, late, 240, 60, 1, 5, nd, last, 2)
    hits = [sum(bool((P['lh'][t:t + 240] >= P['lo'][t] + math.log(1.005)).any()) if late[d] < 0 else bool((P['ll'][t:t + 240] <= P['lo'][t] + math.log(.995)).any()) for q in range(24) for t in [d * 1440 + q * 60] if t + 240 <= nd * 1440 and not (last[d] and t + 240 > (d + 1) * 1440)) for d in range(5, nd)]
    check('a state that appears late: its events of the first two days have no control and are counted, no event is lost without a count', ea[1] > 0 and ea[0] == 0 and np.array_equal(E.sum(1), ea) and E[1, 9:11].sum() == ea[1] == sum(hits[4:6]) - D[1, 9:11].sum() and N.sum() + D.sum() + E.sum() == sum(hits), f'{int(ea[1])} of {sum(hits)} events')
    a = C.cmr_arm((Y, Y * 0, Y * 0, N, D, E), 1); check('and they stand in the table of the arm (window S1i lies later, so none is counted there)', a['early'][9:11].sum() == ea[1] and len(a['early']) == C.ND and B.window_rows('CMR', dict(a, early=np.roll(a['early'], C.A18)), ALL)['S1i']['no_control_yet'] == ea[1] and B.window_rows('CMR', a, ALL)['screen']['no_control_yet'] == 0)
    # the reading 'entry one minute earlier' has its own drop rule: a hit in minute 58 of 60 has an entry at tau + 1 and none at tau + 2
    n = 20 * 1440; X = dict(lo=np.zeros(n), lh=np.zeros(n), ll=np.zeros(n), lc=np.zeros(n)); X['ll'][15 * 1440 + 57], X['ll'][16 * 1440 + 58], X['ll'][17 * 1440 + 59] = [math.log(.9)] * 3; f = lambda lag: C.events(X['lo'], X['lh'], X['ll'], X['lc'], np.full(20, .03), np.ones(20, np.int64), 60, 60, 1, 5, 20, np.zeros(20, bool), .005, lag)
    a, b = f(2), f(1); check('the drop rule follows the entry: tau + 2 > t1 - 1 for the main statistic, tau + 1 > t1 - 1 for the reading one minute earlier', a[3][0].sum(1).tolist()[15:18] == [1., 0., 0.] and a[4][0, 15:18].tolist() == [0., 1., 1.] and b[3][0].sum(1).tolist()[15:19] == [1., 1., 0., 0.] and b[4][0, 15:18].tolist() == [0., 0., 1.])
    q = dict(P, lo=np.r_[0., P['lc'][:-1]]); q['lh'], q['ll'] = np.maximum(q['lh'], q['lo']), np.minimum(q['ll'], q['lo']); a = C.events(q['lo'], q['lh'], q['ll'], q['lc'], sig, st, 60, 5, 1, 5, nd, last, .005, 2); b = F.cmr_events(q['lc'], q['lh'], q['ll'], sig, st, 60, 5, 1, 5, nd, last, .005); check('without gaps they equal cmr_events of L2', all(same(x, y, 1e-9) for x, y in zip(a, b)))
    h = C.blocks(q['lo'], q['lh'], q['ll'], 60); check('without gaps the hourly blocks equal hour_blocks of L2', all(same(x, y) for x, y in zip(h, F.hour_blocks(q['lc'], q['lh'], q['ll']))))
    TF = lib.snap('tf28'); em = C.D0 * 1440 + np.arange(nd * 1440); r = TF.minute_rows(em, *(np.exp(P[k]) for k in ('lo', 'lh', 'll', 'lc')), np.ones(len(em), np.int64), (~P['tr']).astype(np.uint8))
    for size, name in ((240, '4h'), (1440, '1d')): m = TF.merge(r, name); H = C.blocks(P['lo'], P['lh'], P['ll'], 60); dd, ru = F.candle_depths(*H, size // 60); j = np.arange(0, len(H[0]) - size // 60 + 1, size // 60); check(f"with gaps the fall and the rise inside a candle of {size} minutes equal tf28's dd_in and ru_in", same(dd[j], m['dd_in'], 1e-12) and same(ru[j], m['ru_in'], 1e-12))


# ------------------------------------------------------------------ leakage and the fill rules
def leaks():
    nd = 420; P = toy(nd, 9); g = np.random.default_rng(1); st = np.where(np.arange(nd) // 7 % 2 == 0, 1, -1); sig = np.full(nd, .03); last = np.zeros(nd, bool); a17, a18 = 30, 200; cutd = 330
    Q = {k: v.copy() for k, v in P.items()}; i = cutd * 1440; f = 1.02 + g.random(); Q['lo'][i:] *= f; Q['lc'][i:] *= f; Q['lh'][i:] = np.maximum(Q['lo'][i:], Q['lc'][i:]) + .001; Q['ll'][i:] = np.minimum(Q['lo'][i:], Q['lc'][i:]) - .002
    a, b = (C.events(X['lo'], X['lh'], X['ll'], X['lc'], sig, st, 240, 60, a17, a18, nd, last, .005, 2) for X in (P, Q)); check('CMR: minutes from a day on do not change the events decided up to two days before', all(same(x[:, :cutd - 1], y[:, :cutd - 1]) for x, y in zip(a[:4], b[:4])) and not same(a[0], b[0]))
    Z = {k: v.copy() for k, v in P.items()}; j = (cutd - 1) * 1440; [Z[k].__setitem__(slice(j, i), Z[k][j:i] + .5 * np.sin(np.arange(i - j))) for k in ('lo', 'lh', 'll', 'lc')]; z = C.events(Z['lo'], Z['lh'], Z['ll'], Z['lc'], sig, st, 60, 60, a17, a18, nd, last, .005, 2); y = C.events(P['lo'], P['lh'], P['ll'], P['lc'], sig, st, 60, 60, a17, a18, nd, last, .005, 2)
    check('CMR: the control of day d holds candles that started up to d - 2 only', same(z[0][:, cutd], y[0][:, cutd]) and not same(z[0][:, cutd + 1:], y[0][:, cutd + 1:]))
    H, HQ = (C.blocks(X['lo'], X['lh'], X['ll'], 60) for X in (P, Q)); la, lb = (C.losses(*F.candle_depths(*h, 12), sig, st, 12, 24, a17, a18, 30, F.TAUS) for h in (H, HQ)); k = cutd * 24 - 11; check('CMQ: losses of candles that closed before a day do not depend on that day', all(same(x[:k], y[:k]) for x, y in zip(la, lb)) and not same(la[0][k:], lb[0][k:]))
    dd, ru = F.candle_depths(*H, 12); e = dd.copy(); r0 = 320; e[r0 * 24 - 11:r0 * 24] += 1.; x, y = (C.losses(v, ru, sig, st, 12, 24, a17, a18, 30, F.TAUS) for v in (dd, e)); u = np.arange(len(dd)); m = (u >= r0 * 24) & (u < (r0 + 30) * 24) & (st[u // 24] > 0); w = u >= (r0 + 30) * 24; check('CMQ: a refit uses only candles that have closed by then; the next refit knows them', same(x[0][m], y[0][m]) and same(x[1][m], y[1][m]) and m.any() and not same(x[1][w], y[1][w]))
    lc = np.cumsum(g.standard_normal(400)) * .01; c2 = lc.copy(); c2[200] += 5.; a, b = C.t20(lc), C.t20(c2); check('T20 of day d does not know the close of day d, and changes from the next day', np.array_equal(a[:201], b[:201]) and b[201] == 1); a, b = C.t12(lc), C.t12(c2); w = 200 - (200 + 1) % 7; check('T12 changes only from the Monday after a week whose Sunday close changed', np.array_equal(a[:w + 7], b[:w + 7])); s = 199 - (199 + 1) % 7 - 1; c3 = lc.copy(); c3[s] += 5.; b = C.t12(c3); check('T12: the close of the last Sunday counts from Monday on, for the whole week', np.array_equal(a[:s + 1], b[:s + 1]) and (b[s + 1:s + 8] == 1).all())
    d = np.arange(400); check('T12 is constant inside a Monday week and equals its definition', all(C.t12(lc)[i] == (1 if lc[m - 1] > lc[m - 1 - 84] else -1) for i in d[100:] for m in [i - int((np.datetime64('2013-01-01') + i - np.datetime64('2012-12-31')).astype(int)) % 7]) and all(C.t20(lc)[i] == (1 if lc[i - 1] > lc[i - 21] else -1) for i in d[21:]))
    # the resting buy of CMD-Q3 on made candles (1 hour, up state): each case (minute: move of the low or the high from the candle's open)
    def one(low={}, high={}, dead=(), tt=1e-4):
        n = 2 * 1440; X = dict(lo=np.zeros(n), lh=np.zeros(n), ll=np.zeros(n), lc=np.zeros(n), tr=np.ones(n, bool)); X['tr'][[1440 + m for m in dead]] = False
        for m, v in low.items(): X['ll'][1440 + m] = math.log(1 + v)
        for m, v in high.items(): X['lh'][1440 + m] = math.log(1 + v)
        cum = np.linspace(0., 2., 2881)[None]; u, h, f, r, p1, p3 = C.candles(X['lo'], X['lh'], X['ll'], X['lc'], X['tr'], np.full(2, 9e-4), np.array([1, 1]), cum, np.zeros(2, np.int64), 60, 60, 0, 1, 2, np.zeros(2, bool), .005, tt); return int(h[24]), int(f[24]), int(r[24]), p1[24], p3[24]
    b = -.005; up = (1 - .005) * 1.005 * 1.0002 - 1; t = -.005 - 2e-4
    check('a low that only touches the price does not fill (L4), one that trades through does', one({5: b})[:3] == (1, 0, 0) and one({5: t})[:3] == (1, 1, 0)); check('the first minute after placement is t0 + 1 (L12): a low in minute 0 is an event of Q1 but no fill', one({0: t})[:3] == (1, 0, 0) and one({1: t})[:3] == (1, 1, 0))
    check('a minute without a trade never fills', one({5: t}, dead=(5,))[1] == 0); check('the target counts only strictly after the fill minute (L5) and through it', one({5: t}, {5: up})[2] == 0 and one({5: t}, {4: up})[2] == 0 and one({5: t}, {6: up})[2] == 1 and one({5: t}, {6: (1 - .005) * 1.005 - 1})[2] == 0 and one({5: t}, {6: up}, dead=(6,))[2] == 0)
    check('5 bp of trade-through ask for more', one({5: t}, tt=5e-4)[1] == 0 and one({5: -.0056}, tt=5e-4)[1] == 1); p = one({5: t}); v = 9e-4 * 60 / 1440; from scipy.special import erfc; check('the two-barrier benchmark: first passage of a driftless Brownian motion over the minutes that are left', abs(p[3] - erfc(-math.log(.995) / math.sqrt(2 * v))) < 1e-12 and abs(p[4] - erfc((math.log(1.005) + math.log(1.0001)) / math.sqrt(2 * 9e-4 * 54 / 1440))) < 1e-12)


# ------------------------------------------------------------------ shuffled minutes
def shuffle():
    def made(body, wick=0., nd=2, LM=60):
        n = nd * 1440; b, w = np.zeros(n), np.zeros(n); b[:] = np.tile(body, n // LM); w[:] = np.tile(np.broadcast_to(wick, LM), n // LM); lc = np.cumsum(b); lo = lc - b; return dict(lo=lo, lc=lc, lh=np.maximum(lo, lc), ll=np.minimum(lo, lc) - w, tr=np.ones(n, bool))
    run = lambda P, st, LM, step, seed, p0, p1, cmr=False, a17=0, a18=1, nd=2: C.shuffled(P['lo'], P['lh'], P['ll'], P['lc'], P['tr'], np.full(nd, .03), np.asarray(st), LM, step, a17, a18, nd, np.zeros(nd, bool), .005, 1e-4, seed, p0, p1, cmr)
    b, v = np.zeros((2, 60)); b[7] = .02; v[40] = .0062; n = 1500; h, f, r, _ = run(made(b, v), [1, 1], 60, 60, 11, 0, n); k = slice(24, 48); N = 24 * n; p = h[k].sum() / N; q = r[k].sum() / N; se = .5 / math.sqrt(N)
    check('a minute that falls 0.62% and comes back, beside a rise of 2%: hit exactly when it comes first (1/2)', abs(p - .5) < 4 * se, round(p, 4)); w = 1711 / 3540; check('filled and then reached: it comes first but not in the first minute (1711/3540)', abs(q - w) < 4 * se and np.array_equal(f[k], r[k]), round(q, 4)); check('two minutes whose order does not matter always hit', (run(made(np.r_[np.zeros(59), -.0062]), [1, 1], 60, 60, 3, 0, 50)[0][k] == 50).all())
    x, y, z = (run(made(b, v), [1, 1], 60, 60, 11, *c) for c in ((0, 40), (0, 13), (13, 40))); check('blocks of permutations give the same as all at once', all(np.array_equal(x[i], y[i] + z[i]) for i in range(3))); nd = 40; g = np.random.default_rng(3); m = np.repeat(g.standard_normal(nd * 24) * .012, 60) / 60.; lc = np.cumsum(m); P = dict(lo=lc - m, lc=lc, lh=np.maximum(lc, lc - m), ll=np.minimum(lc, lc - m), tr=np.ones(len(m), bool)); st = np.where(np.arange(nd) // 5 % 2 == 0, 1, -1)
    old = C.A22; T = run(P, st, 60, 60, 5, 0, 3, True, 1, 10, nd)[3]; e = C.events(P['lo'], P['lh'], P['ll'], P['lc'], np.full(nd, .03), st, 60, 60, 1, 10, nd, np.zeros(nd, bool), .005, 2); check('CMR on shuffled minutes equals CMR where all minutes of a candle are alike (same control, same entry, same drops)', all(abs(T[p, s, 0, 0] - e[0][s].sum()) < 1e-6 and T[p, s, 0, 1] == e[3][s].sum() > 0 for p in range(3) for s in (0, 1)), [round(e[0][s].sum() / e[3][s].sum(), 4) for s in (0, 1)])
    P = toy(60, 21, gap=False); st = np.where(np.arange(60) // 5 % 2 == 0, 1, -1); h, f, r, T = run(P, st, 240, 60, 5, 0, 60, True, 1, 10, 60); u, a, fi, re, _, _ = C.candles(P['lo'], P['lh'], P['ll'], P['lc'], P['tr'], np.full(60, 9e-4), st, np.linspace(0., 2., 2881)[None], np.zeros(60, np.int64), 240, 60, 1, 10, 60, np.zeros(60, bool), .005, 1e-4); o = u > 0
    check('on a random walk the shuffled rates agree with the real ones', abs(a[o].mean() - h[o].mean() / 60) < .05 and abs(fi[o].mean() - f[o].mean() / 60) < .05 and abs(re[o].mean() - r[o].mean() / 60) < .05, [round(float(v), 3) for v in (a[o].mean(), h[o].mean() / 60, re[o].mean(), r[o].mean() / 60)]); t = T[:, :, 0, 0].sum(1) / T[:, :, 0, 1].sum(1); check('and CMR on them scatters around nothing', abs(t.mean()) < .1 and t.std() > 0, round(float(t.mean()), 4))


# ------------------------------------------------------------------ inputs from a store
def inputs():
    d0 = lib._day('2015-09-01'); nd = 1090; f = folder('store'); M = VW.minutes('PW', VW.words(4), d0, d0 + nd, notrade=.02); hole = slice(700 * 1440 + 500, 700 * 1440 + 530); keep = np.ones(len(M['em']), bool); keep[hole] = False; k = M['em'] >= C.D0 * 1440 + C.A18 * 1440; VW.store(f, {a: v[keep] for a, v in M.items()}, dict(binance=dict({c: M[c][k] * 1.001 for c in 'ohlc'}, em=M['em'][k])), derive=False)
    A = d0 - C.D0; E = A + nd; REG = lib.Register(os.path.join(f, 'reg.jsonl')); key = REG.register('F-DIST', 'test', dict(a=1), ('x',), [B.__file__], prereg=lib.prereg_id('CMQ'), seen=False); old, lib._REG = lib._REG, REG
    with R.synthetic_only(f):
        try:
            P = C.minutes(0, E); check('minutes on the day axis: 30 missing ones carry the close and have no trade', P['missing'] == 30 and P['first'] == A * 1440 and not P['tr'][A * 1440 + 700 * 1440 + 500:A * 1440 + 700 * 1440 + 530].any() and np.ptp(P['lc'][A * 1440 + 700 * 1440 + 499:A * 1440 + 700 * 1440 + 530]) == 0 and same(P['lo'][A * 1440:][keep], np.log(M['o'][keep])) and same(P['ll'][A * 1440:][keep], np.log(M['l'][keep])) and np.array_equal(P['tr'][A * 1440:][keep], M['flag'][keep] == 0))
            X = C.minutes(0, E, 'binance', splice=P, start=C.A18); j = C.A18 * 1440; check('Binance minutes start in 2018 without a jump against the burn-in', X['first'] == j and abs((X['lo'][j] - X['lo'][j - 1]) - (P['lo'][j] - P['lo'][j - 1])) < 1e-12 and np.allclose(np.diff(X['lc'][j:j + 1000]), np.diff(P['lc'][j:j + 1000]), atol=1e-9))
            a, u = C.day_inputs(E + 1, key), C.day_inputs(E + 1, key, 'utc0'); lc = P['lc'][A * 1440:]; z = slice(C.A17, E); e, q = np.full((2, E), np.nan); e[A - 1:] = np.r_[lc[::1440], lc[-1]]; q[A:] = lc[1439::1440]          # the engine's close of a day is the close of the minute stamped 00:00 of the next one
            check('sigma-hat of a day is that of lib at the close before it', np.array_equal(a['hv'][A + 1:E + 1], np.asarray(lib.sigma_hat(lib.daily_close('engine'), lib.har_benchmark(1, 'rv5', True, key=key))[0], float)[1:] ** 2) and a['last'] == E - 1); check('T20 and T12 on the engine closes', np.array_equal(a['t20'][z], C.t20(np.r_[e, 0.])[z]) and np.array_equal(a['t12'][z], C.t12(np.r_[e, 0.])[z]), f"{int((a['t20'][z] != u['t20'][z]).sum())} days differ from the state on the 00:00 closes")
            cut_cache(key)
            hv, st = F.daily_inputs(np.r_[np.full((A, 24), np.nan), C.W.hourly_rv5(lc - lc[0], nd)], q); d = float(np.abs(u['hv'][C.A17:E] / hv[C.A17:E] - 1.).max()); check("on the closes of L2's worlds (the last minute of the UTC day) sigma-hat and T20 equal l2_c1_frames.daily_inputs", d < 1e-9 and np.array_equal(u['t20'][z], st[z]) and u['switch'] < '2018-01-02', f'largest relative difference {d:.1e}, HAR from {u["switch"]}')
        finally: lib._REG = old

def cut_cache(key):
    """a killed run can leave a cut cache/rv5_s2.csv or rv5.csv (lib writes them without a temporary name). The step days stops and names the file. Without the check the
    file with the S3 days, cut inside S3, went unnoticed: the last sigma-hat was carried over the days that were missing"""
    p = os.path.join(lib.CACHE, 'rv5_s2.csv'); good = open(p, 'rb').read(); L = good.splitlines(True); ctx = type('X', (), dict(keys={'CMQ-4h': key}, s3=lambda s, what: contextlib.nullcontext()))(); ae, nd, scr = C.AE, C.ND, C.SCR; E = lib._day('2018-05-31') - C.D0 + 1; said = []; real = C.day_inputs
    C.AE, C.ND, C.SCR = E - 20, E, slice(C.A18, E - 20)                                    # this store ends in 2018: 20 of its days stand for S3
    upto = lambda n: b''.join(x for x in L if x[:3] == b'day' or int(x.split(b',')[0]) < C.D0 + n)
    def go(first, second):                                                               # first: the file without S3 days, second: the one read under the vault
        C.day_inputs = lambda n, k, kind='engine': (open(p, 'wb').write(second if n == E else first), real(n, k, kind))[1]
        try: return B.days(ctx)
        except RuntimeError as e: said.append(str(e)); return None
        finally: C.day_inputs = real
    try:
        whole, a, b = go(good, good), upto(C.AE), upto(E - 1); short = go(a, b); rows = lambda x: x.rindex(b'\n', 0, len(x) - 1) + 1; inside = lambda x: x[:x.index(b',', rows(x)) + 9]
        bad = [go(*x) for x in ((upto(C.AE - 60), good), (upto(C.AE - 1), good), (inside(a), good), (good, upto(E - 19)), (good, upto(E - 2)), (good, inside(b)), (good, L[0]), (good.replace(L[900], b''), good))]
    finally: C.AE, C.ND, C.SCR = ae, nd, scr; open(p, 'wb').write(good)
    check('the step days needs every day up to the last one that it uses, and no more', all(same(whole[k], short[k]) for k in ('hv', 'hv_utc0')) and np.array_equal(whole['t20'], short['t20']))
    check('with a cut RV5 file, the one without S3 days or the one with them, it stops and names the file; it computes nothing', bad == [None] * 8 and len(said) == 8 and all('the file cache/rv5_s2.csv does not hold every day up to 2018-05-' in x for x in said), [x[60:120] for x in said[:5]])

def census():
    """the table of a short store against tf28's rows and candlex.decompose: depths over sigma-hat, counts, and the share of candles in which one child holds the whole
    counter-move (its own fall or rise inside is the parent's)"""
    d0 = lib._day('2017-12-20'); f = folder('census'); VW.store(f, VW.minutes('PW', VW.words(7), d0, d0 + 130, notrade=.02)); g = np.random.default_rng(2); c = R.Ctx(B.BATCH, None, 'W0', 1); c.gates = B.WORLDS['W0'].gates; hv = (.02 + .02 * g.random(C.ND)) ** 2; t = np.zeros(C.ND, np.int64); a = C.A18
    t[a:a + 14], t[a + 20:a + 34] = 1, -1; t[a + 60:a + 63] = 1; c.r = dict(days=dict(hv=hv, t20=t, t12=np.where(np.arange(C.AE) < a + 40, 1, -1)))
    with R.synthetic_only(f):
        rows = B.census(c)['rows']; TF, CX = lib.snap('tf28'), lib.snap('candlex'); s = lib.store(); r = lib.frame28('4h', '2018-01-01', '2018-04-25', log=None); lad = TF.ladder('4h', 3); day = r['t0'] // 1440 - C.D0; pick = lambda n, st, gr: next(x for x in rows if x['frame'] == n and x.get('state') == st and x['direction'] == ('fall inside a rise' if gr > 0 else 'rise inside a fall') and x['group'] == 'S1i')
        for v, col, nm in ((1, 'dd_in', 'fall_inside'), (-1, 'ru_in', 'rise_inside')):
            k = np.flatnonzero(t[day] == v); one = np.zeros(len(lad))
            for i in k:
                T = CX.decompose(s, '4h', int(TF.cid(np.array([r['t0'][i]]), '4h')[0]), depth=3, pick='all'); lev = [T]
                for n in range(len(lad)): lev = [y.get('sub', y) for x in lev for y in x['children']]; one[n] += max(x['s'][nm] for x in lev if not x['s'].get('empty')) >= T['s'][nm] - 5e-5
            x = pick('4h', 'T20', v); z = r[col][k] / np.sqrt(hv[day[k]] / 6.); check(f'census, 4h, {nm}: candles, depths and the child that holds the whole counter-move', x['candles'] == len(k) and x['label'] == lib.VERDICT_EN[TF.sample_verdict(len(k))] and abs(x['depth_over_sigma_q50'] - np.median(z)) < 1e-12 and abs(x['depth_over_sigma_mean'] - z.mean()) < 1e-12 and x['child_frames'] == list(lad) and np.allclose(x['share_inside_one_child'], one / len(k), atol=1e-6), f"{len(k)} candles, {x['share_inside_one_child']}")
        have = {x['frame'] for x in rows}; check('census: every frame of the text, none below the measure of tf28 with numbers, 1Y and longer without any', have == {*B.CENSUS, *B.UNDECIDED} and not any('depth_over_sigma_mean' in x for x in rows if x['label'] == 'undecided' or x['frame'] in B.UNDECIDED)); check('census: T20 is the pairing below a day, T12 from a day on', all((x['reading'] == 'registered pairing') == ((x['state'] == 'T20') == (x['frame'] in B.SHORT_STATE)) for x in rows if x.get('state')) and B.SHORT_STATE[-1] == '12h')


# ------------------------------------------------------------------ outcomes
def verdicts():
    ok = dict(a=True, b=True); v = lambda *a, **k: B.verdict(*a, **k)[0]
    check('CMQ: pass, isolated, fail, inconclusive, not applicable', [v('CMQ', True, ok, 30, False, True), v('CMQ', True, ok, 30, False, False), v('CMQ', True, dict(a=True, b=False), 30, False, True), v('CMQ', True, dict(a=True, b=False), 30, True, True), v('CMQ', True, ok, 29, False, True)] == ['pass', 'isolated', 'fail', 'inconclusive', 'not applicable'])
    check('CMR: estimate below the power gate, windows of opposite sign fail, a proxy that was not validated carries no claim', [v('CMR', False, dict(a=False), 40, False, False), v('CMR', True, dict(a=False), 40, True, True), v('CMR', True, ok, 40, False, True, False), v('CMR', True, dict(a=False), 40, False, True, False), v('CMR', True, ok, 40, False, False), v('CMR', True, ok, 40, False, True), v('CMR', True, ok, 40, False, True, lack='a phase without an event')] == ['estimate', 'fail', 'not applicable', 'fail', 'isolated', 'pass', 'not applicable'])
    check('every outcome has a status of the register', set(B.REG) == {'pass', 'fail', 'isolated', 'not applicable', 'inconclusive', 'estimate'} and set(B.REG.values()) <= set(R.STATUSES) and B.REG['isolated'] == 'failed' and B.REG['pass'] == 'passed')
    d = R.discount(); s = lambda e, se, side=1.: B.s3_check(e, se, side, d); check('the S3 rule: same sign, zero, opposite, opposite by more than one standard error, no event', [(s(*x)['s3'], s(*x)['ok']) for x in ((.1, .2), (0., .2), (-.1, .2), (-.3, .2), (-.3, .2, -1.), (math.nan, math.nan))] == [('same sign', True), ('zero or opposite sign', False), ('zero or opposite sign', False), ('contradicted in S3', False), ('same sign', True), ('S3 kill not applicable', None)]); check('every S3 number stands beside the discount t of L2.C', abs(s(.1, .2)['s3_discount_t'] - 3.680) < 5e-4 and abs(s(.1, .2)['s3_discount_t_newey_west'] - 3.864) < 5e-4)
    w = lambda e, se: B.s3_words(s(e, se)); check('the S3 rule in words says S3 once', [w(*x) for x in ((.3, .2), (-.1, .2), (-.3, .2), (math.nan, math.nan))] == ['S3 same sign', 'S3 zero or opposite sign', 'contradicted in S3', 'S3 kill not applicable'])
    near = lambda *x: s(*x)['s3_within_1se']; m = lambda *x, o='pass': B.s3_near(dict(s(*x), outcome=o)); check('s3_within_1se is yes below one standard error on either side, no from one on, empty without a value; only a pass gets the line', [near(*x) for x in ((.1, .2), (-.1, .2), (-.1, .2, -1.), (.2, .2), (-.2, .2), (.3, .2), (-.3, .2), (0., .2), (math.nan, math.nan), (.1, 0.))] == ['yes', 'yes', 'yes', 'no', 'no', 'no', 'no', 'yes', None, None] and m(.1, .2) == m(-.1, .2, -1.) == 'the S3 mean lies within one standard error of zero' and m(.3, .2) is None and m(math.nan, math.nan) is None and not any(m(.1, .2, o=o) for o in ('fail', 'estimate', 'isolated', 'inconclusive', 'not applicable')))
    q = lambda why, o='fail': B.fail_words(dict(outcome=o, why=why)); say, tail = 'the trend state adds nothing to sigma-hat for counter-move depth at this frame', ' (registered wording for every fail; the Holm test itself was passed)'; full = dict.fromkeys(('Holm at 5%', 'sign in S1i and S2', 'phase consistency (F5)', 'gain of at least 2%', 'the S3 rule'), True); why = lambda *bad: B.verdict('CMQ', True, dict(full, **{k: False for k in bad}), 40, False, True)[1]
    check('a CMQ fail: the parts that are not met, then the registered sentence; the addition about Holm only when nothing but the S3 rule, the hurdle or a floor is not met', all(q(why(*b)) == 'not met: ' + ', '.join(b) + '; ' + say + tail for b in (('the S3 rule',), ('gain of at least 2%',), ('gain of at least 2%', 'the S3 rule'))) and q('not met: the floor in basis points, the floor with 2.2 bp throughout').endswith(tail) and all(q(why(*b)) == 'not met: ' + ', '.join(b) + '; ' + say for b in (('Holm at 5%',), ('Holm at 5%', 'the S3 rule'), ('sign in S1i and S2',), ('phase consistency (F5)', 'gain of at least 2%'))) and not any(q(why('the S3 rule'), o) for o in ('pass', 'isolated', 'inconclusive', 'not applicable')) and q('a look-ahead of one minute is not ruled out: x') is None)
    check('the floor in basis points: twice 2 bp and the half-spread', B.floor_bp(2.2) == 8.4 and B.floor_bp(.5) == 5.)
    # days that TF0 removed: the mean and the standard error of the days that stay
    g = np.random.default_rng(8); x = np.full(C.ND, np.nan); x[C.A18:C.A3] = g.standard_normal(C.A3 - C.A18) + .2; ok_ = np.ones(C.ND, bool); ok_[C.A18 + 365:C.A18 + 730] = False; y = C.masked(x, ok_); z = x[C.SCR][ok_[C.SCR]]; f = F._fill(y); check('a removed year: the mean of the days left, and their standard error', abs(f.mean() - z.mean()) < 1e-12 and abs(f.std() / math.sqrt(len(f)) / (z.std() / math.sqrt(len(z))) - 1.) < 1e-9 and same(C.masked(x, ALL), x)); check('nothing outside the screen span moves', same(y[C.AE:], x[C.AE:]))
    a = dict(Y=g.standard_normal(C.ND), K=np.ones(C.ND), B=np.ones(C.ND), drop=np.zeros(C.ND), early=np.zeros(C.ND), KP=np.ones((4, C.ND)), YP=np.ones((4, C.ND))); w = B.window_rows('CMR', a, ok_); k = ok_[C.SCR]; check('CMR windows leave the removed days out', w['screen']['events'] == k.sum() and abs(w['screen']['est'] - a['Y'][C.SCR][k].mean()) < 1e-12 and w['2019']['events'] == 0 and math.isnan(w['2019']['est'])); q = dict(a, KP=np.vstack([np.ones((3, C.ND)), np.zeros((1, C.ND))])); u = dict(a, KP=np.where(np.arange(C.ND) >= C.A22, 0., np.ones((4, C.ND)))); check('an arm without events in a phase or a window has no test', B.enough(a, ALL) is None and B.enough(q, ALL) == 'a phase without an event' and B.enough(u, ALL) == 'a window without an event')
    est, se = C.ratio(a['Y'][C.SCR], a['K'][C.SCR]); lo, hi = C.ci90(est, se); check('the 90% interval is fixed-b', abs((hi - lo) / 2 / se - C.S.cv(.95)) < 1e-12 and C.S.cv(.95) > 1.645)
    note = 'CMR-4h'; every = {'Holm at 5%': 0, 'the seen bar': 0, 'sign in S1i and S2': 0, 'phase consistency (F5)': 0, 'at least 0.10 sigma_rem': 0, 'the floor in basis points': 0, 'the floor with 2.2 bp throughout': 0, 'the S3 rule': 0}; longest = next(a for a in B.ARMS if a.id == 'CMR-4h R-up'); R._outcome_lines(longest, R.Outcome('failed', note=B.verdict('CMR', True, every, 99, False, False)[1] + '; +0.1234 sigma_rem')); R._outcome_lines(longest, R.Outcome('failed', note='isolated: ' + B.F6_NOTE + '; +0.1234 sigma_rem')); x = [dict(outcome='pass')]; B.strict(x, [dict(outcome='inconclusive')]); R._outcome_lines(longest, R.Outcome('failed', note=x[0]['why'] + '; +0.1234 sigma_rem')); check('the longest notes fit into the register', True)
    st = np.zeros(C.ND, np.int64); st[C.SCR] = np.where(np.arange(C.NSC) // 40 % 2 == 0, 1, -1); r = C.runs(st); check('episodes are cut at the window edge', sum(v for (w_, _), v in r[0].items() if w_ == 'S1i') == math.ceil((C.A22 - C.A18) / 40) and abs(r[1] - C.NSC / math.ceil(C.NSC / 40)) < 1e-9)


    # CMD: day sums, the ratio over whole episodes, and its interval
    c = R.Ctx(B.BATCH, None, None, 1); use = np.zeros((C.AE - C.A17) * 6); use[(C.A18 - C.A17) * 6:(C.A18 - C.A17) * 6 + 12] = 1; y = B.per_day(np.full(len(use), 2.), use > 0, 6); check('day sums of candles stand on the day they start', y[C.A18] == y[C.A18 + 1] == 12. and y.sum() == 24.); i = np.arange(C.A18, C.AE); check('a rate is the ratio of the sums, undefined without candles', B.rate(y, y * 2)(i) == .5 and math.isnan(B.rate(y, y * 0.)(i)) and math.isnan(1. / B.some(0)) and B.some(3) == 3.)


def rule():
    """the pass rules part by part: made statistics that pass, then one element at a time that does not; the outcome names exactly that part"""
    import copy
    ctx = R.Ctx(B.BATCH, None, 'W0', 1); ctx.gates = B.WORLDS['W0'].gates; base = dict(power=B.power(ctx), discount=R.discount()); ep = {(w, a): 30 for w in ('S1i', 'S2') for a in ('up', 'down')}; f = np.array; yes = lambda n: np.ones(n, bool)
    test = lambda n: dict(T=f([5.] * n), p=f([.001] * n), holm=f([.002] * n), holm_reject=yes(n), maxt_p=f([.001] * n), pooled_p=.001)
    cond = lambda n: {k: yes(n) for k in ('windows', 's3', 'neighbour', 'phases', 'hurdle', 'episodes')}
    # CMR: 0.10 sigma_rem, 8.4 bp and t = the seen bar are met exactly
    sg = f([-1., 1., -1., 1.]); bar = base['power']['CMR-4h R-up']['seen_bar']; m = np.tile(f([.1, .12, .08, .05, 0.]), (4, 1)) * sg[:, None]; win = {w: dict(est=.05, se=.2, events=900, days=300, bp=9., dropped=3, no_control_yet=0) for w in (*C.WIN, '2018')}
    X = dict(ep=ep, ml=10., lack=[None] * 4, win=[{w: dict(v, est=v['est'] * g) for w, v in win.items()} for g in sg], r=dict(m=m, v=f([.01 ** 2] * 4), x=np.c_[8.4 * sg, [.01] * 4, [6.] * 4], block=25., ph=np.ones((4, 24, 2))), c=cond(4), t=f([bar] * 4), test=test(4), phases=np.ones((4, 4)), phase_t=np.ones((4, 4)))
    def out(change=lambda x: None, half=2.2, gates=None, **k):
        x = copy.deepcopy(X); change(x); c = R.Ctx(B.BATCH, None, 'W0', 1); c.gates = gates or ctx.gates; return [(y['outcome'], y['why'], y.get('outcome_without_the_s3_rule')) for y in B.cmr_rows(c, dict(base, cmr=x, half=[half] * 4), **k)]
    q = out(); check('CMR: exactly at 0.10 sigma_rem, 8.4 bp, the seen bar and 30 episodes the 4h arms pass, the 1h arms stay estimates', [a[0] for a in q] == ['estimate', 'estimate', 'pass', 'pass'])
    def one(name, change, want='fail', **k): a = out(change, **k)[2:]; ok = all(x[0] == want and (want != 'fail' or x[1] == 'not met: ' + name) for x in a); return ok
    eps = 1e-6
    def small(x): x['r']['m'][:, 0] *= 1 - eps
    def bp(x): x['r']['x'][:, 0] *= 1 - eps
    def t(x): x['t'] = x['t'] * (1 - eps)
    def s3(x): x['r']['m'][:, 3] *= -1
    def none(x): x['r']['m'][:, 3] = np.nan
    def few(x): x['ep'] = dict(x['ep']); x['ep'][('S2', 'down')] = 29
    off = lambda k: (lambda x: x['c'].__setitem__(k, ~x['c'][k])); holm = lambda x: x['test'].__setitem__('holm_reject', ~x['test']['holm_reject'])
    check('CMR: every part alone brings the failure', all((one('Holm at 5%', holm), one('the seen bar', t), one('sign in S1i and S2', off('windows')), one('phase consistency (F5)', off('phases')), one('at least 0.10 sigma_rem', small), one('the floor in basis points, the floor with 2.2 bp throughout', bp), one('the floor in basis points', lambda x: None, half=2.21), one('the floor with 2.2 bp throughout', bp, half=1.), one('the S3 rule', s3)))); check('CMR: no event in S3 is no kill, a failed S3 rule shows the outcome without it', one('', none, 'pass') and all(a[2] == 'pass' for a in out(s3)[2:]))
    check('CMR: 29 episodes are not applicable, no support from the neighbour is isolated, a proxy that was not validated is no claim', one('', few, 'not applicable') and one('', off('neighbour'), 'isolated') and one('', lambda x: None, 'not applicable', gates=B.WORLDS['PW-gates'].gates)); check('L2\'s own hurdle flag does not decide the floor (the measured half-spread does)', one('', off('hurdle'), 'pass'))
    check('CMR: a pass needs both floors, a reading beside asks for one', one('', bp, 'pass', half=1., floors=('measured',)) and one('', lambda x: None, 'pass', half=2.21, floors=('fixed',)))
    # a pass has to hold with T20 from the 00:00 closes too; nothing else changes
    x = B.strict([dict(outcome=a, why='') for a in ('pass', 'pass', 'pass', 'isolated', 'estimate', 'fail', 'inconclusive')], [dict(outcome=a) for a in ('pass', 'fail', 'not applicable', 'fail', 'pass', 'pass', 'pass')])
    check('a pass that the 00:00 closes do not repeat is a fail; no other outcome moves, none gets better', [a['outcome'] for a in x] == ['pass', 'fail', 'fail', 'isolated', 'estimate', 'fail', 'inconclusive'] and 'look-ahead of one minute' in x[1]['why'] and x[0]['why'] == '')
    # CMQ
    w = {k: dict(est=.01, se=.02, g=.03, g_se=.01, days=300) for k in (*C.WIN, '2018')}; Y = dict(ep=ep, ml=10., win=[copy.deepcopy(w), copy.deepcopy(w)], r=dict(v=np.full((2, 3), 1e-4), disp=np.full((2, 3), .5), block=25.), c=cond(2), t=f([3., 3.]), test=test(2), phases=np.ones((2, 12)), phase_t=np.ones((2, 12)))
    def cmq(change=lambda x: None): x = copy.deepcopy(Y); change(x); return [(y['outcome'], y['why'], y['outcome_without_the_s3_rule']) for y in B.cmq_rows(ctx, dict(base, cmq=x))]
    def put(k, v): return lambda x: [a[k].__setitem__('est', v) for a in x['win']]
    fail = lambda name, ch: all(a[0] == 'fail' and a[1] == 'not met: ' + name for a in cmq(ch)); check('CMQ: passes, and every part alone brings the failure', all(a[0] == 'pass' for a in cmq()) and fail('Holm at 5%', holm) and fail('sign in S1i and S2', off('windows')) and fail('phase consistency (F5)', off('phases')) and fail('gain of at least 2%', off('hurdle')) and fail('the S3 rule', put('S3', -.01)) and fail('the S3 rule', put('S3', 0.)))
    check('CMQ: opposite windows, few episodes, no neighbour, no value in S3', [cmq(a)[0][0] for a in (put('S2', -.01), few, off('neighbour'), put('S3', math.nan))] == ['inconclusive', 'not applicable', 'isolated', 'pass'] and all(a[2] == 'pass' for a in cmq(put('S3', -.01)))); check('CMQ without a closed candle of a state is not applicable', [a['outcome'] for a in B.cmq_rows(ctx, dict(base, cmq=None))] == ['not applicable'] * 2); check('a reading that does not exist is not applicable and never shows the registered numbers', [a['outcome'] for a in B.cmq_rows(ctx, dict(base, cmq=copy.deepcopy(Y)), {})] == ['not applicable'] * 2)
    def end(a=lambda x: None, b=lambda x: None):
        y, z = copy.deepcopy(Y), copy.deepcopy(X); a(y); b(z); q, m, _, _ = B.tables(ctx, dict(base, cmq=copy.deepcopy(Y), cmr=copy.deepcopy(X), cmq_utc0=y, cmr_utc0=z, half=[2.2] * 4)); return [i['outcome'] for i in q], [i['outcome'] for i in m]
    e2 = ['estimate'] * 2; check('the deciding tables: a pass of both readings stays, a pass that only the engine closes show is taken away, the 00:00 reading looks at no S3', end() == (['pass'] * 2, e2 + ['pass'] * 2) and end(off('phases')) == (['fail'] * 2, e2 + ['pass'] * 2) and end(b=t) == (['pass'] * 2, e2 + ['fail'] * 2) and end(put('S3', -.01), s3) == (['pass'] * 2, e2 + ['pass'] * 2))
    check("L2.C's size factors of the uncentred reading are 1 at 4h and 12h and stand in the table", all(base['power'][k]['size'][t]['factor'] == base['power'][k]['size'][t]['factor_holm'] == 1. for k in B.CMQ_ARMS for t in ('PW', 'W0')) and all(y['l2c_factor_PW'] == 1. and 0 < y['l2c_size_W0'] < .05 for y in B.cmq_rows(ctx, dict(base, cmq=copy.deepcopy(Y)))))


def spreads():
    """the half-spread of the floor: the day's mean over fresh quotes where measured, 2.2 bp elsewhere, nothing of S3"""
    d0 = lib._day('2024-10-01'); f = folder('quotes'); M = VW.minutes('PW', VW.words(3), d0, d0 + 6); b, a = VW.quotes(M, np.random.default_rng(1), half_bp=.7, stale=((2 * 1440 + 1, 1438),)); VW.store(f, M, dict(cex_bid=b, cex_ask=a), derive=False); c = R.Ctx(B.BATCH, None, 'W0', 1); c.gates = B.WORLDS['W0'].gates
    with R.synthetic_only(f): q = B.quotes(c)
    h = q['half_bp']; k = np.arange(C.ND) + C.D0; m = (k >= d0) & (k < d0 + 6); check('measured days take their own half-spread, the others 2.2 bp', np.allclose(h[m], .7, atol=.03) and (h[~m] == 2.2).all() and q['days_measured'] == 6, np.round(h[m], 3).tolist())


# ------------------------------------------------------------------ the steps tests and finish on made day sums
def made(g, cmq=(.05, .05, .05), cmr=(.1, .3, .3), late=0, quiet=False):
    """the results of the steps before `tests` without a minute: cmq = the mean differential of CMQ's losses in S1i, S2 and S3, cmr = the mean of the 1h arms, the 4h
    arms, and of all arms in S3 (sigma_rem, on the claimed side). late: events without a control yet per arm. quiet: no event in S3"""
    d = np.arange(C.ND); st = np.where(d // 20 % 2 == 0, 1, -1); t12 = np.where(d // 84 % 2 == 0, 1, -1); win = np.where(d < C.A22, 0, np.where(d < C.AE, 1, 2)); on = (d >= C.A18) & (d < C.A3)
    def ser(n, m): z = g.standard_normal((n, C.ND)) * .3 + np.asarray(m)[win]; dp, lp = np.where(on, z, np.nan), np.where(on, 1. + .1 * z, np.nan); return dict(D=dp.mean(0), L=lp.mean(0), DP=dp, LP=lp, gap=np.zeros(C.ND, bool), sd=.3, loss=1.)
    def arm(n, side, m, s): kp = g.poisson(2., (n, C.ND)) * on; kp[:, C.AE:] *= not quiet; yp = -side * kp * np.where(win == 2, s, m) + np.sqrt(kp) * g.standard_normal(kp.shape); y = yp.sum(0); e = np.zeros(C.ND); e[C.A18 + 3] = late; return dict(Y=y, K=kp.sum(0).astype(float), YP=yp, KP=kp.astype(float), B=y * 100., G=kp.sum(0) * .01, drop=np.where(d % 50 == 0, 1., 0.) * on, early=e)
    four = lambda: [arm(12 if h == 1 else 4, s, cmr[0] if h == 1 else cmr[1], cmr[2]) for h, s in F.CMR_ARMS]; q, m = [ser(h, cmq) for h in B.CMQ_ARMS.values()], four()                          # the same day sums under both closes
    row = lambda f: dict(arm=B.census_id(f), frame=f, group='candles per window', candles=1, label='x'); n = 6
    return dict(days=dict(t20=st, t12=t12[:C.AE], t20_utc0=st[:C.AE], hv=np.full(C.ND, 9e-4), hv_utc0=np.full(C.AE, 9e-4), switch='2017-12-31', days_t20_differs=0), quotes=dict(half_bp=np.full(C.ND, 2.2), days_measured=0), cmq=dict(main=q, utc0=q, t12=[ser(h // 24 if h > 24 else h, (0., 0., 0.)) for h in B.CMQ_READ.values()], data=dict(minutes_missing=0),
                quantiles={k: ([], 1, 1) for k in B.CMQ_ARMS}), cmr=dict(main=m, entry1=four(), utc0=m, r1d=[arm(24, s, 0., 0.) for _, s in B.SIDES]), binance=None, shuffle=dict(n=n, seeds=dict(P1=1, P2=2, P3=3), frames=[dict(T=np.ones((n, 2, 2, 2)))] * 3), census=dict(rows=[row(f) for f in B.CENSUS]))

def whole():
    """what the batch prints and writes, from made day sums: the family of Holm, the words, the counts, one outcome per arm, every file and note within its limits"""
    f = folder('whole'); REG = lib.Register(os.path.join(f, 'reg.jsonl')); key = REG.register('F-DIST', 'test', dict(a=1), ('x',), [B.__file__], prereg=lib.prereg_id('CMQ'), seen=False); old, lib._REG = lib._REG, REG; draws_, C.B_DRAWS = C.B_DRAWS, 400; pbo, B.LS.pbo_cscv = B.LS.pbo_cscv, lambda *a, **k: dict(pbo=.5); runs = {}          # the PBO is lib_stats' own and slow
    try:
        for nm, a in (('weak', dict(cmq=(.012, .012, .05), cmr=(.02, .016, .0))), ('s3', dict(cmq=(.05, .05, -.05), late=7)), ('near', dict(cmq=(.05, .05, .0), quiet=True)), ('thin', dict())):
            c = R.Ctx(B.BATCH, None, 'W0', 1); c.gates = B.WORLDS['W0'].gates; c.keys = {x.id: key for x in B.ARMS}; g = np.random.default_rng(5); c.r = made(g, **a); z = slice(C.AE, C.A3)
            if nm == 'near':                                                             # the S3 mean of CMQ: above zero, far inside one standard error
                for x in c.r['cmq']['main']: x['D'][z] += 1e-4 - x['D'][z].mean()
            if nm == 'thin':                                                             # and that of CMR's 4h arms, on the claimed side
                for x, sg in zip(c.r['cmr']['main'][2:], (-1., 1.)): x['Y'][z] += x['K'][z] * (sg * 1e-4 - x['Y'][z].sum() / x['K'][z].sum())
            r1 = B.r1d_rows(c, ALL); c.r['cmd'] = dict(R1d=r1, Q1=[dict(arm=x.id, window='screen', frame='1h', state='T20', candles=5, episodes=3, rate=.1, shuffled_minutes=.1, two_barrier=.1, difference=0., se=.1, ci90_low=-.1, ci90_high=.1, proxy='proxy validated') for x in B.ARMS if x.id.startswith('CMD-Q1')],
                                                          Q3=[dict(arm=x.id, window='screen', frame='1h', state='T20', fills_up=3, fills_down=3, episodes=3, reached_up=.1, reached_down=.1, difference_down_less_up=0., se=.1, ci90_low=-.1, ci90_high=.1, proxy='proxy validated') for x in B.ARMS if x.id.startswith('CMD-Q3')])
            c.r['tests'] = B.tests(c); runs[nm] = (c, B.finish(c, dict(c.r)))
    finally: lib._REG = old; C.B_DRAWS = draws_; B.LS.pbo_cscv = pbo
    c, res = runs['weak']; t = c.r['tests']['cmr']['test']; two = [2, 3]; q = res.files['CM_tests.json']['CMR']
    check("CMR's Holm and max-t are taken over the two 4h arms alone (its 1h arms are estimates): no Holm p above twice the single p", np.isnan(t['holm'][:2]).all() and not t['holm_reject'][:2].any() and same(t['holm'][two], C.S.holm_rows(t['p'][two][None])[0]) and (t['holm'][two] <= np.minimum(2 * t['p'][two], 1.) + 1e-12).all() and (t['p'][two] > 1 / 401).any() and q['members'] == ['CMR-4h R-up', 'CMR-4h F-down'] and same(q['holm'], t['holm'][two]) and len(q['max_t_p']) == 2, [np.round(t[k], 4).tolist() for k in ('p', 'holm')])
    check('and so is the family of the other readings of CMR', all(np.isnan(c.r['tests'][k]['test']['holm'][:2]).all() for k in ('cmr_utc0', 'cmr_entry1', 'daily')))
    for nm, (c, res) in runs.items():
        live = {a.id for a in B.ARMS}; notes = [R._outcome_lines(a, res.outcomes[a.id]) for a in B.ARMS]; size = {n: len(R.to_bytes(n, v)) for n, v in res.files.items()}; log = '\n'.join(res.summary)
        check(f'{nm}: one outcome per arm, every note fits, every file can be written, the log says S3 once', set(res.outcomes) == live and len(notes) == 51 and min(size.values()) > 0 and not re.search(r'S3 S3|S3 contradicted in S3|\b(None|nan)\b', log), f'{len(size)} files, {len(res.summary)} lines')
    row = lambda nm, n, k: next(x for x in runs[nm][1].files[n] if x['arm'] == k); line = lambda nm, k, w: [x for x in runs[nm][1].summary if x.strip().startswith(k) and w in x]
    say, tail = 'the trend state adds nothing to sigma-hat for counter-move depth at this frame', '(registered wording for every fail; the Holm test itself was passed)'
    for nm, why in (('s3', 'the S3 rule'), ('weak', 'gain of at least 2%')): a, z = row(nm, 'CMQ.csv', 'CMQ-4h'), line(nm, 'CMQ-4h', 'adds nothing'); check(f'a CMQ fail by {why} alone: one line with the part that is not met, the registered sentence, and that Holm was passed', a['outcome'] == 'fail' and a['p_holm'] < .05 and z == [f'  CMQ-4h: not met: {why}; {say} {tail}'], z)
    near = 'the S3 mean lies within one standard error of zero'; a, b = row('near', 'CMQ.csv', 'CMQ-4h'), row('s3', 'CMR.csv', 'CMR-4h R-up'); check('a pass with an S3 mean within one standard error of zero is named in the log and in the table, in both families; a pass with a clear one is not', a['outcome'] == b['outcome'] == 'pass' and a['s3_within_1se'] == 'yes' and line('near', 'CMQ-4h', near) == [f'  CMQ-4h: {near}'] and b['s3_within_1se'] == 'no' and not line('s3', 'CMR-4h', near) and row('thin', 'CMR.csv', 'CMR-4h R-up')['outcome'] == 'pass' and row('thin', 'CMR.csv', 'CMR-4h R-up')['s3_within_1se'] == 'yes' and line('thin', 'CMR-4h R-up', near) == [f'  CMR-4h R-up: {near}'])
    a = row('near', 'CMR.csv', 'CMR-4h R-up'); check('a pass of CMR without an event in S3 says so once and has no value in the column', a['outcome'] == 'pass' and '; S3 kill not applicable, t undefined' in line('near', 'CMR-4h R-up', 'PASS')[0] and a['s3_within_1se'] is None and not line('near', 'CMR-4h R-up', near))
    a, b = row('s3', 'CMR.csv', 'CMR-4h R-up'), next(x for x in runs['s3'][1].files['CMD_R1d.csv'] if x['window'] == 'S1i'); check('events without a control yet are printed beside those without an entry, for every arm and window', all(x['no_control_yet_S1i'] == 7 and x['no_control_yet_S2'] == x['no_control_yet_S3'] == 0 for x in runs['s3'][1].files['CMR.csv']) and b['no_control_yet'] == 7 and all(len(line('s3', k, 'dropped without an entry')) == 1 and 'no control yet S1i 7, S2 0, S3 0' in line('s3', k, 'dropped without an entry')[0] for k in B.CMR_ARMS) and all('dropped without an entry 58, no control yet 7' in line('s3', f'CMD-R1d {n}', 'mean')[0] for n, _ in B.SIDES) and all(x['no_control_yet'] == 7 * (x['window'] in ('S1i', 'screen', '2018')) for x in runs['s3'][1].files['CMR_windows.csv']))


def wiring():
    """which sigma-hat and which state each call of the steps cmq and cmr gets: the 00:00-closes reading decides (D-V12-CM-3), so its inputs may not be those of the engine closes"""
    import contextlib, types
    d = {k: np.full(C.ND, v) for k, v in (('hv', 1.), ('t20', 2.), ('t12', 3.), ('hv_utc0', 4.), ('t20_utc0', 5.))}; ctx = types.SimpleNamespace(r=dict(days=d), s3=lambda what: contextlib.nullcontext()); got = []; name = {v[0]: k for k, v in d.items()}
    note = lambda what: lambda P, hv, st, *a, **k: got.append((what, P['cut'], name[hv[0]], name[st[0]], len(hv), len(st), k.get('lag', 0))) or {h: what for h in B.F.CMR_L} | {24: what}
    old = B.bitstamp, B.cut, B.closed_states, C.cmq_series, C.quantile_table, C.cmr_events, C.cmr_arm; P = dict(cut=False, missing=0, tr=np.ones(C.AE * 1440, bool))
    B.bitstamp, B.cut, B.closed_states, C.cmq_series, C.quantile_table, C.cmr_events, C.cmr_arm = lambda *a: P, lambda q: dict(q, cut=True), lambda st: True, note('cmq'), lambda *a: None, note('cmr'), lambda ev, s: ev
    try: B.cmq(ctx); a, got = got, []; B.cmr(ctx)
    finally: B.bitstamp, B.cut, B.closed_states, C.cmq_series, C.quantile_table, C.cmr_events, C.cmr_arm = old
    a = [x[:4] for x in a]
    check('CMQ: the main series from the engine closes with S3, the 00:00 reading from the 00:00 closes and without S3, T12 with the engine sigma-hat', a == [('cmq', False, 'hv', 't20'), ('cmq', True, 'hv_utc0', 't20_utc0'), ('cmq', True, 'hv', 't12')], a)
    n = len(B.F.CMR_L); b = [x[:4] + x[6:] for x in got]; check('CMR: the same, with the entry one minute later for its own reading alone', b == [('cmr', False, 'hv', 't20', 0)] * n + [('cmr', True, 'hv', 't20', 1)] * n + [('cmr', True, 'hv_utc0', 't20_utc0', 0)] * n + [('cmr', True, 'hv', 't12', 0)], b)


# ------------------------------------------------------------------ the batch
def batch():
    A = B.ARMS; n = lambda f: [a for a in A if a.family == f]; R._check_arms(B.BATCH, A); t = [a for a in A if a.kind == 'test' and a.family != 'deterministic']
    check('arms: two of CMQ and four of CMR are tests, every other key is a counted readout', [a.id for a in t] == [*B.CMQ_ARMS, *B.CMR_ARMS] and len(A) == 51 and all(a.note.startswith(('readout', 'reading')) for a in A if a.kind == 'variant')); check('CMR re-tests B3.3 and is seen, CMQ is not', all(a.retest_of == 'B3.3' and a.seen and ('R50, R48, F2' in a.note or 'D-V12-CM-1' in a.note) for a in n('F-SLEEVE')) and not any(a.seen for a in n('F-DIST'))); check('the PREREG heading of every arm exists', all(lib.prereg_id(a.block) for a in A))
    check('the seeds are those of 2.8', B.A_SEED == {'CMQ-4h': 1, 'CMQ-12h': 2, 'CMR-1h R-up': 3, 'CMR-1h F-down': 4, 'CMR-4h R-up': 5, 'CMR-4h F-down': 6, 'CMD-Q1 P1 R-up': 11, 'CMD-Q1 P1 F-down': 12, 'CMD-Q1 P2 R-up': 13, 'CMD-Q1 P2 F-down': 14, 'CMD-Q1 P3 R-up': 15, 'CMD-Q1 P3 F-down': 16, 'CMD-R1d R-up': 17, 'CMD-R1d F-down': 18, 'CMD-Q3 P1': 19, 'CMD-Q3 P2': 20, 'CMD-Q3 P3': 21} and R.Ctx(B.BATCH, None, None, 1).seed(3) == 20261222 + 6003)
    p = B.power(R.Ctx(B.BATCH, None, None, 1)); check('labels, bars and powers come from power.csv', [p[k]['label'] for k in B.CMR_ARMS] == ['estimate (descriptive-shadow)'] * 2 + ['test'] * 2 and abs(p['CMR-4h R-up']['seen_bar'] - 10.09998124) < 1e-9 and p['CMR-4h R-up']['reading']['event-weighted'][0] == .8 and p['CMR-4h F-down']['reading']['event-weighted'][0] == .7825 and p['CMR-4h R-up']['reading']['daily average, centred'][0] == .73 and p['CMR-4h F-down']['reading']['daily average, centred'][0] == .7175 and p['CMQ-4h']['dispersion'][.3] == .9025 and p['CMQ-4h']['bar_N'] == 113)
    old, B.TESTED = B.TESTED, B.TESTED[:3]; check('other tests in power.csv than the code was written for stop the run', raises(RuntimeError, B.power, R.Ctx(B.BATCH, None, None, 1)) is not None); B.TESTED = old
    c = R.Ctx(B.BATCH, None, 'TF0-failed', 1); c.gates = B.WORLDS['TF0-failed'].gates; check('without TF0 nothing runs', B.BATCH.blocked(c) == 'not run: data defect'); c.gates = B.WORLDS['PW-gates'].gates; o = B.left(c); y = (np.arange(C.ND) + C.D0).astype('datetime64[D]').astype('datetime64[Y]').astype(int) + 1970; check('the year TF0 removed leaves, and the trade-through follows the proxy', np.array_equal(~o, y == 2023) and B.proxy(c, '1h') == (False, 5e-4) and B.proxy(c, '12h') == (True, 1e-4))
    c = R.Ctx(B.BATCH, None, None, 1); got = []; old, B.frame_args = B.frame_args, lambda ctx, i: ({k: None for k in ('lo', 'lh', 'll', 'lc', 'tr')}, np.ones(1), None, None, None, None); o2, C.shuffled = C.shuffled, lambda *a: got.append(a[15]) or (np.zeros(1),) * 4
    try: [B._part(c, (i, 0)) for i in range(3)]
    finally: B.frame_args = old; C.shuffled = o2
    check('the permutations of a pair, read by CMD-Q1, CMD-Q3 and the shuffled value of CMR, are drawn from the index of its first CMD-Q1 arm (questions_CM.json n 26)', got == [20267233, 20267235, 20267237] == [c.seed(B.A_SEED[f'CMD-Q1 {p} R-up']) for p in ('P1', 'P2', 'P3')], got)
    f = folder('home'); code = R.main(B.BATCH, [], home=f); check('the real path is refused without a permission file', code == 2 and not os.path.exists(os.path.join(f, 'trials.jsonl'))); check('no raw call of a guarded function', not any(lib.audit_raw_calls(os.path.join(R.HERE, x), force=True) for x in ('b_cm.py', 'b_cm_core.py')))
    src = open(B.__file__, encoding='utf-8').read(); check('S3 is opened in three places: daily inputs, CMQ, CMR', src.count('with ctx.s3(') == 3 and raises(lib.S3Refused, lambda: lib.minutes('2025-12-01', '2025-12-20')) is not None)


if __name__ == '__main__':
    GROUPS = (batch, wiring, verdicts, rule, spreads, whole, opens, leaks, shuffle, inputs, census, l2); want = sys.argv[1:]
    for g in GROUPS:
        if not want or g.__name__ in want: group(g)
    end()
