"""research_V0.11 batch D9, fix round 1 (PREREG 2.14): a bug in D9.1 (b)'s Coin Metrics publication rule, found after the registered
run. b_D9.py, b_D9_gap.py and guards_ref_d9.py are not edited (their hashes stay the registered ones); this file reruns every arm of
the affected entry D9.1 (D9.1 and D9.1-ref), counted as new variant trials (2.9).

D-D9-11 (the bug). D-D9-3 says a row's AssetCompletionTime is its publication time only for real-time completions, because "the
earlier rows carry the 2021-02-26 backfill time". The implemented test (completion between the end of the row's day and 30 days later)
let the last 30 rows of that backfill through: the rows of 2021-01-27..2021-02-25 were all written by the same bulk load on 2021-02-26
(10:21-11:12 UTC, one row about every second), so they looked like publication lags of 1 to 30 days and made the on-chain data
"stale" for most of February 2021. That contradicts the rule's own stated purpose. Corrected rule: the initial bulk load is the set of
rows whose completion time lies within 6 hours of the earliest completion time in the file (2021-02-26 10:21 UTC; every row through
2021-02-25 is in it, and any window from about 1 to 16 hours gives the same set: the next row, 2021-02-26, completed at 2021-02-27
03:04); those rows are published at the end of their day (nominal, no lag), as D-D9-3 intended; every later row keeps the registered
rule (its completion time when that lies within 30 days of its day's end). Everything else in D9.1 is as registered. The registered
result (CAGR cost 1.10 points, failed) is kept in out/D9/D9.json and printed beside the rerun in RESULTS_D9.md.
Also printed (no extra run): the stale days and the decisions the gate deferred, by date."""
import os, sys, json, time, shutil, subprocess
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)

FIX = 'D-D9-11'
PORT = 9389


def cm_publication_fix1():
    import numpy as np, pandas as pd, lib
    d = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), usecols=['time', 'AssetCompletionTime'])
    d['day'] = pd.to_datetime(d['time']).dt.tz_localize('UTC'); end = d['day'] + pd.Timedelta(days=1)
    ct = pd.to_datetime(d['AssetCompletionTime'], unit='s', utc=True)
    load = ct <= ct.min() + pd.Timedelta(hours=6)                          # the initial bulk load (D-D9-11)
    rt = (ct >= end) & (ct <= end + pd.Timedelta(days=30)) & ~load
    d['pub'] = np.where(rt, ct.values.astype('datetime64[ns]'), end.dt.tz_localize(None).values.astype('datetime64[ns]'))
    d['pub'] = pd.to_datetime(d['pub']).dt.tz_localize('UTC'); d['realtime'] = rt
    return d[['day', 'pub', 'realtime']]


def gap_mode(port, outp, keys):
    """the bot-copy part of D9.1 (a) and D9.1-ref, exactly as b_D9_gap.main runs them (D9.2 is not rerun: not affected)"""
    import b_D9_gap as GP
    GP.keys_registered(list(keys.values()))
    H, G, FR, SC, inv = GP.boot(port)
    D9Ctx = GP.make_ctx_class(H, G, FR)
    cat = {n: (f, kw) for n, f, kw in SC.CATALOGUE}; pf = GP.scen_plan_faults(H, G)
    res = dict(meta=dict(tree='cache/botcopy/D9', mock_fee=.0025, approved=GP.APPROVED, fix=FIX))
    d91 = []
    for nm in GP.PRIMARY:
        fn, kw = cat[nm]
        if nm in pf: fn = pf[nm]
        d91.append(GP.summarize_pair(GP.run_pair_d9(nm, fn, kw, D9Ctx, FR, G, 'enforce'))); print('D9.1 fix1', nm, flush=True)
    res['D9.1a'] = d91
    res['D9.1ref'] = [GP.summarize_pair(GP.run_pair_d9(nm, pf[nm], cat[nm][1], D9Ctx, FR, G, 'shadow')) for nm in GP.PLANFAULTS]
    with open(outp, 'w', encoding='utf-8') as f: json.dump(res, f, indent=1, default=str)
    os._exit(0)


def main():
    import numpy as np, pandas as pd, lib, lib_engine as LE, b_D9 as B
    lib.check_prereg(); lib.check_snapshot()
    REG = lib.register(); files = B.code_files() + [os.path.join(HERE, 'b_D9_fix1.py')]
    names = {'D9.1-fix1': 'D9.1-fix1 rule_enforcement_reliability-H2: asymmetric fail policy, rerun after the D-D9-11 bug fix (batch D9 fix round 1)',
             'D9.1-ref-fix1': 'D9.1-ref-fix1 rule_enforcement_reliability-H2: the bot copy\'s own code on F1a, F1b, F2, rerun with the entry (batch D9 fix round 1)'}
    K = {a: REG.register('deterministic', n, dict(B.arm_config(a.replace('-fix1', '')), fix=FIX, cm_load_hours=6), B.WIN[a.replace('-fix1', '')], files, kind='variant',
                         note=f'fix round 1 ({FIX}): rerun of every arm of D9.1') for a, n in names.items()}
    print('registered', K, flush=True)
    scr = os.path.join(lib.SCRATCH, 'd9fix1'); os.makedirs(scr, exist_ok=True); tmpd = os.path.join(scr, 'tmp'); os.makedirs(tmpd, exist_ok=True)
    gap_out = os.path.join(scr, 'gap.json')
    P = subprocess.Popen([sys.executable, os.path.abspath(__file__), '--gap', str(PORT), gap_out, json.dumps(K)], cwd=scr, env=dict(os.environ, TMPDIR=tmpd),
                         stdout=open(os.path.join(scr, 'gap.log'), 'w'), stderr=subprocess.STDOUT)
    B.cm_publication = cm_publication_fix1                                  # the corrected rule (D-D9-11); the rest of D9.1 (b) as registered
    t0 = time.time()
    out = dict(neutral_check=B.check_neutral(K['D9.1-fix1']))
    b91 = B.run_d91b(K['D9.1-fix1'])
    # dates (no extra run): the stale days of the corrected mask and the decisions the gate deferred at 85 USD
    Bi = LE.inputs(); st, info = B.stale_mask(Bi['I'], Bi['P'])
    bt = Bi['P'].b.index; dd = (bt - pd.Timedelta(seconds=1)).floor('D')
    win = (bt >= lib.T('2014-01-01')) & (bt <= B.S2_END + pd.Timedelta(days=1))
    sd = sorted({str(x.date()) for x in dd[(st > 0) & win]})
    r1 = B.run_d9(K['D9.1-fix1'], stale=st, capital=85.); D = r1['days']
    den = [str(x.date()) for x in D.index[(D.reason == 6) & (D.index >= lib.T('2014-01-01')) & (D.index <= B.S2_END)]]
    b91['stale_days'] = sd; b91['denied_decision_days'] = den
    pub = cm_publication_fix1(); out['cm_load_rows'] = int((~pub['realtime'] & (pub['day'] < lib.T('2021-02-26'))).sum())
    out['D9.1b'] = b91
    P.wait()
    with open(gap_out, encoding='utf-8') as f: g = json.load(f)
    out['gap'] = g
    a = g['D9.1a']; pfx = {s['name']: s for s in a}
    det = {n: (pfx[n]['fault'] or {}).get('detect_steps') for n in ('F1a', 'F1b', 'F2')}
    blocked = sum((s['fault'] or {}).get('sells_refused', 0) + (s['clean'] or {}).get('sells_refused', 0) for s in a)
    cost = b91['runs']['85']['cagr_cost_pts']; strict = sum(1 for s in a if (s['fault'] or {}).get('detect_steps') is not None)
    ok = all(v is not None for v in det.values()) and blocked == 0 and cost <= .5
    out['verdict'] = dict(pass_=ok, detect=det, blocked_exits=blocked, cagr_cost_pts=cost, strict_all22_detected=strict, n=len(a),
                          note=f'fix round 1 ({FIX}): F1/F2 detection steps {det}; blocked exits {blocked}; CAGR cost {cost:.4f} pt; strict reading: {strict} of 24 pairs flagged')
    out['keys'] = K; out['meta'] = dict(code={os.path.relpath(p, HERE): lib.sha256_file(p) for p in files}, prereg_sha256=lib.check_prereg(), wall_s=time.time() - t0)
    with open(os.path.join(B.OUTD, 'D9_fix1.json'), 'w', encoding='utf-8') as f: json.dump(B.jsonable(out), f, indent=1)
    shutil.copy(os.path.join(scr, 'gap.log'), os.path.join(B.OUTD, 'gap_fix1.log'))
    REG.update(K['D9.1-fix1'], 'ran', n=len(a)); REG.update(K['D9.1-fix1'], 'passed' if ok else 'failed', n=len(a), note=out['verdict']['note'][:300])
    REG.update(K['D9.1-ref-fix1'], 'ran', note='reported, no decision')
    KD = json.load(open(os.path.join(B.OUTD, 'D9.json')))['keys']['D9.1']
    REG.update(KD, 'failed', note=f'registered result kept; superseded for the entry verdict by D9.1-fix1 ({FIX}: Coin Metrics backfill stamps read as publication lags); see RESULTS_D9.md')
    shutil.rmtree(scr, ignore_errors=True)
    print('done', out['verdict'], flush=True)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--gap':
        gap_mode(int(sys.argv[2]), sys.argv[3], json.loads(sys.argv[4]))
    else:
        main()
