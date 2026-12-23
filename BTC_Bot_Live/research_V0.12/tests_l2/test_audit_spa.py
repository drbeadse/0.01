"""Batch L2, the count-only audit of V0.11's stored SPA runs (l2_audit_spa.py; owner-session decision D-V12-L2-7): the replayed count is
the number of draws whose T* is NaN in V0.11's own spa, the day cut, the two checks that no run is missing, four index resolutions, and
the record of the single run.

Run: python3 -I tests_l2/test_audit_spa.py [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git). Every family here is
synthetic, except in AUD-days (the stored files' last day and the number of lines dropped, no value), AUD-code (V0.11's source files),
AUD-found (key paths of the stored records) and AUD-record (the audit's own record). Nothing here reads S3; --s3-batch is accepted and
ignored, so the acceptance run can call every test file alike. This file never replays a stored V0.11 run: the audit runs once.

Seeds (PREREG-2 2.8; D-V12-L2-5). New fixtures use the seed table: batch L2 (b = 1), shared inputs (a = 0), l2t.SEED = 20262222, fixture k
from SeedSequence(SEED, spawn_key=(7, k)), every bootstrap with seed SEED. Two replays keep the seeds they were recorded under: R2's
fixture of L2-5e (spawn_key (2, 5, 2), seed SEED), whose count of 264 draws test_r2.py printed, and D6's validation family (V0.11's
SEED0 + 601, bootstrap seed 12). AUD-run uses the seed of the B10 run it imitates (V0.11's SEED0 + 100), on synthetic series."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import contextlib, json, os, shutil, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, lib_stats as LS
import l2_audit_spa as A

SEED = l2t.SEED
V = l2t.load_v011_module('lib_stats.py', 'v011_lib_stats_audit')       # V0.11's statistics, read-only
TMPA = os.path.join(l2t.TMPD, 'audit')
FORBIDDEN = {'p', 'p_lower', 'p_upper', 'lib_p', 'spa_p', 't', 'T', 'stat', 'mean', 'se', 'sr', 'est', 'ret', 'returns', 'cagr', 'dsr', 'reject', 'p_adj'}      # keys a record of counts must not have

def gen(k, key=(7,)): return np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=tuple(key) + (k,)))

@contextlib.contextmanager
def quiet():
    with warnings.catch_warnings(), np.errstate(all='ignore'): warnings.simplefilter('ignore'); yield

@contextlib.contextmanager
def tree(root):
    """the audit pointed at another research_V0.11 folder, with empty caches"""
    old = (A.V011, dict(A._FILES), dict(A._JSON), dict(A.DROPPED)); A.V011 = root
    for d in (A._FILES, A._JSON, A.DROPPED): d.clear()
    try: yield
    finally:
        A.V011 = old[0]
        for d, o in zip((A._FILES, A._JSON, A.DROPPED), old[1:]): d.clear(); d.update(o)

def fresh(name):
    d = os.path.join(TMPA, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d

def raised(fn, exc=RuntimeError):
    try: fn(); return None
    except exc as e: return str(e)

def v011_tstar():
    """V0.11's spa from its own source with one change: it returns the draws' T* instead of the share above T"""
    src = l2t.v011_source('lib_stats.py', 'spa'); line = 'return float(np.mean(Tb > Tspa))'
    if src.count(line) != 1: raise RuntimeError("V0.11's spa no longer has the line this test changes")
    ns = dict(vars(V)); exec(compile(src.replace(line, 'return Tb'), 'research_V0.11/lib_stats.py::spa (T* returned)', 'exec'), ns); return ns['spa']

def r2_fixture():
    """the family of test_r2's L2-5e: three members on 600 days (one planted) and a live member with 20 finite days"""
    n = 600; g = gen(2, (2, 5)); P3 = g.standard_normal((n, 3)) * .01; P3[:, 0] += .0009; sp = np.full(n, np.nan); sp[100:120] = g.standard_normal(20) * .01 - .01
    return np.c_[P3, sp]

def families():
    g = gen(0); n = 500; X = g.standard_normal((n, 4)) * .01; X[:, 0] += .001; few = X.copy(); few[:, 1] = np.nan; few[240:245, 1] = X[240:245, 1]; few[60:, 2] = np.nan; few[:, 3] = np.nan; few[499, 3] = X[499, 3]
    con = X[:, :3].copy(); con[:, 2] = np.nan; con[300:312, 2] = 0.
    half = X.copy(); half[:250, 1] = np.nan
    return [("R2's L2-5e family (a live member with 20 of 600 days)", r2_fixture()), ('members with 500, 5, 60 and 1 days of 500', few), ('a constant member (all 0) with 12 days of 500', con),
            ('one member with half of 500 days', half), ('every member on every day', X)]


# ===================================================================================================================== the count
def t_count(R):
    tstar = v011_tstar()

    def a():
        out = []; ok = True
        for nm, D in families():
            with quiet():
                r = tstar(D, B=5000, seed=SEED); Tb = r['p']; Mb = V._joint_means(np.asarray(D, float), V.sb_indices(len(D), 5000, r['block'], seed=SEED))
            n, each = A.nan_draws(np.isfinite(D), r['block'], 5000, SEED); nan_t = int(np.isnan(Tb).sum()); per = np.isnan(Mb).sum(0)
            ok &= n == nan_t and list(each) == list(per) and (n > 0) == (np.isfinite(D).sum(0).min() < 100)
            out.append(f"{nm}: {n} of 5,000 (V0.11's T* is NaN in {nan_t}; by member {list(int(v) for v in each)})")
        r2 = A.nan_draws(np.isfinite(r2_fixture()), LS.block_of(np.nanmean(r2_fixture(), 1), 10), 5000, SEED)[0]; ok &= r2 == 264
        return ok, '; '.join(out) + f"; R2's family gives the 264 draws that test_r2's L2-5e recorded {r2 == 264}"
    R.run('AUD-count', "the replayed count is the number of draws whose T* is NaN in V0.11's own spa, member by member; a constant member counts too", a)

    def b():
        out = []; ok = True
        for nm, D in families():
            with quiet(): v = V._spa(D, B=5000, seed=SEED); f = LS._spa(D, B=5000, seed=SEED)
            n = A.nan_draws(np.isfinite(D), v['block'], 5000, SEED)[0]; gap = round((f['p'] - v['p']) * 5000)
            ok &= v['T'] > 0 and f['T'] == v['T'] and f['block'] == v['block'] and 0 <= gap <= n and (n > 0 or f['p'] == v['p']); out.append(f'{nm}: {gap} draws of at most {n}')
        return ok, 'V0.12 minus V0.11, on synthetic families with T > 0, in draws of 5,000: ' + '; '.join(out)
    R.run('AUD-effect', 'the count bounds the understatement: V0.11\'s p is below V0.12\'s by at most count / draws, and equal when the count is 0', b)

    def c():
        ns = dict(LS=V); l2t.v011_func('b_D6.py', 'counts_matrix', ns); cm = l2t.v011_func('b_D6.py', 'counts_matrix'); fj = l2t.v011_func('b_D6.py', 'fast_joint', dict(LS=V, counts_matrix=cm)); out = []; ok = True
        for nm, D in families()[:3]:
            with quiet(): bl = V.block_of(np.nanmean(D, 1)[np.isfinite(np.nanmean(D, 1))], 10); Mb = fj(np.asarray(D, float), bl, 5000, SEED)
            n, each = A.nan_draws(np.isfinite(D), bl, 5000, SEED); ok &= int(np.isnan(Mb).any(1).sum()) == n and list(np.isnan(Mb).sum(0)) == list(each); out.append(str(n))
        line = 'Tb = np.maximum(np.max(Zc, 1), 0.)' in l2t.v011_source('b_D6.py', 'fast_spa')
        return ok and line, f"b_D6.fast_joint gives NaN means in the same draws on three families ({', '.join(out)}); fast_spa takes np.max over them {line}"
    R.run('AUD-copy', "D6's faster copy (fast_spa) has the same draws and the same defect", c)


# ===================================================================================================================== the stored files
def t_files(R):
    def a():
        d = fresh('cut'); os.makedirs(os.path.join(d, 'out', 'X')); w = lambda n, s: open(os.path.join(d, 'out', 'X', n), 'w', encoding='utf-8').write(s)
        w('a.csv', ',a,b\n2025-12-07 00:00:00+00:00,1.5,\n2025-12-08 00:00:00+00:00,not a number,2\n2025-12-09 00:00:00+00:00\n2026-12-08 00:00:00+00:00,S3,S3,S3,S3\n')
        w('b.csv', ',a,b\n2025-12-07 00:00:00+00:00,1.5\n'); w('c.csv', ',a,b\nx,1,2\n'); w('d.csv', ',a,b\n2025-12-08 00:00:00+00:00,1,2\n2025-12-07 00:00:00+00:00,1,2\n')
        with tree(d):
            x = A.has_value('X/a.csv'); drop = dict(A.DROPPED); e = [raised(lambda f=f: A.has_value(f'X/{f}.csv')) for f in 'bcd']
        ok = x.values.tolist() == [[True, False], [True, True]] and str(x.index[-1].date()) == '2025-12-08' and drop == {'out/X/a.csv': 2} and all(e) and x.dtypes.eq(bool).all()
        return ok, (f"kept days {[str(t.date()) for t in x.index]}, 2 lines dated 2025-12-09 or later dropped {drop == {'out/X/a.csv': 2}}: they have a wrong number of cells, which raises on a kept line "
                    f"({e[0]!r}), so nothing after their date was looked at; text that is not a number counts as filled, so no value is parsed; a line without a date and days out of order raise {bool(e[1] and e[2])}")
    R.run('AUD-cut', 'a line dated 2025-12-09 or later is dropped on its date, before anything else in it is looked at (D-V12-L2-1 item 3)', a)

    def b():
        rel = ['B3/b31_daily_returns.csv', 'B3/b32_daily_returns.csv', 'B3/b34_sleeve_daily.csv', 'B4/b41_daily_returns.csv', 'B4/b42_daily.csv', 'B4/b43_daily_returns.csv', 'B6/b6_daily_85usd.csv', 'B10/b10_dt_daily.csv']
        with tree(A.V011): last = {f: str(A.has_value(f).index[-1].date()) for f in rel}; drop = dict(A.DROPPED)
        ok = all(v <= '2025-12-08' for v in last.values()) and all(n in (0, 365) for n in drop.values()) and lib.s3_batch() is None
        return ok, f"{len(rel)} stored files, last day kept {sorted(set(last.values()))}, lines dropped unread {sum(drop.values()):,} ({sorted(set(drop.values()))} a file); no vault is open {lib.s3_batch() is None}"
    R.run('AUD-days', 'every stored daily file the audit opens ends on 2025-12-08 once it is loaded', b)


# ===================================================================================================================== no run is missing
def t_found(R):
    def a():
        real = A.code_check(); d = fresh('code'); src = A.V011
        for f in sorted(os.listdir(src)):
            if f.endswith('.py'): shutil.copyfile(os.path.join(src, f), os.path.join(d, f))
        def with_change(f, change):
            p = os.path.join(d, f); old = open(p, encoding='utf-8').read() if os.path.exists(p) else None
            open(p, 'w', encoding='utf-8').write(change(old or ''))
            with tree(d): e = raised(A.code_check)
            if old is None: os.remove(p)
            else: open(p, 'w', encoding='utf-8').write(old)
            return bool(e)
        with tree(d): same = A.code_check() == real
        got = dict(new_caller=with_change('b99_new.py', lambda s: 'import lib_stats as LS\ndef gate(D):\n    return LS.spa(D)\n'), other_means=with_change('lib_stats.py', lambda s: s.replace('out[:, j] = np.nanmean(X, 1)', 'out[:, j] = np.nanmedian(X, 1)')),
                   other_seed=with_change('b3_sleeves.py', lambda s: s.replace('SEED_FAM = lib.seed_of(30)', 'SEED_FAM = lib.seed_of(31)')))
        shutil.rmtree(d, ignore_errors=True)
        return real['ok'] and same and all(got.values()), f"{real['callers_found']} functions of research_V0.11 call spa, spa_p, spa_fixed or fast_spa, all listed {real['callers_as_listed']}; {real['lines_checked']} lines found; refused on a changed copy: {got}"
    R.run('AUD-code', "the audit stops when V0.11's code has a caller, a seed or a bootstrap it was not written for", a)

    def b():
        rec = [A.record_id(r) for r in A.runs()] + list(A.SYNTHETIC) + [x['record'] for x in A.not_replayed()]; left = A.unexplained(rec); n = len(A.stored_spa_results())
        one = A.unexplained([x for x in rec if x != 'out/B10/B10.json:FAM/windows/S1']); d = fresh('found'); os.makedirs(os.path.join(d, 'out', 'B99'))
        json.dump({'G': {'windows': [{'spa': {'p': 0}}], 'x': {'spa_p': 0}, 'arms': {'spa_ok': True}}}, open(os.path.join(d, 'out', 'B99', 'B99.json'), 'w'))
        with tree(d): new = A.unexplained(rec)
        ok = left == [] and one == ['out/B10/B10.json:FAM/windows/S1'] and new == ['out/B99/B99.json:G/windows/0', 'out/B99/B99.json:G/x'] and len(A.runs()) == 28 == len({r['run'] for r in A.runs()})
        return ok, f"{n} SPA results stored in research_V0.11/out, {len(left)} without a run; 28 runs on stored input; an unlisted run is found: {one}, {new}"
    R.run('AUD-found', 'every SPA result stored in research_V0.11/out belongs to a run of the tables, and an unlisted one is found', b)


# ===================================================================================================================== a whole run on a synthetic tree
def b10_tree(name, last_days=15, wrong_n=0, hole=False):
    """a research_V0.11 folder with a synthetic B10 family in S1: two members on 400 days and one with the last `last_days` of them"""
    root = fresh(name); os.makedirs(os.path.join(root, 'out', 'B10')); n = 400; g = gen(3); days = pd.date_range('2020-11-27', periods=n, freq='D', tz='UTC'); X = g.standard_normal((n, 3)) * 1e-4
    X[:n - last_days, 2] = np.nan
    if hole: X[200:203, 1] = np.nan
    names = ['B10.2-D|250|f0', 'B10.2-V|250|f0', 'B10.3|U1|f0']; pd.DataFrame(X, index=days, columns=[f'{m}|S1|d_t' for m in names]).to_csv(os.path.join(root, 'out', 'B10', 'b10_dt_daily.csv'), float_format='%.10g')
    fin = np.isfinite(X); span = lambda j: [str(days[np.flatnonzero(fin[:, j])[k]].date()) for k in (0, -1)]
    cell = lambda j: dict(n=int(fin[:, j].sum()) + (wrong_n if j == 1 else 0), first=span(j)[0], last=span(j)[1])
    with quiet(): bl = V.block_of(np.nanmean(X, 1), 10)
    json.dump(dict(FAM=dict(windows=dict(S1=dict(cells=names, days=n, first=str(days[0].date()), last=str(days[-1].date()), spa=dict(block=bl)))),
                   B102=dict(cells={f'{names[j]}|S1': cell(j) for j in (0, 1)}), B103=dict(cells={'U1|f0|S1': cell(2)})), open(os.path.join(root, 'out', 'B10', 'B10.json'), 'w'))
    return root, X, bl

def b10_run(): return next(r for r in A.runs() if r['run'] == 'B10 | F-MULTI | S1')

def t_run(R):
    def a():
        root, X, bl = b10_tree('run'); r = b10_run()
        with tree(root): x = A.replay_stored(r)
        with quiet(): Mb = V._joint_means(X, V.sb_indices(400, 5000, bl, seed=lib.SEED0 + 100)); Tb = v011_tstar()(X, B=5000, seed=lib.SEED0 + 100)['p']
        n = int(np.isnan(Mb).any(1).sum()); keys = set(); walk = lambda v: ([keys.add(k) or walk(w) for k, w in v.items()] if isinstance(v, dict) else [walk(w) for w in v] if isinstance(v, list) else None); walk(x)
        ok = x['draws_with_a_nan_member_mean'] == n == int(np.isnan(Tb).sum()) > 0 and x['affected_members'] == [dict(member='B10.3|U1|f0', finite_days=15, draws_with_a_nan_mean=n)] and x['members_that_miss_a_day'] == 1 \
            and x['fewest_finite_days'] == 15 and x['days'] == 400 and x['block'] == bl and x['draws'] == 5000 and not (keys & FORBIDDEN) and A.not_counts(x) == []
        e = {}
        for nm, kw in (('another number of days than stored', dict(wrong_n=1)), ('a hole in a member\'s days', dict(hole=True))):
            root, _, _ = b10_tree('run_bad', **kw)
            with tree(root): e[nm] = bool(raised(lambda: A.replay_stored(r)))
        return ok and all(e.values()), (f"a synthetic B10 family with a member on 15 of 400 days: {x['draws_with_a_nan_member_mean']} of 5,000 draws, as counted from the values with V0.11's _joint_means ({n}) and T*; the member and its days are "
                                       f"named {x['affected_members']}; only counts in the row {A.not_counts(x) == []}; refused: {e}")
    R.run('AUD-run', 'a run with a member on few days, from its stored file and record to its row of counts', a)

    def b():
        root, _, _ = b10_tree('units'); r = b10_run(); got = []; g = gen(4); f = g.random((40, 2)) < .8
        for u in l2t.UNITS:
            i = pd.date_range('2021-12-20', periods=40, freq='D', tz='UTC').as_unit(u); s = [pd.Series(f[:, j], index=i) for j in (0, 1)]; w = A.W14['S1']
            with tree(root):
                x = A.has_value('B10/b10_dt_daily.csv'); x = x.copy(); x.index = pd.DatetimeIndex(x.index).as_unit(u); A._FILES['B10/b10_dt_daily.csv'] = x
                names, fin, span, _, c = A.day_sets(r)
            got.append(l2t.canon(dict(cut=A.cut(i, w), both=A.both(s[0], s[1], w), returns=A.both(A.returns(s[0]), A.returns(s[1]), None), names=names, fin=fin, span=span, ok=c['ok'])))
        v = [pd.Series([5., np.nan, 4., 3., np.nan, 6.]), pd.Series([np.nan, 1., 2., np.nan, np.nan, 3.])]
        same = all(list(A.returns(x.notna())[lambda k: k].index) == list(x.dropna().pct_change().dropna().index) for x in v)
        ok = all(x == got[0] for x in got) and same and dict(got[0][1])['ok'] is True
        return ok, f"days, windows and the day matrix are equal at {', '.join(l2t.UNITS)} {all(x == got[0] for x in got)}; the days of a return are those of dropna().pct_change().dropna() {same}"
    R.run('AUD-four', 'the day functions give the same days at four index resolutions (L2-19)', b)


# ===================================================================================================================== the record
def t_record(R):
    p = A.OUT_JSON; desc = 'the single run: registered before it ran, once; a record of counts that matches its hash'
    if not os.path.exists(p): return R.deferred('AUD-record', desc, 'the audit has not run yet (python3 -I l2_audit_spa.py)')
    def a():
        b = open(p, 'rb').read(); h = open(p[:-5] + '.sha256', encoding='utf-8').read().split()[0]; rec = json.loads(b); keys = set()
        walk = lambda v: ([keys.add(k) or walk(w) for k, w in v.items()] if isinstance(v, dict) else [walk(w) for w in v] if isinstance(v, list) else None); walk(rec)
        L = [json.loads(x) for x in open(lib.REGISTER, encoding='utf-8') if x.strip()]; mine = [r for r in L if r.get('name') == A.NAME[:200]]
        reg = [(r['status'], r['family'], r['kind'], r.get('label'), r['key'] == rec['key'], str(r.get('prereg')).startswith('research_V0.12/PREREG.md#L2.1@')) for r in mine]
        order = reg == [('registered', 'deterministic', 'test', 'confirmatory', True, True), ('ran', 'deterministic', 'test', 'confirmatory', True, True)]; tied = len(mine) == 2 and mine[1]['note'].endswith(h[:16])
        hist = os.path.join(lib.OUT, 'prereg_history.txt'); pre = {lib.check_prereg()} | (set(open(hist, encoding='utf-8').read().split()) if os.path.exists(hist) else set())      # a later amendment changes the pinned hash
        S = rec['summary']; hit = [x['run'] for x in rec['runs'] if x['draws_with_a_nan_member_mean']]
        full = all(x['draws_with_a_nan_member_mean'] == 0 for x in rec['runs'] if not x['members_that_miss_a_day'])
        runs = [x['run'] for x in rec['runs'] if x['input'] == 'stored daily files'] == [r['run'] for r in A.runs()] and all(x['days_check']['ok'] for x in rec['runs'] if x['days_check'])
        hashed = lib.sha256_bytes(b) == h; counts = A.not_counts(rec) == [] and not (keys & FORBIDDEN); s3 = rec['s3']['last_day_read'] == '2025-12-08' and rec['s3']['vault_open'] is False and all(x['window'][1] <= '2025-12-08' for x in rec['runs'] if x['window'])
        ok = hashed and order and tied and counts and runs and full and s3 and S['which'] == hit and S['runs_with_a_count_above_zero'] == len(hit) and S['stored_spa_results_without_a_run'] == 0 and rec['prereg_sha256'] in pre
        return ok, (f"out/L2_audit_spa.json matches its hash {hashed}; one 'registered' line and then one 'ran' line under its key {order}, the 'ran' line ends with the record's hash {tied}; only counts, no key of a statistic {counts}; "
                    f"{S['runs_on_stored_input']} runs on stored input with the stored days {runs}, {S['synthetic_checks_replayed']} synthetic checks; runs with a count above zero {S['runs_with_a_count_above_zero']} {hit}; a family whose members have "
                    f"every day counts 0 {full}; no row after 2025-12-08 and no open vault {s3}")
    R.run('AUD-record', desc, a)


# ===================================================================================================================== main
def main(argv=()):
    """every check, or a development run on some of them (-k=<id>,<id> only these; -x=<id>,<id> without these; saved under another name)"""
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('AUDIT', only=only, skip=skip); os.makedirs(TMPA, exist_ok=True)
    t_count(R); t_files(R); t_found(R); t_run(R); t_record(R); shutil.rmtree(TMPA, ignore_errors=True)
    R.save('test_audit_spa' if not (only or skip) else 'test_audit_spa_partial')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
