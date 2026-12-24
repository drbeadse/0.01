"""Tests of the run harness, second part (python3 -B tests_b/test_run_resume.py): a run that dies while its results are written, code or
PREREG.md that changes on the way, the vault line of a batch that names its S3 steps, the limit on processes. The toy batch, synthetic data only."""
import sys; sys.dont_write_bytecode = True
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bt
from bt import R, check, group, lib, load, run
from toy import TOY, toy

V2 = TOY.replace("MARK = 'v1'", "MARK = 'v2'"); NAMED = TOY.replace('S3 = True', "S3 = ('two',)")

class swap:
    """an attribute replaced for the length of a block"""
    def __init__(self, o, k, v): self.o, self.k, self.v = o, k, v
    def __enter__(self): self.old = getattr(self.o, self.k); setattr(self.o, self.k, self.v)
    def __exit__(self, *e): setattr(self.o, self.k, self.old)

class Die:
    """a function that works n times and then raises, as a process that ends at this point"""
    def __init__(self, fn, n, when=lambda *a: True): self.fn, self.n, self.when = fn, n, when
    def __get__(self, o, t): return lambda *a, **k: self(o, *a, **k)
    def __call__(self, *a, **k):
        if self.when(*a): self.n -= 1
        if self.n < 0 and self.when(*a): raise OSError('the process ends here')
        return self.fn(*a, **k)

def start(name, text=TOY):
    to = bt.folder(name + '/to'); reg = os.path.join(to, 'W0', 'trials.jsonl'); go = lambda B, *a: run(B, '--dry', 'W0', '--to', to, *a)
    return toy(name, text)[1], go, reg, os.path.join(to, 'W0', 'state', 'TOY'), os.path.join(to, 'W0', 'out', 'TOY')

read = lambda p: open(p, 'rb').read()
outcomes = lambda reg: [r for r in bt.lines(reg) if r['status'] != 'registered' and r['kind'] != 'vault_open']
TWICE = [('TOY', 'ran'), ('TOY', 'archived'), ('TOY reading 2', 'ran'), ('TOY reading 2', 'archived')]
vault = lambda reg: [(r['name'].split('research_V0.12 ')[1], r['status']) for r in bt.lines(reg) if r['kind'] == 'vault_open']

def cut_while_written():
    for what, name, patch in (('before the first output file', 'w1', (R, 'write_atomic', Die(R.write_atomic, 0, lambda p, *a: '/out/' in p))), ('after three outcome lines', 'w2', (lib.Register, 'update', Die(lib.Register.update, 3)))):
        B, go, reg, st, out = start(name)
        with swap(*patch): c, s = go(B)
        n = len(outcomes(reg)); check(f'a run that dies {what} leaves outcomes in the register and no DONE.json', c == 1 and n >= 3 and not os.path.exists(os.path.join(out, 'DONE.json')), n)
        x, y = read(reg), read(os.path.join(st, 'run.json')); B2 = toy(name, V2)[1]; c, s = go(B2, '--after-fix', 'a small change')
        check('then --after-fix is refused: the results stand, and nothing is written', c == 2 and '--after-fix is refused' in s and '(b_toy.py)' in s and read(reg) == x and read(os.path.join(st, 'run.json')) == y, s.strip()[-230:])
        c, s = go(B2); check('without --after-fix the answer is the same: put the code back', c == 2 and 'Its results stand: put the code' in s and "or give --after-fix" not in s and read(reg) == x, s.strip()[-120:])
        B1 = toy(name)[1]; c, s = go(B1); L = outcomes(reg); check('with its own code the run completes; no line is false and none is written twice', c == 0 and not any('interrupted run' in r.get('note', '') for r in L) and len(L) == len({(r['key'], r['status']) for r in L}) == 8 and vault(reg) == [('TOY', 'ran'), ('TOY', 'archived')], (len(L), s.strip()[-120:]))

def cut_before_the_first_outcome():
    B, go, reg, st, out = start('late')
    with swap(lib.Register, 'update', Die(lib.Register.update, 0)): c, s = go(B)
    old = [r['key'] for r in bt.lines(reg) if r['name'] == 'TOY L late']; check('the arm that this batch closes is registered, no outcome yet', c == 1 and len(old) == 1 and not outcomes(reg))
    B2 = toy('late', V2)[1]; c, s = go(B2, '--after-fix', 'a real fix'); L = bt.lines(reg); arch = {r['key'] for r in L if 'interrupted run' in r.get('note', '')}
    check('--after-fix then archives that arm too, and the changed code completes', c == 0 and len(arch) == 6 and old[0] in arch and [r['status'] for r in L if r['name'] == 'TOY L late'] == ['registered', 'archived', 'registered', 'archived'], s.strip()[-200:])

def results_that_cannot_be_written():
    B, go, reg, st, out = start('gate', TOY.replace("gate=dict(passed=True, n=r['two']['n'])", 'gate=dict(x=[0] * 6000)')); c, s = go(B)
    check('a gate that cannot be written is found before the first outcome is, and the vault line is still open', c == 1 and outcomes(reg) == [] and vault(reg) == [('TOY', 'ran')], (c, len(outcomes(reg)), vault(reg)))
    c, s = go(toy('gate')[1], '--after-fix', 'the gate was too long'); check('so the fixed code can complete the batch, and its S3 reading is counted beside the old one', c == 0 and vault(reg) == TWICE, (vault(reg), s.strip()[-120:]))
    B, go, reg, st, out = start('nan', TOY.replace("'B': O('failed', note='lost')", "'B': O('failed', n=float('nan'))")); c, s = go(B); check('nor does an outcome whose n is no number leave half of the outcomes behind', c == 1 and outcomes(reg) == [] and 'no number that the register can hold' in open(os.path.join(st, 'error_1.txt')).read(), len(outcomes(reg)))

def given_up_code():
    B, go, reg, st, out = start('back'); go(B, '--stop-after', 'one'); B2 = toy('back', V2)[1]; c, s = go(B2, '--after-fix', 'why', '--stop-after', 'one'); B1 = toy('back')[1]; x = read(reg)
    for a in ((), ('--after-fix', 'again')): c, s = go(B1, *a); check(f'code that --after-fix gave up does not run again under its archived keys {a}', c == 2 and 'was given up' in s and read(reg) == x, s.strip()[-130:])
    c, s = go(toy('back', V2)[1]); check('the changed code goes on', c == 0 and len(outcomes(reg)) == 5 + 8, (len(outcomes(reg)), s.strip()[-100:]))

def named_steps():
    B, go, reg, st, out = start('named', NAMED); c, s = go(B, '--stop-after', 'one'); check('no vault line before the step that reads S3', c == 0 and vault(reg) == [])
    c, s = go(B, '--stop-after', 'two'); check('a batch that names its S3 steps: the line is marked as used as soon as the last of them is done', c == 0 and vault(reg) == [('TOY', 'ran'), ('TOY', 'archived')] and not outcomes(reg), vault(reg))
    check('from then on nobody opens S3 under it', 'its run has ended' in (bt.raises(lib.S3Refused, lib.s3_open_synthetic, 'TOY', lib.Register(reg)) or '') and lib.s3_batch() is None)
    ck = next(os.path.join(st, x) for x in os.listdir(st) if x.startswith('ck_')); n = len(vault(reg)); open(os.path.join(ck, 'two.pkl'), 'ab').write(b'x'); c, s = go(B)
    check('a damaged checkpoint of that step: S3 is read again under a line of its own, which is closed as well', c == 0 and vault(reg)[n:] == [('TOY reading 2', 'ran'), ('TOY reading 2', 'archived')] and 'read under 2 vault lines' in s, vault(reg))
    rt = load(out, 'runtime.json'); check('both lines are in the time log', rt['vault_line'] == 'vault opened: research_V0.12 TOY; vault opened: research_V0.12 TOY reading 2' and [x['line'] for x in rt['s3_reads']] == ['TOY', 'TOY reading 2'])
    v = [r for r in bt.lines(reg) if r['kind'] == 'vault_open']; check('and each is a trial of its own in the register', len({r['key'] for r in v}) == 2 and all(r['family'] == 'vault_2025' for r in v))
    B, go, reg, st, out = start('named2', NAMED); go(B, '--stop-after', 'two'); c, s = go(toy('named2', NAMED.replace("'v1'", "'v2'"))[1], '--after-fix', 'a fix after the S3 step'); check('a run after a fix reads S3 again under a line of its own', c == 0 and vault(reg)[2:] == [('TOY reading 2', 'ran'), ('TOY reading 2', 'archived')], s.strip()[-200:])
    B, go, reg, st, out = start('named3', NAMED)
    with swap(R._Run, 's3_end', Die(R._Run.s3_end, 0)): e = bt.raises(OSError, go, B)
    c, s = go(B, '--stop-after', 'two'); check('a process that dies between the checkpoint and the mark: the next start marks the line', e is not None and c == 0 and 'step two kept' in s and vault(reg) == [('TOY', 'ran'), ('TOY', 'archived')], vault(reg))
    B, go, reg, st, out = start('named3b', NAMED)
    with swap(R._Run, 's3_end', Die(R._Run.s3_end, 0)): bt.raises(OSError, go, B)
    was = vault(reg); c, s = go(toy('named3b', NAMED.replace("'v1'", "'v2'"))[1], '--after-fix', 'a fix'); check('the same death and then a fix: the changed code does not read S3 under the line of the old code', was == [('TOY', 'ran')] and c == 0 and vault(reg) == TWICE, (was, vault(reg)))
    B, go, reg, st, out = start('named4', TOY.replace('S3 = True', "S3 = ('one',)")); c, s = go(B); e = open(os.path.join(st, 'error_1.txt')).read(); check('a step that is not named cannot read S3', c == 1 and 'step two of batch TOY is not declared' in e and vault(reg) == [], s.strip()[-100:])
    for i, x in enumerate(("('nothing',)", "'two'")): B, go, reg, st, out = start(f'named5{i}', TOY.replace('S3 = True', f'S3 = {x}')); c, s = go(B); check(f'S3 = {x} is refused', c == 2 and 'tuple of step ids' in s, s.strip()[-110:])

def any_step():
    B, go, reg, st, out = start('any'); go(B, '--stop-after', 'two'); check('with s3=True the line stays open until the results are written', vault(reg) == [('TOY', 'ran')])
    with swap(R, 'write_atomic', Die(R.write_atomic, 0, lambda p, *a: '/out/' in p)): go(B)
    ck = next(os.path.join(st, x) for x in os.listdir(st) if x.startswith('ck_')); os.remove(os.path.join(ck, 'two.pkl')); c, s = go(B)
    check('cut off while written and a checkpoint lost: the step is repeated under a line of its own', c == 0 and vault(reg) == [('TOY', 'ran'), ('TOY', 'archived'), ('TOY reading 2', 'ran'), ('TOY reading 2', 'archived')], (vault(reg), s.strip()[-100:]))
    B, go, reg, st, out = start('any2'); go(B, '--stop-after', 'two'); was = vault(reg); c, s = go(toy('any2', V2)[1], '--after-fix', 'a fix'); check('with s3=True too a run after a fix reads S3 under a line of its own', was == [('TOY', 'ran')] and c == 0 and vault(reg) == TWICE, (was, vault(reg)))
    B, go, reg, st, out = start('any3'); go(B, '--stop-after', 'one'); c, s = go(toy('any3', V2)[1], '--after-fix', 'a fix'); check('a run that had not read S3 before the fix needs one line only', c == 0 and vault(reg) == TWICE[:2], vault(reg))
    check('a line that the owner\'s session closed for good gets no successor', R.s3_line('L2', lib.Register(reg)) == 'L2')

def prereg_changes():
    B, go, reg, st, out = start('prereg'); go(B, '--stop-after', 'one'); x = read(reg); real = lib.check_prereg
    with swap(lib, 'check_prereg', lambda: '0' * 64): c, s = go(B); check('PREREG.md changed (with a new hash) after an interrupted start: refused', c == 2 and 'PREREG.md has changed since the interrupted run' in s and read(reg) == x, s.strip()[-140:])
    n = [0]
    def later(): n[0] += 1; return real() if n[0] == 1 else '0' * 64
    with swap(lib, 'check_prereg', later): c, s = go(B)
    check('changed while the run goes on: no outcome is written', c == 1 and outcomes(reg) == [] and 'PREREG.md has changed since the run was started' in open(os.path.join(st, 'error_2.txt')).read(), s.strip()[-140:])
    c, s = go(B); check('put back: the run completes and names the hash it ran under', c == 0 and load(out, 'runtime.json')['prereg_sha256'] == real(), s.strip()[-100:])

def code_changes_under_a_run():
    text = TOY.replace("def boom(ctx):\n", "def boom(ctx):\n    if os.environ.get('TOY_EDIT'): open(__file__, 'a').write('# edited\\n')\n"); m, B, p = toy('edit', text); h = bt.folder('edit/home'); bt.run_ok(B, h); reg = os.path.join(h, 'trials.jsonl'); os.environ['TOY_EDIT'] = '1'
    try: c, s = run(B, home=h)
    finally: del os.environ['TOY_EDIT']
    check('a code file that changes under a permitted run: no outcome is written', c == 1 and outcomes(reg) == [] and 'code files have changed while the run went on (b_toy.py)' in open(os.path.join(h, 'state', 'TOY', 'error_1.txt')).read(), s.strip()[-120:])
    toy('edit', text); c, s = run(B, home=h); check('put back: it completes', c == 0 and 'step three kept' in s, s.strip()[-100:])

def processes():
    B, go, reg, st, out = start('workers'); c, s = go(B, '--workers', '7'); ck = next(os.path.join(st, x) for x in os.listdir(st) if x.startswith('ck_')); pids = {x['pid'] for x in R._load(os.path.join(ck, 'one.pkl'))['v']}
    check('never more than two processes, whatever --workers says', c == 0 and load(out, 'runtime.json')['workers'] == 2 and 1 <= len(pids) <= 2 and os.getpid() not in pids, (load(out, 'runtime.json')['workers'], len(pids)))

for g in (cut_while_written, cut_before_the_first_outcome, results_that_cannot_be_written, given_up_code, named_steps, any_step, prereg_changes, code_changes_under_a_run, processes): group(g)
bt.end()
