"""research_V0.12 batch L2, sub-batch R4: the frozen engine's cached inputs (cache/I.pkl, F.pkl, trips.pkl, funding_binance.csv), which the
engine checks of L2-14 (A2 with the named minimum-order rules) and L2-15 (window-start benchmarks, the capped account) run on.

What this script does (since the L2 fix rounds of R3 and R4; owner-session decision D-V12-L2-1 items 3 to 5): it builds nothing.
lib_engine.build_inputs() checks the four files against their pinned SHA-256 and copies a missing one byte for byte from
research_V0.11/cache; lib_engine.inputs() cuts what it loads at the end of S2 on the engine's clock before anything is computed, unless
a vault is open. The script prints the bars and days that inputs() hands the engine (to 2025-12-08 without an open vault) and each
file's size and hash: counts and calendar dates only, no market statistic (PREREG-2 section 3 "Rules"); nothing is written to out/.

What it did once (2026-12-22 09:34 UTC, sub-batch R4's first version): it rebuilt the four files with V0.11's build (V.build of the
frozen engine on every stored minute and frozen/cm_btc.csv, Prep, the trip replays per cost level, Binance funding), S3 minutes
included, before a vault_open line existed. The files it wrote are byte-identical to V0.11's cache, and nothing from S3 was printed.
That read is recorded in D-V12-L2-1's table (L2_OWNER_SESSION.md). The cache is not rebuilt again: a rebuild needs
build_inputs(force=True) under an open vault, and this script never asks for one (tests_l2/test_r4.py, R4-inputs).

Run: nohup nice -n 10 python3 -I l2_engine_inputs.py > cache/logs/r4_engine_inputs.log 2>&1 &   (from research_V0.12; no network, no
git; OMP_NUM_THREADS=1 and friends are set below before numpy loads)."""
import os, sys, time
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib


def main():
    t0 = time.time()
    lib.check_env(); lib.check_prereg(); lib.check_snapshot()
    import lib_engine as LE
    have = all(os.path.exists(os.path.join(lib.CACHE, f)) for f in ('I.pkl', 'F.pkl', 'trips.pkl', 'funding_binance.csv'))
    print('[R4 inputs] cached inputs present before the run:', have, flush=True)
    LE.build_inputs(force=False)
    B = LE.inputs(); I = B['I']; idx = I['idx']
    print('[R4 inputs] bars', len(I['day']), 'days', len(idx), 'first day', str(idx[0].date()), 'last day', str(idx[-1].date()), flush=True)
    for f in ('I.pkl', 'F.pkl', 'trips.pkl', 'funding_binance.csv'):
        p = os.path.join(lib.CACHE, f); print('[R4 inputs]', f, os.path.getsize(p), 'bytes, sha256', lib.sha256_file(p)[:16], flush=True)
    print('[R4 inputs] done in', round(time.time() - t0, 1), 's', flush=True)


if __name__ == '__main__':
    main()
