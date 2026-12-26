"""Batch L2, component C3 (l2_c3_*.py; PREREG-2 sections 2.10 and 3, L2.N and L2.F): unit tests of the null worlds, the forward test's statistics,
the scaled boundaries, D5's re-tests, the forward-plan machinery and the runner.

Run: python3 -I tests_l2/test_c3.py [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git). D5's demeaned daily differences are the
one real input (section 3's list, item (2)); of them booleans, counts and largest differences are printed, never a return, a score or a test
statistic. V0.11's functions are compiled from their own source (read-only); its stored D5 results on the worlds without real data are references.

This file starts no program (K4; D-V12-L2-25). C3-ready traces a whole run inside this process, on freshly loaded modules, with an audit hook that is switched
off afterwards. The runner forks its own worker processes, there as in C3-cuts; they inherit the hook and its open log.

Seeds: 2.8's table for the worlds under test, with world indices from 1,000,000 on that no unit of the run uses; numpy generators 0-99 for fixtures."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import atexit, contextlib, gc, importlib, importlib.util, io, json, linecache, math, multiprocessing, multiprocessing.popen_fork, multiprocessing.util, random, runpy, shutil, signal, socket, sqlite3, threading, warnings, weakref
import _posixsubprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, lib_engine as E, lib_stats as LS
import scipy.stats as st
from scipy.optimize import brentq
from scipy.special import logsumexp
import l2_c1_worlds as W1, l2_c3_stats as S, l2_c3_worlds as W, l2_c3_null as N, l2_c3_plan as P, l2_c3_run as RUN

g_ = lambda i: np.random.default_rng(i); FAR = 1_000_000; quiet = lambda: contextlib.redirect_stdout(io.StringIO())
D5 = json.load(open(W.D5_JSON, encoding='utf-8')); NOM = N.nominal()['nominal']; B05 = NOM[N.akey(.05)]
def v11(f, **ns): return v011_func('b_D5.py', f, dict(np=np, sst=st, brentq=brentq, logsumexp=logsumexp, math=math, T_DAYS=730, VFLOOR=1e-18, KIND_B=S.KIND_B, FFT_KINDS=S.FFT_KINDS, GRID=S.GRID, DX=S.DX, **ns))
_U = {}
def unit(n, k=2000):
    """a null unit of k worlds that no unit of the run uses"""
    if (n, k) not in _U: _U[(n, k)] = N.null_unit(n, FAR, FAR + k)
    return _U[(n, k)]
@contextlib.contextmanager
def ls_t():
    """lib_stats.fixedb_t behind a registration in a throw-away register"""
    with lib.temp_register():
        key = lib.begin_run('deterministic', 'c3 test', {}, None, (), prereg=lib.prereg_id('L2.N'), kind='test').key; yield lambda x: float(LS.fixedb_t(np.asarray(x, float), b=.1, kernel='bartlett', key=key)['t'])
def refuses(f, *kinds):
    try: f(); return False
    except (kinds or (Exception,)): return True

# ===================================================================================================================== statistics
def t_stats(R):
    def same_as_v011():
        """every ported statistic against V0.11's own function on fixtures with zero days, dust and constant windows"""
        g = g_(1); X = g.standard_t(4, (40, 730)) * np.exp(.5 * g.standard_normal((40, 1))) * (g.random((40, 730)) > .6); X[0] = 0.; X[1, :300] = 0.; X[2] = np.where(g.random(730) > .5, 3e-6, 0.); X[3, :] = 2e-10; kinds = N.KINDS; kw = v11('kernel_w'); ns = dict(W=lambda k, n: kw(k, n)); ns['acov'] = v11('acov'); ns['stats_at'] = v11('stats_at', **ns); ls = v11('look_stats', **ns); worst = 0.
        M, SE = S.look_stats(X, S.LOOKS, kinds); M0, SE0 = ls(X, S.LOOKS, kinds); ts = v11('tstat'); worst = max(np.abs(S.tstat(M, SE[k]) - ts(M0, SE0[k])).max() for k in kinds)
        n, m, v, cs, cs2 = S.running(X); ru = v11('running')(X); e1 = max(np.abs(a - b).max() for a, b in zip((n, m, v, cs, cs2), ru)); le = S.msprt_loge(n, m, v, .13); mx = v11('msprt_maxloge'); e2 = max(np.array_equal(S.msprt_maxloge(le, m, n, h), mx(v11('msprt_loge')(n, m, v, .13), m, n, h)) for h in (365, 730))
        ft = v11('first_true'); wr = v11('wr_first', first_true=ft); same = all(np.array_equal(S.kill_day(s * X), wr(s * X)) for s in (1, -1)); t = S.look_t(X); big = np.r_[t, g.standard_normal((400, 26)).cumsum(1) / np.sqrt(np.arange(1, 27))]; ge = v11('gst_eval', first_true=ft, cp_current=v11('cp_current')); fc, fu = ge(big, B05, S.INFO, 12); gs = np.array_equal(fc, S.crossing(big, B05)) and np.array_equal(fu, S.futility(big, B05)); near = ge(big, B05 / 3, S.INFO, 12); gs &= np.array_equal(near[1], S.futility(big, B05 / 3)) and (near[1] < 26).sum() > 50
        ld = v11('ld_bounds', ld_spend=v11('ld_spend')); e3 = max(np.abs(S.ld_bounds(S.INFO, a) - ld(S.INFO, a)).max() for a in N.ALPHAS); return worst < 1e-9 and e1 == 0 and e2 and same and gs and e3 == 0, f'seven variance methods at 26 looks (largest difference {worst:.0e}), the running moments, the mSPRT, the Wang-Ramdas kill days {same}, crossing and futility looks {gs}, the boundaries at six levels ({e3:.0e})'
    R.run('C3-v011', "the ported statistics are V0.11's (b_D5.py)", same_as_v011)

    def fixedb():
        g = g_(2); X = g.standard_t(3, (6, 730)) * (g.random((6, 730)) > .5); X[5, :200] = 0.; T = S.look_t(X); w = 0.
        with ls_t() as f:
            for x, t in zip(X, T): w = max(w, max(abs(f(x[:n]) - t[k]) for k, n in enumerate(S.LOOKS)))
        return w < 1e-8, f"the t at a look is lib_stats.fixedb_t's (Bartlett, b 0.1) of the same days at every look, a window without a trade included; largest difference {w:.0e}"
    R.run('C3-fixedb', 'the variance of 2.8', fixedb)

    def recursion():
        """the known-variance recursion with drift against a simulation of the score process, and the planning numbers that the text prints"""
        g = g_(3); Z = np.cumsum(g.standard_normal((200_000, 26)) * math.sqrt(1 / 26), 1); w = 0.
        for a, ir in ((.05, 0.), (.05, 1.84), (.025, 2.), (.0125, 2.35)):
            b = S.ld_bounds(S.INFO, a); p = S.known_power(ir, b); q = ((Z + ir * math.sqrt(728 / 365) * S.INFO[None, :]) / np.sqrt(S.INFO)[None, :] >= b[None, :]); s = np.maximum.accumulate(q, 1).mean(0); w = max(w, np.abs(p - s).max())
        t = [S.known_power(2., S.ld_bounds(S.INFO, .025))[-1], S.known_power(3., S.ld_bounds(S.INFO, .05))[-1], S.known_power(.5, S.ld_bounds(S.INFO, .0125))[-1]]; txt = abs(t[0] - .79) < .006 and abs(t[1] - .993) < .001 and abs(t[2] - .061) < .002; md = [S.known_mde80(a) for a in (.05, .025, .0125)]; near = all(0 < P.THRESHOLD[a] - m < .13 for a, m in zip((.05, .025, .0125), md))
        spend = max(np.abs(S.ld_recursion(S.INFO, bounds=S.ld_bounds(S.INFO, a)) - S.ld_spend(S.INFO, a)).max() for a in N.ALPHAS); return w < .005 and txt and near and spend < 2e-4, f"largest difference from 200,000 simulated paths {w:.4f}; HVG's planning power 0.79 is reproduced ({t[0]:.3f}); the boundaries spend what they should ({spend:.0e}); the registered thresholds 1.84 / 2.04 / 2.35 lie {', '.join(f'{P.THRESHOLD[a] - m:.2f}' for a, m in zip((.05, .025, .0125), md))} above the known-variance MDE80"
    R.run('C3-recursion', 'the known-variance power behind the thresholds', recursion)

    def eprocess():
        """the Wang-Ramdas t e-process: its formula by numerical integration, scale-free, monotone in the mean, a fair bet under the null"""
        g = g_(4); x = g.standard_normal(60) * .3 + .08; n = len(x); s, v = x.sum(), (x * x).sum(); d = np.linspace(-3, 3, 60001); u = np.linspace(-12, 6, 6001)      # integral over ln sigma of the normal likelihood with the N(0, 1/c) prior on mean / sigma, over the same with mean 0
        ls = lambda dl: logsumexp(np.array([-n * u - (v - 2 * dl * np.exp(u) * s + n * dl * dl * np.exp(2 * u)) / (2 * np.exp(2 * u))])[0]); gd = np.linspace(-1.2, 1.2, 1201); num = logsumexp([ls(k) + st.norm.logpdf(k, 0, .1) for k in gd]) + math.log(gd[1] - gd[0]); e = abs(num - ls(0.) - S.wr_loge(np.array([s]), np.array([v]), float(n))[0])
        X = g.standard_t(3, (300, 400)) * (g.random((300, 400)) > .5); a = S.wr_daily(X); sc = np.nanmax(np.abs(np.where(np.isfinite(a), a, 0) - np.where(np.isfinite(b := S.wr_daily(7e-4 * X)), b, 0))); up = (S.wr_daily(X + .05) >= a - 1e-12).all(); Z = g.standard_normal((40_000, 400)); L = S.wr_daily(Z); m = [float(np.exp(L[:, k - 1]).mean()) for k in (28, 60, 90)]; ever = float((L[:, 27:] >= math.log(20)).any(1).mean()); y = S.kill_day(np.full((1, 60), 1e-6))[0]
        return e < 1e-3 and sc < 1e-9 and up and max(m) < .53 and ever < .05 and y == 28 and S.kill_day(np.zeros((1, 60)))[0] == S.NO_DAY, f'equal to the integral it stands for ({e:.0e}); unchanged by the scale ({sc:.0e}); never lower after a constant is added to every day {up}; mean of the one-sided e-value under the null after 28, 60 and 90 days at most {max(m):.2f} (0.5 is the bound); ever at 20 in 400 days: {ever:.4f}; 28 equal days are enough for a kill (day {y}), zero days never are'
    R.run('C3-eprocess', "the e-process that O1 chose (option (b))", eprocess)

    def rules():
        cl = v011_func('b_D5_report.py', 'classify', dict(D=type('D', (), dict(LOOKS26=S.LOOKS)))); g = g_(5); n = 20000; a = [np.where(g.random(n) < .5, 26, g.integers(0, 26, n)) for _ in range(3)]; k = np.where(g.random(n) < .5, 731, g.integers(28, 731, n)); k[:3000] = S.LOOKS[g.integers(0, 26, 3000)]; q = S.classify(*a, k); o = cl(a[0], a[1], a[2], k); same = all(np.array_equal(x, y) for x, y in zip((q['promote'], q['harm'], q['futile'], q['kill'], q['day']), o))
        bb = v011_func('b_D5_report.py', 'binom_band', dict(D=type('D', (), dict(R_RUNS=10000)), sst=st)); band = all(S.binom_band(p, 10000) == bb(p) for p in S.ld_spend(S.INFO, .05)) and abs(S.d5_band(10000) - .0543) < 5e-5
        M = np.array([[-.02, -.02, 0.]]) / 365; SE = np.array([[.02, .005, .001]]) / 365; h = [int(S.harm_bound_look(M, SE, 1.8, *z)[0]) for z in ((), (.05, 1.), (.5, 1.), (1., 1.))]; none = int(S.harm_bound_look(np.array([[-.011 / 365]]), np.array([[np.inf]]), 1.8)[0])
        return same and band and h == [1, 3, 3, 1] and none == 0, f"the order of the events of a box is D5's in 20,000 random cases, ties included {same}; D5.5's binomial band {band}; the harm bound stops at the first look whose upper bound is below -1 point a year, on the record's own scale {h == [1, 3, 3, 1]}"
    R.run('C3-rules', 'stops, bands and the return harm bound', rules)

# ===================================================================================================================== worlds
def t_worlds(R):
    def seeds():
        want = {(4, 1): 20262326, (4, 2): 20262426, (4, 5): 20262726, (5, 1): 20262327, (5, 2): 20262427, (5, 5): 20262727}; tab = all(W.table_seed(a, t) == v == 20261222 + 1000 + a + 100 * t for (a, t), v in want.items()) and W.table_seed((9, 4), 2) == 20261222 + 9000 + 4 + 200; c1 = {W1.table_seed(a, t) for a in (1, 2, 3) for t in range(1, 10)}; cells = len({(w['wtype'], w['cell']) for w in W.WORLDS}) == len(W.WORLDS) == 14
        U = RUN.base_units(RUN.FULL); names = [u[0] for p in U.values() for u in p]; cov = {}
        for u in U['size'] + U['retest']: cov.setdefault(u[1], []).extend(range(*u[2]))
        full = all(v == list(range(10000)) for v in cov.values()) and len(cov) == 14 and all(sum(u[3] for u in U['size'] if u[1] == k) == 2000 for k in cov); pl = {}
        for u in U['plan']: pl[u[1]] = pl.get(u[1], 0) + u[3]
        mins = min(v for k, v in pl.items() if k.startswith('plan')) >= RUN.MIN_POWER and min(v for k, v in pl.items() if k.startswith('pool')) >= 2000 and RUN.FULL['orders'] >= RUN.MIN_POWER and RUN.FULL['size'] == RUN.MIN_SIZE; big = max(u[3] * RUN.EST_S[u[1].split('|')[0]] for p in U.values() for u in p) / 60
        return tab and not (set(want.values()) & c1) and cells and len(set(names)) == len(names) and full and mins and big <= 5, f"L2.N 20262226 and L2.F 20262227 plus 100 x the world type, no seed of L2.C, one cell per type; worlds 0-1999 of 14 types decide, 0-9999 are read; plans {RUN.FULL['plan']} and programs {RUN.FULL['pool']} worlds; longest unit about {big:.1f} minutes of CPU"
    R.run('C3-seeds', "2.8's seed table and the world counts", seeds)

    def series():
        """the one real input: D5's demeaned daily differences, cut before any computation"""
        P_, A_, info = W.series(); log = D5['log']['inputs']; q = [abs(info[n][k] / log['pairs'][n][v] - 1) for n in W.PAIRS for k, v in (('block', 'block'), ('sd', 'sd_w'), ('mabs', 'mabs'), ('zero_share', 'zero_share'))]; days = pd.date_range(W.S_START, W.S_END, tz='UTC'); size = all(len(x) == len(days) == 4360 for x in P_.values()); zero = all(np.array_equal(P_[n] == 0, A_[n] == 0) for n in W.PAIRS); mean = max(abs(x.mean()) / x.std() for d in (P_, A_) for x in d.values())
        idx = pd.date_range('2025-11-01', '2026-01-31', tz='UTC'); d = dict(days=pd.DataFrame(dict(value=np.arange(1., len(idx) + 1)), index=idx)); c = E._cut_bench(dict(d))['days']; cut = c.index.max() == pd.Timestamp('2025-12-08', tz='UTC'); src = open(os.path.join(R12, 'l2_c3_worlds.py'), encoding='utf-8').read(); order = src.index('E._cut_bench(pickle.load(g))') < src.index('x, idx = pair_differences(paths)'); hs = lib.read_hash_file(os.path.join(V011, 'out', 'bench.sha256')); hs = {os.path.basename(k): v for k, v in hs.items()}; meta = json.load(open(W.SERIES_META, encoding='utf-8')); pin = all(hs[k] == v for k, v in meta['sources'].items()) and len(meta['sources']) == 4 and meta['last'] == '2025-12-08'
        ours = v11('prop_demean')(g_(6).standard_normal(50)); same = np.array_equal(ours, W.prop_demean(g_(6).standard_normal(50))) and np.array_equal(v11('active_demean')(np.r_[0., 1., 0., 3.]), W.active_demean(np.r_[0., 1., 0., 3.]))
        return max(q) < 1e-9 and size and zero and mean < 1e-12 and cut and order and pin and same, f"D5's blocks, SDs, mean sizes and zero shares are reproduced (largest relative difference {max(q):.0e}); 4,360 days to 2025-12-08, the stored paths with V0.11's hashes and cut on load {cut and order and pin}; every mean is 0; both constructions have the same zero days {zero}"
    R.run('C3-series', "D5's daily series: demeaned, no row of S3", series)

    def signs():
        """the block sign-flip: the days are the bootstrap's days, only signs change, one per block, and nothing of the demeaning is left"""
        P_, A_, info = W.series(); ok = True; nb = odd = 0; fl = []
        for n in W.SF:
            p = W.BY[n]['pair']; x = P_[p]; T = np.abs(x); sr = np.sort(T); m = 0.
            for w in range(FAR, FAR + 40):
                y, vd = W.world(n, w); g = W.rng_of(4, 2, 0, W.BY[n]['cell'], w); W.ln_var(g); i, s = W.sb_signed(g, len(x), info[p]['block']); ok &= np.array_equal(y, x[i] * s) and np.isin(np.abs(y), sr).all() and set(np.unique(s)) <= {-1., 1.} and vd >= 1; ch = np.flatnonzero(np.diff(s) != 0) + 1; br = np.flatnonzero((np.diff(i) % len(x)) != 1) + 1; odd += len(set(ch) - set(br)); nb += len(br) + 1; fl.append(s[0])
        g = g_(7); b = np.array([(lambda i: 1 + (np.diff(i) % 4360 != 1).sum())(W.sb_signed(g, 4360, 42.)[0]) for _ in range(400)]).mean(); X = np.array([W.world('SF-v7z', FAR + w)[0] for w in range(4000)]); pm = X.mean(1); z = abs(pm.mean()) / (pm.std() / math.sqrt(len(pm))); sym = abs(st.skew(pm)) < 4 * math.sqrt(6 / len(pm))
        a, _, c = W.world('SF-V7', FAR, alt=True); same = np.array_equal(a == 0, c == 0) and np.array_equal(W.world('SF-V7', FAR)[0], a) and not np.array_equal(W.world('SF-V7', FAR, a=5)[0], a)
        return ok and odd <= 6 and abs(b / (729 / 42. + 1) - 1) < .03 and .3 < np.mean(np.array(fl) > 0) < .7 and z < 4 and sym and same, f'every |x| is a day of the source, signs change only where a new block starts ({nb} blocks, {odd} of them began by chance on the next day); {b:.1f} blocks in 730 days at a mean length of 42; the mean of the path means is {z:.1f} of its SE from 0 and their law is symmetric {sym}; the second construction uses the same days and signs {same}'
    R.run('C3-signs', 'the block sign-flip null on the paired days', signs)

    def laws():
        """the other worlds: D5's synthetic pairs, the on/off process, the volatility cascade, the dense worlds"""
        g = W.rng_of(4, 5, 0, 0, FAR); W.ln_var(g); s = int(1 + g.integers(1 << 62)); P_, _, info = W.series(); z = lib.synthetic(P_['v7z'], n=730, seed=s, k=2, rho=.3, mean_block=info['v7z']['block']); syn = np.abs(z[1] - W.world('SYN-0.3', FAR)[0]).max() < 1e-12 * info['v7z']['sd']; u = g_(8).standard_normal(1130); y, _ = W1._hw_path(u, np.ones(1130), *W.HAR); e = np.abs(y - W._har(u, *W.HAR)).max(); r = []; top = []; H = np.array([W.ln_var(g_(1000 + i)) for i in range(400)]); top = float((H > W.Q90).mean()); sd = float(H.std() / W.SD_LNV)
        for n in W.ZERO_INFLATED:
            c = W.BY[n]; X = np.array([W.world(n, FAR + w)[0] for w in range(1500)]); q, m = W.moments(n); r.append((abs(X.std() / q - 1), abs(np.abs(X).mean() / m - 1)))
            if 'zero' in c: a = X != 0; k = (a[:, 1:] & ~a[:, :-1]).sum() / (~a[:, :-1]).sum(); off = (~a[:, 1:] & a[:, :-1]).sum() / a[:, :-1].sum(); r.append((abs((~a).mean() / c['zero'] - 1), abs(1 / off / c['episode'] - 1)))
        cor = max(abs(np.corrcoef(np.concatenate([W.synthetic(FAR + i, 2, q) for i in range(300)], 1))[0, 1] - q) for q in W.RHOS); t = np.array([W.world('garch', FAR + w)[0] for w in range(600)]); a2 = np.array([W.world('ar02', FAR + w)[0] for w in range(600)]); dense = abs(t.std() - 1) < .03 and abs(a2.std() - 1) < .01 and abs((a2[:, 1:] * a2[:, :-1]).mean() - .2) < .01; ref = v11('gen_synth'); same = np.allclose(W._garch(g_(9).standard_normal(1230))[500:], ref('garch', 1, 730, g_(9))[0]) and np.allclose(W._ar(g_(9).standard_normal(730)), ref('ar02', 1, 730, g_(9))[0])
        w = max(x for q in r for x in q); return syn and e < 1e-12 and w < .09 and cor < .06 and dense and same and abs(top - .1) < .02 and abs(sd - 1) < .06, f"a SYN world is lib.synthetic's second member {syn}; the volatility cascade is L2.P's HW ({e:.0e}); SDs, mean sizes, zero shares and episode lengths within {w:.1%} of the values the plants use; pair correlations within {cor:.3f}; GARCH and AR(1) are D5's {same}; {top:.3f} of the days are above the volatility floor's level"
    R.run('C3-laws', "D5's synthetic worlds and the parametric ones", laws)

    def plants():
        """effects: proportional, below c = 1, in the world's own SD; the long-run scale and its ceiling"""
        w = 0.; ce = {}; big = refuses(lambda: W.plant('SF-v7z', np.ones((1, 730)), 1.), ValueError) and refuses(lambda: W.plant('ZI-70-10', np.ones((1, 730)), -1.2), ValueError)
        for n in ('SF-v7z', 'SYN-0.6', 'ZI-70-42', 'iid'):
            u = unit(n); X = np.array([W.world(n, FAR + i)[0] for i in range(300)]); abc = W.long_run(u['mean_x'], u['mean_abs']); lv = W.level(n, 2.); Y = W.plant(n, X, lv); sd, m = W.moments(n); w = max(w, abs((Y - X).mean() * 365 / (2. * sd * math.sqrt(365)) - (1 if m is None else np.abs(X).mean() / m)), abs((Y - X)[X == 0]).max() if m else 0.)
            c = W.solve_level(n, .8, abc); mm = u['mean_x'] + (c if m is None else c * u['mean_abs']); have = math.sqrt(365.) * (c if m is None else c * m) / (mm.std(ddof=1) * math.sqrt(728)); w = max(w, abs(have - .8), abs(W.solve_level(n, -.8, abc) + c) / c * (0 if n.startswith('SYN') else .02)); ce[n] = None if m is None else (float(W.long_run_ir(n, .999999, abc)), W.solve_level(n, 99., abc))
            w = max(w, abs(P.plant_of(n, P.ir_null_of(n, .8, abc), abc) - c))
        hac = v011_func('b_D5b.py', 'hac_ir'); sc = dict(k=.23, sd=2., A=3., B=-.2, C=40.); mine = lambda L: .23 * L * (2. / math.sqrt(365.) / .23) * math.sqrt(365.) / math.sqrt(3. + 2 * -.2 * .23 * L + 40. * (.23 * L) ** 2); d5b = max(abs(float(hac(sc, L)) - mine(L)) for L in (.5, 1., 3.)); cap = all(v is None or (0 < v[0] < 4 and v[1] is None) for v in ce.values())
        return big and w < 2e-3 and d5b < 1e-12 and cap, f"c >= 1 is refused; a plant moves no zero day and has the mean it should; the IR on the planted series' long-run SD is D5b's and is the one the worlds show ({w:.0e}); above its ceiling no plant is returned ({', '.join(f'{k} {v[0]:.2f}' for k, v in ce.items() if v)})"
    R.run('C3-plants', "plants in each world's own SD at c < 1", plants)

# ===================================================================================================================== boundaries and the re-tests
def t_null(R):
    def bounds():
        t = D5['log']['boundaries']['t']; ch = json.load(open(W.D5_CHOICES, encoding='utf-8'))['boundaries_t_scale']; same = all(NOM[N.akey(a)].tolist() == ch[repr(a)] == t[f'fbB1|L26|tLD|{a}'] for a in (.05, .025, .0125)); lv = [round(P.recycled(.0125, m, r), 9) for m in (1, 2, 3, 4) for r in range(m)] + [.05, .025]; have = {round(a, 9) for a in N.ALPHAS} == set(lv); mono = all((np.diff(NOM[k]) < 0).all() for k in NOM) and all((NOM[N.akey(b)] > NOM[N.akey(a)]).all() for a, b in zip(N.ALPHAS, N.ALPHAS[1:])); meth = N.nominal()['methods']; m = {q: list(v) for q, v in meth.items()}
        g = g_(10); n = 20000; f = lambda c, k: float((S.look_t(g.standard_normal((n, 730)), S.LOOKS[k:k + 1])[:, 0] >= c).mean()); k = 13; want = float(st.norm.sf(S.ld_bounds(S.INFO, .0375)[k])); got = f(NOM[N.akey(.0375)][k], k); near = abs(got - want) < 4 * math.sqrt(want / n)
        return same and have and mono and len(m) == 11 and all('0.05' in v for v in m.values()) and near and N.nominal()['rstar'] == {365: .16449578865825482, 730: .12900250063649213}, f"D5's stored boundaries at 0.05, 0.025 and 0.0125; the six levels are the slots' and every level that recycling can reach {have}; a replayed one (0.0375, look {k + 1}) has its tail in {n:,} fresh paths ({got:.4f} against {want:.4f}); eleven methods to compare"
    R.run('C3-bounds', "the nominal boundaries are D5's", bounds)

    def factor():
        """the common factor: never below 1, enough, not more than needed, and the text's branches"""
        g = g_(11); ok = True; b = np.linspace(4, 2, 26)
        for a in (.05, .0125, .05 / 3):
            for n in (200, 2000):
                T = g.standard_normal((n, 26)) * 1.3; f, r = S.scale_factor(T, b, a); p = lambda q: (T >= q * b[None, :]).any(1).sum(); ok &= abs(r - p(1.) / n) < 1e-12 and p(f) <= a * n and (f == 1 or p(f - 2e-6) > a * n)
        low = S.scale_factor(np.full((100, 26), -1.), b, .05) == (1., 0.); st_ = {n: dict(T=np.repeat((g.standard_normal((400, 1, 26)) * .6 + (.9 if n == 'ZI-70-10' else 0.)) * B05[None, None, :] * .7, 4, 1)) for n in W.ZERO_INFLATED}; cal, s = N.calibrate(st_, 300, 300); q = cal[N.akey(.05)]; worst = q['worst'] == 'ZI-70-10' and q['types']['ZI-70-10']['rate'] > .05 and all(x['rate_final'] <= .05 for x in q['types'].values()) and q['factor'] == max(x['factor'] for x in q['types'].values()) and s['calibrated'] and q['types']['SF-V7']['check_worlds'] == 100
        order = all((np.array(cal[N.akey(y)]['final']) >= np.array(cal[N.akey(x)]['final']) - 1e-9).all() for x, y in zip(N.ALPHAS, N.ALPHAS[1:])); a1 = {n: dict(T=x['T'] * 0) for n, x in st_.items()}; c0, _ = N.calibrate(a1, 300, 300); nominal = all(v['factor'] == 1 and v['final'] == v['nominal'] for v in c0.values()); short = dict(st_, **{'SF-V7': dict(T=st_['SF-V7']['T'][:299])}); no = N.calibrate(short, 300, 300)[1]; gone = N.calibrate({k: v for k, v in st_.items() if k != 'SYN-0.6'}, 300, 300)[1]; dense = 'iid' in W.DENSE and 'iid' not in cal[N.akey(.05)]['types']
        tight = {n: dict(T=np.repeat(np.where(np.arange(400)[:, None, None] < 21, 1.5, .1) * NOM[N.akey(.0125)][None, None, :] / 1.05, 4, 1)) for n in W.ZERO_INFLATED}; c2 = N.calibrate(tight, 400, 400)[0]; raised = all((np.array(c2[N.akey(y)]['final']) >= np.array(c2[N.akey(x)]['final']) - 1e-9).all() for x, y in zip(N.ALPHAS, N.ALPHAS[1:])) and any(v['raised_for_order'] for v in c2.values())
        return ok and low and worst and order and nominal and not no['calibrated'] and no['types_short_of_their_worlds'] == ['SF-V7'] and gone['types_short_of_their_worlds'] == ['SYN-0.6'] and dense and raised, f'the smallest factor at which the worst type is at or below alpha {ok and worst}; nominal boundaries when every type passes {nominal}; a smaller level never gets a lower boundary {order and raised}; one type short of its worlds: no null is calibrated {not no["calibrated"]}; the worlds after the first ones only check'
    R.run('C3-factor', "L2.N's rule for the boundaries", factor)

    def dense():
        """the sentence of its own on the types without zero days (owner's session on D-V12-L2-23, reading 1): always written, true to the rates"""
        n = 400; made = lambda c: dict(T=np.repeat(np.where(np.arange(n)[:, None, None] < c, 1.02, .5) * B05[None, None, :], 4, 1)); base = {t: made(0) for t in W.ZERO_INFLATED}; lv = lambda st_: N.dense_check(st_, N.calibrate(st_, n, n)[0]); k = N.akey(.05); full = {**base, **{t: made(0) for t in W.DENSE}}
        none = lv(full); a = lv(dict(full, iid=made(21), garch=made(20), t3=made(60))); b = lv({**base, 'iid': made(0)}); c = lv(base); q = a['by_alpha'][k]; per = q['types']
        rule = q['too_often'] == ['iid', 't3'] and per['garch']['rate_final'] == .05 and not per['garch']['above_alpha'] and per['iid']['rate_final'] == 21 / n and not per['iid']['above_by_more_than_2_se'] and per['t3']['above_by_more_than_2_se'] and q['factor_they_would_need'] > 1 and abs(q['factor_they_would_need'] - 1.02) < 2e-6
        words = 'pass more often than alpha' in a['sentence'] and 'at alpha 0.05 iid in 0.0525 of its 400 worlds (not more than 2 SE above), t3 in 0.1500 of its 400 worlds (more than 2 SE above)' in a['sentence'] and 'garch in' not in a['sentence'].split('; ')[0] and 'loss differential' in a['sentence']; quiet_ = none['sentence'].startswith('No world type without zero days (iid, t3, garch, ar02) passes more often than alpha') and not any(v['too_often'] for v in none['by_alpha'].values())
        cut = 'not known' in c['sentence'] and c['types_without_worlds'] == list(W.DENSE) and 'Without any world, so not known: t3, garch, ar02.' in b['sentence']; cal = N.calibrate(dict(base, **{'SF-V7': made(60)}), n, n)[0]; at_final = N.dense_check(dict(full, iid=made(60)), cal)['by_alpha'][k]['types']['iid']['rate_final'] == 0. and cal[k]['factor'] > 1.02
        each = all(set(v) >= {'sentence'} and v['sentence'].startswith(f'At alpha {k_} ') for x in (none, a, b, c) for k_, v in x['by_alpha'].items()) and len(a['by_alpha']) == 6 and all('no world type without zero days (iid, t3, garch, ar02) passes more often than alpha' in v['sentence'] for v in none['by_alpha'].values()) and q['sentence'] == 'At alpha 0.05 world types without zero days pass more often than alpha at the final boundaries: iid in 0.0525 of its 400 worlds (not more than 2 SE above), t3 in 0.1500 of its 400 worlds (more than 2 SE above).' and all('it is not known whether' in v['sentence'] for v in c['by_alpha'].values()) and all(v['sentence'].endswith('Without any world, so not known: t3, garch, ar02.') for v in b['by_alpha'].values())
        real = {t: unit(t) for t in W.BY}; cal = N.calibrate(real)[0]; z = N.dense_check(real, cal); same = all(abs(x['rate_final'] - np.mean([(real[t]['T'][i, 0] >= np.array(v_['final'])).any() for i in range(2000)])) < 1e-12 for a_, v_ in cal.items() for t, x in z['by_alpha'][a_]['types'].items()); one = lv(dict(full, iid=made(21))); each &= one['by_alpha'][k]['too_often'] == ['iid'] and all((' no world type without' in v['sentence']) == (not v['too_often']) and all((f'{t} in 0.' in v['sentence']) == (t in v['too_often']) for t in W.DENSE) for x in (none, a, one, z) for v in x['by_alpha'].values())
        told = all((t in z['by_alpha'][a_]['too_often']) == (z['by_alpha'][a_]['types'][t]['rate_final'] > v_['alpha'] + 1e-12) for a_, v_ in cal.items() for t in W.DENSE)
        return rule and words and quiet_ and cut and at_final and same and told and each, f'a type is named at a level exactly when its share of passing worlds at the final boundaries is above alpha, with the 2 SE reading beside {rule and told}; the sentence says so in words {words}, also when no type does {quiet_} and when a cut left types without worlds {cut}; each of the six levels has a sentence of its own {each}; read at the final boundaries, not the nominal ones {at_final}; on 2,000 worlds per type that no unit uses the rates are those of a plain loop {same}'
    R.run('C3-dense', 'the sentence on the world types without zero days', dense)

    def replicate():
        """the whole chain on D5's worlds without real data against D5's published rates (10,000 runs there, 2,000 here)"""
        z = []; f = lambda p, q: z.append(abs(p - q) / math.sqrt(max(q * (1 - q), 1e-4) * (1 / 2000 + 1 / 10000)))
        for n in ('iid', 't3', 'garch', 'ar02'):
            u = unit(n); s5 = D5['summary']['D5.5']['worlds'][n]['tLD']; o = D5['summary']['D5.1']['worlds'][n]; k3 = D5['summary']['D5.3']['worlds'][n]; k4 = D5['summary']['D5.4']['worlds'][n]; k6 = D5['summary']['D5.6']['worlds'].get(n); T, ms, cv = u['T'], u['ms'], N.nominal()['cv']['730']['fbB1']
            f(S.gst_pass(T[:, 0], B05).mean(), s5['overall']); f(S.gst_pass(T[:, 0], B05, last=12).mean(), s5['within365'])
            for ir in (1, 2, 3): f(S.gst_pass(T[:, ir], B05, fut_from=S.FUT_FROM).mean(), o[f'IR{ir}']['gst730_pw730']); f((u['kill'][:, ir] <= 730).mean(), k3[f'wr|-{ir}']['k730'])
            for ir in (1, 2, 3) if k6 else (): f((ms[:, 0, 1, 0, ir] >= math.log(20)).mean(), k6['730|promo']['r01_e20']['pw'][str(ir)]); f((ms[:, 1, 0, 1, ir] >= math.log(20)).mean(), k6['365|harm']['rstar_e20']['pw'][str(ir)])
            for ir in (0, 1, 2):
                q = 'fp' if ir == 0 else f'IR{ir}'
                for h, d in enumerate((365, 730)): f((u['fix'][:, ir, h, 0] >= cv).mean(), k4[f'fix{d}|fbB1|{q}']); f((u['fix'][:, ir, h, 1] >= 1.6449).mean(), k4[f'fix{d}|nw10|{q}'])
            for q, m in (('zLD', 'fixed-b 0.1, zLD'), ('zCal', 'fixed-b 0.1, zCal'), ('tLD56', 'fixed-b 0.1, tLD from day 56')): f(S.gst_pass(T[:, 0], N.nominal()['methods'][m]['0.05']).mean(), D5['summary']['D5.5']['worlds'][n][q]['overall'])
        z = np.array(z); return z.max() < 4.2 and (z > 2).mean() < .12, f'{len(z)} rates of four worlds (size, power, kills, mSPRT, single tests): largest distance {z.max():.1f} SE, {100 * (z > 2).mean():.0f}% above 2 SE'
    R.run('C3-replicate', "D5's published rates are reproduced on its synthetic worlds", replicate)

    def retests():
        """each re-test's rule on made-up units: it passes when it should and one broken world turns it"""
        n = 4000; g = g_(12); cv = 1.84
        def fake(fp=.03, gst=(.5, .7, .9), ms=(.3, .5, .8), gain=1.3, nw=(.5, .8), fb=(.49, .78), msfp=.01):
            T = np.zeros((n, 4, 26)); u = g.random(n); T[:, 0, 25] = np.where(u < fp, 9., 0.); T[:, :, 12:25] = 1.9; M = np.full((n, 3, 2, 2, 4), -9.); F = np.zeros((n, 4, 2, 2)); q = np.empty(n); q[np.argsort(u)] = np.arange(n) / n
            for j, p in enumerate(gst): T[:, j + 1, 25] = np.where(q < p, 9., 0.)
            for i in range(3):
                for j in range(4): p = msfp if j == 0 else ms[j - 1] * (gain if i else 1.); M[:, i, :, :, j] = np.where(q < min(p, 1.), math.log(25.), np.log(np.maximum(1e-3, 1 - q))[:, None, None] if j == 0 else -9.)[:, None, None] if j else np.where(q < p, math.log(25.), -q)[:, None, None]
            for j, (a, b) in enumerate(zip((fp, *fb), (.05, *nw))): F[:, j, :, 0] = np.where(q < a, 9., 0.)[:, None]; F[:, j, :, 1] = np.where(q < b, 9., 0.)[:, None]
            return dict(T=T, ms=M, fix=F)
        ws = tuple(dict.fromkeys(N.DEC6 + N.DEC5)); mk = lambda **k: {w: fake(**k) for w in ws}; cal = {N.akey(.05): dict(final=B05.tolist())}; run = lambda st_: N.retests(st_, cal, cv); base = mk(); a = run(base); b = run(dict(base, **{'SF-v7q': fake(fp=.09)})); c = run(dict(base, **{'SYN-0.6': fake(ms=(.8, .9, .99))})); d = run(dict(base, **{'SF-V7': fake(fb=(.40, .78))})); e = run(mk(gain=1.05)); f = run(dict(base, garch=fake(msfp=.08))); m = run({k: v for k, v in base.items() if k != 'SF-v7z'})
        r1 = a['D5.1']['passed'] and not b['D5.1']['passed'] and not c['D5.1']['passed'] and d['D5.1']['passed']; r4 = a['D5.4']['passed'] and not b['D5.4']['passed'] and not d['D5.4']['passed'] and c['D5.4']['passed']; r6 = a['D5.6']['passed'] and abs(a['D5.6']['mean_gain']['730'] - .28) < .03 and not e['D5.6']['passed'] and not f['D5.6']['passed']; none = all(x['passed'] is None for x in m.values())
        def tall(rate_by_look):                                                   # crossings that follow a given cumulative curve
            T = np.zeros((n, 4, 26)); u = (np.arange(n) + .5) / n; k = np.searchsorted(rate_by_look, u); B = B05
            for i in range(n):
                if k[i] < 26: T[i, 0, k[i]] = 1.0001 * N.nominal()['methods'][N.REGISTERED]['0.05'][k[i]]
            return dict(base['iid'], T=T)
        sp = S.ld_spend(S.INFO, .05); g5 = N.retest_55({'iid': tall(sp)}, {})['iid']['candidates']['tLD']; h5 = N.retest_55({'iid': tall(sp * .3)}, {})['iid']['candidates']['tLD']; i5 = N.retest_55({'iid': tall(np.minimum(sp * 1.4, 1))}, {})['iid']['candidates']['tLD']; r5 = g5['valid'] and not h5['valid'] and h5['size'] and not h5['looks_above'] and not i5['valid'] and not i5['size']
        return r1 and r4 and r5 and r6 and none, f"D5.1 falls on a size or a power failure in one decision world {r1}; D5.4 on size or on less than 0.9 of Newey-West's power {r4}; D5.5 needs the crossings inside the band at every look and is read apart from the size {r5}; D5.6 needs a gain of 10% and the size {r6}; a missing world leaves every verdict open {none}"
    R.run('C3-retests', "the re-tests follow D5's rules", retests)

    def switch():
        st_ = {n: dict(T=np.zeros((500, 4, 26)), **{f'T0_{k}': np.zeros((500, 26)) for k in N.KINDS if k != 'fbB1'}) for n in W.ZERO_INFLATED}
        for x in st_.values(): x['T'][:40, 0, 25] = 9.; x['T0_weekly'][:30, 25] = 9.
        a = N.size_better(st_, None)[N.akey(.05)]; st_['SYN-0.3']['T0_weekly'][:41, 25] = 9.; b = N.size_better(st_, None)[N.akey(.05)]; st_['SYN-0.3']['T0_weekly'][40, 25] = 0.; c = N.size_better(st_, None)[N.akey(.05)]; w = 'weekly sums, Student'; qs = 'QS 0.1, tLD'
        for x in st_.values(): x['T'][:, 0] = 0.
        d = N.size_better(st_, None)[N.akey(.05)]; return w in a['in_every_world'] and qs in a['in_every_world'] and w not in b['in_every_world'] + b['nowhere_worse'] and w not in c['in_every_world'] and w in c['nowhere_worse'] and not d['in_every_world'] and not d['nowhere_worse'], 'a method is named for an amendment only when its excess over alpha is smaller in every world type; equal in one type is printed, and nothing is better than no excess'
    R.run('C3-switch', "the condition for another boundary or variance method", switch)

# ===================================================================================================================== the plan machinery
def t_plan(R):
    def constants():
        """2.10's numbers and L2.F's own"""
        sl = P.SLOTS; fix = {k: (v['pool'], v['alpha'], v['place']) for k, v in sl.items()} == {'HV1-M': ('money', .05, 1), 'TWF': ('sources', .0125, 1), 'TFR': ('sources', .0125, 2), 'CMQ': ('sources', .0125, 3), 'TFB': ('sources', .0125, 4)}; txt = open(os.path.join(R12, 'PREREG.md'), encoding='utf-8').read(); said = 'planned IR is at least 1.84 at α 0.05, 2.04 at 0.025 or 2.35 at 0.0125' in txt and '(1) TWF, (2) TFR, (3) CMQ, (4) TFB' in txt and P.THRESHOLD == {.05: 1.84, .025: 2.04, .0125: 2.35}
        w = sum(P.GAMMA.values()) + sum(P.later_gamma(j) for j in range(1, 10 ** 6)); prop = len({round(P.GAMMA[s] / v['alpha'], 12) for s, v in sl.items()}) == 1; rec = [P.recycled(.0125, 4, r) for r in range(4)] == [.0125, .0125 * 4 / 3, .025, .05] and refuses(lambda: P.recycled(.0125, 2, 2), ValueError); lab = P.label(1.84, .05) == P.label(2.35, .0125) == 'promotable' and P.label(1.839, .05) == P.label(2.34, .0125) == 'forward-descriptive'
        ir = P.planned_ir(10.4, 2899); return fix and said and .9999 < w <= 1 + 1e-9 and prop and rec and lab and abs(ir - 1.845) < .002 and abs(P.elond_bar(P.GAMMA['HV1-M'], 0) - 400 / 9) < 1e-9, f"slots, alphas, priority order and thresholds are the text's {fix and said}; e-LOND's weights follow the slots' alphas and add up to {w:.4f} with every later one; an in-sample t of 10.4 over 2,899 days plans an IR of {ir:.2f} (the text's example)"
    R.run('C3-constants', 'the pools, the thresholds, the recycling and e-LOND', constants)

    def elond():
        """e-LOND's guarantee with these weights, by brute force over ten looks, with R taken before the look: every null record has the same e-process, a
        doubling martingale (mean 1 at every look, valid in the joint filtration), and the records with an effect are promoted one by one to lower its bar"""
        g = g_(13); n = 400_000; K_ = 10; gam = np.array([P.GAMMA[r] for r in P.RECORDS]); worst = 0.; over = 0.; before = True
        M = np.cumprod(np.where(g.random((n, K_)) < .5, 2., 0.), 1)
        for nulls in ((0, 1, 2, 3, 4), (1, 2, 3, 4), (2, 3, 4), (3, 4), (4,), (0,)):
            for start in (0, 3, 7):                                               # the look at which the first record with an effect is promoted
                done = np.zeros((n, 5), bool); real = [j for j in range(5) if j not in nulls]
                for k in range(K_):
                    R_ = done.sum(1, keepdims=True); e = np.where(np.isin(np.arange(5), nulls)[None, :], M[:, k:k + 1], 0.); e[:, [j for i, j in enumerate(real) if k >= start + i]] = 1e9; new = ~done & (e >= 1 / (P.WEALTH * gam * (R_ + 1))); before &= bool((new[:, list(nulls)] <= (e[:, list(nulls)] >= 1 / (P.WEALTH * gam[list(nulls)] * 5))).all()); done |= new
                f = done[:, list(nulls)].sum(1) / np.maximum(done.sum(1), 1); m = float(f.mean()); worst = max(worst, m); over = max(over, (m - P.WEALTH * gam[list(nulls)].sum()) / max(float(f.std()) / math.sqrt(n), 1e-9))
        said = 'joint filtration' in P.ELOND_VALID and 'assumption' in P.ELOND_VALID and 'joint filtration' in P.__doc__
        return worst <= .05 and over < 4 and before and said, f'over ten looks, with all null records on one common doubling martingale and the others promoted to lower its bar, the false discovery rate is at most {worst:.4f} (level 0.05), never above 0.05 x the weights of the null records by 4 SE; the condition (valid in the joint filtration of all records) is written with the rule {said}'
    R.run('C3-elond', "e-LOND's level with the slots' weights", elond)

    def programme():
        """the vectorized program against a plain loop over looks and records"""
        g = g_(14); n = 250; u = dict(T=(np.cumsum(g.standard_normal((n, 5, 2, 26)), 3) / np.sqrt(np.arange(1, 27)) * 1.2 + np.array([0., 2.])[None, None, :, None] * np.sqrt(np.arange(1, 27) / 26)).astype(np.float32), volday=np.where(g.random(n) < .1, 400, 5)); u['E'] = (u['T'] ** 2 / 2 - .5).astype(np.float32); bd = {a: NOM[N.akey(a)] for a in N.ALPHAS}; key = {round(a, 9): v for a, v in bd.items()}; same = True; cnt = 0
        for sc in ('no effect', 'two sources', 'every record'):
            for mk in ('every slot', 'TWF, TFR'):
                for el in (True, False):
                    d, at = P.programme(u, P.SCENARIOS[sc], P.MADE[mk], bd, el)
                    for i in range(n):
                        out = {}; made = [r for r, o in zip(P.RECORDS, P.MADE[mk]) if o]
                        for k in range(6, 26):
                            if S.LOOKS[k] < u['volday'][i]: continue
                            go = True; R0 = len(out)                          # e-LOND's count is taken before the look
                            while go:
                                go = False; new = []
                                for j, r in enumerate(P.RECORDS):
                                    if r not in made or r in out: continue
                                    pool = [q for q in made if P.SLOTS[q]['pool'] == P.SLOTS[r]['pool']]; got = sum(q in out for q in pool); a = P.SLOTS[r]['alpha'] * len(pool) / (len(pool) - got)
                                    if u['T'][i, j, P.SCENARIOS[sc][j], k] >= key[round(a, 9)][k] and (not el or math.exp(min(u['E'][i, j, P.SCENARIOS[sc][j], k], 700)) >= 1 / (.05 * P.GAMMA[r] * (R0 + 1))): new.append(r)
                                for r in new: out[r] = k; go = True
                        same &= {r: k for r, k in zip(P.RECORDS, at[i]) if k < 26} == out and d[i].sum() == len(out); cnt += len(out)
        def by_hand(e_, t_=None, el=True):
            """one world, every slot made: e-values (and t, 9 unless given) at looks 7, 8, ..; {record: look of its promotion, counted from 1}"""
            E1 = np.full((1, 5, 2, 26), -np.inf); T1 = np.zeros((1, 5, 2, 26))
            for j, v in e_.items(): E1[0, j, :, 6:6 + len(v)] = np.log(np.maximum(v, 1e-300)); T1[0, j, :, 6:6 + len(v)] = 9. if t_ is None else t_[j]
            d, at = P.programme(dict(T=T1, E=E1, volday=np.array([5])), P.SCENARIOS['no effect'], P.MADE['every slot'], bd, el); return {P.RECORDS[j]: int(at[0, j]) + 1 for j in range(5) if d[0, j]}
        # HV1-M's bar is 44.4, a source's 177.8 with no earlier promotion, 88.9 after one, 59.3 after two
        one_look = by_hand({0: [50], 2: [100]}) == {'HV1-M': 7} and by_hand({0: [50, 0], 2: [100, 100]}) == {'HV1-M': 7, 'TFR': 8} and by_hand({1: [180, 0, 0], 2: [180, 0, 0], 3: [70, 70, 0], 4: [100, 50, 100]}) == {'TWF': 7, 'TFR': 7, 'CMQ': 8, 'TFB': 9} and by_hand({1: [180], 2: [170]}) == {'TWF': 7}
        l2 = (key[.0125][6] + key[round(.0125 * 4 / 3, 9)][6]) / 2; rec = by_hand({1: [180], 2: [180]}, {1: [9.], 2: [l2]}) == {'TWF': 7, 'TFR': 7} and by_hand({2: [180]}, {2: [l2]}) == {} and by_hand({1: [180], 2: [170]}, {1: [9.], 2: [l2]}, el=False) == {'TWF': 7, 'TFR': 7}
        same &= one_look and rec
        E_ = np.log(np.array([[100., 55., 3., 1., 30.], [19., 1., 1., 1., 1.], [np.e ** 9] * 5])); bh = P.e_bh(E_, np.ones(5, bool)); hand = bh.tolist() == [[True, True, False, False, False], [False] * 5, [True] * 5]; one = P.e_bh(E_, np.array([0, 1, 0, 0, 0], bool)).tolist() == [[False, True, False, False, False], [False] * 5, [False, True, False, False, False]]
        return same and cnt > 500 and hand and one, f'{cnt} promotions of a plain loop are found, with the recycled level from the look of a promotion on and e-LOND at the promotions of earlier looks {same}; two records at one look do not lower the e-LOND bar of one another, the next look counts them {one_look}, while the freed level is there at once {rec}; e-BH by hand {hand and one}'
    R.run('C3-programme', 'the five slots together', programme)

    def planning():
        """a plan unit against direct computing, and the plan of a record"""
        n = 'SF-V7'; k = 120; u0 = unit(n); abc = W.long_run(u0['mean_x'], u0['mean_abs']); bd = {a: NOM[N.akey(a)] * 1.02 for a in P.PLAN_ALPHAS}; cv = LS.fixedb_cv(.95, .1); u = P.plan_unit(n, FAR, FAR + k, P.LEVELS, abc, bd, off={a: N.nominal()['off'][N.akey(a)] for a in P.PLAN_ALPHAS}); ok = True; lv = P.LEVELS.index(2.)
        r = [W.world(n, w, a=5) for w in range(FAR, FAR + k)]; c = P.plant_of(n, 2., abc); usd = math.sqrt(abc[0] * 365)
        for i, (x, vd) in enumerate(r):
            y = x + c * np.abs(x); t = S.look_t(y[None])[0]; e = np.exp(np.minimum(S.wr_daily(y[None])[0][S.LOOKS - 1], 700)); fine = [q for q in range(26) if q >= 6 and S.LOOKS[q] >= vd and t[q] >= bd[.05][q]]; ok &= u['floor'][i, lv, 0] == (fine[0] if fine else 26); f2 = [q for q in fine if e[q] >= P.BARS['HV1-M, R 0'] * (1 - 1e-12)]; ok &= u['elond'][i, lv, 0, 0] == (f2[0] if f2 else 26)
            m = np.array([y[:q].mean() for q in S.LOOKS]); M, SE = S.look_stats(y[None]); z = .094 / usd; h = [q for q in range(26) if 365 * z * (m[q] + cv * (SE['fbB1'][0, q] if np.isfinite(SE['fbB1'][0, q]) else 0)) < -.01]; ok &= u['harm'][i, lv, 3] == (h[0] if h else 26); ok &= abs(u['d2_84'][i, lv] / (y[:84] ** 2).mean() - 1) < 1e-5 if (y[:84] != 0).any() else True; ok &= u['active84'][i, lv] == (y[:84] != 0).sum() and u['kill'][i, lv] == S.kill_day(-y[None])[0]
        tb = P.power_table(n, u, P.LEVELS, P.PLAN_ALPHAS, abc)[.05]; p = [x['full'] for x in tb['rows'] if x['reached'] and x['ir_null'] >= 0]; up = all(b >= a - .02 for a, b in zip(p, p[1:])); md = tb['mde80']['full']; mid = abs(P.at_ir(tb['rows'], md['ir'], lambda q: q['full']) - .8) < 1e-9 and md['ir'] < tb['largest_ir'] and P.at_ir(tb['rows'], 9., lambda q: q['full']) is None
        with quiet(): A = {q: W.long_run(unit(q)['mean_x'], unit(q)['mean_abs']) for q in ('SF-V7', 'ZI-70-10')}
        full = {a: NOM[N.akey(a)] for a in N.ALPHAS}; m = P.plan('HV1-M', 1.84, 9.4, A, full, worlds=60, types=tuple(A)); s = P.plan('TFR', 2.2, None, A, full, worlds=60, types=tuple(A)); h = P.plan('HVG-buy', 2., None, A, full, worlds=60, alpha=.025, types=tuple(A)); h2 = P.plan('HVG-buy', 2., 9.4, A, full, worlds=60, alpha=.025, types=tuple(A)); s2 = P.plan('TFR', 2.2, 9.4, A, full, worlds=60, types=tuple(A)); lab = [q['label'] for q in (m, s, h)] == ['promotable', 'forward-descriptive', 'forward-descriptive']; have = m['alpha'] == .05 and s['alpha'] == .0125 and m['types']['SF-V7']['power_full'] is not None and s['types']['SF-V7']['power_full'] is None and s['types']['SF-V7']['power_full_at_the_same_ir_null'] is not None and m['types']['ZI-70-10']['mde80_points'] and refuses(lambda: P.plan('HV1-M', 2., None, A, full), ValueError)
        hx = {q: [m['types'][q]['false_harm_bound'], h2['types'][q]['false_harm_bound']] for q in A}; harm = all(v is not None for x in hx.values() for v in x) and all(q['types'][k_]['false_harm_bound'] is None for q in (s, s2, h) for k_ in A) and 'in the full rule' == m['return_harm_bound'] == h2['return_harm_bound'] and s['return_harm_bound'] == s2['return_harm_bound'] and s['return_harm_bound'].startswith('not applicable') and h['return_harm_bound'].startswith('NOT in the full rule') and all(s['types'][k_]['power_full'] == s2['types'][k_]['power_full'] and s['types'][k_]['false_harm_stop'] == s2['types'][k_]['false_harm_stop'] for k_ in A)
        pairs = [('power_full', 'power_full_with_elond'), ('power_full_at_the_same_ir_null', 'power_full_with_elond_at_the_same_ir_null')]; tops = [('power_full_lowest', 'power_full_with_elond_lowest'), ('power_full_median', 'power_full_with_elond_median'), ('power_full_median_at_the_same_ir_null', 'power_full_with_elond_median_at_the_same_ir_null')]
        beside = all((v_[x_] is None) == (v_[y_] is None) and (v_[x_] is None or v_[y_] <= v_[x_]) for z_ in (m, s, s2) for v_, ps in [*((t_, pairs) for t_ in z_['types'].values()), (z_, tops)] for x_, y_ in ps) and m['power_full_with_elond_lowest'] == min(t_['power_full_with_elond'] for t_ in m['types'].values() if t_['reachable']) and s['power_full_with_elond_median_at_the_same_ir_null'] == np.median([t_['power_full_with_elond_at_the_same_ir_null'] for t_ in s['types'].values()]) and all(h2[y_] is None for _, y_ in tops) and h2['power_full_median'] is not None
        no = refuses(lambda: P.plan('TWF', 3., None, A, full, worlds=2, types=('SF-V7',)), ValueError) and refuses(lambda: P.plan('TWF', 3., 5., A, full, worlds=2, types=('SF-V7',)), ValueError)
        return ok and up and mid and lab and have and harm and no and beside, f'{k} worlds computed day by day give the same looks for the crossing, e-LOND, the harm bound, the kill and the blinded variance {ok}; the power rises with the effect and the MDE80 lies on it {up and mid}; labels read the planned IR alone {lab}; an IR above the ceiling of a type is reported as not reachable, with the power at the same effect in null SDs {bool(have)}; the return harm bound is in the rule of a money record, with or without a slot, never in that of a source, and the plan says which {harm}; every power that a plan quotes has the power with e-LOND beside it, none without a slot {beside}; TWF is refused {no}'
    R.run('C3-planning', "a record's plan on L2.N's worlds", planning)

    def orders():
        g = g_(15); x = g.standard_t(4, 260) + .1; cnt = np.array([0, 1, 2, 21, 60, 143, 260], np.int64); t, e, it = P._order_t(x, cnt); w = 0.
        with ls_t() as f: ft = [f(x[:n]) if n >= 21 else None for n in cnt]
        for k, n in enumerate(cnt):
            if n < 21: continue
            w = max(w, abs(ft[k] - t[k]), abs(it[k] - st.ttest_1samp(x[:n], 0).statistic), abs(e[k] - S.wr_loge(np.array([x[:n].sum()]), np.array([(x[:n] ** 2).sum()]), float(n))[0]) if x[:n].sum() > 0 else 0)
        b = NOM[N.akey(.0125)]; po = lambda *a_, **k_: P.plan_orders(*a_, b, first_world=FAR, **k_); a = po(0., 1., .28, worlds=3000); p = po(.3, 1., .28, worlds=600); q = po(.15, 1.25, .28, worlds=600); r = po(.15, 1.25, .28, worlds=600); few = po(5., 1., .008, worlds=100); g_bar = math.log(P.elond_bar(P.GAMMA['TWF'], 0)); full = True; stops = 0; seen = set(); idle = 0; kept = 0
        for ef, di, ra, lw in ((.3, 1., .28, 'normal'), (-.6, 1., .56, 't4'), (.1, 1.5, .56, 't4'), (.05, 1., 2., 'normal'), (.3, 1., .05, 'normal'), (.6, 1., .03, 't4'), (-3., .5, .06, 'normal')):
            n = 60; o = po(ef, di, ra, worlds=n, law=lw); c = dict(bare=0, full=0, el=0, old=0, k730=0, kf=0, fut=0, num=0.)
            for v in range(FAR, FAR + n):                                          # one world as FW would score it, day by day
                day, eps, vd = P.order_world(W.A_PLAN, lw, v, ra); y = ef + di * eps; bare_ = pro = pre = pel = fu = None; kd = None; dry = False
                for d in range(1, 729):
                    z = y[day <= d]; m_ = len(z); sm = z.sum(); V = (z ** 2).sum(); e_ = lambda S_: .5 * math.log(100 / (m_ + 100)) - m_ / 2 * math.log(1 - S_ * S_ / ((m_ + 100) * V)) if m_ and S_ > 0 else -np.inf
                    if kd is None and d >= 28 and e_(-sm) >= math.log(20.): kd = d
                    if d % 28 or (pro and pel and fu and bare_): continue
                    k_ = d // 28 - 1
                    if m_ < 20: dry |= 12 <= k_ < 25; continue                # no test at this look: no promotion, no futility; the kill was read above
                    x_ = z - z.mean(); M_ = max(.1 * m_, 1.); V_ = ((x_ ** 2).sum() + 2 * sum((1 - l / M_) * (x_[l:] * x_[:-l]).sum() for l in range(1, math.ceil(M_)))) / m_; t_ = z.mean() / math.sqrt(V_ / m_) if V_ > 1e-18 else 0.
                    hit = t_ >= b[k_]
                    if hit and bare_ is None: bare_ = d
                    if hit and d >= 196 and pre is None: pre = d
                    if hit and d >= 196 and d >= vd and pro is None: pro = d
                    if hit and d >= 196 and d >= vd and pel is None and e_(sm) >= g_bar: pel = d
                    if fu is None and 12 <= k_ < 25 and t_ < b[k_] and st.norm.sf((b[-1] - t_ / math.sqrt(d / 728)) / math.sqrt(1 - d / 728)) < .1: fu = d
                idle += dry; kept += dry and kd is not None
                big = 10 ** 6; f_ = lambda x_, *y_: x_ is not None and x_ < min([big] + [u for u in y_ if u is not None]); c['bare'] += bare_ is not None; c['full'] += f_(pro, fu, kd); c['el'] += f_(pel, fu, kd); c['old'] += f_(pre, fu); c['k730'] += kd is not None; c['num'] += len(y); c['kf'] += kd is not None and not f_(pro, fu, kd) and (fu is None or kd <= fu); c['fut'] += fu is not None and not f_(pro, fu, kd) and not (kd is not None and kd <= fu)
            got = [round(o[k_] * n) for k_ in ('power_bare', 'power_full', 'power_full_with_elond', 'power_without_volatility_day_and_kill', 'kill_730', 'stopped_by_the_kill', 'futile', 'orders_mean')]; full &= got == [c['bare'], c['full'], c['el'], c['old'], c['k730'], c['kf'], c['fut'], c['num']] and o['power_full'] <= o['power_without_volatility_day_and_kill']; stops += c['k730']; seen.add(o['label'])
        low = po(.6, 1., .05, worlds=300); never = po(5., 1., .008, worlds=100); dead = all(never[k_] == 0 for k_ in ('power_bare', 'power_full', 'futile', 'kill_730')); drop = low['power_full'] > .7 and low['power_full'] > .9 * low['power_bare'] and dead and idle > 60       # read as futile below 20 orders it would be 0.30
        high = [po(.1, 1., q_, worlds=40)['orders_mean'] / (728 * q_) for q_ in (1., 2.)]; every = all(abs(v - 1) < .02 for v in high) and P.MAX_ORDERS == 2000 and all(refuses(lambda: po(.1, 1., q_, worlds=1), ValueError) for q_ in (3., 5.)); d1 = P.order_world(5, 'normal', FAR, .28); d2 = P.order_world(5, 'normal', FAR, 2.); com = np.allclose(d1[1], d2[1][:len(d1[1])], atol=0) and np.allclose(d1[0] * .28, d2[0][:len(d1[0])] * 2., rtol=1e-12) and d1[2] == d2[2]; kl = P.order_kill(np.full(40, -1.), np.arange(1., 41.)) == 28 and P.order_kill(np.full(40, 1.), np.arange(1., 41.)) == S.NO_DAY == P.order_kill(np.empty(0), np.empty(0)); ok2 = full and stops > 20 and every and com and kl and drop and kept > 0
        return ok2 and w < 1e-9 and a['power_bare'] < .0125 + 4 * math.sqrt(.0125 / 3000) + .006 and p['power_full'] > .8 and p['label'] == 'promotable' and q['label'] == 'forward-descriptive' and q == r and few['power_bare'] == 0 and 195 < a['orders_mean'] < 213, f"the t over the orders is fixedb_t's, the plain t scipy's, the e-value the formula's ({w:.0e}); null pass {a['power_bare']:.4f} at 0.0125; {a['orders_mean']:.0f} orders in the box; the label asks for a power of 0.8; a look with fewer than {P.MIN_ORDERS} orders has no test, so it neither promotes nor stops for futility {drop}, and the kill still comes after it ({kept} worlds); 420 worlds scored day by day, the volatility day and the harm kill included, give the same counts ({stops} kills; {idle} worlds with a look from 13 on without a test) {full}; no order is left out and a plan above {P.MAX_ORDERS:,} orders is refused {every}; a world has the same draws at every rate {com}"
    R.run('C3-orders', "the per-order record's plan (TWF)", orders)

    def look3():
        f = P.look3_label; pr, fd = 'promotable', 'forward-descriptive'; a = f('HV1-M', 2., 1., 1., 60, pr) == (pr, 2.) and f('HV1-M', 2., 1., 1.5, 60, pr)[0] == fd and f('HV1-M', 1.5, 1., .5, 60, fd)[0] == pr and f('TFR', 2.4, 1., 1., 60, fd)[0] == pr and f('TFR', 2.2, 1., 1., 60, pr)[0] == fd; stay = f('HV1-M', 9., 1., 1e-9, 27, fd) == (fd, None) and f('TFB', 2., 1., 0., 60, 'x') == ('x', None); off = refuses(lambda: f('TWF', 3., 1., 1., 60, pr), ValueError) and refuses(lambda: f('TWF', 3., 1., 0., 0, pr), ValueError) and f('HVG-buy', 9., 1., 1., 60, fd) == (fd, None); n = 'ZI-57-10'; abc = W.long_run(unit(n)['mean_x'], unit(n)['mean_abs']); u = P.plan_unit(n, FAR, FAR + 400, P.LEVELS, abc, {a: NOM[N.akey(a)] for a in P.PLAN_ALPHAS}); t = P.look3_table(u, P.LEVELS, P.PLAN_ALPHAS); z = P.LEVELS.index(0.); s2 = float(u['d2'][:, z].mean()); w = 0.
        for r in t['rows']:
            slot = {.05: 'HV1-M', .0125: 'TFR'}.get(r['alpha'])
            if slot is None: continue
            lab = [f(slot, r['planned_ir'], s2, float(d), int(k), P.label(r['planned_ir'], r['alpha']))[0] == 'promotable' for d, k in zip(u['d2_84'][:, z], u['active84'][:, z])]; w = max(w, abs(np.mean(lab) - r['promotable_at_sigma_x1']))
        size = all(r['null_pass_and_promotable_x1'] <= float((u['bare'][:, z, P.PLAN_ALPHAS.index(r['alpha'])] < 26).mean()) + 1e-12 for r in t['rows']); return a and stay and off and w < 1e-12 and size, f'a larger sigma takes the label away and a smaller one gives it; fewer than {P.MIN_ACTIVE} non-zero days leave it {stay}; TWF is refused and a record without a slot stays forward-descriptive {off}; the table is the rule applied world by world ({w:.0e}); after the re-labelling no more null records pass than before {size}'
    R.run('C3-look3', "look 3's blinded re-labelling", look3)

    def offgrid():
        d, b = P.record_boundaries(28, .05, 1.); same = np.array_equal(d, S.LOOKS) and np.abs(b / B05 - 1).max() < 1e-9; d2, b2 = P.record_boundaries(14, .05, 1.1); return same and np.array_equal(d2[:26], N.OFF_LOOKS) and b2.min() > 1.1 * 1.9 and refuses(lambda: P.record_boundaries(29, .05, 1.), ValueError), f'a record whose first grid date is 28 days after its start has the stored boundaries {same}; another start has its own looks inside the 730-day box, times the same factor'
    R.run('C3-offgrid', 'boundaries for a start between two grid dates', offgrid)

# ===================================================================================================================== the runner
SM = os.path.join(RUN.DEV, 'smoke'); RT = os.path.join(RUN.DEV, 'restart_test.json')
def bare(d, **k):
    o = RUN.Run.__new__(RUN.Run); q = dict(d=d, ck=d, cuts=[], secs={}, before={}, live=[], sid='test', budget=0., test=True, cfg=dict(est_cpu_secs_per_world=RUN.EST_S, mode='test', seeds={}, files={}), cn=RUN.TEST); q.update(k)
    for a, v in q.items(): setattr(o, a, v)
    return o

# ---- a whole run inside this process (C3-ready). No program is started; the runner forks its own workers, as in every run
SCRIPT = os.path.join(R12, 'l2_c3_run.py'); TOP = os.path.realpath(ROOT) + os.sep; SHELL = 'cache/dev/C3/run_full.sh'          # the script is read by bash; the runner only hashes it
TR = dict(on=False, installed=False, log=-1, own='')        # an audit hook cannot be removed: `on` is its switch, and while it is off the hook returns at once
REFUSED = {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.spawn', 'os.fork', 'os.forkpty', 'pty.spawn', 'socket.connect', 'socket.bind', 'socket.sendto', 'socket.sendmsg', 'socket.getaddrinfo', 'socket.gethostbyname', 'sqlite3.connect'}
CHANGES = {'os.rename': (0, 1), 'os.remove': (0,), 'os.rmdir': (0,), 'os.truncate': (0,), 'os.mkdir': (0,), 'os.link': (1,), 'os.symlink': (1,)}      # event -> which of its arguments are paths that it changes
class RunFault(RuntimeError):
    """the traced run tried to write outside its folder, to reach the network or a database, or to start a process: refused before it happens"""

def note(kind, what):
    """one line of the log, '<pid> <kind> <what>'. O_APPEND keeps the lines of the forked workers whole"""
    os.write(TR['log'], f'{os.getpid()} {kind} {what}\n'.encode())
    if kind in 'WX': raise RunFault(f'{what}: refused in a traced run')

def runners_worker(f):
    """is the fork that the frame f makes the one of a multiprocessing.Process on the runner's own worker()?"""
    c = getattr(getattr(f.f_locals.get('process_obj'), '_target', None), '__code__', None) if f.f_code is multiprocessing.popen_fork.Popen._launch.__code__ else None
    return c is not None and (c.co_filename, c.co_name) == (SCRIPT, 'worker')

def hook(e, a):
    """the audit hook: R a file is read, H it is only hashed because it is in the list (the runner's verify(), the code hashes of the register's keys), O a write inside the run's folder, W one outside it, F the fork of a worker, X the
    network, a database or any other process. W and X are refused; the event comes before the act, so nothing has happened then"""
    if not TR['on']: return
    mine = lambda p: 'O' if p.startswith((TR['own'], '/dev/')) else 'W'          # (a look at a frame is an event too, so only the events below may take one)
    if e == 'open' and isinstance(a[0], (str, bytes)):
        f = sys._getframe(1); p = os.path.realpath(os.fsdecode(a[0])); w = any(c in a[1] for c in 'wax+') if a[1] else a[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT); c = f.f_code.co_name; note(mine(p) if w else 'H' if c == '_sha_file' or (c == 'sha' and f.f_back.f_code.co_filename == SCRIPT and f.f_back.f_code.co_name == 'verify') else 'R', p)
    elif e in CHANGES:
        for x in (a[i] for i in CHANGES[e]):
            if isinstance(x, (str, bytes)) and not (e == 'os.mkdir' and os.path.isdir(x)): p = os.path.realpath(os.fsdecode(x)); note(mine(p), p)          # makedirs(exist_ok=True) asks for folders that are there
    elif e in REFUSED: note('F' if e == 'os.fork' and runners_worker(sys._getframe(1)) else 'X', e)

@contextlib.contextmanager
def traced(log, own):
    """the switch is on inside the block"""
    if not TR['installed']: sys.addaudithook(hook); TR['installed'] = True
    fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_APPEND); old = _posixsubprocess.fork_exec; _posixsubprocess.fork_exec = lambda *a, **k: note('X', '_posixsubprocess.fork_exec')          # multiprocessing's spawn uses it, without an audit event
    TR.update(log=fd, own=os.path.realpath(own) + os.sep, on=True)
    try: yield
    finally: TR.update(on=False, log=-1, own=''); _posixsubprocess.fork_exec = old; os.close(fd)

@contextlib.contextmanager
def as_started(argv, env):
    """this process as a start of the script finds a new one: no module of the project is loaded, the script's folder is the first of the path, no source line is remembered. Afterwards the modules (the same objects), the
    path, the arguments, the environment and the warning filters are the ones from before"""
    ours = lambda: [n for n, m in list(sys.modules.items()) if n != '__main__' and os.path.realpath(getattr(m, '__file__', None) or os.sep).startswith(TOP)]
    keep = {n: sys.modules[n] for n in ours()}; old = (sys.argv, list(sys.path), dict(os.environ))
    for n in keep: del sys.modules[n]
    sys.argv = argv; sys.path[:] = [os.path.dirname(argv[0])] + [p for p in old[1] if not os.path.realpath(p or os.curdir).startswith(TOP)]; os.environ.update(env); linecache.clearcache()
    try:
        with warnings.catch_warnings(): yield
    finally:
        for n in ours(): del sys.modules[n]
        sys.modules.update(keep); sys.argv = old[0]; sys.path[:] = old[1]
        for k in set(os.environ) - set(old[2]): del os.environ[k]
        os.environ.update(old[2])

def traced_run():
    """a whole run at the tiny counts in a throw-away folder, prepared before the trace, with two workers a pass; stopped after 20 minutes. Returns how it ended, what it printed, what the log holds and
    whether the hook was silent afterwards; folder and log are removed"""
    def late(*a): raise TimeoutError('the traced run took more than 20 minutes')
    d = os.path.join(l2t.TMPD, 'c3trace'); log = d + '.files'; shutil.rmtree(d, ignore_errors=True); out = io.StringIO(); end = 'no exit status'; kids = set(multiprocessing.active_children())
    with quiet(): RUN.ready(d, 'test')
    clock = signal.signal(signal.SIGALRM, late); signal.alarm(1200)
    try:
        gc.collect()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), traced(log, d):
            with as_started([SCRIPT, 'run', d], dict(C3_WORKERS='2')):
                try: runpy.run_path(SCRIPT, run_name='__main__')
                except SystemExit as e: end = e.code
                except Exception as e: end = f'{type(e).__name__}: {e}'
            gc.collect()          # the run's modules are gone: what their objects do when they are released is still seen
    finally: signal.alarm(0); signal.signal(signal.SIGALRM, clock)
    for p in set(multiprocessing.active_children()) - kids: p.kill(); p.join()          # a run that ended with an error leaves its workers to the end of its process, which here goes on
    gc.collect(); ls = [l.split(' ', 2) for l in open(log, encoding='utf-8').read().split('\n') if l]; t = dict(end=end, done=os.path.exists(os.path.join(d, 'DONE.json')), said=out.getvalue(), silent=silent(log), forks=sum(k == 'F' for _, k, _ in ls), worker_lines=sum(int(p) != os.getpid() for p, _, _ in ls), worker_pids=len({p for p, _, _ in ls} - {str(os.getpid())}))
    t.update({k: {v for _, q, v in ls if q == k} for k in 'RHWX'}); shutil.rmtree(d, ignore_errors=True); os.remove(log); return t

def whole_run():
    """(what a traced run did, judged): it is good only if the hook was silent afterwards and the state of this process is the one from before; `state` names what is not"""
    before = world(); t = traced_run(); j = judged(t); j['state'] = [k for k, v in world().items() if v != before[k]]; j['ok'] = j['ok'] and t['silent'] and not j['state']; return t, j

def judged(t):
    """what a traced run did, against the list of READY.json (RUN.CODE and RUN.INPUTS)"""
    src = lambda x: importlib.util.source_from_cache(x) if x.endswith('.pyc') else x; own = os.path.realpath(os.path.join(l2t.TMPD, 'c3trace')) + os.sep; rel = lambda x: os.path.relpath(x, os.path.realpath(R12)).replace(os.sep, '/')
    files = lambda k: {rel(src(x)) for x in t[k] if x.startswith(TOP) and not x.startswith(own)}; used = files('R'); op = used | files('H'); known = set(RUN.CODE + RUN.INPUTS); snap = {x for x in op if x.startswith('cache/app_snapshot/')}
    end = t['end'] == 0 and t['done']; j = dict(ended=end, extra=sorted(op - known - snap - {'../research_V0.11/out/trials.jsonl'}), never=sorted(known - used - {SHELL}) if end else [], wrote=sorted(rel(x) for x in t['W']), bad=sorted(t['X'])); frozen = set(RUN.FROZEN) <= used; pins = {'out/app_snapshot.sha256', 'out/v011_register.sha256'} <= known & used
    j['ok'] = j['ended'] and not (j['extra'] or j['never'] or j['wrote'] or j['bad']) and frozen and pins and {SHELL} <= known & op and t['forks'] == t['worker_pids'] > 0
    j['text'] = (f"a whole run opens {len(op) - len(snap)} other files of the project beside {len(snap)} of the snapshot, the {len(RUN.FROZEN)} of the frozen engine included {frozen}; not listed: {j['extra']}, listed and used by nothing (beside {SHELL}, which bash reads): {j['never']}; it writes outside its folder: {j['wrote']}; "
                 f"network, database or another process: {j['bad']}") + ('' if j['ended'] else f"; it did not end well: {t['end']} {t['said'][-600:]}"); return j

def silent(log):
    """is the hook off? A file written and removed outside the run's folder and a database opened in memory, three things that it refuses during a run, happen, and like the calls for a program and a connection they add nothing to the log"""
    n = os.path.getsize(log); p = os.path.join(l2t.TMPD, 'c3off.txt')
    with open(p, 'w') as f: f.write('x')
    os.remove(p); sqlite3.connect(':memory:').close(); hook('subprocess.Popen', ('none', [], None, None)); hook('socket.connect', (None, ('127.0.0.1', 9))); return not TR['on'] and os.path.getsize(log) == n > 0

def at_exit():
    """how much waits for the end of this process: the callbacks of atexit, of weakref.finalize (without numba's, one for each function it compiles), of multiprocessing and of threading. What a run adds would happen when the hook is off, so it counts as a change"""
    own = [f for f in weakref.finalize._registry.values() if f.atexit and not str(getattr(f.func, '__module__', '')).startswith('numba')]; return atexit._ncallbacks(), len(own), len(multiprocessing.util._finalizer_registry), len(threading._threading_atexits)

def world():
    """what the checks of this file share: the project's modules (by object), the path, the environment and the rest of the process's state"""
    r = random.getstate(); q = np.random.get_state(); fd = '/proc/self/fd'
    return dict(modules={n: id(m) for n, m in sys.modules.items() if os.path.realpath(getattr(m, '__file__', None) or os.sep).startswith(TOP)}, main=id(sys.modules['__main__']), argv=list(sys.argv), path=list(sys.path), environ=dict(os.environ), cwd=os.getcwd(), streams=(id(sys.stdout), id(sys.stderr)), filters=list(warnings.filters),
                random=(r, q[0], q[1].tolist(), q[2:]), floats=(np.geterr(), pd.get_option('mode.chained_assignment')), signals={s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGCHLD, signal.SIGALRM)}, threads=threading.active_count(), children=len(multiprocessing.active_children()), open_files=len(os.listdir(fd)) if os.path.isdir(fd) else 0,
                start=(multiprocessing.get_start_method(allow_none=True), _posixsubprocess.fork_exec), vault=lib.s3_batch(), register=lib.REGISTER, at_exit=at_exit())

@contextlib.contextmanager
def planted(act, where):
    """act() inside the traced run: each time a worker process saves a unit (numpy.savez), or when the main process asks for its workers (multiprocessing.get_context)"""
    obj, name = (np, 'savez') if where == 'worker' else (multiprocessing, 'get_context'); old = getattr(obj, name)
    def f(*a, **k): act(); return old(*a, **k)
    setattr(obj, name, f)
    try: yield
    finally: setattr(obj, name, old)

def t_runner(R):
    def ready():
        """READY.json names every file that a run executes or reads: a whole run at the tiny counts, as run_full.sh starts it (l2_c3_run.py is the main script, so
        the registration's source audit loads lib_engine and the frozen engine), traced in this process (traced_run). A compiled file counts as its source. Two
        kinds of file are not listed one by one: the snapshot's (check_snapshot holds each against out/app_snapshot.sha256) and V0.11's register (held against
        out/v011_register.sha256 at every use); both hash files are listed. A file that the runner only hashes, because it is in the list, is not used by that:
        run_full.sh is the one such file, and bash reads it"""
        p = os.path.join(RUN.DEV, 'READY.json'); r = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None; fresh = r is not None and all(RUN.sha(os.path.join(R12, f)) == h for f, h in r['files'].items()) and set(r['files']) == set(RUN.CODE + RUN.INPUTS) and r['mode'] == 'full' and r['counts'] == RUN.FULL
        t, j = whole_run()
        return fresh and j['ok'], (f"cache/dev/C3/READY.json holds the present hashes of {len(RUN.CODE)} code and {len(RUN.INPUTS)} input files {fresh}; {j['text']}; no program is started: the run is traced in this process, and its {t['forks']} forked workers inherit "
            f"the hook and its open log ({t['worker_lines']} lines from {t['worker_pids']} of them); afterwards the hook is off and notes and stops nothing {t['silent']}, and the state that the next checks find is the one from before, with nothing new that waits for the end of this process {not j['state']} {j['state'] or ''}")
    R.run('C3-ready', 'READY.json and the files a whole run opens', ready)

    def faults():
        """C3-ready's own test: one fault at a time planted in a whole run, by a function that the runner calls. Each makes the check fail and is the only thing it
        names. A write outside the folder, a network call and a process start are refused before they happen, so nothing is left behind. What a run leaves for the end of
        its process cannot be judged when it is left, so leaving it is the fault (`state`); each plant takes it back afterwards"""
        mark = os.path.join(R12, 'cache', 'c3', 'planted.txt'); listed = lambda: {f: RUN.sha(os.path.join(R12, f)) for f in RUN.CODE + RUN.INPUTS}; tree = lambda: (listed(), {f: RUN.sha(os.path.join(lib.OUT, f)) for f in sorted(os.listdir(lib.OUT))}, sorted(os.listdir(os.path.dirname(mark)))); w0 = world(); t0 = tree(); out = {}
        def connect():
            with socket.socket() as c: c.connect(('127.0.0.1', 9))
        def fork():                                                                # if it were not refused, the child would end here
            if (pid := getattr(os, 'fork')()) == 0: os._exit(0)
            os.waitpid(pid, 0)
        spare = 'README.md'; read = lambda: open(os.path.join(R12, spare), encoding='utf-8').close(); start = lambda m, f, *a: lambda: getattr(importlib.import_module(m), f)(*a); write = lambda: open(mark, 'w').close(); undo = []; slots = []; here = os.getpid(); late = 'a write outside the folder when an object of the run is released'
        def exit_plain(): atexit.register(write); undo.append(lambda: atexit.unregister(write)); slots.append(1)          # (atexit goes on counting the empty place of a callback that was taken back)
        def exit_weakref(): o = type('Kept', (), {})(); f = weakref.finalize(o, write); undo.append(lambda: (f.detach(), o))
        def exit_multiprocessing(): undo.append(multiprocessing.util.Finalize(None, write, exitpriority=0).cancel)
        def exit_threading(): threading._register_atexit(lambda: os.getpid() == here and write()); undo.append(threading._threading_atexits.pop)          # (a worker ends with the hook on, so it would show the write itself)
        class Late:
            def __del__(self): write()
        def released():
            m = sys.modules['l2_c3_null']                                          # the run's own copy, which goes when the run has ended
            if not hasattr(m, 'planted'): m.planted = Late()
        for nm, where, act, key, want in (('a file read in a worker that the list does not hold', 'worker', read, 'extra', [spare]), ('the same in the main process', 'parent', read, 'extra', [spare]), ('a listed file that nothing uses', None, None, 'never', [spare]),
                                          ('a write outside the folder, in a worker', 'worker', lambda: open(mark, 'w').close(), 'wrote', ['cache/c3/planted.txt']), ('a file removed outside the folder', 'parent', lambda: os.remove(mark), 'wrote', ['cache/c3/planted.txt']),
                                          ('a network connection, in a worker', 'worker', connect, 'bad', ['socket.connect']), ('a program', 'parent', start('subprocess', 'run', ['true']), 'bad', ['subprocess.Popen']), ('a shell command, in a worker', 'worker', start('os', 'system', 'true'), 'bad', ['os.system']),
                                          ('a fork that is no worker of the runner', 'parent', fork, 'bad', ['os.fork']), ('a program started below the audit events', 'parent', start('_posixsubprocess', 'fork_exec'), 'bad', ['_posixsubprocess.fork_exec']), ('a write left to atexit', 'parent', exit_plain, 'state', ['at_exit']), ('a write left to weakref.finalize', 'parent', exit_weakref, 'state', ['at_exit']),
                                          ('a write left to a finalizer of multiprocessing', 'parent', exit_multiprocessing, 'state', ['at_exit']), ('a write left to the end of the threads', 'parent', exit_threading, 'state', ['at_exit']), (late, 'parent', released, 'wrote', ['cache/c3/planted.txt'])):
            keep = RUN.INPUTS
            try:
                if act is None: RUN.INPUTS = keep + (spare,)
                with planted(act, where) if act else contextlib.nullcontext(): t, j = whole_run()
            finally:
                RUN.INPUTS = keep
                while undo: undo.pop()()
            refused = key in ('wrote', 'bad'); tb = {'tests_l2/test_c3.py', '<unknown>'} if refused else set()               # the traceback of the refused call reads lines of this file
            out[nm] = j['ok'] is False and j[key] == want and not any(set(j[k]) - (tb if k == 'extra' else set()) for k in ('extra', 'never', 'wrote', 'bad', 'state') if k != key) and j['ended'] is (not refused or nm == late) and t['silent']
        w1 = world(); w1['at_exit'] = (w1['at_exit'][0] - len(slots), *w1['at_exit'][1:]); moved = [k for k, v in w1.items() if v != w0[k]]; same = tree() == t0 and not moved and not os.path.exists(mark); clean = whole_run()[1]['ok']
        return all(out.values()) and same and clean, f'each alone makes the check fail and is named, nothing else is: {out}; the listed files, out/ and the state of this process are as before {same} {moved or ''}; without a fault the same check passes again {clean}'
    R.run('C3-ready-faults', 'C3-ready finds each planted fault', faults)

    def refused():
        """each file of READY.json, changed or missing, ends the start with status 4 before a folder, a registration or an engine exists"""
        d = os.path.join(l2t.TMPD, 'c3refuse'); fs = {f: RUN.sha(os.path.join(R12, f)) for f in RUN.CODE + RUN.INPUTS}; st_ = []; txt = []
        def start(files):
            shutil.rmtree(d, ignore_errors=True); os.makedirs(d); o = bare(d, cfg=dict(mode='test', files=files), ck=os.path.join(d, 'ckpt'), out=os.path.join(d, 'out')); s = io.StringIO()
            with contextlib.redirect_stdout(s): c = o.main()
            txt.append(s.getvalue()); return c == 4 and os.listdir(d) == []
        for f in fs: st_.append(start({**fs, f: '0' * 64}) and f in txt[-1])
        gone = start({**fs, '../frozen/no_such_file.py': '0' * 64}) and 'no_such_file' in txt[-1]; shutil.rmtree(d, ignore_errors=True); return all(st_) and gone and len(st_) == len(fs), f'each of the {len(fs)} listed files with another hash is refused with status 4 and named {all(st_)}, and so is a listed file that does not exist {gone}; nothing is written then'
    R.run('C3-refused', 'a changed or missing file', refused)

    def outputs():
        """the layout of the outputs, on the smoke run's files (their numbers are not results)"""
        done = json.load(open(os.path.join(SM, 'DONE.json'), encoding='utf-8')); o = os.path.join(SM, 'out'); hs = all(RUN.sha(os.path.join(SM, f)) == h for f, h in done['outputs'].items()); a = json.load(open(os.path.join(o, 'L2N.json'), encoding='utf-8')); f = json.load(open(os.path.join(o, 'L2F.json'), encoding='utf-8')); al = {N.akey(x) for x in N.ALPHAS}; rd = lambda q: pd.read_csv(os.path.join(o, q)); sz = rd('L2N_size.csv'); mt = rd('L2N_methods.csv'); pw = rd('L2F_power.csv'); po = rd('L2F_pools.csv'); od = rd('L2F_orders.csv')
        n = set(a['boundaries']) == al == set(f['boundaries']) and all(len(v['final']) == 26 and v['factor'] >= 1 and np.allclose(np.array(v['nominal']) * v['factor'], v['final'], rtol=1e-8) and f['boundaries'][k] == v['final'] for k, v in a['boundaries'].items()) and set(a['retests']) == {'D5.1', 'D5.4', 'D5.5', 'D5.6'} and all(v['retest_of'] == k and v['new'] for k, v in a['retests'].items()); t = len(sz) == 14 * 6 and len(mt) == 10 * (11 + 4 + 4) and len(pw) == 14 * 3 * len(P.LEVELS) and set(po.scenario) == set(P.SCENARIOS) and len(od) == 90
        l2f = set(f) >= {'pools', 'slots', 'thresholds', 'elond', 'recycling', 'harm', 'look3', 'at_the_thresholds', 'HVG', 'long_run', 'scale_factors'} and f['slots']['HV1-M']['threshold'] == 1.84 and f['slots']['TFB']['threshold'] == 2.35 and f['HVG']['label'].startswith('forward-descriptive') and abs(f['HVG']['known_variance_power'] - .79) < .006; seeds_ = a['seeds'] == json.loads(RUN.jdump(RUN.seeds())); hf = all({os.path.basename(l.split()[1]) for l in open(os.path.join(o, s), encoding='utf-8')} == set(v) for s, v in RUN.SHAS.items())
        dn = a['dense_worlds']; sen = dn == f['dense_worlds'] and done['dense_worlds'] == dn['sentence'] and len(dn['sentence']) > 60 and set(dn['by_alpha']) == al and all(set(v['types']) == set(W.DENSE) for v in dn['by_alpha'].values()) and all((x > float(k_) + 1e-6) == (t_ in dn['by_alpha'][N.akey(float(k_))]['too_often']) for k_, t_, x in zip(sz.alpha, sz.world_type, sz.rate_final) if t_ in W.DENSE)
        said = 'earlier look in calendar time' in f['elond']['bar'] and f['elond']['guarantee'] == P.ELOND_VALID and 'number of non-zero days' in f['look3']['reads'] and 'never the mean of d' in f['look3']['reads'] and f['harm']['return_bound'].startswith('records scored on a return difference') and (src := f['harm']['return_bound_of_a_source']).startswith('not applicable') and 'is stored at each look and shown to nobody before the record has its verdict' in src and 'print' not in src and 'applies to every record, sources included' in src and 'harm kill included' in f['slots']['TWF']['threshold'] and 'neither promotes nor stops for futility' in f['slots']['TWF']['threshold'] and all(v['sentence'].startswith(f'At alpha {k_} ') and all(f'{t_} in ' in v['sentence'] for t_ in v['too_often']) for k_, v in a['dense_worlds']['by_alpha'].items()) and {(x['record'], 'with_the_return_harm_bound' in x) for x in f['at_the_thresholds']} == {('HV1-M', True), ('HVG (no slot)', True), ('a source', False)} and {'power_without_volatility_day_and_kill', 'kill_730'} <= set(od.columns)
        l2f = l2f and sen and said; A, B, F, j = P.machinery(o); load = set(A) == set(W.BY) and set(B) == set(N.ALPHAS) and all(len(v) == 26 for v in B.values()) and F[.05] == a['boundaries']['0.05']['factor']; d = os.path.join(l2t.TMPD, 'c3mach'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); shutil.copy(os.path.join(o, 'L2F.sha256'), d); open(os.path.join(d, 'L2F.json'), 'w').write(open(os.path.join(o, 'L2F.json'), encoding='utf-8').read() + ' '); bad = refuses(lambda: P.machinery(d), RuntimeError); g2 = dict(f, records_can_be_promotable=False); txt = json.dumps(g2); open(os.path.join(d, 'L2F.json'), 'w').write(txt); open(os.path.join(d, 'L2F.sha256'), 'w').write(f'{RUN.hashlib.sha256(txt.encode()).hexdigest()}  out/L2F.json\n'); bad &= refuses(lambda: P.machinery(d), RuntimeError); shutil.rmtree(d)
        code = json.load(open(os.path.join(SM, 'READY.json'), encoding='utf-8'))['files']; now = all(RUN.sha(os.path.join(R12, q)) == h for q, h in code.items()); return hs and n and t and l2f and seeds_ and hf and load and bad and now, f'every output with its hash {hs and hf}; boundaries = nominal x factor at six levels, in both files {n}; one row per type, method, level, scenario and order case {t}; the sentence on the types without zero days stands in both files and in DONE.json and agrees with the table {sen}; the readings fixed by the session of the owner are in L2F.json {said}; the machinery FW needs {l2f}, read back through its hash {load}, refused when the file differs or no null is calibrated {bad}; the smoke run used the present code {now}'
    R.run('C3-outputs', 'what the run writes, and what FW reads', outputs)

    def cuts():
        """the budget: each pass is cut once, by name, with the rule that the text gives it"""
        d = os.path.join(l2t.TMPD, 'c3cut'); us = [('orders_00', 'orders|0', (2,), 10), ('orders_01', 'orders|1', (2,), 10)]; r = []
        for tag in ('size', 'retest', 'plan'):
            shutil.rmtree(d, ignore_errors=True); os.makedirs(d); o = bare(d)
            with quiet(): o.run_units(us, tag, us, None); o.run_units(us, tag, us, None)
            r.append([(c['rule'], c['tag'], c['units']) for c in o.cuts])
        rules = r == [[('L2.N', 'size', ['orders_00', 'orders_01'])], [('L2.B (c)', 'retest', ['orders_00', 'orders_01'])], [('L2.B (b)', 'plan', ['orders_00', 'orders_01'])]]; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); ctx = dict(bounds={a: NOM[N.akey(a)].tolist() for a in N.ALPHAS}); o = bare(d, cuts=[dict(tag='plan', units=['orders_01'])])
        with quiet(): o.run_units(us, 'plan', us, ctx)
        lost = sorted(f for f in os.listdir(d) if f.endswith('.npz')) == ['orders_00.npz'] and len(o.cuts) == 1; read = set(o.arrays(us)) == {'0'}; o.cuts = []; miss = refuses(lambda: o.arrays(us), RuntimeError); open(o.path('orders_00'), 'r+b').truncate(60); brk = refuses(lambda: o.count(us), RuntimeError)
        o = bare(d, before={'a': 3600.}); led = 3600 <= o.used() * 3600 < 3600 + 3600 and (o.note_spent() or 'a' in json.load(open(os.path.join(d, 'spent.json'), encoding='utf-8'))); o.secs = {'null': [1e5, 1]}; low = o.used() * 3600 == 1e5; shutil.rmtree(d, ignore_errors=True); had = os.environ.pop('C3_WORKERS', None); wk = [RUN.workers_wanted()]
        for v in ('1', '2', '3'): os.environ['C3_WORKERS'] = v; wk.append(RUN.workers_wanted())
        for v in ('0', '4', 'x'): os.environ['C3_WORKERS'] = v; wk.append(refuses(RUN.workers_wanted, RuntimeError))
        os.environ.pop('C3_WORKERS')
        if had is not None: os.environ['C3_WORKERS'] = had
        low = low and wk == [3, 1, 2, 3, True, True, True]; return rules and lost and read and miss and brk and led and low, f'size, re-test and plan cuts carry their own rule {rules}; a unit lost by a kill before the cut is computed again {lost}; a missing or broken unit that no cut names stops the evaluation {miss and brk}; the budget begins with what earlier starts spent {bool(led)}; 1 to 3 worker processes, never more {wk[0] == 3 and all(wk)}'
    R.run('C3-cuts', "L2.B's budget in the scheduler", cuts)

    def rule_b():
        """L2.B rule (b) on plan units of fewer worlds than the minimum: the resampled types are left out, the parametric ones are estimates"""
        st_ = {n: unit(n, 60) for n in ('SF-v7z', 'ZI-70-42', 'iid')}; bd = {a: NOM[N.akey(a)] for a in P.PLAN_ALPHAS}; o = bare(None, cn=dict(RUN.TEST, plan=2000), state=dict(calibrated=True), dense=dict(sentence='none'), abc={n: W.long_run(x['mean_x'], x['mean_abs']) for n, x in st_.items()}, cal={N.akey(a): dict(final=NOM[N.akey(a)].tolist(), factor=1.) for a in N.ALPHAS}, cv=1.84); pl = {n: P.plan_unit(n, FAR, FAR + 8, P.LEVELS, o.abc[n], bd, off=bd, cv=1.84) for n in st_}; e = lambda k: json.loads(o.tables_f(dict(plan=k, pool={}, orders={}))['L2F.json']); a = e(pl); o.cn = dict(RUN.TEST, plan=8); b = e(pl)
        return set(a['mde80']) == {'ZI-70-42', 'iid'} and set(a['resampled_types_left_out']) == set(W.SF + W.SYN) and len(a['power_tables_that_are_estimates']) == 14 and a['power_tables_that_are_estimates']['iid'] == 8 and a['power_tables_that_are_estimates']['t3'] == 0 and set(b['mde80']) == set(st_), 'below 1,000 worlds a plan table of a resampled type is not written and one of a parametric type is marked as an estimate with its worlds; at the count every table stands'
    R.run('C3-rule-b', 'a cut plan pass', rule_b)

    def restart():
        """run_full.sh from end to end: cache/dev/C3/restart_test.sh writes what it saw"""
        if not os.path.exists(RT): return False, 'cache/dev/C3/restart_test.json is missing: run cache/dev/C3/restart_test.sh'
        r = json.load(open(RT, encoding='utf-8')); now = all(RUN.sha(os.path.join(R12, f)) == h for f, h in r['code'].items()) and set(r['code']) == set(RUN.CODE); sh = open(os.path.join(RUN.DEV, 'run_full.sh'), encoding='utf-8').read(); parts = 'flock -n 9' in sh and 'exit 3' in sh and 'nice -n 10' in sh and all(f'{v}=1' in sh for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS')) and RUN.WORKERS == 3 and r['workers_of_the_last_start'] == 1; return r['ok'] and now and parts, f"killed at {r['killed_at_units']} of {r['units']} units and started again: equal outputs {r['equal']}, registrations {r['registrations']}, the last start with one worker process; a second start ends with {r['second_start']}, a changed file with {r['changed_file']}, a changed file of the frozen engine with {r['changed_frozen_file']}, a missing one with {r['missing_file']}, no READY.json with {r['without_ready_exit']}; without a budget: no null calibrated {r['no_budget']['calibrated'] is False}; a budget that ends after the size pass: calibrated {r['budget_after_the_size_pass']['calibrated']}, re-tests at the worlds reached; the tested code is the present code {now}"
    R.run('C3-restart', 'the script: lock, hashes, one registration, kill and restart', restart)

    def register():
        """six registrations through the pinned-hash check, once, with the re-tests' fields; the real register is refused"""
        d = os.path.join(l2t.TMPD, 'c3reg'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); real = RUN.sha(lib.REGISTER); o = bare(d)
        with quiet(): o.register(); o.register()
        rows = [json.loads(l) for l in open(os.path.join(d, 'trials.jsonl'), encoding='utf-8')]; re_ = {r['retest_of'] for r in rows if r.get('retest_of')}; ok = len(rows) == 6 and re_ == {'D5.1', 'D5.4', 'D5.5', 'D5.6'} and all((r.get('seen') is True) == bool(r.get('retest_of')) and r['kind'] == 'test' and r['family'] == 'deterministic' and r['label'] == 'confirmatory' for r in rows) and [r['prereg'].split('#')[1].split('@')[0] for r in rows].count('L2.F') == 1; keep = rows[:3]; open(os.path.join(d, 'trials.jsonl'), 'w', encoding='utf-8').write(''.join(json.dumps(r) + '\n' for r in keep)); o = bare(d)
        with quiet(): o.register()
        rest = len(open(os.path.join(d, 'trials.jsonl'), encoding='utf-8').readlines()) == 6; shutil.rmtree(d, ignore_errors=True); lib.audit_raw_calls(os.path.join(R12, 'l2_c3_run.py')); return ok and rest and RUN.sha(lib.REGISTER) == real, f'L2.N, L2.F and the four re-tests (retest_of, seen, family deterministic), a second start adds none, a start after a kill between two lines adds the missing ones {rest}; the real register is untouched'
    R.run('C3-register', 'the registrations', register)

def main(argv=()):
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('C3', only=only, skip=skip); os.makedirs(l2t.TMPD, exist_ok=True); t_stats(R); t_worlds(R); t_null(R); t_plan(R); t_runner(R)
    R.save('test_c3' if not (only or skip) else 'test_c3_partial'); return R.exit_code()

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
