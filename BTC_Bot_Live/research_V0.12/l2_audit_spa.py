"""research_V0.12 batch L2: the count-only audit of V0.11's stored SPA runs (owner-session decision D-V12-L2-7 in L2_OWNER_SESSION.md;
PREREG-2 section 3, "Audit carried in" and L2-5).

The defect (in V0.11 from the start; fixed in V0.12's lib_stats.spa). V0.11's spa takes every member's mean over the days that a bootstrap
draw holds. A member with no drawn day has a NaN mean (_joint_means: the nanmean of a row without a finite value). np.max then makes the
draw's T* NaN, NaN > T is False, and the draw counts as T* < T, so p is understated. b4_core.spa_p and b8_addons.spa_fixed call V0.11's
spa; b_D6.fast_spa is a faster copy of it with the same line.

What is counted. For every SPA run of V0.11 whose input is stored: the bootstrap draws in which a member has a NaN mean. The index draws
are replayed with V0.11's own functions (sb_indices and _joint_means of V0.12's lib_stats, which the script first shows to have V0.11's
source) under the run's own seed (V0.11's seeds: a replay, D-V12-L2-5), stored block and number of draws, on the run's own window. The
answer depends only on which days each member has, so nothing else is taken from the stored daily files: they are read as text and a cell
is only asked whether it is empty (V0.11 wrote a missing day as an empty cell). No value of a V0.11 series is parsed, and no p-value, t,
mean or return of a V0.11 arm is computed, printed or stored. _joint_means gets 0 on a member's days and NaN off them. Every member counts,
a constant one too (in V0.11's line its NaN mean divided by an infinite scale is still NaN), so a count is never below the count for the
live members alone.

The check that the days are the run's. Each member's number of days, first day and last day are compared with the ones the run itself
stored, and the union of days with the stored gate. A run that does not match stops the audit.

The check that no run is missing. (1) CALLS lists every function of research_V0.11/*.py that calls spa, spa_p, spa_fixed or fast_spa; the
script stops if a syntax-tree scan finds another. (2) Every SPA result in research_V0.11/out/**/*.json must belong to a run of the tables
below; the script stops if one does not.

Not replayed (a run whose input is not stored is listed, and no batch is rebuilt to get it):
  * B4.5-2, the 41 cores against hold: 26 of the 41 daily series were never saved. The run's own code keeps only the days on which every
    member has a return, so no member misses a day and no draw can have a NaN mean, whatever the block;
  * D6.4's 100 synthetic program worlds (800 calls of fast_spa): the worlds were made in memory and not saved. The stored list of arms
    gives each family's members and days, so the fewest days of any member are printed;
  * B8.2's guard never ran, so its call of spa_fixed never happened.
Three synthetic checks whose input is one seeded generator call (or a five-line function) of the script are replayed from that code: D6's
validation family, and A4's null families and planted family.

S3. Every window ends on or before 2025-12-08. The stored daily files run on to 2026-12-08: has_value looks at the date at the start of
each line and drops a line dated 2025-12-09 or later before anything else in it is looked at (tests_l2/test_audit_spa.py shows it). No
vault opening is needed or used.

Run from research_V0.12:
  python3 -I l2_audit_spa.py --inputs   (development: compares each run's days with the stored record; draws nothing, registers nothing,
                                         writes cache/dev/audit_spa/inputs.json)
  python3 -I l2_audit_spa.py            (the single run: registered as a deterministic key before anything is replayed, writes
                                         out/L2_audit_spa.json and out/L2_audit_spa.sha256; it refuses to run again)
research_V0.11 is only read. No git, no network."""
import sys; sys.dont_write_bytecode = True            # no __pycache__ in the research folders
import ast, csv, glob, hashlib, json, os, re, time, warnings
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, lib_stats as LS

V011 = os.path.join(lib.ROOT, 'research_V0.11')
OUT_JSON = os.path.join(lib.OUT, 'L2_audit_spa.json')
CKPT = os.path.join(lib.CACHE, 'audit_spa')           # the registration mark of a run that was cut short
NAME = "D-V12-L2-7: count-only audit of V0.11's stored SPA runs (bootstrap draws in which a member has a NaN mean; no p-value; not a hypothesis test)"
T = lib.T
LAST = str(lib.S2[1].date())                          # 2025-12-08: no row after it is read
W14 = dict(S1=lib.S1, S2=lib.S2)                                                  # b3_sleeves.W3, b4_core.W3
W16 = dict(S1=(T('2016-01-01'), T('2021-12-31')), S2=lib.S2)                      # b4_core.W42
W18 = dict(S1=(T('2018-01-01'), T('2021-12-31')), S2=lib.S2)                      # b3_sleeves.W32, b4_core.W41
DROPPED = {}                                          # stored file -> its lines after 2025-12-08, dropped unread

# ------------------------------------------------------------------ V0.11's code: the functions replayed, the lines relied on, every caller
SAME = ('_acov', 'politis_white', 'sb_indices', 'block_of', '_joint_means')
LINES = (       # (file of research_V0.11, a line this audit relies on: seeds, draws, windows, which days a member has, the defect)
    ('lib.py', 'SEED0 = 20261216'), ('lib.py', 'def seed_of(entry_number): return SEED0 + int(entry_number)'),
    ('lib_stats.py', 'def spa(D, B=5000, seed=0, mean_block=None, floor=10):'),
    ('lib_stats.py', 'if mean_block is None: mean_block = block_of(np.nanmean(D, 1)[np.isfinite(np.nanmean(D, 1))], floor)'),
    ('lib_stats.py', 'idx = sb_indices(D.shape[0], B, mean_block, seed=seed); Mb = _joint_means(D, idx)'),
    ('lib_stats.py', 'Tb = np.maximum(np.max(Z, 1), 0.); return float(np.mean(Tb > Tspa))'),
    ('b3_sleeves.py', 'SEED_FAM = lib.seed_of(30)'), ('b3_sleeves.py', 'B_BOOT = 5000'), ('b3_sleeves.py', 'sp = LS.spa(D.values, B=B_BOOT, seed=SEED_FAM, key=key)'),
    ('b3_sleeves.py', "j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna(); a = j.a.values; b = j.b.values"),
    ('b3_sleeves.py', "rs = s['r'].reindex(rc.index).fillna(0.); acct[nm] = (rc + w_.reindex(rc.index).fillna(0.) * rs).dropna()"),
    ('b4_core.py', 'SEED_FAM = lib.seed_of(40)'), ('b4_core.py', 'B_BOOT = 5000'), ('b4_core.py', 'sp = LS.spa(Dv, B=B_BOOT, seed=seed, key=key)'),
    ('b4_core.py', 'sp = spa_p(D.values, key, SEED_FAM)'), ('b4_core.py', "ra = {nm: acct[(C, fk, nm)].pct_change().dropna() for nm in ('none', 'b', 'e', 'off', 'b_refresh')}"),
    ('b4_core.py', "R = pd.concat({k: wcut(v, w12) for k, v in mem.items()}, axis=1).dropna()"), ('b4_core.py', "sp = spa_p(Dd, K['B4.5-2'], seed)"),
    ('b4_fix2.py', 'B3_SEED_FAM = lib.seed_of(30)'), ('b4_fix2.py', 'if corrected: sp = B4.spa_p(D.values, key, seed)'),
    ('b4_fix2.py', 's_ = LS.spa(D.values, B=B4.B_BOOT, seed=seed, key=key)'),
    ('b4_fix2.py', 'v3 = gate_of(c3, key, B3_SEED_FAM, corrected=False); v4 = gate_of(c4, key, B4.SEED_FAM)'),
    ('b4_fix2.py', "out['windows'][w] = gate_of({**c3, **c4}, key, B4.SEED_FAM)"),
    ('b6_short.py', "SEEDS = {f'B6.{i}': lib.seed_of(60 + i) for i in range(1, 6)}"), ('b6_short.py', 'B_BOOT = 5000'),
    ('b6_short.py', "sp = LS.spa(D.values, B=B_BOOT, seed=SEEDS['B6.2'], key=K['B6.2-S'])"),
    ('b6_fix1.py', "j = pd.concat([va.pct_change().dropna().rename('a'), vu.pct_change().dropna().rename('b')], axis=1).dropna()"),
    ('b6_fix1.py', "sp = LS.spa(D.values, B=B6.B_BOOT, seed=B6.SEEDS['B6.2'], mean_block=blk, key=key)"),
    ('b10_multi.py', "'family': lib.seed_of(100)}"), ('b10_multi.py', 'B_BOOT = 5000'), ('b10_multi.py', "sp = LS.spa(D.values, B=B_BOOT, seed=SEEDS['family'], key=key)"),
    ('b_D6.py', "SEEDS = {k: lib.SEED0 + 600 + i for i, k in enumerate(('D6.0', 'D6.1', 'D6.2', 'D6.3', 'D6.4', 'D6.5', 'D6.6'))}"),
    ('b_D6.py', "rng = np.random.default_rng(SEEDS['D6.0'] + 1); val = {}"),
    ('b_D6.py', 'D = rng.standard_normal((600, 7)) * np.array([1, 2, .5, 1, 1, 3, 1.])[None, :] + .05'),
    ('b_D6.py', 'D[:100, 2] = np.nan; D[400:, 5] = np.nan; D[::7, 6] = np.nan'),
    ('b_D6.py', 'sl = lib.spa(D, B=2000, seed=12, key=K); sf = fast_spa(D, B=2000, seed=12)'),
    ('b_D6.py', "SPA_FAM = ('F-RISK', 'F-SLEEVE', 'F-SHORT', 'F-MULTI')"), ('b_D6.py', 'n64 = 50 if not dev else 2'),
    ('b_D6.py', 'sp = fast_spa(Dw, mean_block=block_rowmean(Dw), B=5000, seed=bseed + 3)'),
    ('test_lib.py', 'sims = 100; B = 1000;'), ('test_lib.py', 'rng = np.random.default_rng(lib.SEED0 + 4000 + s); D = _null_family(rng)'),
    ('test_lib.py', "if LS.spa(D, B=B, seed=s, mean_block=10, key=KEY)['p'] < .05"),
    ('test_lib.py', 'rng = np.random.default_rng(lib.SEED0 + 4100); D = _null_family(rng); D[:, 0] += .25'),
    ('test_lib.py', 'sp = LS.spa(D, B=1000, seed=1, mean_block=10, key=KEY)'),
)
SPA_NAMES = ('spa', 'spa_p', 'spa_fixed', 'fast_spa')
CALLS = {       # every function of research_V0.11/*.py that calls one of SPA_NAMES -> the names it calls
    'b10_multi.py::family': ['spa'], 'b3_sleeves.py::family_tests': ['spa'], 'b4_core.py::run_b45': ['spa_p'], 'b4_core.py::spa_p': ['spa'],
    'b4_core.py::spa_stepm': ['spa_p'], 'b4_fix2.py::gate_of': ['spa', 'spa_p'], 'b6_fix1.py::stepm_fix': ['spa'], 'b6_short.py::family_b62': ['spa'],
    'b8_addons.py::run_guard': ['spa_fixed'], 'b8_addons.py::spa_fixed': ['spa'], 'b_D6.py::d64_world': ['fast_spa'], 'b_D6.py::validate': ['fast_spa', 'spa'],
    'test_lib.py::A4': ['spa'], 'test_lib.py::A4_power_of_tests': ['spa']}


def text_of(name):
    with open(os.path.join(V011, name), encoding='utf-8') as f: return f.read()

def source_of(src, name):
    """the source text of the top-level function `name` in the Python source src"""
    return next(ast.get_source_segment(src, n) for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == name)

def call_sites():
    """{file::top-level function: sorted names of SPA_NAMES it calls} over research_V0.11/*.py, from the syntax trees"""
    out = {}
    for p in sorted(glob.glob(os.path.join(V011, '*.py'))):
        f = os.path.basename(p)
        for n in ast.parse(text_of(f)).body:
            hits = {getattr(c.func, 'attr', getattr(c.func, 'id', None)) for c in ast.walk(n) if isinstance(c, ast.Call)} & set(SPA_NAMES)
            if hits: k = f"{f}::{getattr(n, 'name', '<module>')}"; out[k] = sorted(set(out.get(k, [])) | hits)
    return out

def code_check():
    """the V0.11 code this audit rests on: the replayed functions have the same source in V0.12's lib_stats, every line of LINES is in its
    file, and the callers are exactly CALLS; raises if one is not so"""
    with open(os.path.join(HERE, 'lib_stats.py'), encoding='utf-8') as f: b = f.read()
    a = text_of('lib_stats.py'); src = {f: text_of(f) for f in {f for f, _ in LINES}}; calls = call_sites()
    r = dict(replayed_functions_have_v011_source={n: source_of(a, n) == source_of(b, n) for n in SAME}, lines_checked=len(LINES),
             lines_missing=[f'{f}: {s}' for f, s in LINES if s not in src[f]], callers_found=len(calls), callers_as_listed=calls == CALLS)
    r['ok'] = all(r['replayed_functions_have_v011_source'].values()) and not r['lines_missing'] and r['callers_as_listed']
    if not r['ok']: raise RuntimeError(f'research_V0.11 is not the code this audit was written for: {r}; callers {calls}')
    return r


# ------------------------------------------------------------------ the stored files: which days each column has
_FILES = {}; _JSON = {}

def has_value(rel):
    """a stored daily file of research_V0.11/out as a table of booleans, days x columns: is the cell filled? The file is read as text; no
    value is parsed. A line dated 2025-12-09 or later is dropped on the date at its start, before anything else in it is looked at."""
    if rel in _FILES: return _FILES[rel]
    days = []; rows = []; dropped = 0
    with open(os.path.join(V011, 'out', rel), encoding='utf-8', newline='') as f:
        names = next(csv.reader([f.readline()]))[1:]
        for line in f:
            d = line[:10]
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', d): raise RuntimeError(f'{rel}: a line does not start with a date')
            if d > LAST: dropped += 1; continue
            c = line.rstrip('\r\n').split(',')[1:]
            if len(c) != len(names): raise RuntimeError(f'{rel}: a line does not have {len(names)} cells')
            days.append(d); rows.append([v != '' for v in c])
    x = pd.DataFrame(np.array(rows, bool).reshape(len(days), len(names)), index=pd.to_datetime(days, utc=True), columns=names)
    if not (x.index.is_monotonic_increasing and x.index.is_unique and x.columns.is_unique): raise RuntimeError(f'{rel}: days or columns are not in order or repeat')
    if len(x) and x.index[-1] > lib.S2[1]: raise lib.S3Refused(f'{rel}: a row after {LAST} was kept')
    DROPPED['out/' + rel] = dropped; _FILES[rel] = x; return x

def stored(rel, path=()):
    """an element of a stored V0.11 record (research_V0.11/out/<rel>)"""
    if rel not in _JSON:
        with open(os.path.join(V011, 'out', rel), encoding='utf-8') as f: _JSON[rel] = json.load(f)
    x = _JSON[rel]
    for k in path: x = x[k]
    return x


# ------------------------------------------------------------------ the days of each member, by V0.11's own construction
# Every member is d_t = min(r_benchmark, 0)^2 - min(r_arm, 0)^2 on the days of its window on which both have a return (compare and dser of
# b3_sleeves, b4_core and b6_short), so its days are the days both have. Each builder returns {member: (its days, the record of the run
# that holds the member's own n and, where stored, its first and last day)}.
def cut(d, w): return d if w is None else d[(d >= w[0]) & (d <= w[1])]

def both(a, b, w):
    """the days of window w (None: all) on which both columns hold a return"""
    return cut(a.index[a.values & b.values], w)

def returns(v):
    """the days of v.dropna().pct_change().dropna() for a column of account values: every day with a value but the first"""
    r = v.copy(); k = np.flatnonzero(v.values); r.iloc[k[:1]] = False; return r

def b3_sleeve(w, fix1):
    """B3's F-SLEEVE members: B3.1 and B3.3 on the account at 85 USD, B3.4 on the sleeve. A B3.3 account return exists on every day that V7ns
    has one (the sleeve's missing days are filled with 0 there), with and without fix round 1. b4_fix2.py took V7ns's returns from the stored
    benchmark path instead; that path starts on 2013-12-31, so its first return is 2014-01-01 too and the days are the same."""
    x = has_value('B3/b31_daily_returns.csv'); z = has_value('B3/b34_sleeve_daily.csv'); D = {}; R = 'B3/B3.json'; F = 'B3/B3_fix1.json' if fix1 else R
    for a in ('B3.1-G1-M0', 'B3.1-G1-Mstar', 'B3.1-G2-M0', 'B3.1-G2-Mstar'):
        D[f'{a}|85|cex0'] = both(x[f'{a}|85|cex0'], x['V7ns|85|cex0'], W14[w]), stored(R, ('R31', 'arms', a, '85|cex0', w))
    for fk, ex in (('f0', 'cex0'), ('f25', 'cex25')):
        for a in ('crashbuy-A', 'crashbuy-B', 'ladder-A', 'ladder-B'): D[f'B3.3-{a}|85|{fk}'] = both(x[f'V7ns|85|{ex}'], x[f'V7ns|85|{ex}'], W14[w]), stored(F, ('R33', 'arms', f'B3.3-{a}', f'85|{fk}', w))
        for arm in ('delayed_stop', 'cooldown', 'dd_stop'):
            for sl in ('crashbuy', 'ladder'):
                c = f'{w}|{fk}|{sl}|'
                if f'bitstamp|{c}{arm}' in z.columns: D[f'B3.4-{arm}|{sl}|{fk}'] = both(z[f'bitstamp|{c}{arm}'], z[f'bitstamp|{c}nostop'], W14[w]), stored(R, ('R34', 'venues', 'bitstamp', 'cells', c + arm))
    return D

def b3_risk(w):
    """B3's one F-RISK member, from 2018"""
    x = has_value('B3/b32_daily_returns.csv'); return {'B3.2-M0|85|cex0': (both(x['M0|85|cex0'], x['V7ns|85|cex0'], W18[w]), stored('B3/B3.json', ('R32', 'arms', 'B3.2-M0', 'cex0', w)))}

def b4_risk(w):
    """F-RISK as B4 ran it (b4_core.family_risk): B3.2-M0, B4.1-A in S2 only, B4.1-B and -C from 2018, B4.3 at both cost levels"""
    D = b3_risk(w); x = has_value('B4/b41_daily_returns.csv'); y = has_value('B4/b43_daily_returns.csv'); R = 'B4/B4.json'
    for a in ('A', 'B', 'C') if w == 'S2' else ('B', 'C'): D[f'B4.1-{a}|85|cex0'] = both(x[f'B4.1-{a}|cex0'], x['V7ns|cex0'], W18[w]), stored(R, ('R41', 'arms', f'B4.1-{a}', w))
    for ex in ('cex0', 'cex25'): D[f'B4.3|85|{ex}'] = both(y[f'blend|85|{ex}'], y[f'V7ns|85|{ex}'], W14[w]), stored(R, ('R43', 'cells', f'85|{ex}', w))
    return D

def b4_sleeve(w, rel='B4/B4.json'):
    """B4.2's three F-SLEEVE members on the account. Fix round 1 recomputed them and changed only sleeve-level numbers: its SPA and StepM gate
    equals the registered one in every stored number (B4_fix1.json, identity_checks), so the stored accounts are its input too."""
    x = has_value('B4/b42_daily.csv'); r = lambda fk, nm: returns(x[f'85|{fk}|{nm}|account']); n = lambda fk, c: stored(rel, ('R42', 'cells', f'85|{fk}', w, 'cmp', c))
    return {'B4.2-e|85|f0': (both(r('f0', 'e'), r('f0', 'none'), W16[w]), n('f0', 'e_vs_none')), 'B4.2-e|85|f25': (both(r('f25', 'e'), r('f25', 'none'), W16[w]), n('f25', 'e_vs_none')),
            'B4.2-off|85|f0': (both(r('f0', 'off'), r('f0', 'b'), W16[w]), n('f0', 'off_vs_b'))}

def b6_short(w):
    """F-SHORT's four members at 85 USD (each window is its own engine run, so its columns hold that window only)"""
    x = has_value('B6/b6_daily_85usd.csv'); r = lambda a, cl: returns(x[f'b62_{a}|{cl}|{w}|85|value'])
    return {f'{A}|{cl}': (both(r(a, cl), r('u', cl), None), stored('B6/B6.json', ('B62', 'arms', A, f'85|{cl}|{w}', 'arm'))) for a, A in (('s', 'B6.2-S'), ('q', 'B6.2-Q')) for cl in ('c1', 'c2')}

def b10_multi(w):
    """F-MULTI's ten members: B10 stored their d_t itself"""
    x = has_value('B10/b10_dt_daily.csv'); e = f'|{w}|d_t'; D = {}
    for c in (c for c in x.columns if c.endswith(e)):
        m = c[:-len(e)]; at = ('B103', 'cells', m[len('B10.3|'):] + '|' + w) if m.startswith('B10.3|') else ('B102', 'cells', m + '|' + w)
        D[m] = x.index[x[c].values], stored('B10/B10.json', at)
    return D


# ------------------------------------------------------------------ the runs whose input is stored
S30, S40, S62, S100 = (lib.seed_of(k) for k in (30, 40, 62, 100))       # V0.11's seeds (SEED0 + entry number, unchanged in V0.12's lib)

def runs():
    """every SPA run of V0.11 on stored input, two windows each: where its gate is stored, its seed, its draws and the builder of its days"""
    R = []
    def add(tag, fam, script, rel, path, seed, build, kind='gate'):
        for w in ('S1', 'S2'): R.append(dict(run=f'{tag} | {fam} | {w}', family=fam, script=script, rel=rel, path=tuple(w if k == '*' else k for k in path), kind=kind, w=w, seed=seed, draws=5000, build=build))
    G = ('windows', '*'); FIX1 = 'B4/B4_fix1.json'
    add('B3', 'F-SLEEVE', 'b3_sleeves.py', 'B3/B3.json', ('FS',) + G, S30, lambda w: b3_sleeve(w, False))
    add('B3', 'F-RISK', 'b3_sleeves.py', 'B3/B3.json', ('FR',) + G, S30, b3_risk)
    add('B3 fix round 1', 'F-SLEEVE', 'b3_fix1.py', 'B3/B3_fix1.json', ('FS',) + G, S30, lambda w: b3_sleeve(w, True))
    add('B3 fix round 1, registered cells', 'F-SLEEVE', 'b3_fix1.py', 'B3/B3_fix1.json', ('FS_registered',) + G, S30, lambda w: b3_sleeve(w, False))
    add('B3 fix round 1', 'F-RISK', 'b3_fix1.py', 'B3/B3_fix1.json', ('FR',) + G, S30, b3_risk)
    add('B4', 'F-RISK', 'b4_core.py', 'B4/B4.json', ('FR',) + G, S40, b4_risk)
    add('B4', 'F-SLEEVE', 'b4_core.py', 'B4/B4.json', ('FS',) + G, S40, b4_sleeve)
    add('B4 fix round 1', 'F-SLEEVE', 'b4_fix1.py', FIX1, ('FS',) + G, S40, lambda w: b4_sleeve(w, FIX1))
    add("B4 fix round 2, check on B3's cells", 'F-SLEEVE', 'b4_fix2.py', 'B4/B4_fix2.json', ('FS_union', 'validation', '*', 'B3_cells_vs_B3_fix1'), S30, lambda w: b3_sleeve(w, True), 'check')
    add("B4 fix round 2, check on B4.2's cells", 'F-SLEEVE', 'b4_fix2.py', 'B4/B4_fix2.json', ('FS_union', 'validation', '*', 'B42_cells_vs_B4_fix1'), S40, lambda w: b4_sleeve(w, FIX1), 'check')
    add('B4 fix round 2, the union', 'F-SLEEVE', 'b4_fix2.py', 'B4/B4_fix2.json', ('FS_union',) + G, S40, lambda w: {**b3_sleeve(w, True), **b4_sleeve(w, FIX1)})
    add('B6', 'F-SHORT', 'b6_short.py', 'B6/B6.json', ('FAM62',) + G, S62, b6_short)
    add('B6 fix round 1', 'F-SHORT', 'b6_fix1.py', 'B6/B6_fix1.json', ('stepm', '*'), S62, b6_short, 'b6fix')
    add('B10', 'F-MULTI', 'b10_multi.py', 'B10/B10.json', ('FAM',) + G, S100, b10_multi)
    return R

def record_id(r): return f"out/{r['rel']}:{'/'.join(r['path'])}"

def gate_of(r):
    """what the stored gate says about a run's input: members, days, first and last day, block; nothing else is taken from it. The four check
    runs of b4_fix2.py stored only how far their block was from a published gate's: that gate gives the rest, and `diff` the distance."""
    x = stored(r['rel'], r['path'])
    if r['kind'] == 'b6fix': return dict(members=list(x['recomputed_as_registered']), days=x['days'], span=None, block=x['reproduction']['block'], diff=0.)
    diff = 0.
    if r['kind'] == 'check': diff = x['abs_block']; x = stored(*{'B3_cells_vs_B3_fix1': ('B3/B3_fix1.json', ('FS', 'windows', r['w'])), 'B42_cells_vs_B4_fix1': ('B4/B4_fix1.json', ('FS', 'windows', r['w']))}[r['path'][-1]])
    return dict(members=x['cells'], days=x['days'], span=[x['first'], x['last']], block=x['spa']['block'], diff=diff)

def day_sets(r):
    """a run's members and their days: (names, matrix days x members of 'the member has this day', first and last day, the stored gate, the
    comparison with the stored record)"""
    q = gate_of(r); D = r['build'](r['w']); names = list(q['members'])
    if set(D) != set(names): raise RuntimeError(f"{r['run']}: the members differ from the stored gate's: {sorted(set(D) ^ set(names))}")
    u = D[names[0]][0]
    for n in names[1:]: u = u.union(D[n][0])
    fin = np.column_stack([u.isin(D[n][0]) for n in names]); span = [str(u[0].date()), str(u[-1].date())]
    def same(n):
        d, x = D[n]; return len(d) == x['n'] and ('first' not in x or [str(d[0].date()), str(d[-1].date())] == [x['first'], x['last']])
    c = dict(members_as_stored=len(names), members_with_the_stored_days=sum(same(n) for n in names), days_as_stored=len(u) == q['days'], span_as_stored=None if q['span'] is None else span == q['span'],
             gaps=int(sum((d[-1] - d[0]).days + 1 - len(d) for d, _ in (D[n] for n in names))), last_day_allowed=span[1] <= LAST)
    c['ok'] = c['members_with_the_stored_days'] == len(names) and c['days_as_stored'] and c['span_as_stored'] is not False and c['gaps'] == 0 and c['last_day_allowed']
    return names, fin, span, q, c


# ------------------------------------------------------------------ the replay
def nan_draws(fin, block, draws, seed):
    """the bootstrap draws of a run in which a member has a NaN mean: V0.11's index draws, and V0.11's _joint_means on 0 (a member's days)
    and NaN (off them). fin (days, members): the member has this day. Returns (the draws with at least one NaN member mean, which are the
    draws whose T* is NaN in V0.11's spa; the count of each member)."""
    fin = np.asarray(fin, bool); idx = LS.sb_indices(fin.shape[0], int(draws), block, seed=seed)
    masks, inv = np.unique(fin, axis=1, return_inverse=True)                 # members on the same days share one computation
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning); M = LS._joint_means(np.where(masks, 0., np.nan), idx)      # 'Mean of empty slice': the case counted
    N = np.isnan(M)[:, np.ravel(inv)]
    return int(N.any(1).sum()), N.sum(0).astype(int)

def count_row(run, family, script, record, names, fin, block, draws, seed, **extra):
    """one row of the record: counts, the block and where the run is stored"""
    fin = np.asarray(fin, bool); n, each = nan_draws(fin, block, draws, seed); nf = fin.sum(0).astype(int)
    return dict(run=run, family=family, script=script, record=record, members=int(fin.shape[1]), days=int(fin.shape[0]), block=float(block), draws=int(draws), seed=int(seed),
                members_that_miss_a_day=int((nf < fin.shape[0]).sum()), fewest_finite_days=int(nf.min()), draws_with_a_nan_member_mean=n,
                affected_members=[dict(member=str(names[j]), finite_days=int(nf[j]), draws_with_a_nan_mean=int(each[j])) for j in range(len(nf)) if each[j]], **extra)

def replay_stored(r):
    names, fin, span, q, c = day_sets(r)
    if not c['ok']: raise RuntimeError(f"{r['run']}: the stored files do not give the days the run stored: {c}")
    x = dict(window=span, input='stored daily files', calls=1, draw_sets=1, block_source='stored', days_check=c)
    if r['kind'] == 'check': x['block_source'] = f"the published gate's block; the run stored only its distance to it, {q['diff']:.1e}"
    if q['diff']:            # the run's own block is the published one plus or minus that distance: the draws must not depend on which
        d = [LS.sb_indices(fin.shape[0], r['draws'], q['block'] + s * q['diff'], seed=r['seed']) for s in (-1, 0, 1)]
        x['same_draws_within_the_stored_distance'] = bool(np.array_equal(d[0], d[1]) and np.array_equal(d[1], d[2])); del d
        if not x['same_draws_within_the_stored_distance']: raise RuntimeError(f"{r['run']}: the index draws depend on the digits of the block that the run did not store")
    return count_row(r['run'], r['family'], r['script'], record_id(r), names, fin, q['block'], r['draws'], r['seed'], **x)

SYNTHETIC = ('out/D6/D6.json:log/validation', 'out/L/acceptance.json:A4/fwer', 'out/L/acceptance.json:A4_power_of_tests')      # where the three are stored

def replay_synthetic():
    """the three synthetic checks whose input the script makes with one seeded generator call or a five-line function (no V0.11 arm in them)"""
    syn = dict(window=None, input="synthetic, made by the script's own seeded code", days_check=None)
    rng = np.random.default_rng(lib.SEED0 + 600 + 1); D = rng.standard_normal((600, 7)) * np.array([1, 2, .5, 1, 1, 3, 1.])[None, :] + .05          # b_D6.validate
    D[:100, 2] = np.nan; D[400:, 5] = np.nan; D[::7, 6] = np.nan
    out = [count_row('D6 validation (spa and its copy, the same draws)', 'synthetic', 'b_D6.py', SYNTHETIC[0], range(7), np.isfinite(D), LS.block_of(np.nanmean(D, 1), 10), 2000, 12,
                     calls=2, draw_sets=1, block_source="spa's own rule on the synthetic family", **syn)]
    ns = dict(np=np); exec(compile(source_of(text_of('test_lib.py'), '_null_family'), 'research_V0.11/test_lib.py::_null_family', 'exec'), ns); fam = ns['_null_family']
    R = [count_row('A4 (100 null families)', 'synthetic', 'test_lib.py', SYNTHETIC[1], range(20), np.isfinite(fam(np.random.default_rng(lib.SEED0 + 4000 + s))), 10, 1000, s,
                   calls=100, draw_sets=100, block_source='given by the call', **syn) for s in range(100)]
    a = dict(R[0], seed='0..99', fewest_finite_days=min(x['fewest_finite_days'] for x in R), affected_members=[m for x in R for m in x['affected_members']],
             **{k: sum(x[k] for x in R) for k in ('members_that_miss_a_day', 'draws_with_a_nan_member_mean')})
    D = fam(np.random.default_rng(lib.SEED0 + 4100)); D[:, 0] += .25
    return out + [a, count_row('A4 planted family', 'synthetic', 'test_lib.py', SYNTHETIC[2], range(20), np.isfinite(D), 10, 1000, 1, calls=1, draw_sets=1, block_source='given by the call', **syn)]

def not_replayed():
    """the runs without a stored input: what the stored record says about their size (counts), and why they are not replayed"""
    p2 = stored('B4/B4.json', ('R45', 'p2')); vc = sum(m.startswith('vc:') for m in p2['members'])
    out = [dict(run='B4.5-2', family='F-CORECLAIM', script='b4_core.py', record='out/B4/B4.json:R45/p2', calls=1, status='inputs not stored', members=len(p2['members']), days=int(p2['n']), draws=5000,
                members_without_a_stored_series=vc, members_that_miss_a_day=0,
                why=(f"{vc} of the {len(p2['members'])} daily series (the vc: cores) were never saved. b4_core.run_b45 keeps only the days on which every member has a return (pd.concat(...).dropna()), "
                     'so no member misses a day and no draw can have a NaN mean, whatever the block'))]
    arms = stored('D6/D6.json', ('log', 'd64_arms')); fams = []
    for f in ('F-RISK', 'F-SLEEVE', 'F-SHORT', 'F-MULTI'):
        for w in (0, 1):
            n = [int(k) for a in arms if a['family'] == f for (ww, k, _) in a['wins'] if ww == w]
            if n: fams.append(dict(family=f, window=('S1', 'S2')[w], members=len(n), days=max(n), fewest_finite_days=min(n)))
    out.append(dict(run='D6.4 (100 synthetic program worlds)', family='synthetic', script='b_D6.py', record='out/D6/D6.json:log/d64_arms', calls=100 * len(fams), status='inputs not stored', draws=5000, families=fams,
                    why=('fast_spa, the copy of spa with the same defect, ran on 50 null and 50 planted worlds that were made in memory and not saved; making them again is a rebuild of D6.4, which this audit '
                         'does not do. The members and days are those of the stored list of arms')))
    out.append(dict(run='B8.2-guard', family='F-SLEEVE', script='b8_addons.py', record='out/B8/B8.json:verdicts/B8.2-guard', calls=0, status='no SPA run',
                    stored_status=str(stored('B8/B8.json', ('verdicts', 'B8.2-guard', 'status'))), why='the guard never ran (gated), so spa_fixed was never called'))
    return out

def stored_spa_results():
    """file:path of every SPA result in research_V0.11/out/**/*.json (a dict or number under 'spa', a number under 'spa_p', a stored
    difference of SPA p-values), so that a stored run cannot be missed; paths only"""
    found = set()
    def walk(x, f, p):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == 'spa' or (k in ('spa_p', 'max_abs_spa_p', 'spa_abs_diff') and isinstance(v, (int, float))): found.add(f"{f}:{'/'.join(p)}")
                walk(v, f, p + (str(k),))
        elif isinstance(x, list):
            for i, v in enumerate(x): walk(v, f, p + (str(i),))
    for p in sorted(glob.glob(os.path.join(V011, 'out', '**', '*.json'), recursive=True)):
        rel = os.path.relpath(p, os.path.join(V011, 'out')).replace(os.sep, '/')
        with open(p, encoding='utf-8') as f: walk(json.load(f), 'out/' + rel, ())
    return found

def unexplained(records):
    """the stored SPA results that belong to none of the given records (must be empty)"""
    have = set(records)
    have |= {h + '/reproduction' for h in have if h.startswith('out/B6/B6_fix1.json:stepm/')}       # the same call's p, stored a second time beside its block
    return sorted(stored_spa_results() - have)

def not_counts(x, key=''):
    """the keys of numbers that are not counts: every number of the record is an integer, except the blocks and the run time"""
    if isinstance(x, dict): return [h for k, v in x.items() for h in not_counts(v, k)]
    if isinstance(x, (list, tuple)): return [h for v in x for h in not_counts(v, key)]
    return [key] if isinstance(x, float) and key not in ('block', 'secs') else []


# ------------------------------------------------------------------ main
def code_files(): return [os.path.join(HERE, f) for f in ('l2_audit_spa.py', 'lib.py', 'lib_stats.py')] + [os.path.join(V011, 'lib_stats.py')]

def write(path, rec):
    data = (json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8'); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + '.tmp', 'wb') as f: f.write(data)
    os.replace(path + '.tmp', path); return hashlib.sha256(data).hexdigest()

def inputs_only():
    """--inputs: every run's days against its stored record; no draw, no registration"""
    code_check(); bad = 0; out = []
    for r in runs():
        names, fin, span, q, c = day_sets(r); nf = fin.sum(0); bad += not c['ok']; out.append(dict(run=r['run'], members=len(names), days=len(fin), window=span, fewest_finite_days=int(nf.min()), days_check=c))
        print(f"[audit inputs] {'PASS' if c['ok'] else 'FAIL'} {r['run']}: {len(names)} members, {len(fin):,} days {span[0]}..{span[1]}, fewest days of a member {int(nf.min()):,}; members whose days are the stored ones "
              f"{c['members_with_the_stored_days']}, days as stored {c['days_as_stored']}, first and last day as stored {c['span_as_stored']}, missing days inside a member's span {c['gaps']}", flush=True)
    write(os.path.join(lib.CACHE, 'dev', 'audit_spa', 'inputs.json'), dict(runs=out, lines_after_2025_12_08_dropped=dict(DROPPED)))
    print(f"[audit inputs] {len(out)} runs, {bad} whose files do not give the stored days; lines after {LAST} dropped unread: {sum(DROPPED.values()):,} in {len(DROPPED)} files", flush=True)
    return 1 if bad else 0

def register_run():
    """the registration, before anything is replayed; a run that was cut short keeps its registration as long as the code is the same"""
    mark = os.path.join(CKPT, 'registered.json'); code = {os.path.relpath(p, lib.ROOT): lib.sha256_file(p) for p in code_files()}
    if os.path.exists(mark):
        with open(mark, encoding='utf-8') as f: m = json.load(f)
        if m['code'] == code and lib.register().known(m['key']): return m['key'], code
    cfg = dict(item='D-V12-L2-7', runs=[r['run'] for r in runs()], seeds=sorted({r['seed'] for r in runs()}), draws=5000, counts_only=True)
    key = lib.begin_run('deterministic', NAME, cfg, ('2014-01-01', LAST), code_files(), prereg=lib.prereg_id('L2.1'), kind='test').key
    write(mark, dict(key=key, code=code)); return key, code

def show(x):
    print(f"[audit] {x['run']}: {x['members']} members, {x['days']:,} days, block {x['block']:.2f}, {x['draws']:,} draws" + (f" x {x['draw_sets']} calls" if x['draw_sets'] > 1 else '')
          + f"; members that miss a day {x['members_that_miss_a_day']}, fewest days of a member {x['fewest_finite_days']:,}; draws with a NaN member mean {x['draws_with_a_nan_member_mean']}"
          + ''.join(f"; {m['member']} ({m['finite_days']} days) {m['draws_with_a_nan_mean']}" for m in x['affected_members']), flush=True)

def main(argv=()):
    if list(argv) == ['--inputs']: return inputs_only()
    if argv: raise SystemExit('usage: l2_audit_spa.py [--inputs]')
    if os.path.exists(OUT_JSON): raise SystemExit('out/L2_audit_spa.json exists: the audit already ran (it runs once)')
    t0 = time.time(); prereg = lib.check_prereg(); lib.check_env(); lib.check_snapshot(); lib.check_register(); chk = code_check()
    key, code = register_run(); print(f'[audit] registered as {key[:16]} (family deterministic) before the replay; PREREG {prereg[:16]} matches its pinned hash (committed= the pinned check, no git)', flush=True)
    rows = []
    for r in runs(): rows.append(replay_stored(r)); show(rows[-1])
    for x in replay_synthetic(): rows.append(x); show(x)
    rest = not_replayed(); left = unexplained([x['record'] for x in rows + rest])
    if left: raise RuntimeError(f'stored SPA results that no run of the tables explains: {left}')
    hit = [x['run'] for x in rows if x['draws_with_a_nan_member_mean']]; real = [x for x in rows if x['input'] == 'stored daily files']
    S = dict(runs_on_stored_input=len(real), synthetic_checks_replayed=len(rows) - len(real), calls_replayed=sum(x['calls'] for x in rows), draws_replayed=sum(x['draws'] * x['draw_sets'] for x in rows),
             runs_with_a_count_above_zero=len(hit), which=hit, inputs_not_stored=[x['run'] for x in rest if x['status'] == 'inputs not stored'], never_ran=[x['run'] for x in rest if x['status'] == 'no SPA run'],
             stored_spa_results_found=len(stored_spa_results()), stored_spa_results_without_a_run=len(left))
    rec = dict(item="D-V12-L2-7: count-only audit of V0.11's stored SPA runs", key=key, prereg_sha256=prereg, code_sha256=code, code_check=chk, runs=rows, not_replayed=rest, summary=S,
               s3=dict(last_day_read=LAST, lines_after_it_dropped_unread=dict(DROPPED), vault_open=lib.s3_batch() is not None), utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), secs=round(time.time() - t0, 1),
               note=('Counts only. draws_with_a_nan_member_mean: the bootstrap draws in which at least one member (live or constant) has no drawn day; V0.11 counted such a draw as T* < T. No value of a V0.11 '
                     'series was parsed; no p-value, t, mean or return of a V0.11 arm is computed, printed or stored; no V0.11 verdict changes (PREREG-2, header).'))
    if not_counts(rec): raise RuntimeError(f'the record holds numbers that are not counts: {not_counts(rec)}')
    h = write(OUT_JSON, rec)
    with open(OUT_JSON[:-5] + '.sha256', 'w', encoding='utf-8') as f: f.write(f'{h}  out/L2_audit_spa.json\n')
    lib.register().update(key, 'ran', n=S['calls_replayed'], note=(f"{len(real)} runs on stored input and {len(rows) - len(real)} synthetic checks replayed; runs with a draw in which a member has a NaN mean: "
                                                                 f"{len(hit)}; inputs not stored: {len(S['inputs_not_stored'])}; no S3 row read; out/L2_audit_spa.json sha256 {h[:16]}"))
    lib.check_register()
    print(f"[audit] {len(real)} runs on stored input and {len(rows) - len(real)} synthetic checks replayed ({S['draws_replayed']:,} draws); runs with a count above zero: {len(hit)} {hit}", flush=True)
    for x in rest: print(f"[audit] {x['run']}: {x['status']} ({x['calls']} calls). {x['why']}", flush=True)
    print(f"[audit] wrote out/L2_audit_spa.json ({h[:16]}...) and out/L2_audit_spa.sha256 in {rec['secs']} s; lines after {LAST} dropped unread: {sum(DROPPED.values()):,}", flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
