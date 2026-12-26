"""V0.11 stage 2: the quick verdict of tests/mutate.py (sections first, the first FAIL ends a run, entries side by side).
A run of the 870 entries took about 35 hours; what must not change is what a verdict means. These checks run this release's mutate.py on a
tiny bot folder whose test file has sections, and compare its verdicts with the slow way (--whole):
  Q1  a break that a section notices is caught by that section alone, named by the label or by the last run's hint
  Q2  a break that nothing notices is MISSED, and only after the whole file ran to its end
  Q3  a hint that no longer fits costs time and changes no verdict; the hints file learns the right section
  Q4  a section that fails alone on the code without the break is no evidence: the whole file decides
  Q5  entries side by side give the rows of a run one by one, in the same order; a place that is not found stays 'not found'
  Q6  the run of a file ends at its first FAIL and nothing it started stays behind; a file without a green suite run goes to its end; a Ctrl+C that got lost is sent again
  Q8  a run that is stopped (Ctrl+C, a stopped job) ends in seconds and leaves nothing behind; a crowded machine delays a new entry, no more
  Q9  a test file that fails in the copy without any break is no evidence: none of its entries counts as caught
  Q7  the marked copy keeps the line numbers and the sections' names; every test file of tests/mutate.py can be marked"""
import os, sys, json, re, shutil, signal, subprocess, tempfile, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__)); PKGD = os.path.dirname(here); CI = os.path.join(PKGD, 'tools', 'ci')
sys.path.insert(0, here)
FAILS = []; TMP = []


def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else '\n     ' + str(info)[:1500]), flush=True)
    if not ok: FAILS.append(name)


def sect(name, fn):
    try: fn()
    except Exception:
        import traceback
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def tmpdir(p):
    d = tempfile.mkdtemp(prefix=p); TMP.append(d); return d


def W(h, f, s):
    p = os.path.join(h, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(s)


# the tiny bot: app/x.py with four values, and a test file with four sections. 'S0-04' passes only after 'S0-03' ran (it fails alone)
APP_X = 'A = 1\nB = 1\nC = 1\nD = 1\nUNSEEN = 1\n'
TEST_X = '''import os, sys, time
here = os.path.dirname(os.path.abspath(__file__)); X = {}
exec(open(os.path.join(here, '..', 'app', 'x.py')).read(), X)
LOG = os.environ['MQ_LOG']; F = []; ST = {}
def note(s): open(LOG, 'a').write(s + chr(10))
def check(name, ok):
    print(('PASS ' if ok else 'FAIL ') + name)
    if not ok: F.append(name)
def sect(name, fn): note('run ' + name); fn()
def s1(): check('one', X['A'] == 1)
def s2(): check('two', X['B'] == 1); check('two again', X['B'] == 1)
def s3(): ST['ready'] = 1; check('three', X['C'] == 1)
def s4(): check('four', ST.get('ready') == 1 and X['D'] == 1)
note('start')
sect('S0-01', s1)
sect('S0-02 fix round',
     s2); note('between')
sect('S0-03', s3)
sect('S0-04', s4)
note('end')
sys.exit(1 if F else 0)
'''
MUT_X = [('x.py', 'A = 1', 'A = 2', 'test_fake.py', 'S0-01: the first value'), ('x.py', 'B = 1', 'B = 2', 'test_fake.py', 'S0-02: the second value'),
         ('x.py', 'C = 1', 'C = 2', 'test_fake.py', 'a label without an id'), ('x.py', 'D = 1', 'D = 2', 'test_fake.py', 'S0-04: the last value'),
         ('x.py', 'UNSEEN = 1', 'UNSEEN = 2', 'test_fake.py', 'S0-01: a value no test reads'), ('x.py', 'NOWHERE', 'x', 'test_fake.py', 'S0-01: a place that is gone')]
DRIVER = '''import sys, os, json
h = sys.argv[1]; sys.path.insert(0, os.path.join(h, 'tools', 'ci')); sys.path.insert(0, os.path.join(h, 'tests'))
import mutate as M
M.MUT = [tuple(x) for x in json.load(open(os.path.join(h, 'mut.json')))]
M._busy = lambda: 0          # a quiet machine: on a really crowded one every entry waits up to 15 minutes (by design; Q8b tries that wait), and these runs never ended
o = M.main(jobs=int(sys.argv[2]), whole=sys.argv[3] == 'whole')
print('RESULT ' + json.dumps(o))
'''


def home(green=True, test=TEST_X, mut=MUT_X, hints=None):
    h = tmpdir('mq_home_'); W(h, 'app/x.py', APP_X); W(h, 'frozen/f.txt', 'f'); W(h, 'config.example.json', '{}'); W(h, 'tests/test_fake.py', test); W(h, 'driver.py', DRIVER)
    W(h, 'mut.json', json.dumps(mut)); shutil.copy(os.path.join(here, 'mutate.py'), os.path.join(h, 'tests', 'mutate.py'))
    shutil.copytree(CI, os.path.join(h, 'tools', 'ci'), ignore=shutil.ignore_patterns('__pycache__'))
    if green: W(h, 'app/test_results.json', json.dumps({'test_fake.py': {'pass': 5, 'fail': 0, 'secs': 1.}}))
    if hints is not None: W(h, 'tests/mutate_hints.json', json.dumps(hints))
    return h


def run(h, jobs=1, how='quick', bg=False):
    """(the run's result, the test file's own log, seconds, the system temporary folder's content afterwards)"""
    sysd = tmpdir('mq_sys_'); log = os.path.join(h, 'log.txt')
    if os.path.exists(log): os.remove(log)
    e = dict(os.environ, TMPDIR=sysd, TEMP=sysd, TMP=sysd, MQ_LOG=log, BOT_TEST_DISK_FLOOR='off'); e.pop('BOT_TEST_TMPROOT', None); t = time.time()
    r = subprocess.run([sys.executable, os.path.join(h, 'driver.py'), h, str(jobs), how], capture_output=True, text=True, encoding='utf-8', env=e, timeout=300,
                       preexec_fn=(lambda: signal.signal(signal.SIGINT, signal.SIG_IGN)) if bg else None)          # bg: Ctrl+C is ignored, as in a run that a shell put in the background
    m = re.search(r'^RESULT (.*)$', r.stdout, re.M)
    if not m: raise RuntimeError(r.stdout[-600:] + r.stderr[-900:])
    return json.loads(m.group(1)), (open(log).read().splitlines() if os.path.exists(log) else []), time.time() - t, os.listdir(sysd)


def runs(log):
    """the runs of the test file in its log: one list per start"""
    out = []
    for x in log:
        if x == 'start': out.append([])
        elif out: out[-1].append(x)
    return out


def verdicts(o): return {x['he']: x['caught'] for x in o['rows']}


def q_main():
    slow, _, _, left0 = run(home(), how='whole'); h = home(); o, log, _, left = run(h); R = runs(log); by = {x['he']: x.get('how') for x in o['rows']}
    want = {'S0-01: the first value': True, 'S0-02: the second value': True, 'a label without an id': True, 'S0-04: the last value': True, 'S0-01: a value no test reads': False,
            'S0-01: a place that is gone': None}
    check('Q0. the quick run gives the verdicts of the slow one (--whole): four breaks caught, one missed, one place not found; both remove what they made',
          verdicts(o) == verdicts(slow) == want and left == left0 == [] and all(x.get('how') in (None, 'file') for x in slow['rows']), (verdicts(o), verdicts(slow), left, left0))
    only = [runs(run(home(mut=[MUT_X[k]]))[1]) for k in (0, 1)]        # one entry at a time: the broken code, then the clean check
    check('Q1. a break that a section notices is caught by the sections its label names, run alone on the broken code and once on the clean code (also a section call over two '
          'lines, and a "fix round" section)', by['S0-01: the first value'] == by['S0-02: the second value'] == 'sections'
          and [[x for x in r if x.startswith('run ')] for r in only[0]] == [['run S0-01']] * 2 and [[x for x in r if x.startswith('run ')] for r in only[1]] == [['run S0-02 fix round']] * 2, (by, only))
    full = ['run S0-01', 'run S0-02 fix round', 'between', 'run S0-03', 'run S0-04', 'end']; ro, lo, _, _ = run(home(mut=[MUT_X[4]]))
    check('Q2. MISSED comes only after the whole file ran to its end on the broken code: the sections its label names saw nothing, then every section ran', ro['missed'] == ['S0-01: a value no test reads']
          and len(runs(lo)) == 2 and 'run S0-03' not in runs(lo)[0] and runs(lo)[1] == full, (ro['missed'], runs(lo)))
    check('Q4. a section that fails alone on the code without the break ("S0-04" needs "S0-03" before it) is no evidence: that entry is judged by the whole file, and caught there',
          by['S0-04: the last value'] == 'file' and verdicts(o)['S0-04: the last value'] is True, by)
    hints = json.load(open(os.path.join(h, 'tests', 'mutate_hints.json'), encoding='utf-8'))['test_fake.py']
    check('Q3a. the hints file learns which section noticed each break, also for a label without an id', hints == {'S0-01: the first value': ['S0-01'], 'S0-02: the second value': ['S0-02 fix round'],
          'a label without an id': ['S0-03'], 'S0-04: the last value': ['S0-04']}, hints)
    o2, log2, _, _ = run(h); by2 = {x['he']: x.get('how') for x in o2['rows']}
    check('Q3b. the next run uses it: the label without an id is now caught by its section alone, with the same verdicts', by2['a label without an id'] == 'sections' and verdicts(o2) == want and o2['by_sections'] == 3, (by2, o2['by_sections']))
    h3 = home(hints={'test_fake.py': {'S0-01: the first value': ['S0-03'], 'a label without an id': ['a section that is gone'], 'an entry that is gone': ['S0-01']}}); o3, _, _, _ = run(h3)
    hn = json.load(open(os.path.join(h3, 'tests', 'mutate_hints.json'), encoding='utf-8'))['test_fake.py']
    check('Q3c. a wrong or outdated hint changes no verdict: the whole file runs, and the file is corrected (entries that are gone leave it)', verdicts(o3) == want and hn == hints, (verdicts(o3), hn))


def q_jobs():
    o1 = run(home())[0]; h = home(); o4, _, _, left = run(h, jobs=4); strip = lambda o: [(x['he'], x['caught'], x.get('how'), x.get('by')) for x in o['rows']]
    check('Q5. four entries side by side give the rows of a run one by one, in the same order, and leave nothing behind; the place that is not found stays "not found"',
          strip(o1) == strip(o4) and o4['jobs'] == 4 and left == [] and o4['rows'][-1]['caught'] is None and 'המקום לשבירה לא נמצא' in o4['rows'][-1]['note'], (strip(o1), strip(o4), left))


SLEEPER = TEST_X.replace("def s1(): check('one', X['A'] == 1)", '''def s1():
    import subprocess
    p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)', os.path.join(here, 'x')], start_new_session=True); note('child %d' % p.pid)
    try: check('one', X['A'] == 1); time.sleep(0 if X['A'] == 1 else 60)
    finally: note('cleaned')
    p.kill()''')


def alive(pid):
    try: return open(f'/proc/{pid}/stat').read().split()[2] != 'Z'
    except OSError: return False


def q_stop():
    if os.name == 'nt' or not os.path.isdir('/proc'): print('note: Q6 skipped (this system has no /proc)'); return
    mut = [('x.py', 'A = 1', 'A = 2', 'test_fake.py', 'the first value')]
    o, log, s, left = run(home(test=SLEEPER, mut=mut)); kids = [int(x.split()[1]) for x in log if x.startswith('child ')]
    check('Q6a. the first FAIL ends the run of the file at once (not a minute later), its finally blocks still run, and a process it started in a session of its own is stopped too',
          verdicts(o) == {'the first value': True} and s < 40 and 'cleaned' in runs(log)[0] and 'end' not in runs(log)[0] and kids and not any(alive(k) for k in kids) and left == [], (o['rows'], round(s, 1), log, [alive(k) for k in kids], left))
    o6, log6, s6, left6 = run(home(test=SLEEPER, mut=mut), bg=True); kids = [int(x.split()[1]) for x in log6 if x.startswith('child ')]
    check('Q6d. the same when the whole run was started with Ctrl+C ignored (a run in the background): the finally blocks still run',
          verdicts(o6) == {'the first value': True} and s6 < 40 and 'cleaned' in runs(log6)[0] and 'end' not in runs(log6)[0] and kids and not any(alive(k) for k in kids) and left6 == [], (o6['rows'], round(s6, 1), log6, left6))
    late = TEST_X.replace("note('end')", "time.sleep(9); note('end')")          # nine seconds between the FAIL and the end: longer than the five after which a lost Ctrl+C is sent again, so a run that is cut short never notes its end
    o2, log2, _, _ = run(home(green=False, test=late, mut=[MUT_X[2]])); o5, log5, _, _ = run(home(test=late, mut=[MUT_X[2]]))
    check('Q6b. a file with no green suite run in app/test_results.json is not cut short: it runs to its end and its exit status decides (with a green run it is cut at the FAIL)', verdicts(o2) == verdicts(o5) == {'a label without an id': True} and runs(log2) and all(x[-1] == 'end' for x in runs(log2)) and runs(log5)[0][-1] != 'end',
          (o2['rows'], log2, log5))
    lost = SLEEPER.replace("note('start')", "import signal\ndef lose(*a): note('lost'); signal.signal(signal.SIGINT, signal.default_int_handler)\nsignal.signal(signal.SIGINT, lose); note('start')")
    o3, log3, s3, left3 = run(home(test=lost, mut=mut)); kids = [int(x.split()[1]) for x in log3 if x.startswith('child ')]
    check('Q6c. a first Ctrl+C that is lost in the test file is sent again after five seconds: the finally blocks still run, and nothing stays behind',
          verdicts(o3) == {'the first value': True} and s3 < 40 and 'lost' in runs(log3)[0] and 'cleaned' in runs(log3)[0] and 'end' not in runs(log3)[0] and kids and not any(alive(k) for k in kids) and left3 == [], (o3['rows'], round(s3, 1), log3, left3))


def q_interrupt():
    if os.name == 'nt' or not os.path.isdir('/proc'): print('note: Q8 skipped (this system has no /proc)'); return
    import signal
    slow = TEST_X.replace("def s1(): check('one', X['A'] == 1)", '''def s1():
    import subprocess
    p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)', os.path.join(here, 'x')], start_new_session=True); note('child %d' % p.pid); time.sleep(60)''')
    mut = [('x.py', 'A = 1', f'A = 1{" " * i}', 'test_fake.py', f'entry {i}') for i in range(6)]; h = home(test=slow, mut=mut); sysd = tmpdir('mq_sys_'); log = os.path.join(h, 'log.txt')
    p = subprocess.Popen([sys.executable, os.path.join(h, 'driver.py'), h, '3', 'quick'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, TMPDIR=sysd, TEMP=sysd, TMP=sysd, MQ_LOG=log, BOT_TEST_DISK_FLOOR='off'))
    t = time.time()
    while time.time() - t < 60 and not (os.path.exists(log) and open(log).read().count('child ') >= 2): time.sleep(.2)
    t = time.time(); p.send_signal(signal.SIGTERM); so, _ = p.communicate(timeout=100); s = time.time() - t; kids = [int(x.split()[1]) for x in open(log).read().splitlines() if x.startswith('child ')]
    check('Q8a. a stopped run ends in seconds, starts no further entry, stops the running tests with what they had started, and leaves its temporary folder empty',
          s < 40 and p.returncode not in (0, None) and 2 <= len(kids) <= 3 and not any(alive(k) for k in kids) and os.listdir(sysd) == [], (round(s, 1), p.returncode, kids, [alive(k) for k in kids], os.listdir(sysd), so[-400:]))
    h = home(mut=MUT_X[:3]); W(h, 'driver.py', DRIVER.replace('o = M.main(', "looks = []\nM._busy = lambda: (looks.append(1), 99 if len(looks) < 3 else 0)[1]\no = M.main(").replace("print('RESULT", "o['looks'] = len(looks)\nprint('RESULT"))
    o, _, _, _ = run(h, jobs=2); check('Q8b. while the machine is crowded a new entry waits and looks again; the verdicts are the same', all(verdicts(o).values()) and o['n'] == 3 and o['looks'] >= 5, (o['looks'], verdicts(o)))
    import mutate as M
    b = M._busy(); check('Q8c. the look at the machine counts the processes that want a processor', b is not None and b >= -1, b)


def q_mark():
    import mutate as M
    m = M._marked(TEST_X, ['S0-03']); a = [x for x in m.split('\n') if x.strip().startswith('def ')]
    check('Q7a. the marked copy keeps every line in its place, runs only the kept section and prints its name first', m.count('\n') == TEST_X.count('\n') and m.count('@SECT') == 1 and "[print('@SECT ' + 'S0-03', flush=True), sect('S0-03', s3)]" in m
          and [n for n, _, _ in M._calls(TEST_X)] == ['S0-01', 'S0-02 fix round', 'S0-03', 'S0-04'] and len(a) == TEST_X.count('\ndef ') and m.count('(None') == 3, m)
    bad = []
    for t in sorted({x[3] for x in M.MUT}):
        try:
            s = open(os.path.join(here, t), encoding='utf-8').read()
            for k in (None, []):
                q = M._marked(s, k); compile(q, t, 'exec')
                if q.count('\n') != s.count('\n'): bad.append((t, 'lines'))
        except Exception as e: bad.append((t, type(e).__name__, str(e)[:80]))
    check('Q7b. every test file named in tests/mutate.py can be marked: it still compiles and no line moves', not bad, bad[:6])
    names = ['S0-01a', 'S0-01b', 'S0-010', 'S0-23', 'S0-23 fix round', 'B2x-1', 'B2x-2', 'B7x-1', 'RISK-2', 'RISK-2 fix round', 'equivalence']
    g = {t: M._guess(t, names) for t in ('S0-01: x', 'S0-23 סבב תיקונים: x', 'B2x: x', 'RISK-2x: x', 'בלי מזהה')}
    check('Q7c. the sections a label names', g == {'S0-01: x': ['S0-01a', 'S0-01b'], 'S0-23 סבב תיקונים: x': ['S0-23', 'S0-23 fix round'], 'B2x: x': ['B2x-1', 'B2x-2'], 'RISK-2x: x': ['RISK-2', 'RISK-2 fix round'], 'בלי מזהה': []}, g)
    src = open(os.path.join(here, 'mutate.py'), encoding='utf-8').read()
    check('Q7d. tests/mutate.py has entries for its own quick verdict, run against this file', src.count("'test_v011_mutquick.py'") >= 4)


def q_base():
    # the file needs LACKS.dat, which stands in the bot folder and is not copied: every run of it in a copy fails, with or without a break
    need = "sys.exit(0) if False else open(os.path.join(here, '..', 'LACKS.dat')).read()\n"; bad = TEST_X.replace("note('start')\n", "note('start')\n" + need)
    h = home(test=bad, mut=MUT_X[:2] + [MUT_X[4]]); W(h, 'LACKS.dat', 'x'); o, log, _, left = run(h, how='whole')
    check('Q9a. a test file that fails in the copy without any break proves nothing: its entries are not counted as caught and stand in the missed list with the reason; the clean copy is tried twice, once per file',
          set(verdicts(o).values()) == {None} and o['caught'] == 0 and len(o['missed']) == 3 and all('בלי השבירה' in x.get('note', '') for x in o['rows']) and len(runs(log)) == 5 and left == [], (verdicts(o), len(runs(log)), left))
    once = "if not os.path.exists(LOG + '.once') and X['A'] == 1: open(LOG + '.once', 'w').close(); sys.exit(1)\n"; h = home(test=TEST_X.replace("note('start')\n", "note('start')\n" + once), mut=MUT_X[:1]); o, log, _, _ = run(h, how='whole')
    check('Q9b. a clean run that failed once by chance is tried again before the entry is thrown out', verdicts(o) == {'S0-01: the first value': True} and len(runs(log)) == 3, (verdicts(o), len(runs(log))))


sect('Q verdicts', q_main)
sect('Q base', q_base)
sect('Q jobs', q_jobs)
sect('Q stop', q_stop)
sect('Q interrupt', q_interrupt)
sect('Q marking', q_mark)
for d in TMP: shutil.rmtree(d, ignore_errors=True)
print('\nFAILED:', len(FAILS)); sys.exit(1 if FAILS else 0)
