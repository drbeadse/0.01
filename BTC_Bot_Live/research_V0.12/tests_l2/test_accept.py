"""Batch L2, the acceptance step: tests of the runner l2_accept.py and of K13's inventory (l2_inventory.py, lib.earlier_trials).

Run: python3 -I tests_l2/test_accept.py [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git, no market data).

The runner is tried before its one real use with made-up results in the place of the parts: they go through the real judging, registration,
vault line, restart and record, on a copy of the register taken as the real one and in folders under cache/tmp. No S3 row is read: the vault line is
written to the copy only, and nothing opens the vault. This file has no S3 check; --s3-batch=<batch> is accepted and ignored.
Development results go to cache/dev/tests_l2/test_accept.json, temporary files to cache/tmp/tests_l2/acc/."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import contextlib, copy, json, os, re, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, l2_accept as A, l2_inventory as I

TMPC = os.path.join(l2t.TMPD, 'acc')
S3IDS = {c for v in l2t.S3_CHECKS.values() for c in v}

@contextlib.contextmanager
def patched(obj, name, value):
    old = getattr(obj, name); setattr(obj, name, value)
    try: yield
    finally: setattr(obj, name, old)

def folder(name):
    d = os.path.join(TMPC, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d

def needed(part):
    """the check ids that the runner's tables ask of a part"""
    ids = [c for t in (A.ITEMS, A.OTHER) for _, need in t.values() for c in need.get(part, ())] + list(A.K7_NEED.get(part, ()) if part == 'R1' else ())
    ids += list(A.ACHECKS) if part == 'K2' else ['A10', 'A10-S3', 'sys-env'] if part == 'R1' else ['ACC-x'] if part == 'ACC' else ['AUD-x'] if part == 'AUDIT' else []
    return ids + [c for (p, c) in A.AS_WRITTEN if p == part and c not in ids]

def made_up(part, change=None):
    """a part that reads nothing: every check it owes with the status PASS (a registered test that does not hold as written RECORDED; an S3 check
    DEFERRED unless the batch's line is open in the register in use). change: {check id: status, or None to leave it out}"""
    def fn(run):
        ch = change or {}; mine = l2t.S3_CHECKS.get(A.FILES.get(part), ()); op = run.final and lib.vault_registered(run.batch) and not lib.vault_used(run.batch); rows = []
        for c in [*(needed(part) if part in A.FILES else [part]), *[c for c in ch if c not in needed(part) and c != part]]:
            st = 'RECORDED' if (part, c) in A.AS_WRITTEN else 'PASS' if c not in mine or op else 'DEFERRED'; st = ch.get(c, st)
            if st is None: continue
            if c in mine and st != 'DEFERRED': run.s3[c] = dict(file='tests_l2/' + A.FILES[part], ran_code_of=['research_V0.11/test_lib.py', 'research_V0.12/cache/app_snapshot/venue.py', 'research_V0.12/lib.py', 'research_V0.12/tests_l2/l2t.py'], secs=0.)
            rows.append(dict(id=c, status='RECORDED' if st == 'HOLDS' else st, desc='made up', detail='made up: True', **(dict(holds=st == 'HOLDS') if (part, c) in A.AS_WRITTEN else {})))
        return dict(rows=rows, n=len(rows), loaded=['lib', 'lib_engine'], **(dict(table=I.build()) if part == 'K13' else {}))
    return fn

class Trial:
    """a run of l2_accept.Accept on a copy of the register, with made-up parts. log: what happened, in order (parts, and the register's length)"""
    def __init__(self, name, changes=None, ready=True, mode='final', batch='L2 acceptance', wrap=None):
        self.d = folder(name); self.cp = os.path.join(self.d, 'trials.jsonl'); real = open(lib.REGISTER, 'rb').read(); v = len(lib.v011_register_bytes()); own = real[v:].splitlines(True)
        late = lambda x: any(str(json.loads(x).get('name', '')).startswith((lib.vault_line(b), b + ' K')) for b in l2t.S3_BATCHES); keep = own[:next((i for i, x in enumerate(own) if late(x)), len(own))]
        open(self.cp, 'wb').write(real[:v] + b''.join(keep)); self.n0 = 1493 + len(keep)      # the register as it was before the first acceptance run, also when one has run since
        self.log = []; self.ch = changes or {}; self.mode, self.batch, self.wrap = mode, batch, wrap; self.make_ready = ready; self.out = os.path.join(self.d, 'out'); os.makedirs(self.out)
    def lines(self): return [json.loads(x) for x in open(self.cp, encoding='utf-8')]
    def new(self): return self.lines()[self.n0:]
    def go(self, changes=None, **kw):
        ch = self.ch if changes is None else changes
        def part(p):
            f = made_up(p, ch.get(p))
            def g(run):
                self.log.append((p, len(self.new()), lib.s3_batch()))
                if self.wrap: self.wrap(p, run)
                return f(run)
            return g
        said = []
        with patched(lib, 'REGISTER', self.cp), patched(lib, '_REG', lib.Register(self.cp)):
            R = A.Accept(self.mode, self.batch, base=os.path.join(self.d, 'run'), out=self.out, parts={p: part(p) for p in A.PARTS}, lib=lib, say=lambda *a, **k: said.append(' '.join(map(str, a))))
            R.ready = os.path.join(self.d, 'ready.json')
            if self.make_ready: A.write(R.ready, dict(sig=R.sig, passed=True, utc='made up', checks=0, s3_checks_off=0))
            for k, v in kw.items(): setattr(R, k, v)
            rc = R.run(); self.said = said; self.run = R; return rc
    def record(self, name='L2_accept'):
        p = os.path.join(self.out, name + '.json'); return (A.load(p) if os.path.exists(p) else None), (os.path.exists(p) and open(p[:-5] + '.sha256').read().split()[0] == A.sha(p))
    def clear(self): shutil.rmtree(self.d, ignore_errors=True)

def st(rows, name): return [r['status'] for r in rows if r['name'].startswith(name)]


# ===================================================================================================================== the runner
def t_runner(R):
    def tables():
        src = {t: open(os.path.join(l2t.T_DIR, f), encoding='utf-8').read() for t, f in A.FILES.items()}; miss = [(t, c) for t in A.FILES for c in needed(t) if t not in ('ACC', 'AUDIT', 'S3-registry') and f"'{c}'" not in src[t]]
        rec = {(t, m) for t in A.FILES for m in re.findall(r"R\.recor" + r"d\('([\w-]+)'", src[t])}; twice = [c for t in A.FILES for c in needed(t) if A.assign(t, c) is None]
        ok = not miss and rec == set(A.AS_WRITTEN) and not twice and set(A.S3_READS) == S3IDS and all(c in {x for need in A.ITEMS[i][1].values() for x in need} for i, v in A.SHOWN.items() for c in v) and set(A.SHOWN) == {i for i in A.ITEMS if any(c.endswith('-as-written') for need in A.ITEMS[i][1].values() for c in need)} and list(A.ITEMS) == [f'L2-{i}' for i in range(1, 24)] and set(A.BESIDE) == set(A.AS_WRITTEN.values()) and set(A.PARTS) >= set(A.FILES) and A.assign('R1', 'L2-2-new') == 'L2-2' and A.assign('R3', 'something else') is None and A.assign('R2', 'L2-13-x') == 'L2-13'
        return ok, f"{sum(len(needed(t)) for t in A.FILES)} checks named in the tables, each in the source of its test file {not miss} {miss[:4]}; the as-written results the tests record are the ones the runner expects {rec == set(A.AS_WRITTEN)}; every S3 check says what it reads {set(A.S3_READS) == S3IDS}; a new check of an item is judged with it, an unknown one with none"
    R.run('ACC-tables', "the runner's tables name the checks that the test files hold", tables)

    def final():
        T = Trial('final'); rc = T.go(); rec, h = T.record(); new = T.new(); names = [(r['name'], r['status']) for r in new]; line = lib.vault_line(T.batch); s3p = ('R1', 'R3', 'R4', 'K2'); first = next(i for i, (p, n, _) in enumerate(T.log) if p in s3p)
        reg = [r for r in new if r['status'] == 'registered']; before = len(reg) == len(A.KEYED) and T.log[0][1] == len(reg); vault = names.index((line, 'ran')) == len(reg) and all(n == len(reg) for p, n, _ in T.log[:first]) and all(n == len(reg) + 1 for p, n, _ in T.log[first:])
        order = [p for p, _, _ in T.log] == list(A.PARTS) and all(b is None for _, _, b in T.log); used = names[len(reg) + 1] == (line, 'archived'); outc = [r['status'] for r in new[len(reg) + 2:]] == ['passed'] * len(reg) and [r['key'] for r in new[len(reg) + 2:]] == [r['key'] for r in reg]
        kinds = all(r['family'] == 'deterministic' and r['kind'] == 'test' and r['prereg'] == lib.prereg_id('L2.B') and r['label'] == 'confirmatory' for r in reg); files = sorted(os.listdir(T.out)); byid = {c['id']: c for c in rec['checks']}
        good = (rc == 0 and h and rec['passed'] and rec['owner_acceptance_required'] is True and not rec['failures'] and sorted(rec['as_written_failures']) == sorted(A.BESIDE) and not A.floats_in(rec) and rec['s3']['count_in_k'] == 10 and len(rec['s3']['checks']) == 12 and all(set(v['lib_files']) == {'lib.py', 'lib_engine.py'} and v['lib_files_run'] == ['lib.py'] and v['lib_files']['lib.py'] == A.sha(lib.__file__) and set(v['other_code']) == {'research_V0.11/test_lib.py', 'research_V0.12/tests_l2/l2t.py'} for v in rec['s3']['checks'].values())
                and rec['vault_2025']['openings'] == 31 and [x['name'] for x in rec['vault_2025']['by_v012']] == [lib.vault_line('L2'), line] and all(c['pass'] is True for c in rec['checks'] if c['decides']) and byid['L2-23']['pass'] and not byid['L2-23-as-written']['pass'] and not byid['L2-23-as-written']['decides'] and rec['earlier_trials']['read_back_by_lib'])
        hashes = all(open(os.path.join(T.out, f[:-5] + '.sha256')).read().split()[0] == A.sha(os.path.join(T.out, f)) for f in files if f.endswith('.json')); again = T.go(); same = T.new() == new and T.record()[0] == rec
        ok = before and vault and order and used and outc and kinds and good and hashes and len(files) == 6 and again == 2 and same; T.clear()
        return ok, (f"made-up results through a final run on a copy of the register: {len(reg)} checks registered before the first part {before and kinds}; the vault line written after the last part without an S3 check and before the first with one {vault}, marked as used after the last {used}; the outcome lines "
                    f"under the same keys {outc}; no part finds the vault open by itself {order}; the record passes, with 10 tests in K, 31 openings and the as-written rows apart {good}; three files with their hashes {hashes and len(files) == 6}; a second run is refused and changes nothing {again == 2 and same}")
    R.run('ACC-final', 'a final run registers first, opens S3 once and late, marks the line as used, writes its record once', final)

    def fails():
        out = {}
        for nm, ch, want in (('a sub-check fails', {'R2': {'L2-9f': 'FAIL'}}, 'L2-9'), ('a needed check is missing', {'R2': {'L2-13a': None}}, 'L2-13'), ('an unknown check', {'R2': {'odd': 'PASS'}}, 'R2:odd'), ('a needed A-check fails', {'K2': {'A7': 'FAIL'}}, 'A7'),
                             ('an S3 check fails', {'R1': {'L2-2b-D3counts': 'FAIL'}}, 'L2-2'), ('an S3 check did not run', {'K2': {'A5': 'DEFERRED'}}, 'A5'), ('a check without S3 rows did not run', {'R1': {'A10': 'DEFERRED'}}, 'A10'), ('a second line on the same computation fails', {'R1': {'A10-S3': 'FAIL'}}, 'A10'), ('the S3 guard', {'R3': {'S3-real': 'FAIL'}}, 'S3-guard'), ('a K check fails', {'K8': {'K8': 'FAIL'}}, 'K8')):
            T = Trial('fails', ch); rc = T.go(); rec, _ = T.record(); early = nm in ('a sub-check fails', 'a K check fails'); opened = lib.vault_line(T.batch) in {r['name'] for r in T.new()}
            out[nm] = (rc == 1 and (rec is None and not opened if early else rec['passed'] is False and want in rec['failures'] and opened and (nm != 'an S3 check fails' or 'L2-2b-D3counts FAILED: made up' in next(c for c in rec['checks'] if c['id'] == 'L2-2')['line']))); T.clear()
        T = Trial('fails', {'R4': {'L2-23b-as-written': 'HOLDS'}, 'AUDIT': {'AUD-x': 'PASS'}}); rc = T.go(); rec, _ = T.record(); holds = rc == 0 and rec['passed'] and 'L2-23-as-written' not in rec['as_written_failures'] and len(rec['as_written_failures']) == len(A.BESIDE) - 1; T.clear()
        T = Trial('fails', {'R4': {'L2-23b-as-written': None}}); rc = T.go(); rec, _ = T.record(); gone = rc == 1 and any('L2-23-as-written' in x for x in rec['failures']); T.clear()
        def boom(p, run):
            if p == 'R3': raise RuntimeError('made up')
        T = Trial('fails', wrap=boom); rc = T.go(); rec, _ = T.record(); stop = rc == 1 and 'R3:R3:exception' in rec['failures'] and T.new()[-1]['status'] in ('passed', 'failed') and st(T.new(), 'L2 acceptance K1:')[-1] == 'failed'; T.clear()
        ok = all(out.values()) and holds and gone and stop
        return ok, (f"each of these alone makes the run fail, with its row named (before S3 is opened where no S3 file is needed to see it): {out}; an as-written result that holds after all is not listed and does not fail the run {holds}, one that was not recorded does {gone}; a part that stops with an exception does {stop}")
    R.run('ACC-fails', 'one failed, missing or unknown check is enough to fail the run', fails)

    def stopped():
        T = Trial('stopped', {'K5': {'K5': 'FAIL'}}); rc = T.go(); a = T.new(); early = rc == 1 and [p for p, _, _ in T.log] == [p for p in A.PARTS if p not in ('R1', 'R3', 'R4', 'K2')] and T.record()[0] is None and not any(r['family'] == 'vault_2025' for r in a) and {r['status'] for r in a[len(A.KEYED):]} == {'failed'}
        T.log.clear(); rc2 = T.go(changes={}); b = T.new()[len(a):]; keys = {r['key'] for r in a} & {r['key'] for r in b}; anew = rc2 == 0 and [p for p, _, _ in T.log] == list(A.PARTS) and not keys and T.record()[0]['passed'] and sum(r['family'] == 'vault_2025' and r['status'] == 'ran' for r in T.new()) == 1; T.clear()
        return early and anew, f"a part without an S3 check fails: the run stops, S3 is not opened, nothing is written to out/, the registered checks end as failed {early}; once it is repaired a new run starts from the beginning under keys of its own {anew}"
    R.run('ACC-stopped', 'a failure before the S3 checks leaves S3 closed', stopped)

    def restart():
        class Cut(BaseException): pass
        hit = []
        def cut(p, run):
            if p == 'R4' and not hit: hit.append(1); raise Cut()
        T = Trial('restart', wrap=cut)
        try: T.go(); died = False
        except Cut: died = True
        a = T.new(); mid = died and T.record()[0] is None and [r['status'] for r in a if r['family'] == 'vault_2025'] == ['ran']; ran1 = [p for p, _, _ in T.log]; T.log.clear()
        other = T.go(sig='x' * 64); untouched = T.new() == a and not T.log                    # the code changed in between
        rc = T.go(); b = T.new(); ran2 = [p for p, _, _ in T.log]; rec, h = T.record()
        ok = mid and other == 2 and untouched and rc == 0 and h and ran1 == list(A.PARTS[:A.PARTS.index('R4') + 1]) and ran2 == ['R4', 'K2'] and b[:len(a)] == a and [r['status'] for r in b if r['family'] == 'vault_2025'] == ['ran', 'archived'] and sum(r['status'] == 'registered' for r in b) == len(A.KEYED) and rec['run']['parts']['R4']['starts'] == 2 and rec['run']['parts']['R3']['starts'] == 1
        # a stop after the record was fixed: the next start puts the missing files into out/ and adds the missing outcome lines, and runs nothing
        cutl = open(T.cp, 'rb').read().splitlines(True)[:-3]; open(T.cp, 'wb').write(b''.join(cutl)); gone = ('L2_accept.json', 'L2_accept.sha256', 'L2_deviations.sha256')
        for f in gone: os.remove(os.path.join(T.out, f))
        T.log.clear(); rc3 = T.go(); rec3, h3 = T.record(); fin = rc3 == 0 and T.new()[-3:] == [dict(x, t=y['t']) for x, y in zip(b[-3:], T.new()[-3:])] and not T.log and h3 and rec3 == rec and len(os.listdir(T.out)) == 6 and T.go() == 2
        open(os.path.join(T.out, 'L2_accept.json'), 'a').write(' '); kept = open(os.path.join(T.out, 'L2_accept.json'), 'rb').read(); fin = fin and T.go() == 2 and open(os.path.join(T.out, 'L2_accept.json'), 'rb').read() == kept; T.clear()      # a record that somebody changed is not replaced
        return ok and fin, (f"stopped inside the third file with S3 checks: the vault line stays, once {mid}; with changed code the run is refused and nothing is written {other == 2 and untouched}; the same command goes on: only {ran2} run, under the same keys and the same line, and the record says which part was "
                            f"started twice {ok}; a stop after the record was fixed is completed without running anything or writing another record {fin}")
    def kept_facts():
        class Cut(BaseException): pass
        hit = []
        def odd(p, run):
            if p == 'R2': run.FA['process'].append('made up'); run.hits.append('made up')
            if p == 'R3': run.FA['hosts'].append('example.com')
            if p == 'K2' and not hit: hit.append(1); raise Cut()
        T = Trial('facts', wrap=odd, mode='final')
        try: T.go()
        except Cut: pass
        rc = T.go(); rec, _ = T.record(); r = rec['run']; k4 = next(c for c in rec['checks'] if c['id'] == 'K4'); ok = rc == 1 and rec['failures'] == ['K4', 'run-rules'] and r['process_starts'] == 2 and r['hosts_other_than_this_machine'] == ['example.com'] and 'attempts 1, starts the interpreter reported 1' in k4['line']; T.clear()
        return ok, f'an attempt to start a process in a part that ended before a restart still fails K4 after it, and a host that was reached is still listed {ok}'
    R.run('ACC-kept-facts', 'K4 answers for the whole run, also when it was restarted', kept_facts)

    R.run('ACC-restart', 'a restart goes on where the run stopped and opens S3 no second time', restart)

    def refusals():
        o = {}; T = Trial('refuse', ready=False); o['no development run'] = T.go() == 2 and not T.new() and not T.log; A.write(os.path.join(T.d, 'ready.json'), dict(sig='0' * 64, passed=True)); o['one on other code'] = T.go() == 2 and not T.new(); T.clear()
        T = Trial('refuse', mode='rehearse'); o['a rehearsal outside a sandbox'] = os.path.exists(os.path.join(A.HERE, 'SANDBOX_MARK')) or (T.go() == 2 and not T.new()); T.clear()
        T = Trial('refuse')
        with patched(lib, 'REGISTER', T.cp), patched(lib, '_REG', lib.Register(T.cp)): lib.register().vault_open(T.batch); lib.register().vault_close(T.batch)
        n = len(T.new()); o['a line that is marked as used'] = T.go() == 2 and len(T.new()) == n and not T.log; T.clear()
        for nm, f in (('the line of the repair phase', lambda: A.Accept('final', 'L2', lib=lib)), ('a misspelt batch', lambda: A.Accept('final', 'L2 acceptence', lib=lib))):
            try: f(); o[nm] = False
            except ValueError: o[nm] = True
        for a in (['--final', '--only=R1'], ['--dev', '--final'], [], ['--final', '--force'], ['--dev', '--only=R9']):
            try: A.main(a); o[str(a)] = False
            except SystemExit: o[str(a)] = True
        T = Trial('refuse', mode='dev'); rc = T.go(); rec, _ = T.record(); o['a development run writes no line, names no S3 check as run and makes the next step ready'] = rc == 0 and not T.new() and rec['mode'] == 'dev' and not rec['s3']['checks'] and [c['id'] for c in rec['checks'] if c['pass'] is None] == ['A1', 'A2', 'A2b', 'A3', 'A3b', 'A3c', 'A5'] and A.load(T.run.ready)['sig'] == T.run.sig and A.load(T.run.ready)['s3_checks_off'] == 12; T.clear()
        T = Trial('refuse', {'R1': {'A10': 'DEFERRED'}}, mode='dev'); rc = T.go(); o['a development run in which another check did not run fails'] = rc == 1 and T.record()[0]['failures'] == ['K2', 'A10'] and not os.path.exists(T.run.ready); T.clear()
        T = Trial('refuse', {'R3': {'L2-20a': 'FAIL'}}, mode='dev'); rc = T.go(); o['a failed one takes that back'] = rc == 1 and not os.path.exists(T.run.ready); T.clear()
        return all(o.values()), f'{o}'
    R.run('ACC-refusals', 'the final run is refused without a passed development run on the same code, for another batch name and under a used line', refusals)

    def process():
        run_ = getattr(subprocess, 'run'); seen = {}
        with patched(A, '_SINKS', []), A.facts() as F, A.no_processes() as hits:
            for nm, f in (('subprocess.run', lambda: getattr(subprocess, 'run')(['true'])), ('subprocess.Popen', lambda: getattr(subprocess, 'Popen')(['true'])), ('os.system', lambda: getattr(os, 'system')('true')), ('os.fork', lambda: getattr(os, 'fork')())):
                try: f(); seen[nm] = 'started'
                except A.ProcessRefused: seen[nm] = 'refused'
            A._facts('open', (os.path.join(A.BOT, 'elsewhere.txt'), 'w', os.O_WRONLY | os.O_CREAT)); A._facts('open', (os.path.join(A.HERE, 'x'), 'w', os.O_WRONLY)); A._facts('open', (os.path.join(A.BOT, 'app', 'engine.py'), 'r', 0)); A._facts('socket.connect', (None, ('127.0.0.1', 1))); A._facts('socket.connect', (None, ('example.com', 443))); A._facts('os.system', ('true',)); A._facts('open', (3,))
            n = {k: len(v) for k, v in F.items()}
        after = getattr(subprocess, 'run') is run_
        with patched(A, '_SINKS', []): A._facts('os.system', ('true',))                       # outside a block nothing is noted
        ok = set(seen.values()) == {'refused'} and hits == list(seen) and after and F == dict(process=['os.system'], hosts=['example.com'], writes=[os.path.join(A.BOT, 'elsewhere.txt')], bot=['app/engine.py']) and n == {k: len(v) for k, v in F.items()}
        return ok, f"inside the block {seen}, each attempt counted {hits == list(seen)}; the originals are back afterwards {after}; made-up events: a write outside this folder, a file of the bot, another host and a process start are noted, a write inside it and this machine are not {F}"
    R.run('ACC-process', 'K4: every way to start a process is refused and counted; the interpreter\'s own reports are noted', process)

    def trace():
        import lib_stats as LS
        with A.ran_code() as a: LS._newey_west(np.arange(20.) % 7)
        with A.ran_code() as b: lib.T('2024-01-01')
        with A.ran_code() as c: pass
        f = lambda x: [os.path.basename(p) for p in x.files() if '/lib' in p]; ok = f(a) == ['lib_stats.py'] and f(b) == ['lib.py'] and c.files() == [] and sys.monitoring.get_tool(A.ran_code.TOOL) is None
        return ok, f"a call into lib_stats names {f(a)}, one into lib names {f(b)}, an empty block none; the same code is noted again in a later block; the monitoring is off afterwards {sys.monitoring.get_tool(A.ran_code.TOOL) is None}"
    R.run('ACC-trace', 'the lib files that an S3 check rests on are found while it runs', trace)

    def devs():
        txt = open(os.path.join(l2t.R12, 'L2_OWNER_SESSION.md'), encoding='utf-8').read(); D = A.deviations(txt); ids = [d for d, _ in D]; touched = {f'D-V12-L2-{n}' for n in A.TOUCHES}; first = set(ids[:A.LAST]); later = [d for d in ids if d not in touched]
        rows = {**{i: {} for i in A.ITEMS}, **{i: {} for i in A.ACHECKS}, **{i: {} for i in A.OTHER}, **{i: {} for i in A.KEYED}, **{i: {} for i in A.BESIDE}, 'SPA-audit': {}, 'K2': {}}; known = all(x in rows for v in A.TOUCHES.values() for x in v)
        sums = {n: [k for k, of in (('K1', A.ITEMS), ('K2', A.ACHECKS)) if (k in v) != any(x in of for x in v)] for n, v in A.TOUCHES.items() if n > A.LAST}; sums = {n: v for n, v in sums.items() if v}          # (the lists up to LAST stand in out/L2_deviations.json as the acceptance run wrote them)
        bad = {}
        for nm, t in (('an entry that is missing', txt.replace('## D-V12-L2-6:', '## (removed):')), ('one given twice', txt + '\n## D-V12-L2-6: again\n')):
            try: A.deviations(t); bad[nm] = 'read'
            except ValueError: bad[nm] = 'ValueError'
        more = [d for d, _ in A.deviations(txt + f'\n**D-V12-L2-{len(D) + 1} (K9 (a): a title in brackets).**\n')][-1] == f'D-V12-L2-{len(D) + 1}'; t14 = dict(D).get('D-V12-L2-14')
        ok = len(ids) >= 16 == A.LAST and first <= touched <= set(ids) and known and not sums and set(bad.values()) == {'ValueError'} and more and t14 == 'L2-1 (d): the months of the klines' and all(t and not t.endswith('**') for _, t in D)
        return ok, f"{len(ids)} entries in L2_OWNER_SESSION.md, numbered 1 to {len(ids)}, the first {A.LAST} each with the rows it touches {first <= touched}, all rows of the record {known}; an entry added after the acceptance run that touches a row of K1 or K2 names that sum too {not sums} {sums or ''}; added after the acceptance run: {later}; {bad}"
    def owner_file():
        o = {}; T = Trial('owner'); rc = T.go(); rec, _ = T.record(); d = A.load(os.path.join(T.out, 'L2_deviations.json')); real = os.path.join(A.HERE, 'L2_OWNER_SESSION.md'); o['one entry per deviation, from the copy made at the start'] = rc == 0 and d['source_sha256'] == rec['owner_session_file_sha256'] == A.sha(real) and [x['id'] for x in d['deviations']] == rec['deviations'] and T.run.owner_file() != real; T.clear()
        o['an entry after the acceptance run is listed as such, with no row'] = all((x.get('added_after') == 'L2 acceptance') == (not x['checks']) == (int(x['id'].rsplit('-', 1)[1]) not in A.TOUCHES) for x in d['deviations'])
        with patched(A, 'TOUCHES', {n: v for n, v in A.TOUCHES.items() if n != 16}):
            T = Trial('owner')
            try: T.go(); o['an entry without its rows'] = False
            except ValueError: o['an entry without its rows'] = not T.new() and not T.log
            T.clear()
        return all(o.values()), f'{o}: the run stops before anything is registered'
    R.run('ACC-owner-file', 'the list of deviations is checked before the run starts', owner_file)
    R.run('ACC-deviations', 'every deviation of L2_OWNER_SESSION.md is in the list with the rows it touches', devs)


# ===================================================================================================================== K13
def t_inventory(R):
    def table():
        t = I.build(); L = t['lists']; want = dict(harvest=22, direction=1353, band_range=6, volatility=1, execution=1, frames28=28, b3_3_keys=4); got = {k: v['count'] for k, v in L.items()}; arms = {k: v['planning_n_from_the_parts'] for k, v in t['arms'].items()}
        ok = t['ok'] and got == want and all(t['equal_to_planning'].values()) and list(arms.values()) == [129, 1482, 109, 113, 95, 25] and all(t['checks'][k] for k in ('counts_as_2_9', 'arm_n_as_2_9', 'every_source_read')) and not A.floats_in(t)
        return ok, f"{I.line(t)}"
    R.run('K13-table', "2.9's inventory rebuilt from the snapshot equals its planning values", table)

    def rules():
        G = lib.snap('registry'); base = I.build(); o = {}; row = lambda i, **k: dict(copy.deepcopy(next(t for t in G.TESTS if t['id'] == i)), **k); at = lambda i, **k: [row(i, **k) if t['id'] == i else t for t in G.TESTS]
        def built(tests=None, auto=None):
            with patched(G, 'TESTS', tests or G.TESTS), patched(G, 'AUTO', auto or []):
                try: return I.build()
                except ValueError as e: return str(e)
        x = built(G.TESTS + [row('R3', id='R99')]); o['a new harvest row that 2.9 does not name'] = x['ok'] is False and x['lists']['harvest']['count'] == 23 and not x['equal_to_planning']['harvest']
        x = built(auto=[row('R1', id='auto1', parts=['core']), row('R3', id='auto2')]); o["the factory's automatic rows are read and counted"] = x['checks']['automatic_rows'] == 2 and x['checks']['automatic_rows_in_a_list'] == 1 and x['lists']['harvest']['count'] == 23
        x = built(at('R51', result='0 מ-5. נטו')); o['a row that names another number of cases'] = x['lists']['harvest']['count'] == 23 and not x['equal_to_planning']['harvest'] and x['ok'] is True and not x['checks']['counts_as_2_9']
        o['a labelled row that reads otherwise'] = isinstance(built(at('R3b', result='4 מנות: t 1.67')), str)
        x = built(at('R8', result='לא הורץ שוב: כמו R3')); o['a row that never ran'] = x['ok'] is False and x['lists']['harvest']['count'] == 21
        x = built([t for t in G.TESTS if t['id'] != 'R62']); o['a row that is gone'] = x['ok'] is False
        same = I.build() == base; ok = all(o.values()) and same
        return ok, f'on changed copies of the registry the table notices: {o}; the snapshot\'s own registry is unchanged {same}'
    R.run('K13-rules', 'the inventory follows the snapshot, not a stored list', rules)

    def reader():
        d = folder('earlier'); p = os.path.join(d, 'L2_earlier_trials.json'); t = I.build(); o = {}
        def tried(f):
            try: return f()
            except (RuntimeError, KeyError) as e: return type(e).__name__
        o['missing'] = tried(lambda: lib.earlier_trials(path=p)); h = A.write(p, t); open(p[:-5] + '.sha256', 'w').write(f'{h}  out/L2_earlier_trials.json\n'); good = tried(lambda: lib.earlier_trials(path=p)) == {k: v['count'] for k, v in t['lists'].items()} and lib.earlier_trials('harvest', path=p) == 22
        o['no such list'] = tried(lambda: lib.earlier_trials('crash', path=p)); open(p, 'a').write(' '); o['changed'] = tried(lambda: lib.earlier_trials(path=p)); h = A.write(p, dict(t, ok=False)); open(p[:-5] + '.sha256', 'w').write(f'{h}  x\n'); o['of a failed K13'] = tried(lambda: lib.earlier_trials(path=p)); shutil.rmtree(d, ignore_errors=True)
        return good and o == {'missing': 'RuntimeError', 'no such list': 'KeyError', 'changed': 'RuntimeError', 'of a failed K13': 'RuntimeError'}, f'lib.earlier_trials gives the counts of the table {good}; refused: {o}'
    R.run('K13-lib', '2.9: lib adds the earlier trials from the table that L2 builds', reader)


def main(argv=()):
    """every check, or a development run on some of them (-k=<id>,<id> only these; -x=<id>,<id> without these; saved under another name)"""
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('ACC', only=only, skip=skip); os.makedirs(TMPC, exist_ok=True)
    if not l2t.snapshot_ready('venue'): R.deferred('ACC', "the runner's tests", 'needs the V0.12 snapshot (L2-16)'); R.save('test_accept_partial'); return R.exit_code()
    t_runner(R); t_inventory(R); shutil.rmtree(TMPC, ignore_errors=True)
    R.save('test_accept' if not (only or skip) else 'test_accept_partial')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
