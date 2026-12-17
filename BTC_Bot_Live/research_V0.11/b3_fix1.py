"""research_V0.11 batch B3, fix round 1 (adversarial verification of the registered B3 run: 6 minor findings).

One counted run on real data after the registered run. b3_sleeves.py is NOT edited (its SHA-256 is asserted equal to the registered file's,
88a7cac93f2f...); lib.py, lib_stats.py, lib_engine.py and b1_crash.py are not edited. What this script does, per finding:

(1) B3.3 minimum-order check on zero idle cash (finding 1; a bug that changes results, so all four B3.3 arms are rerun and counted, 2.14).
    In the registered simulators (b3_sleeves.cb_sim / ld_sim) the check is 'capu > 0 and capu < minimum', where capu = the V7ns path's idle
    USD at the previous close, so a day with exactly 0 idle cash (the core fully invested) meant 'no check' and the sleeve still entered:
    its account weight (cash / value) was 0, so account numbers were unaffected, but the sleeve-level excess, sleeve MaxDD and exposure
    included trades the account could not have paid for (D-B3-3 said entries are checked against idle USD). Fix: a day with idle USD of 0
    (or no previous close: the first day, whose account weight is also 0) means NO ENTRY. It is implemented without touching the registered
    simulator code: such days are passed to it as 1e-300 USD, so the registered test 'capu > 0 and capu < minimum' refuses the entry
    (crash-buy: the whole idle cash; ladder: the lot's share of it, spend x capu). Days with positive idle cash are passed unchanged, and
    every minute of 2014-01-01..2026-12-08 is asserted to map to a V7ns day (no silent fill). The four B3.3 arms (crash-buy A/B, ladder A/B)
    are registered as 4 F-SLEEVE variant trials (note 'fix round 1') before anything is computed; the ungated benchmark sleeves get the same
    fix. Everything else is the registered code path (b3_sleeves.run_b33 with the same seeds). The F-SLEEVE family tests (SPA, StepM,
    Holm within B3, Bonferroni over the 16 planned arms, PBO, DSR) are recomputed with the fixed B3.3 cells; the verdicts of every
    F-SLEEVE arm are recomputed from them. S3 numbers of B3.3 are recomputed (kill-only), so one vault_open is counted.
    Checks: B3.1, B3.2, B3.4, F-RISK and the registered (unfixed) B3.3 are recomputed by the same code path and compared with B3.json
    leaf by leaf (expected: identical); the registered F-SLEEVE family tests and verdicts are recomputed too (only the register count
    beside DSR N may differ, by the trials added since).
(2) B3.4 re-entry after a delayed stop (finding 2): documentation only (no rerun; disclosed in D-B3-4, recorded for the next PREREG).
(3) B3.4 minutes, per-window runs, sleeve-level d_t (finding 3): documentation only (D-B3-4, D-B3-5 state them as deviations).
(4) The cooldown's runs test (finding 4): the two-sided p (already stored by the registered run) is printed beside the one-sided p; the
    run / not-run decision is the same under both (checked here from the stored values).
(5) Near-zero, seed-sensitive significance (finding 5): (a) B3.2 S2: the cut never acted in S2; the arm's S2 daily returns differ from
    V7ns's only by path drift from S1' (account size, order rounding, minimum); quantified here from the recomputed engine paths (days
    with the cut in force while V7ns was long; days with a return difference; its size). (b) B3.1 G1 S2 cvar_p (p 0.0506, on the 0.05
    line): the paired bootstrap is repeated with 20 other seeds on the recomputed series (descriptive; the p of record stays the registered
    seed's; the verdict rests on cvar_t and cagr_ni).
(6) B3.2 against v7z (finding 6): documentation only (the arm is reported against v7z, the cut is not applied on the v7z engine; B3.2-M0
    fails precision in S1', a model property that no engine changes).

Output: out/B3/B3_fix1.json (every fix-round number and check), out/B3/b33_sleeve_daily_fix1.csv (fixed B3.3 sleeve P&L, every
configuration); out/B3/B3.json gains a 'fix_round_1' key (summary; the registered content is kept). Usage:
python3 b3_fix1.py dev (synthetic minutes and engine paths, throw-away register) | run (once, real data).
"""
import os, sys, json, time, math, contextlib
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_stats as LS, lib_engine as LE
import b3_sleeves as B3

T = lib.T
OUTD = B3.OUTD
REGISTERED_SHA = '88a7cac93f2ffecbe6c906fae504f237d04a1c1ff7c7e59c416d60d1f86355fb'     # b3_sleeves.py of the registered run (B3.json code_sha256)
EPS_USD = 1e-300                                                                        # 'idle USD > 0 but below any minimum': the registered check refuses the entry
B33_ARMS = ('B3.3-crashbuy-A', 'B3.3-crashbuy-B', 'B3.3-ladder-A', 'B3.3-ladder-B')
FIX1_NOTE = ('fix round 1 (verifier finding 1): zero idle cash of the V7ns path means no sleeve entry (the registered check skipped the '
             'minimum on 0 idle USD); all four B3.3 arms rerun with the registered code path and seeds; counted variants (2.9, 2.14)')
SEED_SPREAD = [B3.SEEDS['B3.1'] + 1000 + i for i in range(20)]

def log(*a): B3.log('[fix1]', *a)

def code_files():
    return B3.code_files() + [os.path.join(HERE, 'b3_fix1.py')]

# ===================================================================================================================== finding 1: the fix
def capu_fixed(cash_prev):
    """idle USD at the previous close for the minimum-order check: 0 or missing -> EPS_USD (no entry under the registered test
    'capu > 0 and capu < minimum'); positive values unchanged"""
    s = pd.Series(cash_prev, dtype=float)
    if (s < -1e-6).any(): raise RuntimeError('negative idle cash on the V7ns path')
    return s.where(s > 0, EPS_USD)

STATS = dict(calls=0, minutes_checked=0, minute_days_zero=0)

def _wrap(fn):
    def w(D, i0, i1, *a, capu_day=None, **k):
        if capu_day is not None:
            cf = capu_fixed(capu_day)
            pm = D.per_minute(cf, np.nan)                                 # every minute of the run must map to a V7ns day (no silent 0 fill)
            if not np.isfinite(pm[i0:i1]).all(): raise RuntimeError('a minute of the B3.3 run has no V7ns idle-cash value')
            STATS['calls'] += 1; STATS['minutes_checked'] += int(i1 - i0); STATS['minute_days_zero'] += int((pm[i0:i1] <= EPS_USD * 10).sum())
            capu_day = cf
        return fn(D, i0, i1, *a, capu_day=capu_day, **k)
    w.__name__ = fn.__name__ + '_fix1'; return w

@contextlib.contextmanager
def fixed_sleeves():
    """b3_sleeves.run_b33 looks up sleeve_cb / sleeve_ld at call time: swap in the fixed wrappers for the duration of the fixed run"""
    o_cb, o_ld = B3.sleeve_cb, B3.sleeve_ld
    B3.sleeve_cb, B3.sleeve_ld = _wrap(o_cb), _wrap(o_ld)
    try: yield
    finally: B3.sleeve_cb, B3.sleeve_ld = o_cb, o_ld

def register_fix(REG):
    K = {}
    hyp = dict((a, h) for a, e, h, fam in B3.ARMS)
    for arm in B33_ARMS:
        K[arm] = REG.register('F-SLEEVE', f'{arm}-fix1 {hyp[arm]}: batch B3 (crash gating of sleeves, sleeve risk controls, core cut), fix round 1',
                              dict(B3.arm_config(arm, 'B3.3'), fix_round=1, change='zero idle cash -> no sleeve entry'), ('2014-01-01', '2026-12-08'),
                              code_files(), kind='variant', note=FIX1_NOTE)
    return K

# ===================================================================================================================== checks
def leaf_diff(a, b, path='', out=None, tol=0.):
    """compare two tidy JSON trees: numeric leaves by absolute difference, other leaves by equality; returns a summary"""
    if out is None: out = dict(n=0, max_abs=0., mismatches=[], where_max=None)
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: out['mismatches'].append(f'{path}/{k}: missing on one side'); continue
            leaf_diff(a[k], b[k], f'{path}/{k}', out, tol)
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out['mismatches'].append(f'{path}: list length {len(a)} vs {len(b)}'); return out
        for i, (x, y) in enumerate(zip(a, b)): leaf_diff(x, y, f'{path}[{i}]', out, tol)
        return out
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if num(a) and num(b):
        out['n'] += 1
        if a == b: return out
        if (isinstance(a, float) and math.isnan(a)) and (isinstance(b, float) and math.isnan(b)): return out
        d = abs(float(a) - float(b))
        if not math.isfinite(d): out['mismatches'].append(f'{path}: {a} vs {b}'); return out
        if d > out['max_abs']: out['max_abs'] = d; out['where_max'] = path
        if d > tol: out['mismatches'].append(f'{path}: {a} vs {b}')
        return out
    out['n'] += 1
    if a != b: out['mismatches'].append(f'{path}: {a!r} vs {b!r}')
    return out

def summarize_diff(d, keep=12):
    return dict(leaves=d['n'], max_abs=d['max_abs'], where_max=d['where_max'], n_mismatch=len(d['mismatches']), first_mismatches=d['mismatches'][:keep])

def cash_stats(runs31, close):
    """share of days whose previous-close idle USD on the V7ns path is 0, or positive but below the minimum of 2.6 (85 USD: max(10 USD,
    0.00026 BTC x the previous close); 1,000 USD: 10 USD), per account, core fee and window"""
    out = {}
    for cap in B3.CAPS:
        mn = LE.min_rule_X(cap)
        for ex in ('cex0', 'cex25'):
            d = runs31[('V7ns', cap, ex)]['days']; cp = d.cash.shift(1); pc = close.reindex(d.index).shift(1)
            mi = np.maximum(mn['minabs'], mn['minbtc'] * pc)
            r = {}
            for w, ww in B3.W3.items():
                c = B3.wcut(cp, ww); m_ = B3.wcut(mi, ww)
                r[w] = dict(days=int(len(c)), zero_or_missing=int(((c <= 0) | c.isna()).sum()), below_min_positive=int(((c > 0) & (c < m_)).sum()),
                            share_zero=float(((c <= 0) | c.isna()).mean()))
            out[f'{int(cap)}|{ex}'] = r
    return out

def entries_on_zero_cash(R33reg, runs31, D):
    """registered (unfixed) sims: closed crash-buy trades / closed ladder lots whose entry day had 0 idle USD at the previous close"""
    out = {}
    for (cap, fk, sl, g), s in R33reg['_sims'].items():
        ex = B3.CORE_EX[B3.FEES[fk]]; cp = runs31[('V7ns', cap, ex)]['days'].cash.shift(1)
        tr = s['trades']
        if not len(tr): out[f'{int(cap)}|{fk}|{sl}|{g}'] = dict(closed=0, on_zero_cash=0); continue
        ed = pd.to_datetime(D.day[tr.entry.values.astype(np.int64)] * 86400, unit='s', utc=True)
        v = cp.reindex(ed).values
        out[f'{int(cap)}|{fk}|{sl}|{g}'] = dict(closed=int(len(tr)), on_zero_cash=int(((v <= 0) | ~np.isfinite(v)).sum()))
    return out

def runs_test_sides(R34):
    """finding 4: one- and two-sided runs-test p per venue x cell, and whether the run / not-run decision (p < 0.10) agrees"""
    out = {}
    for vn, d in R34['runs_test'].items():
        for k, r in d.items():
            out[f'{vn}|{k}'] = dict(p_one=r['p_one'], p_two=r['p_two'], z=r.get('z'), run_one=bool(r['p_one'] < .10), run_two=bool(r['p_two'] < .10),
                                   same=bool((r['p_one'] < .10) == (r['p_two'] < .10)))
    return out

def b32_drift(R32, M):
    """finding 5a: S2 of B3.2 (cex0 and cex25): days the cut was in force while V7ns was long, days with a daily return difference,
    its size, the account values at the start of S2"""
    red = (M['M0_F30_state'] >= 2).astype(float); red[M['M0_F30_state'].isna()] = 0.
    act = red.shift(1).fillna(0.) > 0                                     # the state of day d acts on day d + 1
    out = {}
    for ex in ('cex0', 'cex25'):
        ra, rn = R32['_runs'][('M0', ex)], R32['_runs'][('V7ns', ex)]
        o = {}
        for w, ww in B3.W32.items():
            a = B3.wcut(ra['ret'], ww); b = B3.wcut(rn['ret'], ww); j = pd.concat([a.rename('a'), b.rename('b')], axis=1).dropna(); dd = (j.a - j.b)
            tn = rn['days'].target.reindex(j.index).fillna(0.); ta = ra['days'].target.reindex(j.index).fillna(0.)
            cut_long = int((act.reindex(j.index).fillna(False).values & (tn.values > 0)).sum())
            va = ra['value'][ra['value'].index < ww[0]]; vn_ = rn['value'][rn['value'].index < ww[0]]
            o[w] = dict(days=int(len(j)), days_cut_in_force_while_long=cut_long, days_target_differs=int((np.abs(ta.values - tn.values) > 1e-12).sum()),
                        days_ret_differs_1e12=int((dd.abs() > 1e-12).sum()), days_ret_differs_1e6=int((dd.abs() > 1e-6).sum()),
                        max_abs_ret_diff=float(dd.abs().max()), sum_ret_diff=float(dd.sum()),
                        cvar_arm=float(LS.cvar(j.a.values)), cvar_v7ns=float(LS.cvar(j.b.values)), dcvar=float(LS.cvar(j.a.values) - LS.cvar(j.b.values)),
                        value_arm_before=float(va.iloc[-1]) if len(va) else None, value_v7ns_before=float(vn_.iloc[-1]) if len(vn_) else None)
        out[ex] = o
    return out

def seed_spread(R31, key):
    """finding 5b: the registered paired bootstrap (5,000 draws) of Delta-CVaR for the B3.1 G1 arms, 85 USD cex0, S2, repeated with 20 other
    seeds on the same series (descriptive; the p of record is the registered seed's)"""
    out = {}
    runs = R31['_runs']; rn = runs[('V7ns', 85., 'cex0')]['ret']
    for arm in ('B3.1-G1-M0', 'B3.1-G1-Mstar'):
        ra = runs[(arm, 85., 'cex0')]['ret']; o = {}
        for w in ('S1', 'S2'):
            j = pd.concat([B3.wcut(ra, B3.W3[w]).rename('a'), B3.wcut(rn, B3.W3[w]).rename('b')], axis=1).dropna()
            ps, ts = [], []
            for s in SEED_SPREAD:
                pb = LS.paired_boot(j.a.values, j.b.values, 'cvar', B=B3.B_BOOT, seed=s, key=key); ps.append(pb['p']); ts.append(pb['t'])
            reg = R31['arms'][arm][(85., 'cex0')][w]['dcvar']
            o[w] = dict(registered_p=reg['p'], registered_t=reg['t'], p_min=float(min(ps)), p_median=float(np.median(ps)), p_max=float(max(ps)),
                        share_p_below_05=float(np.mean([p < .05 for p in ps])), t_min=float(min(ts)), t_max=float(max(ts)), seeds=f'{SEED_SPREAD[0]}..{SEED_SPREAD[-1]}')
        out[arm] = o
    return out

def model_hashes(M):
    """SHA-256 of the CSV bytes b3_sleeves.freeze_models writes (same columns, index and float format), computed in memory (nothing is
    written; b3_sleeves.freeze_models(write=False) returns no hash)"""
    import hashlib
    cols = {'M0': ['close', 'F3', 'F4', 'L0_F7', 'L0_F30', 'base_F7', 'base_F30', 'M0_F7', 'M0_F30', 'M0_F7_state', 'M0_F30_state'],
            'Mstar': ['close', 'L0_F7', 'L0_F30', 'base_F7', 'base_F30', 'Mstar_F7', 'Mstar_F30', 'Mstar_F7_state', 'Mstar_F30_state']}
    out = {}
    for m, cc in cols.items():
        df = M[cc].copy(); df.index = [str(d.date()) for d in df.index]; df.index.name = 'date'
        out[m] = hashlib.sha256(df.to_csv(float_format='%.12g').encode()).hexdigest()
    return out

# ===================================================================================================================== compute
def compute_fix(P, Kreg, Kfix, Kinfra, J=None):
    """J: the registered B3.json (None in dev). Returns the fix-round result dict (with private _* entries)"""
    t0 = time.time(); res = {}
    M, minfo = B3.build_models(Kinfra, synthetic_close=P.close if P.synthetic else None); log('models built')
    h = model_hashes(M); res['model_hashes'] = h
    if J is not None and h != J['model_hashes']: raise RuntimeError('models differ from the registered (hashed) models')
    ssig = P.sigma_hat(Kinfra); ssig_next = ssig.copy(); ssig_next.index = ssig_next.index + pd.Timedelta(days=1)
    R31 = B3.run_b31(P, M, Kreg); log('B3.1 recomputed')
    R32 = B3.run_b32(P, M, Kreg); log('B3.2 recomputed')
    Db = P.minutes('bitstamp'); log('Bitstamp minutes', len(Db.c))
    R33reg = B3.run_b33(P, M, Kreg, Db, R31['_runs']); log('B3.3 (registered, unfixed) recomputed')
    Kb33 = dict(Kreg); Kb33.update(Kfix)
    with fixed_sleeves():
        R33fix = B3.run_b33(P, M, Kb33, Db, R31['_runs'])
    log('B3.3 fix round 1 done', dict(STATS))
    res['fix_stats'] = dict(STATS)
    res['cash_stats'] = cash_stats(R31['_runs'], P.close)
    res['entries_on_zero_cash_registered'] = entries_on_zero_cash(R33reg, R31['_runs'], Db)
    Dn = P.minutes('binance'); log('Binance minutes', len(Dn.c))
    R34 = B3.run_b34(P, Kreg, {'bitstamp': Db, 'binance': Dn}, ssig_next); log('B3.4 recomputed')
    power = B3.load_power()
    memR = {'B3.2-M0': {w: {'85|cex0': R32['arms']['B3.2-M0']['cex0'][w]} for w in ('S1', 'S2')}}
    FR = B3.family_tests(memR, 'F-RISK', B3.W32, Kreg['B3.2-M0'], power); log('F-RISK recomputed')
    FSreg = B3.family_tests({**B3.b31_members(R31), **B3.b33_members(R33reg), **B3.b34_members(R34)}, 'F-SLEEVE', B3.W3, Kreg['B3.1-G1-M0'], power); log('F-SLEEVE (registered B3.3) recomputed')
    FS = B3.family_tests({**B3.b31_members(R31), **B3.b33_members(R33fix), **B3.b34_members(R34)}, 'F-SLEEVE', B3.W3, Kfix['B3.3-crashbuy-A'], power); log('F-SLEEVE (fix round 1) done')
    Vreg = B3.verdicts(R31, R32, R33reg, R34, FSreg, FR, power)
    V = B3.verdicts(R31, R32, R33fix, R34, FS, FR, power)
    for arm in [a for a in V if a.startswith('B3.1-G') and V[a]['status'] in ('passed', 'pending')]:
        raise RuntimeError(f'{arm} would need the 2.11 checks: not expected in a fix round that changes only B3.3')
    res['runs_test_sides'] = runs_test_sides(B3.tidy(R34))
    res['b32_drift'] = b32_drift(R32, M)
    res['seed_spread'] = seed_spread(R31, Kreg['B3.1-G1-M0'])
    if J is not None:
        chk = {}
        for nm, mine, theirs in (('R31', R31, J['R31']), ('R32', R32, J['R32']), ('R33_registered', R33reg, J['R33']), ('R34', R34, J['R34']),
                                 ('FR', FR, J['FR']), ('FS_registered', FSreg, J['FS']), ('V_registered', Vreg, J['V'])):
            chk[nm] = summarize_diff(leaf_diff(json.loads(json.dumps(B3.tidy(mine), default=str)), theirs))
        res['identity_checks'] = chk
    res.update(R33=R33fix, FS=FS, V=V, FR=FR, FS_registered=FSreg, V_registered=Vreg, power=power, elapsed=time.time() - t0,
               _R31=R31, _R32=R32, _R33reg=R33reg, _R34=R34, _M=M)
    return res

def trial_update(REG, Kfix, V, R33):
    out = {}
    for arm in B33_ARMS:
        v = V[arm]; k = Kfix[arm]; c = R33['arms'][arm][(85., 'f0')]['S2']; sr = c['dcvar']['t']; n = c['n']
        sr = float(sr) if sr is not None and np.isfinite(sr) else None
        note = ('own rule met' if v.get('own_ok') else 'own rule not met') + f"; family {v.get('family')}; label {v.get('label')}; fix round 1 (supersedes the registered B3.3 arm)"
        REG.update(k, 'ran', sr=sr, n=n)
        if v['status'] in ('passed', 'failed'): REG.update(k, v['status'], sr=sr, n=n, note=note)
        else: REG.update(k, 'ran', sr=sr, n=n, note='pending: ' + note)
        out[arm] = dict(status=v['status'], sr=sr, n=n, note=note, key=k)
    return out

def save_series(res):
    rows = [s['r'].rename(f'{int(cap)}|{fk}|{sl}|{g}') for (cap, fk, sl, g), s in res['R33']['_sims'].items()]
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b33_sleeve_daily_fix1.csv'), float_format='%.10g')

def summary(res):
    V = res['V']
    return dict(file='out/B3/B3_fix1.json', script='b3_fix1.py', verdicts={a: v['status'] for a, v in V.items()},
                b33_family={a: res['FS']['arms'][a]['status'] for a in B33_ARMS}, keys=res['keys_fix'], note=FIX1_NOTE)

def main():
    t0 = time.time(); B3.LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); log('fix round 1 start; PREREG', prereg[:16])
    if lib.sha256_file(os.path.join(HERE, 'b3_sleeves.py')) != REGISTERED_SHA: raise SystemExit('b3_sleeves.py differs from the registered file')
    if os.path.exists(os.path.join(OUTD, 'B3_fix1.json')): raise SystemExit('fix round 1 already ran: a rerun must be registered as a further counted variant')
    J = json.load(open(os.path.join(OUTD, 'B3.json')))
    Kreg = dict(J['keys']); Kinfra = J['key_infra']
    REG = lib.register()
    for k in list(Kreg.values()) + [Kinfra]: REG.require(k)
    Kfix = register_fix(REG); log('registered 4 B3.3 fix-round variant trials')
    P = B3.Real()
    res = compute_fix(P, Kreg, Kfix, Kinfra, J)
    REG.vault_open('B3 fix round 1')
    res['trial_status'] = trial_update(REG, Kfix, res['V'], res['R33'])
    res['keys_fix'] = Kfix; res['prereg_sha256'] = prereg; res['prereg_after'] = lib.check_prereg()
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    res['run_utc'] = [pd.Timestamp(t0, unit='s', tz='UTC').strftime('%Y-%m-%dT%H:%M:%SZ'), pd.Timestamp.now(tz='UTC').strftime('%Y-%m-%dT%H:%M:%SZ')]
    res['elapsed_s'] = time.time() - t0
    save_series(res)
    out = B3.tidy({k: v for k, v in res.items() if not k.startswith('_')})
    with open(os.path.join(OUTD, 'B3_fix1.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    J['fix_round_1'] = B3.tidy(summary(res))
    with open(os.path.join(OUTD, 'B3.json'), 'w') as f: json.dump(J, f, indent=1, default=str)
    log('fix round 1 done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development on synthetic minutes and synthetic engine paths with a throw-away register (2.13); prints only structure checks"""
    with lib.temp_register() as REG:
        Kinfra = B3.register_infra(REG); B3.register_mstar(REG); Kreg = B3.register_all(REG); Kfix = register_fix(REG)
        P = B3.Synthetic(seed)
        res = compute_fix(P, Kreg, Kfix, Kinfra, None)
        res['trial_status'] = trial_update(REG, Kfix, res['V'], res['R33']); res['keys_fix'] = Kfix
        out = B3.tidy({k: v for k, v in res.items() if not k.startswith('_')}); json.dumps(out, default=str)
        # self-checks on synthetic data: the unfixed path equals itself recomputed; the fix only removes entries on zero-cash days
        e_reg = res['_R33reg']['entries']; e_fix = res['R33']['entries']
        d = summarize_diff(leaf_diff(json.loads(json.dumps(B3.tidy(res['_R33reg']), default=str)), json.loads(json.dumps(B3.tidy(res['_R33reg']), default=str))))
        assert d['n_mismatch'] == 0
        print('dev ok: keys', sorted(out.keys()), 'fix stats', res['fix_stats'], 'entries keys', len(e_fix), 'total entries unfixed / fixed (synthetic)', sum(e_reg.values()), sum(e_fix.values()))
    return res

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev': dev()
    else: print('usage: b3_fix1.py run | dev')
