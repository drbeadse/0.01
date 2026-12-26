"""Batch L2, calibration component C1 (l2_c1_*.py; PREREG-2 section 3, L2.C): unit tests of the worlds, the compiled statistics, the ladders, the
frame families, the gates and the runner.

Run: python3 -I tests_l2/test_c1.py [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git). Every series is synthetic; the only file
of real data that is read is cache/c1/levels.json (the exchange minimum per day), whose shape alone is checked. Nothing here reads S3.

Seeds: 2.8's table for the worlds under test (item 3's PW stream with purpose keys 90 and above, which no unit of the run uses); numpy
generators 0-9 for the fixtures of the comparisons."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import ast, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, lib_engine as E, lib_stats as LS
import l2_c1_worlds as W, l2_c1_stats as S, l2_c1_harvest as HV, l2_c1_frames as F, l2_c1_gates as G, l2_c1_run as RUN
import l2_k4

g_ = lambda i: np.random.default_rng(i)
close = lambda a, b, tol=1e-9: abs(a - b) <= tol * max(1., abs(b))
ma = lambda x, k: np.convolve(x, np.ones(k) / k, 'valid')

# ===================================================================================================================== worlds
def t_worlds(R):
    def rng():
        M = (1 << 64) - 1; rot = lambda x, k: ((x << k) | (x >> (64 - k))) & M; s = [int(v) for v in W.words_of(3, 1, 90, 0)]; out = []
        for _ in range(1000):
            out.append((rot((s[0] + s[3]) & M, 23) + s[0]) & M); t = (s[1] << 17) & M; s[2] ^= s[0]; s[3] ^= s[1]; s[1] ^= s[2]; s[0] ^= s[3]; s[2] ^= t; s[3] = rot(s[3], 45)
        raw = [int(v) for v in W.draws(W.words_of(3, 1, 90, 0), 1000, 0)[0]]; e = W.draws(W.words_of(3, 1, 90, 1), 4_000_000, 2)[1]; z = W.draws(W.words_of(3, 1, 90, 2), 2_000_000, 3)[1]; u = W.draws(W.words_of(3, 1, 90, 3), 2_000_000, 1)[1]
        import scipy.stats as st
        q = max(abs(float((np.abs(e) > x).mean()) - 2 * st.t.sf(x * math.sqrt(2), 4)) for x in (.5, 1., 2., 4., 8.)); qz = max(abs(float((np.abs(z) > x).mean()) - 2 * st.norm.sf(x)) for x in (.5, 1., 2., 3.))
        ok = raw == out and q < 1e-3 and qz < 1.5e-3 and abs(float(e.mean())) < 2e-3 and abs(float(u.mean()) - .5) < 1e-3 and 0 <= u.min() and u.max() < 1
        return ok, f'1,000 words equal a plain integer version of xoshiro256++ {raw == out}; Student-t(4) at unit variance: largest tail-probability error {q:.1e} (4 million draws); normal {qz:.1e}; uniform mean {u.mean():.4f}'
    R.run('C1-rng', 'the minute streams: xoshiro256++, t(4) at unit variance, normals', rng)

    def pw():
        c = W.CELLS; grid = {(x['sigma'], x['mu'], x['profile']) for x in c}; p = W.profile('cos1.5'); ratio = float(p.max() / p.min()); ms = float(np.mean(p ** 2)); r = []; acc = []
        for w in range(30): lc, lh, ll, tr = W.minute_world(W.words_of(3, 1, 91, w), 400, 0, .025, .4, p, .04, 0, .025, p); o = np.r_[0., lc[:-1]]; r.append([tr.mean(), np.abs(lc - o)[~tr].max(), np.abs(np.maximum(o, lc) - lh).max(), np.abs(np.minimum(o, lc) - ll).max()]); acc.append(np.diff(np.r_[0., lc[59::60]]).reshape(-1, 24))
        r = np.array(r); x = np.concatenate(acc); v = (x ** 2).mean(0); hr = np.corrcoef(v, p ** 2)[0, 1]; lsd = np.array([W._ln_sigma(W.words_of(3, 1, 92, w), 200, math.log(.04), .98, .08) for w in range(4000)]); sd = float(lsd.std()); m = float(lsd.mean()); a1 = float(np.mean((lsd[:, 1:] - math.log(.04)) * (lsd[:, :-1] - math.log(.04))) / sd ** 2)
        ok = len(c) == 12 == len(grid) and len(W.DRIFTLESS) == 4 and close(ratio, 1.5) and close(ms, 1.) and abs(r[:, 0].mean() - .96) < 1e-3 and r[:, 1:].max() < 1e-12 and hr > .9 and abs(sd - .402) < .01 and abs(m - math.log(.04)) < .02 and abs(a1 - .98) < .005 and p.argmax() == 15
        return ok, f'12 cells, 4 driftless; profile max/min {ratio:.3f}, mean square {ms:.6f}; {r[:, 0].mean():.4f} of the minutes traded; an untraded minute carries the price and a minute spans its open and close (largest error {r[:, 1:].max():.0e}); hourly variance against p(h)^2: correlation {hr:.2f}; ln sigma_d: SD {sd:.3f} (0.402), lag-1 {a1:.3f}'
    R.run('C1-pw', "PW: the 12 cells and the law of 3's minute world", pw)

    def bars():
        a = W.pw_bars(W.words_of(3, 1, 93, 0), 60, .04, -.4, W.profile('cos1.5'), .3); lc, lh, ll, tr = W.minute_world(W.words_of(3, 1, 93, 0), 60, 0, .04, -.4, W.profile('cos1.5'), .3, 0, .04, W.profile('flat')); n = 60 * 288; H = lh.reshape(n, 5).max(1); L = ll.reshape(n, 5).min(1); C = lc[4::5]; ok5 = tr.reshape(n, 5).any(1)
        e = max(np.abs(np.log(a[0] / 100) - H).max(), np.abs(np.log(a[1] / 100) - L).max(), np.abs(np.log(a[2] / 100) - C).max()); same = np.array_equal(a[3], ok5)
        return e < 1e-12 and same, f'the 5-minute bars of the harvest worlds equal the minutes of the same stream (largest log error {e:.0e}; traded flags equal {same}, {(~ok5).sum()} bars without a trade)'
    R.run('C1-bars', "the harvest worlds' bars are the minute world's", bars)

    def w0sd(w):
        """the world's daily SD from the stream's first normals: tf28_power.world's recursion"""
        z = W.draws(W.words_of(3, 3, 94, w), 299, 3)[1]; h = [0.]
        for v in z: h.append(.97 * h[-1] + .10 * v)
        h = np.array(h); return .03 * np.exp(h - h.var() / 2)
    def w0():
        x = [W.minute_world(W.words_of(3, 3, 94, w), 300, 1, 0., 0., W.w0_profile(), .04, 0, .025, W.profile('flat')) for w in range(20)]; r = np.concatenate([np.diff(np.r_[0., a[0]]).reshape(-1, 1440) for a in x]); p = W.w0_profile(); sd = np.concatenate([w0sd(w) for w in range(20)]); v = (r ** 2).mean(0).reshape(48, 30).mean(1); q = (p ** 2).reshape(48, 30).mean(1); c = np.corrcoef(v, q)[0, 1]
        rv = (r ** 2).sum(1).mean() / (sd ** 2).mean(); up = np.concatenate([(a[1] - np.maximum(a[0], np.r_[0., a[0][:-1]])) for a in x]); sg = np.repeat(sd, 1440) / math.sqrt(1440) * np.tile(p, len(sd)); ex = float((up / sg).mean()); ok = c > .9 and abs(rv - 1) < .02 and abs(ex - .3 * math.sqrt(2 / math.pi)) < 2e-3 and all(a[3].all() for a in x)
        return ok, f'realized over planned daily variance {rv:.3f}; intraday profile correlation {c:.2f}; mean high excursion {ex:.4f} sigma (0.3 x 0.7979 = {.3 * math.sqrt(2 / math.pi):.4f}); every minute traded'
    R.run('C1-w0', "W0: tf28_power.py's world", w0)

    def hw():
        rng = lambda: W.rng_of(2, 4, 95, 0); u = W.rng_of(2, 4, 95, 1).standard_normal(500); nz = W.rng_of(2, 4, 95, 2).chisquare(288, 500) / 288; y, e = W._hw_path(u, nz, .35, .35, .20, .40); r = []; bad = 0.
        for t in range(500):
            f = (.35 * r[-1] if r else 0.) + .35 * sum(r[-5:]) / 5 + .20 * sum(r[-22:]) / 22; bad = max(bad, abs(f - e[t]), abs(f + .4 * u[t] - y[t])); r.append(f + .4 * u[t] + math.log(nz[t]))
        RV, H0, H1 = W.hw_world(rng(), W.words_of(2, 4, 95, 3), 3000, W.profile('cos1.5'), 60, .025, W.profile('cos1.5')); a = RV[:3000].sum(1); b = H0[:3000].sum(1); q = float((a / b).mean()); lr = np.log(a / b); s = float(lr.std()); ok = bad < 1e-12 and RV.shape == (3060, 24) and abs(q - 1) < .03 and abs(s - .4) < .03
        return ok, f'the HAR cascade equals a plain loop (largest error {bad:.0e}); realized over optimal daily variance: mean {q:.3f}, SD of the log {s:.3f} (0.40)'
    R.run('C1-hw', 'HW: the HAR cascade on the log of realized variance and its optimal forecast', hw)

    def seeds():
        t = {(a, w): W.table_seed(a, w) for a in (1, 2, 3) for w in range(0, 10)}; want = all(v == 20261222 + 1000 + a + 100 * w for (a, w), v in t.items()); us = RUN.units(RUN.FULL, RUN.SIZE); hv = [(c, w) for u in us if u[1].startswith('harvest') for c, a, b in [u[2]] for w in range(a, b)]; fr = [(u[1], *x) for u in us if u[1].startswith('frames') for x in u[2]]; big = max(u[3] * RUN.EST_S[u[1]] for u in us) / 60
        cells = {c: sum(1 for x in hv if x[0] == c) for c in range(12)}; ok = want and len(set(t.values())) == len(t) and len(set(hv)) == len(hv) and len(set(fr)) == len(fr) and set(cells.values()) == {2000} and sum(1 for x in fr if x[0] == 'frames_pw') == 2004 and big <= 5.
        a = W.words_of(3, 1, 0, 3, 7); b = W.words_of(3, 1, 0, 3, 7); c = W.words_of(3, 1, 0, 7, 3); return ok and np.array_equal(a, b) and not np.array_equal(a, c), f'seeds are 20261222 + 1000 + a + 100 x world type and all differ; the full run has 2,000 harvest worlds in each of the 12 cells, 2,004 PW, 2,000 W0 and 2,000 HW frame worlds, each world in one unit; the longest unit is estimated at {big:.1f} minutes'
    R.run('C1-seeds', "2.8's seed table, one stream per world, the full run's counts", seeds)

    def lev():
        if not os.path.exists(W.LEVELS): return False, 'cache/c1/levels.json is missing (l2_c1_run.py prepare)'
        m = W.levels(); N = W.n_lots(500, m)[-W.NS:]; c = [18000., 90000., 126000.]; ok = len(m) == 4360 and N.min() >= 14 and W.n_lots(500, [max(10, .00026 * x) for x in c]).tolist() == [20, 20, 14]
        src = open(os.path.join(l2t.R12, 'l2_c1_worlds.py'), encoding='utf-8').read(); calls = [n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == 'lib']
        return ok and [c.func.attr for c in calls] == ['daily_close', 'epoch_day'] or (ok and sorted(c.func.attr for c in calls) == ['daily_close', 'epoch_day']), f'4,360 days, at least 14 lots at 1,000 USD on every scored day {bool(N.min() >= 14)} (section 7); the only data call is lib.daily_close, which refuses rows after 2025-12-08'
    R.run('C1-levels', 'the exchange minimum per day (price levels only, through 2025-12-08)', lev)


# ===================================================================================================================== statistics
def t_stats(R):
    def a():
        w = []
        for n in (57, 365, 1000, 2899):
            x = ma(g_(n).standard_t(4, n + 5), 6); w.append(abs(S.hac(x) / LS.lrv(x, max(.1 * n, 1.)) - 1)); w.append(abs(S.block_len(x, 10.) - LS.politis_white(x, 10))); w.append(abs(S.block_len(x) - LS.politis_white(x)))
            for b in (1., 10., 37.): u = x - x.mean(); q = 1 - 1 / b; v = np.dot(u, u) / n + sum(2 * ((1 - k / n) * q ** k + (k / n) * q ** (n - k)) * np.dot(u[:n - k], u[k:]) / n for k in range(1, n)); w.append(abs(S.sb_var(x, b) / (v / n) - 1))
        x = ma(g_(1).standard_t(4, 2904), 6); r = x[LS.sb_indices(2899, 20000, 14., seed=1)].mean(1).var() / S.sb_var(x, 14.); g = g_(2); z = np.array([x[S.draw(g, 2899, 14.)].mean() for _ in range(20000)]); r2 = z.var() / S.sb_var(x, 14.)
        t = np.linspace(-6, 6, 41); y = g_(3).standard_normal(500) + .1; key = None
        with lib.temp_register() as T:
            key = lib.begin_run('deterministic', 'c1 test', {}, None, (), prereg=lib.prereg_id('L2.C'), kind='test').key; q = LS.fixedb_t(y, key=key); ho = LS.holm(np.array([.01, .04, .03, .2])) if not hasattr(LS.holm, 'guarded') else LS.holm(np.array([.01, .04, .03, .2]), key=key)
        tt = y.mean() / math.sqrt(S.hac(y) / 500); ho = np.asarray(ho['p_adj'] if isinstance(ho, dict) else ho, float); mine = S.holm_rows([[.01, .04, .03, .2]])[0]; ok = max(w) < 1e-9 and abs(r - 1) < .04 and abs(r2 - 1) < .04 and abs(tt - q['t']) < 1e-9 and abs(float(S.p_upper(tt)) - q['p_one']) < 1e-9 and np.allclose(ho, mine)
        return ok, f'fixed-b variance, Politis-White block and the closed-form bootstrap variance: largest error {max(w):.0e}; bootstrap variance over closed form {r:.3f} (lib_stats.sb_indices), {r2:.3f} (sb_draw), 20,000 draws; t, p and Holm equal lib_stats'
    R.run('C1-stats', "the compiled statistics equal lib_stats'", a)


# ===================================================================================================================== ladders
def slow_ladder(O, H, L, C, ok, vol, mn, share, cash, eps, floor, half, fee, nmax=20, nday=None):
    """section 7's resting ladder with a minimum per day and a cost on the notional of every fill, written plainly from
    lib_engine.harvest_port_kernel's rule; nday: the day's N instead of the lot rule, and no minimum; returns daily value, share, lots, and the bar-level twin's daily return"""
    lots = []; anchor = C[0]; kind = 0; R_ = Z = 0.; ON = 0; out = []; wp = cash; ep = 0.; tw = 1.
    for t in range(len(C)):
        d = t // 288; m = mn[d] if nday is None else 0.; v = vol[d]
        if ok[t]:
            for l in [x for x in lots if H[t] > x[2] * (1 + eps)]: cash += l[0] * l[2] * (1 - fee); lots.remove(l)
        if not lots: anchor = max(anchor, C[t])
        if kind and ok[t] and len(lots) < ON and cash > 1e-9:
            px = O[t] * (1 + half) if kind == 2 else R_
            if kind == 2 or L[t] < R_ * (1 - eps):
                a = min(Z, cash)
                if a >= m: lots.append([a / px / (1 + fee), px, R_ * (1 + max(2 * v, floor))]); cash -= a; kind = 0
        q = sum(l[0] for l in lots); val = cash + q * C[t]
        if t: tw *= 1 + ep * (C[t] / C[t - 1] - 1)
        ep = q * C[t] / val
        if (t + 1) % 288 == 0: out.append((val, ep, len(lots), tw - 1)); tw = 1.
        if t + 1 == len(C): break
        d1 = (t + 1) // 288; m = mn[d1] if nday is None else 0.; v = vol[d1]; s = share[d1]; good = False
        if s > 0 and v == v:
            N = min(nmax, int(val / (m * 1.02))) if nday is None else int(nday[d1])
            if len(lots) < N and cash > 1e-9:
                lv = (lots[-1][1] if lots else anchor) * (1 - min(.6, max(v, .01))); full = min(cash, val / N); amt = full * s
                if s < 1 and amt < m * 1.02: amt = min(full, m * 1.02)
                if amt > 1e-9 and amt >= m:
                    good = True; Z = amt; ON = N
                    if not (kind == 1 and abs(R_ / lv - 1) <= .005): kind = 2 if lv >= C[t] * (1 + half) else 1; R_ = lv
        if not good: kind = 0
    return np.array(out)

def t_ladders(R):
    def a():
        nd = 700; worst = 0.; lots = 0; n = 0; ev = 0
        for seed in range(4):
            c = W.CELLS[(0, 3, 6, 9)[seed]]; H, L, C, ok, dc, _ = W.pw_bars(W.words_of(3, 1, 96, seed), nd, c['sigma'], c['mu'], W.profile(c['profile']), (.6, .04)[seed % 2]); vol = HV.vol30(dc); cl = HV.gate_states(W.rng_of(3, 1, 97, seed), nd); day = np.repeat(np.arange(nd), 288); O = np.r_[C[0], C[:-1]]; one = np.ones(nd * 288)
            for mn in (0., 10., 13., 20., 24.):
                J = [(e, r, b, g, s, k, f, z) for e, r, z in ((.0005, True, 2e-4), (.0015, True, 2e-4), (.0001, True, 2e-4), (.0005, False, 2e-4), (.0005, True, 0.)) for b, g, s, k, f in (((500., -1, 1., 4, .005), (500., -1, 1., 20, .003)) if mn == 0 else ((500., -1, 1., 0, .003), (500., 2, 0., 0, .003), (500., 2, .25, 0, .003), (42.5, -1, 1., 0, .005), (42.5, 5, .25, 0, .003), (125., -1, 1., 0, .003)))]; k = len(J)
                sh = np.array([np.ones(nd) if j[3] < 0 else np.where(cl[j[3]], j[4], 1.) for j in J]); A = [np.empty((k, nd)) for _ in range(4)]; NL = np.empty((k, nd), np.int64); TR = np.empty((k, nd), np.int64)
                HV.ladders(H, L, C, ok, 0, nd, vol, np.full(nd, mn), sh, np.array([j[2] for j in J]), np.array([j[0] for j in J]), np.array([j[6] for j in J]), np.array([j[5] for j in J], np.int64), np.array([j[1] for j in J]), np.array([j[7] for j in J]), HV.HALF, *A, NL, TR)
                for i, j in enumerate(J):
                    r = E.harvest_port_kernel(O, H, L, C, np.where(ok, 1e18, 0.), np.full(nd * 288, HV.HALF), vol[day], np.ones(nd * 288, bool), sh[i][day], one, 2 * one, one, day, nd, 0, nd * 288, j[2], j[7], j[7], j[0], .1, j[6], mn, 0., 0 if j[5] else 1, j[5], 20, j[1])
                    eq = r[0]; e = r[1] / eq; x = eq[1:] / eq[:-1] - 1 - e[:-1] * (C[287::288][1:] / C[287::288][:-1] - 1); worst = max(worst, np.abs(eq[0] * np.cumprod(np.r_[1., 1 + A[0][i, 1:]]) / eq - 1).max(), np.abs(x - A[1][i, 1:]).max(), np.abs(e - A[3][i]).max()); lots += int((r[4] != NL[i]).sum()); n += 1; ev += len(r[9])
        return worst < 1e-9 and lots == 0 and ev > 5000, f'{n} ladders on 4 paths of 700 days ({ev:,} trades): value, share and daily match against lib_engine.harvest_port_kernel, largest difference {worst:.0e}; days with another lot count {lots}'
    R.run('C1-ladder-lib', "the fast ladders equal lib_engine's kernel lot for lot at 2 bp a side and without cost (rest and same-bar, gated and soft, fixed N)", a)

    def b():
        nd = 300; worst = 0.; lots = 0; trades = 0
        for seed in range(4):
            c = W.CELLS[(1, 2, 4, 10)[seed]]; H, L, C, ok, dc, _ = W.pw_bars(W.words_of(3, 1, 98, seed), nd, c['sigma'], c['mu'], W.profile(c['profile']), .04); vol = HV.vol30(dc); mn = np.maximum(10., 14 + 9 * np.sin(np.arange(nd) / 17. + seed)); cl = HV.gate_states(W.rng_of(3, 1, 99, seed), nd); O = np.r_[C[0], C[:-1]]
            J = [(500., .0005, .003, None, 2e-4), (42.5, .0010, .003, None, 2e-4), (125., .0001, .005, None, 0.), (500., .0005, .003, 0., 2e-4), (42.5, .0005, .003, .25, 2e-4), (500., .0015, .003, .25, 2e-3)]; k = len(J); sh = np.array([np.ones(nd) if j[3] is None else np.where(cl[4], j[3], 1.) for j in J]); A = [np.empty((k, nd)) for _ in range(4)]; NL = np.empty((k, nd), np.int64); TR = np.empty((k, nd), np.int64)
            HV.ladders(H, L, C, ok, 0, nd, vol, mn, sh, np.array([j[0] for j in J]), np.array([j[1] for j in J]), np.array([j[2] for j in J]), np.zeros(k, np.int64), np.ones(k, bool), np.array([j[4] for j in J]), HV.HALF, *A, NL, TR); tw = HV.twin_turnover(A[3], dc)
            for i, j in enumerate(J):
                s = slow_ladder(O, H, L, C, ok, vol, mn, sh[i], j[0], j[1], j[2], HV.HALF, j[4]); r = s[1:, 0] / s[:-1, 0] - 1; x = r - s[:-1, 1] * (dc[1:] / dc[:-1] - 1); xb = r - s[1:, 3]; btc = s[:-1, 1] * dc[1:] / dc[:-1]; own = btc / (btc + 1 - s[:-1, 1]); worst = max(worst, np.abs(np.abs(s[1:, 1] - own) - tw[i, 1:]).max(), np.abs(tw[i][TR[i] == 0]).max(), np.abs(r - A[0][i, 1:]).max(), np.abs(x - A[1][i, 1:]).max(), np.abs(xb - A[2][i, 1:]).max(), np.abs(s[:, 1] - A[3][i]).max()); lots += int((s[:, 2] != NL[i]).sum()); trades += int(TR[i].sum())
        return worst < 1e-9 and lots == 0 and trades > 300, f'24 ladders with a minimum that moves every day against a plain loop: return, daily match, 5-minute match, share and the turnover of the daily twin, largest difference {worst:.0e}; days with another lot count {lots}; {trades} bars with trades'
    R.run('C1-ladder-slow', 'the minimum per day and the 5-minute twin against a plain loop', b)

    def c():
        x = np.array([HV.gate_states(W.rng_of(3, 1, 100, s), 4360) for s in range(60)]); sh = x.mean((0, 2)); ep = [x[:, g].sum() / ((x[:, g, 1:] & ~x[:, g, :-1]).sum() + x[:, g, 0].sum()) for g in range(6)]; ok = all(abs(a - g[0]) < .06 * max(1, g[0] / .25) * 1.2 and abs(e / g[1] - 1) < .12 for a, e, g in zip(sh, ep, HV.GATES)); lad, st = HV.plan(True); lad2, st2 = HV.plan(False)
        ten = np.full(40, 10.); n = sum(1 for l in lad if l[2] == 'open'); fee = HV.setup(lad, 40, np.zeros((6, 9), bool), ten)[6]; free = {i for i, l in enumerate(lad) if HV.FILLS[l[0]][0] == 'p05_cost_free'}; cost = HV.COST == 2e-4 and all((fee[i] == 0.) == (i in free) and fee[i] in (0., 2e-4) for i in range(len(lad))) and len(free) == 40 and (HV.setup(lad2, 40, np.zeros((6, 9), bool), ten)[6] == 2e-4).all()
        return ok and cost and set(x[:5] for x in st2) <= set(x[:5] for x in st) and n == 20 and len([s for s in st if s[0] == 'mv1']) == 6 and [(HV.FILLS[f][0], s) for f, s, r_, _ in lad2 if r_ == 'open'] == [('p05', 1000), ('p05', 85), ('p05', 250), ('p05_n_by_price', 85), ('p05_n_by_price', 250)] and {(f, s) for f, s, *_ in lad if f == HV.F_PRICE} == {(HV.F_PRICE, 85), (HV.F_PRICE, 250)}, f'every ladder pays 2 bp a side except the {len(free)} cost-free ones of the primary fill rule {cost}; closed shares {np.round(sh, 3).tolist()}, mean episodes {np.round(ep, 1).tolist()} days for the six states; {len(lad)} ladders and {len(st)} statistics in a driftless world, {len(lad2)} and {len(st2)} in a drift world'
    R.run('C1-gates-hv2', "L2.P's imposed gate states and the plan of the ladders", c)


def t_lots(R):
    def a():
        q = json.load(open(os.path.join(l2t.R12, 'design', 'prereg_review_power.json'), encoding='utf-8'))['RI'] if os.path.exists(os.path.join(l2t.R12, 'design', 'prereg_review_power.json')) else None
        if q is None: return False, 'design/prereg_review_power.json is missing'
        bad = 0; n = 0
        for k, t in q.items():
            for px, x in t.items(): N, u = HV.price_lots(2 * float(k.split()[1]), [max(10., .00026 * float(px))]); bad += int(N[0] != x['N'] or abs(u[0] - x['soft_over_full']) > 6e-4); n += 1
        m = W.levels()[-W.NS:]; rg = {s: (int(HV.price_lots(s, m)[0].min()), int(HV.price_lots(s, m)[0].max())) for s in (85, 250)}
        return bad == 0 and n == 24 and rg[85] == (1, 4) and rg[250][0] >= 3, f"N and 'soft''s share of a full lot equal review-power RI's table at {n} sleeve and price pairs (bad {bad}); N at 85 USD is {rg[85][0]}-{rg[85][1]} by price on the scored days (section 7: 1-4), never 0; at 250 USD {rg[250][0]}-{rg[250][1]}"
    R.run('C1-lots-price', 'the lot arithmetic by price alone (n_rule price) against review-power RI', a)

    def b():
        nd = 300; worst = 0.; lots = 0; trades = 0; moves = 0; none = []; zero = 0
        for seed in range(4):
            c = W.CELLS[(0, 3, 5, 9)[seed]]; H, L, C, ok, dc, _ = W.pw_bars(W.words_of(3, 1, 104, seed), nd, c['sigma'], c['mu'], W.profile(c['profile']), .04); vol = HV.vol30(dc); mn = 26 + 18 * np.sin(np.arange(nd) / 11. + seed); mn = np.maximum(10., mn); cl = HV.gate_states(W.rng_of(3, 1, 105, seed), nd - HV.PRE); O = np.r_[C[0], C[:-1]]
            J = [(HV.F_PRICE, 85, 'open', -1), (HV.F_PRICE, 85, 'gated', 4), (HV.F_PRICE, 85, 'soft', 4), (HV.F_PRICE, 250, 'open', -1), (HV.F_PRICE, 250, 'soft', 5), (0, 85, 'open', -1), (0, 85, 'soft', 4), (0, 250, 'gated', 5), (0, 1000, 'N4', -1)]; k = len(J); sh, bu, eps, fl, nf, rest, fee = HV.setup(J, nd, cl, mn); A = [np.empty((k, nd)) for _ in range(4)]; NL = np.empty((k, nd), np.int64); TR = np.empty((k, nd), np.int64)
            HV.ladders(H, L, C, ok, 0, nd, vol, mn, sh, bu, eps, fl, nf, rest, fee, HV.HALF, *A, NL, TR); n0 = HV.days_without_a_lot(J, bu, A[0], mn, 60)
            for i, (f, size, role, g) in enumerate(J):
                v = size / 2; share = np.ones(nd); N = np.array([min(20, int(v / (x * 1.02))) for x in mn]) if f == HV.F_PRICE else np.full(nd, 4) if role == 'N4' else None
                for d in range(HV.PRE, nd):
                    if g >= 0 and cl[g, d - HV.PRE]: share[d] = 0. if role == 'gated' else .25 if N is None else min(v / max(N[d], 1), max(v / max(N[d], 1) / 4, mn[d] * 1.02)) / (v / max(N[d], 1))
                s = slow_ladder(O, H, L, C, ok, vol, mn, share, v, .0005, .003, HV.HALF, 2e-4, nday=N); r = s[1:, 0] / s[:-1, 0] - 1; x = r - s[:-1, 1] * (dc[1:] / dc[:-1] - 1); worst = max(worst, np.abs(r - A[0][i, 1:]).max(), np.abs(x - A[1][i, 1:]).max(), np.abs(r - s[1:, 3] - A[2][i, 1:]).max(), np.abs(s[:, 1] - A[3][i]).max()); lots += int((s[:, 2] != NL[i]).sum()); trades += int(TR[i].sum())
                own = np.mean([int(s[d - 1, 0] / (mn[d] * 1.02)) == 0 if N is None else N[d] == 0 for d in range(60, nd)]); none.append(abs(own - n0[i])); zero += own > 0
                if f == HV.F_PRICE: moves += int((np.diff(N) != 0).sum())
            j = J.index((0, 1000, 'N4', -1)); B = [np.empty((k, nd)) for _ in range(4)]; one = nf[:, 0].copy(); HV.ladders(H, L, C, ok, 0, nd, vol, mn, sh, bu, eps, fl, one, rest, fee, HV.HALF, *B, NL, TR); same = all(np.array_equal(a[[j, 5, 6, 7]], b_[[j, 5, 6, 7]], equal_nan=True) for a, b_ in zip(A, B))
        try: HV.ladders(H, L, C, ok, 0, nd, vol, mn, sh, bu, eps, fl, nf[:, :5], rest, fee, HV.HALF, *B, NL, TR); raised = False
        except ValueError: raised = True
        return worst < 1e-9 and lots == 0 and trades > 200 and moves > 50 and max(none) == 0 and zero > 8 and same and raised, f'36 ladders with N by price (moving on {moves} days, 0 on some) or by the lot rule against a plain loop: largest difference {worst:.0e}, days with another lot count {lots}, {trades} bars with trades; the share of days with N = 0 equals the plain count (largest error {max(none):.0e}, {zero} ladders with such days); one N per ladder and one per ladder and day give the same ladder {same}; a wrong shape is refused {raised}'
    R.run('C1-ladder-price', "N by price per day, 'soft' at the price's lot ratio and the days with N = 0, against a plain loop", b)

    def c():
        mn = W.levels(); ok = True; txt = []
        for cell in (2, 6):
            x, l, cl = HV.world(cell, 9001, mn); lad, st = HV.plan(cell in W.DRIFTLESS); nd = HV.PRE + len(mn); q = W.CELLS[cell]; H, L, C, tr, dc, _ = W.pw_bars(W.words_of(3, 1, 0, cell, 9001), nd, q['sigma'], q['mu'], W.profile(q['profile']), W.NOTRADE); mnd = np.r_[np.full(HV.PRE, mn[0]), mn]; pick = [i for i, s_ in enumerate(st) if (s_[0], s_[1], s_[2], s_[3], s_[4]) in {('hv2_buy', 0, 1000, 0, 'day'), ('hv2_soft', 0, 1000, 4, 'bar'), ('hv1', 0, 1000, -1, 'day'), ('hv2_buy', HV.F_PRICE, 85, 1, 'day'), ('mv1', 0, 1000, -1, 'raw')}]
            closed = HV.gate_states(W.rng_of(3, 1, 1, cell, 9001), len(mn)); J = [lad[k] for i in pick for k in st[i][5:7] if k >= 0]; sh, bu, eps, fl, nf, rest, fee = HV.setup(J, nd, closed, mnd); A = [np.empty((len(J), nd)) for _ in range(4)]; NL = np.empty((len(J), nd), np.int64); HV.ladders(H, L, C, tr, 0, nd, HV.vol30(dc), mnd, sh, bu, eps, fl, nf, rest, fee, HV.HALF, *A, NL, NL.copy()); p_ = 0
            for i in pick:
                two = st[i][6] >= 0; Y = A[{'day': 1, 'bar': 2, 'raw': 0}[st[i][4]]]; y = (Y[p_] - Y[p_ + 1] if two else Y[p_])[-W.NS:]; p_ += 1 + two; want = [y.mean(), sum(abs(v) >= 1e-12 for v in y[:W.N1]), sum(abs(v) >= 1e-12 for v in y[W.N1:]), sum(abs(v) >= 2e-5 for v in y[:W.N1]), sum(abs(v) >= 2e-5 for v in y[W.N1:])]; ok = ok and abs(want[0] - x[i, 0]) < 1e-15 and want[1:] == x[i, 3:7].tolist(); txt.append((st[i][0], *[int(v) for v in want[1:]]))
        return ok and HV.MATTER == 2e-5 == .01 / 500 and len(txt) == 9 and any(a[1] > a[3] for a in txt), f'days that differ and days on which the difference is at least 2e-5 (one cent on 500 USD), in S1i and S2, counted one by one in two worlds that the run does not use: {txt}'
    R.run('C1-days-that-matter', 'the day counts behind the readings of kappa', c)


# ===================================================================================================================== frames
def v011_functions(names):
    """the named functions of V0.11's b7_forecasts.py, compiled from its source text without importing the module"""
    from numba import njit
    src = open(os.path.join(lib.ROOT, 'research_V0.11', 'b7_forecasts.py'), encoding='utf-8').read(); tree = ast.parse(src); ns = dict(np=np, math=math, njit=njit); body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]; exec(compile(ast.Module(body, []), 'b7', 'exec'), ns); return ns

def small_world(seed, nd=F.ND):
    lc, lh, ll, tr = W.minute_world(W.words_of(3, 1, 101, seed), F.NDW, 0, .03, 0., W.profile('cos1.5'), .04, W.N3, .025, W.profile('cos1.5')); return lc, lh, ll

def t_frames(R):
    P = {}
    def path():
        if not P: P['x'] = small_world(0); P['rv'] = W.hourly_rv5(P['x'][0], F.ND); P['hv'], P['st'] = F.daily_inputs(P['rv'], P['x'][0][1439::1440])
        return P
    def har():
        p = path(); lc = p['x'][0]; rv = p['rv'].sum(1); idx = pd.to_datetime((np.arange(F.ND) + W.D2013) * 86400, unit='s', utc=True); MG = lib.snap('magnitude'); D = pd.DataFrame(dict(c=np.exp(lc[1439::1440]), rv=np.sqrt(rv)), index=idx); X = MG.features(D, True); y, thr, now = MG.target(D, 1); ok = X.notna().all(axis=1) & thr.notna() & (X.index >= lib.T('2016-01-01')); X, now = X[ok], now[ok]
        pred, fac, *_ = lib._walk_lstsq(X.values, np.log(now.shift(-1)).values, None, 1, MG.SPEC['refit_rows'], MG.SPEC['min_train'], True); v = pd.Series(np.exp(2 * pred) * fac, index=X.index).reindex(idx).values; e = lib.ewma_sigma(pd.Series(np.exp(lc[1439::1440]), index=idx)).values ** 2; want = np.where(np.isfinite(v), v, e); h = p['hv'][1:]; err = np.nanmax(np.abs(h / want[:-1] - 1)[25:]); first = int(np.flatnonzero(np.isfinite(v))[0]); r5 = np.diff(np.r_[0., lc[4::5]]) ** 2; er = np.abs(r5.reshape(F.ND, 288).sum(1) / rv - 1).max()
        c = np.log(np.exp(lc[1439::1440])); st = np.sign(c[20:-1] - c[:-21]); return err < 1e-7 and first == F.A18 - 1 and er < 1e-9 and np.array_equal(st, p['st'][21:]), f'HAR sigma-hat^2 (har5_cal_bc, EWMA before it) against the snapshot\'s features and lib\'s walk: largest relative error {err:.0e}; the first HAR forecast is for 2018-01-01 {first == F.A18 - 1}; RV5 equal ({er:.0e}); T20 equal'
    R.run('C1-har', "sigma-hat, RV5 and the trend state against lib and the snapshot", har)

    def depth():
        T = lib.snap('tf28'); p = path(); lc, lh, ll = (x[:1440 * 40] for x in p['x']); o = np.exp(np.r_[0., lc[:-1]]); em = np.arange(len(lc), dtype=np.int64) + 1440 * W.D2013; rows = T.minute_rows(em, o, np.exp(lh), np.exp(ll), np.exp(lc), np.ones(len(lc), np.int64)); B = F.hour_blocks(lc, lh, ll); w = 0.
        for L in (4, 12):
            dd, ru = F.candle_depths(*B, L); m = T.merge(rows, f'{L}h'); w = max(w, np.abs(m['dd_in'] - dd[::L]).max(), np.abs(m['ru_in'] - ru[::L]).max())
            for off in (1, 3): k = (np.arange(len(lc)) - off * 60) // (L * 60); g = T.group({a: b[off * 60:] for a, b in rows.items()}, k[off * 60:]); n = (len(lc) - off * 60) // (L * 60); w = max(w, np.abs(g['dd_in'][:n] - dd[off::L][:n]).max(), np.abs(g['ru_in'][:n] - ru[off::L][:n]).max())
        return w < 1e-12, f'dd_in and ru_in of 4h and 12h candles at offsets 0, 1 and 3 hours against tf28.merge and tf28.group: largest error {w:.0e}'
    R.run('C1-depth', "the candle's certain fall and rise against the snapshot's tf28", depth)

    def cmq():
        g = g_(4); nd = 90; n = nd * 24 - 3; dd = np.abs(g.standard_normal(n)) * .01; ru = np.abs(g.standard_normal(n)) * .012; sig = np.repeat(.01 + .002 * g.random(nd), 1); st = np.where(np.arange(nd) // 7 % 2, 1, -1); L = 4; a17, a18 = 5, 40; lc, lb = F.cmq_losses(dd, ru, sig, st, L, a17, a18, 30, F.TAUS); w = 0.; c = 0
        for i in list(range(a18 * 24, n, 37)):
            Rr = a18 * 24 + (i - a18 * 24) // 720 * 720; j = np.arange(a17 * 24, Rr - L + 1); up = st[i // 24] > 0; y = (dd if up else ru); z = y / sig[np.arange(n) // 24]; s = (st[j // 24] > 0) == up; pin = lambda q: float(np.mean([max(t * (z[i] - v), (t - 1) * (z[i] - v)) for t, v in zip(F.TAUS, q)])); w = max(w, abs(pin(np.quantile(z[j], F.TAUS)) - lb[i]), abs(pin(np.quantile(z[j[s]], F.TAUS)) - lc[i])); c += 1
        return w < 1e-12, f'{c} candles: cond and blind pinball losses with label-closed expanding quantiles against numpy.quantile, largest error {w:.0e}'
    R.run('C1-cmq', 'CMQ against a plain version', cmq)

    def cmr():
        p = path(); nd = 30; n = nd * 1440; lc, lh, ll = (x[:n] for x in p['x']); g = g_(5); sig = .02 + .01 * g.random(nd); st = np.where(g.random(nd) < .5, 1, -1); last = np.zeros(nd, bool); last[8] = True; w = 0.; ev = 0; over = 0
        for LM, step in ((60, 5), (240, 60)):
            Y, B, G_, K, dr = F.cmr_events(lc, lh, ll, sig, st, LM, step, 1, 4, nd, last, .005); y2 = np.zeros_like(Y); b2 = np.zeros_like(Y); k2 = np.zeros_like(Y); d2 = np.zeros((2, nd)); ctl = {}
            quant = lambda t0, m, d: (lc[t0 + LM - 1] - lc[t0 + m + 1]) / (sig[d] * math.sqrt((LM - m - 2) / 1440))
            for d in range(1, nd): ctl[d] = [[quant(t0, m, d) for t0 in range(d * 1440, (d + 1) * 1440, step) if t0 + LM <= n for m in range(LM - 2) if m * 10 // LM == q] for q in range(10)]
            for d in range(4, nd):
                for t0 in range(d * 1440, (d + 1) * 1440, step):
                    if t0 + LM > n or (last[d] and t0 + LM > (d + 1) * 1440): continue
                    o = lc[t0 - 1]; hit = np.flatnonzero(np.exp(ll[t0:t0 + LM] - o) <= 1 - .005) if st[d] > 0 else np.flatnonzero(np.exp(lh[t0:t0 + LM] - o) >= 1 + .005)
                    if not len(hit): continue
                    m = int(hit[0])
                    u = 0 if st[d] > 0 else 1
                    if m + 2 > LM - 1: d2[u, d] += 1; continue
                    c = [v for e in range(1, d - 1) if st[e] == st[d] for v in ctl[e][m * 10 // LM]]
                    if not c: continue
                    v = quant(t0, m, d) - np.mean(c); q = (t0 % LM) // step; D = (t0 + m + 1) // 1440; over += D > d; y2[u, D, q] += v; b2[u, D, q] += v * sig[d] * math.sqrt((LM - m - 2) / 1440) * 1e4; k2[u, D, q] += 1; ev += 1
            w = max(w, np.abs(Y - y2).max(), np.abs(B - b2).max(), np.abs(K - k2).max(), np.abs(dr - d2).max())
        # a single fall late in the evening of day 6 (4h candles from every hour): it falls in minute 23:58, so the order is decided at 23:59, or in 23:59, so at 00:00
        lab = []
        for m0 in (1438, 1439):
            a = np.zeros(n); b = np.zeros(n); t = 6 * 1440 + m0; a[t:] = -.006; b[t:] = -.006; k = F.cmr_events(a, np.zeros(n), b, sig, np.ones(nd, np.int64), 240, 60, 1, 4, nd, np.zeros(nd, bool), .005)[3]; lab.append((k[0, 6].sum(), k[0, 7].sum(), k.sum()))
        day = lab == [(3., 0., 3.), (0., 3., 3.)]
        return w < 1e-8 and ev > 300 and over > 10 and day, f'{ev} events, {over} of them decided on the day after their candle started and counted there; a fall in minute 23:58 belongs to that day and one in 23:59 (decided at 00:00) to the next {day}; first 0.5% minute, entry two minutes later, the control by state and elapsed decile over closed days, drops and the horizon rule against a plain loop, largest error {w:.0e}'
    R.run('C1-cmr', 'CMR against a plain version', cmr)

    def tfb():
        V = v011_functions(('_fw_add', '_fw_kth', '_fw_q', '_r53_static', '_pid')); p = path(); hc = np.r_[0., p['x'][0][59::60]][:24 * 900]; r = np.r_[0., np.diff(hc)]; s2 = float(np.var(r[:500])); sg = []; w = []
        for x in r: s2 = .94 * s2 + .06 * x * x; sg.append(math.sqrt(s2))
        sg = np.array(sg); N = len(r); cs = np.r_[0., np.cumsum(r)]
        import scipy.stats as st
        for h in F.TFB_L:
            fut = np.full(N, np.nan); fut[:N - h] = cs[h + 1:N + 1] - cs[1:N - h + 1]; z = fut / (sg * math.sqrt(h)); si = np.flatnonzero(np.isfinite(z)); vals = z[si]; end = si + h + 2; order = np.argsort(vals, kind='stable'); rank = np.empty(len(vals), np.int64); rank[order] = np.arange(len(vals)); Jo = np.arange(24 * 120, N); no = np.full(len(si), -1, np.int64)
            b = V['_r53_static'](rank, vals[order], end.astype(np.int64), no, Jo, np.full(len(Jo), -1, np.int64), 24 * 365, 2000, 500); ts = pd.to_datetime(Jo * 3600 + W.D2013 * 86400, unit='s', utc=True); wk = (ts.dayofweek >= 5).astype(float); T = len(Jo); Cs = 2 / math.pi * (math.ceil(math.log(T) * 10.) - 1 / math.log(T)); eta = .005 / (2 * st.norm.pdf(st.norm.ppf(.9))); f = np.flatnonzero(np.isfinite(b[:, 0]))[0]
            q, ms, *_ = V['_pid'](Jo, z[Jo], b[:, 1], float((b[f, 2] - b[f, 0]) / 2), sg[Jo], np.asarray(wk), h, .2, eta, 10., Cs, 24, 1000, True); k = sg[Jo] * math.sqrt(h); ri = LS.interval_score(z[Jo] * k, b[:, 0] * k, b[:, 2] * k, .2); pi = LS.interval_score(z[Jo] * k, (b[:, 1] - q) * k, (b[:, 1] + q) * k, .2); mine = F.tfb_scores(hc, h); ok = np.isfinite(ri) & np.isfinite(pi); w += [np.abs(mine[0, Jo][ok] / ri[ok] - 1).max(), np.abs(mine[1, Jo][ok] / pi[ok] - 1).max(), np.abs(mine[2, Jo][ok] - ms[ok]).max(), float((np.isfinite(mine[1, Jo]) != np.isfinite(pi)).sum())]
        return max(w) < 1e-8, f"R53's and the conformal PID's interval scores and misses at 2h and 12h against V0.11's own functions (from its source text) on 900 days: largest relative error {max(w):.0e}"
    R.run('C1-tfb', "TFB's bands are B7.5's", tfb)

    def tfr():
        p = path(); rv = p['rv']; o, cs, Y = F.hier_targets(rv); b = F.benchmark_nodes(rv, p['hv'], o); flat = rv.ravel() * 1e4; w = []; g = g_(6)
        for i in g.integers(0, len(o), 40):
            j = int(g.integers(45)); L, k = F.NODES[j]; a = o[i] + (k - 1) * L; w.append(abs(flat[a:a + L].sum() / Y[i, j] - 1)); R0 = F.A17 + (o[i] // 24 - F.A17) // 30 * 30; pr = rv[F.A16:R0].sum(0); pr = pr / pr.sum(); w.append(abs(p['hv'][o[i] // 24] * 1e4 * sum(pr[h % 24] for h in range(a, a + L)) / b[i, j] - 1))
        fit = F.har_base(cs, o, b, Y); R0 = (F.A18 - F.A17) * 24; f, A, V = fit(R0 - 23, R0, R0 + 720); R1 = R0 + 720; f, A, V = fit(R1 - 23, R1, R1 + 720); n = R1 - 23; res = []; e2 = np.empty((n, 45)); q = np.empty((720, 45))
        for j, (L, k) in enumerate(F.NODES):
            X = np.column_stack([np.ones(R1 + 720), np.log(cs[o[:R1 + 720]] - cs[o[:R1 + 720] - L]), np.log((cs[o[:R1 + 720]] - cs[o[:R1 + 720] - 5 * L]) / 5), np.log((cs[o[:R1 + 720]] - cs[o[:R1 + 720] - 22 * L]) / 22), np.log(b[:R1 + 720, j])]); c = np.linalg.lstsq(X[:n], np.log(Y[:n, j]), rcond=None)[0]; h = np.exp(X @ c); s = float((Y[:n, j] / h[:n]).mean()); q[:, j] = h[R1:] * s; e2[:, j] = Y[:n, j] - h[:n] * s
        w1 = np.abs(q / f - 1).max(); C = e2.T @ e2; w2 = np.abs((A - C) / np.sqrt(np.outer(np.diag(C), np.diag(C)))).max(); D = (e2 ** 2).T @ (e2 ** 2); w3 = np.abs(V / D - 1).max(); Wc, lam = F.shrink(C, D, n); xs = e2 / np.sqrt((e2 ** 2).mean(0)); r = xs.T @ xs / n; v = ((xs ** 2).T @ (xs ** 2) - (xs.T @ xs) ** 2 / n) / (n * (n - 1.)); of = ~np.eye(45, dtype=bool); l2 = float(np.clip(v[of].sum() / (r[of] ** 2).sum(), 0, 1)); w4 = abs(lam / l2 - 1)
        M = F.mint_rows(Wc); Wi = np.linalg.inv(Wc); Gm = np.linalg.solve(F.SMAT.T @ Wi @ F.SMAT, F.SMAT.T @ Wi); w5 = np.abs(M - F.SMAT[F.FIRST] @ Gm).max(); coh = F.SMAT @ g.random(24); w6 = np.abs(M @ coh - coh[F.FIRST]).max(); ok = max(w) < 1e-9 and w1 < 1e-6 and w2 < 1e-5 and w3 < 1e-3 and w4 < 1e-9 and w5 < 1e-6 and w6 < 1e-6
        return ok, f'node sums and benchmark (a) {max(w):.0e}; the base log-HARs at a refit against numpy.linalg.lstsq with the Duan factor {w1:.0e}; residual moments {w2:.0e}, {w3:.0e}; shrinkage intensity {w4:.0e}; the MinT rows {w5:.0e}; coherent forecasts unchanged {w6:.0e}'
    R.run('C1-tfr', 'TFR: nodes, benchmark, base fits and MinT against plain linear algebra', tfr)

    def hwo():
        rv, H0, H1 = W.hw_world(W.rng_of(2, 4, 102, 0), W.words_of(2, 4, 102, 1), 40, W.profile('cos1.5'), 10, .025, W.profile('cos1.5')); o = np.arange(24, 24 * 48); m = F.hw_optimal(H0, H1, o); w = 0.
        for i in range(0, len(o), 7):
            d, h = divmod(int(o[i]), 24); q = np.array([(H1 if (h > 0 and h + s < 24) else H0)[d + (h + s) // 24, (h + s) % 24] for s in range(24)]); w = max(w, np.abs(F.SMAT @ q / m[i] - 1).max())
        s, gain, n = F.hw_noise_sd(); return w < 1e-9 and abs(gain - .045) < 1e-6 and .03 < s < .2, f'the optimal node forecasts equal the hourly rule and are coherent ({w:.0e}); the noise SD {s:.4f} gives an oracle reconciliation gain of {gain:.4f} (0.045) on {n:,} calibration origins'
    R.run('C1-hw-optimal', "HW's coherent optimal base forecasts and the noise at delta*", hwo)

    def win():
        x = np.full(F.ND * 24, 1.); x[(F.A22 * 24 - 3):F.A22 * 24] = 99.; d, q = F.daily(x, 4, 4); a = np.arange(F.ND * 24, dtype=float); d2, q2 = F.daily(a, 1, 24); ok = np.nanmax(d) == 1. and abs(d2[100] - (100 * 24 + 11.5)) < 1e-9 and q2[5, 100] == 2405. and F.ND == 4725 + 365 and (F.A22 - F.A18, F.AE - F.A22) == (1461, 1438)
        return ok, 'candles that close after the end of their window are left out of it; the daily clock and the phases average the right hours; S1i 1,461 days, S2 1,438'
    R.run('C1-clock', 'the daily clock, the phases and the horizon rule', win)


# ===================================================================================================================== gates
def t_gates(R):
    def plantf():
        g = g_(7); T = F.ND; c = np.zeros(6, int); A = []; keep = []
        for w in range(6): D = np.full((2, T), np.nan); L = np.full((2, T), np.nan); D[:, F.A18:] = g.standard_normal((2, T - F.A18)) * .1 + .01; L[:, F.A18:] = 1 + .2 * g.random((2, T - F.A18)); u = (float(g.random()), g.random(F.NSC), g.random(F.NSC)); A.append(F._flat('CMQ', F.forecast_family(D, L, [np.repeat(D[j][None], k, 0) for j, k in enumerate(G.PHASES['CMQ'])], [np.repeat(L[j][None], k, 0) for j, k in enumerate(G.PHASES['CMQ'])], 10., u))); A[-1]['CMQ_ep'] = np.array([50., 10.]); keep.append((D, L, u))
        B = {k: np.array([a[k] for a in A]) for k in A[0]}; f = G.Family('CMQ', B, c, np.zeros(6, int)); d = .06; s = f.at(d); w = []
        mu = np.mean([[np.nanmean(D[j, F.A18:F.AE]) for j in (0, 1)] for D, _, _ in keep], 0)
        for i, (D, L, u) in enumerate(keep):
            X = (1 - d) * (D - mu[:, None]) + d * L; x = X[:, F.A18:F.AE]; b = B['CMQ_block'][i]; idx = S.sb_draw(u[0], u[1], u[2], b)
            for j in (0, 1): se = math.sqrt(S.hac(x[j]) / F.NSC); sb = math.sqrt(S.sb_var(x[j], b)); w += [abs(s['M'][i, j, 0] - x[j].mean()), abs(s['se'][i, j] / se - 1), abs(s['sb'][i, j] / sb - 1), abs(s['Z'][i, j] - (x[j][idx].mean() - x[j].mean()) / sb), abs(s['phm'][i, j, 0] - x[j].mean()), abs(s['phs'][i, j, 0] / se - 1)]
            w.append(abs(s['V'][i, 0, 1] - (S.sb_var(x[0] + x[1], b) - S.sb_var(x[0] - x[1], b)) / 4) / s['sb'][i, 0] ** 2)
        f0 = G.Family('CMQ', B, c, np.zeros(6, int), centred=False); s0 = f0.at(d)
        for i, (D, L, u) in enumerate(keep):
            for j in (0, 1): w.append(abs(s0['M'][i, j, 0] - ((1 - d) * D[j, F.A18:F.AE] + d * L[j, F.A18:F.AE]).mean()))
        return max(w) < 1e-8, f'means, fixed-b and bootstrap standard errors, the resampled statistics and the phases at a planted 6% against the planted daily series themselves, centred and, as CMQ has a reading of it, uncentred: largest error {max(w):.0e}'
    R.run('C1-plant', "the stored statistics give every planted effect exactly", plantf)

    def tests():
        g = g_(8); n = 20000; J = 4; rho = .8; ch = np.linalg.cholesky(np.full((J, J), rho) + (1 - rho) * np.eye(J)); f = G.Family.__new__(G.Family); f.fam = 'CMR'; f.J = J; mk = lambda m: dict(M=(g.standard_normal((n, J)) @ ch.T + m)[:, :, None], sb=np.ones((n, J)), Z=g.standard_normal((n, J)) @ ch.T, V=np.repeat((ch @ ch.T)[None], n, 0)); r, c, _, _ = f.tests(mk(0.)); a = {k: float(r[k].any(1).mean()) for k in ('maxt', 'holm', 'pooled')}
        m = np.array([0., 0., 3., 3.]); r2, _, _, _ = f.tests(mk(m)); fw = float(r2['maxt'][:, :2].any(1).mean()); from_ = r2['maxt']; mono = True; P = S.holm_rows(np.array([[.01, .02, .03, .04]]))
        ok = abs(a['maxt'] - .05) < .006 and a['holm'] < .05 and abs(a['pooled'] - .05) < .006 and fw < .056 and np.allclose(P, [[.04, .06, .06, .06]]) and abs(c['maxt_crit'] - 2.05) < .15
        return ok, f'20,000 null worlds of 4 members at correlation 0.8: max-t {a["maxt"]:.4f}, Holm {a["holm"]:.4f}, pooled {a["pooled"]:.4f}; critical value {c["maxt_crit"]:.3f}; two members planted: false rejections of the step-down {fw:.4f}'
    R.run('C1-familytests', 'max-t with step-down, Holm and the pooled statistic hold their level', tests)

    def f6():
        g = g_(9); n = 1_000_000; w = []
        for rho in (.3, .5, .8): z = g.standard_normal((n, 2)); a = z[:, 0]; b = rho * a + math.sqrt(1 - rho ** 2) * z[:, 1]; h = a >= 2.125; w.append(abs(float(((b > 0) & (b >= -1.645))[h].mean()) - G.f6_normal(rho, 1)))
        return max(w) < .01, f"F6's keep rate of a null pass against 1 million simulated pairs at correlations 0.3, 0.5 and 0.8: {[round(G.f6_normal(r, 1), 3) for r in (.3, .5, .8)]} (review-power RB: 0.78, 0.92, 0.999), largest error {max(w):.3f}"
    R.run('C1-f6', "F6's null keep rate", f6)

    def prog():
        L = np.linalg.cholesky(np.eye(17) * .4 + .6); mk = lambda k, n: tuple(np.array(x) for x in zip(*[G.program_world(k, w, L) for w in range(n)])); a, b = mk(0, 300), mk(1, 300); proc = dict(CMQ='maxt', CMR='holm', TFR='pooled', TFB='holm'); r = G.program_study(a, b, proc, dict(HV1=8., CMR=10., TFB=14.), {}); w = r['as_written']; t = r['tighter']; pl = b[2]
        kb = {'HV2-buy': 2.}; Xk = a[0].copy(); Xk[:, 1, :5] = 4. * np.sqrt(Xk[:, 1, 7])[:, None]; kap_bar = [bool(G.program_pass(Xk, a[1], np.zeros(Xk.shape[:2]), proc, dict(HV1=8., CMR=10., TFB=14.), k_, t_)[0][:, 1].any()) for k_, t_ in (({}, True), (kb, True))]; Xk[:, 1, :5] = 7. * np.sqrt(Xk[:, 1, 7])[:, None]; kap_bar.append(bool(G.program_pass(Xk, a[1], np.zeros(Xk.shape[:2]), proc, dict(HV1=8., CMR=10., TFB=14.), kb, True)[0][:, 1].all()))
        ff = lambda x: G.program_study(a, b, proc, dict(HV1=8., CMR=10., TFB=14.), {}, {'TFR': dict(procedure='pooled', by_world_type={'PW': dict(full_gate_fwer=.049), 'HW': dict(full_gate_fwer=x)})}); r1, r2 = ff(.05), ff(.0501); cond = (r1['conditions']['frame_family_full_gate_fwer']['exceeded'], r2['conditions']['frame_family_full_gate_fwer']['exceeded'], r2['tighter_screen_applies']) == (False, True, True) and r1['tighter_screen_applies'] == r['tighter_screen_applies'] == any(r['conditions'][k]['exceeded'] for k in ('program_fdr', 'family_fwer_in_the_program_worlds')) and set(r1['conditions']) == {'program_fdr', 'family_fwer_in_the_program_worlds', 'frame_family_full_gate_fwer'}
        cls = lambda c: sum(pl[:, i].sum() for i in range(17) if G.ARM_CLASS[G.PROG[G.FAM_OF[i]][0]] == c) / len(pl); ok = w['program_fwer'] < .2 and t['program_fwer'] <= w['program_fwer'] and w['ir_1.0']['power'] > w['ir_0.5']['power'] >= t['ir_0.5']['power'] and (cls('F-VOL'), cls('F-DIST'), cls('F-SLEEVE')) == (3, 3, 2) and len(G.ARMS) == 17 and w['arm_null_pass']['HV1'] == 0
        z = g_(1).standard_normal((500, 4)); z[:, 3] = 0.; K, const = G.arm_corr([z, z + 0.]); raised = 0
        for bad in (lambda: G.program_world(0, 0, L * np.nan), lambda: G.program_study((a[0] * np.nan, a[1], a[2]), b, proc, dict(HV1=8., CMR=10., TFB=14.), {})):
            try: bad()
            except ValueError: raised += 1
        ok = ok and kap_bar == [True, False, True] and cond and const == [3] and np.isfinite(K).all() and K[3].tolist() == [0., 0., 0., 1.] and raised == 2
        t0 = t['program_fwer']; X = a[0].copy(); X[:, :, 0:5] = G.SIDE[None, :, None] * 1.; allp, _ = G.program_pass(X, a[1], np.zeros(X.shape[:2]), proc, dict(HV1=8., CMR=10., TFB=14.), {}, True); return ok and allp.all(), f'17 arms in 5 families, 8 planted a world (3, 3, 2 as D6.4); 300 null worlds: FWER {w["program_fwer"]:.3f} as written, {t0:.3f} tighter; power {w["ir_0.5"]["power"]:.2f} and {w["ir_1.0"]["power"]:.2f} at IR 0.5 and 1.0; an overwhelming effect on every claimed side passes every arm {bool(allp.all())}; an arm whose statistic never varies gets correlation 0, and a value that is not finite stops the program step {raised == 2}; the tighter screen scales its bar of 3.0 by kappa for HV2 (t 4 passes at kappa 1, not at kappa 2) {kap_bar == [True, False, True]}; it applies when any one of its three conditions holds, a frame family at 0.0501 included {cond}'
    R.run('C1-program', "the program screen: families, planted set, seen bars, the tighter screen", prog)

    def guard():
        """one value that is not finite, or one variance of zero, in one world: the study stops instead of accepting a joint procedure at a rate of 0"""
        n = 60; J = 2; g = g_(2); C = np.repeat((np.eye(4) * .5 + .5)[None], n, 0) * 1e-4; cells = np.zeros(n, int); m = g.standard_normal((n, J, 2, 5)) * 1e-2; m[:, :, 1] = 1.; ph = np.full((n, J, 24, 5), np.nan)
        for j, k in enumerate(G.PHASES['CMQ']): ph[:, j, :k] = np.r_[0., 1., 1e-4, 0., 1e-4]
        base = dict(CMQ_m=m, CMQ_v=np.tile([1e-4, 0., 1e-4], (n, J, 1)), CMQ_ph=ph, CMQ_C=C, CMQ_z=g.standard_normal((n, 4)) * 1e-2, CMQ_block=np.full(n, 10.), CMQ_ep=np.full((n, 2), 50.)); cp = lambda: {k: v.copy() for k, v in base.items()}; mk = lambda A: G.study(G.Family('CMQ', A, cells, np.arange(n) % 2), {}); mk(cp()); hit = []
        def zero(A): A['CMQ_C'][3, 0, :] = 0.; A['CMQ_C'][3, :, 0] = 0.
        def planted(A): A['CMQ_v'][3, 0] = (1e-4, -1e-4 * .97 / .03 / 2 - 1e-4, 1e-4)             # positive at effect 0, zero or negative under a plant
        for nm, f in (('a resampled mean', lambda A: A['CMQ_z'].__setitem__((3, 0), np.nan)), ('a screen mean', lambda A: A['CMQ_m'].__setitem__((3, 0, 0, 0), np.nan)), ('a covariance', lambda A: A['CMQ_C'].__setitem__((3, 0, 1), np.inf)), ('a member without variance', zero), ('a fixed-b variance of 0', lambda A: A['CMQ_v'].__setitem__((3, 1, 0), 0.)), ('a phase mean', lambda A: A['CMQ_ph'].__setitem__((3, 1, 11, 0), np.nan)), ('a variance lost under a plant', planted)):
            A = cp(); f(A)
            try: mk(A)
            except ValueError: hit.append(nm)
        A = cp(); A['CMQ_m'][3, 0, 0, 3] = np.nan; f = G.Family('CMQ', A, cells, np.arange(n) % 2); s = f.at(0.); return len(hit) == 7 and f.undefined == 1 and not f.conditions(s)[0]['s3'][3, 0], f'the frame study stops on {", ".join(hit)}; an undefined window mean (no event in the window) is counted and fails its sign condition'
    R.run('C1-guard', 'the frame study refuses values that are not finite and variances that are not positive', guard)

    def single():
        """two world types of independent normal members: in one the first member's statistic is 1.5 times too wide"""
        n = 20000; g = g_(6); J = 2; sp = {}
        for ty, k in (('PW', 1.5), ('W0', 1.)):
            f = G.Family.__new__(G.Family); f.fam = 'TFB'; f.sp = G.SPEC['TFB']; f.J = J; f.n = n; z = g.standard_normal((n, J)); T = g.standard_normal((n, J)); T[:, 0] *= k
            f.at = (lambda T, z: lambda d: dict(M=T[:, :, None], sb=np.ones((n, J)), se=np.ones((n, J)), Z=z, V=np.repeat(np.eye(J)[None], n, 0)))(T, z); f.conditions = (lambda T: lambda s: (dict(a=np.ones((n, J), bool)), T))(T); sp[ty] = f
        rows, kap = G.single_tests(sp); q = {(r['member'], r['world_type']): r for r in rows}; a, b = q['TFB-2h', 'PW'], q['TFB-12h', 'W0']; u, v = q['any', 'PW'], q['any', 'W0']; import scipy.stats as st
        want = float(st.norm.sf(1.6449 / 1.5)); ok = abs(a['size_single_bootstrap'] - want) < .01 and abs(b['size_single_bootstrap'] - .05) < .006 and abs(kap['TFB-2h']['kappa'] - 1.5) < .06 and 1. <= kap['TFB-12h']['kappa'] < 1.04 and kap['TFB-2h']['worst_world_type'] == 'PW' and u['holm_bare_fwer'] > .08 and abs(u['holm_bare_fwer_scaled'] - .05) < .008 and v['holm_bare_fwer_scaled'] < .05
        return ok, f"a statistic 1.5 times too wide in one world type: size {a['size_single_bootstrap']:.3f} (exact {want:.3f}), kappa {kap['TFB-2h']['kappa']:.2f} (1.5) from the worst type; an exact one {b['size_single_bootstrap']:.3f} and {kap['TFB-12h']['kappa']:.2f}, never below 1; Holm's FWER {u['holm_bare_fwer']:.3f}, and {u['holm_bare_fwer_scaled']:.3f} with the critical values scaled by kappa"
    R.run('C1-single', "the size of the single tests beside Holm's rates and the kappa that corrects it", single)

    def tab():
        lad, st = HV.plan(True); lad2, st2 = HV.plan(False); g = g_(3); res = {}; mv = [i for i, x in enumerate(st) if x[0] == 'mv1']; opn = [i for i, l in enumerate(lad) if l[2] == 'open']
        for c in range(12):
            k = len(st) if c in W.DRIFTLESS else len(st2); mu = (c if c in W.DRIFTLESS else 1) * 1e-6; z = g.standard_normal((4000, k)); X = np.stack([mu + 1e-5 * z, np.full((4000, k), 1e-5), np.full((4000, k), 5e-4), *[np.full((4000, k), 99.)] * 4], 2); lo = np.zeros((4000, len(lad) if c in W.DRIFTLESS else len(lad2), 4)); lo[:, :, 3] = .25
            if c in W.DRIFTLESS: X[:, mv] = 0.; lo[:, opn, 2] = .01
            res[c] = (X, lo, np.full((4000, 6, 2), 50))
        m, cv, te, b, ext, sz = G.harvest_tables(res, 4000); h = b['hv1|day']; e = ext['hv1|p05|1000|day']; all_, tst = G.SETS; ok = h['kappa_low'] == max(1., -h['corrected_low'] / h['nominal']) and h['kappa_low'] >= 1 and abs(e['most_negative']) < .1 and abs(e['least_negative'] - 3e-6 * 36500) < .05 and h['complete'] and abs(h['nominal'] - LS.fixedb_cv(.95, .1)) < 1e-12 and len({(x['statistic'], x['match']) for x in cv}) == 6 and not G.harvest_tables(res, 4001)[3]['hv1|day']['complete'] and h['two_sets'][all_] == h['two_sets'][tst]
        # MV1: two identical ladders in every driftless world; and the reading in which the daily twin pays for its own trades
        rm = next(x for x in m if x['statistic'] == 'mv1' and x['fill_rule'] == 'p05'); em = ext['mv1|p05|1000|raw']; rh = next(x for x in m if x['statistic'] == 'hv1' and x['match'] == 'day' and x['fill_rule'] == 'p05' and x['size_usd'] == 1000); nod = rm['mu0_cell0_pts_yr'] == rm['te_cell3_pts_yr'] == rm['mu0_most_negative_pts_yr'] == em['most_negative'] == G.NO_DIFF and rm['worlds_differing_cell0'] == 0 and em['centre_most_negative'] == 0. and [x['cell'] for x in em['cell_states_with_no_difference']] == [0, 1, 2, 3] and not e['cell_states_with_no_difference'] and rh['worlds_differing_cell0'] == 4000 and abs(rh['mu0_twin_pays_cell1_pts_yr'] - rh['mu0_cell1_pts_yr'] - .01 * 2e-4 * 36500) < 1e-9
        i5 = [i for i, x in enumerate(st2) if x[0] == 'hv2_buy']; q = [x.copy() for x in res[5]]
        # cell 5 of HV2-buy: 1,000 worlds without variance, 1,000 whose gate stays open in a window, 90 with five differing days and a huge t (2.25% of all
        # worlds, 4.3% of the 2,090 with a test); so the quantile over all worlds does not see them and the one over the worlds with a test does
        q[0][:1000, i5, 1] = 0.; q[2][1000:2000] = 0; j5 = np.ix_(range(2000, 2090), i5); q[0][j5[0], j5[1], 0] = 1.; q[0][j5[0], j5[1], 3:7] = 5.; res2 = dict(res); res2[5] = tuple(q); _, cv2, _, b2, *_ = G.harvest_tables(res2, 4000); r5 = next(x for x in cv2 if x['statistic'] == 'hv2_buy' and x['match'] == 'day' and x['cell'] == 5); k2 = b2['hv2_buy|day']; rd = k2['readings_not_registered']['worlds with at least 10 differing days in each window']
        two = r5['worlds_no_variance'] == 1000 and r5['worlds_gate_open_in_a_window'] == 1000 and (r5['worlds'], r5['worlds_with_a_test']) == (4000, 2000) and r5['q_high'] < 3 and r5['q_high_tested'] > 1e3 and r5['q_high_more_extreme'] == r5['q_high_tested'] and k2['kappa_high'] == k2['two_sets'][tst]['kappa_high'] > 1e3 and k2['two_sets'][all_]['kappa_high'] < 1.4 and k2['set_high'] == tst and k2['where_high']['cell'] == 5 and k2['where_high']['worlds'] == 2000 and k2['kappa'] == max(k2['kappa_low'], k2['kappa_high']) and rd['kappa_high'] < 1.4 and b2['hv1|day']['kappa_low'] == h['kappa_low']
        # three worlds with a test in one cell state: no floor, their quantile enters; and an open t counts in the first set although a window has no differing day
        q = [x.copy() for x in res[6]]; q[0][3:, i5, 1] = 0.; q[0][:3, i5, 0] = -1.; res3 = dict(res); res3[6] = tuple(q); k3 = G.harvest_tables(res3, 4000)[3]['hv2_buy|day']; few = k3['kappa_low'] > 1e3 and k3['where_low']['worlds'] == 3 and k3['set_low'] == tst; q[0][:, i5, 1] = 1e-5; q[0][:, i5, 0] = -1.; q[0][:, i5, 4] = 0.; k4 = G.harvest_tables(res3, 4000)[3]['hv2_buy|day']; few = few and k4['set_low'] == all_ and k4['kappa_low'] > 1e3 and k4['two_sets'][tst]['cell_states_without_such_a_world'] == 6
        # 200 worlds of cell 7 that differ on every day, but by less than a cent on 48 days or more of each window, with a huge t: they set the registered kappa and the reading by
        # differing days, and leave both readings by days that matter
        q = [x.copy() for x in res[7]]; q[0][:200, i5, 0] = -1.; q[0][:200, i5, 5] = 29.; q[0][200:400, i5, 5:7] = 59.; res4 = dict(res); res4[7] = tuple(q); _, cv4, _, b4, *_ = G.harvest_tables(res4, 4000); k5 = b4['hv2_buy|day']; rn = k5['readings_not_registered']; nm = [w for *_, w in G.FLOORS]; r7 = next(x for x in cv4 if x['statistic'] == 'hv2_buy' and x['match'] == 'day' and x['cell'] == 7)
        big = len(nm) == 5 and list(rn) == nm and k5['kappa_low'] > 1e3 and rn[nm[2]]['kappa_low'] > 1e3 and rn[nm[3]]['kappa_low'] < 1.4 and rn[nm[4]]['kappa_low'] < 1.4 and (r7['worlds_60_days'], r7['worlds_30_days_that_matter'], r7['worlds_60_days_that_matter']) == (4000, 3800, 3600) and rn[nm[3]]['worlds_per_gate_state_and_cell']['gate closed on 0.1 of the days, episodes of 14 days']['cell 7'] == 3800 and rn[nm[3]]['worlds_per_gate_state_and_cell']['gate closed on 0.5 of the days, episodes of 60 days']['cell 0'] == 4000
        # the two lot-count rules: their own rows, centres and critical values; HV1's condition at 85 USD takes the more negative centre
        q = [x.copy() for x in res[3]]; ip = [i for i, x in enumerate(st) if x[:5] == ('hv1', HV.F_PRICE, 85, -1, 'day')]; q[0][:, ip, 0] -= 5e-5; res5 = dict(res); res5[3] = tuple(q); q = [x.copy() for x in res[5]]; q[0][:, [i for i, x in enumerate(st2) if x[:5] == ('hv1', HV.F_PRICE, 85, -1, 'day')], 0] *= 100.; res5[5] = tuple(q); m5, cv5, te5, b5, x5, s5 = G.harvest_tables(res5, 4000); rows = {(x['n_rule'], x['size_usd']): x for x in m5 if x['statistic'] == 'hv1' and x['match'] == 'day' and x['fill_rule'] == 'p05'}; pc = G.proposal_centre(x5, True); hv = next(x for x in m5 if x['statistic'] == 'hv2_soft' and x['n_rule'] == 'price')
        rule = set(rows) == {('value', 1000), ('value', 85), ('value', 250), ('price', 85), ('price', 250)} and abs(rows['price', 85]['mu0_most_negative_pts_yr'] - (3e-6 - 5e-5) * 36500) < .05 and abs(rows['value', 85]['mu0_most_negative_pts_yr']) < .05 and pc['most_negative_pts_yr'] == dict(value=rows['value', 85]['mu0_most_negative_pts_yr'], price=rows['price', 85]['mu0_most_negative_pts_yr']) and pc['mean_must_be_below_pts_yr'] == rows['price', 85]['mu0_most_negative_pts_yr'] and (hv['share_days_N0_cell0'], hv['share_days_N0_comparator_cell0'], rows['price', 85]['share_days_N0_cell3'], rows['price', 85]['share_days_N0_comparator_cell3']) == (.25, .25, .25, None)
        rule = rule and len(s5) == 24 and b5 == b and {k for k in s5 if s5[k] != sz[k]} == {'hv1|price|85|day'} and s5['hv1|price|85|day']['kappa_low'] > 20 and s5['hv1|price|85|day']['where_low']['cell'] == 5 and all(x['complete'] for x in s5.values()) and all((x['n_rule'], x['size_usd'], x['match']) == (k.split('|')[1], int(k.split('|')[2]), k.split('|')[3]) for k, x in s5.items())
        rule = rule and {(x['n_rule'], x['size_usd']) for x in cv5} == {('value', 1000), ('value', 85), ('value', 250), ('price', 85), ('price', 250)} and sorted({x['ladder'] for x in te5 if x['n_rule'] == 'price'}) == ['lot rule 250 USD, N by price', 'lot rule 85 USD, N by price']
        return ok and nod and two and few and big and rule, f"worlds that differ every day by an amount without meaning set the registered kappa and leave the readings over at least 30 and 60 days that matter, whose worlds are counted per cell and gate state {big}; both lot-count rules have their own rows, centres and critical values, and HV1's condition at 85 USD takes the more negative centre {rule}; kappa is corrected over nominal and never below 1 (drag {h['kappa_low']:.3f}); the centres are the extremes of the four driftless cells ({e['most_negative']:.3f}, {e['least_negative']:.3f} points a year); a statistic that is zero in every world reads 'no difference' and leaves the extremes {nod}; the critical value that binds is the more extreme of the quantile over all worlds and the one over the worlds with a test, each with its number of worlds {two}, without a floor on that number {few}; an incomplete cell marks the arm (rule (d))"
    R.run('C1-tables', "zero-skill means and size-corrected critical values", tab)

    def evw():
        """CMR's event-weighted mean on planted numbers: the driftless cells only, each world type by itself, the standard error by cell"""
        g = g_(5); cells = np.repeat([0, 1, 2, 3, 7], 50); mk = lambda c, sh: dict(cells=c, CMR_mev=g.standard_normal((len(c), 4)) * .01 + sh, CMR_m=np.full((len(c), 4, 5), .03)); T = dict(PW=mk(cells, 0.), W0=mk(np.zeros(80, int), 0.)); T['PW']['CMR_mev'][cells == 7] = 9.; T['W0']['CMR_mev'][:, 2] += .02; o = RUN.Run.__new__(RUN.Run); o.rows_m = []; r = o.event_weighted(T); x = T['PW']['CMR_mev'][:200, 0]; a = r['by_member']['CMR-1h R-up']['PW']; se = math.sqrt(sum(x[i:i + 50].var(ddof=1) / 50 for i in (0, 50, 100, 150))) / 4
        ok = close(a['event_weighted'], float(x.mean())) and close(a['se'], se) and a['worlds'] == 200 and close(a['daily_average'], .03) and len(o.rows_m) == 8 and not r['within_0_005_on_every_driftless_world_type'] and not r['by_member']['CMR-4h R-up']['W0']['event_weighted_within_0_005_of_zero']
        p = small_world(3); rv = W.hourly_rv5(p[0], F.ND); hv, s = F.daily_inputs(rv, p[0][1439::1440]); fam = F.cm_families(*p, hv, s, 1, 0, 990); w = 0.
        for j, (h, side) in enumerate(F.CMR_ARMS): Y, _, _, K, _ = F.cmr_events(*p, np.sqrt(hv), s, h * 60, 5 if h == 1 else 60, F.A17, F.A18, F.ND, F.LAST, F.MOVE); u = 1 if side > 0 else 0; y = Y[u, F.A18:F.AE]; k = K[u, F.A18:F.AE]; dd = k.sum(1) > 0; w = max(w, abs(fam['CMR_mev'][j] - y.sum() / k.sum()), abs(fam['CMR_m'][j, 0] - (y.sum(1)[dd] / k.sum(1)[dd]).mean()), abs(fam['CMR_ev'][j] - k.sum()))
        return ok and w < 1e-12, f'one row per member and world type over the driftless cells, the standard error from the cells ({a["se"]:.5f}); in a world the estimate is the sum over all events divided by their number, beside the mean of the daily averages (error {w:.0e})'
    R.run('C1-event-weighted', "CMR's event-weighted null mean, a reading", evw)

    def dis():
        K = RUN.discount_K(); x = np.concatenate([G.discount_chunk(0, 900 + i, (1, 145), 200) for i in range(5)]); q = np.quantile(x[:, :, 0], .95, 0); ok = K['primary'] == sum(K['parts'].values()) and 145 in K['list'] and abs(float(x[:, 0, 0].std()) - 1) < .12 and 2.3 < q[1] < 3.6
        return ok, f"K = {K['primary']} = {' + '.join(str(v) for v in K['parts'].values())}; one series: SD of t {x[:, 0, 0].std():.2f}; the best of 145 at correlation 0.3: 95th percentile {q[1]:.2f}"
    R.run('C1-discount', 'the contamination discount and the composition of its K', dis)


# ===================================================================================================================== the runner
def t_runner(R):
    mine = [os.path.join(l2t.R12, f) for f in sorted(os.listdir(l2t.R12)) if f.startswith('l2_c1_') and f.endswith('.py')]
    def scan():
        hits = l2_k4.spawn_calls(mine + [os.path.abspath(__file__)]); raw = [x for f in mine for x in lib.audit_raw_calls(f)]; src = ''.join(open(f, encoding='utf-8').read() for f in mine); reads = [w for w in ('histstore', 's3_open', 's3_reads', '.minutes(', '.m1(', 'store()', 'vault_open(') if w in src]
        return not hits and not raw and not reads, f'{len(mine)} files: no call that starts another program {not hits}; no raw name of a guarded function {not raw} {raw}; no minute store and no S3 opening named {not reads} {reads}'
    R.run('C1-scan', 'the C1 files start no other program, use no raw guarded name and open neither the store nor S3', scan)

    def rec():
        p = os.path.join(RUN.DEV, 'restart_test.json')
        if not os.path.exists(p): return False, 'cache/dev/C1/restart_test.json is missing: run cache/dev/C1/restart_test.sh'
        r = json.load(open(p, encoding='utf-8')); now = {f: RUN.sha(os.path.join(l2t.R12, f)) for f in RUN.CODE}; same = {k: v for k, v in r['code'].items()} == now; rd = json.load(open(os.path.join(RUN.DEV, 'READY.json'), encoding='utf-8')); match = all(rd['files'][f] == h for f, h in now.items()) and rd['mode'] == 'full' and rd['counts'] == RUN.FULL
        return same and match and r['ok'], f"run_full.sh at tiny counts in throw-away folders, on the present code {same}: killed at {r['killed_at_units']} units and started again, outputs equal by hash to an uninterrupted run {r['equal']}, one registration in each register {r['one_registration']}; a second start while it runs: exit {r['second_start']} (3); a changed file: exit {r['changed_file']} (4); READY.json holds the present code and the full counts {match}"
    R.run('C1-restart', 'run_full.sh: lock, hash check, kill and restart, one registration', rec)

    def err():
        d = os.path.join(l2t.TMPD, 'c1err'); import contextlib, io, shutil
        out = []
        for txt in (None, '{"mode": '):
            shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            if txt: open(os.path.join(d, 'READY.json'), 'w').write(txt)
            with contextlib.redirect_stdout(io.StringIO()): x = RUN.run(d)
            e = os.path.join(d, 'ERROR.txt'); out.append((x, os.path.exists(e) and 'Traceback' in open(e, encoding='utf-8').read()))
        shutil.rmtree(d, ignore_errors=True); return out == [(1, True), (1, True)], f'READY.json missing, then cut off in the middle: exit 1 and the traceback in ERROR.txt {out}'
    R.run('C1-error', 'an error before the run starts is written to ERROR.txt', err)

    def final():
        """the run of a throw-away folder; between the scheduler and the analysis one unit is taken away, or cut short, once for every kind"""
        import contextlib, io, shutil
        d = os.path.join(l2t.TMPD, 'c1final'); shutil.rmtree(d, ignore_errors=True); tiny = dict(harvest_driftless=2, harvest_drift=2, frames_pw_per_cell=1, frames_w0=2, frames_hw=2, program=20, discount=20, need=2); old = RUN.TEST; real = RUN.Run.run_units; log = io.StringIO()
        kinds = ('harvest_driftless', 'harvest_drift', 'discount', 'frames_pw', 'frames_w0', 'frames_hw', 'program_null', 'program_planted'); out = {}; do = {}
        def patched(self, us, *a, **k):
            real(self, us, *a, **k); u = next((u for u in us if u[0].startswith(do['kind'])), None) if do else None
            if u:
                p = self.path(u[0]); do['unit'] = u[0]
                if do['how'] == 'missing': os.remove(p)
                else: b = open(p, 'rb').read(); open(p, 'wb').write(b[:len(b) // 2])
        RUN.TEST = tiny; RUN.Run.run_units = patched; ctx = dict(noise=.1, ks=[1], chunk=20, corr=np.eye(17).tolist())                       # one world of each kind here, so that the forked workers find the functions compiled
        for k, a in (('harvest_drift', (4, 9000, 9001)), ('discount', (0, 0, 20)), ('program', (0, 0, 2)), ('frames_pw', ((0, 9000),)), ('frames_w0', ((0, 9000),)), ('frames_hw', ((0, 9000),))): RUN.compute(k, a, ctx)
        try:
            with contextlib.redirect_stdout(log):
                RUN.ready(d, 'test')
                for kind in kinds:
                    for how in ('missing', 'unreadable'):
                        do = dict(kind=kind, how=how); x = RUN.run(d); e = open(os.path.join(d, 'ERROR.txt'), encoding='utf-8').read() if os.path.exists(os.path.join(d, 'ERROR.txt')) else ''; o = [f for f in RUN.OUTFILES if os.path.exists(os.path.join(d, 'out', f))]
                        out[kind, how] = x == 1 and do['unit'] in e and ('is missing' if how == 'missing' else 'cannot be read') in e and not os.path.exists(os.path.join(d, 'DONE.json')) and not o
                        if how == 'unreadable': do.clear(); y = RUN.run(d); e = open(os.path.join(d, 'ERROR.txt'), encoding='utf-8').read(); out[kind, 'next start'] = y == 1 and 'a finished unit of an earlier start' in e; ck = [f for f in os.listdir(d) if f.startswith('ckpt_')][0]; k_ = [f for f in os.listdir(os.path.join(d, ck)) if f.startswith(kind) and os.path.getsize(os.path.join(d, ck, f)) and f[:-4] in e]; out[kind, 'named'] = len(k_) == 1; os.remove(os.path.join(d, ck, k_[0]))
                do = {}; last = RUN.run(d); q = json.load(open(os.path.join(d, 'DONE.json'), encoding='utf-8')); fin = last == 0 and q['units'] == q['units_planned'] and not os.path.exists(os.path.join(d, 'ERROR.txt'))
                o = RUN.Run(d); us = RUN.units(o.cn, o.sz); w0 = [u for u in us if u[1] == 'frames_w0']; os.remove(o.path(w0[0][0])); open(o.path(w0[1][0]), 'wb').write(b'x') if len(w0) > 1 else None
                o.cuts = [dict(rule='a', prefix='frames')]; cut = []
                for c in ([dict(rule='a', prefix='frames')], []):
                    o.cuts = c
                    try: n = len(o.arrays(w0[:1])); cut.append(n)
                    except RuntimeError: cut.append('raised')
        finally: RUN.TEST = old; RUN.Run.run_units = real
        shutil.rmtree(d, ignore_errors=True); bad = [k for k, v in out.items() if not v]; return not bad and len(out) == 32 and fin and cut == [0, 'raised'], f'one unit of each of the {len(kinds)} kinds taken away, then cut in half, after the scheduler had finished: every time exit 1, ERROR.txt with the name of the unit, no DONE.json and no output {not bad} {bad}; the next start refuses a unit that cannot be read and computes a missing one again; with every unit back the run ends with {fin} (all units, exit 0); a missing unit that a cut covers is allowed, without the cut it stops the step {cut}'
    R.run('C1-final', 'the final step stops when a unit that no cut covers is missing or unreadable', final)

    def cut():
        d = os.path.join(l2t.TMPD, 'c1cut'); import shutil
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d); o = RUN.Run.__new__(RUN.Run); o.d = d; o.ck = d; o.cuts = []; o.secs = {}; o.cfg = dict(est_cpu_secs_per_world=RUN.EST_S); o.budget = 1e-9; us = [('frames_w0_00000', 'frames_w0', ((0, 0),), 1), ('harvest_drift_c04_00000', 'harvest_drift', (4, 0, 1), 1)]; import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()): o.run_units(us, {}, 0.)
        r = [c['rule'] for c in o.cuts]; none = not any(f.endswith('.npz') for f in os.listdir(d)); shutil.rmtree(d, ignore_errors=True); nul = {'PW': (dict(bare_maxt=.04, full_maxt=.01), False), 'W0': (dict(bare_maxt=.04, full_maxt=.01), True)}; full = {k: (v[0], True) for k, v in nul.items()}; bad = dict(full, W0=(dict(bare_maxt=.051, full_maxt=.01), True)); p = [G.primary('CMQ', x)[0] for x in (nul, full, bad)]
        return r == ['a', 'd'] and none and p == ['holm', 'maxt', 'holm'], f'with no budget left the frame study is cut by rule (a) and the harvest study by rule (d), nothing runs {none}; an incomplete world type or a FWER of 0.051 makes Holm primary {p}'
    R.run('C1-cuts', "L2.B's cut rules and the primary-procedure rule", cut)


def main(argv=()):
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('C1', only=only, skip=skip); os.makedirs(l2t.TMPD, exist_ok=True); t_worlds(R); t_stats(R); t_ladders(R); t_lots(R); t_frames(R); t_gates(R); t_runner(R)
    R.save('test_c1' if not (only or skip) else 'test_c1_partial'); return R.exit_code()

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
