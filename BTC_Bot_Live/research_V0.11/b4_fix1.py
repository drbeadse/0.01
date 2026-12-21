"""research_V0.11 batch B4, fix round 1 (PREREG 2.14): B4.2's sleeve-level metrics on the sleeve's own money.

Bug (found by batch B4 itself after the registered run, before any report was written): run_b42 measured the sleeve's CAGR, MaxDD and
CVaR (the 'sleeve CAGR cost' and 'sleeve MaxDD cut' of the decision rule, and the sleeve columns of the tables) on the time-weighted index
with flows taken out. That index is the coded rule's own drawdown measure (app/loop.py::hv_limits), and it stays the breach trigger. But
as a performance measure it compares the policies on different capital: a paused sleeve sends its free cash to the core, so its index
tracks the open lots alone (fully invested), while the no-pause sleeve's index includes its idle cash. The registered numbers therefore
show the limits as raising the sleeve's CAGR by up to 20 points and deepening its MaxDD from -19% to -62%, which measures the cash sweep,
not the limits. Fix: the sleeve's own money S_d = V_d + the cumulative (released - returned) cash, i.e. the released cash counted at 0
return and the core's return on it left out (that return is the account-level effect, measured separately as the PREREG asks: 'the
sleeve P&L forgone minus the core's return on the released cash'). Without flows S = V, so the no-pause sleeve is unchanged.

Everything else is the registered code: run_b42 is taken from b4_core.py (unchanged, SHA-256 31eb2097037a...) by source and only the
sleeve-return function is replaced (asserted to occur once). All four B4.2 trials are rerun as counted F-SLEEVE / descriptive variants
(2.9), registered before anything is computed; the account-level numbers, the family tests and the crash-buy shadow are recomputed and
compared leaf by leaf with out/B4/B4.json (they must be identical except the F-SLEEVE DSR, whose N grows with the 4 new registrations);
S3 is read again, so one more vault_open is counted. Output: out/B4/B4_fix1.json, out/B4/b42_daily_fix1.csv."""
import os, sys
if __name__ == '__main__': os.environ.setdefault('OMP_NUM_THREADS', '1')
import json, time, inspect
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_engine as LE
import b4_core as B4

OLD = "    def sleeve_ret(Dd):\n        return (Dd.idx / Dd.idx.shift(1)).dropna() - 1\n"
NEW = ("    def sleeve_ret(Dd):\n"
       "        S = Dd.V + (Dd.outflow - Dd.inflow).cumsum()     # fix round 1: the sleeve's own money (released cash at 0 return)\n"
       "        return (S / S.shift(1)).dropna() - 1\n")
REGISTERED_B4CORE = '31eb2097037a'

def make_fixed():
    src = inspect.getsource(B4.run_b42)
    if src.count(OLD) != 1: raise RuntimeError('run_b42 pattern count != 1')
    src = src.replace(OLD, NEW).replace('def run_b42(', 'def run_b42_fix1(')
    exec(compile(src, 'run_b42_fix1', 'exec'), B4.__dict__)
    return B4.run_b42_fix1

def leaves(x, p=''):
    if isinstance(x, dict):
        for k, v in x.items(): yield from leaves(v, f'{p}/{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from leaves(v, f'{p}[{i}]')
    else: yield p, x

def compare_json(a, b, skip=()):
    da = dict(leaves(a)); db = dict(leaves(b)); diff = []; mx = 0.
    for k in sorted(set(da) | set(db)):
        if any(s in k for s in skip): continue
        x, y = da.get(k, '<missing>'), db.get(k, '<missing>')
        if isinstance(x, (int, float)) and isinstance(y, (int, float)) and not isinstance(x, bool) and not isinstance(y, bool):
            d = abs(float(x) - float(y)); mx = max(mx, d)
            if d > 1e-12: diff.append((k, x, y))
        elif x != y: diff.append((k, x, y))
    return dict(n_leaves=len(set(da) | set(db)), n_diff=len(diff), max_abs=mx, first=[list(d) for d in diff[:20]])

def verdicts_b42(R42, FS):
    """the B4.2 part of b4_core.verdicts (same rules)"""
    V = {}
    d85 = R42['decision'][(85., 'f0')]
    keep_b = all(d85['b'][w]['ok'] for w in ('S1', 'S2'))
    V['B4.2-b'] = dict(status='keep the coded limits' if keep_b else 'coded limits do not meet the keep criterion', keep=keep_b, decision=d85['b'], strike_rule=R42['strike_rule'])
    ce = {fk: R42['cells'][(85., fk)] for fk in ('f0', 'f25')}
    own_e = all(ce[fk][w]['cmp']['e_vs_none']['own_ok'] for fk in ('f0', 'f25') for w in ('S1', 'S2'))
    fo = FS['arms']['B4.2-e']; pbs = FS['pbo'].get('pbo'); pbs_ok = pbs is not None and pbs < .25
    st = 'failed' if (not own_e or str(fo['status']).startswith('not met') or not fo['dsr_ok'] or (pbs is not None and not pbs_ok)) else ('passed' if fo['status'] == 'met' else 'pending')
    V['B4.2-e'] = dict(own_ok=own_e, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo=pbs, status=st, keep_b=keep_b,
                       failed_conditions={f'85|{fk}|{w}': [k for k, v in ce[fk][w]['cmp']['e_vs_none']['cond'].items() if v is False] for fk in ('f0', 'f25') for w in ('S1', 'S2')})
    co = R42['cells'][(85., 'f0')]; own_o = all(co[w]['cmp']['off_vs_b']['own_ok'] for w in ('S1', 'S2')); fo = FS['arms']['B4.2-off']
    st = 'failed' if (not own_o or str(fo['status']).startswith('not met') or not fo['dsr_ok'] or (pbs is not None and not pbs_ok)) else ('passed' if fo['status'] == 'met' else 'pending')
    V['B4.2-off'] = dict(own_ok=own_o, family=fo['status'], dsr_ok=fo['dsr_ok'], pbo=pbs, status=st, sleeve_earns_risk=all(co[w]['cmp']['off_vs_b']['sleeve_earns_risk'] for w in ('S1', 'S2')),
                         failed_conditions={w: [k for k, v in co[w]['cmp']['off_vs_b']['cond'].items() if not v] for w in ('S1', 'S2')})
    V['B4.2-crashbuy-shadow'] = dict(status='ran', note='descriptive replay (no pass rule)')
    return V

def main():
    t0 = time.time(); B4.LOGF = os.path.join(B4.OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); B4.log('fix round 1 start; PREREG', prereg[:16])
    h = lib.sha256_file(os.path.join(HERE, 'b4_core.py'))
    if not h.startswith(REGISTERED_B4CORE): raise RuntimeError('b4_core.py differs from the registered file')
    o = json.load(open(os.path.join(B4.OUTD, 'B4.json')))
    REG = lib.register(); Kinf = o['key_infra']; REG.require(Kinf)
    for a in ('B4.2-b', 'B4.2-e', 'B4.2-off', 'B4.2-crashbuy-shadow'): REG.require(o['keys'][a])
    if any('fix round 1 rerun' in r.get('name', '') and r.get('name', '').startswith('B4.2') for r in REG.T.rows()): raise SystemExit('fix round 1 already registered')
    files = B4.code_files() + [os.path.join(HERE, 'b4_fix1.py')]; K2 = {}
    for arm, entry, hyp, fam, kind in B4.ARMS:
        if not arm.startswith('B4.2'): continue
        K2[arm] = REG.register(fam, f'{arm} {hyp}: batch B4 fix round 1 rerun (sleeve metrics on the sleeve\'s own money)', dict(B4.arm_config(arm, entry), fix='fix1 sleeve money'),
                               ('2016-01-01', '2026-12-08'), files, kind='variant', note='fix round 1 rerun (2.14): sleeve metrics on the sleeve\'s own money')
    B4.log('fix round 1: registered', len(K2), 'variant trials')
    run_b42_fix1 = make_fixed()
    P = B4.Real(); sig_hat, sw = lib.sigma_hat(P.close, key=Kinf)
    HI = B4.harvest_inputs_live(P.I, {'f0': 0., 'f25': .0025}); B4.log('fix round 1: B4.2 inputs rebuilt')
    R42 = run_b42_fix1(P, K2, Kinf, HI, sig_hat); B4.log('fix round 1: B4.2 rerun done')
    FS = B4.family_sleeve(R42, K2['B4.2-e']); B4.log('fix round 1: F-SLEEVE recomputed')
    V = verdicts_b42(R42, FS)
    REG.vault_open('B4 fix round 1')
    tR = B4.tidy({k: v for k, v in R42.items() if not k.startswith('_')}); tF = B4.tidy(FS)
    chk = dict(R42_except_sleeve_metrics=compare_json(o['R42'], tR, skip=('/sleeve/', '/decision/')),
               R42_sleeve_metrics_and_decision=compare_json({k: o['R42'][k] for k in ('decision',)}, {k: tR[k] for k in ('decision',)}),
               FS_except_dsr=compare_json(o['FS'], tF, skip=('dsr',)), FS_dsr=compare_json({k: v for k, v in o['FS'].items() if k == 'dsr_N'}, {k: v for k, v in tF.items() if k == 'dsr_N'}))
    status = {}
    for arm, k in K2.items():
        v = V[arm]; sr, n = B4.arm_sr_n(arm, None, R42, None, None, None); sr = float(sr) if sr is not None and np.isfinite(sr) else None
        REG.update(k, 'ran', sr=sr, n=n)
        if v['status'] in ('passed', 'failed'): REG.update(k, v['status'], sr=sr, n=n, note='fix round 1 rerun')
        status[arm] = dict(status=v['status'], sr=sr, n=n, key=k)
    rows = {}
    for (C, fk, nm), s in R42['_sims'].items():
        D = s['D']; rows[f'{int(C)}|{fk}|{nm}|sleeve_money'] = D.V + (D.outflow - D.inflow).cumsum(); rows[f'{int(C)}|{fk}|{nm}|inflow'] = D.inflow; rows[f'{int(C)}|{fk}|{nm}|outflow'] = D.outflow
    pd.concat(rows, axis=1).to_csv(os.path.join(B4.OUTD, 'b42_daily_fix1.csv'), float_format='%.10g')
    out = dict(R42=tR, FS=tF, V=B4.tidy(V), identity_checks=chk, keys=K2, trial_status=status, prereg_sha256=prereg, prereg_after=lib.check_prereg(), b4_core_sha256=h,
               code_sha256={'b4_fix1.py': lib.sha256_file(os.path.join(HERE, 'b4_fix1.py'))}, run_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), elapsed_s=time.time() - t0,
               fix='sleeve CAGR, MaxDD and CVaR of B4.2 on the sleeve\'s own money S = V + cumulative (released - returned) cash; the breach trigger keeps the coded time-weighted index')
    with open(os.path.join(B4.OUTD, 'B4_fix1.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    B4.log('fix round 1 done', round(time.time() - t0), 's')

if __name__ == '__main__':
    main()
