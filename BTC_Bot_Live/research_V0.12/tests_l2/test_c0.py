"""Batch L2, calibration component C0 (l2_c0_var_sr.py; PREREG-2 2.8 and 2.9, D-V12-L2-17): var_sr, the bar N and t_DSR.

Run: python3 -I tests_l2/test_c0.py [-k=<id>,<id>] [-x=<id>]   (from research_V0.12; no network, no git). Every value here is synthetic,
except in C0-real (V0.11's register and stored records, blind: counts and booleans, every value replaced by a normal quantile) and
C0-record (the record of the single run). Nothing here reads S3; --s3-batch is accepted and ignored, so every test file is called alike.

Seeds: none. The fixtures are normal quantiles and short written series; nothing is drawn."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import contextlib, io, json, math, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, ...)
import l2t
import lib, lib_stats as LS
import l2_c0_var_sr as C
import l2_k4

TMPC = os.path.join(l2t.TMPD, 'c0')
q = lambda i, k: C.NormalDist().inv_cdf((i + 1) / (k + 1))
SL = [a for a in C.STAT if not a.startswith('B7') and a not in C.SERIES]; DI = [a for a in C.STAT if a.startswith('B7')]      # the arms with a t, in the fixture's order
VALUE_KEYS = {'t', 'sr', '_t', '_sr', 'stat', 'values_list', 'est', 'se', 'p', 'mean', 'cagr', 'ret'}                         # keys a record without single-arm values must not have

def fresh(name):
    d = os.path.join(TMPC, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d

def raised(fn, exc=(RuntimeError, ValueError)):
    try: fn(); return None
    except exc as e: return f'{type(e).__name__}: {e}'

@contextlib.contextmanager
def patched(obj, **kw):
    old = {k: getattr(obj, k) for k in kw}
    for k, v in kw.items(): setattr(obj, k, v)
    try: yield
    finally:
        for k, v in old.items(): setattr(obj, k, v)

def quiet(fn):
    s = io.StringIO()
    with contextlib.redirect_stdout(s): r = fn()
    return r, s.getvalue()

def close(a, b, rel=1e-9): return abs(a - b) <= rel * max(abs(a), abs(b))
def rnd(x): return round(x, 4)                   # the register's 4 decimals


# ===================================================================================================================== t_DSR
PLAN = {129: (4.267, 5.578, 6.890, 9.515), 1482: (5.014, 6.700, 8.386, 11.761), 109: (4.208, 5.491, 6.773, 9.340), 113: (4.221, 5.509, 6.798, 9.377), 95: (4.160, 5.418, 6.676, 9.195), 25: (3.644, 4.644, 5.644, 7.645)}      # design/prereg_recheck_power.json, section B

def t_tdsr(R):
    def a():
        n = 2899; got = {N: tuple(round(C.t_dsr(N, n, c * c / n), 3) for c in (1., 1.5, 2., 3.)) for N in PLAN}
        with open(os.path.join(l2t.R12, 'design', 'prereg_recheck_power.json'), encoding='utf-8') as f: B = json.load(f)['B']
        same = {v['N']: tuple(v[f't_DSR c={c}'] for c in ('1', '1.5', '2', '3')) for v in B.values() if isinstance(v, dict)}
        cross = all(C.check_dsr(C.t_dsr(N, n, c * c / n), N, n, c * c / n) for N in PLAN for c in (1., 1.5, 2., 3.)); off = C.check_dsr(C.t_dsr(129, n, 1 / n) + .01, 129, n, 1 / n)
        return got == PLAN == same and cross and not off, f'24 planning values (6 bar N, var_sr = 1, 2.25, 4 and 9 over n) equal the design\'s to 3 decimals {got == PLAN == same}; the snapshot\'s dsr() crosses 0.95 at each of them {cross}, and not 0.01 away {not off}'
    R.run('C0-tdsr', "t_DSR equals the planning values of 2.8 and 2.9 and is where the bot's own dsr() crosses 0.95", a)

    def b():
        n = 2899; bad = {k: raised(lambda v=v: C.t_dsr(129, n, v)) for k, v in (('below 1/n', .5 / n), ('not a number', float('nan')), ('infinite', float('inf')))}
        big = C.t_dsr(1482, n, 400. / n); up = [C.t_dsr(129, n, c / n) for c in (1, 2, 4, 9)]; N = [C.t_dsr(k, n, 1 / n) for k in (25, 109, 129, 1482)]
        ok = all(bad.values()) and big > 60 and C.check_dsr(big, 1482, n, 400. / n) and up == sorted(up) and N == sorted(N) and len(set(up + N)) == 7
        return ok, f'refused: {sorted(k for k, v in bad.items() if v)}; a bar above the first bracket of 60 is found {big > 60}; t_DSR rises with var_sr and with N {up == sorted(up) and N == sorted(N)}'
    R.run('C0-tdsr-edge', 'a var_sr under the floor or not finite is refused; a high bar is found; the bar rises with var_sr and N', b)

    def c():
        x = [.01, -.02, .035, .0]; m = sum(x) / 4; hand = sum((v - m) ** 2 for v in x) / 3; days = C.span_days()
        ok = close(LS.var_sr_floor(x, 2899), hand) and LS.var_sr_floor([.01] * 5, 2899) == 1 / 2899 and days == 1461 + 1438 == 2899
        return ok, f'variance with ddof 1 by hand {close(LS.var_sr_floor(x, 2899), hand)}; equal members give the floor 1/n {LS.var_sr_floor([.01] * 5, 2899) == 1 / 2899}; the pooled span S1i and S2 has {days:,} days'
    R.run('C0-floor', 'var_sr is the ddof-1 variance, never below 1/n; n is the days of S1i and S2', c)

    def e():
        d = fresh('flat'); rows = C.fixture(d, t=lambda i, k: .5)
        with C.at(d):
            rec, out = C.build(rows, expect=C.EXPECT)
            with patched(C, T_BAR=9.): high = C.build(rows)[1]
        S = [r for r in out if r['seen']]; low = all(r['var_measured'] < 1 / 2899 == r['var_sr'] and r['floor_binds'] and r['t_dsr'] == r['t_dsr_at_floor'] for r in S); at = [round(r['bar'], 3) for r in S] == [4.267, 5.014, 4.208]; top = all(r['bar'] == 9. for r in high if r['seen'])
        return low and at and top, f'arms with nearly equal values: the 1/n floor binds in both families {low}, the bars are the planning values at the floor {at}; the fixed bar binds when it is the higher one {top}'
    R.run('C0-floor-binds', 'the floor 1/n and the fixed bar 3.8 each bind when they are the higher one', e)


# ===================================================================================================================== the synthetic register
def known(reading):
    """the variances of the fixture, written from its construction: final t_i = q(i), an earlier registration of the arm t_i + 1, two
    replaced runs of B7.6 t_i + 2 and t_i + 3, one constant series (0) in F-SLEEVE, a stored mean / SD of 2 q(i) / sqrt(1438)"""
    v = lambda x: float(np.var(x, ddof=1)); r = math.sqrt(1438); k, m = len(SL), len(DI); s = [rnd(q(i, k)) / r for i in range(k)] + [0.]; d = [rnd(q(i, m)) / r for i in range(m)]
    if reading == 'every_key':
        s += [rnd(q(i, k) + 1.) / r for i, a in enumerate(SL) if len(C.STAT[a]) == 2]; d += [rnd(q(i, m) + 2. + j) / r for i, a in enumerate(DI) if a.startswith('B7.6') for j in (0, 1)]
    if reading == 'register_n': d = [rnd(q(i, m)) / math.sqrt(1438 * {'B7.5-1h': 24, 'B7.5-4h': 6}.get(a, 1)) for i, a in enumerate(DI)]
    if reading == 'stored_series': s = [2 * q(i, k) / r if a in C.STORED_SR else s[i] for i, a in enumerate(SL)] + [0.]; d = [2 * q(i, m) / r if a in C.STORED_SR else d[i] for i, a in enumerate(DI)]
    return dict(zip(C.FAMILIES, (v(s), v(d))))

def t_synth(R):
    def a():
        d = fresh('synth'); rows = C.fixture(d)
        with C.at(d): rec, out = C.build(rows, expect=C.EXPECT)
        got = {r: {f: rec['variance'][f][r]['measured'] for f in C.FAMILIES} for r in C.READINGS}; ok = {r: all(close(got[r][f], known(r)[f]) for f in C.FAMILIES) for r in C.READINGS}
        apart = len({round(got[r][f], 12) for r in C.READINGS for f in C.FAMILIES}) == 7            # register_n changes F-DIST only
        by = {r['arms']: r for r in out}; bar = all(by[a]['var_sr'] == max(1 / 2899, got['binding'][f]) and by[a]['bar'] == max(3.8, by[a]['t_dsr']) and by[a]['t_dsr'] == C.t_dsr(by[a]['N'], 2899, by[a]['var_sr']) for a, f in (('HV1', 'F-SLEEVE'), ('CMR', 'F-SLEEVE'), ('TFB', 'F-DIST')))
        return all(ok.values()) and apart and bar and by['HV1']['var_sr'] == by['CMR']['var_sr'], f'the variances written from the construction are found under every reading {ok}; the readings differ on this register {apart}; var_sr, t_DSR and the bar of HV1, CMR and TFB follow from the binding one {bar}'
    R.run('C0-synth', 'on a synthetic register with a known answer: one value per arm, from its last registration, per day; the readings beside', a)

    def b():
        d = fresh('order'); rows = C.fixture(d)
        with C.at(d):
            K = {k['key']: k for f in C.FAMILIES for k in C.classify(rows, f)}; one = {}
            for k in K.values():
                if k['final']: one.setdefault(k['arm'], []).append(k)
            only = all(len(v) == 1 for v in one.values()) and set(one) == set(C.STAT); fixed = {a: one[a][0]['kind'] for a in SL if len(C.STAT[a]) == 2}
            names = [C.arm_of(x) for x in ('B3.3-ladder-A-fix1 tricks_lore-H4: batch B3', 'B7.2-evt_hmm volatility', 'M* composition choice 2 of 9: F4b (B1.1-F4b)')]
            dead = [r for r in rows if r['key'] == one['B4.2-e'][0]['key']]; more = rows + [dict(dead[0], status='archived')]; K2 = {k['key']: k for k in C.classify(more, 'F-SLEEVE')}; back = [k for k in K2.values() if k['arm'] == 'B4.2-e']
        moved = [(k['final'], k['cls']) for k in back]
        ok = only and set(fixed.values()) == {'variant'} and names == ['B3.3-ladder-A', 'B7.2-evt_hmm', None] and moved == [(True, 'sr_not_a_t'), (False, 'superseded_t')]
        return ok, f'every arm has one final registration {only}; the {len(fixed)} arms with a fix round use the fix round\'s {set(fixed.values()) == {"variant"}}; names give their arm {names}; when the fix round\'s run is archived, the first one is the arm\'s last registration, but its sr is not the t of the arm\'s final file: it is counted, not used {moved}'
    R.run('C0-one', 'one registration per arm gives the value: the last one that was not archived', b)

    def c():
        d = fresh('broken'); rows = C.fixture(d, break_=('B7.4-c',))
        with C.at(d):
            stop = raised(lambda: C.build(rows, expect=C.EXPECT)); rec, out = C.build(rows)
        d2 = fresh('other_n'); rows2 = C.fixture(d2); p = os.path.join(d2, 'B7', 'B7.json'); J = json.load(open(p, encoding='utf-8')); J['B7.2']['eval']['7']['S2']['n'] -= 1; json.dump(J, open(p, 'w', encoding='utf-8'))
        with C.at(d2): other = C.build(rows2)[0]['counts']['F-DIST']['sr_not_a_t']
        n = rec['counts']['F-DIST']; v = [rnd(q(i, 28)) / math.sqrt(1438) for i, a in enumerate(DI) if a != 'B7.4-c']; row = next(r for r in out if r['arms'] == 'TFB')
        ok = 'classification' in (stop or '') and n['sr_not_a_t'] == 1 and n['arms'] == 27 and close(rec['variance']['F-DIST']['binding']['measured'], float(np.var(v, ddof=1))) and row['lines_sr_not_a_t'] == 1 and row['N'] == 109 and other == 1
        return ok, f'one arm whose sr is not the t V0.11 stored: it counts in N ({row["N"]}), not in the variance ({n["arms"]} of 28 arms), its number is in the row ({row["lines_sr_not_a_t"]}); the final run stops on it before a value is used {"classification" in (stop or "")}; the same for a t stored with another n {other == 1}'
    R.run('C0-not-a-t', "2.8: a line whose sr cannot be identified as a t counts in N, not in the variance, and the number is given", c)

    def e():
        i = np.arange(24 * 100); x = np.sin(i * 1.7) + .05; m, s = x.mean(), x.std(ddof=1); t = m / (s / math.sqrt(len(x))); per = {a: C.STAT[a][0]['per_day'] for a in C.STAT if C.STAT[a][0]['per_day'] != 1}
        ok = close(t / math.sqrt(len(x) / 24), m / s * math.sqrt(24)) and per == {'B7.5-1h': 24, 'B7.5-4h': 6} and close(t / math.sqrt(len(x)), m / s)
        return ok, f'hourly series: t / sqrt(days) = the hourly Sharpe ratio x sqrt(24), the per-day one {close(t / math.sqrt(len(x) / 24), m / s * math.sqrt(24))}; t / sqrt(n in hours) is the ratio per hour; arms whose n is not in days: {per}'
    R.run('C0-days', 'per day, never annualized: an arm whose n is in candles is converted with its days', e)


# ===================================================================================================================== the stored daily series
def t_series(R):
    head = ',a|x,a|none,b|x,b|none\n'
    def a():
        d = fresh('series'); w = lambda n, s: open(os.path.join(d, n), 'w', encoding='utf-8').write(head + s)
        w('ok.csv', '2021-12-31 00:00:00+00:00,no,number,in,here\n2022-01-01 00:00:00+00:00,-0.01,-0.02,-0.1,0\n2022-01-02 00:00:00+00:00,0.05,-0.03,0,-0.1\n2022-01-03 00:00:00+00:00,,-0.03,0.2,0.2\n2025-12-08 00:00:00+00:00,-0.02,0.01,0,0\n2025-12-09 00:00:00+00:00,S3\n2026-12-08 00:00:00+00:00,S3,S3,S3,S3,S3,S3\n')
        w('order.csv', '2022-01-02 00:00:00+00:00,1,2,3,4\n2022-01-01 00:00:00+00:00,1,2,3,4\n'); w('cells.csv', '2022-01-02 00:00:00+00:00,1,2\n'); w('date.csv', 'x,1,2,3,4\n'); w('flat.csv', ''.join(f'2022-01-0{i} 00:00:00+00:00,{v},{v},1,1\n' for i, v in ((1, -.013), (2, .2), (3, -.4))))
        P = [('a|x', 'a|none'), ('b|x', 'b|none')]; sh = lambda x: float(np.mean(x) / np.std(x, ddof=1)); A = [.02 ** 2 - .01 ** 2, .03 ** 2, -.02 ** 2]; B = [-.1 ** 2, .1 ** 2, 0., 0.]
        with C.at(d):
            s = C.series_sr('ok.csv', P); one = C.series_sr('ok.csv', P[:1]); drop = dict(C.DROPPED); fl = C.series_sr('flat.csv', P); bad = {n: bool(raised(lambda n=n: C.series_sr(n + '.csv', P))) for n in ('order', 'cells', 'date')}
        ok = close(one[0], sh(A)) and one[1:] == (3, False) and close(s[0], min(sh(A), sh(B))) and drop == {'ok.csv': 2} and fl == (0., 3, True) and all(bad.values())
        return ok, (f'the test series d_t on the days both columns have, by hand {close(one[0], sh(A))}, the smallest cell for the arm {close(s[0], min(sh(A), sh(B)))}; two lines dated 2025-12-09 or later are dropped on their date (they do not even parse) {drop == {"ok.csv": 2}}, '
                    f'a day before S2 is not read; a constant series has Sharpe 0 {fl == (0., 3, True)}; refused: {bad}')
    R.run('C0-cut', 'the stored daily series: S2 days only, a line of S3 is dropped before anything else in it is read (D-V12-L2-1 item 3)', a)

    def b():
        paths = [(a, p) for a, L in C.STAT.items() for r in L for p in ([r['t'], r['n']] if 't' in r else [r['cells']])] + [(a, v[1]) for a, v in C.STORED_SR.items()]
        other = [a for a, p in paths if any(str(x).split('|')[0] in ('S1', 'S1e', 'S1i', 'S3') for x in p)]; bad = [raised(lambda w=w: C.stored('x.json', ('R31', w, 't')), ValueError) for w in ('S1', 'S3', 'S3|f0|x|y')]
        ok = other == [] and all(bad) and all('|S2|' in c for v in C.SERIES.values() for p in v[1] for c in p) and set(C.STAT) == set(SL) | set(DI) | set(C.SERIES) and (len(SL), len(DI), len(C.SERIES)) == (14, 28, 1)
        return ok, f'{len(paths)} paths, none names S1 or S3 {other == []}; such a path is refused before the file is opened {all(bad)}; {len(C.STAT)} arms: {len(SL)} and {len(DI)} with a t, {len(C.SERIES)} with a stored series only'
    R.run('C0-s2', 'only S2 values of the stored records are looked up', b)


# ===================================================================================================================== the bar N
def t_n(R):
    def a():
        rows = lib.register_prefix_rows(); B = {x['arms']: x for x in C.bar_n(rows)}; want = {'HV1': 129, 'HV2, MV1, HVG, CML-F': 129, 'CMR': 1482, 'TFB': 109, 'CMQ': 113, 'TFR': 95, 'TWF': 25}; per = {f: {a: len(v) for a, v in G.items()} for f, G in C.PLANNED.items()}
        same = {a: x['N'] for a, x in B.items()} == want and all(x['N'] == x['planning_n'] == x['register_keys'] + x['backfill'] + x['planned_keys'] + x['earlier_trials'] for x in B.values()); seen = [a for a, x in B.items() if x['seen']] == ['HV1', 'CMR', 'TFB']
        ok = same and seen and per['F-SLEEVE'] == {'HV1': 18, 'HV2': 29, 'MV1': 5, 'CMR': 12, 'HVG': 2, 'HV1-F': 1, 'CML-F': 1, 'MV1-F': 1, 'HV1-M': 1} and [sum(per[f].values()) for f in per] == [70, 10, 8, 6]
        return ok, f'bar N {({a: x["N"] for a, x in B.items()})}, as 2.9 {same}; the planned keys, one by one, add up to 2.9\'s counts per entry and family {ok}; seen: HV1, CMR, TFB {seen}'
    R.run('C0-n', 'the bar N is rebuilt from its parts: register keys, mapped BACKFILL, earlier trials, every planned key by name', a)

    def b():
        rows = lib.register_prefix_rows(); N0 = [x['N'] for x in C.bar_n(rows)]; later = [dict(family='F-SLEEVE', key='a', status='registered'), dict(family='F-SLEEVE', key='a', status='ran'), dict(family='F-SLEEVE', key='b', status='registered'), dict(family='F-DIST', key='c', status='registered')]
        X = C.bar_n(rows, later); still = [x['N'] for x in X] == N0; shown = {x['arms']: x['keys_v012_registered'] for x in X}
        P = json.loads(json.dumps(C.PLANNED)); P['F-SLEEVE']['HV1'].pop(); Q = json.loads(json.dumps(C.PLANNED)); Q['F-SLEEVE']['HV1'].pop(); Q['F-SLEEVE']['HV2'].append('x'); D = json.loads(json.dumps(C.PLANNED)); D['F-DIST']['CMQ'][1] = 'arm 1'; bad = []
        for p in (P, Q, D):
            with patched(C, PLANNED=p): bad.append(bool(raised(lambda: C.bar_n(rows))))
        with patched(lib, earlier_trials=lambda: raised_error()): gone = bool(raised(lambda: C.bar_n(rows)))
        ok = still and shown['HV1'] == shown['CMR'] == 2 and shown['TFB'] == 1 and shown['TFR'] == 0 and all(bad) and gone
        return ok, f'keys registered later are counted beside {shown["HV1"], shown["TFB"]} and do not move N {still}; refused: a planned key missing, one moved to another entry, one listed twice {bad}; no N without the table of earlier trials {gone}'
    R.run('C0-n-fixed', 'a key registered later never moves the bar N; a planned list that is not 2.9\'s is refused', b)

def raised_error(): raise RuntimeError('no table')


# ===================================================================================================================== the real register, blind
def keys_of(x):
    if isinstance(x, dict): return set(x) | {k for v in x.values() for k in keys_of(v)}
    return {k for v in x for k in keys_of(v)} if isinstance(x, (list, tuple)) else set()

def t_real(R):
    def a():
        rec, out = C.build(lib.register_prefix_rows(), lib.register().own_rows(), is_blind=True, expect=C.EXPECT); c = rec['checks']; drop = sum(rec['lines_after_2025_12_08_dropped_unread'].values())
        ok = all(c['every_arm_once'].values()) and all(c['sr_is_the_stored_t'].values()) and c['days_whole'] and c['series_constant'] == {'B3.4-cooldown': True} and drop == 365 and rec['blind'] and rec['note'].startswith('SMOKE, BLIND') and lib.s3_batch() is None
        return ok, (f"counts as recorded in EXPECT {rec['counts'] == C.EXPECT}; every arm of the two families has one value {all(c['every_arm_once'].values())}; the sr of all {sum(x['value_t'] for x in rec['counts'].values())} final registrations equals the t V0.11 stored, with its n {all(c['sr_is_the_stored_t'].values())}; "
                    f"B3.4-cooldown's stored series is constant (its stop never fired) {c['series_constant']['B3.4-cooldown']}; {drop} lines after 2025-12-08 dropped unread. Values: normal quantiles, no var_sr of V0.11's values was computed")
    R.run('C0-real', "V0.11's register, blind: every sr that enters the variance is the t that V0.11 stored for the arm", a)

    def b():
        d = fresh('vals'); rows = C.fixture(d)
        with C.at(d): real = C.build(rows)[0]; hid = C.build(rows, is_blind=True)[0]; K = C.classify(C.fixture(fresh('vals'), t=lambda i, k: 7. + i), 'F-DIST')
        C.write(os.path.join(d, 'w'), hid, []); no = 'blind' in (raised(lambda: C.bars(os.path.join(d, 'w'))) or '')
        with C.at(d): moved = C.build(C.fixture(d, t=lambda i, k: 7. + i * i), is_blind=True)[0]
        same = json.dumps(hid['variance']) == json.dumps(moved['variance']); keys = keys_of(real) & VALUE_KEYS; line = set(real['lines'][0]) == {'family', 'key', 'arm', 'cls', 'archived', 'sr_checked'}
        return same and not keys and line and no and len(K) == 63, f'two registers with other values give the same blind numbers {same}; bars() refuses a blind file {no}; the record names no value of a single arm {not keys}, its lines hold {sorted(real["lines"][0])}'
    R.run('C0-blind', 'the blind run\'s numbers do not depend on the values, and no record holds a value of a single arm', b)


# ===================================================================================================================== the runs
def t_runs(R):
    def a():
        d = fresh('final'); out = os.path.join(d, 'out'); os.makedirs(out); rows = C.fixture(os.path.join(d, 'v011')); r0 = lib.sha256_file(lib.REGISTER); o0 = sorted(os.listdir(lib.OUT)); et = lib.EARLIER_TRIALS
        with patched(lib, register_prefix_rows=lambda path=None: rows), patched(C, OUT=out, MARK=os.path.join(d, 'mark.json')), C.at(os.path.join(d, 'v011')), lib.temp_register() as T:
            first = []; build = C.build
            def watched(*a_, **k_): first.append([r['status'] for r in T.T.rows()]); return build(*a_, **k_)
            k1 = C.register_run()[0]; k2 = C.register_run()[0]; os.remove(C.MARK); T.T._rows = None; os.remove(T.T.path)
            with patched(C, build=watched): rc, text = quiet(C.final)
            L = [(r['status'], r['family'], r['kind'], r['key'] == k1) for r in T.T.rows()]; note = T.T.rows()[-1].get('note', ''); again = raised(C.final, SystemExit)
            B = C.bars(out); rec = json.load(open(os.path.join(out, 'var_sr.json'), encoding='utf-8')); files = sorted(os.listdir(out)); h = lib.sha256_file(os.path.join(out, 'var_sr.csv'))
            with open(os.path.join(out, 'var_sr.csv'), 'a', encoding='utf-8') as f: f.write('\n')
            torn = raised(lambda: C.bars(out)); none = raised(lambda: C.bars(fresh('nothing')))
        good = set(B) == {'HV1', 'CMR', 'TFB'} and all(isinstance(B[a]['N'], int) and B[a]['n_days'] == 2899 and B[a]['bar'] == max(3.8, B[a]['t_dsr']) and close(B[a]['var_sr'], rec['variance'][B[a]['family']]['binding']['var_sr'], 1e-15) for a in B)
        once = L == [('registered', 'deterministic', 'test', True), ('ran', 'deterministic', 'test', True)] and k1 == k2 and first == [['registered']] and note.endswith(h[:16]); clean = lib.sha256_file(lib.REGISTER) == r0 and sorted(os.listdir(lib.OUT)) == o0 and lib.EARLIER_TRIALS == et
        ok = rc == 0 and once and again and 'runs once' in again and good and files == sorted(C.FILES) and torn and none and clean and not rec['blind'] and not (keys_of(rec) & VALUE_KEYS)
        return ok, f'on a synthetic register, a throw-away research register and a throw-away out folder: registered before it computes, one key, one outcome line with the hash {once} (a run cut short keeps its registration); a second run is refused {bool(again)}; files {files}; bars() gives L2.C and L2.P the three seen arms {good} and refuses a changed or missing file {bool(torn and none)}; the real register and out/ are untouched {clean}'
    R.run('C0-final', 'the single run on synthetic input: registered first, writes its three files once, readable by the next components', a)

    def b():
        r0 = lib.sha256_file(lib.REGISTER); o0 = {f: lib.sha256_file(os.path.join(lib.OUT, f)) for f in os.listdir(lib.OUT) if os.path.isfile(os.path.join(lib.OUT, f))}; d = fresh('smoke')
        have = any(f in o0 for f in C.FILES)
        with patched(C, DEV=d): rc, text = quiet(C.smoke)
        same = lib.sha256_file(lib.REGISTER) == r0 and {f: lib.sha256_file(os.path.join(lib.OUT, f)) for f in os.listdir(lib.OUT) if os.path.isfile(os.path.join(lib.OUT, f))} == o0
        made = sorted(os.path.relpath(os.path.join(p, f), d) for p, _, fs in os.walk(d) for f in fs); blind = [raised(lambda x=x: C.bars(os.path.join(d, x))) for x in ('blind', 'synthetic')]
        ok = (rc == 0 or have) and same and len(made) == 7 and all('blind' in (x or '') for x in blind)
        return ok, f'the smoke run passes {rc == 0 or have} and leaves the register and out/ unchanged {same}; it writes {len(made)} files under its cache folder; bars() refuses its files as no result {all("blind" in (x or "") for x in blind)}'
    R.run('C0-smoke', 'the smoke run writes to its cache folder only', b)

    def c():
        fs = [os.path.join(l2t.R12, 'l2_c0_var_sr.py'), os.path.abspath(__file__)]; hits = l2_k4.spawn_calls(fs); src = open(fs[0], encoding='utf-8').read(); imp = [w for w in ('subprocess', 'import random', 'default_rng', 'urllib', 'research_V0.11 import', 'app.') if w in src]; raw = lib.audit_raw_calls(fs[0], force=True)
        return hits == [] and imp == [] and raw == [], f'calls that start a process {hits}; words of a process, a network call, a random draw or the live app in the script {imp}; calls around the trial wrapper {raw}'
    R.run('C0-clean', 'no process, no git, no network, no random draw, no bypass of the trial wrapper', c)


# ===================================================================================================================== the record
def t_record(R):
    p = os.path.join(lib.OUT, 'var_sr.json'); desc = 'the single run: registered before it ran, once; its bars follow from its own var_sr and N'
    if not os.path.exists(p): return R.deferred('C0-record', desc, 'C0 has not run yet (python3 -I l2_c0_var_sr.py --final)')
    def a():
        rec = json.load(open(p, encoding='utf-8')); B = C.bars(); L = [json.loads(x) for x in open(lib.REGISTER, encoding='utf-8') if x.strip()]; mine = [r for r in L if r.get('name') == C.NAME[:200]]; h = lib.sha256_file(os.path.join(lib.OUT, 'var_sr.csv'))
        order = [(r['status'], r['family'], r['kind'], r['key'] == rec['key']) for r in mine] == [('registered', 'deterministic', 'test', True), ('ran', 'deterministic', 'test', True)] and mine[-1]['note'].endswith(h[:16])
        bar = all(close(B[a]['t_dsr'], C.t_dsr(B[a]['N'], 2899, B[a]['var_sr'])) and B[a]['var_sr'] >= 1 / 2899 and B[a]['bar'] == max(3.8, B[a]['t_dsr']) and C.check_dsr(B[a]['t_dsr'], B[a]['N'], 2899, B[a]['var_sr']) for a in B); n = {a: B[a]['N'] for a in B} == {'HV1': 129, 'CMR': 1482, 'TFB': 109}
        ok = order and bar and n and rec['counts'] == C.EXPECT and not rec['blind'] and not (keys_of(rec) & VALUE_KEYS) and rec['v011_register_sha256'] == lib.sha256_bytes(lib.v011_register_bytes())
        return ok, f'hashes match (bars()); one registration and then one outcome line that ends with the hash of var_sr.csv {order}; t_DSR and the bar follow from var_sr and N {bar}; the bar N are 2.9\'s {n}; no value of a single arm {not (keys_of(rec) & VALUE_KEYS)}'
    R.run('C0-record', desc, a)


# ===================================================================================================================== main
def main(argv=()):
    """every check, or a development run on some of them (-k=<id>,<id> only these; -x=<id>,<id> without these; saved under another name)"""
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('C0', only=only, skip=skip); os.makedirs(TMPC, exist_ok=True)
    t_tdsr(R); t_synth(R); t_series(R); t_n(R); t_real(R); t_runs(R); t_record(R); shutil.rmtree(TMPC, ignore_errors=True)
    R.save('test_c0' if not (only or skip) else 'test_c0_partial')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
