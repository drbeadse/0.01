"""Batch L2, sub-batch R2 (PREREG-2 section 3, L2.1): the statistics repairs L2-4 (stepm's zero-variance members), L2-5 (spa when no member
beats its benchmark), L2-6 (DDM's warm start), L2-8 (corp with tied forecasts pooled), L2-9 (logistic_fit's guarded Newton), L2-10
(ledoit_wolf_sharpe's block floor 10) and L2-13 (simulated fixed-b critical values), each with its acceptance test as the L2.1 table
writes it and the before/after where the table gives one.

Run: python3 -I tests_l2/test_r2.py [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git, no real market row: every check
uses synthetic series or stored V0.11 artefacts, for which it prints booleans, counts and maximum differences only, PREREG-2 section 3,
"Rules"). No check of this file needs S3; --s3-batch is accepted and ignored, so the acceptance run can call every test file alike.

Seeds (PREREG-2 2.8; owner-session decision D-V12-L2-5, L2_OWNER_SESSION.md). New fixtures and every new draw use the seed table:
batch L2 (b = 1), shared inputs (a = 0), l2t.SEED = 20262222; fixture k of item L2-<item> comes from SeedSequence(SEED, spawn_key=(2,
item, k)) (gen), and every stepm and spa bootstrap of a fixture uses seed SEED. A check whose purpose is to reproduce a value recorded
before PREREG-2 replays that computation with the seeds it was recorded under; each such check names its seed where it draws:
  * L2-5a and L2-5c: carry.md's synthetic all-worse SPA family (the design note's printed example, (0.0, 0.0, 0.881)): data seed 2026,
    bootstrap seed 0, 5,000 draws; default_rng(2026).standard_normal((600, 3)) - c reproduces it exactly for every shift c >= 0.2;
  * L2-4a-as-written: the same recorded construction with an identically-0 member appended (the search for the table's 0.922);
  * L2-6a: D6's six validation streams, from b_D6.validate's generator (V0.11's SEED0 + 600 + 1);
  * L2-13-v011, L2-13a, L2-13d: V0.11's cached fixed-b tables (seed 7: 200,000 paths of 500 steps; seed 11: 400,000 of 1,000);
  * L2-4b: B6's stored stepm input (b6_short's SEED0 + 62 and its own block);
  * L2-13d and L2-13d-as-written: A4's own input, default_rng(1).standard_normal(500).

Recorded readings (PREREG-2 2.14; the as-written result is printed with the status RECORDED and is never replaced; the adopted reading
is printed beside it and is the line that passes or fails):
  * D-V12-L2-6, L2-4: the table's sentence 'its p goes from 0.922 to 1' names a before value that cannot be reproduced. carry.md
    printed 0.922 for 'a synthetic family (600 days, one member identically 0)' and did not record the family; on its one recorded
    construction the value is 0.907 at shift 0 and 0.937 at shift 0.005. L2-4a-as-written records that; L2-4a is the adopted reading,
    the mechanism on a seed-table family (the running maximum before, 1 after, the others bit-identical), with L2-4b (B6.2-Q S2 = 1).
  * D-V12-L2-4, K2's A4: V0.11's A4 holds the sub-check fixedb_t(...)['cv95'] == kv_cv(0.1, 0.95), which L2-13 makes false by
    design. L2-13d-as-written records that; L2-13d is the adopted reading (cv95 == fixedb_cv(0.95), the simulated primary table;
    cv95_kv == kv_cv(0.1, 0.95); the polynomial's two-decimal check and its distance, within 0.03, from A4's own seed-11 simulation
    unchanged).
  * D-V12-L2-15, L2-5: the table asks for 'equality with b4_core.spa_p and b8_addons.spa_fixed'. spa_fixed corrected p only, so on a
    family whose members are all worse its lower and upper p differ from the repaired function's. L2-5c-as-written records the equality
    in all three values with both functions (false); L2-5c is the reading beside it: equal in all three values with spa_p, and equal in
    p with spa_fixed. The library does not change.
L2-13 writes the primary fixed-b table to cache/fixedb_cv.json (it owns that cache); everything else goes to cache/dev/tests_l2
(development results) and cache/tmp/tests_l2."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, json, math, os, shutil, threading, time, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, lib_stats as LS

SEED = l2t.SEED
V = l2t.load_v011_module('lib_stats.py', 'v011_lib_stats_r2')      # V0.11's statistics, read-only, for the before values
V._FB_CACHE = os.path.join(l2t.TMPD, 'fixedb_cv_r2_v011.json')     # V0.11's fixedb_t never writes a research_V0.12 cache


def gen(item, k=0):
    """the generator of fixture k of item L2-<item>: SeedSequence(l2t.SEED, spawn_key=(2, item, k))"""
    return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=(2, item, k)))

def v011_const(fname, name):
    """a top-level literal constant of a V0.11 module, read from its source (the module is not imported or run)"""
    src = open(os.path.join(l2t.V011, fname), encoding='utf-8').read()
    for n in ast.parse(src).body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets): return ast.literal_eval(n.value)
    raise KeyError(f'{fname}::{name}')

class quiet:
    """V0.11's functions divide 0 by 0 on the defective branches; their warnings are expected there"""
    def __enter__(self):
        self.w = warnings.catch_warnings(); self.w.__enter__(); warnings.simplefilter('ignore'); self.e = np.errstate(all='ignore'); self.e.__enter__()
    def __exit__(self, *a): self.e.__exit__(*a); self.w.__exit__(*a); return False

V011_SEED0 = v011_const('lib.py', 'SEED0')


# ===================================================================================================================== L2-4 stepm
def t_l2_4(R):
    n = 600; X = gen(4, 0).standard_normal((n, 3)) * .01; X[:, 0] += .0015
    D = np.c_[X, np.zeros(n)]

    def a():
        with quiet():
            b0 = V._stepm(D, B=5000, seed=SEED); bw = V._stepm(X, B=5000, seed=SEED)
            a1 = LS._stepm(D, B=5000, seed=SEED); w1 = LS._stepm(X, B=5000, seed=SEED)
            a2 = LS._stepm(D, B=5000, seed=SEED, mean_block=10.); w2 = LS._stepm(X, B=5000, seed=SEED, mean_block=10.)
        before = float(b0['p_adj'][3]); run_max = float(np.max(b0['p_adj'][:3]))
        after_ok = a1['p_adj'][3] == 1. and bool(a1['constant'][3]) and bool(np.isnan(a1['t'][3])) and a2['p_adj'][3] == 1.
        same = bool(np.array_equal(a1['p_adj'][:3], w1['p_adj']) and np.array_equal(a1['t'][:3], w1['t']) and a1['block'] == w1['block'])
        same2 = bool(np.array_equal(a2['p_adj'][:3], w2['p_adj']) and np.array_equal(a2['t'][:3], w2['t']))
        v11 = bool(np.array_equal(w1['p_adj'], bw['p_adj']) and np.array_equal(w1['t'], bw['t']))
        ok = after_ok and same and same2 and before == run_max and before < 1.
        return ok, (f"the reading adopted (D-V12-L2-6), on a seed-table family: 600 days, 3 members (one planted, t {w1['t'][0]:.2f}) + one identically-0 "
                    f"member: before (V0.11) its adjusted p {before:.3f}, the running maximum of the others ({run_max:.3f}); after {a1['p_adj'][3]:.0f} "
                    f"(constant, t undefined). The others' adjusted p and t bit-identical to a run without it: automatic block {same}, block 10 {same2}; "
                    f"that run equals V0.11's {v11}. B6.2-Q S2 = 1 is L2-4b")

    def as_written():
        # D-V12-L2-6: the registered sentence is 'its p goes from 0.922 to 1'. carry.md 2.2 printed 0.922 for 'a synthetic family (600 days,
        # one member identically 0)' without recording the family. Replayed here on the one construction carry.md left (the family of its
        # L2-5 example: data seed 2026; V0.11's stepm, 5,000 draws, bootstrap seed 0: the design note's seeds, D-V12-L2-5) at the two shifts
        # whose before values lie on either side of 0.922
        base = np.random.default_rng(2026).standard_normal((n, 3)); vals = {}
        for c in (0., .005):
            E = np.c_[base - c, np.zeros(n)]
            with quiet(): vals[c] = (float(V._stepm(E, B=5000, seed=0)['p_adj'][3]), float(LS._stepm(E, B=5000, seed=0)['p_adj'][3]))
        holds = any(round(b_, 3) == .922 for b_, _ in vals.values())
        return holds, (f"the registered sentence 'its p goes from 0.922 to 1': the before value 0.922 is not reproduced. carry.md printed it for 'a synthetic "
                       f"family (600 days, one member identically 0)' and did not record the family; on its one recorded construction (data seed 2026, V0.11 "
                       f"stepm, 5,000 draws, bootstrap seed 0) the identically-0 member's before value is "
                       + ' and '.join(f'{b_:.3f} at shift {c}' for c, (b_, _) in vals.items())
                       + f"; the R2 check's 432 settings and the fix round's scan found 0.922 at none (D-V12-L2-6). The after value on the same families is 1: "
                       f"{all(a_ == 1. for _, a_ in vals.values())}. Adopted reading beside it: L2-4a (the mechanism on a seed-table family) and L2-4b")
    R.record('L2-4a-as-written', "L2-4 as the L2.1 table writes it: the identically-0 member's p goes from 0.922 to 1 (the before value 0.922)", as_written)
    R.run('L2-4a', "adopted reading (D-V12-L2-6): synthetic family with one identically-0 member: its p goes from the running maximum to 1, the others' p are bit-identical to a run without it", a)

    def a2():
        Y = gen(4, 1).standard_normal((n, 3)) * .01 + .002; E = np.c_[Y, np.zeros(n)]
        with quiet():
            vb = V._stepm(E, B=5000, seed=SEED); va = LS._stepm(E, B=5000, seed=SEED); vw = LS._stepm(Y, B=5000, seed=SEED)
        ok = va['p_adj'][3] == 1. and not va['reject'][3] and bool(np.array_equal(va['p_adj'][:3], vw['p_adj']))
        return ok, (f"three members far above their benchmarks (t {np.round(vw['t'], 1).tolist()}) and one identically-0 member: before (V0.11) the "
                    f"identically-0 member inherits p {vb['p_adj'][3]:.4f} and is rejected at 5%: {bool(vb['reject'][3])}; after p 1, rejected "
                    f"{bool(va['reject'][3])}; the others bit-identical to a run without it {bool(np.array_equal(va['p_adj'][:3], vw['p_adj']))}")
    R.run('L2-4a2', 'the same defect could reject a member identical to its benchmark (B6.2-Q S2 printed 0.0938): after the fix it cannot', a2)

    def a3():
        F = np.c_[X, np.full(n, .001)]                          # a constant nonzero differential: zero variance, not dust
        G = np.c_[X, .001 + gen(4, 2).uniform(-5e-11, 5e-11, n)]  # range 1e-10 (not flat), variance per observation about 8e-22 <= 1e-18
        alt = .001 + 2e-9 * (-1.) ** np.arange(n)                # sample variance 4e-18 > 1e-18; bootstrap variance per observation about 2e-19
        A_ = np.c_[X, alt]
        with quiet():
            fb = V._stepm(F, B=5000, seed=SEED); fa = LS._stepm(F, B=5000, seed=SEED); w1 = LS._stepm(X, B=5000, seed=SEED)
            ga = LS._stepm(G, B=5000, seed=SEED, mean_block=10.); w2 = LS._stepm(X, B=5000, seed=SEED, mean_block=10.)
            aa = LS._stepm(A_, B=5000, seed=SEED, mean_block=10.)
        neg = int(np.sum(w1['t'] < 0))
        okf = bool(fa['var_floor'][3]) and not fa['constant'][3] and fa['t'][3] == 0. and fa['p_adj'][3] == 1. and \
            bool(np.array_equal(fa['p_adj'][:3], w1['p_adj']) and np.array_equal(fa['t'][:3], w1['t']) and fa['block'] == w1['block'])
        okg = bool(ga['var_floor'][3]) and ga['p_adj'][3] == 1. and LS._zero_var(G[:, 3]) and not LS._flat(G[:, 3]) and \
            bool(np.array_equal(ga['p_adj'][:3], w2['p_adj']) and np.array_equal(ga['t'][:3], w2['t']))
        boot_only = not LS._zero_var(alt) and float(aa['se'][3] ** 2 * n) <= LS.VAR_MIN
        oka = boot_only and bool(aa['var_floor'][3]) and aa['p_adj'][3] == 1. and \
            bool(np.array_equal(aa['p_adj'][:3], w2['p_adj']) and np.array_equal(aa['t'][:3], w2['t']))
        return okf and okg and oka, (f"a member with the constant differential 0.001: before (V0.11) t {fb['t'][3]:.3g}, adjusted p {fb['p_adj'][3]:.4f}; after "
                                     f"t 0 flagged var_floor, p 1, out of the block choice and of every step-down maximum: the others (of which {neg} with "
                                     f"t < 0) bit-identical to a run without it {okf}; a near-constant member (range 1e-10 >= DUST, sample variance per "
                                     f"observation {np.var(G[:, 3]):.1e} <= 1e-18), screened before the bootstrap since the R2 fix round (block 10): p 1, "
                                     f"flagged, the others bit-identical {okg}; an anti-persistent member (sample variance {np.var(alt):.0e} > 1e-18, "
                                     f"bootstrap variance per observation {float(aa['se'][3] ** 2 * n):.1e}) found by the bootstrap only {boot_only}: p 1, "
                                     f"flagged, the others bit-identical {oka} (block 10; the automatic block is L2-4a4)")
    R.run('L2-4a3', "zero-variance members that are not dust (constant nonzero, near-constant, found by the bootstrap) leave every step-down maximum with p = 1", a3)

    def a4():
        # L2 fix round of R2 (verifier finding on L2-4): with the automatic block, a zero-variance member whose span differs from the
        # others' must not move the block (the first V0.12 version chose the block from every member not constant and not flat)
        g = gen(4, 3); Y = np.zeros((n, 3))
        for j in range(3):
            e = g.standard_normal(n)
            for s in range(1, n): Y[s, j] = .9 * Y[s - 1, j] + e[s]
        Y = Y * .003; Y[:250, :] = np.nan                           # three AR(0.9) members, each without its first 250 days
        added = (('near-constant (sample variance <= 1e-18)', .001 + g.uniform(-5e-11, 5e-11, n)), ('flat 0.001', np.full(n, .001)),
                 ('identically 0', np.zeros(n)), ('anti-persistent, found by the bootstrap', .001 + 2e-9 * (-1.) ** np.arange(n)))
        with quiet(): w = LS._stepm(Y, B=5000, seed=SEED)
        rows = []; ok = w['block'] > 10.
        for nm, col in added:
            D_ = np.c_[Y, col]
            with quiet(): a_ = LS._stepm(D_, B=5000, seed=SEED)
            old_in = not (LS.all_dust(col, nan_ok=True) or LS._flat(col))        # the first V0.12 version's block-choice members
            with quiet(): rmo = np.nanmean(D_ if old_in else Y, 1)
            b_first = LS.block_of(rmo[np.isfinite(rmo)], 10)
            same = bool(a_['block'] == w['block'] and np.array_equal(a_['p_adj'][:3], w['p_adj']) and np.array_equal(a_['t'][:3], w['t']))
            flag = bool(a_['constant'][3]) if nm == 'identically 0' else bool(a_['var_floor'][3])
            ok &= same and flag and a_['p_adj'][3] == 1.
            rows.append(f"{nm}: block {a_['block']:.2f} (the first V0.12 version's rule: {b_first:.2f}), p 1 {a_['p_adj'][3] == 1.}, flagged {flag}, "
                        f"the others' block, t and adjusted p bit-identical {same}")
        return ok, f"3 AR(0.9) members without their first 250 days, automatic block {w['block']:.2f} without the added member; " + '; '.join(rows)
    R.run('L2-4a4', "a zero-variance member on a different span does not move the automatic block: the others are bit-identical to a run without it", a4)

    def b():
        B6D = os.path.join(l2t.V011, 'out', 'B6')
        dser = l2t.v011_func('b6_short.py', 'dser'); Bb = v011_const('b6_short.py', 'B_BOOT'); sd = V011_SEED0 + 62   # b6_short.SEEDS['B6.2']
        J = json.load(open(os.path.join(B6D, 'B6_fix1.json')))['stepm']
        # S3 (owner-session decision D-V12-L2-1 items 3 and 4; L2 completion round of R2): the stored daily file also holds rows dated
        # in S3 (it runs to 2026-12-08). They are cut by lib's own guard before anything is computed; only the S1 and S2 columns are used
        raw = pd.read_csv(os.path.join(B6D, 'b6_daily_85usd.csv'), index_col=0, parse_dates=True); n_raw = len(raw)
        C = lib.s3_cut(raw, "B6's stored daily values"); del raw
        cut_ok = len(C) < n_raw and C.index.max() < lib.S3[0] and lib.s3_batch() is None
        det = [f"the stored daily file: {n_raw:,} rows loaded, {len(C):,} kept: its rows from 2025-12-09 are cut before anything is computed {cut_ok}"]; ok = bool(cut_ok)
        for w in ('S1', 'S2'):
            cols = {}
            for a_, A_ in (('s', 'B6.2-S'), ('q', 'B6.2-Q')):
                for cl in ('c1', 'c2'):
                    va = C[f'b62_{a_}|{cl}|{w}|85|value'].dropna(); vu = C[f'b62_u|{cl}|{w}|85|value'].dropna()
                    j = pd.concat([va.pct_change().dropna().rename('a'), vu.pct_change().dropna().rename('b')], axis=1).dropna()
                    cols[f'{A_}|{cl}'] = pd.Series(dser(j.a.values, j.b.values), index=j.index)
            Dw = pd.concat(cols, axis=1).sort_index(); mv = np.nanmean(Dw.values, 1); blk = LS.block_of(mv[np.isfinite(mv)], 10)
            st = J[w]['corrected']; names = list(Dw.columns)
            live = [c for c in names if not np.all(np.nan_to_num(Dw[c].values) == 0.)]
            with quiet():
                old_live = V._stepm(Dw[live], B=Bb, seed=sd, mean_block=blk)                        # b6_fix1.stepm_fix's own computation
                new = LS._stepm(Dw, B=Bb, seed=sd, mean_block=blk)
                old_dusted = V._stepm(pd.DataFrame(LS.dust(Dw[live].values), columns=live), B=Bb, seed=sd, mean_block=blk)
            rebuilt = all(old_live['p_adj'][i] == st[c]['p_adj'] and old_live['t'][i] == st[c]['t'] for i, c in enumerate(live))
            constq = [c for c in names if c.startswith('B6.2-Q')]
            q_one = all(new['p_adj'][names.index(c)] == 1. and bool(new['constant'][names.index(c)]) for c in constq) if w == 'S2' else None
            p_eq = all(new['p_adj'][names.index(c)] == st[c]['p_adj'] for c in names)
            li = [names.index(c) for c in live]
            t_dust_eq = bool(np.array_equal(new['t'][li], old_dusted['t']) and np.array_equal(new['p_adj'][li], old_dusted['p_adj']))
            dt = max(abs(float(new['t'][names.index(c)]) - st[c]['t']) for c in live)
            raw = Dw.values; nd = int(np.sum(np.isfinite(raw) & (np.abs(raw) < LS.DUST) & (raw != 0.)))
            const_names = sorted(c for c in names if bool(new['constant'][names.index(c)])) == sorted(J[w]['constant_members'])
            ok &= rebuilt and p_eq and t_dust_eq and dt <= 1e-8 and const_names and (q_one is not False)
            det.append(f"{w}: input rebuilt (V0.11 stepm on it gives the stored t and p exactly) {rebuilt}; constant members as stored {const_names}"
                       + (f"; B6.2-Q c1 and c2 give 1 (constant) {q_one}" if w == 'S2' else '') +
                       f"; every cell's adjusted p equals b6_fix1.stepm_fix's {p_eq}; t equal to V0.11's stepm on the dust-cleaned series {t_dust_eq} "
                       f"(max |t - stored t| {dt:.1e}: {nd} nonzero values below 1e-12 set to 0 by L2-11)")
        return ok, '; '.join(det)
    R.run('L2-4b', 'B6.2-Q S2 gives 1 and the other cells equal b6_fix1.stepm_fix (stored V0.11 artefact; booleans and maximum differences)', b)


# ===================================================================================================================== L2-5 spa
class _LSv011:
    """V0.11's lib_stats as b4_core and b8_addons called it (synthetic input; the trial key is not checked here)"""
    @staticmethod
    def spa(D, B=5000, seed=0, key=None, **k): return V._spa(D, B=B, seed=seed, **k)

def t_l2_5(R):
    n = 600
    spa_p = l2t.v011_func('b4_core.py', 'spa_p', dict(LS=_LSv011, B_BOOT=v011_const('b4_core.py', 'B_BOOT')))
    spa_fixed = l2t.v011_func('b8_addons.py', 'spa_fixed', dict(LS=_LSv011, NB=v011_const('b8_addons.py', 'NB')))
    W = gen(5, 0).standard_normal((n, 3)) * .01 - .002                       # every member worse than its benchmark
    Zp = gen(5, 1).standard_normal((n, 3)); Zp = (Zp - Zp.mean(0)) / Zp.std(0, ddof=1)   # standardized noise: the sample t-values are set exactly
    P = .01 * (Zp + np.array([2.0, -2.5, .5]) / np.sqrt(n))     # sample t 2.0, -2.5, 0.5: one member beats its benchmark (T > 0), p inside (0, 1)
    trip = lambda r: (r['p'], r['p_lower'], r['p_upper'])
    CARRY = np.random.default_rng(2026).standard_normal((n, 3))     # carry.md's L2-5 family (a replay with its own seeds; module docstring)

    def a():
        # L2 fix round of R2 (verifier finding on L2-5): the table's check run as written, on carry.md's own family: (0.0, 0.0, 0.881) before
        # (V0.11's spa, 5,000 draws, bootstrap seed 0), (1, 1, 1) after on the same draws. The triple does not depend on the shift c once every
        # member is clearly worse (p and p_lower are then 0; p_upper recentres every member at 0), so four shifts are run.
        rows = []; ok = True
        for c in (.2, .25, .5, 1.):
            D = CARRY - c
            with quiet(): vb = V._spa(D, B=5000, seed=0); va = LS._spa(D, B=5000, seed=0)
            before = tuple(round(v, 3) for v in trip(vb)); ok &= before == (0.0, 0.0, 0.881) and vb['T'] == 0. and trip(va) == (1., 1., 1.) and va['T'] == 0.
            rows.append(f"c {c}: before {before} (exact {trip(vb)}), after {trip(va)}")
        return ok, (f"carry.md's family default_rng(2026).standard_normal((600, 3)) - c (3 members, 600 days, every member below its benchmark, "
                    f"t about {np.round(np.sqrt(n) * (CARRY - .2).mean(0) / CARRY.std(0), 1).tolist()} at c 0.2): " + '; '.join(rows))
    R.run('L2-5a', 'synthetic all-worse family: (0.0, 0.0, 0.881) before, (1, 1, 1) after (carry.md\'s family, as the L2.1 table writes it)', a)

    def a2():
        with quiet(): vb = V._spa(W, B=5000, seed=SEED); va = LS._spa(W, B=5000, seed=SEED)
        ok = trip(va) == (1., 1., 1.) and va['T'] == 0. and vb['p'] == 0. and vb['p_lower'] == 0.
        return ok, (f"3 members, 600 days, every one below its benchmark (t {np.round(np.sqrt(n) * W.mean(0) / W.std(0), 1).tolist()}): before (V0.11) "
                    f"(p, p_lower, p_upper) = ({vb['p']:.1f}, {vb['p_lower']:.1f}, {vb['p_upper']:.3f}), T {vb['T']}; after {trip(va)}, T 0 (p_upper "
                    f"before is the bootstrap share of draws with a positive recentred maximum)")
    R.run('L2-5a2', 'the same on a seed-table family: (0.0, 0.0, x) before, (1, 1, 1) after', a2)

    def b():
        with quiet(): pb = V._spa(P, B=5000, seed=SEED); pa = LS._spa(P, B=5000, seed=SEED)
        ok = trip(pa) == trip(pb) and pa['T'] == pb['T'] and pa['T'] > 0 and 0. < pa['p_upper'] < 1.
        return ok, f"planted family, T {pa['T']:.3f} > 0: (p, p_lower, p_upper) after {trip(pa)} = before {trip(pb)}: {trip(pa) == trip(pb)} (ties have probability 0 when T > 0)"
    R.run('L2-5b', 'unchanged when T > 0', b)

    eqs = {}
    def equalities():
        if not eqs:
            for nm, D, sd in (("carry.md's all-worse (c 0.2, bootstrap seed 0)", CARRY - .2, 0), ('all-worse', W, SEED), ('planted', P, SEED)):
                with quiet(): new = LS._spa(D, B=5000, seed=sd); b4 = spa_p(D, 'synthetic', sd); b8 = spa_fixed(D, sd, 'synthetic')
                eqs[nm] = (trip(b4) == trip(new), trip(b8) == trip(new), b8['p'] == new['p'], tuple(k for k in ('p', 'p_lower', 'p_upper') if b8[k] != new[k]), new['T'] > 0)
        return eqs
    def c_as_written():
        q = equalities(); holds = all(e4 and e8 for e4, e8, _, _, _ in q.values())
        return holds, ('(p, p_lower, p_upper) equal to the repaired spa: ' + '; '.join(f"{nm}: b4_core.spa_p {e4}, b8_addons.spa_fixed {e8}" + ('' if e8 else f' (differs in {list(df)})') for nm, (e4, e8, _, df, _) in q.items())
                       + ". spa_fixed corrected p only and left p_lower and p_upper at V0.11's values when no member beats its benchmark. The acceptance record lists L2-5 among the "
                         "checks that do not hold as written; the adopted reading beside it is L2-5c (D-V12-L2-15)")
    R.record('L2-5c-as-written', 'the equality with b4_core.spa_p and b8_addons.spa_fixed as the L2.1 table writes it: in p, p_lower and p_upper with both', c_as_written)
    def c():
        q = equalities(); ok = all(e4 and e8p for e4, _, e8p, _, _ in q.values()) and all(e8 for _, e8, _, _, pos in q.values() if pos) and any(pos for *_, pos in q.values())
        return ok, '; '.join(f"{nm}: b4_core.spa_p equal in (p, p_lower, p_upper) {e4}; b8_addons.spa_fixed equal in p {e8p}" for nm, (e4, _, e8p, _, _) in q.items()) + '; with T > 0 spa_fixed is equal in all three'
    R.run('L2-5c', 'adopted reading (D-V12-L2-15): equal in all three values with b4_core.spa_p, and equal in p with b8_addons.spa_fixed, on synthetic input', c)

    def d():
        Kc = np.c_[np.zeros(n), W]                                              # a member identical to its benchmark + worse members: T = 0
        Ke = np.c_[np.full(n, np.nan), P]                                       # a member with no finite day + a planted family
        with quiet():
            kb = V._spa(Kc, B=5000, seed=SEED); ka = LS._spa(Kc, B=5000, seed=SEED)
            eb = V._spa(Ke, B=5000, seed=SEED); ea = LS._spa(Ke, B=5000, seed=SEED); pa = LS._spa(P, B=5000, seed=SEED)
        ok = trip(ka) == (1., 1., 1.) and trip(ea) == trip(pa) and ea['T'] == pa['T']
        return ok, (f"identically-0 member + worse members: before {tuple(round(v, 3) for v in trip(kb))} (T {kb['T']}), after {trip(ka)}; a member without "
                    f"any finite day beside the planted family: before T {eb['T']}, p {eb['p']}; after T and p equal to the family without it {trip(ea) == trip(pa)}")
    R.run('L2-5d', 'T <= 0 through a constant member gives p = 1; an empty member cannot force p = 0 (it contributes 0 to T and T*)', d)

    def e():
        # L2 fix round of R2 (verifier finding on L2-5; in V0.11's spa too): a live member with few finite days has no drawn day in some
        # bootstrap draws; its NaN bootstrap mean made that draw's T* NaN, which counted as T* < T and understated p
        g = gen(5, 2); P3 = g.standard_normal((n, 3)) * .01; P3[:, 0] += .0009                 # a planted family (member 0 above its benchmark)
        sp = np.full(n, np.nan); sp[100:120] = g.standard_normal(20) * .01 - .01               # a live member with 20 finite days, clearly worse
        Dsp = np.c_[P3, sp]
        with quiet():
            a_ = LS._spa(Dsp, B=5000, seed=SEED); a10 = LS._spa(Dsp, B=5000, seed=SEED, mean_block=10.); w10 = LS._spa(P3, B=5000, seed=SEED, mean_block=10.)
            # an independent transcription of Hansen's p = P*(T* >= T) on the same draws, a member without a drawn day left out of the draw's
            # maximum (nanmax), beside the same with np.max (the first V0.12 version's computation)
            Dd = LS.dust(Dsp); nn = np.sum(np.isfinite(Dd), 0); mm = np.nanmean(Dd, 0)
            Mb = LS._joint_means(Dd, LS.sb_indices(n, 5000, a_['block'], seed=SEED)); om = np.sqrt(nn) * np.nanstd(Mb, 0, ddof=1)
            tk = np.sqrt(nn) * mm / om; T_ = float(np.max(tk)); thr = -np.sqrt(2 * np.log(np.log(np.maximum(nn, 3))))
            ref = {}; first = {}
            for nm_, gg in (('p', np.where(tk <= thr, mm, 0.)), ('p_lower', np.minimum(mm, 0.)), ('p_upper', np.zeros(4))):
                Z = np.sqrt(nn) * (Mb - mm + gg) / om
                ref[nm_] = float(np.mean(np.maximum(np.nanmax(Z, 1), 0.) >= T_)); first[nm_] = float(np.mean(np.maximum(np.max(Z, 1), 0.) >= T_))
        nan_draws = int(np.sum(~np.isfinite(Mb[:, 3])))
        same_ref = all(a_[k] == ref[k] for k in ref) and a_['T'] == T_
        mono = all(a10[k] >= w10[k] for k in ('p', 'p_lower', 'p_upper')) and a10['T'] == w10['T']
        ok = nan_draws > 0 and same_ref and mono and any(ref[k] > first[k] for k in ref)
        return ok, (f"a planted 3-member family (T {a_['T']:.3f}) plus a live member with 20 finite days of 600 (t {tk[3]:.1f}): it has no drawn day in "
                    f"{nan_draws} of 5,000 draws; (p, p_lower, p_upper) after {trip(a_)} = the transcription of P*(T* >= T) with that member out of those "
                    f"draws' maximum {same_ref} (with np.max, the first V0.12 version: {tuple(first.values())}); block 10, the same draws with and without "
                    f"the member (T equal): p with {trip(a10)} >= p without {trip(w10)} in all three {mono} (adding a member whose t is below T cannot lower p)")
    R.run('L2-5e', "a member without a drawn day in a bootstrap draw is left out of that draw's T*, so p = P*(T* >= T) over every draw", e)


# ===================================================================================================================== L2-6 DDM
def ddm_alarms(cls, stream):
    d = cls(); return [i for i, x in enumerate(stream) if d.update(x)]

def t_l2_6(R):
    river = l2t.v011_func('b_D6.py', 'ddm_river_ref', dict(math=math))       # D6's transcription of river's DDM.update

    def a():
        rng = np.random.default_rng(V011_SEED0 + 600 + 1)       # b_D6.validate: default_rng(SEEDS['D6.0'] + 1), SEEDS['D6.0'] = SEED0 + 600
        rng.standard_normal((600, 7)); rng.standard_normal((480, 6)); rng.standard_normal((4, 400)); rng.standard_normal((4, 400))
        streams = []
        for i in range(6):
            rng.standard_normal(3000)                                       # that loop's ADWIN / Page-Hinkley stream
            s = (rng.random(3000) < (.16 if i < 3 else .1)).astype(float); s[2000:] = (rng.random(1000) < .3); streams.append(s)
        val = json.load(open(os.path.join(l2t.V011, 'out', 'D6', 'D6.json')))['log']['validation']
        riv = [river(s) for s in streams]; old = [len(ddm_alarms(V.DDM, s)) for s in streams]; new = [ddm_alarms(LS.DDM, s) for s in streams]
        replay = [len(r) for r in riv] == [p[0] for p in val['ddm_river_vs_numba']] and old == val['ddm_lib_counts']
        counts = [len(x) for x in new]; same_idx = all(new[i] == riv[i] for i in range(6))
        ok = replay and counts == [1, 3, 0, 1, 1, 3] and same_idx
        return ok, (f"D6's six validation streams replayed from D6's generator (their river and V0.11 counts equal D6.json's stored "
                    f"{[p[0] for p in val['ddm_river_vs_numba']]} and {val['ddm_lib_counts']}: {replay}); alarms per stream: before (V0.11) {old}, "
                    f"after {counts}; the alarm positions equal river's on every stream {same_idx}")
    R.run('L2-6a', "D6's six validation streams give [1, 3, 0, 1, 1, 3]", a)

    def b():
        s = np.r_[np.zeros(29), np.ones(30)]            # V0.11's first check at n = 30 records p_min = 1/30; river's first check is at n = 31
        old = ddm_alarms(V.DDM, s); new = ddm_alarms(LS.DDM, s); rv = river(s)
        ok = new == rv and bool(old) and old[0] not in new and new[0] > old[0]
        return ok, (f"29 zeros then ones (warm start 30): before (V0.11) the first alarm at n = {old[0] + 1}, from the state it recorded at its first "
                    f"check n = 30; after at n = {new[0] + 1}, the same as river ({rv[0] + 1}); no alarm at n = {old[0] + 1} {old[0] not in new}")
    R.run('L2-6b', 'no check while n <= warm start: a stream on which the n = 30 check made V0.11 alarm early', b)


# ===================================================================================================================== L2-8 corp
class _LibShim:
    class _Reg:
        def require(self, key): return True
    @staticmethod
    def register(): return _LibShim._Reg()

def t_l2_8(R):
    g = gen(8, 0); n = 3000
    p = g.choice(np.array([.2, .5, .8]), n)
    y = (g.random(n) < np.where(p == .2, .40, np.where(p == .5, .30, .75))).astype(float)   # 0.2 and 0.5 out of order: PAV pools them
    corp_pooled = l2t.v011_func('b7_forecasts.py', 'corp_pooled', dict(lib=_LibShim))

    def a():
        r = LS.pav_pooled(p, y); oo = np.argsort(p, kind='mergesort'); r0 = np.empty(n); r0[oo] = V.pav(y[oo])   # r0: V0.11's corp recalibration
        tied = {v: int(len(np.unique(r0[p == v]))) for v in (.2, .5, .8)}
        func = all(np.ptp(r[p == v]) == 0. for v in (.2, .5, .8)); mono = bool(np.all(np.diff(np.array([r[p == v][0] for v in (.2, .5, .8)])) >= 0))
        return func and mono and max(tied.values()) > 1, (f"three-valued forecasts (0.2, 0.5, 0.8), 3,000 cases: distinct recalibrated values within each tie "
                                                          f"group before (V0.11) {tied}, after one each {func} (values {[round(float(r[p == v][0]), 4) for v in (.2, .5, .8)]}, "
                                                          f"non-decreasing {mono}; the 0.2 and 0.5 groups pooled)")
    R.run('L2-8a', 'equal forecasts get equal values', a)

    def b():
        cp = corp_pooled(p, y, B=500, seed=SEED); c2 = LS._corp(p, y, B=500, seed=SEED); c0 = V._corp(p, y, B=500, seed=SEED)
        ks = ('mcb', 'dsc', 'unc', 'mcb_band_hi'); md = max(abs(cp[k] - c2[k]) for k in ks)
        ok = md <= 1e-12 and cp['mcb_inside'] == c2['mcb_inside']
        return ok, (f"on the same forecasts: max |difference| to corp_pooled over (MCB, DSC, UNC, band end) {md:.1e}, mcb_inside equal "
                    f"{cp['mcb_inside'] == c2['mcb_inside']}; before (V0.11) MCB {c0['mcb']:.5f} and DSC {c0['dsc']:.5f}, after {c2['mcb']:.5f} and {c2['dsc']:.5f}")
    R.run('L2-8b', 'equality with corp_pooled on synthetic three-valued forecasts', b)

    def c():
        q = g.random(n); yq = (g.random(n) < q).astype(float)                    # untied forecasts: pooling changes nothing
        a1 = LS._corp(q, yq, B=200, seed=SEED); a0 = V._corp(q, yq, B=200, seed=SEED)
        md = max(abs(a1[k] - a0[k]) for k in ('mcb', 'dsc', 'unc', 'mcb_band_hi'))
        props = all(LS._corp(p, y, score=s, B=50, seed=SEED)[k] >= -1e-15 for s in ('brier', 'log') for k in ('mcb', 'dsc'))
        return md <= 1e-12 and props, f"untied forecasts: V0.12 equals V0.11 (max |difference| {md:.1e}); with ties, MCB >= 0 and DSC >= 0 under the Brier and the log score {props}"
    R.run('L2-8c', 'no change without ties; the decomposition keeps MCB and DSC non-negative under both scores', c)

    def d():
        # last fix round (finding A-8 of the re-check): the walk-forward recalibration had the defect that corp lost
        from sklearn.isotonic import IsotonicRegression
        h = gen(8, 1); m = 1500; days = pd.date_range('2018-01-01', periods=m, freq='D', tz='UTC'); H = 1; refits = days[[1000]]; te = np.arange(m) >= 1000
        pt = h.choice(np.array([.2, .5, .8]), m); yt = (h.random(m) < pt).astype(float)                    # perfectly calibrated forecasts of three values
        r1 = LS._wf_isotonic(days, pt, yt, H, refits); r0 = V._wf_isotonic(days, pt, yt, H, refits)
        k = np.asarray(lib.closed_pairs(days[1000], days, H)); want = dict(zip((.2, .5, .8), IsotonicRegression().fit(pt[k], yt[k]).predict([.2, .5, .8])))      # sklearn pools ties; the same closed pairs
        val = lambda r: [float(r[te & (pt == v)][0]) for v in (.2, .5, .8)]; one = all(np.ptp(r1[te & (pt == v)]) == 0. for v in (.2, .5, .8)) and bool(np.all(np.isnan(r1[~te])))
        md = max(abs(a_ - want[v]) for a_, v in zip(val(r1), (.2, .5, .8))); df = [b_ - a_ for a_, b_ in zip(val(r1), val(r0))]; up = min(df) > 0. and max(df) > .1      # V0.11 pushes every tie upward
        # tie groups of unequal size whose outcome rates are out of order: the pooled value is the mean over the days, not over the groups (each distinct forecast weighs its count)
        pw = h.choice(np.array([.2, .4, .6]), m, p=[.3, .6, .1]); yw = (h.random(m) < np.select([pw == .2, pw == .4], [.1, .6], .3)).astype(float); rw = LS._wf_isotonic(days, pw, yw, H, refits)
        ww = IsotonicRegression().fit(pw[k], yw[k]).predict([.2, .4, .6]); gw = [float(rw[te & (pw == v)][0]) for v in (.2, .4, .6)]; mdw = max(abs(a_ - b_) for a_, b_ in zip(gw, ww))
        plain = .5 * (yw[k][pw[k] == .4].mean() + yw[k][pw[k] == .6].mean()); weigh = mdw <= 1e-12 and gw[1] == gw[2] and abs(gw[1] - plain) > .05
        q = h.random(m); yq = (h.random(m) < q).astype(float); same = np.array_equal(LS._wf_isotonic(days, q, yq, H, days[400::200]), V._wf_isotonic(days, q, yq, H, days[400::200]), equal_nan=True)
        return one and md <= 1e-12 and up and weigh and same, (
            f"perfectly calibrated forecasts 0.2, 0.5 and 0.8 ({m:,} days, one refit after 1,000, {int(k.sum())} closed pairs): recalibrated before (V0.11) {[round(v, 3) for v in val(r0)]}, after "
            f"{[round(v, 3) for v in val(r1)]}, one value per forecast {one}; max |difference| to sklearn's isotonic fit of the same pairs {md:.1e}; two "
            f"tie groups of unequal size with outcome rates out of order: pooled by their counts, {gw[1]:.4f} (sklearn's value to {mdw:.1e}; the plain mean of the two rates would be {plain:.4f}) {weigh}; without ties equal to V0.11 bit for bit {same}")
    R.run('L2-8d', 'the walk-forward isotonic recalibration pools tied forecasts too; no change without ties', d)


# ===================================================================================================================== L2-9 logistic_fit
def obj_direct(X, y, b, l2=1e-8):
    z = X @ np.asarray(b, float); return float(np.sum(y * z - np.logaddexp(0., z)) - .5 * l2 * float(np.dot(b, b)))

def scaled_grad(X, y, b, l2=1e-8):
    """max_j |g_j| / sqrt(H_jj) of the penalized log-likelihood at b (raw coordinates, unit weights; about the distance to the optimum in
    standard errors along each coefficient), recomputed directly"""
    b = np.asarray(b, float); z = X @ b; p = 1 / (1 + np.exp(-z)); g = X.T @ (y - p) - l2 * b
    H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.eye(len(b)); return float(np.max(np.abs(g) / np.sqrt(np.diag(H))))

def v012_first_logit(X, y, iters=100, l2=1e-8):
    """the first V0.12 version's iteration, transcribed from lib_stats before the R2 fix round (the minimum-norm step on the unscaled
    information matrix, rcond 1e-10; converged when an accepted step is below 1e-10, with no gradient check), for L2-9d's before values"""
    k = X.shape[1]; w = np.ones(len(y)); b = np.zeros(k); conv = False
    for _ in range(iters):
        z = 1 / (1 + np.exp(-X @ b)); g = X.T @ (w * (y - z)) - l2 * b; H = (X * (w * z * (1 - z))[:, None]).T @ X + l2 * np.eye(k)
        st = np.linalg.lstsq(H, g, rcond=1e-10)[0]; t = 1.; moved = False
        while t >= 1e-10:
            bn = b + t * st; dg = LS._logit_gain(X, y, w, b, bn, l2)
            if np.isfinite(dg) and dg >= 0. and np.all(np.isfinite(bn)): moved = True; break
            t /= 2.
        if not moved: conv = bool(np.max(np.abs(g)) <= 1e-8 * max(1., float(np.sum(w)))); break
        b = bn
        if np.max(np.abs(t * st)) < 1e-10: conv = True; break
    return b, conv

def standardized_fit(X, y):
    """V0.12's fit on the design with every non-constant column standardized, mapped back to X's coefficients (column 0 the intercept): a
    reference fit by a different route (the ridge l2 then acts on standardized coefficients, a difference far below 1e-8 here)"""
    sd = X.std(0); mu = X.mean(0); nc = sd > 0; Xs = X.copy(); Xs[:, nc] = (X[:, nc] - mu[nc]) / sd[nc]
    bs, _ = LS.logistic_fit(Xs, y); b = bs.copy(); b[nc] = bs[nc] / sd[nc]; b[0] = bs[0] - float(np.sum(bs[nc] * mu[nc] / sd[nc])); return b

def v011_logit_iterations(X, y, iters=100, l2=1e-8):
    """the number of iterations V0.11's logistic_fit loop runs (a transcription of research_V0.11/lib_stats.py; 100 = never converged)"""
    b = np.zeros(X.shape[1])
    for it in range(1, iters + 1):
        z = 1 / (1 + np.exp(-X @ b)); g = X.T @ (y - z) - l2 * b; H = (X * (z * (1 - z))[:, None]).T @ X + l2 * np.eye(len(b))
        st = np.linalg.solve(H, g); b = b + st
        if np.abs(st).max() < 1e-10: return it
    return iters

def t_l2_9(R):
    g = gen(9, 0); n = 3000
    x = g.standard_normal(n); u = g.standard_normal(n); avail = (np.arange(n) >= 1800).astype(float)
    y = (g.random(n) < 1 / (1 + np.exp(-(-.4 + .8 * x)))).astype(float); ysep = y.copy(); ysep[avail == 1] = 1.
    # (name, design, outcome, the reduced design without the redundant column or None, for each reduced coefficient the full coefficients
    # whose sum it identifies); under separation the ridge decides the optimum, so the two parameterizations are not compared there
    designs = (('duplicate column', np.c_[np.ones(n), x, x], y, np.c_[np.ones(n), x], ((0,), (1, 2))),
               ('near-duplicate (1e-9)', np.c_[np.ones(n), x, x + 1e-9 * u], y, np.c_[np.ones(n), x], ((0,), (1, 2))),
               ('near-duplicate (1e-6)', np.c_[np.ones(n), x, x + 1e-6 * u], y, np.c_[np.ones(n), x], ((0,), (1, 2))),
               ('flag column twice, outcome 1 on every flagged row (separated)', np.c_[np.ones(n), x, avail, avail], ysep, None, None))

    def a():
        out = []; ok = True
        for nm, X, yy, Xr, idmap in designs:
            with quiet():
                it_old = v011_logit_iterations(X, yy); bo, _ = V.logistic_fit(X, yy)
            b, C, inf = LS.logistic_fit(X, yy, info=True)
            path = inf['loglik_path']; mono = all(c >= a_ for a_, c in zip(path, path[1:]))
            dpath = [obj_direct(X, yy, v) for v in inf['iterates']]; dmono = all(c >= a_ - 1e-12 * abs(a_) for a_, c in zip(dpath, dpath[1:]))
            fin = bool(np.all(np.isfinite(b)) and np.all(np.isfinite(C)))
            if Xr is not None:
                br, _ = LS.logistic_fit(Xr, yy); ident = max(abs(br[i] - sum(b[j] for j in js)) for i, js in enumerate(idmap))
                itxt = f", identified coefficients equal the reduced design's fit within {ident:.1e}"
            else: ident = 0.; itxt = ''
            ok &= inf['converged'] and fin and mono and dmono and ident <= 1e-6
            out.append(f"{nm}: before (V0.11) {it_old} iterations{' (never converged)' if it_old == 100 else ''}, max |b| {np.max(np.abs(bo)):.3g}; after converged "
                       f"{inf['converged']} in {inf['iterations']}, max |b| {np.max(np.abs(b)):.3g}, finite {fin}, likelihood non-decreasing {mono} (recomputed "
                       f"directly {dmono}), numerical rank {inf.get('rank')} of {X.shape[1]}{itxt}")
        return ok, '; '.join(out)
    R.run('L2-9a', 'a collinear design converges with finite coefficients and non-decreasing likelihood', a)

    def b():
        h = gen(9, 1); m = 2000; x1 = h.standard_normal(m); x2 = h.standard_normal(m); X = np.c_[np.ones(m), x1, x2]
        yy = (h.random(m) < 1 / (1 + np.exp(-(-.3 + .8 * x1 - .5 * x2)))).astype(float); w = h.uniform(.5, 1.5, m)
        res = []
        for ww in (None, w):
            bn, Cn = LS.logistic_fit(X, yy, w=ww); bo, Co = V.logistic_fit(X, yy, w=ww)
            res.append((float(np.max(np.abs(bn - bo))), float(np.max(np.abs(Cn - Co) / np.abs(Co)))))
        pr = 1 / (1 + np.exp(-(-.3 + .8 * x1 - .5 * x2 + .3 * h.standard_normal(m)))); cn = LS._calib_slope(pr, yy); co = V._calib_slope(pr, yy)
        dc = max(abs(cn[k] - co[k]) for k in ('slope', 'intercept', 'se_slope'))
        ok = all(db <= 1e-8 and dC <= 1e-8 for db, dC in res) and dc <= 1e-8
        return ok, (f"2,000 cases, 3 coefficients: max |b - b_V0.11| {res[0][0]:.1e} (weighted {res[1][0]:.1e}); covariance max relative difference "
                    f"{res[0][1]:.1e} (weighted {res[1][1]:.1e}); calib_slope's slope, intercept and SE within {dc:.1e}")
    R.run('L2-9b', 'within 1e-8 of the old fit on a well-conditioned design', b)

    def c():
        h = gen(9, 2); m = 1500; X = np.c_[np.ones(m), h.standard_normal(m)]; yy = (h.random(m) < .4).astype(float)
        b0, _ = LS.logistic_fit(X, yy); bw, _, iw = LS.logistic_fit(X, yy, b0=np.array([50., -50.]), info=True)
        bn, _, inn = LS.logistic_fit(X, yy, b0=np.array([np.nan, 0.]), info=True); bg, _, ig = LS.logistic_fit(X, yy, b0=b0, info=True)
        ok = iw['cold_start'] and inn['cold_start'] and not ig['cold_start'] and np.array_equal(bw, b0) and np.array_equal(bn, b0) and \
            float(np.max(np.abs(bg - b0))) <= 1e-10 and ig['iterations'] <= 2
        return ok, (f"a worse warm start (50, -50) and a non-finite one fall back to b = 0 (cold start {iw['cold_start']}, {inn['cold_start']}) and give the "
                    f"zero-start fit bit for bit; a warm start at the fit is kept ({not ig['cold_start']}) and stops after {ig['iterations']} iteration(s)")
    R.run('L2-9c', 'cold-start fallback', c)

    def d():
        # L2 fix round of R2 (verifier finding on L2-9): identified designs in large or small units, or dominated by an offset. V0.11's plain
        # Newton fits them correctly; the first V0.12 version dropped the intercept or the slope direction (rcond relative to the unscaled
        # information) and returned a wrong fit marked converged
        h = gen(9, 3); m = 3000; x = h.standard_normal(m); u = h.standard_normal(m); yy = (h.random(m) < 1 / (1 + np.exp(-(-1. + .8 * x)))).astype(float)
        one = np.ones(m)
        cases = (('price level 6e4 +- 2e4', np.c_[one, 6e4 + 2e4 * x], True), ('price level 2e4 +- 5e3', np.c_[one, 2e4 + 5e3 * x], True),
                 ('second of day 43200 +- 25000', np.c_[one, 43200 + 25000 * x], True), ('USD volume 5e8 +- 2e8', np.c_[one, 5e8 + 2e8 * x], True),
                 ('x times 1e6', np.c_[one, 1e6 * x], True), ('x times 1e-6', np.c_[one, 1e-6 * x], False),
                 ('epoch seconds over a day 1.7e9 +- 2.5e4', np.c_[one, 1.7e9 + 2.5e4 * x], False), ('a rate 1 +- 1e-5', np.c_[one, 1. + 1e-5 * x], False),
                 ('price level and USD volume', np.c_[one, 6e4 + 2e4 * x, 5e8 + 2e8 * u], True))
        rows = []; ok = True; wrong_before = 0
        for nm, X, std_ok in cases:
            with quiet(): bo, _ = V.logistic_fit(X, yy); bf, cf = v012_first_logit(X, yy)
            b, C, inf = LS.logistic_fit(X, yy, info=True)
            rel = float(np.max(np.abs(b - bo) / np.abs(bo))); relf = float(np.max(np.abs(bf - bo) / np.abs(bo)))
            dobj = obj_direct(X, yy, b) - obj_direct(X, yy, bo); sg = scaled_grad(X, yy, b); sgf = scaled_grad(X, yy, bf)
            rs = float(np.max(np.abs(b - standardized_fit(X, yy)) / np.abs(b))) if std_ok else np.nan
            good = inf['converged'] and inf.get('rank', X.shape[1]) == X.shape[1] and rel <= 1e-8 and dobj >= -1e-9 * abs(obj_direct(X, yy, bo)) and \
                sg <= 1e-6 and (rs <= 1e-8 if std_ok else True) and np.all(np.isfinite(C))
            ok &= good; wrong_before += int(cf and relf > 1e-3)
            rows.append(f"{nm}: before (the first V0.12 version) converged {cf}, max relative |b - b_V0.11| {relf:.1e}, max scaled gradient {sgf:.1e}; after "
                        f"converged {inf['converged']} (rank {inf.get('rank')}), {rel:.1e} and {sg:.1e}" + (f", standardized-route fit within {rs:.1e}" if std_ok else
                        " (the ridge l2 = 1e-8 acts on the raw coefficients here, so V0.11, which maximizes the same objective, is the reference)"))
        ok &= wrong_before == len(cases)
        return ok, f"3,000 cases, y ~ Bernoulli(expit(-1 + 0.8 x)); {wrong_before} of {len(cases)} designs wrong but marked converged before: " + '; '.join(rows)
    R.run('L2-9d', "badly scaled or offset-dominated identified designs with an intercept give V0.11's (correct) fit and converge at it", d)

    def e():
        # L2 fix round of R2 (L2-9): convergence is the Newton decrement, and an unconverged fit is never silent
        h = gen(9, 4); m = 2000; x = h.standard_normal(m); yy = (h.random(m) < 1 / (1 + np.exp(-(-.5 + x)))).astype(float); X = np.c_[np.ones(m), 6e4 + 2e4 * x]
        b2, _, i2 = LS.logistic_fit(X, yy, iters=2, info=True)
        with warnings.catch_warnings(record=True) as W:
            warnings.simplefilter('always'); LS.logistic_fit(X, yy, iters=2); bq, _ = LS.logistic_fit(X, yy)
        warned = [str(w_.message) for w_ in W if issubclass(w_.category, RuntimeWarning) and 'logistic_fit did not converge' in str(w_.message)]
        bf, _, inf = LS.logistic_fit(X, yy, info=True)
        dec = lambda r: (r.get('decrement', np.nan), r.get('tol', np.nan))
        ok = (not i2['converged']) and dec(i2)[0] > dec(i2)[1] and len(warned) == 1 and inf['converged'] and dec(inf)[0] <= dec(inf)[1] and \
            scaled_grad(X, yy, bf) <= 1e-6 and scaled_grad(X, yy, b2) > 1e-3
        return ok, (f"2 iterations on a price-level design: converged {i2['converged']} (decrement {dec(i2)[0]:.2g} > tol {dec(i2)[1]:.1e}, max scaled gradient "
                    f"{scaled_grad(X, yy, b2):.2g}); without info one RuntimeWarning for the unconverged call and none for the converged one "
                    f"{len(warned) == 1} ({len(warned)} warned); the full fit: converged {inf['converged']} in {inf['iterations']} (decrement {dec(inf)[0]:.1e}, "
                    f"max scaled gradient {scaled_grad(X, yy, bf):.1e})")
    R.run('L2-9e', 'convergence is decided by the Newton decrement; an unconverged fit is flagged with info and warned without', e)

    def f():
        # last fix round (finding A-2 of the re-check): two kinds of identified design still lost a real effect with converged=True: a full
        # set of dummies without a constant column beside a regressor dominated by its offset, and two columns that differ by less than
        # about 2e-5 of their spread. The reference is V0.11's plain Newton on the same penalized log-likelihood. `old` is the version
        # before this round: no centring through a set of dummies, and nothing said about the directions left out.
        h = gen(9, 5); m = 3000; x = h.standard_normal(m); u = h.standard_normal(m); one = np.ones(m); odd = (np.arange(m) % 2).astype(float); D2 = np.c_[odd, 1. - odd]; wk = np.eye(7)[np.arange(m) % 7]
        yx = (h.random(m) < 1 / (1 + np.exp(-(-1. + .8 * x)))).astype(float); yu = (h.random(m) < 1 / (1 + np.exp(-(-.5 + .8 * u)))).astype(float)
        def fit(X, yy):
            with warnings.catch_warnings(record=True) as W:
                warnings.simplefilter('always'); b, _, inf = LS.logistic_fit(X, yy, info=True); LS.logistic_fit(X, yy)
            return b, inf, sum(issubclass(w_.category, RuntimeWarning) and 'logistic_fit did not converge' in str(w_.message) for w_ in W)
        def old(X, yy):
            keep = {k: getattr(LS, k) for k in ('_constant_combination', 'LOGIT_DROP_GAIN') if hasattr(LS, k)}
            try:
                if keep: LS._constant_combination = lambda X_: None; LS.LOGIT_DROP_GAIN = np.inf
                return fit(X, yy)
            finally:
                for k, v in keep.items(): setattr(LS, k, v)
        def ref(X, yy):
            with quiet():
                try: b = V.logistic_fit(X, yy)[0]
                except np.linalg.LinAlgError: return None
            return obj_direct(X, yy, b) if np.all(np.isfinite(b)) else None
        rows = []; ok = True
        for nm, X, yy in (('2 dummies + epoch seconds over a day 1.7e9 +- 2.5e4', np.c_[D2, 1.7e9 + 2.5e4 * x], yx), ('2 dummies + a rate 1 +- 1e-5', np.c_[D2, 1. + 1e-5 * x], yx),
                          ('7 weekday dummies + a price 6e4 +- 0.5', np.c_[wk, 6e4 + .5 * x], yx), ('intercept, price 6e4 +- 2e4, a second price 0.1 USD apart', np.c_[one, 6e4 + 2e4 * x, 6e4 + 2e4 * x + .1 * u], yu),
                          ('intercept, x, x + 1e-6 u, the outcome on u', np.c_[one, x, x + 1e-6 * u], yu)):
            r0 = ref(X, yy); b, inf, nw = fit(X, yy); bo, io, no = old(X, yy); lost = r0 - obj_direct(X, yy, bo); now = r0 - obj_direct(X, yy, b)
            ok &= now <= 1e-6 and inf['converged'] and nw == 0 and inf.get('gain_dropped', np.inf) <= .05 and lost > 1. and io['converged'] and no == 0
            rows.append(f"{nm}: log-likelihood below V0.11's before {lost:.1f} (converged {io['converged']}, warnings {no}), after {max(now, 0.):.1e} (converged {inf['converged']}, rank {inf['rank']} of {X.shape[1]})")
        # a direction below rounding that carries information: no fit can use it, so the fit is flagged (V0.11's Newton is singular there)
        X = np.c_[one, 6e4 + 2e4 * x, 6e4 + 2e4 * x + 1e-3 * u]; b, inf, nw = fit(X, yu); bo, io, no = old(X, yu)
        flagged = not inf['converged'] and nw == 1 and inf.get('gain_dropped', 0.) > .05 and io['converged'] and no == 0; ok &= flagged; tiny = (inf['converged'], nw, io['converged'], no)
        # random full sets of dummies beside an offset-dominated regressor
        worse = [0, 0]; n_r = 0; silent = 0
        for _ in range(200):
            mm = int(h.integers(200, 1200)); q = int(h.integers(2, 8)); gr = h.integers(0, q, mm); gr[:q] = np.arange(q); z = h.standard_normal(mm); off = 10. ** h.uniform(0, 10); sp = off * 10. ** h.uniform(-7, 0)
            X = np.c_[np.eye(q)[gr], off + sp * z]; yy = (h.random(mm) < 1 / (1 + np.exp(-(h.normal(0, .5, q)[gr] + h.uniform(.2, 1.2) * z)))).astype(float); r0 = ref(X, yy)
            if r0 is None: continue
            n_r += 1; b, inf, nw = fit(X, yy); bo, _, _ = old(X, yy); d_ = r0 - obj_direct(X, yy, b); worse[0] += r0 - obj_direct(X, yy, bo) > 1e-6; worse[1] += d_ > 1e-6; silent += d_ > .05 and inf['converged']
        ok &= worse[1] == 0 and silent == 0 and worse[0] > 20 and n_r > 150
        # and nothing else moves: L2-9a's collinear designs, L2-9d's and a well-conditioned one, bit for bit
        same = all(np.array_equal(fit(X, yy)[0], old(X, yy)[0]) for X, yy in ((designs[0][1], designs[0][2]), (designs[1][1], designs[1][2]), (designs[2][1], designs[2][2]), (designs[3][1], designs[3][2]),
                                                                            (np.c_[one, 1.7e9 + 2.5e4 * x], yx), (np.c_[one, x, u], yx), (np.c_[x, u], yx)))
        left = max(LS.logistic_fit(X_, y_, info=True)[2].get('gain_dropped', np.nan) for _, X_, y_, _, _ in designs); ok &= same and left <= .05
        return ok, ('; '.join(rows) + f"; a second price 0.001 USD apart (its direction is below rounding, so no fit can use it): (converged, warnings) before {tiny[2:]}, after {tiny[:2]}; "
                    f"{n_r} random full sets of 2 to 7 dummies beside an offset-dominated regressor: worse than V0.11 before {worse[0]}, after {worse[1]}, a loss above 0.05 marked converged {silent}; the collinear designs of "
                    f"L2-9a (they leave out at most {left:.2g} log-likelihood units), L2-9d's epoch seconds and two well-conditioned designs: fits unchanged bit for bit {same}")
    R.run('L2-9f', "an identified effect is never dropped silently: dummies without an intercept, columns nearly equal; what is left out is measured (gain_dropped) and a fit that loses it is not converged", f)


# ===================================================================================================================== L2-10 ledoit_wolf_sharpe
def t_l2_10(R):
    g = gen(10, 0); n = 1500
    a = g.standard_normal(n) * .01 + .0005; b = g.standard_normal(n) * .01 + .0003
    e = g.standard_normal(n); ar = np.zeros(n)
    for t in range(1, n): ar[t] = .9 * ar[t - 1] + e[t]
    a2 = b + .004 * ar + .0005                       # a - b dominated by an AR(0.9) component: Politis-White above the floor

    def f():
        pw = LS.politis_white(a - b); na = LS._ledoit_wolf_sharpe(a, b, B=200, seed=SEED)
        with quiet(): ob = V._ledoit_wolf_sharpe(a, b, B=200, seed=SEED)
        pw2 = LS.politis_white(a2 - b); na2 = LS._ledoit_wolf_sharpe(a2, b, B=200, seed=SEED)
        with quiet(): ob2 = V._ledoit_wolf_sharpe(a2, b, B=200, seed=SEED)
        ok = na['block'] == int(round(max(10., pw))) == 10 and ob['block'] == 5 and pw2 > 10 and na2['block'] == int(round(pw2)) == ob2['block'] \
            and na2['stat'] == ob2['stat'] and na2['p_one'] == ob2['p_one']
        return ok, (f"iid input: Politis-White {pw:.2f}; block before (V0.11) {ob['block']}, after {na['block']} = max(10, Politis-White) rounded; an AR(0.9) "
                    f"difference: Politis-White {pw2:.1f} > 10, block {na2['block']} before and after, statistic and p unchanged {na2['stat'] == ob2['stat'] and na2['p_one'] == ob2['p_one']}")
    R.run('L2-10', 'block = max(10, Politis-White) on iid input', f)


# ===================================================================================================================== L2-13 fixed-b critical values
def t_l2_13(R):
    v011_table = os.path.join(l2t.V011, 'cache', 'fixedb_cv.json'); v011_cache = json.load(open(v011_table)) if os.path.isfile(v011_table) else None      # not in the repository (finding B-11)
    A4 = json.load(open(os.path.join(l2t.V011, 'out', 'L', 'acceptance.json')))['A4']
    levels = [float(v) for v in LS.FB_LEVELS]; i95 = levels.index(.95)

    def partial_sums():
        h = gen(13, 0); out = 0.
        for T_, M in ((300, 30), (1000, 100), (500, 50)):
            x = h.standard_normal(T_); xc = x - x.mean(); S = np.cumsum(xc)
            v2 = 2 / (T_ * M) * np.sum(S[:-1] ** 2) - 2 / (T_ * M) * np.sum(S[:T_ - M - 1] * S[M:T_ - 1]); out = max(out, abs(LS.lrv(x, float(M)) - v2) / LS.lrv(x, float(M)))
        return out < 1e-9, f'the simulator\'s partial-sum Bartlett variance equals lrv\'s lag form at integer M (max relative difference {out:.1e})'
    R.run('L2-13-ps', "the simulated statistic is fixedb_t's statistic (Kiefer-Vogelsang partial sums = the lag form at integer M)", partial_sums)

    ref = {}
    def v011_tables():
        out = []; ok = True
        for key, rec in v011_cache.items():
            kern, b, reps, T_, sd = key.split('|'); t0 = time.time()
            tab = LS.fixedb_table(kern, float(b), int(reps), int(T_), int(sd), cache=False); ref[key] = tab
            md = max(abs(q - rec[str(lv)]) for lv, q in zip(levels, tab['q']))
            ok &= md == 0.
            out.append(f"seed {sd}, {int(reps):,} paths of {T_} steps: max |difference| over {len(levels)} levels {md} ({time.time() - t0:.0f} s)")
        return ok, "V0.11's cached tables (research_V0.11/cache/fixedb_cv.json, a stored artefact) reproduced by fixedb_table at V0.11's seeds: " + '; '.join(out)
    if v011_cache is None: R.deferred('L2-13-v011', "V0.12's simulation code reproduces V0.11's cached fixed-b tables bit for bit", 'research_V0.11/cache/fixedb_cv.json is not on this machine (the cache folders are not in the repository)')
    else: R.run('L2-13-v011', "V0.12's simulation code reproduces V0.11's cached fixed-b tables bit for bit", v011_tables)

    def primary():
        t0 = time.time(); key = f"bartlett|0.1|{LS.FB_REPS}|{LS.FB_STEPS}|{LS.FB_SEED}|v012"; had = key in LS._fb_load()
        tab = LS.fixedb_table(); t1 = time.time() - t0
        again = LS.fixedb_table(cache=False); same = again['q'] == tab['q'] and again['se'] == tab['se']
        stored = LS._fb_load().get(key, {})
        meta = (stored.get('seed'), stored.get('reps'), stored.get('steps'), stored.get('batches')) == (LS.FB_SEED, LS.FB_REPS, LS.FB_STEPS, LS.FB_BATCHES)
        ok = same and meta and tab['seed'] == 20261222 + 1000 * 1 + 0
        return ok, (f"cache/fixedb_cv.json holds the primary table under '{key}' ({'present before this run' if had else 'written by this run'}, {t1:.0f} s): seed "
                    f"{tab['seed']} (seed table, L2 shared inputs), {tab['reps']:,} paths of {tab['steps']} steps, {tab['batches']} batches for the Monte Carlo SE; "
                    f"recomputed from its seed and repetitions it is reproduced exactly {same}; 95% value at b = 0.1 {tab['q'][i95]:.4f} (MC SE {tab['se'][i95]:.4f})")
    R.run('L2-13-cache', 'simulated fixed-b critical values cached with seed and repetitions (the cache reproduces from them)', primary)

    def reproduce():
        tab = LS.fixedb_table(); q, se = tab['q'][i95], tab['se'][i95]
        k_a4 = 'bartlett|0.1|400000|1000|11'; k_7 = 'bartlett|0.1|200000|500|7'
        ra = ref.get(k_a4) or LS.fixedb_table('bartlett', .1, 400000, 1000, 11, cache=False)
        rb = ref.get(k_7) or LS.fixedb_table('bartlett', .1, 200000, 500, 7, cache=False)
        za = (q - ra['q'][i95]) / math.hypot(se, ra['se'][i95]); zb = (q - rb['q'][i95]) / math.hypot(se, rb['se'][i95])
        # L2 fix round of R2 (verifier finding on L2-13a): the pass rule is the table's "within its Monte Carlo SE": |difference| <= the
        # primary value's own batch-means SE (the first version passed on |z| <= 2 SE of the difference, about 3.5 times wider)
        ok = abs(q - ra['q'][i95]) <= se
        return ok, (f"the 95% value at b = 0.1: primary {q:.7f} (SE {se:.7f}); V0.11's A4 Monte Carlo value (seed 11, 400,000 paths of 1,000 steps, the same "
                    f"steps) {ra['q'][i95]:.7f} (SE {ra['se'][i95]:.4f}; out/L A4 printed {A4['fixedb_bartlett_b01']['0.95']['monte_carlo']}): |difference| "
                    f"{abs(q - ra['q'][i95]):.5f} <= the primary SE {se:.5f}: {ok} (criterion; {za:+.2f} SE of the difference); V0.11's fixedb_t table "
                    f"(seed 7, 200,000 paths of 500 steps) {rb['q'][i95]:.7f}: |difference| {abs(q - rb['q'][i95]):.5f}, within the primary SE "
                    f"{abs(q - rb['q'][i95]) <= se} ({zb:+.2f} SE of the difference; shown, not a criterion: other steps)")
    R.run('L2-13a', 'the 95% value at b = 0.1 reproduced within its Monte Carlo SE', reproduce)

    def poly():
        tab = LS.fixedb_table(); rows = []; mx = 0.
        for lv in (.90, .95, .975, .99):
            sim = tab['q'][levels.index(lv)]; kv = LS.kv_cv(.1, lv); mx = max(mx, abs(kv - sim))
            rows.append(f"{lv}: polynomial {kv:.4f}, simulated {sim:.4f} (SE {tab['se'][levels.index(lv)]:.4f}), difference {kv - sim:+.4f}")
        beside = tab['kv_polynomial'] == {str(lv): float(LS.kv_cv(.1, lv)) for lv in sorted(LS.KV_BARTLETT)}
        a4 = {lv: A4['fixedb_bartlett_b01'][str(lv)]['lib'] - A4['fixedb_bartlett_b01'][str(lv)]['monte_carlo'] for lv in (.9, .95, .975, .99)}
        d95 = LS.kv_cv(.1, .95) - tab['q'][i95]
        return beside, (f"b = 0.1, the polynomial beside the simulated values: " + '; '.join(rows) + f"; at 95% the difference is {d95:.4f} against the "
                        f"known 0.023 (out/L A4: {a4[.95]:.4f} at 95%, its maximum over the four levels {A4['fixedb_mc_maxdiff']:.4f}); maximum over the "
                        f"four levels now {mx:.4f} (A4 per level: {', '.join(f'{v:.4f}' for v in a4.values())}); the cached table carries the polynomial beside {beside}")
    R.run('L2-13b', 'the known difference to the polynomial (0.023, out/L A4) printed', poly)

    def used():
        if v011_cache is not None: shutil.copyfile(v011_table, V._FB_CACHE)   # V0.11's fixedb_t reads its own stored table (without it, it simulates the table at its own seed)
        h = gen(13, 1); x0 = h.standard_normal(1500) * .01; r0 = LS._fixedb_t(x0); tab = LS.fixedb_table()
        meta = r0['cv95'] == tab['q'][i95] == LS.fixedb_cv(.95) and r0['cv95_kv'] == LS.kv_cv(.1, .95) and \
            (r0['cv_seed'], r0['cv_reps'], r0['cv_steps']) == (LS.FB_SEED, LS.FB_REPS, LS.FB_STEPS) and r0['reject5'] == (r0['t'] > r0['cv95'])
        tt = (r0['cv95'] + r0['cv95_kv']) / 2; x = x0 - x0.mean() + tt * r0['se']        # a series whose t lies between the two critical values
        rn = LS._fixedb_t(x)
        with quiet(): ro = V._fixedb_t(x)
        ok = meta and abs(rn['t'] - tt) < 1e-9 and rn['reject5'] and not ro['reject5'] and LS.fixedb_cv(.975) == tab['q'][levels.index(.975)]
        return ok, (f"fixedb_t's cv95 is the simulated value {r0['cv95']:.4f} with the polynomial {r0['cv95_kv']:.4f} beside and the table's seed, paths and "
                    f"steps attached {meta}; a series with t {rn['t']:.4f} between them: rejected at 5% before (V0.11, polynomial) {ro['reject5']}, after "
                    f"{rn['reject5']} (one-sided p {rn['p_one']:.4f}); fixedb_cv(0.975) gives the two-sided value {LS.fixedb_cv(.975):.4f}")
    R.run('L2-13c', 'fixedb_t takes its critical value and p from the simulated table; the polynomial is printed beside', used)

    def save():
        # L2 completion round of R2 (the R2 verifier's finding 8): _fb_save wrote every save through one shared temporary name. Three
        # orders of events between two workers, made exact with hooks (no real concurrency is needed to show them), then real threads.
        # `first` is the first V0.12 version's _fb_save, transcribed. Everything happens on a temporary cache file.
        d = os.path.join(l2t.TMPD, 'r2_fb_save'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); cache = os.path.join(d, 'fixedb_cv.json')
        def first(C):
            os.makedirs(os.path.dirname(LS._FB_CACHE), exist_ok=True); tmp = LS._FB_CACHE + '.tmp'
            with open(tmp, 'w') as f: json.dump(C, f, indent=1)
            os.replace(tmp, LS._FB_CACHE)
        def state():
            try: keys = sorted(json.load(open(cache)))
            except Exception as e: keys = f'not readable ({type(e).__name__})'
            return keys, sorted(f for f in os.listdir(d) if f != 'fixedb_cv.json')
        def reset():
            for f in os.listdir(d): os.remove(os.path.join(d, f))
        def during_write(saver):
            """worker A is writing its temporary file when worker B's whole save lands"""
            reset(); real = json.dump; n_ = [0]
            def dump(obj, f, *a, **k):
                n_[0] += 1
                if n_[0] == 1: saver({'B, the other worker': {'v': 2}})
                return real(obj, f, *a, **k)
            json.dump = dump
            try: saver({'A': {'v': 1}}); res = 'no exception'
            except Exception as e: res = type(e).__name__
            finally: json.dump = real
            return (res,) + state()
        def after_read(saver):
            """worker A read the cache (empty) before worker B saved, and saves its own table afterwards"""
            reset(); C = LS._fb_load(); saver({'B': {'v': 2}}); C['A'] = {'v': 1}
            try: saver(C); res = 'no exception'
            except Exception as e: res = type(e).__name__
            return (res,) + state()
        def threads(saver, workers=6, saves=30):
            reset(); errs = []; bad_reads = [0]; stop = threading.Event(); go = threading.Barrier(workers + 1)
            def work(w):
                go.wait()
                for i in range(saves):
                    try: saver({f'w{w}-{i}': {'v': [w, i] * 50}})
                    except Exception as e: errs.append(type(e).__name__)
            def read():
                go.wait()
                while not stop.is_set():
                    if os.path.exists(cache):
                        try: json.load(open(cache))
                        except Exception: bad_reads[0] += 1
            ts = [threading.Thread(target=work, args=(w,)) for w in range(workers)] + [threading.Thread(target=read)]
            for t in ts: t.start()
            for t in ts[:-1]: t.join()
            stop.set(); ts[-1].join()
            keys, left = state()
            return len(errs), bad_reads[0], (len(keys) if isinstance(keys, list) else keys), left
        old = LS._FB_CACHE; LS._FB_CACHE = cache
        try:
            b1, a1 = during_write(first), during_write(LS._fb_save)
            b2, a2 = after_read(first), after_read(LS._fb_save)
            at = threads(LS._fb_save)                                    # real threads, the fixed version only: the counts below are exact zeros, whatever the timing
            rec = {'x|v012': dict(format='v012', q=[1.])}; reset(); LS._fb_save(rec); back = LS._fb_load() == rec          # a plain save and load
        finally: LS._FB_CACHE = old
        t_ok = at[0] == 0 and at[1] == 0 and isinstance(at[2], int) and at[2] >= 1 and not at[3]
        ok = (a1[0] == 'no exception' and isinstance(a1[1], list) and 'A' in a1[1] and not a1[2] and a2 == ('no exception', ['A', 'B'], []) and t_ok and back
              and b1[0] == 'FileNotFoundError' and not isinstance(b1[1], list) and b2[1] == ['A'] and LS._FB_CACHE == old)
        return ok, (f"another worker's save lands while this one writes its temporary file: before (the first V0.12 version) {b1[0]}, the cache then {b1[1]}; after "
                    f"{a1[0]}, cache {a1[1]}, temporary files left {a1[2]} (the other worker's table, saved inside that moment, is simulated again by a later call: same seed, "
                    f"same values). Another worker saved since this one read the cache: before, its table is overwritten (cache {b2[1]}); after, both are kept (cache {a2[1]}). "
                    f"6 threads with 30 saves each and a reader, at once, on the fixed version: saves that raised {at[0]}, reads of an unreadable cache {at[1]}, temporary files "
                    f"left {at[3]}, a readable cache with tables at the end {t_ok}; a plain save and load returns the table {back}")
    R.run('L2-13-save', 'the fixed-b cache is saved through a temporary file of its own and merged with what other workers saved: no exception, never a half-written cache', save)

    def a4_reading():
        # Owner-session decision D-V12-L2-4 (the R2 verifier's finding; PREREG-2 2.14). K2 reruns V0.11's A1-A10 under the repaired
        # library. A4's fixed-b sub-check (research_V0.11/test_lib.py, fb_ok) is: the polynomial's two decimals at four levels, and
        # fixedb_t(default_rng(1).standard_normal(500))['cv95'] == kv_cv(0.1, 0.95). L2-13 makes cv95 the simulated value, so the second
        # part is false by design. Returns the parts; the input is A4's own (a replay with A4's seed, D-V12-L2-5).
        KV_B01 = {.9: 1.42, .95: 1.87, .975: 2.26, .99: 2.75}                        # A4's table values
        r = LS._fixedb_t(np.random.default_rng(1).standard_normal(500))
        two_dp = all(round(LS.kv_cv(.1, lv), 2) == v for lv, v in KV_B01.items())
        k11 = 'bartlett|0.1|400000|1000|11'; s11 = ref.get(k11) or LS.fixedb_table('bartlett', .1, 400000, 1000, 11, cache=False)
        tab = LS.fixedb_table()
        mc11 = max(abs(round(LS.kv_cv(.1, lv), 4) - round(s11['q'][levels.index(lv)], 4)) for lv in KV_B01)     # A4's fb_mc_maxdiff, A4's own seed-11 simulation
        prim = max(abs(LS.kv_cv(.1, lv) - tab['q'][levels.index(lv)]) for lv in KV_B01)
        return dict(literal_cv=r['cv95'] == LS.kv_cv(.1, .95), two_dp=two_dp, cv_sim=r['cv95'] == LS.fixedb_cv(.95), cv_kv=r['cv95_kv'] == LS.kv_cv(.1, .95),
                    mc11=mc11, mc11_ok=mc11 <= .03, mc11_stored=abs(mc11 - A4['fixedb_mc_maxdiff']) < 1e-12, prim=prim)

    def a4_as_written():
        q = a4_reading(); holds = q['two_dp'] and q['literal_cv']                    # fb_ok exactly as V0.11 wrote it
        return holds, (f"A4's fixed-b sub-check as V0.11 wrote it (fb_ok): the polynomial's two decimals {q['two_dp']} and fixedb_t(...)['cv95'] == kv_cv(0.1, 0.95) "
                       f"{q['literal_cv']}. The second part is false by design: L2-13 makes cv95 the simulated value, the polynomial is printed beside (D-V12-L2-4). "
                       f"The acceptance record lists A4's fixed-b sub-check among the checks that do not hold as written; the adopted reading beside it is L2-13d")
    R.record('L2-13d-as-written', "K2, A4's fixed-b sub-check as V0.11 wrote it: fixedb_t's cv95 equals the polynomial kv_cv(0.1, 0.95)", a4_as_written)

    def a4_adopted():
        q = a4_reading()
        ok = q['cv_sim'] and q['cv_kv'] and q['two_dp'] and q['mc11_ok'] and q['mc11_stored']
        return ok, (f"the reading adopted (D-V12-L2-4), every part: cv95 == fixedb_cv(0.95), the simulated primary table {q['cv_sim']}; cv95_kv == kv_cv(0.1, 0.95), "
                    f"the polynomial printed beside {q['cv_kv']}; the polynomial's two-decimal check, unchanged {q['two_dp']}; its maximum difference to A4's own "
                    f"seed-11 simulation {q['mc11']:.4f} <= 0.03, unchanged {q['mc11_ok']} (equal to out/L A4's stored {A4['fixedb_mc_maxdiff']:.4f} {q['mc11_stored']}). "
                    f"A4 keeps its own seed-11 simulation: against the primary table the difference would be {q['prim']:.4f} "
                    f"{'>' if q['prim'] > .03 else '<='} 0.03. K2's line for A4 passes only if every part holds; every other part of A1-A10 and A10b runs as V0.11 wrote it")
    R.run('L2-13d', "adopted reading (D-V12-L2-4) of A4's fixed-b sub-check: cv95 is the simulated value, cv95_kv the polynomial; the polynomial's two checks unchanged", a4_adopted)


# ===================================================================================================================== every fix names its deviation
FIX_IDS = {'stepm': ('L2-4', 'D-B6-16'), 'spa': ('L2-5', 'D-B4-8', 'D-B8-16'), 'DDM.update': ('L2-6', 'D-D6-8'), 'corp': ('L2-8', 'D-B7-3'),
           # last fix round (findings A-8 and A-2 of the re-check)
           'wf_isotonic': ('L2-8', 'D-B7-3'), '_constant_combination': ('L2-9', 'D-B7-12'),
           'logistic_fit': ('L2-9', 'D-B7-12'), 'ledoit_wolf_sharpe': ('L2-10', 'D-B4-15'), 'fixedb_t': ('L2-13', 'D-L4'), 'fixedb_table': ('L2-13', 'D-L4'),
           # L2 fix round of R2: the helpers added by that round, each fix marked 'L2 fix round of R2' besides its item and deviation
           '_zero_var': ('L2-4', 'D-B6-16', 'L2 fix round of R2'), '_logit_frame': ('L2-9', 'D-B7-12', 'L2 fix round of R2'),
           '_logit_step': ('L2-9', 'D-B7-12', 'L2 fix round of R2'), '_logit_newton': ('L2-9', 'D-B7-12', 'L2 fix round of R2'),
           # L2 completion round of R2 (the R2 verifier's finding 8): the cache save and the docstring that named no deviation
           '_fb_save': ('L2-13', 'D-L4', 'L2 completion round of R2'), 'fixedb_cv_sim': ('L2-13', 'D-L4')}
FIX_ROUND_R2 = ('stepm', 'spa', 'logistic_fit')       # functions changed again by the R2 fix round: their text names it too

def t_comments(R):
    def f():
        src = open(os.path.join(l2t.R12, 'lib_stats.py'), encoding='utf-8').read(); lines = src.splitlines(); seen = {}
        def visit(nodes, prefix):
            for nd in nodes:
                if isinstance(nd, ast.FunctionDef): seen[prefix + nd.name] = nd
                elif isinstance(nd, ast.ClassDef): visit(nd.body, prefix + nd.name + '.')
        visit(ast.parse(src).body, '')
        miss = {}
        for fn, ids in FIX_IDS.items():
            nd = seen[fn]; text = '\n'.join(lines[max(0, nd.lineno - 16):nd.end_lineno])     # the function and the comment block above it
            m = [i for i in ids + (('L2 fix round of R2',) if fn in FIX_ROUND_R2 else ()) if i not in text]
            if m: miss[fn] = m
        return not miss, f'{len(FIX_IDS)} fixed functions ({len(FIX_ROUND_R2)} of them changed again by the R2 fix round); missing ids {miss}'
    R.run('R2-comments', 'every R2 fix carries a comment naming its L2 item and the V0.11 deviation that found it', f)


# ===================================================================================================================== main
def main(argv=()):
    """every check, or a development run on some of them (-k=<id>,<id> only these; -x=<id>,<id> without these; saved under another name).
    No check of this file reads S3: --s3-batch=<batch> is accepted and ignored."""
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('R2', only=only, skip=skip)
    t_l2_4(R); t_l2_5(R); t_l2_6(R); t_l2_8(R); t_l2_9(R); t_l2_10(R); t_l2_13(R); t_comments(R)
    R.save('test_r2' if not (only or skip) else 'test_r2_partial')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
