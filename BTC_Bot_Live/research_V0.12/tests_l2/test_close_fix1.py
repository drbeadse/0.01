"""Tests of l2_close_fix1.py, the second close of batch L2 (D-V12-L2-25): which files it may write, which record it refuses, which files may have
changed, and the numbers of its first page and those that the readers of the draft corrected against the output files. It writes no close and registers nothing.
    python3 -I tests_l2/test_close_fix1.py [-k=<id>,<id>]"""
import os, sys; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contextlib, copy, csv, json, shutil
import l2t, lib
import l2_close_fix1 as X

T = os.path.join(l2t.TMPD, 'close_fix1')
@contextlib.contextmanager
def patched(obj, **kw):
    old = {k: getattr(obj, k) for k in kw}
    for k, v in kw.items(): setattr(obj, k, v)
    try: yield
    finally:
        for k, v in old.items(): setattr(obj, k, v)
def folder(name): d = os.path.join(T, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d
def write(d, n, t): open(os.path.join(d, n), 'w').write(t)
def read(d): return {n: open(os.path.join(d, n)).read() for n in sorted(os.listdir(d))}
def stopped(fn, *a):
    """the text of the SystemExit that fn(*a) ends with, or None"""
    try: fn(*a)
    except SystemExit as e: return str(e.code)

def run(R):
    def names():
        want = ('L2_close_fix1.json', 'L2_report_fix1.md', 'L2_close_fix1.sha256'); draft = os.path.join(lib.HERE, 'cache', 'dev', 'close_fix1'); plain = all(not set('*?[]') & set(p) and os.path.exists(os.path.join(lib.HERE, p)) for p in {**X.REPAIRED, **X.ADDED})
        four = set(X.EDITED) == {'l2_accept.py', 'tests_l2/l2t.py', 'tests_l2/test_accept.py', 'tests_l2/test_k2.py'}; five = set(X.REPAIRED) - set(X.EDITED) == {'tests_l2/test_c3.py'}; return X.NAMES == want and X.DRAFT == draft and plain and four and five and not set(X.NAMES) & set(X.OLD), f'{X.NAMES}; draft folder cache/dev/close_fix1; {len(X.EDITED)} files may differ from the acceptance record and {len(X.REPAIRED)} from the first close, each by its name'
    R.run('X-names', "the names of the decision, the draft folder, and the files that may have changed", names)

    def replaces():
        """outside the draft folder: refused if any of the files is there, and then none is written; in the draft folder: replaced"""
        a, b, c = folder('elsewhere'), folder('empty'), folder('draft'); new = {n: 'new' for n in X.NAMES}
        with patched(X, DRAFT=c):
            write(a, X.NAMES[2], 'old'); kept = bool(stopped(X.put_files, a, new)) and read(a) == {X.NAMES[2]: 'old'}; first = stopped(X.put_files, b, new) is None and read(b) == new; again = bool(stopped(X.put_files, b, {n: 'newer' for n in X.NAMES})) and read(b) == new
            write(c, X.NAMES[0], 'old'); draft = stopped(X.put_files, c, new) is None and read(c) == new
        return kept and first and again and draft, f'one of the three there: nothing written {kept}; none there: written once {first}, a second time refused {again}; the draft folder is written over {draft}'
    R.run('X-replaces-nothing', 'an existing file outside the draft folder is never replaced', replaces)

    def final():
        """--final with each of the three files in the way: it ends before it reads a record or registers"""
        ok = {}; size = os.path.getsize(lib.REGISTER); called = []
        for n in X.NAMES:
            d = folder('final'); write(d, n, 'old')
            with patched(X, OUT=d, Facts=lambda: called.append('Facts')), patched(lib, begin_run=lambda *a, **k: called.append('begin_run')): ok[n] = 'replaces nothing' in (stopped(X.main, ['--final']) or '') and read(d) == {n: 'old'}
        words = all((stopped(X.main, a) or '').startswith('usage') for a in ([], ['--dev'], ['--final', '--force'])); return all(ok.values()) and not called and words and os.path.getsize(lib.REGISTER) == size, f'refused with any one of them there {ok}; nothing read or registered before that {not called}; any other argument is refused {words}'
    R.run('X-final-once', '--final refuses to start when one of its files exists', final)

    def stale():
        """the development record must be of this code and this owner file; both modes stop before anything is written"""
        class Q: pass
        def q(**k): x = Q(); x.sig = 'S'; x.rerun = dict(mode='dev', code_signature='S', owner_session_file_sha256=X.sha(X.OWNER), **{}); x.rerun.update(k); return x
        bad = {k: X.stale(q(**{k: 'other'})) for k in ('mode', 'code_signature', 'owner_session_file_sha256')}; good = X.stale(q()) is None; d, c = folder('stale_out'), folder('stale_draft'); called = []
        with patched(X, OUT=d, DRAFT=c, Facts=lambda: q(code_signature='other')), patched(lib, begin_run=lambda *a, **k: called.append(1)): both = all('another state of the code' in (stopped(X.main, [m]) or '') for m in ('--draft', '--final'))
        return all(bad.values()) and good and both and not called and not read(d) and not read(c), f'each of the three alone is refused {all(bad.values())}, the right record is taken {good}; --draft and --final both stop on another signature, with nothing written or registered {both and not called}'
    R.run('X-stale-record', 'a development record of another code signature or owner file is refused', stale)

    def edits():
        """the check of the changed files on planted states: a fifth edited file, an edited library file, a file added without a name, a file gone"""
        q = X.Facts(); code = q.code; bad = lambda: [p['what'] for p in X.unchanged(q) if not p['ok']]; base = bad(); found = {}
        for nm, change in (('a fifth test file', {'tests_l2/test_r1.py': 'x'}), ('a library file', {'lib_stats.py': 'x'}), ('the scan of K4', {'l2_k4.py': 'x'}), ("the first close's script", {'l2_close.py': 'x'}), ('a new file without a name', {'l2_other.py': 'x'}), ('a file that is gone', {'tests_l2/test_c2.py': None})):
            q.code = {k: v for k, v in {**code, **change}.items() if v}; found[nm] = len(bad()) > len(base)
        q.code = code; keep = q.acc; q.acc = copy.deepcopy(keep); q.acc['code_sha256']['tests_l2/l2t.py'] = 'x'; found['another l2t.py in the acceptance record'] = len(bad()) > len(base); q.acc = keep
        return not base and all(found.values()), f'as the files are: {base or "nothing to report"}; found when planted {found}'
    R.run('X-edited-files', 'only the named files may have changed since the acceptance run and since the first close', edits)

    def forward():
        """the forward numbers of the first page against out/L2F_pools.csv and out/L2F.json, read again with other code"""
        q = X.Facts(); F = X.forward(q); rows = list(csv.reader(open(os.path.join(lib.HERE, 'out', 'L2F_pools.csv')))); h = {n: i for i, n in enumerate(rows[0])}; c = lambda n, keep: [float(r[h[n]]) for r in rows[1:] if keep(r[h['scenario']])]
        none, some = (lambda s: s == 'no effect'), (lambda s: s != 'no effect'); one = max(c('without_elond|any_false', none)), max(c('without_elond|any_false', some)), max(c('with_elond|any_false', lambda s: True)); a = one == (F['without_elond']['no_effect'], F['without_elond']['some_effect'], F['with_elond']['some_effect'])
        w, wo = c('with_elond|promoted_with_an_effect', some), c('without_elond|promoted_with_an_effect', some); b = F['lost_ir3'] == (min(1 - x / y for x, y in zip(w, wo)), max(1 - x / y for x, y in zip(w, wo))); t = json.load(open(os.path.join(lib.HERE, 'out', 'L2F.json')))['at_the_thresholds']; dense = {'iid', 't3', 'garch', 'ar02'}
        d = all(F['at'][k]['with_elond'] == (min(v), max(v)) and len(v) == F['types'] == 10 for k in ('HV1-M', 'a source') for v in [[r['full_with_elond_at_ir_null'] for r in t if r['record'] == k and r['world_type'] not in dense]]); n = (X.pc(one[0], 2), X.pc(one[1], 2)) == ('3.80%', '5.08%') and one[2] == 0
        half = [X.pc(v) for v in (.7825, .9025, .7175)] == ['78.3%', '90.3%', '71.8%'] and X.pc(.05075, 2) == '5.08%'; return a and b and d and n and half, f'at least one false promotion without e-LOND: at most {X.pc(one[0], 2)} without any effect, up to {X.pc(one[1], 2)} with some; with e-LOND {X.pc(one[2], 2)}; the largest and smallest losses of power agree {b and d}; halves are rounded up {half}'
    R.run('X-forward-numbers', 'the forward numbers of the first page are those of the output files', forward)

    def corrected():
        """the figures that the readers of the draft corrected: each read again from its output file with other code, and looked for in the text"""
        q = X.Facts(); rec, text = X.build(q, False); O = lambda n: os.path.join(lib.HERE, 'out', n); C = lambda n: list(csv.DictReader(open(O(n)))); J = lambda n: json.load(open(O(n))); up = lambda v, d: f'{int(float(v) * 10 ** d + .5 + 1e-9) / 10 ** d:,.{d}f}'; own = text.split('## 15. Deviations')[0]
        h = {(r['cell'], r['gate_closed_share'], r['gate_episode_days']): r for r in C('L2C_harvest_cv.csv') if (r['statistic'], r['match'], r['size_usd'], r['n_rule']) == ('hv2_buy', 'day', '1000', 'value')}; b = h['8', '0.1', '60']; top = max(h, key=lambda k: float(h[k]['q_high']) / float(h[k]['nominal']))
        d5 = [float(r['value']) for r in C('L2N_retests.csv') if r['retest'] == 'D5.5' and r['decision_world'] == 'True' and r['quantity'] in ('candidates|tLD|overall', 'candidates|tLD56|overall', 'candidates|zCal|overall', 'candidates|final|overall')]; pools = C('L2F_pools.csv'); orders = [r for r in C('L2F_orders.csv') if r['effect'] == '0.15']; B = J('L2N.json')['boundaries']
        joint = {(r['world_type'], r['procedure']): float(r['bare_rate']) for r in C('L2C_frames.csv') if r['family'] == 'TFR' and r['member'] == 'any' and r['reading'] == 'registered' and float(r['effect']) == 0}; K = [r for r in C('power.csv') if r['kind'] == 'critical_value' and 'at least 30 days in each window on which' in r['basis'] and r['match'] == 'day']
        want = {"HV2-buy's second factor": f"over all 2,000 worlds of that cell it is {up(float(b['q_high']) / float(b['nominal']), 1)}. Over all worlds the largest factor of any cell is {up(float(h[top]['q_high']) / float(h[top]['nominal']), 1)} (PW cell {top[0]}, gate shut 10% of the time in episodes of {top[2]} days)", 'D5.5': f'(highest {up(100 * max(d5), 2)}%, iid;',
                'the joint test of TFR': f"({up(100 * joint['PW', 'maxt'], 1)}% in PW, {up(100 * joint['HW', 'maxt'], 1)}% in HW)", 'the two pools': f"{up(100 * max(float(r['without_elond|false_in_money_pool']) for r in pools), 2)}% (money) and {up(100 * max(float(r['without_elond|false_in_sources_pool']) for r in pools), 2)}% (sources)",
                'TWF at its best': f"reaches {up(max(float(r['power_full']) for r in orders), 3)}; with normal draws the best is {up(max(float(r['power_full']) for r in orders if r['law'] == 'normal'), 3)}", 'the check worlds of L2.N': f"{up(100 * B['0.025']['types']['ZI-57-10']['check_final'], 2)}% at alpha 0.025", 'the inputs of power.csv': f"| {sum(r['kind'] == 'input' for r in C('power.csv'))} files, ",
                'HV (a)': f"to {up(next(float(r['kappa_high']) for r in K if r['statistic'] == 'hv2_buy'), 2)} (buy)", 'the calls of dsr': 'in 6 of 6 calls of all ', 'the openings': f"has been opened {sum(1 for x in open(lib.REGISTER) if json.loads(x)['family'] == 'vault_2025' and json.loads(x)['status'] == 'ran') + 4} times"}
        lost = [k for k, x in want.items() if x not in own]; q.k['input'][3]['sha256'] = '0' * 64; planted = not X.inputs(q)['ok']; bad = [p['what'] for p in rec['checks']['report']['parts'] if not p['ok']]
        other = [w for w in ('at most 5% false passes in every deciding world for', X.USAGE) if w in text]; found = {}
        for nm, a_, b_ in (('no line on what a yes is worth', 'A yes is only a first screen', 'A yes counts'), ('no line on the money record', 'No money record can be made in this program', 'A money record can be made'), ('CMR-4h without the note on SR', 'is the hardest in the other two readings', 'is another one'), ('FW (F) as if it were final', 'The text is not final', 'The text is final'), ("the owner's file in other words", X.SERVICE, 'a limit')):
            found[nm] = any(not p['ok'] for p in X.report_checks(q, rec, text.replace(a_, b_)))
        return not lost and planted and not bad and not other and all(found.values()), f'{len(want) - len(lost)} of {len(want)} corrected figures stand in the text as the files give them; missing {lost}; a changed input of power.csv is found {planted}; rules of the text that fail {bad}; planted texts are refused {found}'
    R.run('X-corrected-numbers', 'the figures that the readers of the draft corrected are those of the output files', corrected)

if __name__ == '__main__':
    pick = lambda flag: [x for a in sys.argv[1:] if a.startswith(flag) for x in a[len(flag):].split(',')]; R = l2t.Results('X', only=pick('-k='), skip=pick('-x=')); run(R); shutil.rmtree(T, ignore_errors=True)
    R.summary(); R.save('test_close_fix1' + ('_partial' if R.only or R.skip else '')); sys.exit(R.exit_code())
