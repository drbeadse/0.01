"""research_V0.12 batch L2, sub-batch R4: build the frozen engine's cached inputs (cache/I.pkl, F.pkl, trips.pkl, funding_binance.csv) with
the repaired library, once, before the engine checks of L2-14 (A2 with the named minimum-order rules) and L2-15 (window-start
benchmarks, the capped account) run. A cache build, not a result: nothing is written to out/ and no market statistic is printed (counts
and calendar dates only, PREREG-2 section 3 "Rules").

The build is V0.11's (lib_engine.build_inputs: V.build of the frozen engine on the store's minutes and frozen/cm_btc.csv, Prep, the trip
replays per cost level, Binance funding from data/research_cache), reading the store read-only through the snapshot's histstore. It
covers the store's whole span, as V0.11's did, because later batches need it; the L2 checks that use it compare and print nothing after
2025-12-08 and stop the engine at the end of S2 (lib_engine's end hook), so L2 reads no S3 outcome.

Since the L2 fix round of R3 (owner-session decision D-V12-L2-1 items 3 to 5): this script ran once, on 2026-12-22 09:34 UTC, and its
build read every stored minute, S3 included, before a vault_open line existed (the files it wrote are byte-identical to V0.11's cache).
The cache is not rebuilt again: lib_engine.build_inputs() now only checks the four files against their pinned SHA-256 and copies a
missing one byte for byte from research_V0.11/cache, and lib_engine.inputs() cuts what it loads at the end of S2 on the engine's clock
before anything is computed, unless a vault is open. Run again, this script therefore builds nothing: it checks the files and prints
the bars and days that inputs() hands the engine (to 2025-12-08 without an open vault).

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
