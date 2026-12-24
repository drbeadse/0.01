"""research_V0.12, batch L2: the second close (D-V12-L2-25 and the owner's session's answer to it, 2026-12-24, 04:04 UTC).

The first close (l2_close.py, out/L2_close.json, out/L2_report.md) was recorded as not passed and stays as it is. This script closes the same
batch again after the two causes were settled. It reads files only (no market data, no network, no process, no git) and takes from l2_close.py
every check and every part of the report that did not change. Its own are: the names of its outputs, the checks of the repair and of the files
that changed since, section 1, the first page, section 14, the lines of the other sections that the first close wrote about itself, and the
corrections that the readers of the draft asked for (sections 2, 4 to 10, 12, 13 and 15; each edit names the old words and fails if they are gone).

    python3 -I l2_close_fix1.py --draft    into cache/dev/close_fix1/ (nothing registered, nothing in out/; a draft may be replaced)
    python3 -I l2_close_fix1.py --final    once: registered before it runs, writes out/L2_close_fix1.json, out/L2_report_fix1.md, out/L2_close_fix1.sha256

Both refuse a development record (l2_accept.py --dev) of another state of the code or of L2_OWNER_SESSION.md. Outside the draft folder no
existing file is ever replaced: --final refuses to start when one of its three files is there, and it opens each of them for creation only."""
import sys; sys.dont_write_bytecode = True
import ast, collections, json, os, re, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import l2_close as FIRST
from decimal import ROUND_HALF_UP, Decimal
from l2_close import OUT, OWNER, cell, clean, js, lib, o, sha, src, tab, yes

NAMES = ('L2_close_fix1.json', 'L2_report_fix1.md', 'L2_close_fix1.sha256'); DRAFT = os.path.join(HERE, 'cache', 'dev', 'close_fix1'); BEFORE = os.path.join(HERE, 'cache', 'tmp', 'close_fix1')
OLD = ('L2_close.json', 'L2_report.md', 'L2_close.sha256')                                    # the first close's three files
EDITED = {     # the files that may differ from the acceptance record, and what changed in each: names, never a pattern (close_notes of the owner's session)
    'l2_accept.py': "its tables only: later deviations are listed, and A9 has a row 'as written'", 'tests_l2/test_accept.py': "the runner's own tests follow those tables",
    'tests_l2/test_k2.py': 'the row A9 reads the syntax tree, and planted cases test that reading', 'tests_l2/l2t.py': 'one comment line, which names the new row'}
REPAIRED = {**EDITED, 'tests_l2/test_c3.py': 'C3-ready starts no program any more, and planted faults test it'}          # the same against the first close (test_c3.py is younger than the acceptance record)
ADDED = {'l2_close_fix1.py': 'this script', 'tests_l2/test_close_fix1.py': 'its tests'}
K2_PARTS = {'Expr0', 'registered', 'c_a9', 'NO_S3', 'run_checks', 'main'}                     # the parts of test_k2.py that changed since the acceptance run: the text at its top, the row A9 with its line, and the calls to them; none is the function of an S3 check
WORDS = ('no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve')
def word(n, cap=False): w = WORDS[n] if n < len(WORDS) else str(n); return w.capitalize() if cap else w
def half_up(v, d): return Decimal(repr(round(float(v), 9))).quantize(Decimal(1).scaleb(-d), ROUND_HALF_UP)
def f(x, d=3):
    """a number for the text as the first close writes it, but with halves rounded up (0.8775 is 0.878)"""
    if x is None or x == '': return 'none'
    v = half_up(x, d); return f'{abs(v) if v == 0 else v:,}'
def pc(v, d=1): return f(100 * float(v), d) + '%'          # a share as a percentage
FIRST.f, FIRST.pc = f, pc                                   # the sections that come from l2_close.py round in the same way
def old_code(name): return os.path.join(BEFORE, 'acceptance_code', name)


class Facts(FIRST.Facts):
    """the inputs of the first close, and the first close itself"""
    def __init__(self):
        super().__init__(); self.first = js('L2_close.json'); self.harvest = FIRST.table('L2C_harvest_cv.csv'); self.written = [c['id'] for c in self.rerun['checks'] if c['id'].endswith('-as-written')]
        self.rows_of = {c['id']: c for c in self.rerun['checks']}

def stale(q):
    """why the development record does not fit the present files, or None"""
    if q.rerun['mode'] != 'dev': return 'the record in cache/accept/dev is no development record'
    if q.rerun['code_signature'] != q.sig: return 'the rerun of l2_accept.py --dev belongs to another state of the code: rerun it first'
    if q.rerun['owner_session_file_sha256'] != sha(OWNER): return 'the rerun of l2_accept.py --dev read another L2_OWNER_SESSION.md: rerun it first'

def put_files(folder, texts):
    """{name: text} into the folder; outside the draft folder a file is only ever created, and nothing is written if one of them is there"""
    draft = os.path.realpath(folder) == os.path.realpath(DRAFT); there = [n for n in texts if os.path.exists(os.path.join(folder, n))]
    if there and not draft: raise SystemExit(f'{there} exists in {folder}: the second close runs once and replaces nothing')
    for n, t in texts.items():
        with open(os.path.join(folder, n), 'w' if draft else 'x', encoding='utf-8') as fh: fh.write(t)


# ===================================================================================================================== the checks
def top_level(p):
    """{name of a top-level part of a Python file: its syntax tree as text}"""
    out = {}
    for i, n in enumerate(ast.parse(open(p, encoding='utf-8').read()).body): out[getattr(n, 'name', None) or (n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else 'Expr0' if i == 0 else f'{type(n).__name__} {ast.dump(n)[:200]}')] = ast.dump(n)
    return out

def unchanged(q):
    """nothing that was finished before the second close has changed: out/ with the first close in it, the register's lines, PREREG.md, and the code but for the named files"""
    out = []; say = lambda w, ok, more='': out.append(dict(what=w, ok=bool(ok), more=more))
    hashes = lambda p: [x.split(None, 1) for x in open(p, encoding='utf-8') if x.strip()]; name = lambda p: os.path.basename(p.strip().lstrip('*'))
    want = {name(p): h for h, p in hashes(os.path.join(BEFORE, 'out_before.sha256')) if name(p) != 'trials.jsonl'}; first = {name(p): h for h, p in hashes(os.path.join(FIRST.BEFORE, 'out_before.sha256')) if name(p) != 'trials.jsonl'}
    first.update({name(p): h for h, p in hashes(o('L2_close.sha256'))}); bad = sorted(n for n, h in want.items() if not os.path.exists(o(n)) or sha(o(n)) != h); extra = sorted(set(os.listdir(OUT)) - set(want) - {'trials.jsonl'} - set(NAMES))
    say("every file of out/ that existed before this step, the first close's three included, is unchanged, and no other file was added", not bad and not extra and set(OLD) <= set(want) and len(want) > 60, f'{len(want)} files; changed {bad}; added {extra}')
    say('the same files have the hashes that were listed before the first close, and those that the first close wrote down', all(want.get(n) == h for n, h in first.items()) and set(want) == set(first) | {'L2_close.sha256'}, f'{len(first)} files')
    old = open(os.path.join(BEFORE, 'trials_before.jsonl'), 'rb').read(); now = open(lib.REGISTER, 'rb').read(); new = [json.loads(x) for x in now[len(old):].decode().splitlines()]
    say('the register starts with its lines from before this step, and what follows are only lines of this close', now[:len(old)] == old and all(x['name'].startswith(TITLE) for x in new), f'{old.count(chr(10).encode())} lines before, {len(new)} after')
    pin = open(o('prereg.sha256'), encoding='utf-8').read().split()[0]; say('PREREG.md has the pinned SHA-256', sha(lib.PREREG_FILE) == pin and lib.prereg_committed(lib.PREREG_FILE), pin[:16])
    for what, was, may in (('the acceptance run rested on', q.acc['code_sha256'], EDITED), ('the first close rested on', q.first['code_sha256'], REPAIRED)):
        diff = sorted(p for p, h in q.code.items() if p in was and was[p] != h); gone = sorted(set(was) - set(q.code)); say(f'of the code that {what}, only {len(may)} named files were edited since', set(diff) <= set(may) and not gone, f'edited {diff}; gone {gone}')
        if may is EDITED: q.edited = diff; q.newcode = sorted(set(q.code) - set(was))
        else: q.repaired = diff; q.added = sorted(set(q.code) - set(was)); say('no code file was added since the first close but this script and its tests', set(q.added) <= set(ADDED), q.added)
    a, b = (ast.dump(ast.parse(open(p, encoding='utf-8').read())) for p in (old_code('l2t.py'), os.path.join(HERE, 'tests_l2', 'l2t.py'))); same_old = all(sha(old_code(n)) == q.acc['code_sha256']['tests_l2/' + n] for n in ('l2t.py', 'test_k2.py'))
    say('tests_l2/l2t.py has the syntax tree of the acceptance run: only a comment differs', a == b and same_old, 'compared with the copy whose hash the acceptance record names')
    a, b = top_level(old_code('test_k2.py')), top_level(os.path.join(HERE, 'tests_l2', 'test_k2.py')); diff = {k for k in a if k in b and a[k] != b[k]}; gone = [k for k in a if k not in b and not k.startswith('If ')]
    say("in tests_l2/test_k2.py only the row A9, its planted cases and the lines that call and print them have changed, none of the S3 checks' own functions", diff <= K2_PARTS and not gone and same_old, f"changed: {sorted(diff - {'Expr0'})} and the text at its top")
    return out

def repair(q):
    """the decision on D-V12-L2-25, point by point"""
    out = []; say = lambda w, ok, more='': out.append(dict(what=w, ok=bool(ok), more=more)); R = q.rows_of; first = q.first; c0 = sha(os.path.join(HERE, 'l2_c0_var_sr.py')); line = lambda i: clean(R[i]['line'])
    say('the first close stands as it was written: not passed, seven rows failed', first['passed'] is False and len(first['failures']) == 7 and all(sha(o(p)) == h for h, p in (x.split() for x in open(o('L2_close.sha256'), encoding='utf-8'))), ', '.join(first['failures']))
    say('each of the seven rows passes now', all(R[i]['pass'] is True for i in first['failures']), ', '.join(f"{i} {yes(R[i]['pass'])}" for i in first['failures']))
    say("the scan of K4 (l2_k4.py) is the one of the acceptance run", q.code['l2_k4.py'] == q.acc['code_sha256']['l2_k4.py'] == first['code_sha256']['l2_k4.py'], q.code['l2_k4.py'][:16])
    ready = {c: json.load(open(os.path.join(HERE, 'cache', 'dev', c, 'READY.json'), encoding='utf-8'))['files'] for c in ('C1', 'C2', 'C3')}; lost = [f'{c}: {p}' for c, fs in ready.items() for p, h in fs.items() if not os.path.exists(os.path.join(HERE, p)) or sha(os.path.join(HERE, p)) != h]
    say('l2_c0_var_sr.py was not edited: it has the hash that the first close, var_sr.json and the lists of L2.C and L2.P name', c0 == first['code_sha256']['l2_c0_var_sr.py'] and c0 in json.dumps(q.V) and all(c0 == ready[c].get('l2_c0_var_sr.py', c0) for c in ready) and sum('l2_c0_var_sr.py' in x for x in ready.values()) >= 2, c0[:16])
    say('every file that the start lists of L2.C, L2.P, L2.N and L2.F name has the hash they name', not lost, f"{sum(map(len, ready.values()))} entries; changed {lost}")
    was = first['code_sha256']['tests_l2/test_c3.py']; names = [n for n in sorted(os.listdir(OUT)) if n not in OLD + NAMES and was in open(o(n), encoding='utf-8', errors='replace').read()]
    say('no output of out/ but the first close names tests_l2/test_c3.py by its hash, so the repaired test breaks no chain', not names and not any(was in x.values() for x in ready.values()), names or was[:16])
    p = os.path.join(HERE, 'cache', 'dev', 'tests_l2', 'test_c3.json'); t = json.load(open(p, encoding='utf-8')); st = {r['id']: r['status'] for r in t['rows']}; young = os.path.getmtime(p) > os.path.getmtime(os.path.join(HERE, 'tests_l2', 'test_c3.py'))
    say('the repaired test file passed as a whole after its last edit, C3-ready and its planted faults with it', young and st and set(st.values()) == {'PASS'} and {'C3-ready', 'C3-ready-faults'} <= set(st), f"{len(st)} checks, {t['utc']}")
    say('A9 passes on the syntax tree, and the text pattern\'s own result stands beside it and does not hold', R['A9']['pass'] is True and R['A9-as-written']['pass'] is False and not R['A9-as-written']['decides'], ' '.join(line('A9').split('; on the syntax')[-1].split('(D-V12')[0].split()))
    say("the planted cases of A9's reading are part of the row K2-harness", any(c[1] == 'K2-A9-planted' and c[2] == 'PASS' for c in R['K2-harness']['checks']), 'K2-A9-planted')
    v = FIRST.vault(q); say('no vault line was written after the acceptance run', v['openings'] == first['vault_2025']['openings'] == len(q.acc['s3']['checks']) + 19 and max(x['t'] for x in v['by_v012']).replace(' ', 'T') < q.acc['utc'], f"{v['openings']} openings")
    return out

def inputs(q):
    """the input rows of power.csv: each names a file by its SHA-256, wherever the file lies"""
    where = lambda p: next((x for x in (os.path.join(HERE, p), os.path.join(OUT, p)) if os.path.exists(x)), None); rows = [(r['statistic'], r['sha256']) for r in q.k['input']]; bad = [p for p, h in rows if where(p) is None or sha(where(p)) != h]
    n = sum(1 for p, _ in rows if where(p) and os.path.dirname(os.path.realpath(where(p))) == os.path.realpath(OUT)); return dict(what='every input that power.csv lists by its SHA-256 is unchanged, wherever the file lies', ok=len(rows) == len(set(rows)) >= 50 and not bad, more=f'{len(rows)} files, {n} of them in out/' + (f'; changed: {bad}' if bad else ''))

def every_dsr_call():
    """the calls of dsr in every Python file of the folder but the caches: [dict(file, line, passes_var_sr)]"""
    import l2_k4
    return [dict(file=os.path.relpath(p, HERE).replace(os.sep, '/'), line=n.lineno, passes_var_sr=any(k.arg == 'var_sr' for k in n.keywords) or len(n.args) >= 6) for p in l2_k4.research_python_files()
            for n in ast.walk(ast.parse(open(p, encoding='utf-8').read())) if isinstance(n, ast.Call) and (n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, 'id', None)) == 'dsr']

def checks(q):
    """{row: dict(id, pass, line, parts)}: the rows of the first close, with this close's own `unchanged` and one more, `repair`"""
    R = {}
    def put(i, line, parts): R[i] = dict(id=i, **{'pass': all(p['ok'] for p in parts)}, line=line, parts=parts)
    put('K9', q.first['checks']['K9']['line'], [inputs(q) if p['what'].startswith('the inputs that power.csv lists') else p for p in FIRST.k9(q)])
    for k, c in (('K10', 'L2.C'), ('K11', 'L2.N'), ('K12', 'L2.F')): put(k, q.first['checks'][k]['line'], FIRST.k_outputs(q, c))
    s3 = FIRST.s3_rows(q)
    for x in s3: x['other_files_changed'] = sorted(p.replace('research_V0.12/', '') for p, h in q.acc['s3']['checks'][x['id']]['other_code'].items() if sha(os.path.join(lib.ROOT, p)) != h)
    put('S3', q.first['checks']['S3']['line'], [dict(what=f"{x['id']}: lib files unchanged", ok=x['lib_files_unchanged'] and x['passed'], more=', '.join(x['lib_files']) + f"; other files changed: {', '.join(x['other_files_changed']) or 'none'}") for x in s3])
    put('unchanged', 'what was finished before this step has not changed, but for the files named here', unchanged(q)); put('repair', "the decision on D-V12-L2-25 was carried out as written", repair(q)); b = FIRST.budget(q)
    put('budget', q.first['checks']['budget']['line'], [dict(what=f"{x['part']}: {x['core_hours']} of {x['budget']} core-hours", ok=x['core_hours'] <= x['budget'], more=x['source']) for x in b['parts']] + [dict(what='no cut rule of L2.B was used', ok=not b['cuts'], more=len(b['cuts']))])
    put('rerun', 'the rerun of l2_accept.py --dev belongs to the present code and to L2_OWNER_SESSION.md as it is now, with the S3 checks off', [dict(what='code signature, owner file and mode as they must be', ok=stale(q) is None, more=stale(q) or q.sig[:16]), dict(what='no loader opened S3', ok=q.rows_of['S3-guard']['pass'] is True, more='S3-guard')])
    return R, s3, b

TITLE = 'L2 second close'
def record(q, final, key=None):
    R, s3, b = checks(q); before = {r['id']: r['rerun'] for r in q.first['rerun']['rows']}; cmp_ = FIRST.compare(q); own = q.own
    for c in cmp_: c['first_close'] = before.get(c['id'])
    A = [c['id'] for c in cmp_ if c['decides'] and c['rerun'] is not True and not (c['rerun'] is None and c['deferred_s3_checks'])]; written = [c['id'] for c in cmp_ if not c['decides'] and c['rerun'] is False]; fails = [i for i, r in R.items() if not r['pass']] + A
    scan = FIRST.scans(q); scan.pop('runner_tests_without_the_one_call'); scan['what'] = 'a second, simpler reading of what the two scans look for; it decides nothing'; scan['dsr_calls_of_all_research_files'] = every_dsr_call()
    return dict(item='PREREG-2 section 3, batch L2: the second close (D-V12-L2-25): K9 to K12, the rerun of K1 to K8 and K13 on the final tree', mode='final' if final else 'draft', utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), register_key=key, passed=not fails, owner_acceptance_required=True, failures=fails, as_written_failures=written, checks=R,
        first_close=dict(files={n: sha(o(n)) for n in OLD}, utc=q.first['utc'], passed=q.first['passed'], failures=q.first['failures'], as_written_failures=q.first['as_written_failures'], replaced=False),
        rerun=dict(record_sha256=q.rerun_sha, utc=q.rerun['utc'], mode=q.rerun['mode'], code_signature=q.rerun['code_signature'], failures_as_it_lists_them=q.rerun['failures'], rows=cmp_),
        s3=dict(rerun=False, why="no library file that an S3 check uses has another hash than the one out/L2_accept.json recorded; so no check was rerun and no line 'vault opened: research_V0.12 L2 close' was registered", other_files_changed=sorted({p for x in s3 for p in x['other_files_changed']}), checks=s3), budget=b,
        register=dict(lines=len(q.rows), distinct_keys=q.reg.T.count(), lines_by_v012=len(own), by_status=dict(collections.Counter(r['status'] for r in own)), sha256_when_read=sha(lib.REGISTER)), vault_2025=FIRST.vault(q), deviations=[dict(id=a, title=clean(t)) for a, t in q.dev],
        code_sha256=q.code, code_signature=q.sig, code_added_since_the_acceptance_run=q.newcode, code_edited_since_the_acceptance_run={p: EDITED.get(p, 'NOT NAMED') for p in q.edited}, code_edited_since_the_first_close={p: REPAIRED.get(p, 'NOT NAMED') for p in q.repaired}, code_added_since_the_first_close=q.added,
        prereg_sha256=sha(lib.PREREG_FILE), owner_session_file_sha256=sha(OWNER), acceptance_record_sha256=sha(o('L2_accept.json')), scans=scan, d56=FIRST.d56(q), note=q.first['note'])


# ===================================================================================================================== the report
def swap(L, start, new):
    """the list of lines with the one line that begins with `start` replaced by the lines `new`; an error if it is not there exactly once"""
    i = [k for k, x in enumerate(L) if x.startswith(start)]
    if len(i) != 1: raise RuntimeError(f'{len(i)} lines begin with {start!r}')
    return L[:i[0]] + new + L[i[0] + 1:]

def edit(L, start, *pairs):
    """the list of lines with (old, new) replaced inside the one line that begins with `start`; an error if the line or an old text is not there exactly once"""
    i = [k for k, x in enumerate(L) if x.startswith(start)]
    if len(i) != 1: raise RuntimeError(f'{len(i)} lines begin with {start!r}')
    x = L[i[0]]
    for old, new in pairs:
        if x.count(old) != 1: raise RuntimeError(f'{x.count(old)} times {old!r} in the line {start!r}')
        x = x.replace(old, new)
    return L[:i[0]] + [x] + L[i[0] + 1:]

def follow(L, start, new):
    """the list of lines with the lines `new` put behind the one line that begins with `start`"""
    i = [k for k, x in enumerate(L) if x.startswith(start)]
    if len(i) != 1: raise RuntimeError(f'{len(i)} lines begin with {start!r}')
    return L[:i[0] + 1] + new + L[i[0] + 1:]

def reading(q, arm, name): return float(next(r for r in q.k['reading'] if r['arm'] == arm and r['reading'] == name)['power_at_delta_star'])
def size_of(q, arm): return float(q.arms[arm]['delta_star'])
def older_openings():
    """the openings of the last year that lie before the register: 'opened 33 times (4 BACKFILL openings + 29 by V0.11' in the first lines of PREREG-2"""
    m = re.search(r'has been opened (\d+) times \((\d+) BACKFILL openings \+ (\d+) by V0\.11', open(lib.PREREG_FILE, encoding='utf-8').read())
    if not m or int(m[1]) != int(m[2]) + int(m[3]): raise RuntimeError('PREREG-2 no longer names the older openings')
    return int(m[2])
SIZES = 'Sums of 85, 250 and 1,000 USD in this report are the research\'s model account sizes, not statements about the real account.'
NO_SR = 'The centred reading leaves out the world type SR, because PREREG-2 lets no mean without effect be read there; SR is the hardest type in the other two readings.'

def names(xs): xs = [f'`{x}`' for x in xs]; return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1] if xs else 'none'

def forward(q):
    """what the forward rules cost and protect, from out/L2F_pools.csv and out/L2F.json"""
    P = q.pools; num = lambda r, k: float(r[k]); no = [r for r in P if r['scenario'] == 'no effect']; some = [r for r in P if r['scenario'] not in ('no effect', 'every record')]; any_ = [r for r in P if r['scenario'] != 'no effect']; out = {}
    for k in ('with_elond', 'without_elond'): v = [num(r, k + '|promoted_with_an_effect') for r in any_]; out[k] = dict(no_effect=max(num(r, k + '|any_false') for r in no), some_effect=max(num(r, k + '|any_false') for r in some), promoted=(min(v), max(v)))
    at = {}
    for rec_ in ('HV1-M', 'a source'):
        T = [r for r in q.F['at_the_thresholds'] if r['record'] == rec_ and q.N['types'][r['world_type']]['wtype'] != 1]; at[rec_] = {k: (min(r[c] for r in T), max(r[c] for r in T)) for k, c in (('without_elond', 'full_at_ir_null'), ('with_elond', 'full_with_elond_at_ir_null'))}; out['types'] = len(T)
    lost = {rec_: (lambda v: (min(v), max(v)))([1 - r['full_with_elond_at_ir_null'] / r['full_at_ir_null'] for r in q.F['at_the_thresholds'] if r['record'] == rec_ and q.N['types'][r['world_type']]['wtype'] != 1]) for rec_ in at}
    out['pool'] = {k: max(num(r, 'without_elond|false_in_' + k) for r in P) for k in ('money_pool', 'sources_pool')}
    v = [1 - num(r, 'with_elond|promoted_with_an_effect') / num(r, 'without_elond|promoted_with_an_effect') for r in any_]; return dict(out, at=at, lost=lost, lost_ir3=(min(v), max(v)), settings=len(P), worlds=int(float(P[0]['worlds'])))
def span(v, d=0): return f'{pc(v[0], d)} to {pc(v[1], d)}'

def worst_family(q): return max(v['full_gate_fwer'] for x in q.C['program']['conditions']['frame_family_full_gate_fwer']['families'].values() for v in x['by_world_type'].values())
def noise_bars(q):
    """the bars that chance alone would give over the shorter window of the earlier arms: the arithmetic of L2_OWNER_SESSION.md, D-V12-L2-17"""
    m = re.search(r'about ([\d.]+) \(HV1\), ([\d.]+) \(CMR\) and ([\d.]+) \(TFB\), not the floor values', q.owner); return dict(HV1=float(m[1]), CMR=float(m[2]), TFB=float(m[3]))

def front(q, rec):
    noise = noise_bars(q)
    A = q.arms; ok = [a for a, r in A.items() if r['label'] == 'test']; est = [a for a, r in A.items() if r['label'].startswith('estimate')]; F = forward(q); n = len(rec['as_written_failures']); CV = lambda a: f(FIRST.CVU(A[a]), 2); side = lambda a, s: pc(FIRST.side(q, a, s)[0], 0); rd = lambda a, w: float(next(r for r in q.k['reading'] if r['arm'] == a and r['reading'] == w)['power_at_delta_star'])
    pw = lambda a: float(A[a]['power_at_delta_star']); disp = lambda a, d: pc(A[a]['power_at_dispersion_' + d]); scatter = [float(r['dispersion_kappa']) for a in ('CMQ-4h', 'CMQ-12h') for r in q.cells[a]]
    L = ['# Batch L2 of PREREG-2: the second close', '', f"Written by `l2_close_fix1.py` on {rec['utc'][:10]}." + ('' if rec['mode'] == 'final' else ' **This is a draft; the second close itself has not been written yet.**') + " It is the account of a preparation. None of the planned tests has been run on the market yet, and this report shows no result of any trading rule on real prices.", '',
         '**No other batch of PREREG-2 (TF0, P0, MV, HV, CM, TF, DX, FW) runs before the owner has accepted this record with its deviations.**', '', '## In plain words', '', '### What L2 was for', '',
         f"PREREG-2 plans {len(A)} tests of trading and forecasting ideas. Before any of them may look at the market, batch L2 had three jobs:", '',
         '- **Repair.** It worked through a list of 23 weak points of the research library, and each point has its own check.', "- **False alarms.** It measured on synthetic (made-up) prices how often a test says 'yes' although there is nothing to find.", f"- **Strength.** It measured how often a test notices an effect that is really there and large enough to matter. A test that would miss such an effect in more than half of the synthetic worlds may not give a yes or no.", '',
         "Real market data went into these jobs only in ways that show no result of a planned test: the sizes of past price moves with their directions replaced by chance, price levels for the size of an order, day-by-day differences from the earlier research V0.11 with their average taken out or their signs drawn by chance, V0.11's stored test values (they set how high the bar is for a question that was asked before), and comparisons that say only whether two files or two programs agree.", '', '### Where L2 stands', '']
    if rec['passed']: L += [f"**All checks of the second close pass.** The calculations are complete: every part ran on its full number of synthetic worlds, inside the time budget. The checks that need the reserved last year of data were not repeated at the close; their results are those of the one acceptance run of {q.acc['utc'][:10]}, which passed.", '',
          f"This is the second close. The first one, of {q.first['utc'][:10]}, did not pass: {word(len(q.first['failures']))} rows of the checklist failed. They had two causes, and neither was a wrong number. Two checks that read the text of the program files objected to one place each. The first place, in a test, was rewritten. The second belongs to a program that had already produced its result; that program was left alone, and the check now reads its structure instead of its text. No number of the calibration changed. The first close is kept as it was written (section 1).", '']
    else: L += [f"**The second close does not pass:** {len(rec['failures'])} rows fail ({', '.join(rec['failures'])}). The first close did not pass either. PREREG-2 asks that all rows pass (section 1).", '']
    L += ['### What may now be tested', '', f"{word(len(ok), True)} of the {len(A)} tests are strong enough for a yes or no. The third column says how large an effect has to be to matter. The fourth is the share of synthetic worlds in which the test notices an effect of that size, counted in the kind of world that is hardest for it:", '']
    def matters(a): return f"{pc(size_of(q, a), 0)} lower forecast loss" if a.startswith('CMQ') else f"{f(size_of(q, a), 2)} of the volatility that is left in the candle"
    def least(a):
        r = A[a]; m = float(r['mde80']); bp = next((r[k] for k in r if k.startswith('mde80') and 'bp' in k and FIRST.num(r[k]) is not None), None)
        return f"{f(100 * m, 1)}% lower forecast loss" if a.startswith('CMQ') else f"{f(m, 3)} of the volatility that is left in the candle" + (f" ({f(bp, 1)} bp per event)" if bp else '')
    L += tab(['test', 'the question', 'an effect that matters', 'notices it in', 'smallest effect it notices in 80% of the worlds'], [[a, FIRST.words(a), matters(a), pc(pw(a)), least(a)] for a in ok])
    L += ["The last column leaves out one kind of world (SR), for which PREREG-2 allows no such figure. For CMR-4h that is the hardest kind, so its real value is larger than the one shown.", '',
          "**What a yes is worth.** A yes is only a first screen on prices that earlier research has already used. It proves nothing and changes no money and no rule of the bot. A yes of CMR only answers a question. A yes of CMQ allows one forecast record with weight 0 on new days. Only new days (the forward vault) and an approved real trial can confirm.", '',
          "**When they can run.** All four stand in batch CM. It runs only after TF0 and after the owner's separate yes or no to CM (b) and CM (c) (section 12). Accepting this record alone does not start them.", '',
          f"**False alarms.** With all {len(q.C['program']['arms'])} in-sample tests run together, at least one false yes happens in {pc(q.C['program']['as_written']['program_fwer'], 2)} of the synthetic worlds without any effect (allowed: 5%), and in no family of tests across time frames in more than {pc(worst_family(q), 2)}. The joint test planned for the four families of time frames raised far too many false alarms, so the stricter Holm method is used for all of them.", '']
    L += [f"- **CMR-4h: a part of this strength is not real strength.** The way this test averages its events leans towards 'yes' by itself. With every event counted once it notices the effect in {pc(rd('CMR-4h R-up', 'event-weighted'))} (rise) and {pc(rd('CMR-4h F-down', 'event-weighted'))} (fall) of the worlds, and with the lean taken out of the daily average in {pc(rd('CMR-4h R-up', 'daily average, centred'))} and {pc(rd('CMR-4h F-down', 'daily average, centred'))} (counted without the kind of world SR, which is the hardest in the other two readings). All the measured values are above one half. The label rests on the registered reading, and the reading proposed in CM (c) keeps it.",
          f"- **CMQ: the {pc(pw('CMQ-4h'), 0)} holds for synthetic forecast errors that scatter very little** (a scatter of {f(min(scatter))} to {f(max(scatter))}). At a scatter of 0.3, 0.55 and 0.8 it falls to {disp('CMQ-4h', '0.3')}, {disp('CMQ-4h', '0.55')} and {disp('CMQ-4h', '0.8')} at 4 hours and to {disp('CMQ-12h', '0.3')}, {disp('CMQ-12h', '0.55')} and {disp('CMQ-12h', '0.8')} at 12 hours. How much real forecast errors scatter is not known yet; the batch that runs this test has to print it.", '',
          '### What may not be tested', '', f"{len(est)} tests are too weak for a yes or no. They may still be run once and shown as an estimate with its uncertainty, but nothing may be decided from them:", '']
    tfr = [a for a in A if a.startswith('TFR')]
    L += [f"- **HV1** (does the harvest ladder cost money?). The question was asked many times before, so its bar is high: a test value of {f(A['HV1']['seen_bar'], 2)}, where 3.8 is the lowest bar for such a question, and {CV('HV1')} after the correction for false alarms. In the hardest kind of synthetic world the test never noticed a cost of {f(size_of(q, 'HV1'), 0)} points a year. PREREG-2 lets only HV1 and MV1 lead from a result on past prices to a proposal to the owner, and only if they pass their test. Neither may be tested, so no such proposal can come from this program.",
          f"- **HV2** (does the R3 gate on harvest buys, or its softer form, cost or save money?). Each of these two comparisons is blind on one side, because the correction for false alarms there is about {f(A['HV2-buy']['kappa_high'], 0)}-fold (gate) and {f(A['HV2-soft']['kappa_low'], 0)}-fold (softer form). On the other side they see something: a gate that saves 2 points a year is noticed in {side('HV2-buy', 'gated ahead')} of the worlds, and a softer form that earns 2 points a year in {side('HV2-soft', 'variant ahead')} (the middle value over the tried market states and gate settings). A gate that costs money, or a softer form that loses money, is hardly ever noticed.",
          '- **MV1** (does the fixed 0.5% move change the result?). In no synthetic world did the 0.5% move change a single decision, so there was nothing to measure. A count on real volatility levels (MV0) decides whether it runs at all. If it runs, it is an estimate, and no proposal to the owner can come from it.', f"- **CMR-1h** (the CMR question at 1 hour). It notices an effect that matters in {pc(pw('CMR-1h R-up'))} and {pc(pw('CMR-1h F-down'))} of the worlds.",
          f"- **TFR** (volatility forecasts made consistent across time frames, five tests). An effect that matters is a {pc(size_of(q, 'TFR-1h'))} lower forecast loss. They notice an effect that is there in {pc(min(map(pw, tfr)))} to {pc(max(map(pw, tfr)))} of the worlds of the hardest kind. A part of this weakness comes from those worlds, which hold a smaller effect than the one that matters.",
          f"- **TFB** (the B7.5 price band, two tests). This question was asked before too, and its bar is a test value of {f(A['TFB-2h']['seen_bar'], 2)}. An effect that matters is a loss about {pc(size_of(q, 'TFB-2h'), 0)} lower. In the hardest kind of synthetic world an effect that matters never reached it.", '',
          f"**TWF** (a fill model that knows the market state) is planned for new data only, from its start on. As things stand it will be scored but cannot be promoted: it would notice an effect that matters (a forecast error {pc(size_of(q, 'TWF'), 0)} lower) in {pc(pw('TWF'), 0)} of the synthetic worlds, and PREREG-2 asks for 80%.", '',
          f"Why the bar for a repeated question is high: it grows with the number of tries, the earlier ones and those planned here, and with how widely the earlier results scattered. The earlier tries used a shorter window, where chance alone scatters more; that alone would give a bar of about {f(noise['HV1'], 1)} (HV1), {f(noise['CMR'], 1)} (CMR) and {f(noise['TFB'], 1)} (TFB). The rest, up to {f(q.vs['HV1']['bar'], 1)}, {f(q.vs['CMR']['bar'], 1)} and {f(q.vs['TFB']['bar'], 1)}, comes from the earlier results themselves: they lay further apart than chance explains. The bars are not lowered after the fact. A false alarm is very unlikely there, and a real but modest effect is nearly invisible.", '',
          '### What the owner has to accept', '',
          f"1. **The record as it stands, with its {len(rec['deviations'])} numbered deviations** (section 15). A deviation is a place where L2 did something else than the registered text, or had to choose how to read it. One of them concerns the reserved last year of data: PREREG-2 says that L2 does not open it, but some of the comparisons it asks for need it. L2 opened it for comparisons only and counts {word(len(rec['vault_2025']['by_v012']))} openings; the first was written into the register only after the reads (D-V12-L2-1).",
          f"2. **{word(n, True)} registered sentences that do not hold as written:** {', '.join(x.replace('-as-written', '') for x in rec['as_written_failures'])}. Each stands in the record beside the reading that was used instead (section 2).",
          "3. **The way the first close was settled** (D-V12-L2-25): one test was rewritten, and the check A9 of V0.11 is decided by a new reading. V0.11's own reading of A9 stays recorded as not holding; it is one of the sentences of point 2.",
          "4. **The rules for forward records, and what they cost.** A forward record is a test that runs only on days after its start. It is 'promoted' when the rules say that its effect is real. One of the rules, called e-LOND, is an extra safety against false promotions. " + f"In {F['settings']} settings of {F['worlds']:,} synthetic worlds each:", '',
          f"   - **False promotions without e-LOND:** at least one happens in at most {pc(F['without_elond']['no_effect'], 2)} of the worlds without any effect, and in up to {pc(F['without_elond']['some_effect'], 2)} where some records have a real effect. PREREG-2 allows 5% for each of its two groups of records. The {pc(F['without_elond']['some_effect'], 2)} counts both groups together; in each group alone it is at most {pc(F['pool']['money_pool'], 2)} (money records) and {pc(F['pool']['sources_pool'], 2)} (forecast records).",
          f"   - **False promotions with e-LOND:** {'none in any of these worlds' if F['with_elond']['no_effect'] == F['with_elond']['some_effect'] == 0 else 'in up to ' + pc(max(F['with_elond']['no_effect'], F['with_elond']['some_effect']), 2) + ' of the worlds'}.",
          f"   - **The price of e-LOND is that real effects are missed.** At the smallest planned effect that the rules accept, a money record (it compares returns) is promoted in {span(F['at']['HV1-M']['without_elond'])} of the worlds without e-LOND and in {span(F['at']['HV1-M']['with_elond'])} with it; a forecast record (it compares forecast errors) in {span(F['at']['a source']['without_elond'])} without and {span(F['at']['a source']['with_elond'])} with it. The range is over {word(F['types'])} kinds of synthetic world. For a larger effect, whose average yearly gain is three times its yearly scatter, e-LOND still takes away {span(F['lost_ir3'])} of the promotions that are deserved.",
          "   - PREREG-2 requires e-LOND. It stays required until the owner decides proposal FW (F) (section 12). A different tuning of the number behind it was tried and failed its check (D5.6, section 8). No forward record of this program is made before that decision.",
          "   - **No money record can be made in this program.** The only one, HV1-M, is made only if HV1 passes, and HV1 may not be tested. Of the five places for forward records that count, only two can be filled: TWF (scored, not promotable as planned) and CMQ (if it passes).",
          f"   - **All four new tests of V0.11's method for forward records failed under their own rules** ({', '.join(sorted(q.N['retests']))}; section 8). Three failed on power or on how the error allowance is spent, not on false alarms; the fourth, the tuning, failed on false alarms and is not used. The rest of the method is used all the same, because PREREG-2 replaces it only by one that is better everywhere, and none is.", '',
          f"5. Accepting this record does **not** accept the {word(len(FIRST.PROPOSALS))} proposed changes to PREREG-2 (section 12). Each needs its own yes or no before the batch it concerns.", '', 'The numbers of this page are explained in sections 1, 2 and 5 to 9.', ''] + src('out/power.csv', 'out/L2_accept.json', 'out/L2F_pools.csv', 'out/L2F.json', 'out/L2C.json', 'out/L2N.json', 'out/L2_close.json', 'out/L2_close_fix1.json')
    return L

def acceptance(q, rec):
    rows = {r['id']: r for r in rec['rerun']['rows']}; n = rec['checks']; old = q.first['checks']; L = ['## 1. Acceptance: K1 to K13', '']; s = rec['scans']; fl = q.first['failures']; other = names(rec['s3']['other_files_changed'])
    m = re.search(r'on the syntax trees of the (\d+) files .*? (\d+) calls of dsr, by name (\d+) and as the sixth argument (\d+) .*?by a second name \[\]', clean(rows['A9']['rerun_line'])); a9 = f'{m[1]} files with {m[2]} calls of the function; {m[3]} pass `var_sr` by its name and {m[4]} as the sixth argument, which is its place; none hides its arguments, and the function has no second name' if m else clean(rows['A9']['rerun_line'])
    L += [f"Three runs stand behind this table. The **acceptance run** of {q.acc['utc']} is the one recorded run with the checks that read the last year (S3); it passed. The **first close** of {q.first['utc']} did not pass. The **second close** rests on the rerun of {q.rerun['utc']}: `l2_accept.py --dev` on the final code, with the S3 checks off. K9 to K12 are checked by the closes themselves.", '']
    off = len([i for i in rows if rows[i]['deferred_s3_checks'] and rows[i]['rerun'] is None]); T = [[k, yes(r['acceptance_run']), yes(r['first_close']), yes(r['rerun']) + (f' (its S3 checks were off: {off} lines not run)' if k == 'K2' else ''), clean(r['rerun_line'])] for k in ('K1', 'K2', 'K3', 'K4', 'K5', 'K6', 'K7', 'K8') for r in [rows[k]]]
    T += [[k, 'not yet due', yes(old[k]['pass']), yes(n[k]['pass']), n[k]['line'] + f" ({sum(p['ok'] for p in n[k]['parts'])} of {len(n[k]['parts'])} parts)"] for k in ('K9', 'K10', 'K11', 'K12')]; r = rows['K13']; T.append(['K13', yes(r['acceptance_run']), yes(r['first_close']), yes(r['rerun']), clean(r['rerun_line'])]); head = ['check', 'acceptance run', 'first close', 'second close', 'line at the second close']
    L += tab(head, T) + ['Five further rows also decide whether the run passes. The last one says that the run kept its own rules.', ''] + tab(head, [[x, yes(rows[x]['acceptance_run']), yes(rows[x]['first_close']), yes(rows[x]['rerun']), clean(rows[x]['rerun_line'])] for x in ('S3-guard', 'L2-rules', 'K2-harness', 'runner', 'run-rules')])
    if rec['failures']: L += [f"**These rows fail at the second close: {', '.join(rec['failures'])}.**", '']
    L += ['### Why there are two closes', '', f"The first close was written on {q.first['utc']} (`out/L2_close.json`, `out/L2_report.md`) and is kept as it was. It says 'not passed', because {word(len(fl))} rows failed: {', '.join(fl)}. The code of the library and of the repairs had not changed since the acceptance run. Two scans read the source text of all research files, so they also read the files that the calibration had added after that run. Each scan objected to one place:", '',
          "1. **A test started a process.** The check C3-ready in `tests_l2/test_c3.py` started the running Python a second time to see which files a run opens. K4 as registered forbids git calls; K4 as built forbids every process. The rows K4, L2-17, K1 and runner failed by it.", "2. **A pattern stopped at the wrong bracket.** V0.11's check A9 asks that every call of the deflated Sharpe ratio passes `var_sr`. It looks for that text before the first closing bracket. One call, in `l2_c0_var_sr.py`, has a bracket inside its first argument and passes `var_sr` after it. The rows A9, K2 and K2-harness failed by it.", '',
          'The owner\'s session decided both on 2026-12-24 at 04:04 UTC (D-V12-L2-25, in full in section 15):', '',
          "- **The test was rewritten; the scan of K4 was not touched.** C3-ready now follows the run inside the running interpreter. It starts no program; the run it follows still forks its own six workers, as every run of that component does. It finds a file that a run opens and the list does not name, a listed file that nothing uses, a write outside the run's folder, a network call, the start of a program, and code that a run leaves behind for the end of its process. A second check, C3-ready-faults, plants each of these faults and asks that it is found. One listed file is named as an exception, `cache/dev/C3/run_full.sh`: bash reads it, not the run.",
          f"- **A9 is decided by a reading; the program was not touched.** `l2_c0_var_sr.py` had already produced `out/var_sr.json`, which names it by its hash. The row A9 now reads the syntax trees of the files that V0.11's check reads: {a9}. A call that hides its arguments fails, and so does every place that gives the function a second name or hands it on, because the calls that follow from there are not looked for. The text pattern's own result is the row A9-as-written: it does not hold, and it is never replaced.", '',
          f"No output of the calibration changed by this: no critical value, power, smallest effect, boundary or label. A second, simpler reading by this script agrees: {len(s['process_starts'])} calls that start a process in {s['research_files']} research files, and `var_sr` in {sum(c['passes_var_sr'] for c in s['dsr_calls'])} of {len(s['dsr_calls'])} calls of the {len([p for p in q.code if '/' not in p])} Python files at the top of the folder, which are the ones V0.11's check reads, and in {sum(c['passes_var_sr'] for c in s['dsr_calls_of_all_research_files'])} of {len(s['dsr_calls_of_all_research_files'])} calls of all {s['research_files']} files (its rows are under `scans` in `out/L2_close_fix1.json`; they decide nothing).", '',
          '### What changed in the code since the acceptance run', '', *tab(['file', 'what changed'], [[f'`{p}`', EDITED.get(p, 'NOT NAMED')] for p in q.edited]),
          f"`tests_l2/test_c3.py` is younger than the acceptance run. No library file changed. Two of the four files are ones that the acceptance run recorded for its S3 checks: {other}. So the field `other_files_unchanged` in `out/L2_close_fix1.json` reads false for {sum(not x['other_files_unchanged'] for x in rec['s3']['checks'])} of the {len(rec['s3']['checks'])} S3 checks. The rule for repeating an S3 check looks at the library files, so none was repeated.", '',
          "**The parts of K9 to K12 and the close's own checks:**", ''] + tab(['row', 'what was checked', 'result', 'detail'], [[k, p['what'], 'pass' if p['ok'] else 'FAIL', p['more']] for k in ('K9', 'K10', 'K11', 'K12', 'repair', 'unchanged', 'rerun') for p in n[k]['parts']])
    return L + src('out/L2_accept.json', 'out/L2_close.json', 'out/L2_close_fix1.json', 'L2_OWNER_SESSION.md')

def repairs(q, rec):
    L = FIRST.repairs(q, rec); i = next(k for k, x in enumerate(L) if x.startswith('| A6-entry-points-as-written |')); R = q.rows_of; row = '| ' + ' | '.join(cell(c) for c in ['A9-as-written', clean(R['A9-as-written']['line']), 'A9: ' + clean(R['A9']['line']), 'D-V12-L2-25']) + ' |'; L = L[:i + 1] + [row] + L[i + 1:]
    L = swap(L, 'These registered sentences were tested as written', [f"{word(len(rec['as_written_failures']), True)} registered sentences were tested as written, do not hold, and stay in the record beside the reading that decides (PREREG-2, section 2.14). The last one, A9, was recorded after the first close; its line is the one of the second close:"])
    L = swap(L, "The defect is quoted from PREREG-2's table", ["The defect is quoted from PREREG-2's table L2.1; the line is the one of the acceptance run (which includes the S3 checks). The last column is the rerun at the second close. " + SIZES])
    c = {r['id']: r for r in rec['rerun']['rows']}; off = c['A10']['deferred_s3_checks']; L = edit(L, '| A10 | pass | pass |', ('| pass | pass |', f'| pass | pass ({len(off)} S3 checks off) |'))
    j = next(k for k, x in enumerate(L) if x.startswith("### V0.11's acceptance checks")); return L[:j + 1] + ['', 'The line of A9 is the one of the acceptance run, where V0.11\'s text pattern still decided it. Since D-V12-L2-25 the syntax tree decides; that line stands in the table above.'] + L[j + 1:-2] + src('out/L2_accept.json', 'out/L2_close_fix1.json', 'out/L2_audit_spa.json', 'PREREG.md')

def register(q, rec):
    L = FIRST.register(q, rec); s3 = rec['s3']['checks']; ch = collections.Counter(p for x in s3 for p in x['other_files_changed']); k2 = {c[1]: c[3] for i in ('A10',) for c in {r['id']: r for r in q.acc['checks']}[i]['checks'] if '(S3 check)' in c[3]}; m = [r for r in q.own if r['name'].startswith('L2 close')]
    L = swap(L, 'The register `out/trials.jsonl` began', [next(x for x in L if x.startswith('The register `out/trials.jsonl` began')).replace('The lines of the close itself come after this count.', f"The first close is among them ({len(m)} lines, status {m[-1]['status']}); the lines of the second close come after this count.")])
    n25 = rec['vault_2025']['openings']; L = edit(L, '**Openings of vault_2025:', (f'{n25}.** ', f"{n25} in the register.** With the {older_openings()} older openings outside it, which PREREG-2 names in its first lines, the last year has been opened {n25 + older_openings()} times. "))
    L = swap(L, 'The close opened nothing.', [next(x for x in L if x.startswith('The close opened nothing.')).replace('The close opened nothing.', 'Neither close opened anything.')])
    L = swap(L, 'An S3 check is repeated at the close only if', [f"An S3 check is repeated at a close only if a library file it uses has changed. None has: {sum(x['lib_files_unchanged'] for x in s3)} of {len(s3)} checks rest on library files with the recorded hashes. Of the other files that the acceptance run recorded for them, " + ' and '.join(f'`{p}` (recorded for {n} checks)' for p, n in ch.most_common()) + f" have changed since (section 1), so {sum(x['other_files_unchanged'] for x in s3)} of {len(s3)} checks still rest on unchanged test files. By the rule none is repeated: these lines are quoted from the acceptance run of {q.acc['utc']} and **were not rerun**. They compare stored files and code; they print booleans, counts and largest differences, never a market result."])
    if 'A10' in k2: i = next(k for k, x in enumerate(L) if x.startswith('| A10 |')); c = L[i].split(' | '); L[i] = ' | '.join(c[:4] + [cell(clean(k2['A10'])) + ' |'])
    return L

def calibration(q, rec):
    C = q.C; P = C['program']; L = FIRST.calibration(q, rec); new = q.vs['HV2, MV1, HVG, CML-F']['N']; M = C['matched_statistics']['hv2_buy|day']; al = M['two_sets']['all worlds, t = 0 for a world without a test']
    old = [x for x in L if x.startswith('var_sr is the spread')][0]; i = old.index('The bar N of the arms that are new:')
    L = edit(L, 'var_sr is the spread', (old[i:], f"The N of the other entries, printed for planning only: new arms HV2, MV1, HVG {new}; " + '; '.join(f"{k} {q.vs[k]['N']}" for k in ('CMQ', 'TFR', 'TWF')) + f"; and CML-F {new}, which is a seen idea but a forward record without a bar."))
    L = edit(L, '| at least one false pass (program FWER) |', ('none of its own', '5%')); worst = max(P['tighter']['program_fdr'], *(P['tighter']['ir_' + x]['fdr'] for x in ('0.5', '1.0')))
    L = edit(L, '| program false discovery rate, largest', ('% |  | ', f'% | {pc(worst, 2)} | '))
    T = {r['world_type']: float(r['bare_rate']) for r in q.frames if r['family'] == 'TFR' and r['member'] == 'any' and r['reading'] == 'registered' and r['procedure'] == 'maxt' and float(r['effect']) == 0}
    L = edit(L, 'PREREG-2 allows a joint test (max-t)', ('a joint test (max-t)', 'a joint test (max-t, or for TFR the pooled statistic)'), ('Holm keeps the false passes at or below 5% everywhere:', f"Holm keeps the false passes at or below 5% everywhere. The table shows the bare joint test that PREREG-2 names for the family, for TFR the pooled statistic; max-t would raise more false alarms there ({pc(T['PW'])} in PW, {pc(T['HW'])} in HW):"))
    at = lambda r, w: (r['cell'], float(r['gate_closed_share'] or 0), float(r['gate_episode_days'] or 0)) == (str(w['cell']), w['gate_closed_share'], w['gate_episode_days']); a = al['where_high']; c = next(r for r in q.harvest if (r['statistic'], r['match'], r['size_usd'], r['n_rule']) == ('hv2_buy', 'day', '1000', 'value') and at(r, M['where_high']))
    L = edit(L, "HV2-buy's factor of", (f"over all worlds of that cell it is {f(al['kappa_high'], 1)}.", f"over all {int(c['worlds']):,} worlds of that cell it is {f(float(c['q_high']) / float(c['nominal']), 1)}. Over all worlds the largest factor of any cell is {f(al['kappa_high'], 1)} (PW cell {a['cell']}, gate shut {pc(a['gate_closed_share'], 0)} of the time in episodes of {a['gate_episode_days']} days)."))
    L = edit(L, "MV1's two ladders are identical in every driftless world", ('with lots by price).', 'with lots by price). This condition has no use now: HV1 is an estimate, and PREREG-2 allows no owner proposal from it. The same holds for MV1.'))
    d = q.D['the_series_and_the_larger_K_apart']; nw = re.search(r'Newey-West ([\d.]+) \(K 145\)', q.D['v011_values'])[1]
    return edit(L, 'The 11 checks of L2 are the 10', ('The 11 checks', f"V0.11's own value at K = 145 was {f(d['v011_series_at_K_145'])} (Newey-West {nw}). The step to {f(d['pw_series_at_K_145'])} comes from the series used (synthetic PW series instead of published pairs of real ones), the step to {f(d['pw_series_at_the_primary_K'])} from the larger K. The 11 checks"))

def power(q, rec):
    A = q.arms; L = FIRST.power(q, rec); cells = [r for x in ('TFB-2h', 'TFB-12h') for r in q.cells[x]]; top = lambda wt: [float(r['largest_pooled_t_a_multiplicative_gain_can_reach']) for r in cells if r['world_type'] == wt]; med = [float(r['median_pooled_t_at_delta_star']) for r in cells]
    L = follow(L, '- **CMR-4h:** ', ['- **Smallest effect at 80%:** this column leaves out the world type SR, for which PREREG-2 allows no such figure. For CMR-4h SR is the hardest type, so its real value is larger than the one shown.'])
    L = edit(L, '- **CMR-4h:** ', (' centred. Part of', ' centred. ' + NO_SR + ' Part of')); L = edit(L, 'All six are above 0.5', ('All six are above 0.5, so the label does not depend on the reading.', 'All six measured values are above 0.5. ' + NO_SR + ' The label rests on the registered reading, and the reading proposed in CM (c) keeps it.'))
    def spread(arm, side):
        R = [r for r in q.states[arm] if r['side'].strip() == side and r['world_type'] == 'PW']; out = []
        for key in (lambda r: r['cell'], lambda r: (r['gate_closed_share'], r['gate_episode_days'])): g = FIRST.collections.defaultdict(list); [g[key(r)].append(float(r['power_at_delta_star'])) for r in R]; v = [sum(x) / len(x) for x in g.values()]; out.append(f'{f(min(v), 2)} to {f(max(v), 2)}')
        return out
    b, t = spread('HV2-buy', 'gated ahead'), spread('HV2-soft', 'variant ahead')
    L = edit(L, 'On the side that binds, HV2 cannot see an effect', ('it depends on the volatility and drift of the world as much as on the gate.', f'it depends much more on the volatility and drift of the world than on the gate: the mean power of a world cell runs from {b[0]} (buy) and from {t[0]} (soft), the mean of a gate setting only from {b[1]} and from {t[1]}.'))
    old = next(x for x in L if x.startswith('**TFB.** The bar of')); L = swap(L, '**TFB.** The bar of', [f"**TFB.** At the size of interest the median t is {f(min(med), 1)} to {f(max(med), 1)}, far below the bar of {f(A['TFB-2h']['seen_bar'], 2)}. Even the largest gain possible gives a t only a little above the bar: {f(min(top('PW')), 1)} to {f(max(top('PW')), 1)} in the median PW world and {f(min(top('W0')), 1)} to {f(max(top('W0')), 1)} in W0."])
    return edit(L, '**Account size.**', ('in the synthetic worlds:', 'in the synthetic worlds. ' + SIZES))

def l2n(q, rec):
    N = q.N; L = FIRST.l2n(q, rec); R = [r for r in FIRST.table('L2N_retests.csv') if r['retest'] == 'D5.5' and r['decision_world'] == 'True']; ok = [k for k, v in N['retests']['D5.5']['size_alone'].items() if v]
    rate = max(((float(r['value']), r['world_type'], r['quantity'].split('|')[1]) for r in R if r['quantity'].endswith('|overall') and r['quantity'].split('|')[1] in ok)); over = [w for w in dict.fromkeys(r['world_type'] for r in R) if max(float(r['value']) for r in R if r['world_type'] == w and r['quantity'].endswith('|overall') and r['quantity'].split('|')[1] in ok) > .05]
    L = edit(L, '| D5.5 |', (f"at most 5% false passes in every deciding world for {', '.join(ok)}; but", f"for {', '.join(ok)} the false passes stay within D5's Monte Carlo band around 5% in every deciding world (highest {pc(rate[0], 2)}, {rate[1]}; above 5% as a point estimate in {' and '.join(over)}); but"))
    dec = [k for k in N['types'] if N['types'][k]['wtype'] != 1]; chk = {a: max((v['types'][k]['check_final'], k) for k in dec) for a, v in N['boundaries'].items()}; first = {a: max(x['rate_final'] for x in v['types'].values()) for a, v in N['boundaries'].items()}
    up = [a for a in chk if chk[a][0] > first[a]]; below = all(chk[a][0] < float(a) for a in chk); n1, n2 = (next(iter(N['boundaries'].values()))['types'][dec[0]][k] for k in ('worlds', 'check_worlds'))
    return edit(L, 'There are ', ('There are ', f"The false-pass column covers the first {n1:,} worlds of each type, which set the factors. In the {n2:,} further worlds that only check them, the highest rate of a deciding type is " + ', '.join(f'{pc(v, 2)} at alpha {a}' for a, (v, k) in chk.items()) + f" ({' and '.join(sorted({k for v, k in chk.values()}))} each time). That is more than in the table at {word(len(up))} alphas ({', '.join(up)}), and " + ('below its alpha at every one.' if below else 'NOT below its alpha everywhere.') + ' There are '))

def spent(q, rec):
    again = [r for r in q.own if r['status'] == 'registered' and re.search(r'^L2-\S+( K\d+)? (fix )?\(R3 fix round\)', r['name']) and not r['name'].startswith('L2-7')]
    if len(again) != 3: raise RuntimeError(f'{len(again)} registered second runs, not the three of D-V12-L2-10')
    return edit(FIRST.spent(q, rec), '**A component that did not run: none.**', ('L2.1 (repairs), C0, L2.C, L2.P, L2.N and L2.F ran once each and wrote their outputs.', f'C0, L2.C, L2.P, L2.N and L2.F ran once each and wrote their outputs; of L2.1 (repairs) {word(len(again))} registered runs were made a second time after fixes, and the first records stay (D-V12-L2-10; `out/trials.jsonl`).'))

def l2f(q, rec):
    F = forward(q); L = FIRST.l2f(q, rec); w, wo = F['with_elond'], F['without_elond']; g = q.F['elond']['guarantee']; at = F['at']; P = q.pools; rows = []
    for sc in dict.fromkeys(r['scenario'] for r in P):
        R = [r for r in P if r['scenario'] == sc]; c = lambda k, fn: fn(float(r[k]) for r in R); s = lambda k: 'no real effect' if sc == 'no effect' else f'{pc(c(k, min))} to {pc(c(k, max))}'; rows.append([sc, len(R), pc(c('without_elond|any_false', max), 2), pc(c('with_elond|any_false', max), 2), s('without_elond|promoted_with_an_effect'), s('with_elond|promoted_with_an_effect')])
    new = [f"{F['settings']} settings of {F['worlds']:,} worlds each: up to five records judged together, with different numbers of real effects and different dependence between the records.", '', *tab(['records with a real effect', 'settings', 'at least one false promotion, worst setting, without e-LOND', 'the same with e-LOND', 'share of the real effects that are promoted, without e-LOND', 'the same with e-LOND'], rows),
           f"**False promotions.** Without e-LOND at least one false promotion happens in at most {pc(wo['no_effect'], 2)} of the worlds without any effect, and in up to {pc(wo['some_effect'], 2)} where some records have a real effect. Both figures count the two pools together; in each pool alone it is at most {pc(F['pool']['money_pool'], 2)} (money) and {pc(F['pool']['sources_pool'], 2)} (sources). The alphas of PREREG-2 allow 5% in each of the two pools. With e-LOND it happens in none of the {F['settings'] * F['worlds']:,} worlds. The highest false discovery rate over all settings is {pc(max(float(r['without_elond|fdr']) for r in P), 2)} without and {pc(max(float(r['with_elond|fdr']) for r in P), 2)} with e-LOND.", '',
           f"**What e-LOND costs.** At an effect of IR 3 (table above) {span(wo['promoted'])} of the real effects are promoted without it and {span(w['promoted'])} with it, over the settings. At the smaller effect that a plan has to promise (the table before this one, deciding world types) the money record falls from {span(at['HV1-M']['without_elond'])} to {span(at['HV1-M']['with_elond'])}, and a source from {span(at['a source']['without_elond'])} to {span(at['a source']['with_elond'])}. Whether e-LOND stays a requirement is what proposal FW (F) asks (section 12).", '', f"**What the bound of e-LOND rests on.** {g[0].upper() + g[1:]}."]
    L = swap(L, f"In {F['settings']} settings of", new); S = q.F['slots']; law = lambda x: {'normal': 'normal draws', 't4': 'heavy-tailed draws (t4)'}[x]; O = [r for r in q.orders if r['effect'] == '0.15']; top = lambda R: max(R, key=lambda r: float(r['power_full'])); best, plain = top(O), top([r for r in O if r['law'] == 'normal'])
    L = edit(L, 'Scatter 1.5, normal draws.', (f"{best['orders_a_day']} orders a day) reaches {f(best['power_full'], 3)}, still below 0.8.", f"{best['orders_a_day']} orders a day, {law(best['law'])}) reaches {f(best['power_full'], 3)}; with {law('normal')} the best is {f(plain['power_full'], 3)}. Both are below 0.8."))
    L = follow(L, '- **Promotion:** ', ['- **Futility:** a record can be stopped as hopeless from look 13 on, as in D5 (PREREG-2, section 2.10).'])
    return follow(L, '| HVG | none |', ['', f"**Which of the {word(len(S))} slots can be filled now.** HV1-M, the only record of the money pool, is made only if HV1 passes, and HV1 is an estimate: the money slot stays empty. TFR and TFB cannot pass either, so their slots stay empty. Only TWF (scored, not promotable as planned) and CMQ (if it passes) can be filled. An empty slot's alpha stays unspent (section 2.10).", ''])

def sources(q, rec):
    L = FIRST.sources(q, rec); L = swap(L, "The rerun's own record is a development file", [f"The rerun's own record is a development file (`cache/accept/dev/out/L2_accept.json`, SHA-256 `{rec['rerun']['record_sha256']}`); its rows are kept in `out/L2_close_fix1.json`. The record behind the first close was replaced by later reruns; a copy is in `cache/accept/dev_first_close` (SHA-256 `{q.first['rerun']['record_sha256']}`), and its rows stand in `out/L2_close.json`."])
    i = max(k for k, x in enumerate(L) if x.startswith('| `')); return L[:i + 1] + [f'| `out/{n}` (first close) | {sha(o(n))} |' for n in OLD] + L[i + 1:]

def proposals(q, rec):
    """section 12 with the readers' corrections; the rows HV (A) and FW (F) follow the text of L2_OWNER_SESSION.md"""
    A = q.arms; L = FIRST.proposals(q, rec); w30 = 'at least 30 days that matter in each window'; row = lambda *c: '| ' + ' | '.join(cell(x) for x in c) + ' |'; d = rec['d56']; F = forward(q); mean = q.N['retests']['D5.6']
    kap = {(r['statistic'], k): r[k] for r in q.k['critical_value'] if r['match'] == 'day' and 'at least 30 days in each window on which the difference is at least 2e-5' in r['basis'] for k in ('kappa_low', 'kappa_high')}; text = re.search(r'\*\*A\. Section 7, element 3.*?Proposed text: "(.*?), so the port equals it', q.owner)[1]
    H = [r for r in q.harvest if r['statistic'] in ('hv2_buy', 'hv2_soft') and (r['match'], r['size_usd'], r['n_rule']) == ('day', '1000', 'value')]; mu = min(float(r['mu_yr']) for r in H); few = [int(r['worlds_30_days_that_matter']) / int(r['worlds']) for r in H if float(r['mu_yr']) == mu]
    used = [p for p in q.code if re.match(r'l2_c\d', p) and re.search(r'\br3_(record|gate|gate_series)\(', open(os.path.join(HERE, p), encoding='utf-8').read())]
    if used: raise RuntimeError(f'{used} compute a reference record: HV (B) then touches a number of the calibration')
    lead = next(x for x in L if x.startswith("They are proposals of the owner's session.")); i = lead.index('Their wording was fixed')
    L = edit(L, "They are proposals of the owner's session.", (lead[i:], "If the owner says no, the registered text binds and the batch runs under it. The wording of six of them was fixed before the values of the full runs were known (HV (A) and (B): the proposed entries of `L2_OWNER_SESSION.md`; HV (a), CM (b), CM (c) and TF (e): D-V12-L2-18 and its answers, HV (a) in the form of 14:11 UTC on 2026-12-23). The seventh, FW (F), was written on 2026-12-24, after the results of L2.N and L2.F were seen and because of them (`L2_OWNER_SESSION.md`, its last paragraph under D-V12-L2-25). Its text is not final."))
    L = swap(L, '| HV (A) |', [row('HV (A)', 'HV', f"Section 7, element 3 says that the bot's `hvgate.step` differs from the registered construction in three places. Proposed: \"{text}\". The new ones are the two points of D-V12-L2-2: E1 (after a fill the next level is placed only at the following step) is the added place, and E2 (the lot is sized at the step's own close also when nothing was sold) widens the first place.", 'Only the sentence and the artificial price bars of the test change. The construction, the arms and the thresholds stay.')])
    L = edit(L, '| HV (B) |', ("It fixes the reference record of HV2 and of HV1's 'gated' reading.", "It fixes the reference record of HV2 and of HV1's 'gated' reading. No number of the calibration depends on this choice: its worlds use gate states that are set, not computed from a record. Without the entry the registered 0.25% fee plus 0.05% slippage binds, which gives another reference record."))
    L = edit(L, '| HV (a) |', ('It removes worlds that hardly say anything from the size correction.', f"It removes worlds that hardly say anything from the size correction: the correction factor of the blind side falls from {f(A['HV2-buy']['kappa_high'], 1)} to {f(kap['hv2_buy', 'kappa_high'], 2)} (buy) and from {f(A['HV2-soft']['kappa_low'], 1)} to {f(kap['hv2_soft', 'kappa_low'], 2)} (soft). But a world without 30 such days in each window counts as no pass, and in falling markets (drift {pc(mu, 0)} a year) only {pc(min(few), 0)} to {pc(max(few), 0)} of the worlds have them, by market state and gate setting."), ('so HV2 stays an estimate.', 'so HV2 is an estimate with or without the entry.'))
    L = edit(L, '| TF (e) |', ('All seven arms stay estimates.', 'All seven arms stay estimates, so they leave their Holm families, and the entry changes no pass or fail, only how the estimates are shown.'))
    L = swap(L, '| FW (F) |', [row('FW (F)', 'FW, and every v012 record, HVG included', "Section 2.10 says that e-LOND 'is required at the program level', with the harm e-process as its e-value. Proposed: another promotion rule that keeps the program's false promotions at 5% or below and misses fewer real effects. The harm monitor of every record, `vault_2026` (O1) included, keeps its constant c = 100 and its kill at e >= 20. **The text is not final**: a design study on synthetic worlds runs beside this close; it is no part of L2.",
        f"At the smallest effect that a plan has to promise, e-LOND takes away {span(F['lost']['HV1-M'])} of the deserved promotions of a money record and {span(F['lost']['a source'])} of those of a source; at IR 3 it takes away {span(F['lost_ir3'])} (section 9). Tuning its number alone is no answer: L2.N tried it (D5.6) and it failed. The best scale r ({f(mean['rstar']['365'], 4)} for one year, {f(mean['rstar']['730'], 4)} for two) gave false promotions in up to {pc(d['365|promotion|rstar']['rate'], 2)} and false kills in up to {pc(d['365|harm|rstar']['rate'], 2)} of the worlds against 5%, and over two years {pc(d['730|promotion|rstar']['rate'], 2)} for a gain of {pc(mean['mean_gain']['730'])}. The untuned value stays at {pc(d['365|promotion|r01']['rate'], 2)} and {pc(d['730|promotion|r01']['rate'], 2)}. No v012 record, HVG included, is made and hashed before this is decided; a change after the first hash would come too late for the records already made. No in-sample batch waits for it. If the owner says no, the registered rule stays.")])
    return swap(L, 'Source: ', src('L2_OWNER_SESSION.md', 'PREREG.md', 'out/L2C.json', 'out/power.csv', 'out/L2N.json', 'out/L2N_retests.csv', 'out/L2F_pools.csv', 'out/L2F.json')[:1])

def later(q, rec):
    D = q.D['by_K'][str(q.D['composition']['primary'])]; L = FIRST.later(q, rec); i = max(k for k, x in enumerate(L) if x.startswith('- '))
    more = ["All: an arm below the power gate leaves its Holm family. So CMR's family is the two 4h arms, CMQ's the two CMQ arms, and HV, TFR and TFB have no tested arm.",
            f"All: the {word(sum(r['label'].startswith('estimate') for r in q.arms.values()))} estimates run once (MV1 only if MV0 opens it) and are printed with their mean and 90% interval. Nothing is decided from them, and no proposal to the owner comes from HV1 or MV1.",
            'CM: wherever the power or the label of CMR-4h is quoted, the centred reading stands beside it, with the sentence that part of the registered power is the lean of the statistic (D-V12-L2-22 (g)).',
            f"All: every number of the last year (S3) stands beside the discount t of {f(D['discount_t'])} ({f(D['discount_nw10_t'])} with Newey-West).",
            'FW: HVG is made and hashed only after the owner has accepted L2 and decided FW (F). No other v012 record is made before that either.',
            'FW: until FW (F) is decided, the boundaries of `out/L2F.json` and the untuned constant c = 100 (r = 0.1) stay in force. The harm monitor keeps that constant in any case.',
            'FW: HV1-M, TFR and TFB make no record, so the money slot and two slots for sources stay empty. Only TWF and, if it passes, CMQ can make one.',
            'All: market data of OKX may not be published or passed on (D-V12-L2-8).']
    L = L[:i + 1] + [f'- {x}' for x in more] + L[i + 1:]; return swap(L, 'Source: ', src('L2_OWNER_SESSION.md', 'PREREG.md', 'out/power.csv', 'out/L2C_discount.json', 'out/L2F.json', 'out/venue_api_terms.json')[:1])

USAGE, SERVICE = "the account's usage limit", "[the service's usage limit]"          # the one phrase of the owner's file that the report writes in other words
def process(q, rec):
    return ['## 14. What this close did, and what it leaves open', '', '- **It read files only:** no market store, no network, no process started by its script, no git command. PREREG.md is unchanged.',
            '- **It replaced nothing.** The first close and its script `l2_close.py` stand as they were. The second close has its own script and its own three files.',
            f"- **Changed since the first close**, by comparing hashes: {names(q.repaired)}. Added: {names(q.added)}. `L2_OWNER_SESSION.md` got the decision of the owner's session on D-V12-L2-25, a paragraph on how it was carried out, and a paragraph on the proposal FW (F).",
            "- **A separate check of the repair found four minor points.** (1) C3-ready did not see what a run leaves for the end of its process. It does now, and planted faults test it. (2) A9's reading passed over four forms of a second name of the function. Now a second name is itself a row that fails; what the reading still cannot see stands in the text of `dsr_calls` in `tests_l2/test_k2.py`. (3) The edit of `tests_l2/l2t.py` was not named in the decision. It is named here (section 1). (4) The table of the rows that D-V12-L2-25 touches left out K2. It holds K2 now. The four points and what was done stand in the working report of the step that prepared the draft (`reclose_draft.json`, items F1 to F4), a file outside the repository.",
            "- **The draft of this report was read against its sources before it became final.** The readers' findings corrected words and some figures that the text had quoted wrongly or without their context, among them the second correction factor of HV2-buy (section 5), the false passes of D5.5 (section 8), and the first page's account of what a yes is worth and of which records can be made. No number of the calibration, no label and no verdict changed.",
            f"- **The rerun of the acceptance was made more than once.** After the repair the first rerun failed on two rows (L2-16 and S3-guard, and with them K1), both because of the repair's own edits; the repair was corrected, not those checks. The next one passed. The four points above changed code again, and so did the corrections that the readers of the draft asked for; after each of these changes it was run again. The record of {q.rerun['utc']} is the one this close rests on.",
            "- **Git.** The owner's session ran `git status` at 04:04 UTC on 2026-12-24, after the first close: under `research_V0.12` only files that L2 may write differed from the last commit (D-V12-L2-25, point 3). Since then, by the comparison of hashes in section 1, nothing in the code or in `out/` has changed but the files named above, the three files of this close and its lines in the register. The next `git status` belongs to the owner's session again.",
            f"- **Added to the code since the acceptance run:** {names(q.newcode)}. Edited: {names(q.edited)}.", "- **Left out:** two published benchmark figures of V0.11 that D-V12-L2-9 quotes, because this account holds no market outcome. They stand in PREREG-2, row L2-14. And in the note 'An interruption' (section 15) one phrase on whose usage limit was reached: the report writes " + SERVICE + ", in square brackets.",
            '- **Open for the owner:** the acceptance of this record, and the proposals of section 12, one by one.', ''] + ['Source: `out/L2_close.json`, `out/L2_close_fix1.json`, `L2_OWNER_SESSION.md`. The reruns, in their order: `cache/accept/dev_reclose_run1/out/L2_accept.json` (the one that failed), `cache/logs/reclose_accept_dev.log` (the next one), `cache/logs/l2_accept_dev_close_fix1.log` (after the four points), `cache/accept/dev/out/L2_accept.json` (after the readers, the one behind this close).', '']

def deviations(q, rec):
    L = FIRST.deviations(q, rec); i = L.index('### D-V12-L2-25'); j = next(k for k in range(i + 1, len(L)) if L[k].startswith('**Proposed entry FW (F)')); R = q.rows_of
    L = L[:j] + ['**The two lines side by side (from the rerun at the second close).**', ''] + tab(['', 'line'], [['as written', clean(R['A9-as-written']['line'])], ['the reading adopted (decides)', clean(R['A9']['line'])]]) + L[j:]
    L = edit(L, 'Every entry D-V12-L2-1 to', ('in full, in the order', 'in full, except two figures in D-V12-L2-9 and one phrase (section 14, Left out), in the order')); L = edit(L, '- **An interruption.**', (USAGE, SERVICE))
    return edit(L, '**Decisions after the re-check of the merged tree', ('Four findings ask for a decision, not for code:', 'Four findings ask for a decision, not for code: [they are D-V12-L2-13 to D-V12-L2-16, above; words of this report]'))

PARTS = (front, acceptance, repairs, FIRST.snapshot, register, calibration, power, l2n, l2f, spent, sources, proposals, later, process, deviations)
def report(q, rec):
    q.neg = FIRST.negative_nodes(); t = '\n'.join(x for part in PARTS for x in part(q, rec)); return re.sub(r'\n{3,}', '\n\n', t).rstrip() + '\n'

def report_checks(q, rec, text):
    """the first close's rules for the report, and what this one must say besides"""
    out = FIRST.report_checks(q, text.replace(SERVICE, USAGE)); say = lambda w, ok, d='': out.append(dict(what=w, ok=bool(ok), more=d)); own = text.split('## 15. Deviations')[0]; n = len(rec['as_written_failures']); W = rec['as_written_failures']; page = own.split('## 1. Acceptance')[0]; F = forward(q)
    said = re.findall(r'(?i)\b(' + '|'.join(WORDS) + r'|\d+) registered sentences', own); say('the number of registered sentences that do not hold is the same everywhere', len(said) >= 2 and {x.lower() for x in said} <= {word(n), str(n)}, said)
    table = own.split('### What does not hold as written')[1].split('\n### ')[0]; say('section 2 has a row for each of them, and no other', re.findall(r'^\| (\S+-as-written) \|', table, re.M) == [w for w in q.written if w in W] and len(W) == n == len(q.written), n)
    say('the first page names the first close and that it did not pass', f"The first one, of {q.first['utc'][:10]}, did not pass" in page or not rec['passed']); say("the first page has the numbers of the forward rules", all(x in page for x in (pc(F['without_elond']['no_effect'], 2), pc(F['without_elond']['some_effect'], 2), span(F['at']['HV1-M']['with_elond']), span(F['at']['a source']['with_elond']))) and (F['with_elond']['no_effect'] == F['with_elond']['some_effect'] == 0) == ('**False promotions with e-LOND:** none in any of these worlds' in page))
    say('the files that changed under the S3 checks are named', all(f'`{p}`' in own for p in rec['s3']['other_files_changed'])); say('sections 1 to 15 stand in their order', re.findall(r'^## (\d+)\. ', text, re.M) == [str(i) for i in range(1, 16)])
    say("the first close is quoted by its own names, and this one's record by its own", 'out/L2_close_fix1.json' in own and 'Written by `l2_close.py`' not in own); say('no NOT NAMED file', 'NOT NAMED' not in own)
    say("the one phrase of the owner's file that the report writes in other words stands there once and is named in section 14", text.count(SERVICE) == 2 and own.count(SERVICE) == 1 and USAGE not in text); sec = {int(n_): x for n_, x in re.findall(r'^## (\d+)\. (.*?)(?=^## \d+\. |\Z)', text, re.M | re.S)}
    say('sections 10 and 14 name their sources too', '`out/trials.jsonl`' in sec[10] and 'Source: ' in sec[14])
    say('the first page says what a yes is worth, when batch CM can start, and that no money record can be made', all(x in page for x in ('A yes is only a first screen', 'It runs only after TF0', 'No money record can be made in this program', 'No forward record of this program is made before that decision')))
    say('the strength of CMR-4h without the lean is nowhere given without the note on SR', all('SR' in x and 'hardest' in x for x in own.split('\n') if 'All six measured values' in x or x.startswith('- **CMR-4h:') or 'the lean taken out of the daily average' in x))
    say('section 12 says when each proposal was worded, and that FW (F) came after the results and is not final', 'after the results of L2.N and L2.F were seen and because of them' in sec[12] and 'The text is not final' in sec[12]); N = q.N['retests']['D5.5']
    say("the false passes of D5.5 are not called 'at most 5%' where a point estimate is above it", 'at most 5% false passes in every deciding world for' not in own and not N['passed'])
    return out


# ===================================================================================================================== the run
def build(q, final, key=None):
    """(record, report text) of the second close, in memory"""
    rec = record(q, final, key); text = report(q, rec); rc = report_checks(q, rec, text); rec['checks']['report'] = dict(id='report', **{'pass': all(x['ok'] for x in rc)}, line='out/L2_report_fix1.md: what it must and must not hold', parts=rc)
    if not rec['checks']['report']['pass']:
        rec['failures'].append('report'); rec['passed'] = False; text = report(q, rec)          # the first page follows the record
    return rec, text

def main(argv):
    if argv not in (['--draft'], ['--final']): raise SystemExit('usage: l2_close_fix1.py --draft | --final')
    final = argv == ['--final']; where = OUT if final else DRAFT; lib.check_env(); there = [n for n in NAMES if os.path.exists(os.path.join(where, n))]
    if final and there: raise SystemExit(f'{there} exists in out/: the second close runs once and replaces nothing')
    q = Facts(); why = stale(q); run = key = None
    if why: raise SystemExit(why)
    if final:
        run = lib.begin_run('deterministic', TITLE + ' (D-V12-L2-25): K9 to K12, the rerun of K1 to K8 and K13 on the final tree, the close record and report', dict(item=TITLE, code_sha256=q.sig, rerun_sha256=q.rerun_sha, first_close_sha256=sha(o('L2_close.json'))), None, [os.path.join(HERE, x) for x in ('l2_close_fix1.py', 'l2_close.py', 'l2_accept.py')], prereg=lib.prereg_id('L2.B'), kind='test', mode='on')
        key = run.key
    else: os.makedirs(DRAFT, exist_ok=True)
    import hashlib; h = lambda t: hashlib.sha256(t.encode('utf-8')).hexdigest()
    rec, text = build(q, final, key); rec['report_sha256'] = h(text); j = json.dumps(rec, indent=1, ensure_ascii=False, default=str) + '\n'
    put_files(where, {NAMES[0]: j, NAMES[1]: text, NAMES[2]: f'{h(j)}  {NAMES[0]}\n{h(text)}  {NAMES[1]}\n'})
    if final: run.done('passed' if rec['passed'] else 'failed', None, len(rec['checks']), (f"L2 second close: {'all rows pass' if rec['passed'] else 'rows that fail: ' + ', '.join(rec['failures'])}; the first close stays 'not passed'; no S3 check rerun, no vault line; L2_close_fix1.json sha256 {h(j)[:16]}. No market outcome read")[:300])
    for i, r in rec['checks'].items():
        print(('PASS ' if r['pass'] else 'FAIL ') + i + ': ' + r['line'])
        for x in r['parts']:
            if not x['ok'] or not final: print('     ' + ('ok   ' if x['ok'] else 'FAIL ') + x['what'] + f" [{x['more']}]"[:260])
    print(f"{'passed' if rec['passed'] else 'NOT PASSED'}; failures {rec['failures']}; as written {rec['as_written_failures']}; budget {rec['budget']['used']} of 72; wrote {where}")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
