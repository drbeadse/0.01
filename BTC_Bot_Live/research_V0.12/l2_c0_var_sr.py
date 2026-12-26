"""research_V0.12 batch L2, calibration component C0 (PREREG-2 2.8 and 2.9): var_sr of the two families that hold seen arms, the bar N of
every arm group, and t_DSR of the seen arms. It feeds L2.C and L2.P.

What 2.8 asks for. A seen arm's pooled t must reach max(3.8, t_DSR); t_DSR is the t at which app/trials.py's dsr() gives 0.95, with n =
the arm's pooled screen-span days (S1i and S2, 2,899), N = the family's bar N, and
    var_sr = max(1/n, the variance, across the family's arms that have a daily test series, of their per-day Sharpe ratios):
             each series' mean / SD, or t_i / sqrt(n_i) where the register holds the arm's t and its n; never annualized.

How it is read here. Every reading was fixed before any value was looked at (D-V12-L2-17); the other readings are printed beside, and
none of them moves the bar (G8):
  * one value per arm, from the arm's last registration that was not archived. A record that a fix round replaced counts in N, as every
    key does, and gives no second value;
  * t_i / sqrt(n_i) where the register holds the arm's t and n. The register's `sr` is taken as a t only when it equals, to the register's
    4 decimals and with the same n, the t that V0.11 stored under the path its own register writer read (STAT);
  * where the register holds no t, the mean / SD of the stored daily test series (B3.4-cooldown only: its stop never fired, its series
    equals its benchmark's, and a constant series has Sharpe 0, L2-11);
  * per DAY: B7.5-1h and B7.5-4h hold n in candles (24 and 6 a day), so their n_i is the number of days, n / 24 and n / 6. With the
    literal n the ratio would be a Sharpe ratio per candle;
  * the variance has ddof 1 (V0.11's lib_stats.var_sr_floor, unchanged in V0.12); HV1 and CMR share F-SLEEVE's var_sr, only N differs;
  * t_DSR is computed at skew 0 and kurtosis 3, as every planning value of 2.8 and 2.9 (the bar is fixed before any outcome exists);
  * a line that gives no value (a composition choice, a launch that stopped, an arm that never ran, a BACKFILL line, an earlier trial, a
    planned key) counts in N and not in the variance, and the numbers of such lines are printed.
N is rebuilt from its parts: the keys of V0.11's register (the byte copy), the BACKFILL lines mapped by P 2.9, 2.9's earlier trials
(lib.earlier_trials, K13) and every key that 2.9 plans, listed one by one in PLANNED. Keys that V0.12 registered in a family are printed
and never move the bar.

Inputs (section 3, L2's real-data input 4): the V0.11 register's stored t, n and daily series. No market data, no S3 row (a line of a
stored file dated 2025-12-09 or later is dropped on its date, before anything else in it is read), no network, no git, no random draw and
so no seed. No single arm's t or Sharpe ratio is printed or written: counts, booleans, the family variance and the bars only.

Run (from research_V0.12):
  python3 -I l2_c0_var_sr.py --smoke     the whole path on a synthetic register with a known answer, then the real register BLIND: the
                                         classification and the checks are the real ones, every value is replaced by a normal quantile, so no
                                         var_sr of V0.11's values is computed. Writes to cache/dev/C0/ only, registers nothing
  python3 -I l2_c0_var_sr.py --final     the single run: registers, computes, writes out/var_sr.csv, out/var_sr.json, out/var_sr.sha256.
                                         It refuses to run again."""
import sys; sys.dont_write_bytecode = True
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
import csv, hashlib, json, math, re, shutil, time
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import lib, lib_stats as LS
import l2_inventory as INV

V011_OUT = os.path.join(lib.ROOT, 'research_V0.11', 'out')
OUT = lib.OUT                                                # the final run's files (the tests point it at a throw-away folder)
DEV = os.path.join(lib.CACHE, 'dev', 'C0')
MARK = os.path.join(lib.CACHE, 'c0', 'registered.json')      # the registration of a final run that was cut short (nothing else is kept)
NAME = 'L2 C0: var_sr of F-SLEEVE and F-DIST, the bar N of every arm group, t_DSR of the seen arms (PREREG-2 2.8, 2.9)'
FILES = ('var_sr.csv', 'var_sr.json', 'var_sr.sha256')
LAST = '2025-12-08'                                          # the last day that is read (S3 starts the day after; D-V12-L2-1)
S2_FIRST = '2022-01-01'
FAMILIES = ('F-SLEEVE', 'F-DIST')                            # the families that hold a seen arm
SEEN = ('HV1', 'CMR', 'TFB')
DSR_BAR, T_BAR = .95, 3.8

# ------------------------------------------------------------------ what each arm's register value is, by V0.11's own register writers
def _stat():
    """{arm: [record, ...]} in the order of the arm's registrations. A record: file (under research_V0.11/out), t (path of the stored t),
    n (path of its n), per_day (observations a day). The paths are those of b3_sleeves.arm_sr_n, b4_core.arm_sr_n and
    b7_forecasts.arm_stat, the functions that gave the register its sr and n; fix rounds wrote their own files. A path that names S1 or
    S3 is refused (stored)."""
    S = {}; c = lambda f, *p: dict(file=f, t=p + ('dcvar', 't'), n=p + ('n',), per_day=1)
    for a in ('B3.1-G1-M0', 'B3.1-G2-M0', 'B3.1-G1-Mstar', 'B3.1-G2-Mstar'): S[a] = [c('B3/B3.json', 'R31', 'arms', a, '85|cex0', 'S2')]
    S['B3.1-rangebid-report'] = [c('B3/B3.json', 'R31', 'rangebid', '85|cex0', 'S2')]
    for a in ('B3.3-crashbuy-A', 'B3.3-crashbuy-B', 'B3.3-ladder-A', 'B3.3-ladder-B'): S[a] = [c(f, 'R33', 'arms', a, '85|f0', 'S2') for f in ('B3/B3.json', 'B3/B3_fix1.json')]
    for a in ('B3.4-delayed_stop', 'B3.4-cooldown', 'B3.4-dd_stop'):       # the arm's cell with the smallest t over sleeves and fees
        S[a] = [dict(file='B3/B3.json', cells=('R34', 'venues', 'bitstamp', 'cells'), arm=a[5:], per_day=1)]
    for a, k in (('B4.2-b', 'b_vs_none'), ('B4.2-e', 'e_vs_none'), ('B4.2-off', 'off_vs_b')): S[a] = [c(f, 'R42', 'cells', '85|f0', 'S2', 'cmp', k) for f in ('B4/B4.json', 'B4/B4_fix1.json')]
    b = lambda t, n, per_day=1: [dict(file='B7/B7.json', t=t, n=n, per_day=per_day)]
    for a in ('t', 'evt', 'evt_hmm', 'cqr', 'qgbm'):
        p = ('B7.2', 'eval', '7' if a == 'cqr' else '1', 'S2'); S['B7.2-' + a] = b(p + ('cells', 'L0.01', a, 'dm_vs_gauss', 'stat'), p + ('n',))
    for s in ('mag_1d', 'mag_7d', 'mag_1d_cal'):
        for m in ('isotonic', 'platt'): p = ('B7.3', s, 'windows', 'S2'); S[f'B7.3-{s}-{m}'] = b(p + (m, 'dm_stat'), p + ('n',))
    for a in ('b', 'c', 'd', 'e', 'f', 'g', 'h', 'ii', 'iii', 'iv', 'v'): p = ('B7.4', 'h', '1', 'windows', 'S2'); S['B7.4-' + a] = b(p + ('arms', a, 'dm_stat'), p + ('n',))
    for a, k in (('1h', 24), ('4h', 6), ('1d', 1)): S['B7.5-' + a] = b(('B7.5_fix2', a, 'sr_s2', 'stat'), ('B7.5', a, 'windows', 'S2', 'n'), k)
    p = ('B7.5', 'daily-hl', 'windows', 'S2'); S['B7.5-daily-hl'] = b(p + ('aci', 'dm_vs_kHAR', 'stat'), p + ('n',))
    p = ('B7.6', 'h', '1440', 'windows', 'S2'); S['B7.6-allhz'] = b(p + ('allhz_vs_refl', 'dm_stat'), p + ('n_origins',)); S['B7.6-logistic'] = b(p + ('logit_vs_allhz', 'dm_stat'), p + ('n_origins',))
    return S
STAT = _stat()
# arms whose register line holds no t but whose daily test series is stored: file, [(arm's column, benchmark's column)] per cell of S2
SERIES = {'B3.4-cooldown': ('B3/b34_sleeve_daily.csv', [(f'bitstamp|S2|{f}|crashbuy|cooldown', f'bitstamp|S2|{f}|crashbuy|nostop') for f in ('f0', 'f25')])}
# V0.11's stored per-day Sharpe ratio (mean / SD) of the arm's daily test series, where it stored one; used for the beside reading only
STORED_SR = {**{a: ('B3/B3_fix1.json', ('FS', 'arms', a, 'dsr', '85|cex0', 'sr')) for a in STAT if re.match(r'B3\.1-G', a)}, **{a: ('B3/B3_fix1.json', ('FS', 'arms', a, 'dsr', '85|f0', 'sr')) for a in STAT if a.startswith('B3.3')},
             **{a: ('B4/B4_fix1.json', ('FS', 'arms', a, 'dsr', f'{a}|85|f0', 'sr')) for a in ('B4.2-e', 'B4.2-off')}, **{a: ('B7/B7.json', ('family', 'dsr', 'F-DIST:' + a[5:], 'sr')) for a in STAT if a.startswith('B7.4')}}
# what the blind smoke run found: the final run stops before any value is used when the classification differs
EXPECT = {'F-SLEEVE': dict(keys=36, value_t=14, value_series=1, superseded_t=7, no_value=14, sr_not_a_t=0, arms=15), 'F-DIST': dict(keys=63, value_t=28, value_series=0, superseded_t=4, no_value=31, sr_not_a_t=0, arms=28)}

# ------------------------------------------------------------------ 2.9's planned keys, one by one
_FILL = ('fill rule 1', 'fill rule 2', 'fill rule 3', 'fill rule 4')
PLANNED = {
    'F-SLEEVE': {
        'HV1': ['primary'] + [f'specification curve: {f}, start {y}' for y in (2018, 2020) for f in _FILL if (f, y) != ('fill rule 1', 2018)] + ['time-weighted exposure reading', 'bar-level twin reading', "'gated' sleeve reading",
                'fixed (1, 2, 1) walk reading', 'frozen same-bar fill reading', '85 USD readout', '250 USD readout', '0.25% fee readout', 'sleeve against hold (descriptive)', 'account against V7ns (descriptive)'],
        'HV2': [f'{a}: {x}' for a in ('buy', 'soft') for x in ('primary', 'raw excess', 'expanding-record gate', 'bar-level matched reading', 'other fill rule 1', 'other fill rule 2', 'other fill rule 3', '85 USD readout', '250 USD readout')]
               + [f'{a}: {x}' for a in ('buy', 'soft') for x in ('P&L of the closed-gate episodes', 'skipped buys valued at 1d', 'skipped buys valued at 1w', 'skipped buys valued at 1M', 'skipped buys valued at lot close')] + ["the reconstructed gate's flags (shared)"],
        'MV1': ['primary', '0.25% fee readout', 'other fill rule 1', 'other fill rule 2', 'other fill rule 3'],
        'CMR': [f'arm {i}{x}' for x in ('', ', τ+1 entry reading', ', shuffled-minute readout') for i in (1, 2, 3, 4)],
        'HVG': ['buy', 'soft'], 'HV1-F': ['forward record'], 'CML-F': ['forward record (conditional)'], 'MV1-F': ['forward record (conditional)'], 'HV1-M': ['money-pool record']},
    'F-DIST': {'CMQ': ['arm 1', 'arm 2', '1d under T12 readout', '1w under T12 readout'], 'TFB': ['arm 1', 'arm 2', 'S1e readout, arm 1', 'S1e readout, arm 2'], 'CMQ-F': ['conditional source record'], 'TFB-F': ['conditional source record']},
    'F-VOL': {'TFR': ['arm 1', 'arm 2', 'arm 3', 'arm 4', 'arm 5', 'max-t readout', 'offset-0 reading'], 'TFR-F': ['conditional source record']},
    'F-EXEC': {'TWF': ['forward record of pool slot 1'], 'DX-EX': [f'DX-EX entry {i}' for i in (1, 2, 3, 4, 5)]}}


# ------------------------------------------------------------------ t_DSR
def dsr_exact(sr, n, N, var_sr):
    """app/trials.py's dsr() at skew 0 and kurtosis 3 without its rounding to 4 decimals (check_dsr compares the two)"""
    sr0 = lib.snap('trials').Trials.expected_max_sr(max(int(N), 1), var_sr)
    return NormalDist().cdf((sr - sr0) * math.sqrt(n - 1) / math.sqrt(1. + .5 * sr * sr))

def t_dsr(N, n, var_sr, bar=DSR_BAR):
    """the t = sr sqrt(n) at which the deflated Sharpe ratio reaches `bar`, by bisection. var_sr is per observation and never the default
    (2.8); a value below the floor 1/n is refused, because 2.8 floors it there"""
    if not (np.isfinite(var_sr) and var_sr >= (1. - 1e-12) / n): raise ValueError(f'var_sr {var_sr!r} is not a finite number of at least 1/n (2.8)')
    f = lambda t: dsr_exact(t / math.sqrt(n), n, N, var_sr); lo, hi = 0., 60.
    while f(hi) < bar:
        lo, hi = hi, hi * 2.
        if hi > 1e9: raise ValueError(f'no t reaches a deflated Sharpe ratio of {bar} at N {N}, n {n}')
    for _ in range(200):
        m = (lo + hi) / 2.
        if f(m) >= bar: hi = m
        else: lo = m
    return hi

def check_dsr(t, N, n, var_sr):
    """the snapshot's own dsr() crosses 0.95 at t: below it just under t, at it just above (its result has 4 decimals, about 0.0005 in t)"""
    f = lambda x: lib.snap('trials').Trials.dsr(x / math.sqrt(n), n, N, skew=0., kurt=3., var_sr=var_sr); return bool(f(t - .002) < DSR_BAR <= f(t + .002))

def span_days():
    """the days of the pooled screen span S1i and S2 (2.1, 2.3)"""
    a, b, c, d = (x.date() for w in (lib.S1I, lib.S2) for x in w)
    if (c - b).days != 1 or str(d) != LAST or str(c) != S2_FIRST: raise RuntimeError('S1i and S2 are not one span that ends on 2025-12-08')
    return (d - a).days + 1


# ------------------------------------------------------------------ the stored V0.11 records
_JSON = {}
DROPPED = {}                 # stored daily file -> lines dated after LAST that were dropped unread

def stored(rel, path):
    """one stored number of research_V0.11/out, by its path; None where V0.11 stored none. Only S2 values are looked up: a path that names
    another window is refused"""
    if any(str(k).split('|')[0] in ('S1', 'S1e', 'S1i', 'S3') for k in path): raise ValueError(f'{rel}: the path {path} leaves S2')
    f = os.path.join(V011_OUT, rel)
    if f not in _JSON:
        with open(f, encoding='utf-8') as h: _JSON[f] = json.load(h)
    x = _JSON[f]
    for k in path:
        if not isinstance(x, dict) or k not in x: return None
        x = x[k]
    return x

def stored_t(rec):
    """(t, n) that V0.11 stored for a record of STAT; (None, n) where the t is null"""
    if 'cells' not in rec: return stored(rec['file'], rec['t']), stored(rec['file'], rec['n'])
    C = stored(rec['file'], rec['cells']) or {}; ks = [k for k in C if k.split('|')[0] == 'S2' and k.split('|')[3] == rec['arm']]
    ts = [(C[k]['dcvar']['t'], C[k]['n'], k) for k in ks]; full = [x for x in ts if x[0] is not None and math.isfinite(x[0])]
    if ts and len(full) == len(ts): return min(full)[:2]
    return None, (ts[0][1] if ts else None)

def daily(rel, cols):
    """{column: {day: value}} of a stored daily file, S2 days only. A line is judged by its date first: a line dated after LAST is dropped
    before its cells are split, one before S2 is skipped the same way"""
    with open(os.path.join(V011_OUT, rel), encoding='utf-8', newline='') as h: L = h.read().splitlines()
    head = next(csv.reader(L[:1])); ix = {c: head.index(c) for c in cols}; out = {c: {} for c in cols}; prev = ''; drop = 0
    for x in L[1:]:
        day = x[:10]
        if not re.fullmatch(r'\d{4}-\d\d-\d\d', day) or day <= prev: raise RuntimeError(f'{rel}: a line without a date, or days out of order')
        prev = day
        if day > LAST: drop += 1; continue
        if day < S2_FIRST: continue
        v = next(csv.reader([x]))
        if len(v) != len(head): raise RuntimeError(f'{rel} {day}: {len(v)} cells, {len(head)} columns')
        for c, i in ix.items():
            if v[i] != '': out[c][day] = float(v[i])
    DROPPED[rel] = drop; return out

def series_sr(rel, pairs):
    """(the smallest per-day Sharpe ratio of the cells' daily test series, days, constant): the series is V0.11's d_t = min(r_b, 0)^2 -
    min(r_a, 0)^2 (b3_sleeves.dser) on the days both have, its Sharpe ratio lib_stats.sr_moments' (a constant series: 0, L2-11), and the
    smallest cell stands for the arm, as in the register's rule for B3.4"""
    D = daily(rel, [c for p in pairs for c in p]); out = []
    for a, b in pairs:
        days = sorted(set(D[a]) & set(D[b])); ra, rb = (np.array([D[c][d] for d in days]) for c in (a, b)); d = np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2
        out.append((_sharpe(d), len(days), bool(len(d) and np.ptp(d) == 0.)))
    s = min(out); return s[0], s[1], all(x[2] for x in out)

def _sharpe(d):
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); return float(LS.sr_moments(d)['sr'])       # skew and kurtosis of a constant series warn; they are not used


# ------------------------------------------------------------------ the register lines of a family
def fold(rows, family):
    """the family's keys in the order of their registration: [dict(key, name, kind, statuses, sr, n, archived)], sr and n from the key's last
    line that holds them"""
    K = {}
    for r in rows:
        if r.get('family') != family or r.get('status') == 'proposed': continue
        k = K.setdefault(r['key'], dict(key=r['key'], name=str(r['name']), kind=r['kind'], statuses=[], sr=None, n=None)); k['statuses'].append(r['status'])
        for f in ('sr', 'n'):
            if r.get(f) is not None: k[f] = r[f]
    for k in K.values(): k['archived'] = 'archived' in k['statuses']
    return list(K.values())

def arm_of(name):
    """the arm of a register name: its first word, without a fix round's suffix; None for M*'s composition choices"""
    return None if name.startswith('M* composition choice') else re.sub(r'-fix\d+$', '', name.split(' ')[0])

def classify(rows, family):
    """every key of the family with its class, and the private values _t (the register's t) and _days (its n in days):
      value_t       the arm's last registration that was not archived; its sr is identified as a t: it gives the arm's value
      value_series  the same, without a t; the arm's daily test series is stored and gives the value
      superseded_t  an earlier registration of an arm that a later one replaced; it holds a t (counts in N only)
      sr_not_a_t    it holds an sr that is not the t V0.11 stored for it (counts in N only; 2.8 asks for their number)
      no_value      no t and no stored series: a composition choice, a stopped launch, an arm that never ran (counts in N only)"""
    K = fold(rows, family); last = {}
    for k in K:
        k['arm'] = arm_of(k['name'])
        if k['arm'] in STAT and not k['archived'] and k['n'] is not None: last[k['arm']] = k['key']      # the last one in the order of registration
    for k in K:
        a = k['arm']; final = last.get(a) == k['key']; k.update(cls='no_value', final=final, checked=False, _t=None, _days=None, _sr=None)
        if a not in STAT or k['n'] is None: continue
        recs = STAT[a]; per = recs[0]['per_day']; k['_days'] = k['n'] / per
        if k['sr'] is None:
            if final and a in SERIES:
                s, n, const = series_sr(*SERIES[a])
                if n == k['n'] and math.isfinite(s): k.update(cls='value_series', _sr=s, constant=const)
            continue
        k['_t'] = float(k['sr']); same = False
        for r in recs:
            t, n = stored_t(r)
            if t is not None and math.isfinite(t) and round(float(t), 4) == k['_t'] and n == k['n']: same = True; k['file'] = r['file']
        k['checked'] = same
        if final: k['cls'] = 'value_t' if same and k['file'] == recs[-1]['file'] else 'sr_not_a_t'
        else: k['cls'] = 'superseded_t' if same or k['archived'] else 'sr_not_a_t'      # an archived run's own file was replaced by the fix round's, so its t is not checked (and gives no value)
    return K

def counts(K):
    n = {c: sum(k['cls'] == c for k in K) for c in ('value_t', 'value_series', 'superseded_t', 'no_value', 'sr_not_a_t')}
    return dict(keys=len(K), **n, arms=n['value_t'] + n['value_series'])

def blind(KS):
    """the smoke run's values: every _t and _sr replaced by a normal quantile of its place in the family (sd about 1 in t), so the path to
    the bar runs and says nothing about V0.11's values"""
    for K in KS.values():
        H = [k for k in K if k['_t'] is not None or k['_sr'] is not None]
        for i, k in enumerate(H):
            z = NormalDist().inv_cdf((i + 1) / (len(H) + 1))
            if k['_t'] is not None: k['_t'] = z
            else: k['_sr'] = z / math.sqrt(k['_days'])
    return KS

READINGS = {'binding': 'one value per arm, t / sqrt(n in days), else the stored daily series (2.8, D-V12-L2-17)',
            'every_key': 'as binding, plus every earlier registration of an arm that holds a t',
            'register_n': "as binding, with the register's own n for B7.5-1h and B7.5-4h (candles, so a ratio per candle)",
            'stored_series': "one value per arm: V0.11's stored mean / SD of the daily test series where it stored one, else as binding"}

def values(K, reading='binding', is_blind=False):
    """the per-day Sharpe ratios that enter the variance under a reading"""
    out = []
    for k in K:
        if k['cls'] not in ('value_t', 'value_series') and not (reading == 'every_key' and k['cls'] == 'superseded_t'): continue
        x = k['_sr'] if k['cls'] == 'value_series' else k['_t'] / math.sqrt(k['n'] if reading == 'register_n' else k['_days'])
        if reading == 'stored_series' and k['arm'] in STORED_SR and not is_blind:
            s = stored(*STORED_SR[k['arm']])
            if s is None or not math.isfinite(s): raise RuntimeError(f"{k['arm']}: no stored per-day Sharpe ratio where STORED_SR names one")
            x = float(s)
        if not math.isfinite(x): raise RuntimeError(f"{k['arm']}: its value is not a finite number")
        out.append(x)
    return out


# ------------------------------------------------------------------ the bar N
def bar_n(rows, later=()):
    """the arm groups of 2.9's Family N table with the parts of their bar N; `later`: the rows V0.12 wrote (their keys are counted beside).
    RuntimeError when the planned keys listed here do not add up to 2.9's bold totals"""
    P = INV.planning(); TR = lib.snap('trials'); E = lib.earlier_trials(); T = TR.Trials(lib.OUT); T.path = lib.REGISTER; T._rows = list(rows); out = []
    text = {}
    for x in open(lib.PREREG_FILE, encoding='utf-8').read().splitlines():
        m = re.match(r'\| (F-[A-Z]+) \| \d+ \| (.*?) \| ', x)
        if m and m.group(1) in PLANNED: text.setdefault(m.group(1), m.group(2))
    for f, G in PLANNED.items():
        n = sum(len(v) for v in G.values())
        if n != P['keys'][f]['planned_keys'] or any(len(set(v)) != len(v) for v in G.values()): raise RuntimeError(f"{f}: {n} planned keys listed, {P['keys'][f]['planned_keys']} in 2.9")
    for a, n in re.findall(r'(HV1|HV2|MV1|CMR|HVG|HV1-F|CML-F|MV1-F|HV1-M) (\d+)(?=\*\*|[;:])', text['F-SLEEVE']):
        if len(PLANNED['F-SLEEVE'][a]) != int(n): raise RuntimeError(f"{a}: {len(PLANNED['F-SLEEVE'][a])} planned keys listed, {n} in 2.9")
    for arms, (fam, lists, want) in INV.ARMS.items():
        reg = T.count(fam); bf = sum(int(b.get('n') or 1) for b in TR.BACKFILL if any(b['family'] == g and b['name'].startswith(s) for g, s in INV.BACKFILL_MAP[fam])); plan = sum(len(v) for v in PLANNED[fam].values()); e = {g: E[g] for g in lists}
        base = dict(family=fam, N=reg + bf + plan + sum(e.values()), register_keys=reg, backfill=bf, planned_keys=plan, earlier_trials=sum(e.values()), earlier_lists=e, planning_n=want,
                    keys_v012_registered=len({r['key'] for r in later if r.get('family') == fam}))
        names = arms.split(', ')
        for g in ([[x] for x in names if x in SEEN] + [[x for x in names if x not in SEEN]]):
            if g: out.append(dict(arms=', '.join(g), seen=g[0] in SEEN, **base))
    if sorted(x['arms'] for x in out if x['seen']) != sorted(SEEN): raise RuntimeError('an arm that 2.8 calls seen has no bar N')
    return out


# ------------------------------------------------------------------ the record
def build(rows, later=(), is_blind=False, expect=None):
    """(record, csv rows): no single arm's value in either"""
    n = span_days(); KS = {f: classify(rows, f) for f in FAMILIES}; C = {f: counts(K) for f, K in KS.items()}
    if expect is not None and C != expect: raise RuntimeError(f'the classification is not the one the smoke run found, nothing was computed from it: {C}')
    same_arms = {f: sorted(k['arm'] for k in K if k['final']) for f, K in KS.items()}; fam_arms = {'F-SLEEVE': sorted(a for a in STAT if not a.startswith('B7')), 'F-DIST': sorted(a for a in STAT if a.startswith('B7'))}
    checks = dict(every_arm_once={f: same_arms[f] == fam_arms[f] for f in KS}, sr_is_the_stored_t={f: all(k['checked'] for k in K if k['cls'] == 'value_t') for f, K in KS.items()},
                  superseded_t_checked={f: sum(k['checked'] for k in K if k['cls'] == 'superseded_t') for f, K in KS.items()}, series_constant={k['arm']: k['constant'] for K in KS.values() for k in K if k['cls'] == 'value_series'},
                  days_whole=all(k['_days'] == int(k['_days']) for K in KS.values() for k in K if k['_days'] is not None))
    if is_blind: blind(KS)
    NB = bar_n(rows, later); var = {}
    for f, K in KS.items():
        var[f] = {}
        for r in READINGS:
            v = values(K, r, is_blind); m = float(np.var(np.asarray(v, float), ddof=1)) if len(v) > 1 else 0.; vs = LS.var_sr_floor(v, n)
            var[f][r] = dict(values=len(v), measured=m, var_sr=vs, floor_binds=bool(m <= 1. / n), sd_over_floor=math.sqrt(vs * n))
    out = []
    for g in NB:
        row = {k: g[k] for k in ('arms', 'family', 'seen', 'N', 'register_keys', 'backfill', 'planned_keys', 'earlier_trials', 'planning_n', 'keys_v012_registered')}
        if g['seen']:
            b = var[g['family']]['binding']; t = t_dsr(g['N'], n, b['var_sr']); t0 = t_dsr(g['N'], n, 1. / n)
            if not (check_dsr(t, g['N'], n, b['var_sr']) and check_dsr(t0, g['N'], n, 1. / n)): raise RuntimeError(f"{g['arms']}: the snapshot's dsr() does not cross {DSR_BAR} at t_DSR")
            row.update(n_days=n, var_sr=b['var_sr'], floor_1_over_n=1. / n, var_measured=b['measured'], floor_binds=b['floor_binds'], sd_over_floor=b['sd_over_floor'], arms_in_variance=b['values'], keys_in_n_only=C[g['family']]['keys'] - b['values'],
                       lines_sr_not_a_t=C[g['family']]['sr_not_a_t'], t_dsr=t, t_dsr_at_floor=t0, bar=max(T_BAR, t), bar_at_floor=max(T_BAR, t0))
            g['t_dsr_by_reading'] = {r: dict(var_sr=x['var_sr'], t_dsr=t_dsr(g['N'], n, x['var_sr'])) for r, x in var[g['family']].items()}
        out.append(row)
    lines = [dict(family=f, key=k['key'][:16] + (k['key'][64:] if len(k['key']) > 64 else ''), arm=k['arm'], cls=k['cls'], archived=k['archived'], sr_checked=k['checked']) for f, K in KS.items() for k in K]
    rec = dict(item='C0: var_sr, bar N and t_DSR (PREREG-2 2.8, 2.9)', blind=is_blind, n_days=n, skew=0., kurt=3., dsr_bar=DSR_BAR, readings=READINGS, counts=C, checks=checks, variance=var, arms=NB, planned_keys=PLANNED, lines=lines,
               lines_after_2025_12_08_dropped_unread=dict(DROPPED), note=('var_sr is per day, never annualized; the binding reading was fixed before any value was read (D-V12-L2-17), the others are printed beside and move nothing (G8). An unseen arm has '
                                                                          'its N printed only (2.9). keys_v012_registered are printed and never move the bar (2.8)'))
    if is_blind: rec['note'] = 'SMOKE, BLIND: every value is a normal quantile, not a V0.11 value; no number here is a result. ' + rec['note']
    return rec, out

COLS = ('arms', 'family', 'seen', 'n_days', 'N', 'register_keys', 'backfill', 'earlier_trials', 'planned_keys', 'planning_n', 'keys_v012_registered', 'var_sr', 'floor_1_over_n', 'var_measured', 'floor_binds', 'sd_over_floor',
        'arms_in_variance', 'keys_in_n_only', 'lines_sr_not_a_t', 't_dsr', 't_dsr_at_floor', 'bar', 'bar_at_floor')

def write(d, rec, rows):
    """var_sr.csv, var_sr.json and their hashes in var_sr.sha256, each through a temporary name; returns {name: SHA-256}"""
    os.makedirs(d, exist_ok=True); cell = lambda v: '' if v is None else repr(v) if isinstance(v, float) else str(v); L = [list(COLS)] + [[cell(r.get(c)) for c in COLS] for r in rows]
    import io
    s = io.StringIO(newline=''); csv.writer(s, lineterminator='\n').writerows(L); data = {'var_sr.csv': s.getvalue().encode('utf-8'), 'var_sr.json': (json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')}
    h = {f: hashlib.sha256(b).hexdigest() for f, b in data.items()}; rel = os.path.relpath(d, HERE).replace(os.sep, '/'); data['var_sr.sha256'] = ''.join(f'{x}  {rel}/{f}\n' for f, x in h.items()).encode('utf-8')
    for f, b in data.items():
        with open(os.path.join(d, f + '.tmp'), 'wb') as o: o.write(b)
        os.replace(os.path.join(d, f + '.tmp'), os.path.join(d, f))
    return h

def bars(d=None):
    """for L2.C and L2.P: {seen arm: dict(N, n_days, var_sr, t_dsr, bar, ...)} from the final run's var_sr.csv, checked against its hash;
    RuntimeError when the file is missing, does not match, or is a blind smoke file"""
    d = d or OUT; p, h, j = (os.path.join(d, f) for f in FILES[:1] + FILES[2:] + FILES[1:2])
    if not all(os.path.isfile(x) for x in (p, h, j)): raise RuntimeError('out/var_sr.csv is missing: run l2_c0_var_sr.py --final first (C0)')
    want = {os.path.basename(k): v for v, k in (x.split(None, 1) for x in open(h, encoding='utf-8').read().splitlines())}
    if any(lib.sha256_file(x) != want.get(os.path.basename(x)) for x in (p, j)): raise RuntimeError('var_sr.csv or var_sr.json does not match var_sr.sha256')
    with open(j, encoding='utf-8') as f:
        if json.load(f)['blind'] is not False: raise RuntimeError('var_sr.csv is a blind smoke file, not a result')
    out = {}
    with open(p, encoding='utf-8', newline='') as f:
        for r in csv.DictReader(f):
            if r['seen'] == 'True': out[r['arms']] = {k: (v == 'True' if v in ('True', 'False') else v if k in ('arms', 'family') else int(v) if re.fullmatch(r'\d+', v) else float(v)) for k, v in r.items()}
    return out


# ------------------------------------------------------------------ the synthetic register of the smoke run and the tests
def fixture(d, t=lambda i, k: NormalDist().inv_cdf((i + 1) / (k + 1)), break_=()):
    """a synthetic V0.11 register and its stored files under d, in the shape of the real ones, with t_i = t(i, number of arms): rows.
    Deterministic (normal quantiles), so it needs no seed. break_: arms whose stored t is changed (their sr is then no stored t)"""
    J = {}; rows = []; tm = '2026-01-01 00:00:00'; key = lambda s: hashlib.sha256(s.encode()).hexdigest()
    def put(rel, path, v):
        x = J.setdefault(rel, {})
        for k in path[:-1]: x = x.setdefault(k, {})
        x[path[-1]] = v
    def reg(fam, arm, sr, n, tag='', name=None, archived=False, kind='test'):
        k = key(fam + arm + tag); b = dict(t=tm, key=k, kind=kind, family=fam, name=(name or arm) + ' synthetic', by='research'); rows.append(dict(b, status='registered'))
        if n is None: rows.append(dict(b, status='archived')); return
        r = dict(b, status='ran', n=n)
        if sr is not None: r['sr'] = round(sr, 4)
        rows.append(r)
        if archived: rows.append(dict(b, status='archived'))
    arms = {f: [a for a in STAT if a.startswith('B7') == (f == 'F-DIST')] for f in FAMILIES}
    for i in range(9): rows.append(dict(t=tm, key=f'choice{i}', kind='variant', family='F-SLEEVE', name=f'M* composition choice {i + 1} of 9: x', by='research', status='ran'))
    for f, A in arms.items():
        H = [a for a in A if a not in SERIES]
        for a in A:
            R = STAT[a]; per = R[0]['per_day']; n = 1438 * per; v = None if a in SERIES else t(H.index(a), len(H))
            if f == 'F-DIST': reg(f, a, None, None, 'launch 1', archived=True)
            for j, r in enumerate(R):                                # an earlier registration holds another t, in its own file
                x = v if j == len(R) - 1 else v + 1.
                if 'cells' in r:
                    C = {} if v is None else dict(ladder=x + .5, crashbuy=x)
                    for sl, y in (C.items() if C else (('crashbuy', None),)): put(r['file'], r['cells'] + (f"S2|f0|{sl}|{r['arm']}",), dict(n=n, dcvar=dict(t=y)))
                    put(r['file'], r['cells'] + (f"S3|f0|crashbuy|{r['arm']}",), dict(n=365, dcvar=dict(t=-99.)))
                else: put(r['file'], r['t'], x + (3. if a in break_ else 0.)); put(r['file'], r['n'], n)
                reg(f, a, x, n, f'run {j}', name=a + ('-fix1' if j and a.startswith('B3.3') else ''), kind='variant' if j else 'test')
            for j in range(2 if a.startswith('B7.6') else 0): reg(f, a, v + 2. + j, n, f'replaced {j}', archived=True)      # two runs with a t that fix rounds archived
            if a in ('B7.5-1h', 'B7.5-4h', 'B7.5-1d'): reg(f, a, None, n, 'replaced', archived=True)                           # a run with n and no t, archived
    reg('F-SLEEVE', 'B8.2-guard', None, None, archived=True)
    for a in ('B3.3-crashbuy-A', 'B3.3-crashbuy-B', 'B3.3-ladder-A', 'B3.3-ladder-B'): reg('F-SLEEVE', a, None, None, 'aborted', name=a + '-fix1', archived=True, kind='variant')
    for a, (rel, path) in STORED_SR.items(): put(rel, path, 2. * t([x for x in arms['F-DIST' if a.startswith('B7') else 'F-SLEEVE'] if x not in SERIES].index(a), len([x for x in arms['F-DIST' if a.startswith('B7') else 'F-SLEEVE'] if x not in SERIES])) / math.sqrt(1438))
    for rel, x in J.items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f: json.dump(x, f)
    import datetime as dt
    rel, pairs = SERIES['B3.4-cooldown']; cols = [c for p in pairs for c in p]; day = dt.date(2021, 12, 30); L = [',' + ','.join(cols)]; i = 0
    while day <= dt.date(2025, 12, 12):
        v = f'{math.sin(i) / 100:.10g}'; L.append(f'{day} 00:00:00+00:00,' + (','.join([v] * len(cols)) if str(day) <= LAST else 'S3,not a number')); day += dt.timedelta(days=1); i += 1
    with open(os.path.join(d, rel), 'w', encoding='utf-8') as f: f.write('\n'.join(L) + '\n')
    return rows

class at:
    """with at(folder): the V0.11 records are read from another folder, with empty caches"""
    def __init__(self, d): self.d = d
    def __enter__(self):
        global V011_OUT
        self.old = (V011_OUT, dict(_JSON), dict(DROPPED)); V011_OUT = self.d; _JSON.clear(); DROPPED.clear(); return self
    def __exit__(self, *e):
        global V011_OUT
        V011_OUT = self.old[0]
        for x, o in zip((_JSON, DROPPED), self.old[1:]): x.clear(); x.update(o)
        return False


# ------------------------------------------------------------------ the runs
def show(rec, rows, tag):
    for f, c in rec['counts'].items():
        print(f"[{tag}] {f}: {c['keys']} register keys; {c['arms']} arms give a value ({c['value_t']} a t, {c['value_series']} a stored daily series); in N only: {c['superseded_t']} replaced registrations with a t, {c['no_value']} keys without a value, "
              f"{c['sr_not_a_t']} whose sr is not identified as a t", flush=True)
    print(f"[{tag}] checks: {rec['checks']}; lines after {LAST} dropped unread {sum(rec['lines_after_2025_12_08_dropped_unread'].values())}", flush=True)
    for r in rows:
        s = f"[{tag}] {r['arms']} ({r['family']}): bar N {r['N']:,} = {r['register_keys']} register keys + {r['backfill']} BACKFILL + {r['planned_keys']} planned + {r['earlier_trials']:,} earlier trials (2.9: {r['planning_n']:,}); keys V0.12 registered so far {r['keys_v012_registered']}"
        if r['seen']: s += f"; var_sr {r['var_sr']:.6g} (1/n floor {r['floor_1_over_n']:.6g}, floor binds {r['floor_binds']}, SD {r['sd_over_floor']:.3f} x 1/sqrt(n)); t_DSR {r['t_dsr']:.3f}, at the floor {r['t_dsr_at_floor']:.3f}; bar {r['bar']:.3f}"
        print(s + ('' if r['seen'] else '; unseen, N printed only'), flush=True)
    for g in rec['arms']:
        if g['seen']: print(f"[{tag}] {g['arms']}, beside (move nothing): " + '; '.join(f"{k} var_sr {v['var_sr']:.6g}, t_DSR {v['t_dsr']:.3f}" for k, v in g['t_dsr_by_reading'].items() if k != 'binding'), flush=True)

def smoke():
    """no registration, nothing in out/: a synthetic register with a known answer, then the real one with every value replaced"""
    T0 = time.time(); lib.check_env(); lib.check_prereg(); lib.check_snapshot(); os.makedirs(DEV, exist_ok=True); secs = {}; d = os.path.join(lib.TMP, 'c0_smoke'); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    t0 = time.time(); rows = fixture(d)
    with at(d): rec, out = build(rows, expect=EXPECT); known = {f: float(np.var([NormalDist().inv_cdf((i + 1) / (k + 1)) / math.sqrt(1438) for i in range(k)] + [0.] * z, ddof=1)) for f, k, z in (('F-SLEEVE', 14, 1), ('F-DIST', 28, 0))}
    ok = all(abs(rec['variance'][f]['binding']['measured'] - v) <= 1e-4 * v for f, v in known.items()); shutil.rmtree(d, ignore_errors=True); secs['synthetic'] = round(time.time() - t0, 2)       # the register rounds t to 4 decimals
    write(os.path.join(DEV, 'synthetic'), dict(rec, blind=True), out); print(f'[C0 smoke] synthetic register: the known variance is found in both families {ok} ({secs["synthetic"]} s)', flush=True)
    t0 = time.time(); r0 = lib.sha256_file(lib.REGISTER); rec, out = build(lib.register_prefix_rows(), lib.register().own_rows(), is_blind=True); secs['real_blind'] = round(time.time() - t0, 2)
    write(os.path.join(DEV, 'blind'), rec, out); show(rec, out, 'C0 smoke, blind: values are normal quantiles'); same = rec['counts'] == EXPECT; clean = lib.sha256_file(lib.REGISTER) == r0 and not any(os.path.exists(os.path.join(OUT, f)) for f in FILES)
    secs['total'] = round(time.time() - T0, 2); passed = bool(ok and same and clean and all(rec['checks']['every_arm_once'].values()) and all(rec['checks']['sr_is_the_stored_t'].values()))
    with open(os.path.join(DEV, 'smoke.json'), 'w', encoding='utf-8') as f: json.dump(dict(passed=passed, synthetic_variance_found=ok, classification_as_expected=same, register_and_out_untouched=clean, counts=rec['counts'], checks=rec['checks'], secs=secs, worlds=0, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())), f, indent=1)
    print(f"[C0 smoke] {'PASS' if passed else 'FAIL'}: classification as in EXPECT {same}; register unchanged and nothing of C0 in out/ {clean}; seconds {secs}", flush=True)
    return 0 if passed else 1

def code_files(): return [os.path.join(HERE, f) for f in ('l2_c0_var_sr.py', 'l2_inventory.py', 'lib.py', 'lib_stats.py')]

def register_run():
    """the registration, before anything is computed; a run that was cut short keeps its registration as long as the code is the same"""
    code = {os.path.relpath(p, lib.ROOT): lib.sha256_file(p) for p in code_files()}
    if os.path.exists(MARK):
        with open(MARK, encoding='utf-8') as f: m = json.load(f)
        if m['code'] == code and lib.register().known(m['key']): return m['key'], code
    cfg = dict(item='C0', families=list(FAMILIES), seen=list(SEEN), n_days=span_days(), reading=READINGS['binding'], beside=sorted(set(READINGS) - {'binding'}), skew=0, kurt=3, seeds='none (no random draw)')
    key = lib.begin_run('deterministic', NAME, cfg, (S2_FIRST, LAST), code_files(), prereg=lib.prereg_id('L2.P'), kind='test').key; os.makedirs(os.path.dirname(MARK), exist_ok=True)
    with open(MARK, 'w', encoding='utf-8') as f: json.dump(dict(key=key, code=code), f, indent=1)
    return key, code

def final():
    if any(os.path.exists(os.path.join(OUT, f)) for f in FILES): raise SystemExit('out/var_sr.* exists: C0 already ran (it runs once)')
    t0 = time.time(); prereg = lib.check_prereg(); lib.check_env(); lib.check_snapshot(); lib.check_register()
    if lib.s3_batch() is not None: raise SystemExit('a vault is open: C0 reads no S3 row')
    key, code = register_run(); print(f'[C0] registered as {key[:16]} (family deterministic) before anything is computed; PREREG {prereg[:16]} matches its pinned hash (committed= the pinned check, no git)', flush=True)
    rec, out = build(lib.register_prefix_rows(), lib.register().own_rows(), expect=EXPECT); show(rec, out, 'C0')
    if any(r['N'] != r['planning_n'] for r in out): print('[C0] a rebuilt bar N differs from 2.9\'s planning value: the rebuilt one binds (2.8)', flush=True)
    rec.update(key=key, prereg_sha256=prereg, code_sha256=code, v011_register_sha256=lib.sha256_bytes(lib.v011_register_bytes()), earlier_trials_sha256=lib.sha256_file(lib.EARLIER_TRIALS), seeds=[], worlds=0,
               v011_files_sha256={f: lib.sha256_file(os.path.join(V011_OUT, f)) for f in sorted({r['file'] for R in STAT.values() for r in R} | {v[0] for v in STORED_SR.values()} | {v[0] for v in SERIES.values()})},
               utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), secs=round(time.time() - t0, 1))
    h = write(OUT, rec, out); lib.register().update(key, 'ran', n=sum(c['arms'] for c in rec['counts'].values()), note=f"var_sr of 2 families, bar N of {len(out)} arm groups, t_DSR of {len(SEEN)} seen arms; no S3 row read; out/var_sr.csv sha256 {h['var_sr.csv'][:16]}")
    lib.check_register(); print(f"[C0] wrote out/var_sr.csv ({h['var_sr.csv'][:16]}...), out/var_sr.json and out/var_sr.sha256 in {rec['secs']} s", flush=True)
    return 0

def main(argv=()):
    if list(argv) == ['--smoke']: return smoke()
    if list(argv) == ['--final']: return final()
    raise SystemExit('usage: l2_c0_var_sr.py --smoke | --final')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
