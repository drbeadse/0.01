"""research_V0.11 batch B4, fix round 2 (adversarial verification of B4; PREREG 2.14). No simulation and no S3 number.

The verifier's eight findings (all minor) and what this script computes for them (RESULTS_B4.md, Verification log, items 3-10):
  (1) B4.4: the PL percentile never enters the frozen rule's 0.10 / 0.90 bands in S2. Input audit (outcome-free): per arm and window the
      days with the value percentile below 0.10 / above 0.90 (PL, PL+1y, VWAP and C9b-Mayer's own Mayer percentile), recomputed on prices
      cut at 2025-12-08 (every percentile is causal: expanding ranks, quarterly fits on earlier closes, an EWM); the cached daily targets E0
      of the registered B4.4 runs (cache/reduced_C9b*.pkl) compared day by day in S1 and S2; the registered S2 daily returns compared.
  (2) B4.2: no computation (report wording: the account-level table is the source of the owner's risk card).
  (3) F-SLEEVE: PREREG 2.8 runs SPA and StepM per window on the union of the family's members' days. The registered run (and fix round 1)
      ran them over B4.2's 3 cells only. Here B3's 22 member cells are rebuilt from out/B3 (as b4_core.b3_sleeve_cells_s2 already did for
      S2, now for S1 too) and B4.2's 3 cells from out/B4/b42_daily.csv (account values, 10 significant digits); each part is first checked
      against its own published gate (B3's with B3's seed against out/B3/B3_fix1.json; B4.2's with B4's seed against out/B4/B4_fix1.json),
      then SPA (b4_core.spa_p, with the T = 0 correction) and StepM run on the union with B4's family seed. B8.2's guard was not run
      (gated; out/B8/RESULTS_B8.md), so the family's run members are final.
  (4) lib_stats.spa with T = 0: B4 already corrects it (D-B4-8); nothing to compute.
  (5) Privacy: one sentence of b4_core.py's module docstring is reworded. This script checks that b4_core.py's syntax tree with every
      docstring removed hashes to the value of the registered file (SHA-256 31eb2097037a...), so the code is unchanged.
  (6) Start-day row: arm A's cap with and without the engine's 2014-01-01 row (b4_core.cap_A on out/B4/b41_daily_returns.csv), the B4.5
      (1) statistic without that row, and the spread of the hold Sharpe over the 1,000 permutations (out/B4/b45_permutations.csv).
  (7) LW block floor: B4.5 (1) at the registered block rule (lib's floor 5: a reproduction check) and at blocks 10 (the 2.8 bootstrap
      floor), 20 and 40. These are counted as 2 variant trials (F-CORECLAIM), registered before anything is computed.
  (8) Labels: no computation.
Output: out/B4/B4_fix2.json. Run once: python3 b4_fix2.py (python3 b4_fix2.py --dry skips the registration and the LW part,
writes no log line and puts its JSON in the scratch folder)."""
import os, sys
if __name__ == '__main__': os.environ.setdefault('OMP_NUM_THREADS', '1')
import json, time, ast, hashlib, pickle
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_stats as LS, lib_engine as LE
import b4_core as B4

REGISTERED_B4CORE_SHA = '31eb2097037a1095b981d18698c83a071d4cbf38f06bba8c52302ca9ef42eb97'
REGISTERED_B4CORE_AST = '56d4213a7f1ae8d2e74c9697a16d11a9aa1ab872665d586363ff7c7b8ae5afae'   # syntax tree without docstrings, of the registered file
END = lib.S2[1]
W = dict(S1=lib.S1, S2=lib.S2)
OUTD = B4.OUTD
B3_SEED_FAM = lib.seed_of(30)                     # b3_sleeves.SEED_FAM

def ast_no_doc(path):
    t = ast.parse(open(path, encoding='utf-8').read())
    for node in ast.walk(t):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body and isinstance(node.body[0], ast.Expr) \
                and isinstance(getattr(node.body[0], 'value', None), ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body[0] = ast.Pass()
    return hashlib.sha256(ast.dump(t).encode()).hexdigest()

def read_csv(name, sub='B4'):
    x = pd.read_csv(os.path.join(lib.OUT, sub, name), index_col=0); x.index = pd.to_datetime(x.index, utc=True)
    return x[x.index <= END]                      # nothing after S2 is used

# ===================================================================================================================== (1) B4.4 band audit
def b44_band_audit():
    I = LE.inputs()['I']; d = I['d']; d = d[d.index <= END]; close = d.close.astype(float)
    cm = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC'); cm = cm[cm.index <= END]
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < close.index[0]]; px = pd.concat([pre, close])
    vp = {}
    for nm, org in (('PL', '2009-01-03'), ('PL+1y', '2010-01-03')): vp[nm] = B4.pl_percentile(px, org)[0]
    vp['VWAP'] = B4.vwap_percentile(close, d.volume.astype(float))[0]
    M = LE.W7.V.M
    F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    vp['Mayer'] = M.value_percentile(F.assign(mvrv=np.nan))          # C9b's own value percentile (lib_engine.reduced_inputs, vp None)
    out = dict(bands={}, e0={}, returns={}, band_status_differs={})
    for nm, v in vp.items():
        v = pd.Series(v).astype(float); v.index = pd.DatetimeIndex(v.index); vp[nm] = v
        for w, (a, b) in W.items():
            x = v[(v.index >= a) & (v.index <= b)].dropna()
            out['bands'][f'{nm}|{w}'] = dict(days=int(len(x)), below_010=int((x < .10).sum()), above_090=int((x > .90).sum()), min=float(x.min()), max=float(x.max()))
    def status(v, idx): v = v.reindex(idx); return np.where(v < .10, -1, np.where(v > .90, 1, 0))
    E = {n: pickle.load(open(os.path.join(lib.CACHE, f'reduced_{n}.pkl'), 'rb'))['E0'] for n in ('C9b', 'C9b_PL', 'C9b_PLp1y', 'C9b_VWAP')}
    E = {n: e[e.index <= END] for n, e in E.items()}
    lab = {'C9b': 'Mayer', 'C9b_PL': 'PL', 'C9b_PLp1y': 'PL+1y', 'C9b_VWAP': 'VWAP'}
    for w, (a, b) in W.items():
        idx = E['C9b'].index[(E['C9b'].index >= a) & (E['C9b'].index <= b)]
        sm = status(vp['Mayer'], idx)
        for p, q in (('C9b_PL', 'C9b_PLp1y'), ('C9b_PL', 'C9b_VWAP'), ('C9b_PL', 'C9b'), ('C9b_VWAP', 'C9b'), ('C9b_PLp1y', 'C9b')):
            dd = (E[p].reindex(idx) - E[q].reindex(idx)).abs().values; nz = dd > 1e-12
            o = dict(days=int(len(idx)), days_differ=int(nz.sum()), max_abs=float(np.nanmax(dd)) if len(dd) else 0.)
            if q == 'C9b':
                sa = status(vp[lab[p]], idx)
                o.update(differ_and_mayer_in_band=int((nz & (sm != 0)).sum()), differ_and_arm_in_band=int((nz & (sa != 0)).sum()),
                         differ_with_neither_in_band=int((nz & (sm == 0) & (sa == 0)).sum()), mayer_band_days=int((sm != 0).sum()))
            out['e0'][f'{lab[p]} vs {lab[q]}|{w}'] = o
        out['band_status_differs'][f'PL vs PL+1y|{w}'] = int((status(vp['PL'], idx) != status(vp['PL+1y'], idx)).sum())
        out['band_status_differs'][f'PL vs VWAP|{w}'] = int((status(vp['PL'], idx) != status(vp['VWAP'], idx)).sum())
    r = read_csv('b44_daily_returns.csv'); r2 = r[(r.index >= lib.S2[0]) & (r.index <= END)]
    for p, q in (('PL', 'PL+1y'), ('PL', 'VWAP'), ('PL', 'Mayer'), ('VWAP', 'Mayer')):
        dd = (r2[p] - r2[q]).abs(); nz = dd[dd > 1e-12]
        out['returns'][f'{p} vs {q}|S2'] = dict(days=int(len(dd)), days_differ=int(len(nz)), first=str(nz.index[0].date()) if len(nz) else None,
                                                last=str(nz.index[-1].date()) if len(nz) else None, max_abs=float(dd.max()))
    return out

# ===================================================================================================================== (3) F-SLEEVE on the union
def b3_cells(w):
    """B3's 22 F-SLEEVE member cells (d_t) in window w, rebuilt from out/B3/*.csv exactly as b4_core.b3_sleeve_cells_s2 builds the S2 ones"""
    D = {}; ww = B4.W3[w]; wcut = B4.wcut; dser = B4.dser
    x = read_csv('b31_daily_returns.csv', 'B3')
    for a in ('B3.1-G1-M0', 'B3.1-G1-Mstar', 'B3.1-G2-M0', 'B3.1-G2-Mstar'):
        j = pd.concat([wcut(x[f'{a}|85|cex0'], ww).rename('a'), wcut(x['V7ns|85|cex0'], ww).rename('b')], axis=1).dropna(); D[f'{a}|85|cex0'] = pd.Series(dser(j.a.values, j.b.values), index=j.index)
    s = read_csv('b33_sleeve_daily_fix1.csv', 'B3')
    for fk, ex in (('f0', 'cex0'), ('f25', 'cex25')):
        bd = LE.bench('V7ns', 85., ex)['days']; bd = bd[bd.index <= END]; rc = bd.value.pct_change().dropna(); w_ = (bd.cash / bd.value).shift(1)
        acct = {}
        for g in ('none', 'A', 'B'):
            for sl in ('crashbuy', 'ladder'):
                rs = s[f'85|{fk}|{sl}|{g}'].reindex(rc.index).fillna(0.); acct[(sl, g)] = (rc + w_.reindex(rc.index).fillna(0.) * rs).dropna()
        for sl in ('crashbuy', 'ladder'):
            for g in ('A', 'B'):
                j = pd.concat([wcut(acct[(sl, g)], ww).rename('a'), wcut(acct[(sl, 'none')], ww).rename('b')], axis=1).dropna()
                D[f'B3.3-{sl}-{g}|85|{fk}'] = pd.Series(dser(j.a.values, j.b.values), index=j.index)
    z = read_csv('b34_sleeve_daily.csv', 'B3')
    for arm in ('delayed_stop', 'cooldown', 'dd_stop'):
        for sl in ('crashbuy', 'ladder'):
            for fk in ('f0', 'f25'):
                c = f'bitstamp|{w}|{fk}|{sl}|{arm}'
                if c not in z.columns: continue
                j = pd.concat([z[c].rename('a'), z[f'bitstamp|{w}|{fk}|{sl}|nostop'].rename('b')], axis=1).dropna(); j = wcut(j, ww)
                D[f'B3.4-{arm}|{sl}|{fk}'] = pd.Series(dser(j.a.values, j.b.values), index=j.index)
    return D

def b42_cells(w):
    """B4.2's 3 F-SLEEVE cells ((e) vs none at 85 USD f0 and f25, (off) vs (b) at 85 USD f0; account level), from out/B4/b42_daily.csv"""
    x = read_csv('b42_daily.csv'); ww = B4.W42[w]; D = {}
    def ra(C, fk, nm): s = x[f'{C}|{fk}|{nm}|account'].dropna(); return s.pct_change().dropna()
    for nm_a, nm_b, arm, fks in (('e', 'none', 'B4.2-e', ('f0', 'f25')), ('off', 'b', 'B4.2-off', ('f0',))):
        for fk in fks:
            j = pd.concat([B4.wcut(ra(85, fk, nm_a), ww).rename('a'), B4.wcut(ra(85, fk, nm_b), ww).rename('b')], axis=1).dropna()
            D[f'{arm}|85|{fk}'] = pd.Series(B4.dser(j.a.values, j.b.values), index=j.index)
    return D

def gate_of(cols, key, seed, corrected=True):
    D = B4.fam_matrix(cols)
    r = dict(cells=list(D.columns), days=int(D.shape[0]), first=str(D.index[0].date()), last=str(D.index[-1].date()))
    if corrected: sp = B4.spa_p(D.values, key, seed)
    else:
        s_ = LS.spa(D.values, B=B4.B_BOOT, seed=seed, key=key); sp = dict(p=s_['p'], p_lower=s_['p_lower'], p_upper=s_['p_upper'], T=s_['T'], block=s_['block'])
    r['spa'] = sp
    sm = LS.stepm(D, B=B4.B_BOOT, seed=seed, key=key); r['stepm'] = {n: dict(t=float(t), p_adj=float(p)) for n, t, p in zip(sm['names'], sm['t'], sm['p_adj'])}
    r['stepm_block'] = float(sm['block'])
    return r

def check_gate(mine, ref):
    """max abs difference of the SPA p-values, T and the StepM t / p_adj against a published gate"""
    dp = max(abs(mine['spa'][k] - ref['spa'][k]) for k in ('p', 'p_lower', 'p_upper'))
    dT = abs(mine['spa']['T'] - ref['spa']['T']); db = abs(mine['spa']['block'] - ref['spa']['block'])
    def dif(x, y):
        fx_, fy_ = (np.nan if x is None else float(x)), (np.nan if y is None else float(y))
        return 0. if (not np.isfinite(fx_) and not np.isfinite(fy_) and (np.isnan(fx_) == np.isnan(fy_))) else abs(fx_ - fy_)   # both undefined (a cell equal to its benchmark) = same
    dt = max(dif(mine['stepm'][n]['t'], ref['stepm'][n]['t']) for n in ref['stepm']); dpa = max(dif(mine['stepm'][n]['p_adj'], ref['stepm'][n]['p_adj']) for n in ref['stepm'])
    same_cells = sorted(mine['cells']) == sorted(ref['cells']) and mine['days'] == ref['days']
    return dict(same_cells_and_days=bool(same_cells), max_abs_spa_p=float(dp), abs_T=float(dT), abs_block=float(db), max_abs_stepm_t=float(dt), max_abs_stepm_p_adj=float(dpa))

def family_sleeve_union(key, fx):
    B3FS = json.load(open(os.path.join(lib.OUT, 'B3', 'B3_fix1.json')))['FS']
    out = dict(validation={}, windows={}, arms={})
    for w in ('S1', 'S2'):
        c3 = b3_cells(w); c4 = b42_cells(w)
        v3 = gate_of(c3, key, B3_SEED_FAM, corrected=False); v4 = gate_of(c4, key, B4.SEED_FAM)
        out['validation'][w] = dict(B3_cells_vs_B3_fix1=check_gate(v3, B3FS['windows'][w]), B42_cells_vs_B4_fix1=check_gate(v4, fx['FS']['windows'][w]))
        out['windows'][w] = gate_of({**c3, **c4}, key, B4.SEED_FAM)
    ok = {w: out['windows'][w]['spa']['p'] < .10 for w in ('S1', 'S2')}
    for a in ('B4.2-e', 'B4.2-off'):
        f1 = fx['FS']['arms'][a]
        st = 'met' if (f1['holm_lower'] < .05 and all(ok.values())) else ('not met (SPA gate)' if f1['holm_lower'] < .05 else 'not met')
        out['arms'][a] = dict(holm_final=f1['holm_lower'], spa_ok_union=bool(all(ok.values())), spa_ok_registered=f1['spa_ok'], status=st, status_fix1=f1['status'])
    out['b3_arms_holm'] = {a: dict(family_p_lower=x.get('family_p_lower'), status_B3=x.get('status')) for a, x in B3FS['arms'].items()}
    out['note'] = ("B8.2's guard was not run (gated; registered and archived, not counted in N: out/B8/RESULTS_B8.md), so F-SLEEVE's run members are "
                   "B3's 11 arms and B4.2's (e) and (off): Holm among them is final")
    return out

# ===================================================================================================================== (6) start-day row
def start_day(o):
    rv = read_csv('b41_daily_returns.csv')['V7ns|cex0'].dropna(); N = o['R41']['cap_A']['N']
    a = B4.cap_A(rv, N); b = B4.cap_A(rv[rv.index > lib.S1[0]], N)
    keep = ('cap', 'n', 'first', 't', 'sr_ann', 'sr_prior', 'sigma_ann')
    pm = pd.read_csv(os.path.join(OUTD, 'b45_permutations.csv'), index_col=0)
    row0 = float(rv.loc[lib.S1[0]]) if lib.S1[0] in rv.index else None
    # the permutation pipeline's hold Sharpe should not depend on the permutation (same multiset of daily returns) but does, because its
    # pct_change drops each path's first window day: hold the hold Sharpe at the identity path's value (window days from 2014-01-02) and recount
    hold = LE.engine_close().pct_change().dropna(); h = hold[(hold.index > lib.S1[0]) & (hold.index <= END)]; hid = float(LS.sharpe(h.values))
    pc = {}
    for c in ('V7ns', 'C9b'):
        real = o['R45']['p4'][c]['real']; nul = pm[f'sr_{c}'] - hid; cnt = int((nul >= real).sum())
        pc[c] = dict(real=real, exceed_registered=int((pm[f'dsr_{c}'] >= real).sum()), p_registered=o['R45']['p4'][c]['p'], exceed_constant_hold=cnt,
                     p_constant_hold=(1 + cnt) / (len(pm) + 1), null_p95_constant_hold=float(np.percentile(nul, 95)), null_max_constant_hold=float(nul.max()))
    return dict(cap_A_registered={k: a[k] for k in keep}, cap_A_without_start_row={k: b[k] for k in keep}, v7ns_return_on_start_day=row0,
                perm_hold_sharpe=dict(min=float(pm.sr_hold.min()), max=float(pm.sr_hold.max()), mean=float(pm.sr_hold.mean()), sd=float(pm.sr_hold.std()), n=int(len(pm))),
                identity_hold_sharpe_from_2014_01_02=hid, hold_return_on_start_day=float(hold.loc[lib.S1[0]]) if lib.S1[0] in hold.index else None,
                b45_1_hold_sharpe=o['R45']['p1']['V7ns|cex0|S12']['sharpe_hold'], perm_constant_hold=pc)

# ===================================================================================================================== (7) LW block sensitivity
def lw_sensitivity(o, K):
    hold = LE.engine_close().pct_change().dropna(); hold = hold[hold.index <= END]
    r43 = read_csv('b43_daily_returns.csv'); r44 = read_csv('b44_daily_returns.csv')
    ser = {'V7ns': r43['V7ns|85|cex0'].dropna(), 'C9b': r44['Mayer'].dropna()}
    seed = B4.SEEDS['B4.5']; ww = B4.W45['S12']; out = {}
    for c, s in ser.items():
        a = B4.wcut(s, ww); j = pd.concat([a.rename('a'), hold.rename('h')], axis=1).dropna(); k = K[f'B4.5-1-{c}']
        reg = o['R45']['p1'][f'{c}|cex0|S12']; o_ = dict(n=int(len(j)), first=str(j.index[0].date()), start_row=dict(core=float(j.a.iloc[0]), hold=float(j.h.iloc[0])))
        for lab_, blk, jj in (('registered rule (floor 5)', None, j), ('block 10 (2.8 floor)', 10, j), ('block 20', 20, j), ('block 40', 40, j),
                              ('registered rule, start-day row dropped', None, j.iloc[1:]), ('block 10, start-day row dropped', 10, j.iloc[1:])):
            lw = LS.ledoit_wolf_sharpe(jj.a.values, jj.h.values, B=B4.B_BOOT, block=blk, seed=seed, key=k)
            o_[lab_] = dict(diff_ann=float(lw['diff_ann']), stat=float(lw['stat']), p_one=float(lw['p_one']), p_two=float(lw['p_two']), block=int(lw['block']), n=int(len(jj)),
                            sharpe_core=float(LS.sharpe(jj.a.values)), sharpe_hold=float(LS.sharpe(jj.h.values)))
        x = o_['registered rule (floor 5)']
        o_['reproduction'] = dict(abs_stat=abs(x['stat'] - reg['stat']), abs_p_one=abs(x['p_one'] - reg['p_one']), abs_p_two=abs(x['p_two'] - reg['p_two']), block_same=bool(x['block'] == reg['block']))
        out[c] = o_
    return out

# ===================================================================================================================== main
def main(dry=False):
    t0 = time.time(); B4.LOGF = None if dry else os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); B4.log('fix round 2 start' + (' (dry)' if dry else '') + '; PREREG', prereg[:16])
    core_sha = lib.sha256_file(os.path.join(HERE, 'b4_core.py')); core_ast = ast_no_doc(os.path.join(HERE, 'b4_core.py'))
    if core_ast != REGISTERED_B4CORE_AST: raise RuntimeError('b4_core.py code differs from the registered file (beyond docstrings)')
    o = json.load(open(os.path.join(OUTD, 'B4.json'))); fx = json.load(open(os.path.join(OUTD, 'B4_fix1.json')))
    REG = lib.register(); kfs = fx['keys']['B4.2-e']; REG.require(kfs)
    K2 = {}
    if not dry:
        if any('fix round 2' in r.get('name', '') and r.get('name', '').startswith('B4.5-1') for r in REG.T.rows()): raise SystemExit('fix round 2 already registered')
        files = B4.code_files() + [os.path.join(HERE, 'b4_fix2.py')]
        for arm, entry, hyp, fam, kind in B4.ARMS:
            if not arm.startswith('B4.5-1'): continue
            K2[arm] = REG.register(fam, f'{arm} {hyp}: batch B4 fix round 2 sensitivity (Ledoit-Wolf block at the 2.8 floor and wider; start-day row dropped)',
                                   dict(B4.arm_config(arm, entry), fix='fix2 LW blocks 10/20/40 and start-day row'), ('2014-01-01', '2025-12-08'), files, kind='variant',
                                   note='fix round 2 sensitivity (2.14): the registered B4.5 (1) statistic at the 2.8 bootstrap floor (10), 20 and 40, and without the engine start-day row')
        B4.log('fix round 2: registered', len(K2), 'variant trials')
    out = dict(b4_core_sha256=core_sha, b4_core_registered_sha256=REGISTERED_B4CORE_SHA, b4_core_ast_no_docstrings=core_ast, b4_core_ast_registered=REGISTERED_B4CORE_AST,
               b4_core_code_unchanged=bool(core_ast == REGISTERED_B4CORE_AST), python=sys.version.split()[0])
    out['B44_band_audit'] = b44_band_audit(); B4.log('fix round 2: B4.4 band audit done')
    out['FS_union'] = family_sleeve_union(kfs, fx); B4.log('fix round 2: F-SLEEVE union gate done')
    out['start_day'] = start_day(o); B4.log('fix round 2: start-day checks done')
    if not dry:
        out['LW'] = lw_sensitivity(o, K2); B4.log('fix round 2: B4.5 (1) block sensitivity done')
        status = {}
        for arm, k in K2.items():
            x = out['LW'][arm.split('-')[-1]]['block 10 (2.8 floor)']; REG.update(k, 'ran', sr=x['stat'], n=x['n'], note='fix round 2 sensitivity (descriptive, F-CORECLAIM)')
            status[arm] = dict(status='ran', sr=x['stat'], n=x['n'], key=k)
        out['trial_status'] = status; out['keys'] = K2
    out.update(prereg_sha256=prereg, prereg_after=lib.check_prereg(), code_sha256={'b4_fix2.py': lib.sha256_file(os.path.join(HERE, 'b4_fix2.py'))},
               run_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), elapsed_s=time.time() - t0, vault_open=False,
               note='no S3 number: every series is cut at 2025-12-08 before any computation, so no vault_open is counted')
    with open(os.path.join(lib.SCRATCH, 'b4_fix2_dry.json') if dry else os.path.join(OUTD, 'B4_fix2.json'), 'w') as f: json.dump(B4.tidy(out), f, indent=1, default=str)
    B4.log('fix round 2 done' + (' (dry)' if dry else ''), round(time.time() - t0), 's')

if __name__ == '__main__':
    main(dry='--dry' in sys.argv)
