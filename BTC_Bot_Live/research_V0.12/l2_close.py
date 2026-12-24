"""research_V0.12, batch L2: the close (PREREG-2 section 3, L2.B's acceptance lines K1-K13; the close step of the batch).

What it does, from files only (no market data, no network, no process, no git):
  * K9 to K12: the outputs of L2.P, L2.C, L2.N and L2.F against their hashes, against each other and against the order in time of the register;
  * K1 to K8 and K13: the rows of the rerun of l2_accept.py --dev on the final tree (cache/accept/dev/out/L2_accept.json), beside the rows of the
    acceptance run (out/L2_accept.json); the S3 checks are quoted from the acceptance run, and only the hashes of the files they import are compared;
  * the register, the vault_2025 lines, the budget, the pinned files, and that nothing that was finished has changed;
  * out/L2_close.json with its SHA-256, and out/L2_report.md with its SHA-256, every number of which is read from a named file.

    python3 -I l2_close.py --dev      everything into cache/dev/close/ (nothing registered, nothing in out/)
    python3 -I l2_close.py --final    once: registered before it runs, writes out/L2_close.json, out/L2_report.md and out/L2_close.sha256

--final refuses to run when out/L2_close.json exists, or when the rerun's record belongs to another state of the code."""
import sys; sys.dont_write_bytecode = True
import collections, csv, glob, hashlib, json, os, re, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import l2_accept as ACC

OUT = os.path.join(HERE, 'out'); DEV = os.path.join(HERE, 'cache', 'dev', 'close'); BEFORE = os.path.join(HERE, 'cache', 'tmp', 'close')
OWNER = os.path.join(HERE, 'L2_OWNER_SESSION.md')
BUDGET = dict(total=72.0, parts=(('L2.C', 'L2C_runtime.json', 30.0), ('L2.P', 'power.csv', 30.0), ('L2.N and L2.F', 'L2NF_runtime.json', 12.0)))
COMPONENTS = {'L2.C': ('L2.C calibration and size studies', 'L2C.sha256', 10), 'L2.N': ('L2.N construction-free null', 'L2N.sha256', 4), 'L2.F': ('L2.F forward-plan machinery', 'L2F.sha256', 4)}
WRITES = ('L2_close.json', 'L2_close.sha256', 'L2_report.md')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def o(name): return os.path.join(OUT, name)
def js(name): return json.load(open(o(name), encoding='utf-8'))
def table(name): return list(csv.DictReader(open(o(name), encoding='utf-8')))
def num(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def same(a, b, tol=1e-8):
    a, b = num(a), num(b)
    return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b))
def f(x, d=3):
    """a number for the text: d decimals, thousands separated, no -0.000"""
    if x is None or x == '': return 'none'
    x = float(x); s = f'{x:,.{d}f}'
    return s[1:] if s.startswith('-') and not float(s.replace(',', '')) else s
def pc(x, d=1): return f(100 * float(x), d) + '%'
def group(rows, key):
    g = collections.defaultdict(list)
    for r in rows: g[r[key]].append(r)
    return g


class Facts:
    """every input of the close, read once"""
    def __init__(self):
        self.acc = js('L2_accept.json'); self.C = js('L2C.json'); self.N = js('L2N.json'); self.F = js('L2F.json'); self.D = js('L2C_discount.json'); self.V = js('var_sr.json')
        self.P = table('power.csv'); self.k = group(self.P, 'kind'); self.arms = {r['arm']: r for r in self.k['arm']}; self.vs = {r['arms']: r for r in table('var_sr.csv')}
        self.nulls = table('L2C_null_means.csv'); self.single = table('L2C_single_tests.csv'); self.frames = table('L2C_frames.csv'); self.program = table('L2C_program.csv')
        self.orders = table('L2F_orders.csv'); self.pools = table('L2F_pools.csv')
        self.cells = group(self.k['cell'], 'arm'); self.states = group(self.k['state'], 'arm')
        self.owner = open(OWNER, encoding='utf-8').read(); self.dev = ACC.deviations(self.owner)
        self.reg = lib.register(); self.rows = self.reg.T.rows(); self.own = self.reg.own_rows()
        p = os.path.join(HERE, 'cache', 'accept', 'dev', 'out', 'L2_accept.json'); self.rerun_path = p; self.rerun = json.load(open(p, encoding='utf-8')); self.rerun_sha = sha(p)
        self.code = ACC.code_files(); self.sig = ACC.signature(self.code)

    def lines(self, name): return [r for r in self.own if r['name'].startswith(name)]


# ===================================================================================================================== the checks
def hashed(name, n):
    """(ok, [(file, hash as listed, equal)]) of a hash list of out/"""
    rows = [x.split() for x in open(o(name), encoding='utf-8') if x.strip()]; res = [(p, h, os.path.exists(os.path.join(HERE, p)) and sha(os.path.join(HERE, p)) == h) for h, p in rows]
    return len(res) == n and all(x[2] for x in res), res

def label_of(r):
    """the label that a row of power.csv must carry by its own numbers (2.8: the binding power against 0.5; TWF by 2.10: 0.8 at alpha 0.0125)"""
    p = num(r['power_at_delta_star'])
    if r['arm'] == 'TWF': return 'test' if p is not None and p >= .8 else 'forward-descriptive'
    return 'test' if p is not None and p >= .5 else 'estimate (descriptive-shadow)'

def k9(q):
    """K9: power.csv, one row per statistical arm, with the bar N, var_sr, t_DSR, every size-corrected critical value and every zero-skill mean,
    computed after L2.C under the final rules; the hash matches"""
    A, K, C, out = q.arms, q.k, q.C, []
    def say(what, ok, more=''): out.append(dict(what=what, ok=bool(ok), more=more))
    ok, h = hashed('power.sha256', 1); say('the SHA-256 in out/power.sha256 matches out/power.csv', ok, h[0][1][:16])
    want = ['HV1', 'HV2-buy', 'HV2-soft', 'MV1', 'CMQ-4h', 'CMQ-12h', 'CMR-1h R-up', 'CMR-1h F-down', 'CMR-4h R-up', 'CMR-4h F-down', 'TFR-1h', 'TFR-2h', 'TFR-4h', 'TFR-12h', 'TFR-1d', 'TFB-2h', 'TFB-12h', 'TWF']
    say('one row for each of the 18 statistical arms of PREREG-2, no arm twice, none beside them', len(K['arm']) == 18 and set(A) == set(want), len(K['arm']))
    S = ('bar_N', 'var_sr', 't_dsr', 'seen_bar', 't_dsr_at_the_1_over_n_floor')
    say('every arm carries its bar N, and every arm of a seen family var_sr, t_DSR and the bar in force', all(r['bar_N'] for r in A.values()) and all(num(r[c]) is not None for r in A.values() if r['seen'] == 'seen' for c in S[1:4]), sum(r['seen'] == 'seen' for r in A.values()))
    fam = lambda a: a.split('-')[0]
    say('N, var_sr, t_DSR and max(3.8, t_DSR) of the seen arms equal out/var_sr.csv (component C0)', all(same(r['bar_N'], q.vs[fam(a)]['N']) and same(r['var_sr'], q.vs[fam(a)]['var_sr']) and same(r['t_dsr'], q.vs[fam(a)]['t_dsr']) and same(r['seen_bar'], max(3.8, float(q.vs[fam(a)]['t_dsr'])))
        for a, r in A.items() if r['seen'] == 'seen'), ', '.join(a for a, r in A.items() if r['seen'] == 'seen'))
    M = C['matched_statistics']; cv = {(r['statistic'], r['match']): r for r in K['critical_value'] if r['basis'].startswith('binding')}
    cols = (('kappa_low', 'kappa_low'), ('kappa_high', 'kappa_high'), ('kappa', 'kappa'), ('corrected_critical_value_low', 'corrected_low'), ('corrected_critical_value_high', 'corrected_high'), ('nominal_critical_value', 'nominal'))
    say("every size-corrected critical value and kappa of L2.C's matched statistics stands in power.csv", set(cv) == {tuple(k.split('|')) for k in M} and all(same(cv[tuple(k.split('|'))][c], v[d]) for k, v in M.items() for c, d in cols), len(cv))
    m = {'HV1': 'hv1|day', 'HV2-buy': 'hv2_buy|day', 'HV2-soft': 'hv2_soft|day'}
    say('the three harvest arms use the daily matched values of L2.C', all(same(A[a]['corrected_critical_value_low'], M[k]['corrected_low']) and same(A[a]['corrected_critical_value_high'], M[k]['corrected_high']) for a, k in m.items()))
    FF = C['frame_families']; fk = {r['statistic'].split(': ')[1]: r for r in K['critical_value'] if ': ' in r['statistic']}
    mem = {a: k['kappa'] for x in FF.values() for a, k in x['single_tests']['registered']['kappa_in_the_worst_world_type'].items()}
    say("the kappa of every frame arm's own test equals L2.C's (13 members)", set(fk) == set(mem) and all(same(fk[a]['kappa'], v) for a, v in mem.items()), len(fk))
    Z = C['zero_skill_extremes_pts_yr']; z = {r['statistic']: r for r in K['zero_skill_centre']}
    say('every zero-skill mean of L2.C stands in power.csv (both ends of the four driftless cells, every size, cost and fill rule)', set(z) == set(Z) and all(same(z[k]['mu0_most_negative_pts_yr'], v['centre_most_negative']) and same(z[k]['mu0_least_negative_pts_yr'], v['centre_least_negative']) for k, v in Z.items()) and len(K['zero_skill_mean']) >= len(Z), f"{len(z)} centres, {len(K['zero_skill_mean'])} means")
    say('every matched arm names the zero-skill mean it is centred on', all(A[a]['centre_pts_yr'] for a in ('HV1', 'HV2-buy', 'HV2-soft')))
    say("the test procedure of every in-sample arm is the one that L2.C's size check chose", all(r['primary_procedure'] == C['program']['procedures'].get(fam(a), 'holm') for a, r in A.items() if a != 'TWF') and all(FF[x]['primary'] == C['program']['procedures'][x] for x in FF), 'Holm')
    say("the program screen of the arms' rows is the one that L2.C's rule leaves in force", C['program']['tighter_screen_applies'] is False and not any(num(r['added_t_of_3']) for r in A.values()), 'the normal screen')
    t = lambda name, s: next((r['t'] for r in q.lines(name) if r['status'] == s), None); c1, p0, p1 = t('L2.C ', 'passed'), t('L2.P ', 'registered'), t('L2.P ', 'ran')
    say('L2.P was registered and started after L2.C had ended and passed', bool(c1 and p0 and p1 and c1 < p0 < p1), f'L2.C passed {c1}, L2.P registered {p0}, ran {p1}')
    say("the inputs that power.csv lists by hash are the files of out/", *inputs_same(K['input']))
    bad = [a for a, r in A.items() if r['label'] != label_of(r)]; say("every label follows from its own row: the binding power against 0.5, TWF's plan power against 0.8 (2.10)", not bad, ', '.join(bad) or ', '.join(f'{n} {k}' for k, n in collections.Counter(r['label'] for r in A.values()).most_common()))
    return out

def inputs_same(rows):
    """(ok, note) of the input rows of power.csv: every file they name by its SHA-256 is unchanged"""
    n = bad = 0; lost = []
    for r in rows:
        h = next((v for v in r.values() if v and re.fullmatch(r'[0-9a-f]{64}', v)), None); p = next((v for v in r.values() if v and re.search(r'\.(csv|json|py|sha256|md|npz|npy)$', v)), None)
        if not h or not p: continue
        full = next((x for x in (os.path.join(HERE, p), os.path.join(OUT, p), os.path.join(HERE, 'tests_l2', p)) if os.path.exists(x)), None); n += 1
        if full is None or sha(full) != h: bad += 1; lost.append(p)
    return n > 0 and not bad, f'{n} files' + (f'; changed: {lost}' if lost else '')

def k_outputs(q, comp):
    """K10 to K12: the outputs of one component are written, match their hashes, and its register line says that it passed"""
    name, lst, n = COMPONENTS[comp]; out = []; ok, h = hashed(lst, n)
    out.append(dict(what=f'{n} output files match out/{lst}', ok=ok, more=', '.join(x[0] for x in h)))
    L = [r for r in q.lines(comp + ' ')]; st = [r['status'] for r in L]
    out.append(dict(what='registered before it ran, ran, and passed in the register', ok=[s for s in st if s in ('registered', 'ran', 'passed')] == ['registered', 'ran', 'passed'] and 'failed' not in st, more='; '.join(f"{r['status']} {r['t']}" for r in L)))
    if comp == 'L2.C': c = [q.C['cuts'], js('L2C_runtime.json')['core_hours']]; full = q.C['matched_statistics_complete'] is True and all(v['complete'] for x in q.C['frame_families'].values() for v in x['size_check'].values())
    else: X = q.N if comp == 'L2.N' else q.F; c = [X['cuts'], js('L2NF_runtime.json')['core_hours']]; full = X['mode'] == 'full' and (not X.get('types_short_of_their_worlds') and not X.get('retest_worlds_short') if comp == 'L2.N' else not X['resampled_types_left_out'] and not X['power_tables_that_are_estimates'])
    out.append(dict(what='every study ran on its full number of worlds, no cut', ok=not c[0] and full, more=f'cuts: {len(c[0])}'))
    pre = q.C if comp == 'L2.C' else q.N if comp == 'L2.N' else q.F
    if comp != 'L2.C': out.append(dict(what='the code files it names by hash are the files of the tree', ok=all(sha(os.path.join(HERE, p)) == h for p, h in pre['files'].items()), more=f"{len(pre['files'])} files"))
    if comp == 'L2.F': out.append(dict(what='the hash of its run-time file is the one the run recorded', ok=sha(o('L2NF_runtime.json')) == next(v for k, v in json.load(open(os.path.join(HERE, 'cache', 'dev', 'C3', 'DONE.json')))['outputs'].items() if k.endswith('L2NF_runtime.json')), more='cache/dev/C3/DONE.json'))
    return out

def s3_rows(q):
    """the S3 checks of the acceptance run: which lib files and other files they rest on, and whether each has the hash that the run recorded"""
    out = []
    for cid, c in q.acc['s3']['checks'].items():
        libs = {p: sha(os.path.join(HERE, p)) == h for p, h in c['lib_files'].items()}; other = {p: os.path.exists(os.path.join(lib.ROOT, p)) and sha(os.path.join(lib.ROOT, p)) == h for p, h in c['other_code'].items()}
        out.append(dict(id=cid, passed=c['passed'], counted_in_k=c['counted_in_k'], same_as=c['same_as'], reads=c['reads'], lib_files_unchanged=all(libs.values()), lib_files=sorted(libs), other_files_unchanged=all(other.values()), rerun=False))
    return out

def budget(q):
    c, n = js('L2C_runtime.json'), js('L2NF_runtime.json'); s = next(r for r in q.k['runtime'] if r['statistic'] == 'together'); p = float(s['cpu_seconds']) / 3600
    used = [('L2.C', c['core_hours'], 30.0, 'out/L2C_runtime.json'), ('L2.P', p, 30.0, 'out/power.csv, rows runtime'), ('L2.N and L2.F', n['core_hours'], 12.0, 'out/L2NF_runtime.json')]
    return dict(parts=[dict(part=a, core_hours=round(b, 4), budget=c_, source=d) for a, b, c_, d in used], used=round(sum(x[1] for x in used), 4), budget=72.0, within=all(x[1] <= x[2] for x in used), cuts=list(q.C['cuts']) + list(q.N['cuts']) + list(q.F['cuts']))

def compare(q):
    """the rows of the rerun beside the rows of the acceptance run"""
    a = {r['id']: r for r in q.acc['checks']}; b = {r['id']: r for r in q.rerun['checks']}; out = []
    for i in dict.fromkeys([*a, *b]):
        x, y = a.get(i), b.get(i); st = collections.Counter(c[2] for c in (y or dict(checks=[]))['checks']); off = [c[1] for c in (y or dict(checks=[]))['checks'] if c[2] == 'DEFERRED']; bad = [c[1] for c in (y or dict(checks=[]))['checks'] if c[2] == 'FAIL']
        out.append(dict(id=i, decides=(y or x)['decides'], acceptance_run=None if x is None else x['pass'], rerun=None if y is None else y['pass'], rerun_line=clean(y['line']) if y else 'no row in the rerun', deferred_s3_checks=off, failing_checks=bad, counts=dict(st)))
    return out

FIGURES = (r'(?<![\d.])[-\u2212]?71\.44\s?%?', r'(?<![\d.])[-\u2212]?65\.51\s?%?')
def clean(t):
    """V0.11's two published benchmark values (they stand in PREREG-2's row L2-14) are not repeated in an account that holds no market outcome"""
    for i, p in enumerate(FIGURES): t = re.sub(p, '[figure in PREREG-2, row L2-14]', t)
    return t

def unchanged(q):
    """nothing that was finished before this step has changed: out/, the register's earlier lines, PREREG.md"""
    out = []
    want = [x.split(None, 1) for x in open(os.path.join(BEFORE, 'out_before.sha256'), encoding='utf-8') if x.strip()]; bad = []; n = 0
    for h, p in want:
        p = p.strip().lstrip('*'); full = p if os.path.isabs(p) else os.path.join(HERE, p) if os.path.exists(os.path.join(HERE, p)) else os.path.join(OUT, os.path.basename(p))
        if os.path.basename(full) == 'trials.jsonl': continue
        n += 1
        if not os.path.exists(full) or sha(full) != h: bad.append(os.path.basename(full))
    extra = sorted(set(os.listdir(OUT)) - {os.path.basename(p.strip()) for _, p in want} - set(WRITES))
    out.append(dict(what='every file of out/ that existed before this step is unchanged, and no file beside this step\'s own was added', ok=not bad and not extra and n > 50, more=f'{n} files; changed {bad}; added {extra}'))
    old = open(os.path.join(BEFORE, 'trials_before_close.jsonl'), 'rb').read(); now = open(lib.REGISTER, 'rb').read(); out.append(dict(what='the register starts with its lines from before this step (append only)', ok=now[:len(old)] == old, more=f"{old.count(chr(10).encode())} lines before"))
    pin = open(o('prereg.sha256'), encoding='utf-8').read().split()[0]; out.append(dict(what='PREREG.md has the pinned SHA-256', ok=sha(lib.PREREG_FILE) == pin and lib.prereg_committed(lib.PREREG_FILE), more=pin[:16]))
    was = q.acc['code_sha256']; diff = sorted(p for p, h in q.code.items() if p in was and was[p] != h); new = sorted(set(q.code) - set(was)); gone = sorted(set(was) - set(q.code))
    out.append(dict(what='of the code that the acceptance run rested on, only its runner and the runner\'s tests were edited since (to accept later entries of L2_OWNER_SESSION.md)', ok=set(diff) <= {'l2_accept.py', 'tests_l2/test_accept.py'} and not gone, more=f'edited {diff}; new {len(new)}; gone {gone}')); q.newcode = new; q.edited = diff
    return out


def checks(q, final):
    """{row id: dict(id, pass, line, parts)} of the close"""
    R = {}
    def put(i, line, parts): R[i] = dict(id=i, **{'pass': all(p['ok'] for p in parts)}, line=line, parts=parts)
    put('K9', 'out/power.csv: one row per statistical arm with its bar N, var_sr, t_DSR, every size-corrected critical value and every zero-skill mean; computed after L2.C under the final rules; the hash matches', k9(q))
    put('K10', 'L2.C: outputs written and hashed', k_outputs(q, 'L2.C')); put('K11', 'L2.N: outputs written and hashed', k_outputs(q, 'L2.N')); put('K12', 'L2.F: outputs written and hashed', k_outputs(q, 'L2.F'))
    s3 = s3_rows(q); put('S3', 'no S3 check has to be rerun: every lib file they import has the hash that out/L2_accept.json recorded', [dict(what=f"{x['id']}: lib files unchanged", ok=x['lib_files_unchanged'] and x['passed'], more=', '.join(x['lib_files'])) for x in s3])
    put('unchanged', 'what was finished before this step has not changed', unchanged(q))
    b = budget(q); put('budget', 'inside the budget of 72 core-hours, no cut', [dict(what=f"{x['part']}: {x['core_hours']} of {x['budget']} core-hours", ok=x['core_hours'] <= x['budget'], more=x['source']) for x in b['parts']] + [dict(what='no cut rule of L2.B was used', ok=not b['cuts'], more=len(b['cuts']))])
    cur = q.rerun['code_signature'] == q.sig; put('rerun', "the rerun of l2_accept.py --dev belongs to the present code", [dict(what='code signature of the rerun equals the present one', ok=cur, more=q.rerun['code_signature'][:16]), dict(what='it ran with the S3 checks off', ok=q.rerun['mode'] == 'dev' and not [x for x in q.rerun['checks'] if x['id'] == 'S3-guard' and x['pass'] is not True], more=q.rerun['mode']),
        dict(what='it read L2_OWNER_SESSION.md as it is now', ok=q.rerun['owner_session_file_sha256'] == sha(OWNER), more=q.rerun['owner_session_file_sha256'][:16])])
    return R, s3, b


def vault(q):
    v = [r for r in q.rows if r.get('family') == 'vault_2025']; ran = [dict(t=r['t'], name=r['name']) for r in v if r['status'] == 'ran']; used = [dict(t=r['t'], name=r['name']) for r in v if r['status'] == 'archived']
    return dict(openings=len(ran), by_v011=sum('research_V0.11' in x['name'] for x in ran), by_v012=[x for x in ran if 'research_V0.12' in x['name']], marked_as_used=used, lines=[x['name'] for x in ran])

def record(q, final, key=None):
    R, s3, b = checks(q, final); cmp_ = compare(q); fails = [i for i, r in R.items() if not r['pass']]
    A = [c for c in cmp_ if c['decides'] and c['rerun'] is not True and not (c['rerun'] is None and c['deferred_s3_checks'])]; written = [c['id'] for c in cmp_ if not c['decides'] and c['rerun'] is False]
    own = q.own; st = collections.Counter(r['status'] for r in own)
    return dict(item='PREREG-2 section 3, batch L2: the close (K9 to K12, the rerun of K1 to K8 and K13 on the final tree)', mode='final' if final else 'dev', utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), register_key=key,
        passed=not fails and not A, owner_acceptance_required=True, failures=fails + [c['id'] for c in A], as_written_failures=written, checks=R, rerun=dict(record_sha256=q.rerun_sha, utc=q.rerun['utc'], mode=q.rerun['mode'], code_signature=q.rerun['code_signature'], failures_as_it_lists_them=q.rerun['failures'], rows=cmp_),
        s3=dict(rerun=False, why="no lib file that an S3 check imports has another hash than the one out/L2_accept.json recorded; so no line 'vault opened: research_V0.12 L2 close' was registered", checks=s3), budget=b,
        register=dict(lines=len(q.rows), distinct_keys=q.reg.T.count(), lines_by_v012=len(own), by_status=dict(st), sha256_when_read=sha(lib.REGISTER)), vault_2025=vault(q), deviations=[dict(id=a, title=clean(t)) for a, t in q.dev],
        code_sha256=q.code, code_signature=q.sig, code_added_since_the_acceptance_run=q.newcode, code_edited_since_the_acceptance_run=q.edited, prereg_sha256=sha(lib.PREREG_FILE), owner_session_file_sha256=sha(OWNER), acceptance_record_sha256=sha(o('L2_accept.json')),
        note='Booleans, counts, synthetic numbers and maximum differences only; no market outcome. No other batch runs before the owner accepts this record with its deviations.')


# ===================================================================================================================== readings beside the failing scans (they decide nothing)
def scans(q):
    """what the two failing scans hit, read on the syntax tree: every call that starts a process, and every deflated-Sharpe call with its var_sr"""
    import ast
    import l2_k4
    fs = l2_k4.research_python_files(); hits = [dict(file=a.replace(os.sep, '/'), line=b, call=c) for a, b, c in l2_k4.spawn_calls(fs)]; git = []
    for h in hits:
        tree = ast.parse(open(os.path.join(HERE, h['file']), encoding='utf-8').read())
        call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and n.lineno == h['line'] and isinstance(n.func, ast.Attribute) and n.func.attr == h['call'].split('.')[1]); text = ast.unparse(call.args[0]) if call.args else ''
        h['starts'] = 'the running Python (sys.executable)' if 'sys.executable' in text else text[:120]; h['git'] = bool(re.search(r"\bgit\b", ast.unparse(call))); git.append(h['git'])
    calls = []
    for p in sorted(glob.glob(os.path.join(HERE, '*.py'))):
        for n in ast.walk(ast.parse(open(p, encoding='utf-8').read())):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'dsr': calls.append(dict(file=os.path.basename(p), line=n.lineno, passes_var_sr=any(k.arg == 'var_sr' for k in n.keywords) or len(n.args) >= 6))
    dp = os.path.join(BEFORE, 'diag', 'diag_acc.json'); diag = json.load(open(dp, encoding='utf-8')) if os.path.exists(dp) else None
    return dict(what='readings beside the failing scans; they decide nothing and change no row (D-V12-L2-25)', research_files=len(fs), process_starts=hits, git_call_among_them=any(git), dsr_calls=calls, every_dsr_call_passes_var_sr=all(c['passes_var_sr'] for c in calls),
        runner_tests_without_the_one_call=None if diag is None else dict(passed=sum(v == 'PASS' for v in diag['rows'].values()), of=len(diag['rows']), calls_left_out=diag['calls_ignored'], file='cache/tmp/close/diag/diag_acc.json', sha256=sha(dp)))

def negative_nodes():
    """(worlds with a negative reconciled node, all PW worlds of TFR), from L2.P's checkpoints"""
    import numpy as np
    seen = {}
    for p in sorted(glob.glob(os.path.join(HERE, 'cache', 'dev', 'C2', 'ckpt_*', 'TFR_PW_*.npz'))):
        with np.load(p, allow_pickle=False) as z: seen[os.path.basename(p)] = (int((z['TFR_neg'].reshape(len(z['TFR_neg']), -1).sum(1) > 0).sum()), len(z['TFR_neg']))
    return sum(a for a, _ in seen.values()), sum(b for _, b in seen.values())


# ===================================================================================================================== the report
WORDS = {   # each arm's question in plain words (from PREREG-2, section 0)
    'HV1': 'Does the harvest ladder cost money against an account that simply holds the same share of BTC each day?', 'HV2-buy': 'Does the R3 gate on harvest buys cost or save money, compared with buying without it?',
    'HV2-soft': 'The same question for the softened gate (a quarter lot while the gate is shut).', 'MV1': "Where the owner's fixed 0.5% move changes a decision, does it change the result?",
    'CMQ': 'Is the depth of a counter-move better forecast when the trend is known?', 'CMR R-up': 'After a rise of 0.5% inside a falling trend, does the fall go on more than a matched control says?', 'CMR F-down': 'After a fall of 0.5% inside a rising trend, does the rise go on more than a matched control says?',
    'TFR': "Do volatility forecasts that are made consistent across the time frames beat the bot's own?", 'TFB': "Is the B7.5 price band as good as the bot's present band at this frame?", 'TWF': "Does a fill model that knows the market state predict the sleeve's real fills better than the fixed rule?"}
def words(a): return WORDS.get(a) or WORDS.get(a.split('-')[0]) or WORDS['CMR ' + a.split()[-1]]
def cell(x): return str(x).replace('|', '\\|').replace('\n', ' ')
def tab(head, rows): return ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)] + ['| ' + ' | '.join(cell(c) for c in r) + ' |' for r in rows] + ['']
def src(*names): return ['Source: ' + ', '.join(f'`{n}`' for n in names) + '.', '']
def CVU(r): return abs(float(r[next(k for k in r if k.startswith('critical_value') and 'used' in k)]))
def median(v): v = sorted(v); n = len(v); return (v[(n - 1) // 2] + v[n // 2]) / 2
def yes(b): return 'pass' if b is True else 'not run' if b is None else 'FAIL'


def front(q, rec):
    A = q.arms; ok = [a for a, r in A.items() if r['label'] == 'test']; est = [a for a, r in A.items() if r['label'].startswith('estimate')]; b = rec['budget']; fails = rec['failures']; L = []
    L += ['# Batch L2 of PREREG-2: the close', '', f"Written by `l2_close.py` on {rec['utc'][:10]}. This is an account of the preparation, not of a market test: every number is a count, a file property or a result on made-up (synthetic) price paths. No market return, score or test statistic was read for it.", '',
          '**No other batch of PREREG-2 (TF0, P0, MV, HV, CM, TF, DX, FW) runs before the owner has accepted this record with its deviations.**', '', '## In plain words', '', '### What L2 was for', '',
          f"Before any of the {len(A)} planned tests may look at the market, L2 had to do three things. It repaired 23 weak points of the research library and proved each repair. It measured, on synthetic prices, how often each test would raise a false alarm, and corrected the bar where that happened too often. And it measured how likely each test is to find an effect of the size that would matter, if that effect exists. A test that would mostly miss such an effect is not allowed to give a yes or no.", '']
    state = (f"The calibration is complete: every part ran on its full number of synthetic worlds, inside the time budget. The acceptance checks do **not** all pass on the final code: {len(fails)} rows fail ({', '.join(fails)}). Their two causes are known and change no number (section 1 and D-V12-L2-25), but the registered rule is that all must pass, so this record says 'not passed'." if fails else
             'The calibration is complete: every part ran on its full number of synthetic worlds, inside the time budget. Every acceptance check passes on the final code.')
    L += ['### Where L2 stands', '', state, '', '### What may now be tested', '', f'{len(ok)} of the {len(A)} tests are strong enough (they find an effect of the size of interest in at least half of the synthetic worlds, in their worst world):', '']
    L += tab(['test', 'the question', 'chance to find an effect of the size of interest', 'smallest effect it finds in 80% of the worlds'], [[a, words(a), pc(A[a]['power_at_delta_star']), (pc(A[a]['mde80']) + ' lower forecast loss') if a.startswith('CMQ') else f"{f(A[a]['mde80'])} of the remaining volatility ({f(A[a]['mde80_bp_per_event'], 1)} bp per event)"] for a in ok])
    rd = lambda a, w: next(r for r in q.k['reading'] if r['arm'] == a and r['reading'] == w)
    L += [f"Two cautions. For CMR-4h part of the chance comes from a lean of the statistic itself; without the lean it is {pc(rd('CMR-4h R-up', 'daily average, centred')['power_at_delta_star'])} and {pc(rd('CMR-4h F-down', 'daily average, centred')['power_at_delta_star'])}, still above half (section 7). For CMQ the chance holds only if real forecast errors scatter as little as the synthetic ones; the batch that runs it has to print the real scatter beside its result.", '', '### What may not be tested', '',
          f'{len(est)} tests are too weak for a yes or no. They may still be run, but only as an estimate with its uncertainty, and nothing may be decided from them:', '']
    why = {'HV1': f"The bar for a question that was asked before is a t of {f(A['HV1']['seen_bar'], 2)}, {f(CVU(A['HV1']), 2)} after the size correction. That is too high: the test finds a cost of 2 points a year in no synthetic world of the worst kind.",
           'HV2': f"One side of each comparison cannot be read: on that side the size correction is about {f(A['HV2-buy']['kappa_high'], 0)}-fold (buy) and {f(A['HV2-soft']['kappa_low'], 0)}-fold (soft). The other side can see something, with a typical chance of {pc(side(q, 'HV2-buy', 'gated ahead')[0], 0)} and {pc(side(q, 'HV2-soft', 'variant ahead')[0], 0)}. So a harvest gate that saves money, or a softening that earns money, can be seen in part of the worlds; the opposite cannot.",
           'MV1': 'In all synthetic worlds the 0.5% move never changes a decision, so there is nothing to measure. The census MV0 decides whether it runs at all.', 'CMR-1h': f"At 1 hour the chance is {pc(A['CMR-1h R-up']['power_at_delta_star'])} and {pc(A['CMR-1h F-down']['power_at_delta_star'])}.",
           'TFR': f"The five volatility tests reach {pc(min(float(A[a]['power_at_delta_star']) for a in A if a.startswith('TFR')))} to {pc(max(float(A[a]['power_at_delta_star']) for a in A if a.startswith('TFR')))}.", 'TFB': f"The bar for these repeated questions is a t of {f(A['TFB-2h']['seen_bar'], 2)}; no synthetic world of the worst kind reaches it."}
    L += [f'- **{k}.** {v}' for k, v in why.items()] + ['', f"TWF, the only forward test planned from the start, will be scored but cannot be promoted: its chance is {pc(A['TWF']['power_at_delta_star'], 0)} against the 80% that PREREG-2 asks for (label: forward-descriptive).", '',
          'A high bar for a repeated question has a reason. The bar grows with the number of earlier tries and with how widely their results scattered. The earlier tries were measured on one window only, so even pure noise scatters widely there and the bar is higher than luck alone needs. That makes a false alarm nearly impossible and a real but modest effect nearly invisible.', '',
          '### What the owner has to accept', '',
          f"1. The record as it stands, with its {len(rec['deviations'])} numbered deviations (section 15). A deviation is a place where L2 did something else than the registered text, or had to choose a reading.", f"2. Six registered sentences do not hold as written ({', '.join(x.replace('-as-written', '') for x in rec['as_written_failures'])}). Each stands beside the reading that was used instead (sections 2 and 15).",
          ('3. The failing rows: either the two small repairs that D-V12-L2-25 describes, followed by a new close, or a written decision that the two scans are read by what they are meant to forbid.' if fails else '3. That D-V12-L2-25 is settled: every row of the rerun passes.'),
          "4. The forward rules' weak spot: the re-test of the harm monitor's tuning (D5.6) failed, so its untuned setting stays, and the extra safety rule e-LOND then blocks most promotions that would be deserved (sections 8 and 9).", '5. Accepting this record does **not** accept the seven proposed changes to PREREG-2 (section 12). Each needs its own yes or no before the batch it concerns.', '', 'The numbers of this page are explained in sections 1, 5, 6 and 7.', ''] + src('out/power.csv', 'out/L2_accept.json', 'out/L2_close.json')
    return L

def side(q, arm, s, set_='PW'):
    """(median, min, max, n) of the power over the gate states of one world set in which one side is ahead"""
    v = [float(r['power_at_delta_star']) for r in q.states[arm] if r['side'].strip() == s and r['world_type'] == set_ and num(r['power_at_delta_star']) is not None]
    return median(v), min(v), max(v), len(v)


def acceptance(q, rec):
    a, rows = {r['id']: r for r in q.acc['checks']}, {r['id']: r for r in rec['rerun']['rows']}; L = ['## 1. Acceptance: K1 to K13', '']
    L += [f"Two runs stand behind this table. The **acceptance run** of {q.acc['utc']} is the one recorded run with the checks that read the last year (S3); it passed. The **rerun** of {q.rerun['utc']} is `l2_accept.py --dev` on the final code, with the S3 checks off. K9 to K12 are checked by this close.", '']
    T = []
    for k in ('K1', 'K2', 'K3', 'K4', 'K5', 'K6', 'K7', 'K8'): r = rows[k]; T.append([k, yes(r['acceptance_run']), yes(r['rerun']) + (f" (its S3 checks were off: {len([i for i in rows if rows[i]['deferred_s3_checks'] and rows[i]['rerun'] is None])} lines not run)" if k == 'K2' else ''), clean(r['rerun_line'])])
    for k in ('K9', 'K10', 'K11', 'K12'): r = rec['checks'][k]; T.append([k, 'not yet due', yes(r['pass']), r['line'] + f" ({sum(p['ok'] for p in r['parts'])} of {len(r['parts'])} parts)"])
    r = rows['K13']; T.append(['K13', yes(r['acceptance_run']), yes(r['rerun']), clean(r['rerun_line'])]); L += tab(['check', 'acceptance run', 'at the close', 'line at the close'], T)
    o_ = [x for x in ('S3-guard', 'L2-rules', 'K2-harness', 'runner', 'run-rules') if x in rows]; L += ['Four further groups of rows decide the run as well, and one that the run kept its own rules:', ''] + tab(['row', 'acceptance run', 'at the close', 'line at the close'], [[x, yes(rows[x]['acceptance_run']), yes(rows[x]['rerun']), rows[x]['rerun_line']] for x in o_])
    s = rec['scans']
    if rec['failures']:
        L += ['**Why rows fail at the close.** The code of the library and of the repairs has not changed since the acceptance run. Two scans that read the source text of all research files now also read the files that the calibration added, and each finds one place:', '',
              f"1. A test starts a process: {', '.join(x['file'] + ' line ' + str(x['line']) for x in s['process_starts'])}. It starts {s['process_starts'][0]['starts'] if s['process_starts'] else 'nothing'}, not git (git among the calls: {'yes' if s['git_call_among_them'] else 'no'}). K4 as registered forbids git calls; K4 as built forbids every process. The rows K4, L2-17, K1 and runner depend on this scan. " + (f"Without that one call the runner's own tests pass {s['runner_tests_without_the_one_call']['passed']} of {s['runner_tests_without_the_one_call']['of']} (a diagnostic run, not an acceptance result)." if s['runner_tests_without_the_one_call'] else ''),
              f"2. V0.11's check A9 looks for the text `var_sr` before the first closing bracket of a deflated-Sharpe call. One call has a bracket inside its first argument, so the pattern stops too early. Read as code, {sum(c['passes_var_sr'] for c in s['dsr_calls'])} of {len(s['dsr_calls'])} calls pass `var_sr`. The rows A9, K2 and K2-harness depend on this scan.", '',
              'Nothing was changed to make a row pass. D-V12-L2-25 names the two repairs and leaves the choice to the owner\'s session.', '']
    n = rec['checks']; L += ['**The parts of K9 to K12 and the close\'s own checks:**', ''] + tab(['row', 'what was checked', 'result', 'detail'], [[k, p['what'], 'pass' if p['ok'] else 'FAIL', p['more']] for k in ('K9', 'K10', 'K11', 'K12', 'unchanged', 'rerun') for p in n[k]['parts']])
    return L + src('out/L2_accept.json', 'out/L2_close.json')

def repairs(q, rec):
    a, rows = {r['id']: r for r in q.acc['checks']}, {r['id']: r for r in rec['rerun']['rows']}; pre = {}
    for ln in open(lib.PREREG_FILE, encoding='utf-8'):
        m = re.match(r'\| (L2-\d+) \| (.+?) \| (.+?) \| (.+) \|$', ln.strip())
        if m and m.group(1) not in pre: pre[m.group(1)] = re.sub(r'\*\*', '', m.group(2))
    L = ['## 2. The 23 repairs and their acceptance lines', '', "The defect is quoted from PREREG-2's table L2.1; the line is the one of the acceptance run (which includes the S3 checks). The last column is the rerun at the close.", '']
    L += tab(['item', 'defect (PREREG-2, L2.1)', 'acceptance line', 'acceptance run', 'at the close'], [[i, clean(pre[i]), clean(a[i]['line']), yes(a[i]['pass']), yes(rows[i]['rerun']) + (f" ({len(rows[i]['deferred_s3_checks'])} S3 check off)" if rows[i]['deferred_s3_checks'] else '')] for i in (f'L2-{n}' for n in range(1, 24))])
    L += ['### What does not hold as written', '', 'These registered sentences were tested as written, do not hold, and stay in the record beside the reading that decides (PREREG-2, section 2.14):', ''] + tab(['row', 'as written', 'the reading adopted', 'decision'], [[w, clean(a[w]['line']), f"{r}: {clean(a[r]['line'])}", d] for w, r, d in (('L2-4-before-value-as-written', 'L2-4', 'D-V12-L2-6'), ('L2-5-as-written', 'L2-5', 'D-V12-L2-15'), ('A4-fixedb-as-written', 'A4', 'D-V12-L2-4'), ('L2-23-as-written', 'L2-23', 'D-V12-L2-2'), ('A6-rerun-as-written', 'A6', 'D-V12-L2-13'), ('A6-entry-points-as-written', 'A6', 'D-V12-L2-13'))])
    L += ["### V0.11's acceptance checks under the repaired library (K2)", ''] + tab(['line', 'acceptance run', 'at the close', 'line of the acceptance run'], [[i, yes(a[i]['pass']), yes(rows[i]['rerun']), clean(a[i]['line'])] for i in ('A1', 'A2', 'A2b', 'A3', 'A3b', 'A3c', 'A4', 'A4_power_of_tests', 'A5', 'A6', 'A7', 'A8', 'A9', 'A10', 'A10b', 'stats_closed_forms')])
    s = q.acc['spa_audit']['summary']; L += [f"### The count of V0.11's stored SPA runs (D-V12-L2-7)", '', f"L2-5's second defect could have touched stored V0.11 results. A count-only audit repeated {s['runs_on_stored_input']} runs ({s['calls_replayed']} calls, {s['draws_replayed']:,} draws) on their stored inputs. Runs with a count above zero: **{s['runs_with_a_count_above_zero']}**, so there is no run to name and no V0.11 verdict to look at again. {s['stored_spa_results_found']} stored results were found; the inputs of {' and '.join(s['inputs_not_stored'])} are not stored, {', '.join(s['never_ran'])} never ran, and {s['synthetic_checks_replayed']} were synthetic checks.", '']
    return L + src('out/L2_accept.json', 'out/L2_audit_spa.json', 'PREREG.md')

def snapshot(q, rec):
    k = js('app_snapshot_k5_fix1.json'); pr = json.load(open(os.path.join(HERE, 'cache', 'app_snapshot', 'PROVENANCE.json')))
    return ['## 3. The snapshot of the bot\'s code', '', f"Research reads the bot's modules only from a frozen copy. Source commit: `{k['commit']}`. The copy holds {k['hash_files']} files, {len(k['imported'])} of them modules, found by walking the imports; {len(k['hash_mismatch'])} hashes differ, {len(k['imported_outside_snapshot'])} modules are loaded from outside. The SHA-256 of its hash list is `{sha(o('app_snapshot.sha256'))}`; at the close it equals the one of the acceptance run: {'yes' if sha(o('app_snapshot.sha256')) == q.acc['snapshot_list_sha256'] else 'NO'}.", ''] + src('out/app_snapshot_k5_fix1.json', 'out/app_snapshot.sha256', 'cache/app_snapshot/PROVENANCE.json')

def register(q, rec):
    r, v = rec['register'], rec['vault_2025']; own = [x for x in q.own if x['family'] != 'vault_2025']; g = collections.OrderedDict()
    for x in own: g.setdefault(x['key'], []).append(x)
    st = collections.Counter(x['status'] for x in own); ex = [k for k, x in g.items() if x[0]['family'] == 'infrastructure']; L = ['## 4. The register and the openings of the last year (vault_2025)', '']
    L += [f"The register `out/trials.jsonl` began as a byte copy of V0.11's (1,493 lines, 678 keys: K3). When the close read it, it held {r['lines']:,} lines with {r['distinct_keys']} distinct keys; V0.12 wrote {r['lines_by_v012']} lines. Without the vault lines these are {len(g)} keys, {len(ex)} for infrastructure and {len(g) - len(ex)} deterministic, and no hypothesis test: L2 has no statistical arm. By status: " + ', '.join(f'{n} {s}' for s, n in st.most_common()) + '. The lines of the close itself come after this count.', '',
          f"**Openings of vault_2025: {v['openings']}.** {v['by_v011']} are V0.11's, copied with the register. {len(v['by_v012'])} are V0.12's:", '']
    why = {'vault opened: research_V0.12 L2 acceptance': "The one acceptance run. It ran the 12 identity checks that read rows dated 2025-12-09 or later, each once, and was marked as used when it ended.", 'vault opened: research_V0.12 L2': "Entered late. Checks of the repair phase had already read S3 rows (stored quotes, minutes and lending rows) before a line stood in the register, although PREREG-2 says that L2 needs none. D-V12-L2-1 lists the reads. This line covers the repair phase and opens nothing any more."}
    L += tab(['time (UTC)', 'line', 'why'], [[x['t'], x['name'], why.get(x['name'], 'see the register')] for x in v['by_v012']]) + ["The close opened nothing. The 29 lines of V0.11, in order: " + '; '.join(x.replace('vault opened: research_V0.11 ', '') for x in v['lines'] if 'research_V0.11' in x) + '.', '']
    L += ['### The S3 checks: quoted, not rerun', '', f"An S3 check is repeated at the close only if a library file it uses has changed. None has: {sum(x['lib_files_unchanged'] for x in rec['s3']['checks'])} of {len(rec['s3']['checks'])} checks rest on library files with the recorded hashes, {sum(x['other_files_unchanged'] for x in rec['s3']['checks'])} also on unchanged test files. So these lines are quoted from the acceptance run of {q.acc['utc']} and **were not rerun**. They compare stored files and code; they print booleans, counts and largest differences, never a market result.", '']
    lines = {}
    for row in q.acc['checks']:
        for c in row['checks']: lines.setdefault(c[1], []).append((row['id'], c[3]))
    L += tab(['check', 'what it reads', 'result', 'counts in K', 'what it checks'], [[x['id'], x['reads'], 'pass' if x['passed'] else 'FAIL', 'yes' if x['counted_in_k'] else f"no (same computation as {x['same_as']})", clean(lines[x['id']][0][1]) if x['id'] in lines else ''] for x in rec['s3']['checks']])
    return L + src('out/trials.jsonl', 'out/L2_accept.json')

def calibration(q, rec):
    C, D, V = q.C, q.D, q.vs; P = C['program']; w, t = P['as_written'], P['tighter']; con = P['conditions']; L = ['## 5. Calibration (L2.C and component C0): what is written down now', '', '### The bars of the questions that were asked before', '']
    L += tab(['arm', 'bar N', 'var_sr', '1/n floor', 't_DSR', 'bar in force: max(3.8, t_DSR)', 'bar at the floor'], [[k, V[k]['N'], f(V[k]['var_sr'], 6), f(V[k]['floor_1_over_n'], 6), f(V[k]['t_dsr']), f(V[k]['bar']), f(V[k]['bar_at_floor'])] for k in ('HV1', 'CMR', 'TFB')])
    L += [f"var_sr is the spread of the earlier arms' daily Sharpe ratios ({V['HV1']['arms_in_variance']} values in F-SLEEVE, {V['TFB']['arms_in_variance']} in F-DIST). **What the high bars mean, in plain words:** V0.11 measured its arms on 1,438 days, the arms here have 2,899 days, so pure noise alone would already give bars of about 5.37 (HV1), 6.43 (CMR) and 5.29 (TFB) (arithmetic, `L2_OWNER_SESSION.md`, D-V12-L2-17). The measured bars are higher still. They are not lowered after the fact. The bar N of the arms that are new: " + '; '.join(f"{k} {V[k]['N']}" for k in V if V[k]['seen'] == 'False') + '.', ''] + src('out/var_sr.csv', 'out/power.csv')
    L += ['### The screen for the whole program', '', f"On {w['null_worlds']:,} synthetic worlds without any effect, with all {len(P['arms'])} in-sample arms run together, at least one false pass happens in {pc(w['program_fwer'], 2)} of them (standard error {pc(w['program_fwer_se'], 2)}).", '']
    L += tab(['quantity', 'the screen as written', 'the tighter screen (each new arm also needs a pooled t of 3)', 'limit'], [['at least one false pass (program FWER)', pc(w['program_fwer'], 2), pc(t['program_fwer'], 2), 'none of its own'], ['program false discovery rate, largest of the worlds without and with effects', pc(con['program_fdr']['value'], 2), '', pc(con['program_fdr']['limit'], 0)]] +
        [[f'family {k}, at least one false pass', pc(v, 2), pc(t['family_fwer'][k][0], 2), pc(con['family_fwer_in_the_program_worlds']['limit'], 0)] for k, v in con['family_fwer_in_the_program_worlds']['values'].items()] + [[f'false discovery rate with planted effects of IR {x}', pc(w['ir_' + x]['fdr'], 2), pc(t['ir_' + x]['fdr'], 2), pc(con['program_fdr']['limit'], 0)] for x in ('0.5', '1.0')] + [[f'power per arm at IR {x} (an upper bound)', pc(w['ir_' + x]['power']), pc(t['ir_' + x]['power']), '']  for x in ('0.5', '1.0')])
    L += [f"**Label of the screen: the normal screen holds.** The tighter screen applies: {'yes' if P['tighter_screen_applies'] else 'no'}. Descriptive only: {'yes' if P['descriptive_only'] else 'no'}.", ''] + src('out/L2C.json', 'out/L2C_program.csv')
    F = C['frame_families']; full = con['frame_family_full_gate_fwer']['families']
    L += ['### How the families of frames are tested', '', "PREREG-2 allows a joint test (max-t) for a family only if its size check on synthetic worlds holds; otherwise Holm's method is used. The check failed for all four families, so **all four use Holm**. With the whole gate around it (sign, windows, hurdle), Holm keeps the false passes at or below 5% everywhere:", '']
    L += tab(['family', 'procedure', 'world type', 'worlds', 'false alarms of the bare joint test', 'false passes of the full gate with Holm', 'standard error'], [[k, full[k]['procedure'].capitalize(), wt, f"{v['worlds']:,}", pc(F[k]['size_check'][wt]['bare'], 1), pc(v['full_gate_fwer'], 2), pc(v['se'], 2)] for k in F for wt, v in full[k]['by_world_type'].items()])
    L += ["The joint test's failure has a cause in the single tests, not in the joining: a member's own test rejects too often. The factor by which its critical value would have to be raised (kappa, worst world type):", '']
    L += tab(['member', 'kappa as registered', 'world type', 'kappa of the other reading'], [[m, f(v['kappa']), v['worst_world_type'], next((f"{f(F[k]['single_tests'][o_]['kappa_in_the_worst_world_type'][m]['kappa'])} ({'not centred' if o_ == 'uncentred' else 'centred on its null mean'})" for o_ in F[k]['single_tests'] if o_ != 'registered'), 'none')] for k in F for m, v in F[k]['single_tests']['registered']['kappa_in_the_worst_world_type'].items()]) + src('out/L2C.json', 'out/L2C_frames.csv', 'out/L2C_single_tests.csv')
    M = C['matched_statistics']; W = lambda x: f"PW cell {x['cell']}" + (f", gate shut {pc(x['gate_closed_share'], 0)} of the time in episodes of {x['gate_episode_days']} days" if x['gate_closed_share'] else '') + f", {x['worlds']:,} worlds"
    L += ['### Size-corrected critical values of the harvest statistics', '', 'The binding value is the more extreme of two: over all worlds, and over the worlds that have a test. "Low" is the side of a drag (HV1) or of a saving gate; "high" the other side.', '']
    L += tab(['statistic', 'nominal', 'low: kappa', 'low: critical value', 'low: set by', 'high: kappa', 'high: critical value', 'high: set by'], [[k.replace('hv1', 'HV1').replace('hv2_', 'HV2-').replace('|day', ', daily match (primary)').replace('|bar', ', match per bar (reading)'), f(v['nominal']), f(v['kappa_low']), f(v['corrected_low']), W(v['where_low']), f(v['kappa_high']), f(v['corrected_high']), W(v['where_high'])] for k, v in M.items()])
    b = M['hv2_buy|day']; L += [f"HV2-buy's factor of {f(b['kappa_high'], 1)} rests on {b['where_high']['worlds']} worlds in which the two ladders hardly ever differ; over all worlds of that cell it is {f(b['two_sets']['all worlds, t = 0 for a world without a test']['kappa_high'], 1)}. Such worlds have a tiny variance and a centre that is not zero, and that makes t huge (consequence (a) of D-V12-L2-18).", ''] + src('out/L2C.json', 'out/L2C_harvest_cv.csv', 'out/power.csv')
    Z = C['zero_skill_extremes_pts_yr']; nm = {'hv1': 'HV1', 'hv2_buy': 'HV2-buy', 'hv2_soft': 'HV2-soft', 'mv1': 'MV1'}; z = {r['statistic']: r for r in q.k['zero_skill_centre']}; zk = [k for k in Z if k.endswith('|day') and '|p05|1000|' in k]
    L += ['### Zero-skill means of the harvest statistics', '', 'What each statistic shows on prices without any drift, in points a year of the sleeve. The arm is centred on the end that makes its claim harder. Main setting: 1,000 USD, no fee, 2 bp a side, a fill 0.05% through the level.', '']
    L += tab(['statistic', 'most negative of the four driftless cells', 'least negative', 'number of lots from'], [[nm.get(k.split('|')[0], k), f(Z[k]['centre_most_negative'], 4), f(Z[k]['centre_least_negative'], 4), 'the sleeve\'s value' if Z[k]['n_rule'] == 'value' else Z[k]['n_rule']] for k in zk])
    h = C['hv1_proposal_condition_at_85_usd']; L += [f"MV1's two ladders are identical in every driftless world, so its mean is {f(Z['mv1|p05|1000|raw']['centre_most_negative'], 0)}. All {len(Z)} centres (every size, cost level, fill rule and match) and all {len(q.k['zero_skill_mean'])} means stand in `out/power.csv` (rows `zero_skill_centre` and `zero_skill_mean`). For an owner proposal from HV1, its mean at 85 USD must lie below {f(h['mean_must_be_below_pts_yr'], 4)} points a year (the zero-skill mean is {f(h['most_negative_pts_yr']['value'], 4)} with lots by the sleeve's value and {f(h['most_negative_pts_yr']['price'], 4)} with lots by price).", ''] + src('out/L2C.json', 'out/L2C_harvest_mu0.csv', 'out/power.csv')
    ew = F['CMR']['event_weighted_null_mean']['by_member']; L += ["### CMR's lean without any effect, and which form the proposed rule selects", '', "On worlds without drift, CMR's registered daily average is not zero: busy days count each event for less, and moves that go on have more events. The average over events is zero. Unit: remaining volatility (sigma_rem), natural sign.", '']
    L += tab(['member', 'world type', 'worlds', 'daily average (registered)', 'average over events', 'standard error', 'within 0.005 of zero'], [[m, wt, f"{v['worlds']:,}", f(v['daily_average'], 4), f(v['event_weighted'], 5), f(v['se'], 5), 'yes' if v['event_weighted_within_0_005_of_zero'] else 'NO'] for m, x in ew.items() for wt, v in x.items()])
    allin = all(v['event_weighted_within_0_005_of_zero'] and abs(v['event_weighted']) <= .005 for x in ew.values() for v in x.values()); rd = lambda a, w_: next(r for r in q.k['reading'] if r['arm'] == a and r['reading'] == w_)
    L += [f"The owner's session fixed the rule before any value was known: the event-weighted estimate if its mean without effect is within 0.005 on every driftless world type, otherwise the centred daily average. **The finished runs select {'the event-weighted estimate' if allin else 'the centred daily average'}.** " + 'Power of that form: ' + ', '.join(f"{a} {f(rd(a, 'event-weighted' if allin else 'daily average, centred')['power_at_delta_star'], 4)}" for a in ew) + '. It is in force only after the owner has approved it (section 12).', ''] + src('out/L2C.json', 'out/L2C_null_means.csv', 'out/power.csv')
    c = D['composition']; L += ['### The discount for the last year (S3)', '', f"S3 has been looked at many times, so a good value there is worth less. The discount is the t that the best of K tests without skill reaches in 5% of the cases. **K = {c['primary']}**, made of:", ''] + tab(['part', 'count'], [[k, v] for k, v in c['parts'].items()] + [['**K**', sum(c['parts'].values())]])
    L += tab(['K', 'what it stands for', 'discount t', 'discount t with Newey-West (10 lags)'], [[k, 'the one in force' if k == str(c['primary']) else c['sensitivity'][k], f(v['discount_t']), f(v['discount_nw10_t'])] for k, v in D['by_K'].items()])
    return L + ["The 11 checks of L2 are the 10 of the acceptance run and L2-1 (d) (D-V12-L2-1 item 6, D-V12-L2-14).", ''] + src('out/L2C_discount.json')

def power(q, rec):
    A = q.arms; L = ['## 6. The power table (L2.P)', '', 'Power is the share of synthetic worlds with a real effect of the size of interest in which the full rule passes, in the worst world cell. Below 0.5 the arm is an estimate. Labels follow from the rows (checked in section 1, K9).', '']
    mde = lambda r: (r['mde80'] or '') if num(r['mde80']) is None else f(r['mde80'], 4)
    L += tab(['arm', 'size of interest', 'unit', 'power there', 'standard error', 'worst world', 'smallest effect at 80%', 'bar N', 'bar in force', 'gate label'], [[a, f(r['delta_star'], 4).rstrip('0').rstrip('.'), r['unit'], f(r['power_at_delta_star'], 4) if num(r['power_at_delta_star']) is not None else r['power_at_delta_star'], f(r['power_se'], 4) if r['power_se'] else '', r['binding_world'], mde(r), r['bar_N'], f(r['seen_bar']) if r['seen_bar'] else 'none', '**' + r['label'] + '**'] for a, r in A.items()])
    rd = lambda a, w_: next(r for r in q.k['reading'] if r['arm'] == a and r['reading'] == w_)
    two = lambda w_: ' and '.join(f(rd(a, w_)['power_at_delta_star'], 4) for a in ('CMR-4h R-up', 'CMR-4h F-down'))
    L += ['These rows are not to be quoted alone (section 7 gives the reasons):', '',
          f"- **CMR-4h:** {f(A['CMR-4h R-up']['power_at_delta_star'], 4)} and {f(A['CMR-4h F-down']['power_at_delta_star'], 4)} as registered, {two('event-weighted')} with every event counted once, {two('daily average, centred')} centred. Part of the registered power is the statistic's own lean.",
          '- **CMQ:** the power holds at the synthetic scatter. At a scatter of 0.3, 0.55 and 0.8 it is ' + '; '.join(f"{', '.join(f(A[x]['power_at_dispersion_' + d_], 4) for d_ in ('0.3', '0.55', '0.8'))} ({x})" for x in ('CMQ-4h', 'CMQ-12h')) + '.',
          f"- **HV1 and HV2:** a world in which the two ladders never differ has no test and counts as no pass. In HV2 one side of each comparison sets the 0; the other side has a median power of {f(side(q, 'HV2-buy', 'gated ahead')[0], 2)} (buy) and {f(side(q, 'HV2-soft', 'variant ahead')[0], 2)} (soft).",
          f"- **TFR:** the worst world type HW plants a smaller gain ({pc(min(float(A[x]['realised_gain_on_hw']) for x in A if x.startswith('TFR')), 2)} to {pc(max(float(A[x]['realised_gain_on_hw']) for x in A if x.startswith('TFR')), 2)}) than the size of interest ({pc(A['TFR-1h']['delta_star'])}).", ''] + src('out/power.csv'); cl = lambda a, wt, c='0': next(r for r in q.cells[a] if r['world_type'] == wt and r['cell'] == c)
    L += ['## 7. How each power has to be quoted', '', '**CMR-4h.** Part of the registered power is the lean of the statistic itself (section 5). The three readings:', '']
    L += tab(['arm', 'registered daily average', 'average over events', 'daily average, centred'], [[a, f"{f(A[a]['power_at_delta_star'], 4)} ({A[a]['binding_world']})", f"{f(rd(a, 'event-weighted')['power_at_delta_star'], 4)} ({rd(a, 'event-weighted')['binding_world']})", f"{f(rd(a, 'daily average, centred')['power_at_delta_star'], 4)} ({rd(a, 'daily average, centred')['binding_world']})"] for a in ('CMR-4h R-up', 'CMR-4h F-down')])
    three = [float(x) for a in ('CMR-4h R-up', 'CMR-4h F-down') for x in (A[a]['power_at_delta_star'], rd(a, 'event-weighted')['power_at_delta_star'], rd(a, 'daily average, centred')['power_at_delta_star'])]
    a, b = json.load(open(os.path.join(HERE, 'design', 'prereg_rule_power.json')))['D'], json.load(open(os.path.join(HERE, 'design', 'prereg_recheck_power.json')))['G']; ev = sum(a['rows']['4h seen 3.8']['events_per_window']); de = [ev_ / n_ for ev_, n_ in zip(a['rows']['4h seen 3.8']['events_per_window'], a['rows']['4h seen 3.8']['n_eff_per_window'])]
    r0, r1 = cl('CMR-4h R-up', 'PW'), cl('CMR-4h F-down', 'PW'); s0, s1 = cl('CMR-4h R-up', 'SR'), cl('CMR-4h F-down', 'SR')
    L += ['All six are above 0.5, so the label does not depend on the reading.' if min(three) > .5 else 'NOT all six are above 0.5: the label depends on the reading.', '',
          f"PREREG-2 expected CMR-4h to be an estimate: its sketch gave a power of at most {f(b['4h']['power_at_015'], 3)} at a bar of {f(b['bar'], 3)}. The measured value differs because the sketch used about {ev:,} events (one phase of the clock) and a stand-in design effect of {f(sum(de) / 2, 1)}. The registered arm pools the four hourly phases: {f(r0['events'], 0)} and {f(r1['events'], 0)} events (PW cell 0; {f(s0['events'], 0)} and {f(s1['events'], 0)} in SR), and the design effect measured on the worlds is {f(r0['design_effect'], 2)} and {f(r1['design_effect'], 2)} there. In SR, the worst world for the registered statistic, it is {f(s0['design_effect'], 2)} and {f(s1['design_effect'], 2)}. The effect of interest stayed as registered.", ''] + src('out/power.csv', 'design/prereg_rule_power.json (section D)', 'design/prereg_recheck_power.json (section G)')
    disp = {x: sorted(float(r['dispersion_kappa']) for r in q.cells[x]) for x in ('CMQ-4h', 'CMQ-12h')}
    L += ['**CMQ.** The power of 1.0 stands on synthetic forecast errors that scatter very little. The scatter of real errors is unknown until batch CM prints it beside its result.', ''] + tab(['arm', 'scatter in the synthetic worlds', 'power there', 'power at scatter 0.3', 'at 0.55', 'at 0.8', 'scatter at which the power is 0.5'], [[x, f"{f(disp[x][0])} to {f(disp[x][-1])}", f(A[x]['power_at_delta_star'], 4), f(A[x]['power_at_dispersion_0.3'], 4), f(A[x]['power_at_dispersion_0.55'], 4), f(A[x]['power_at_dispersion_0.8'], 4), f(A[x]['dispersion_at_power_0_5'])] for x in disp]) + src('out/power.csv')
    wt = lambda x: '; '.join(f"{r['world_type']} cell {r['cell']} {pc(r['share_of_worlds_without_a_test'])}" if r['world_type'] == 'PW' else f"{r['world_type']} {pc(r['share_of_worlds_without_a_test'])}" for r in q.cells[x] if float(r['share_of_worlds_without_a_test'] or 0) > .01)
    h1 = [r for r in q.cells['HV1'] if float(r['share_of_worlds_without_a_test'] or 0) <= .01]
    L += [f"**HV1.** Its label does not come from missing tests. Worlds in which the harvest sleeve never differs from its twin on enough days have no test and count as no pass: {wt('HV1')}. In the worst cell (PW cell 4) every world has a test and none passes; the tracking error is {f(A['HV1']['te_pts_yr'], 2)} points a year against a size of interest of {f(A['HV1']['delta_star'], 0)}, but the bar is {f(A['HV1']['seen_bar'], 2)}, {f(CVU(A['HV1']), 2)} after the size correction. For larger effects the missing tests do set the limit: up to {f(max(float(r['effect']) for r in q.k['grid'] if r['arm'] == 'HV1'), 0)} points a year the lowest power over the cells never exceeds {pc(max(float(r['power']) for r in q.k['grid'] if r['arm'] == 'HV1'), 0)}, because {pc(max(float(r['share_of_worlds_without_a_test'] or 0) for r in q.cells['HV1']), 0)} of the worlds of PW cell 8 have no test. So no smallest effect at 80% exists for HV1. With the match per bar the worst power is {f(rd('HV1', 'bar-level matched twin')['power_at_delta_star'], 3)}.", '',
          *tab(['world', 'worlds with a test', 'power over all worlds', 'power among the worlds with a test'], [[(f"PW cell {r['cell']}" if r['world_type'] == 'PW' else r['world_type']), pc(1 - float(r['share_of_worlds_without_a_test'] or 0)), f(r['power_at_delta_star'], 4), f(float(r['power_at_delta_star']) / (1 - float(r['share_of_worlds_without_a_test'] or 0)), 3)] for r in q.cells['HV1']]),
          f"**HV2.** The binding power is 0 because of **one side** of each comparison, the side with the large size correction ({f(A['HV2-buy']['kappa_high'], 1)} for buy when the variant is ahead, {f(A['HV2-soft']['kappa_low'], 1)} for soft when 'gated' is ahead; the first rests on {q.C['matched_statistics']['hv2_buy|day']['where_high']['worlds']} worlds, the second on {q.C['matched_statistics']['hv2_soft|day']['where_low']['worlds']}). The other side can see effects of 2 points a year in part of the gate states:", '']
    gm = lambda a_: max((float(r['effect']), float(r['power'])) for r in q.k['grid'] if r['arm'] == a_)
    half = lambda a_, s_: '{} of {}'.format(*(lambda v: (sum(x >= .5 for x in v), len(v)))([float(r['power_at_delta_star']) for r in q.states[a_] if r['side'].strip() == s_ and r['world_type'] == 'PW']))
    rows = []
    for x, lab in (('HV2-buy', 'the gate saves money (gated ahead)'), ('HV2-buy', 'the gate costs money (variant ahead)'), ('HV2-soft', 'the softening costs money (gated ahead)'), ('HV2-soft', 'the softening earns money (variant ahead)')):
        k = 'gated ahead' if 'gated ahead' in lab else 'variant ahead'; m_, lo, hi, n_ = side(q, x, k); sm = side(q, x, k, 'SR')[0]; rows.append([x, lab, f(m_, 3), f'{f(lo, 3)} to {f(hi, 3)}', n_, f(sm, 3)])
    L += tab(['arm', 'side', 'median power over the gate states of PW', 'range', 'gate states', 'median in SR'], rows)
    L += [f"On the side that binds, HV2 cannot see an effect: up to {f(gm('HV2-buy')[0], 0)} points a year, the end of the grid, its lowest power stays at {f(gm('HV2-buy')[1], 4)} (buy) and {f(gm('HV2-soft')[1], 4)} (soft). On the other side the power is at least 0.5 in {half('HV2-buy', 'gated ahead')} gate states (buy) and {half('HV2-soft', 'variant ahead')} (soft); it depends on the volatility and drift of the world as much as on the gate. Worlds without a test: buy {wt('HV2-buy')}; soft {wt('HV2-soft')}. With at least 30 days that matter in each window (proposal HV (a)) the binding power is {f(rd('HV2-buy', 'at least 30 days that matter in each window')['power_at_delta_star'], 3)} (buy) and {f(rd('HV2-soft', 'at least 30 days that matter in each window')['power_at_delta_star'], 3)} (soft).", '',
          f"**MV1.** Its two ladders never differ, so its power cannot be measured: {', '.join('PW cell ' + r['cell'] if r['world_type'] == 'PW' else r['world_type'] for r in q.cells['MV1'] if r['power_at_delta_star'] == 'no difference')} show no difference in any world. MV0, a count on volatility levels, decides whether MV1 runs.", '',
          f"**TFR.** The worst world type is HW, where the registered member noise is planted. It plants a smaller gain than the size of interest of {pc(A['TFR-1h']['delta_star'])}: " + ', '.join(f"{x[4:]} {pc(A[x]['realised_gain_on_hw'], 2)}" for x in A if x.startswith('TFR')) + f"; the five frames together {pc(A['TFR-1h']['realised_gain_on_hw_five_frames'], 2)}. The low power there is therefore partly the smaller planted gain; the label stands by the registered rule. In the PW worlds the power is higher ({f(min(float(r['power_at_delta_star']) for x in A if x.startswith('TFR') for r in q.cells[x] if r['world_type'] == 'PW'), 3)} to {f(max(float(r['power_at_delta_star']) for x in A if x.startswith('TFR') for r in q.cells[x] if r['world_type'] == 'PW'), 3)} over frames and cells). One point for batch TF to watch on real data: in {q.neg[0]:,} of {q.neg[1]:,} PW worlds at least one reconciled variance came out negative.", '',
          f"**TFB.** The bar of {f(A['TFB-2h']['seen_bar'], 2)} is above what the statistic can reach in most worlds: the median t at the size of interest is {f(min(float(r['median_pooled_t_at_delta_star']) for x in ('TFB-2h', 'TFB-12h') for r in q.cells[x]), 1)} to {f(max(float(r['median_pooled_t_at_delta_star']) for x in ('TFB-2h', 'TFB-12h') for r in q.cells[x]), 1)}.", '',
          f"**TWF.** Power {f(A['TWF']['power_at_delta_star'], 3)} for a Brier score 15% lower at the synthetic scatter of 1.5; 80% needs {pc(A['TWF']['mde80'])}. The scatter is measured by P0-C1. Label by section 2.10: forward-descriptive.", ''] + src('out/power.csv', 'cache/dev/C2 (checkpoints of TFR on PW, field TFR_neg)')
    lots = q.k['lots']; L += ['**Account size.** Lots of the harvest ladder in the synthetic worlds:', ''] + tab(['account (USD)', 'window', 'days', 'median lots', 'fewest', 'most'], [[r['size_usd'], r['window'], r['days'], r['lots_median'], r['lots_min'], r['lots_max']] for r in lots]) + src('out/power.csv, rows lots')
    return L

def l2n(q, rec):
    N = q.N; B = N['boundaries']; L = ['## 8. L2.N: the null for forward records, and the boundaries', '', f"The null is built from signs, not from an assumed distribution: blocks of days of V0.11's stored paired differences get random signs, so no result of them is read. {len([t for t in N['types'] if N['types'][t]['wtype'] != 1])} world types decide (three resampled pairs, three correlated synthetic ones, four with 57% or 70% zero days), {len([t for t in N['types'] if N['types'][t]['wtype'] == 1])} types without zero days are shown beside (reading of D-V12-L2-23). Calibrated: {'yes' if N['calibrated'] else 'no'}. Every record gets its label {N['label_of_every_record']}.", '']
    L += tab(['alpha', 'factor on every boundary', 'types that passed too often', 'boundary at day 196', 'at day 364', 'last boundary (day 728)', 'highest false-pass rate of the deciding types', 'type'], [[k, f(v['factor'], 6), ', '.join(v['failing']) or 'none', f(v['final'][6]), f(v['final'][12]), f(v['final'][-1]), pc(max(x['rate_final'] for x in v['types'].values()), 2), max(v['types'], key=lambda x: v['types'][x]['rate_final'])] for k, v in B.items()])
    L += [f"There are {len(N['look_days'])} looks, one every 28 days. All boundaries stand in `out/L2F.json`. Another boundary or variance method is needed: {'yes' if N['switch']['needs_an_amendment'] else 'no; none has less excess in every world type, so no amendment follows'}.", '', '**Types without zero days** (D-V12-L2-24, item 1; a loss differential of a forecast resembles them more than the deciding types): ' + N['dense_worlds']['sentence'], '']
    R = N['retests']; what = {'D5.1': 'the group-sequential test keeps at most 5% false passes and has at least the power of the mSPRT at equal size', 'D5.4': 'the fixed-b test keeps at most 5% false passes and its power is within 10% of Newey-West', 'D5.5': "a boundary method keeps at most 5% false passes and spends its alpha as planned at every look", 'D5.6': "a better scale r for the mSPRT (the e-process) gives at least 10% more power at a valid false-pass rate"}; rt = [x for x in table('L2N_retests.csv') if x['decision_world'] == 'True']
    hold = lambda e_, w_: '{} of {}'.format(sum(x['value'] == 'True' for x in rt if x['retest'] == e_ and x['boundaries'] == 'final' and x['quantity'] == w_), sum(1 for x in rt if x['retest'] == e_ and x['boundaries'] == 'final' and x['quantity'] == w_))
    looks = {w_: [set(filter(None, next(x['value'] for x in rt if x['retest'] == 'D5.5' and x['world_type'] == w_ and x['quantity'] == 'candidates|final|' + k_).split('|'))) for k_ in ('looks_outside', 'looks_above')] for w_ in dict.fromkeys(x['world_type'] for x in rt if x['retest'] == 'D5.5')}; below = [w_ for w_, (o_, a_) in looks.items() if o_ - a_]
    above = [x['world_type'] for x in rt if x['retest'] == 'D5.5' and x['quantity'] == 'candidates|final|looks_above' and x['value']]
    L += ["### The re-tests of V0.11's D5", '', "The four entries run again on the new null under D5's own rules. **All four fail**, for different reasons:" if not any(v['passed'] for v in R.values()) else "The four entries run again on the new null under D5's own rules:", '']
    L += tab(['entry', "what D5's rule asks", 'verdict', 'why'], [[k, what[k], 'pass' if v['passed'] else 'FAIL', {'D5.1': f"false passes hold in {hold('D5.1', 'size')} deciding worlds, the power comparison in {hold('D5.1', 'power')}: the price is power, not false alarms", 'D5.4': f"false passes hold in {hold('D5.4', 'size')} deciding worlds, the power comparison in {hold('D5.4', 'power')}: again power, not false alarms",
        'D5.5': f"at most 5% false passes in every deciding world for {', '.join(x for x, y in (v.get('size_alone') or {}).items() if y)}; but the final boundaries spend less than planned at the later looks in {len(below)} of {len(looks)} deciding worlds, and more than planned at the first looks in {', '.join(above) or 'none'}", 'D5.6': f"best r {f((v.get('rstar') or {}).get('365') or 0, 4)} (one year) and {f((v.get('rstar') or {}).get('730') or 0, 4)} (two years); mean power gain {pc((v.get('mean_gain') or {}).get('365') or 0)} and {pc((v.get('mean_gain') or {}).get('730') or 0)}; its false-pass rate holds: {'yes' if (v.get('size') or {}).get('365') else 'no'} and {'yes' if (v.get('size') or {}).get('730') else 'no'}"}[k]] for k, v in R.items()])
    L += ["The boundaries of the table above are used all the same: PREREG-2 replaces them only by a method with less excess in every world type, and there is none.", '']
    e = N['e_process']; d = rec['d56']
    L += ["**D5.6 is a failure, and it matters.** D5.6 asked whether the e-process (an mSPRT; it is the harm monitor and gives e-LOND's e-value) may use a better tuned scale r. The rule: at least 10% more power, and a false-pass rate at or below the nominal one. The best r of the first year has the power, but its false-pass rate is too high" + f" (up to {pc(d['365|promotion|rstar']['rate'], 2)} for a promotion and {pc(d['365|harm|rstar']['rate'], 2)} for a kill in {d['365|promotion|rstar']['world_type']}, against 5%)" + f", and over two years it gains almost nothing and is again above 5% ({pc(d['730|promotion|rstar']['rate'], 2)}). The untuned setting stays below 5% ({pc(d['365|promotion|r01']['rate'], 2)} and {pc(d['730|promotion|r01']['rate'], 2)}). So the tuning is refused and the untuned setting stays (r = 0.1, written as prior constant c = 100).",
          '', f"What that means: for stopping a harmful record (kill at e >= {f(q.F['harm']['kill_e'], 0)}) the untuned setting is safe: the highest false kill in two years among the deciding types is {pc(max(v['false_kill_730'] for k, v in e.items() if N['types'][k]['wtype'] != 1))} ({max((k for k in e if N['types'][k]['wtype'] != 1), key=lambda k: e[k]['false_kill_730'])}). For a **promotion** the same untuned number also has to clear e-LOND's bar, and there it is costly: it blocks most promotions that the test itself would allow (next section). That is why proposal FW (F) exists.", '']
    return L + src('out/L2N.json', 'out/L2N_size.csv', 'out/L2N_methods.csv', 'out/L2N_retests.csv')

def l2f(q, rec):
    F = q.F; S = F['slots']; L = ["## 9. L2.F: the fixed numbers of the forward plans", '']
    L += tab(['slot', 'pool', 'alpha', 'needed planned effect (IR)', 'weight in e-LOND', "e-LOND's bar, first promotion", 'after one promotion'], [[k, v['pool'], v['alpha'], v['threshold'] if num(v['threshold']) is not None else 'none: power of the full rule on its orders at least 0.8', v['elond_weight'], f(v['elond_bar_first'], 1), f(v['elond_bar_after_one'], 1)] for k, v in S.items()] + [['HVG', 'none', F['HVG']['alpha'], f"planned at {F['HVG']['planned_ir']}", '', '', '']])
    t = F['thresholds']; e = F['elond']; h = F['harm']; L += [f"- **Planned effect:** {F['planned_effect']}.", '- **Power at the thresholds if the variance were known:** ' + ', '.join(f"{f(v['known_variance_power_at_the_threshold'], 3)} at IR {v['threshold']} (alpha {k})" for k, v in t.items()) + f"; HVG {f(F['HVG']['known_variance_power'], 3)} at IR {F['HVG']['planned_ir']}.",
        f"- **e-LOND:** initial wealth {e['initial_wealth']}; the bar is {e['bar']}. Later records: weight {e['later_records']}.", '- **Recycling:** ' + F['recycling']['rule'] + '. In the sources pool with four records: ' + ', '.join(f(x, 4) for x in F['recycling']['sources_levels']['4']) + '.',
        f"- **Promotion:** {F['promotion']}.", f"- **Harm:** stop when the harm e-value reaches {f(h['kill_e'], 0)}, from day {h['from_day']} on. For records measured in money also: {h['return_bound']}; critical value {f(h['critical_value'], 4)}. For a source: {h['return_bound_of_a_source'].split('(a departure')[0].strip()} (a departure from the words of sections 2.10 and 12, decided in D-V12-L2-23).",
        "- **The upper 95% bound of a source record** is stored at each look and shown to nobody before the record has its verdict (D-V12-L2-24, owner's session).", f"- **Look 3 (day {F['look3']['day']}):** reads {F['look3']['reads']}; {F['look3']['rule']}. No reading in {pc(min(v['no_reading'] for k, v in F['look3']['characteristics'].items() if q.N['types'][k]['wtype'] != 1), 0)} to {pc(max(v['no_reading'] for k, v in F['look3']['characteristics'].items() if q.N['types'][k]['wtype'] != 1), 0)} of the worlds of the deciding types, so a label near its threshold can change by chance.", '']
    T = collections.defaultdict(dict)
    for r in F['at_the_thresholds']: T[r['world_type']][r['record']] = r
    g = lambda r, k: f(r[k], 3) if r.get(k) is not None else 'not used'
    L += ['### What the thresholds are worth on the null worlds, without and with e-LOND', '', 'Power at the threshold effect, counted in the standard deviation of a day without effect. The label follows the threshold; the power of the rule that will be used is the one with e-LOND.', '']
    L += tab(['world type', 'HV1-M: full rule', 'with e-LOND', 'a source: full rule', 'with e-LOND', 'HVG (no slot): full rule'], [[k + (' (no zero days)' if q.N['types'][k]['wtype'] == 1 else ''), g(v['HV1-M'], 'full_at_ir_null'), g(v['HV1-M'], 'full_with_elond_at_ir_null'), g(v['a source'], 'full_at_ir_null'), g(v['a source'], 'full_with_elond_at_ir_null'), g(v['HVG (no slot)'], 'full_at_ir_null')] for k, v in T.items()])
    un = [k for k, v in T.items() if v['a source']['full_at_ir'] is None]; L += [f"On the scale that the text names (the long-run scale) the threshold of a source, IR 2.35, cannot be reached at all in {len(un)} of {len(T)} world types, because a proportional effect also raises the scatter (consequence (a) of D-V12-L2-23): {', '.join(un)}.", '']
    P = q.pools; no = [r for r in P if r['scenario'] == 'no effect']; mx = lambda rs, k: max(float(r[k]) for r in rs)
    L += ['### All records together', '', f"In {len(P)} settings of {int(float(P[0]['worlds'])):,} worlds each: without any effect, at least one false promotion happens in at most {pc(mx(no, 'with_elond|any_false'), 2)} of the worlds with e-LOND, and in at most {pc(mx(no, 'without_elond|any_false'), 2)} without it. Over all settings the false discovery rate is at most {pc(mx(P, 'with_elond|fdr'), 2)} with and {pc(mx(P, 'without_elond|fdr'), 2)} without e-LOND; where some records have a real effect and others none, at least one false promotion without e-LOND happens in up to {pc(mx(P, 'without_elond|any_false'), 2)}, just above 5%. {F['elond']['guarantee'][0].upper() + F['elond']['guarantee'][1:]}.", '']
    O = [r for r in q.orders if r['effect'] == '0.15' and r['law'] == 'normal' and r['dispersion'] == '1.5']; best = max((r for r in q.orders if r['effect'] == '0.15'), key=lambda r: float(r['power_full']))
    L += ['### TWF on its orders', ''] + tab(['orders a day', 'orders in the box (mean)', 'power of the full rule at a 15% gain', 'with e-LOND', 'label'], [[r['orders_a_day'], f(r['orders_mean'], 0), f(r['power_full'], 3), f(r['power_full_with_elond'], 3), r['label']] for r in O]) + [f"Scatter 1.5, normal draws. The best case for a 15% gain (scatter {best['dispersion']}, {best['orders_a_day']} orders a day) reaches {f(best['power_full'], 3)}, still below 0.8.", '']
    return L + src('out/L2F.json', 'out/L2F_power.csv', 'out/L2F_pools.csv', 'out/L2F_orders.csv')

def spent(q, rec):
    b = rec['budget']; L = ['## 10. Budget, cuts and components', '']
    L += tab(['part', 'used (core-hours)', 'budget', 'source'], [[x['part'], f(x['core_hours'], 2), f(x['budget'], 0), '`' + x['source'] + '`'] for x in b['parts']] + [['**together**', f(b['used'], 2), f(b['budget'], 0), '']])
    L += [f"**Cuts:** {'none; no cut rule of L2.B was needed, and every study ran on its registered number of worlds' if not b['cuts'] else b['cuts']}.", '', '**A component that did not run: none.** L2.1 (repairs), C0, L2.C, L2.P, L2.N and L2.F ran once each and wrote their outputs. Not rerun at the close, on purpose: the 12 S3 checks (section 4). MV1 has no power because its ladders never differ, not because a run is missing.', '']
    return L

PROPOSALS = (   # the seven proposed section-16 entries (close_notes of the owner's session); each waits for the owner's approval
    ('HV (A)', 'HV', "Section 7, element 3 says that the bot's `hvgate.step` differs from the registered construction in three places. It differs in four, and in the two further points E1 and E2 that D-V12-L2-2 describes.", 'Only the sentence and the test bars change. The construction, the arms and the thresholds stay.'),
    ('HV (B)', 'HV', "The cost level of the R3 reference ladder. The text says 0.25% fee plus 0.05% slippage; in the frozen code that R3 ran the lots carried the 0.25% fee alone. Proposed: the 0.25% fee alone.", "It fixes the reference record of HV2 and of HV1's 'gated' reading."),
    ('HV (a)', 'HV', "HV2's critical values are taken over worlds, and the real arm is tested, only with at least 30 days in S1i and at least 30 in S2 on which the difference is at least 2e-5 of the sleeve.", None),
    ('CM (b)', 'CM', 'CMQ is not centred, because the in-sample run computes the uncentred statistic.', None),
    ('CM (c)', 'CM', "CMR uses the estimate that counts every event once, if its mean without effect is within 0.005 sigma_rem of zero on every driftless world type; otherwise the centred daily average.", None),
    ('TF (e)', 'TF', "TFR and TFB use Holm on tests whose critical values are scaled by the printed kappa (worst world type, never below 1).", None),
    ('FW (F)', 'FW', "The constant of the harm e-process (c = 100) is tuned on synthetic worlds first. Then the owner decides whether e-LOND stays a requirement for a promotion.", None))

def proposals(q, rec):
    A = q.arms; rd = lambda a, w_: next(r for r in q.k['reading'] if r['arm'] == a and r['reading'] == w_); w30 = 'at least 30 days that matter in each window'; F = q.C['frame_families']
    allin = all(v['event_weighted_within_0_005_of_zero'] for x in F['CMR']['event_weighted_null_mean']['by_member'].values() for v in x.values())
    eff = {'HV (a)': f"It removes worlds that hardly say anything from the size correction. The power stays low: binding {f(rd('HV2-buy', w30)['power_at_delta_star'], 3)} (buy) and {f(rd('HV2-soft', w30)['power_at_delta_star'], 3)} (soft), so HV2 stays an estimate.",
           'CM (b)': f"The size factor of the single tests falls from {f(F['CMQ']['single_tests']['registered']['kappa_in_the_worst_world_type']['CMQ-4h']['kappa'], 2)} and {f(F['CMQ']['single_tests']['registered']['kappa_in_the_worst_world_type']['CMQ-12h']['kappa'], 2)} to {f(F['CMQ']['single_tests']['uncentred']['kappa_in_the_worst_world_type']['CMQ-4h']['kappa'], 1)}; the power stays {f(rd('CMQ-4h', 'uncentred')['power_at_delta_star'], 1)} and {f(rd('CMQ-12h', 'uncentred')['power_at_delta_star'], 1)}.",
           'CM (c)': f"The finished runs select {'the event-weighted estimate' if allin else 'the centred daily average'} (section 5). Its power: 4h {f(rd('CMR-4h R-up', 'event-weighted')['power_at_delta_star'], 4)} and {f(rd('CMR-4h F-down', 'event-weighted')['power_at_delta_star'], 4)}, 1h {f(rd('CMR-1h R-up', 'event-weighted')['power_at_delta_star'], 4)} and {f(rd('CMR-1h F-down', 'event-weighted')['power_at_delta_star'], 4)}. The labels do not change.",
           'TF (e)': 'It lowers the false alarms of the single tests and costs power: ' + ', '.join(f"{a} {f(rd(a, 'Holm with L2.C' + chr(39) + 's kappa')['power_at_delta_star'], 3)}" for a in A if a.startswith(('TFR', 'TFB'))) + '. All seven arms stay estimates.',
           'FW (F)': "Until it is settled, e-LOND blocks most promotions (section 9). No in-sample batch waits for it."}
    L = ['## 12. Seven proposed changes to PREREG-2 (section 16)', '', "They are proposals of the owner's session. None is in force. Each needs the owner's own approval, is then written into section 16 by the owner's session, and only after that may its batch run. Their wording was fixed before the values were known (D-V12-L2-18 and its answers).", '']
    L += tab(['entry', 'holds up batch', 'what it changes', 'effect, from the finished runs'], [[a, b, c, d or eff[a]] for a, b, c, d in PROPOSALS])
    return L + src('L2_OWNER_SESSION.md', 'out/L2C.json', 'out/power.csv')

LATER = (
    'HV: call `lib_engine.harvest_port` with `floor=.003` (0.30%). Its default would use another floor.',
    "HV: HV2's cost rule at the 0.25% fee is centred on the zero-skill mean of the primary cost. In Holm's family the two HV2 arms stand at the 0.25% fee, HV1 and MV1 at the primary cost. HV2 uses the kappa of the side its estimate is on.",
    'HV: if HV1 or HV2 is reported as an estimate because worlds have no test, one sentence says so, with the share of worlds that have a test and the power among them.',
    "CM: print CMQ's dispersion on the real data beside its result. CMR's event belongs to the UTC day of the minute after its trigger, the rule that L2.P used.",
    'TF: count the negative reconciled variances on the real data.',
    'FW: store the upper 95% bound of a source record and show it to nobody before the verdict. Wherever a plan is quoted, its power with e-LOND stands beside it.',
    "All: venue data only through the documented public interface and inside its limits; no raw venue data under version control; nothing may earn from a stale or faulty quote (owner's session, second sitting).",
    'All: every batch checks `out/env.json` before it runs and registers before it runs. A batch that reads S3 registers its own vault line.')

def later(q, rec):
    return ['## 13. What the decisions of L2 ask of later batches', '', *[f'- {x}' for x in LATER], ''] + src('L2_OWNER_SESSION.md')

def process(q, rec):
    return ['## 14. What this close did, and what it leaves open', '', "- It read files only: no market store, no network, no process started by its script. PREREG.md is unchanged.", "- Against the rule of its task it ran one git command by hand at its start (`git status`, read only). None was run after that. The check that git shows no change outside L2's own files is therefore open and belongs to the owner's session; the comparison of all files of `out/` and of the code by their hashes stands in section 1.",
            f"- Added to the code since the acceptance run: {', '.join('`' + x + '`' for x in q.newcode)}. Edited: {', '.join('`' + x + '`' for x in q.edited)} (the runner's list of deviations now accepts later entries).", "- It left out two published benchmark figures of V0.11 that D-V12-L2-9 quotes, because this account holds no market outcome. They stand in PREREG-2, row L2-14.", "- It adopted no reading for the failing rows and repaired nothing (D-V12-L2-25).", '']


def deviations(q, rec):
    """section 15: every entry of L2_OWNER_SESSION.md in full, the entries in the order of their numbers, the owner's session's answers beside them"""
    ls = q.owner.split('\n'); start = {}
    for i, ln in enumerate(ls):
        m = re.match(r'## D-V12-L2-(\d+): ', ln) or re.match(r'\*\*D-V12-L2-(\d+) \(', ln)
        if m: start[int(m.group(1))] = i
    head = [i for i, ln in enumerate(ls) if re.match(r'## ', ln) and not re.match(r'## D-V12', ln)]; cuts = sorted(set(start.values()) | set(head)); used = [False] * len(ls)
    def block(i):
        """the lines from i to the next entry, section or other bold decision that starts an entry"""
        j = next((c for c in cuts if c > i), len(ls))
        for k in range(i, j): used[k] = True
        return ls[i:j]
    L = ['## 15. Deviations', '', f"Every entry D-V12-L2-1 to D-V12-L2-{max(start)} of `L2_OWNER_SESSION.md` in full, in the order of the numbers. Answers of the owner's session that follow an entry stand under it, and its other decisions after the last entry. \"Owner's session\" means the session that worked for the owner; its decisions bind only once the owner accepts this record.", '']
    asw = {r['id']: clean(r['line']) for r in q.acc['checks']}
    def out(lines): return [clean(re.sub(r'^#+ (.*)$', r'**\1**', x)) for x in lines]
    for n in sorted(start):
        b = block(start[n]); L += [f'### D-V12-L2-{n}', ''] + out(b)
        if L[-1] != '': L.append('')
        if n == 2: L += ['**The two lines side by side (from `out/L2_accept.json`).**', ''] + tab(['', 'line'], [['as written', asw['L2-23-as-written']], ['the reading adopted (decides)', asw['L2-23']]])
    L += ["### Other parts of the owner's session's file", '']
    for i in head:
        t = ls[i]
        L += out(block(i)); L += [''] if L[-1] != '' else []
    pre = [x for x in ls[:cuts[0]]]; q.unprinted = [i + 1 for i, u in enumerate(used) if not u and i >= cuts[0] and ls[i].strip()]
    return L[:4] + ['**Preamble of the file.**', ''] + out(x for x in pre if x.strip()) + [''] + L[4:]

def sources(q, rec):
    names = ['PREREG.md', 'L2_OWNER_SESSION.md', *(f'out/{x}' for x in ('L2_accept.json', 'power.csv', 'var_sr.csv', 'L2C.json', 'L2C_discount.json', 'L2C_null_means.csv', 'L2C_program.csv', 'L2C_frames.csv', 'L2C_single_tests.csv', 'L2C_harvest_cv.csv', 'L2C_harvest_mu0.csv', 'L2C_runtime.json', 'L2N.json', 'L2F.json', 'L2F_power.csv', 'L2F_pools.csv', 'L2F_orders.csv', 'L2NF_runtime.json', 'L2_audit_spa.json', 'app_snapshot_k5_fix1.json')), 'design/prereg_rule_power.json', 'design/prereg_recheck_power.json']
    return ['## 11. Files behind the numbers', ''] + tab(['file', 'SHA-256'], [[f'`{n}`', sha(os.path.join(HERE, n))] for n in names]) + [f"The rerun's own record is a development file (`cache/accept/dev/out/L2_accept.json`, SHA-256 `{rec['rerun']['record_sha256']}`); its rows are kept in `out/L2_close.json`.", '']


def d56(q):
    """D5.6: the highest false-pass rate of the tuned scale r* and of r = 0.1 among its decision worlds, by horizon and side (out/L2N_retests.csv)"""
    out = {}
    for r in table('L2N_retests.csv'):
        m = re.fullmatch(r'(365|730)\|(promotion|harm)\|false_pass_(r01|rstar)', r['quantity']) if r['retest'] == 'D5.6' and r['decision_world'] == 'True' else None
        if m and num(r['value']) is not None and num(r['value']) > out.get(m.groups(), (-1, ''))[0]: out[m.groups()] = (num(r['value']), r['world_type'])
    return {'|'.join(k): dict(rate=v[0], world_type=v[1]) for k, v in sorted(out.items())}


def report(q, rec):
    q.neg = negative_nodes(); L = []
    for part in (front, acceptance, repairs, snapshot, register, calibration, power, l2n, l2f, spent, sources, proposals, later, process, deviations): L += part(q, rec)
    t = '\n'.join(L); t = re.sub(r'\n{3,}', '\n\n', t).rstrip() + '\n'
    return t

COUNTRIES = 'Poland|Germany|France|Spain|Italy|Gibraltar|Cyprus|Malta|Lithuania|Estonia|Portugal|Netherlands|Ireland|Austria|Belgium|Switzerland|Ukraine|Bulgaria|Romania|Czech|Slovak|Hungary|Greece|Sweden|Norway|Denmark|Finland|United Kingdom|United States|Great Britain|England|Canada|Australia|Israel|Turkey|Cayman|Luxembourg|Liechtenstein|European Union|Georgia'
UNFINISHED = r'\bnan\b|(?<=\| )None(?= \|)|\(None\)|\{[a-z_]+\}|(?<=[a-z] )None(?= [a-z]+ (?:points|worlds|lines))'
def report_checks(q, text):
    """what the report must not hold, and what it must: [(what, ok, detail)]"""
    out = []; say = lambda w, ok, d='': out.append(dict(what=w, ok=bool(ok), more=d)); own = text.split('## 15. Deviations')[0]
    hit = re.findall(rf'\b({COUNTRIES})\b', text); say('no name of a country', not hit, sorted(set(hit)))
    hit = re.findall(r'\b(?:CEX\.IO|CEX)\s+(?:Corp|Ltd|Limited|LLC|Inc|Overseas|LTD|CORP)\b|\bLimited\b|\bLtd\b|\bLLC\b|\bCorp\b', text); say('no name of a legal entity of the venue', not hit, sorted(set(hit)))
    hit = [p for p in FIGURES if re.search(p, text)] + re.findall(r'(?:CAGR|MaxDD|Sharpe(?: ratio)?)\s+(?:of\s+|is\s+|=\s*)?[-\u2212]?\d+\.\d+', text); say("no market outcome: none of V0.11's benchmark figures, no return, drawdown or Sharpe ratio with a value", not hit, hit)
    ids = [i for i, _ in q.dev]; heads = re.findall(r'^### (D-V12-L2-\d+)$', text, re.M); say('every deviation has its section, once', heads == ids, len(heads)); say('no line of the entries is left out', not q.unprinted, q.unprinted[:10])
    flat = lambda s: re.sub(r'\s+', ' ', re.sub(r'^#+ ', '', s.replace('**', ''), flags=re.M)); T = flat(text); miss = [i + 1 for i, ln in enumerate(q.owner.split('\n')) if ln.strip() and flat(clean(ln)).strip() not in T]; say('every line of L2_OWNER_SESSION.md stands in the report word for word (but for the two figures)', not miss, miss[:10])
    for a, _, _, _ in PROPOSALS: say(f'proposal {a} is listed', f'| {a} |' in text)
    sec = re.split(r'^## ', own, flags=re.M)[1:]; no = [s.split('\n')[0] for s in sec if re.search(r'\d', '\n'.join(s.split('\n')[1:])) and 'Source: ' not in s and not s.startswith(('10.', '11.', '14.'))]; say('every section with numbers names its source files', not no, no)
    say('the sentence on the owner\'s acceptance stands in the report', 'runs before the owner has accepted this record with its deviations' in text); say('no unfinished value', not re.search(UNFINISHED, own), re.findall('.{0,30}(?:' + UNFINISHED + ').{0,20}', own)[:3])
    say('every label of the power table stands in the report', all(f"**{r['label']}**" in text for r in q.arms.values())); say('no emoji', not re.search('[\U0001F300-\U0001FAFF\u2600-\u27BF]', text))
    return out


# ===================================================================================================================== the run
def main(argv):
    if argv not in (['--dev'], ['--final']): raise SystemExit('usage: l2_close.py --dev | --final')
    final = argv == ['--final']; lib.check_env(); os.makedirs(DEV, exist_ok=True); where = OUT if final else DEV; key = None
    q = Facts()
    if final:
        if any(os.path.exists(o(x)) for x in WRITES): raise SystemExit('out/L2_close.json exists: the close runs once')
        if q.rerun['code_signature'] != q.sig or q.rerun['owner_session_file_sha256'] != sha(OWNER): raise SystemExit('the rerun of l2_accept.py --dev belongs to another state of the tree: rerun it first')
        run = lib.begin_run('deterministic', 'L2 close: K9 to K12, the rerun of K1 to K8 and K13 on the final tree, the close record and report', dict(item='L2 close', code_sha256=q.sig, rerun_sha256=q.rerun_sha), None, [os.path.join(HERE, 'l2_close.py'), os.path.join(HERE, 'l2_accept.py')], prereg=lib.prereg_id('L2.B'), kind='test', mode='on')
        key = run.key
    rec = record(q, final, key); rec['scans'] = scans(q); rec['d56'] = d56(q); text = report(q, rec); rc = report_checks(q, text)
    rec['checks']['report'] = dict(id='report', **{'pass': all(x['ok'] for x in rc)}, line='out/L2_report.md: what it must and must not hold', parts=rc)
    if not rec['checks']['report']['pass']: rec['failures'].append('report'); rec['passed'] = False
    p = os.path.join(where, 'L2_report.md')
    with open(p, 'w', encoding='utf-8') as fh: fh.write(text)
    rec['report_sha256'] = sha(p); j = os.path.join(where, 'L2_close.json')
    with open(j, 'w', encoding='utf-8') as fh: json.dump(rec, fh, indent=1, ensure_ascii=False, default=str); fh.write('\n')
    with open(os.path.join(where, 'L2_close.sha256'), 'w', encoding='utf-8') as fh: fh.write(''.join(f'{sha(os.path.join(where, x))}  {x}\n' for x in ('L2_close.json', 'L2_report.md')))
    if final:
        run.done('passed' if rec['passed'] else 'failed', None, len(rec['checks']), (f"L2 close: {'all rows pass' if rec['passed'] else 'rows that fail: ' + ', '.join(rec['failures'])}; K9 to K12 {'pass' if all(rec['checks'][k]['pass'] for k in ('K9', 'K10', 'K11', 'K12')) else 'do not all pass'}; no S3 check rerun, no vault line; L2_close.json sha256 {sha(j)[:16]}. No market outcome read")[:300])
    for i, r in rec['checks'].items():
        print(('PASS ' if r['pass'] else 'FAIL ') + i + ': ' + r['line'])
        for x in r['parts']:
            if not x['ok'] or not final: print('     ' + ('ok   ' if x['ok'] else 'FAIL ') + x['what'] + f" [{x['more']}]"[:220])
    print(f"{'passed' if rec['passed'] else 'NOT PASSED'}; failures {rec['failures']}; as written {rec['as_written_failures']}; budget {rec['budget']['used']} of 72; wrote {where}")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
