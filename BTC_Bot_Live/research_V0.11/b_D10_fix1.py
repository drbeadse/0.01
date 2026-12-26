"""research_V0.11 batch D10, fix round 1 (verification round 1, PREREG 2.14): descriptive diagnostics that decide nothing.
Run once, after the registered D10 runs. D10.4's reference-robustness fix is a counted rerun of b_D10.py (D-D10-18), not this file.
b_D10.py, guards_ref_d10.py and lib*.py are not changed by this file. Fixed before its real run (2.13); the code was first run on a
synthetic per-check series under a throw-away register (`python3 b_D10_fix1.py dev`), which reads no outcome data.

D-D10-19 (finding 4, D10.2). The H4V burn-rate pager (guards_ref_d10.Episodes.burn) computes a window's bad-check share over the checks that
  exist, so at the start of a run a 1-hour or 6-hour window holds only a few checks. Two figures are reported beside the D10.2 verdict, on
  the pre-registered pool (replay 2025-07-01..2025-12-08 + held-out machine seeds) and on the fit pool:
  (a) start-of-run share: the share of H4V's false SLO_track pages whose first check lies within 3,600 s of the run's first check (also
      within 6 h), with the runs' length (checks, hours);
  (b) padded windows: the same H4V rule with every burn window padded to its full length, the time before the run's first check
      counted as good checks at the run's median check spacing (virtual checks prepended; they never alert and are dropped from the
      episodes). False alerts per account-week, classified by the gap study's oracle as registered (classify_machine). Every other
      invariant keeps its frozen rule, as registered. The registered verdict is not changed by these figures: they only say how much of
      H4V's excess comes from the start-of-run effect.
D-D10-20 (finding 5, register). D10.2, D10.3 and D10.6's 'ran' and 'passed'/'failed' lines carry no n. The register is append-only and
  trials.Trials.add() writes no second line with the same key and status, so the observation counts are stated in RESULTS_D10.md's trial
  table, computed here from D10.json (nothing is recomputed on data):
  D10.2 n = the pre-registered pool's replay chunks and held-out machine runs, their checks and account-weeks;
  D10.3 n = the injected faults (7 kinds x the fills of 2017-08-17..2025-12-08, at the three sizes), plus S3's;
  D10.6 n = the decision days of 2024-01-01..2026-12-08 x the three sizes x the warm-ups compared (4, plus the full-path check).
One infrastructure registration for this round (family 'infrastructure', kind 'research': decides nothing)."""
import os, sys, json, time, glob
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'): os.environ[_v] = '1'
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import lib
import guards_ref_d10 as G
import b_D10 as X

OUTD = X.OUTD
NAME_FIX = 'batch D10 fix round 1: D10.2 start-of-run and padded burn-window diagnostics, register observation counts (findings 4, 5); decides nothing'


def fix_files(): return [os.path.join(HERE, f) for f in ('b_D10_fix1.py', 'b_D10.py', 'guards_ref_d10.py', 'lib.py')]


def burn_padded(rows, keys, budget, p=G.FROZEN, name='slo', pages=G.BURN_PAGES):
    """G.Episodes.burn with every window padded to its full length: virtual good checks before the run's first check at its median
    spacing (D-D10-19 b). The real checks' share is computed over the real + virtual checks in the window; virtual checks never alert."""
    if not rows: return []
    t = np.array([r['t'] for r in rows], float); bad = np.array([bool(G.l0(r, p) & set(keys)) for r in rows], float)
    dt = float(np.median(np.diff(t))) if len(t) > 1 else 10.
    dt = dt if dt > 0 else 10.
    Lmax = max(L for L, _, _ in pages)
    nv = int(np.ceil(Lmax / dt)) + 1
    tv = t[0] - dt * np.arange(nv, 0, -1)
    T = np.r_[tv, t]; B = np.r_[np.zeros(nv), bad]
    cb = np.r_[0., np.cumsum(B)]; n = len(T); on = np.zeros(n, bool); i1 = np.arange(1, n + 1)
    for (L, S, rate) in pages:
        thr = rate * budget - 1e-12
        jl = np.searchsorted(T, T - L, side='right'); js = np.searchsorted(T, T - S, side='right')
        fl = (cb[i1] - cb[jl]) / np.maximum(i1 - jl, 1); fs = (cb[i1] - cb[js]) / np.maximum(i1 - js, 1)
        on |= (fl >= thr) & (fs >= thr)
    on = on[nv:]
    ep = []; o = None
    for i in range(len(t)):
        if on[i] and o is None: o = t[i]
        elif not on[i] and o is not None: ep.append((name, o, t[i])); o = None
    if o is not None: ep.append((name, o, t[-1]))
    return ep


def h4v_padded(rows, p=G.FROZEN, exclude=('I7a',)):
    ep = G.Episodes.frozen(rows, p, exclude, skip=G.SLO_TRACK + G.SLO_DATA)
    ep += burn_padded(rows, G.SLO_TRACK, G.BUDGET['track'], p, 'SLO_track')
    ep += burn_padded(rows, G.SLO_DATA, G.BUDGET['data'], p, 'SLO_data')
    return ep


def pool_diag(runs_replay, runs_machine):
    """(a) start-of-run share of H4V's false SLO_track pages; (b) false alerts per account-week under padded windows; and the registered
    H4V and frozen counts recomputed on the same runs as a reproduction check"""
    out = dict(registered={}, padded={}, start=dict())
    # replay
    for pol, fn in (('frozen', G.Episodes.frozen), ('h4v', G.Episodes.h4v), ('h4v_padded', h4v_padded)):
        fa = 0; wk = 0.; by = {}
        for rows in runs_replay:
            if not rows: continue
            eps = fn(rows); fa += len(eps); wk += (rows[-1]['t'] - rows[0]['t'] + 60.) / (7 * 86400)
            for k, a, b in eps: by[k] = by.get(k, 0) + 1
        fam = 0; wkm = 0.; bym = {}
        for run in runs_machine:
            rows = run['rows']; eps = fn(rows); cl = G.classify_machine(run, eps)
            fam += sum(1 for e in cl if not e['true']); wkm += (run['t1'] - run['t0']) / (7 * 86400)
            for e in cl:
                if not e['true']: bym[e['inv']] = bym.get(e['inv'], 0) + 1
        out['registered' if pol != 'h4v_padded' else 'padded'][pol] = dict(replay=dict(false=fa, weeks=wk, by=by), machine=dict(false=fam, weeks=wkm, by=bym),
                                                                              pooled=dict(false=fa + fam, weeks=wk + wkm, per_week=(fa + fam) / (wk + wkm) if (wk + wkm) else None))
    # (a) start of run: H4V's false SLO_track pages in the machine runs (and the replay)
    st = dict(machine_false_track=0, within_1h=0, within_6h=0, replay_false_track=0, replay_within_1h=0)
    n_chk = []; hrs = []
    for run in runs_machine:
        rows = run['rows']
        if not rows: continue
        n_chk.append(len(rows)); hrs.append((rows[-1]['t'] - rows[0]['t']) / 3600.)
        eps = G.Episodes.h4v(rows); cl = G.classify_machine(run, eps)
        for e in cl:
            if e['true'] or e['inv'] != 'SLO_track': continue
            st['machine_false_track'] += 1; d0 = e['t0'] - rows[0]['t']
            st['within_1h'] += int(d0 < 3600.); st['within_6h'] += int(d0 < 6 * 3600.)
    for rows in runs_replay:
        if not rows: continue
        for k, a, b in G.Episodes.h4v(rows):
            if k != 'SLO_track': continue
            st['replay_false_track'] += 1; st['replay_within_1h'] += int(a - rows[0]['t'] < 3600.)
    st['share_within_1h'] = st['within_1h'] / st['machine_false_track'] if st['machine_false_track'] else None
    st['share_within_6h'] = st['within_6h'] / st['machine_false_track'] if st['machine_false_track'] else None
    st['machine_runs'] = len(n_chk); st['median_checks'] = float(np.median(n_chk)) if n_chk else None; st['median_hours'] = float(np.median(hrs)) if hrs else None
    st['share_runs_under_1h'] = float(np.mean(np.array(hrs) < 1.)) if hrs else None
    st['replay_chunks'] = sum(1 for r in runs_replay if r); st['replay_checks'] = sum(len(r) for r in runs_replay)
    st['machine_checks'] = int(sum(n_chk))
    out['start'] = st
    return out


def load_pools():
    GAP = X.GAP
    rp = sorted(glob.glob(os.path.join(GAP, 'out_rp', 'is0_*.pkl')))
    rp_rows = {os.path.basename(p): X.replay_rows(X.gap_load(p)) for p in rp}
    held = [r for k, r in rp_rows.items() if k >= 'is0_2025-07-01']; fit = [r for k, r in rp_rows.items() if k < 'is0_2025-07-01']
    mach_ho = []; mach_is = []
    for f in ('f0', 'f10', 'f25', 'f25btc'):
        mach_ho += X.gap_load(os.path.join(GAP, 'out_m', f'ho_{f}.pkl'))['runs']; mach_is += X.gap_load(os.path.join(GAP, 'out_m', f'tune_{f}.pkl'))['runs']
    return held, fit, mach_ho, mach_is


def obs_counts(d):
    """D-D10-20: observation counts of the register lines without n, from D10.json (no computation on data)"""
    out = {}
    p = d['D102']['prereg_pool']
    out['D10.2'] = dict(replay_chunks=len(d['D102']['files']['replay_held']), machine_runs=d['D102']['files']['machine_held_runs'],
                        account_weeks=p['h4v']['pooled']['weeks'], primary_fault_runs=sum(1 for v in d['D102']['catalogue']['per_fault'].values() if v is not None),
                        injected_decisions=sum(v['n'] for v in d['D102']['decisions']['agg'].values()))
    x = d['D103']; inj = 0; inj_s3 = 0; fills = {}
    for c in ('85.0', '250.0', '1000.0'):
        m = x[c]['main']; fills[c] = m['n_fills']
        inj += sum(v.get('n', 0) or 0 for v in m['faults'].values())
        inj_s3 += sum(v.get('n', 0) or 0 for v in (m.get('faults_s3') or {}).values())
    out['D10.3'] = dict(injections_main=inj, injections_s3=inj_s3, fills=fills, clean_ledgers=3)
    y = d['D106']; days = y['W100']['runs']['85.0']['days']
    out['D10.6'] = dict(days=days, sizes=3, warmups=4, runs=3 * 5, day_comparisons=days * 3 * 4)
    return out


def main(dev=False):
    t0 = time.time()
    prereg = lib.check_prereg()
    if dev:
        rng = np.random.default_rng(1)
        def mk(n, t00):
            rows = []
            for i in range(n):
                r = {k: None for k in G.KEYS}; r.update(t=t00 + 10. * i, O4=(.001 if rng.random() < .02 else 0.), O4_typed=False, mode='live'); rows.append(r)
            return rows
        mach = [dict(rows=mk(int(rng.integers(50, 700)), 1e6 * j), t0=1e6 * j, t1=1e6 * j + 7000., sigs=[]) for j in range(20)]
        rep = [mk(500, 5e8)]
        with lib.temp_register() as REG:
            k = REG.register('infrastructure', NAME_FIX, dict(batch='D10', purpose='fix round 1 (dev)', prereg=prereg), ('2024-09-30', '2025-12-08'), fix_files(), kind='research')
            R = pool_diag(rep, mach); REG.update(k, 'ran', note='dev')
        print(json.dumps(X.jsonable(R), indent=1)[:3000]); return
    REG = lib.register()
    if any(r.get('name', '') == NAME_FIX for r in REG.T.rows()): raise SystemExit('fix round 1 already registered: a rerun must be registered as a counted variant')
    k = REG.register('infrastructure', NAME_FIX, dict(batch='D10', purpose='fix round 1: D-D10-19, D-D10-20', prereg=prereg), ('2024-09-30', '2025-12-08'), fix_files(), kind='research')
    d = json.load(open(os.path.join(OUTD, 'D10.json')))
    held, fit, mach_ho, mach_is = load_pools()
    R = dict(prereg_sha256=prereg, key=k, code={os.path.basename(f): lib.sha256_file(f) for f in fix_files()})
    R['D102_prereg_pool'] = pool_diag(held, mach_ho); X.log('fix1 D10.2 pre-registered pool done', round(time.time() - t0))
    R['D102_fit_pool'] = pool_diag(fit, mach_is); X.log('fix1 D10.2 fit pool done', round(time.time() - t0))
    # reproduction of the registered pooled counts
    reg_p = d['D102']['prereg_pool']; reg_f = d['D102']['fit_pool']
    R['reproduction'] = dict(
        prereg=dict(frozen=(R['D102_prereg_pool']['registered']['frozen']['pooled']['false'], reg_p['frozen']['pooled']['false']),
                    h4v=(R['D102_prereg_pool']['registered']['h4v']['pooled']['false'], reg_p['h4v']['pooled']['false'])),
        fit=dict(frozen=(R['D102_fit_pool']['registered']['frozen']['pooled']['false'], reg_f['frozen']['pooled']['false']),
                 h4v=(R['D102_fit_pool']['registered']['h4v']['pooled']['false'], reg_f['h4v']['pooled']['false'])))
    R['reproduction']['all_equal'] = all(a == b for v in R['reproduction'].values() if isinstance(v, dict) for a, b in v.values())
    R['obs_counts'] = obs_counts(d)
    R['prereg_sha256_end'] = lib.check_prereg(); R['wall_s'] = round(time.time() - t0)
    pp = R['D102_prereg_pool']
    REG.update(k, 'ran', n=pp['start']['machine_runs'] + pp['start']['replay_chunks'],
               note=f"padded H4V {pp['padded']['h4v_padded']['pooled']['false']} false / {pp['padded']['h4v_padded']['pooled']['weeks']:.1f} wk; start-of-run share {pp['start']['share_within_1h']:.3f}; reproduction {R['reproduction']['all_equal']}")
    json.dump(X.jsonable(R), open(os.path.join(OUTD, 'D10_fix1.json'), 'w'), indent=1)
    X.log('fix1 done', R['wall_s'], 's; reproduction', R['reproduction']['all_equal'])


if __name__ == '__main__':
    X._LOG[0] = None if 'dev' in sys.argv else os.path.join(OUTD, 'run_log.txt')
    main(dev='dev' in sys.argv)
