"""research_V0.11 D9 regression tests (fix round 2, D-D9-12 g; PREREG section 14: "one failing seed is a fail, and the seed is kept as a
regression test").

The failing seed of D9.4-fix2-orig (the registered guards_ref_d9.GuardStore on the multi-kill harness, seed 20262120) is kept as the cycle
specifications in out/D9/d94_regression_cycles.json; b_D9_fix2.run_cycle replays a specification on any store class. A store passes when
no restart in any kept cycle restores a state that differs from the durable operations, and none allows a risk-adding buy that state
would deny. The double-crash scenario is the adversarial verifier's (a torn write, a restart that writes, a second restart).

These tests are part of the acceptance test of the V0.11 implementation of restart-persistent guard state (D9.4): run them with the V0.11
store in place of GuardStoreFix2 (store_cls below). Run: python3 test_d9_regress.py (or pytest -p no:cacheprovider test_d9_regress.py)."""
import os, sys, json, tempfile, shutil
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import guards_ref_d9 as GR
import b_D9_fix2 as F2

FIXTURE = os.path.join(HERE, 'out', 'D9', 'd94_regression_cycles.json')
SCRATCH = '/tmp/claude-0/s/396923183262/scratchpad'


def _root():
    return tempfile.mkdtemp(prefix='d9reg', dir=SCRATCH if os.path.isdir(SCRATCH) else None)


def _replay(store_cls):
    data = json.load(open(FIXTURE, encoding='utf-8')); root = _root(); res = []
    try:
        for c in data['cycles']:
            d = tempfile.mkdtemp(prefix='c', dir=root)
            recs = F2.run_cycle(store_cls, c['spec'], d)
            res.append(dict(guard=c['guard'], cycle=c['cycle'], bad=[(r['ordinal'], r['diff'], r['wrong']) for r in recs if r['diff'] or r['wrong']]))
            shutil.rmtree(d, ignore_errors=True)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return res


def _double(store_cls):
    root = _root()
    try: return F2.double_crash(store_cls, root)
    finally: shutil.rmtree(root, ignore_errors=True)


def test_fixture_has_cycles():
    data = json.load(open(FIXTURE, encoding='utf-8'))
    assert data['seed'] == 20262120 and len(data['cycles']) >= 1


def test_double_crash_corrected_store(store_cls=F2.GuardStoreFix2):
    r = _double(store_cls)
    assert r['same'], r
    assert r['after_second_restart']['state'] == GR.HALTED and r['after_second_restart']['day_orders'] == {'2026-09-21': 4}, r
    assert r['buy_verdict'], r                                   # the buy stays denied after the second restart


def test_double_crash_registered_store_loses_state():
    """documents the bug of the registered store (it must still fail: the registered file is not edited)"""
    r = _double(GR.GuardStore)
    assert not r['same'] and r['after_second_restart']['state'] == GR.ACTIVE and r['buy_verdict'] == [], r


def test_failing_seed_corrected_store(store_cls=F2.GuardStoreFix2):
    res = _replay(store_cls)
    assert all(not x['bad'] for x in res), [x for x in res if x['bad']]


def test_failing_seed_registered_store_fails():
    res = _replay(GR.GuardStore)
    assert all(x['bad'] for x in res), [x for x in res if not x['bad']]


if __name__ == '__main__':
    n = 0
    for name, fn in sorted((k, v) for k, v in dict(globals()).items() if k.startswith('test_') and callable(v)):
        fn(); n += 1; print('ok', name, flush=True)
    print(f'{n} tests passed')
