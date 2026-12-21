"""research_V0.11 batch D2, fix round 1 (findings of the adversarial verifier on the first D2 report). Decides nothing; no registered
number, verdict or interpretation is re-chosen. b_D2.py is imported read-only (its hash enters the key); nothing in it is edited.

F1  2.6 MINIMUM-ORDER VARIANT (counted variant 'D2-minorder', family deterministic, kind variant). PREREG 2.6: at 1,000 USD the fixed
    lot is the default and the hook result (the price-dependent minimum) is reported; at 85 and 250 USD the price-dependent minimum is
    the default and the fixed lot is the reported variant. The registered run used the defaults only. Here every D2 arm (D2.1, D2.2
    part 1 and the 5-year windows, D2.3, D2.4 with its pw-block variant, D2.5) is rerun with b_D2's own functions and the other rule
    of 2.6: the price-dependent minimum at 1,000 USD (D2.1, D2.5) and the fixed 10 USD minimum at 85 and 85 + 25 USD. Reported: the
    max abs difference of the daily value and the ledger row counts of every full-span run against the registered rule (both run here
    under this key), every arm number against out/D2/D2.json (max abs difference over all numeric fields, and which fields differ),
    the D2.2 window rows against out/D2/D2_2_windows.csv, and the arm decisions under the variant. The exact-engine calibration
    (D-D2-9) is not rerun (it is a check of the kernel, not an arm).
F4  STATUS LINES of the two D2 infrastructure keys that were registered but never set to 'ran': the development neutral checks
    (b128ce005e35997d, run before the first attempt; code in b_D2_diag.py, DEV_NEUTRAL) and the benchmark runs of the registered run
    (f487d8b6ab5fd3cc, 2026-12-17 11:50-11:54 UTC).
Writes out/D2/D2_fix1.json and out/D2/run_log_fix1.txt. No S3 value is read: every run is cut at its window end (by 2025-12-08) and
the CEX.IO quotes are read to 2025-12-08 23:59, as in the registered run. At most 2 numba threads, one process. No download.
"""
import os, sys, json, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib, lib_engine as LE
import b_D2 as D2

OUTD = D2.OUTD
DEV_KEY = 'b128ce005e35997d6460c43a27fc660ff9f7a1e7215863a95e81355d444c3404'

def log(*a):
    msg = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a); print(msg, flush=True)
    with open(os.path.join(OUTD, 'run_log_fix1.txt'), 'a') as f: f.write(msg + '\n')

def swapped(capital):
    """the other minimum-order rule of 2.6: fixed 10 USD below 1,000 USD, price-dependent at 1,000 USD"""
    return 'fixed' if capital < 1000 else 'price'

_RUN = D2.run_eng
def run_swapped(key, start, end, capital, deps=(), share=1., drift=False, ex='cex0', min_rule='auto'):
    assert min_rule == 'auto'
    return _RUN(key, start, end, capital, deps=deps, share=share, drift=drift, ex=ex, min_rule=swapped(capital))

def leaves(x, path=''):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, f'{path}/{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from leaves(v, f'{path}[{i}]')
    else: yield path, x

def deep_diff(a, b):
    """max abs difference over the numeric leaves of two jsonable structures with the same layout; paths that differ"""
    A = dict(leaves(a)); B = dict(leaves(b)); mx = 0.; diff = []; n = 0
    for p in sorted(set(A) | set(B)):
        x, y = A.get(p), B.get(p)
        if isinstance(x, bool) or isinstance(y, bool) or isinstance(x, str) or isinstance(y, str) or x is None or y is None:
            if x != y: diff.append((p, x, y))
            continue
        n += 1; d = abs(float(x) - float(y))
        if d > 0: diff.append((p, x, y)); mx = max(mx, d)
    return dict(numeric_fields=n, max_abs_diff=mx, n_differ=len(diff), differ=[dict(path=p, registered=x, variant=y) for p, x, y in diff[:400]])

def main():
    os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    log('D2 fix round 1 start; PREREG', prereg[:16])
    REG = lib.register(); J = json.load(open(os.path.join(OUTD, 'D2.json')))
    files = D2.code_files() + [os.path.abspath(__file__)]
    Kv = REG.register('deterministic', 'D2-minorder gap_after_tax_goal_by_rule_type-H1/-H3/-H5, deposits_custody_tax-H5, out_of_box-H7: every D2 arm with the other '
                      'minimum-order rule of 2.6 (price-dependent at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD); fix round 1; decides nothing',
                      dict(batch='D2', fix='round 1', purpose='2.6 minimum-order variant of every D2 arm, with the registered-rule full-span runs as reference',
                           prereg=prereg, sizes=D2.SIZES, rule={'85': 'fixed', '85+25': 'fixed', '1000': 'price'}), (D2.START, D2.END), files, kind='variant',
                      note='2.6 minimum-order variant, decides nothing')
    log('registered variant', Kv[:16])
    close = LE.engine_close(end=D2.END)
    # ---- full-span paths: registered rule vs swapped rule (every full-span configuration of D2.1-D2.5)
    paths = {}
    for nm, (cap, mo) in D2.SIZES.items():
        deps = D2.deps_for(D2.START, D2.END, mo)
        for var, share, drift in (('V7ns', 1., False), ('v7z', 0., False), ('V7ns+absorb', 1., True), ('v7z+absorb', 0., True)):
            if nm == '1000' and var != 'V7ns': continue           # 1,000 USD enters D2.1 and D2.5 only (V7ns)
            a = _RUN(Kv, D2.START, D2.END, cap, deps=deps, share=share, drift=drift)
            b = _RUN(Kv, D2.START, D2.END, cap, deps=deps, share=share, drift=drift, min_rule=swapped(cap))
            va, vb = a['days'].value, b['days'].value
            same_idx = bool(va.index.equals(vb.index))
            La, Lb = a['L'], b['L']; led_eq = bool(len(La) == len(Lb) and np.array_equal(La[['t', 'side']].values, Lb[['t', 'side']].values)
                                                   and np.allclose(La[['price', 'btc']].values, Lb[['price', 'btc']].values, rtol=0, atol=0))
            paths[f'{nm}|{var}'] = dict(registered_rule=LE.min_rule_X(cap, 'auto'), variant_rule=swapped(cap), same_days=same_idx,
                                        max_abs_diff_value=float(np.max(np.abs(va.values - vb.values))) if same_idx else None,
                                        ledger_rows=[int(len(La)), int(len(Lb))], ledger_equal=led_eq,
                                        first_diff_day=(str(va.index[np.argmax(np.abs(va.values - vb.values) > 0)].date())
                                                        if same_idx and np.any(np.abs(va.values - vb.values) > 0) else None))
    log('full-span path comparisons', {k: v['max_abs_diff_value'] for k, v in paths.items()}, round(time.time() - t0), 's')
    # ---- every arm with the swapped rule (b_D2's own functions; run_eng and log redirected)
    D2.run_eng = run_swapped; D2.log = log
    R = D2.full_runs(Kv, close); log('variant ledgers built', round(time.time() - t0), 's')
    A21 = D2.run_d21(R); log('D2.1 variant done', round(time.time() - t0), 's')
    A22, W22 = D2.run_d22(R, {}, Kv, close); log('D2.2 variant done', round(time.time() - t0), 's')
    A23 = D2.run_d23(R, Kv, close); log('D2.3 variant done', round(time.time() - t0), 's')
    A24 = D2.run_d24(R, {}, Kv, close); log('D2.4 variant done', round(time.time() - t0), 's')
    A25 = D2.run_d25(R); log('D2.5 variant done', round(time.time() - t0), 's')
    D2.run_eng = _RUN
    V = D2.jsonable(dict(D21=A21, D22=A22, D23=A23, D24=A24, D25=A25))
    json.dump(V, open(os.path.join(OUTD, 'D2_fix1_variant_raw.json'), 'w'))          # saved before the comparisons (removed at the end)
    W22.to_csv(os.path.join(OUTD, 'D2_fix1_minorder_windows.csv'), index=False)
    cmp_ = {}
    for arm in ('D21', 'D22', 'D23', 'D24', 'D25'):
        cmp_[arm] = deep_diff(J[arm], V[arm])
        if arm in ('D21', 'D25'):    # per ledger size
            for nm in ('85', '85+25', '1000'):
                cmp_[f'{arm}|{nm}'] = deep_diff(J[arm]['cells'][nm] if arm == 'D21' else J[arm][nm], V[arm]['cells'][nm] if arm == 'D21' else V[arm][nm])
    # D2.2 window rows
    W0 = pd.read_csv(os.path.join(OUTD, 'D2_2_windows.csv'))
    W1 = W22.copy(); W1['start'] = W1['start'].astype(str); W1['end'] = W1['end'].astype(str)
    num = [c for c in W0.columns if c in W1.columns and pd.api.types.is_numeric_dtype(W0[c]) and pd.api.types.is_numeric_dtype(W1[c])]
    a0 = W0[num].to_numpy(float); a1 = W1[num].to_numpy(float)
    eq = np.isclose(a0, a1, rtol=1e-12, atol=1e-9, equal_nan=True) | (np.isinf(a0) & np.isinf(a1) & (np.sign(a0) == np.sign(a1)))
    rows_diff = ~eq.all(axis=1)
    fin = np.isfinite(a0) & np.isfinite(a1)
    wcmp = dict(rows=int(len(W0)), rows_differ=int(rows_diff.sum()),
                rows_differ_by_deposit={str(int(m)): int(rows_diff[(W0.monthly == m).values].sum()) for m in (0., 25.)},
                starts_differ=sorted(set(W0.start[rows_diff].astype(str).str[:7])),
                pre_v_rel_diff_max=float(np.nanmax(np.abs(W1.pre_v.values / W0.pre_v.values - 1.))),
                max_abs_diff_finite=float(np.max(np.abs(np.where(fin, a0 - a1, 0.)))))
    dec = dict(D21={m: dict(listed_rules=A21['decision'][m]['listed_rules'], met=A21['decision'][m]['met']) for m in ('HIFO', 'TAXMIN')},
               D22_flag=A22['flag_tstar_below_50_never_sold'], D24_met_all_cells=A24['met_all_cells'], D24_met_note_cell=A24['met_note_cell'],
               D24_pw_met={k: c['decision']['met'] for k, c in A24['pw_variant']['cells'].items()} if A24['pw_variant'] else None)
    reg_dec = dict(D21={m: dict(listed_rules=J['D21']['decision'][m]['listed_rules'], met=J['D21']['decision'][m]['met']) for m in ('HIFO', 'TAXMIN')},
                   D22_flag=J['D22']['flag_tstar_below_50_never_sold'], D24_met_all_cells=J['D24']['met_all_cells'], D24_met_note_cell=J['D24']['met_note_cell'],
                   D24_pw_met={k: c['decision']['met'] for k, c in J['D24']['pw_variant']['cells'].items()} if J['D24']['pw_variant'] else None)
    # ---- F4: status lines of the two infrastructure keys
    REG.update(DEV_KEY, 'ran', note='status line added in fix round 1 (verifier finding 4): the development neutral checks ran on 2026-12-17 before the first '
               'registered attempt (code: b_D2_diag.py, DEV_NEUTRAL); only differences and run times were printed')
    REG.update(J['key_infra'], 'ran', note='status line added in fix round 1 (verifier finding 4): the benchmark runs, ledgers, bootstrap inputs and exact-engine '
               'calibration of the registered run (2026-12-17 11:50-11:54 UTC)')
    n_runs = len(paths) * 2 + len(D2.SIZES) + 6 + len(D2.D22_STARTS) * 2
    REG.update(Kv, 'ran', n=n_runs, note='2.6 minimum-order variant of every D2 arm, decides nothing')
    res = dict(prereg_sha256=prereg, key_variant=Kv, key_dev=DEV_KEY, key_infra=J['key_infra'], paths=paths, compare=cmp_, windows=wcmp,
               decisions_variant=dec, decisions_registered=reg_dec, variant=V, n_engine_runs=n_runs, elapsed_s=time.time() - t0)
    res['prereg_after'] = lib.check_prereg()
    json.dump(D2.jsonable(res), open(os.path.join(OUTD, 'D2_fix1.json'), 'w'), indent=1)
    os.remove(os.path.join(OUTD, 'D2_fix1_variant_raw.json'))
    log('D2 fix round 1 done', round(time.time() - t0), 's')
    return res

if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    main()
