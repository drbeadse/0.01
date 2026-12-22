"""research_V0.11 batch D8, fix round 1, diagnostic (descriptive, no decision; a counted variant trial, 2.9). b_D8_fix1.py's 'target at fill
time' reading of D8.2 harness (a) found 47 of 500 seeds over the bound; the verifier's scratch script reported 50. The two differ in one convention
only. b_D8_fix1 takes the target in force when the venue processes the fill. In D82Sim a cycle at time t first processes the venue (arrivals, and
resting fills up to t) and only then applies the target changes due at t, so a fill stamped t precedes a change stamped t. The verifier's script
takes the last target change stamped at or before the fill's time (tt <= t), so a change stamped at the fill's own instant counts as already in
force. This file computes both on the same 500 counted seeds (reference mode, b_D8_fix1.D82Read unchanged) and lists the fills where they differ.
Writes out/D8/D8_fix1_ties.json. At most 2 worker processes."""
import os, sys, json, time
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
from collections import defaultdict
import lib
import guards_ref as G
import b_D8 as B
import b_D8_fix1 as F1

INF = float('inf')


def ties_job(seed):
    sim = F1.D82Read(seed, 'inflight'); sim.run(); rd = sim.readings()
    T = sim.venue.truth; idx = sorted(range(len(T)), key=lambda i: T[i][0]); pos = defaultdict(float)
    proc = -INF; stamp = -INF; diff = []
    for i in idx:
        t, cid, side, q, px, oid = T[i]; n = sim.sent_meta[cid][0]
        pos[n] += q if side == 'buy' else -q
        if side != 'buy': continue
        tp = sim.fill_tgt[i][n]
        ts_ = 0.
        for (tt, x) in sim.tlog[n]:
            if tt <= t: ts_ = x
            else: break
        ep = pos[n] - (tp + G.LOT); es = pos[n] - (ts_ + G.LOT)
        proc = max(proc, ep); stamp = max(stamp, es)
        if (ep > 1e-12) != (es > 1e-12):
            diff.append(dict(t=float(t), sleeve=n, excess_processing=float(ep), excess_stamp=float(es), target_processing=float(tp), target_stamp=float(ts_),
                             change_at_fill_instant=any(abs(tt - t) < 1e-9 for (tt, _) in sim.tlog[n])))
    return dict(seed=int(seed), at_fill_processing=float(proc), at_fill_stamp=float(stamp), check=float(rd['at_fill']), diff=diff)


def main():
    prereg = lib.check_prereg(); lib.check_snapshot()
    B._LOG[0] = os.path.join(B.OUTD, 'run_log.txt')
    R0 = json.load(open(os.path.join(B.OUTD, 'D8.json'))); FX = json.load(open(os.path.join(B.OUTD, 'D8_fix1.json')))
    files = F1.code_files() + [os.path.join(HERE, 'b_D8_fix1_ties.py')]
    if lib.sha256_file(os.path.join(HERE, 'b_D8_fix1.py')) != FX['code']['b_D8_fix1.py']: raise RuntimeError('b_D8_fix1.py changed since its run')
    REG = lib.register()
    name = 'D8.2-fix1-ties rule_enforcement_reliability-H14V: target-at-fill-time reading, processing order vs time stamp (batch D8 fix round 1, diagnostic)'
    K = REG.register('deterministic', name, dict(B.arm_config('D8.2', prereg), fix=F1.FIX, reading='at_fill ties', machine=None, mode='inflight'), B.WINDOW['D8.2'],
                     files, kind='variant', note=f'fix round 1 ({F1.FIX}): diagnostic of the at_fill tie convention; descriptive, no decision')
    B.log('D8.2-fix1-ties registered', K[:16])
    t0 = time.time()
    seeds = [B.SEEDS['D8.2'] * 1000 + i for i in range(B.N82)]
    rows = B.pool_map(ties_job, seeds)
    mism = [r['seed'] for r in rows if abs(r['at_fill_processing'] - r['check']) > 1e-15]
    if mism: raise RuntimeError(f'processing-order reading differs from b_D8_fix1 on {mism[:5]}')
    sp = [r['seed'] for r in rows if r['at_fill_processing'] > 1e-12]; ss = [r['seed'] for r in rows if r['at_fill_stamp'] > 1e-12]
    out = dict(keys=dict(ties=K), prereg_sha256=prereg, n_seeds=len(seeds),
               processing=dict(seeds_over=len(sp), max=max(r['at_fill_processing'] for r in rows), seeds=sp),
               stamp=dict(seeds_over=len(ss), max=max(r['at_fill_stamp'] for r in rows), seeds=ss),
               only_stamp=sorted(set(ss) - set(sp)), only_processing=sorted(set(sp) - set(ss)),
               diff_fills=[dict(seed=r['seed'], **d) for r in rows for d in r['diff']],
               reproduces_fix1=sp == FX['D82']['readings']['at_fill']['seeds'])
    out['diff_all_at_change_instant'] = all(d['change_at_fill_instant'] for d in out['diff_fills'])
    out['code'] = {os.path.basename(f): lib.sha256_file(f) for f in files}; out['prereg_after'] = lib.check_prereg(); out['elapsed_s'] = time.time() - t0
    with open(os.path.join(B.OUTD, 'D8_fix1_ties.json'), 'w', encoding='utf-8') as f: json.dump(B.jsonable(out), f, indent=1)
    REG.update(K, 'ran', n=len(seeds), note=(f"reported, no decision; at_fill seeds over: processing order {len(sp)}, time stamp {len(ss)}; "
                                            f"differing fills {len(out['diff_fills'])}, all at a target-change instant: {out['diff_all_at_change_instant']}")[:300])
    B.log('D8.2-fix1-ties done', round(time.time() - t0), 's', 'processing', len(sp), 'stamp', len(ss), 'only stamp', out['only_stamp'])


if __name__ == '__main__':
    main()
