"""research_V0.11 batch B2, fix round 1 (adversarial verification of the registered B2 run: 4 minor findings).

One counted run on real data after the registered run. b2_crash.py's code is unchanged: only the ETH seeds in its docstring were corrected
(finding 4), checked here by a docstring-free AST hash equal to the registered file's (SHA-256 2207d98641ca...). lib.py is not edited.

(1) B2.4 event definition (finding 1). B2.4's registered event is the peak-to-trough drawdown of P_t .. P_t+30 >= 15% (D-B2-8); the power
    table (b_L.py dd_rate) and 2.7's fixed events use the from-origin drop min_j P_t+j / P_t - 1 <= -15%. Checking the finding showed a
    bug in the registered reference column: run_b24 passed one base series (the expanding base rate of the PEAK-TO-TROUGH event) to both
    definitions, so the printed 'from-origin R_base' (0.73 / 0.00 (A), 0.95 / 0.12 (B)) divided from-origin events by the expected count
    of the other event. Here the from-origin event gets its own base rate (lib wf_base_rate, expanding, label-closed, H = 30, every
    engine-close origin from 2011-08-18, as the registered event), and both arms are evaluated in full under it as a co-primary reading:
    R_base(J) with its 30-day block-bootstrap CI and p, R_match (A) or the single-flag ratios (B), the pooled S1 + S2 bootstrap t of log
    R_base(J) (the seen hurdle of (B)), and B2.4's pass conditions (run by b2_crash.b24_window, the registered function). The registered
    peak-to-trough evaluation is recomputed by the same code path and asserted identical to B2.json. The engine close is cut at the S2
    end (2025-12-08) before either event is computed, so no S3 outcome enters any number; the S3 reading rests on flag days alone (J_A
    and J_B have no S3 day, checked on the flags), so no vault_open is added. Seeds: the registered ones (the two definitions share the
    resampled blocks). Counted: 2 variant trials (B2.4-A and B2.4-B, from-origin).
(2) Holm family of the ratio members (finding 2). The registered B2.4 family p is Holm over its own 2 arms; 2.8 says ratio and slope members
    enter F-CRASH through Holm. Printed here from the stored p values (no outcome computation): Holm over F-CRASH's ratio and slope members
    (B1.4 x 4, B2.2 x 6, B2.4 x 2 and the 2 from-origin variants, B8.4's tail arm not yet run at p = 1: 15 members) and over every F-CRASH
    arm (the 21 planned arms and the 2 from-origin variants: 23; B1.3, which has no p, and B8.4's pending tail arm at p = 1). Each arm's
    p is its own (B1: B1.json H.raw_p; B2.1, B2.3: the largest one-sided p over S1, S2; B2.2: the arm p; B2.4: the largest over windows
    and comparisons). In the fix-round verdict B2.4's family p is the larger of the registered Holm-2 p and the ratio-member Holm p.
(3) B2.1 Brier reliability by era (finding 3; the entry's secondary metric). The registered S1 and S2 blocks are rebuilt by b2_crash's own
    functions (asserted: BTC Layer 0 equal to out/B1/btc_layer0_flags.csv inside build_btc_panel; per-block dLS equal to out/B2/b2_series.csv;
    each window's Brier decomposition equal to B2.json) and the Murphy decomposition (lib brier_decomp, 10 equal-width bins) of the arm
    and of Layer 0 is printed per BTC era of B1.3 (2018-21, 2022-23, 2024-01-11 onward; b1_crash.ERAS) inside the B2.1 span
    2020-09-01..2025-12-08, BTC and ETH pooled (the entry's sample) and per asset. A block belongs to the era of its origin; blocks with an
    origin in 2024-01-01..2024-01-10 fall in no era (B1's ERAS) and are counted. No S3 block is used. Descriptive: no pass depends on it.
    Counted: 2 variant trials (B2.1-F7 and B2.1-F30, era recomputation; sr = the registered pooled t, the blocks being identical).
(4) The ETH Layer 0 seeds in b2_crash.py's docstring (20261237 / 20261260) are corrected to the values the code uses, SEEDS['B2.1'] + 7 /
    + 30 = 20261244 / 20261267.

Output: out/B2/B2_fix1.json, out/B2/b2_fix1_blocks.csv (B2.1 blocks with era, y, Layer 0 and arm probabilities), out/B2/b2_fix1_b24_daily.csv
(B2.4 origins of S1 and S2 with both events, both base rates and the flags); out/B2/B2.json gains a 'fix_round_1' key (the registered
content is kept). Usage: python3 b2_fix1.py dev (synthetic prices, throw-away register) | run (once, real data).
"""
import os, sys, json, time, ast, hashlib
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import b1_crash as B1
import b2_crash as B2

T = lib.T
OUTD = B2.OUTD
REGISTERED_SHA = '2207d98641ca9859224dca3d751ab719608b77955799ddf304c5bf85b26a86c7'     # b2_crash.py of the registered run (B2.json code_sha256)
REGISTERED_AST = '3959f5b0cfde3aae1da306d0c745207eead375067e7fb2a81fdfc06fd3de193e'     # its docstring-free AST (computed before the docstring fix)
S2_END = T('2025-12-08')
ERAS = {k: v for k, v in B1.ERAS.items() if k != 'E1'}                                     # E2 2018-21, E3 2022-23, E4 2024-01-11..2025-12-08
ERA_LABEL = dict(E2='2018-21', E3='2022-23', E4='2024-01-11 onward')
HYP = dict(B21='crash_tail_model-H4', B24='sentiment_attention_news-H2')
FIX_ARMS = (('B2.1-F7-era', 'B2.1-F7'), ('B2.1-F30-era', 'B2.1-F30'), ('B2.4-A-fromorigin', 'B2.4-A'), ('B2.4-B-fromorigin', 'B2.4-B'))
FIX1_NOTE = ('fix round 1 (verifier): B2.4 from-origin event as a co-primary reading with its own base rate (the registered reference '
             'column divided by the peak-to-trough base rate); B2.1 Brier reliability by era (identical recomputation of the S1/S2 blocks); '
             'S1/S2 only, no S3 outcome; counted variants (2.9, 2.14)')

def log(*a): B2.log(*a)

def ast_hash(path):
    t = ast.parse(open(path).read())
    for n in ast.walk(t):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr) \
                and isinstance(getattr(n.body[0], 'value', None), ast.Constant) and isinstance(n.body[0].value.value, str):
            n.body = n.body[1:] or [ast.Pass()]
    return hashlib.sha256(ast.dump(t, include_attributes=False).encode()).hexdigest()

def code_files():
    return B2.code_files() + [os.path.join(HERE, 'b2_fix1.py')]

def register_fix(REG):
    K = {}
    for name, arm in FIX_ARMS:
        hyp = HYP['B21'] if arm.startswith('B2.1') else HYP['B24']
        win = ('2011-08-18', '2026-12-08') if arm.startswith('B2.1') else ('2011-08-18', '2025-12-08')
        K[name] = REG.register('F-CRASH', f'{name} {hyp}: batch B2 (crash model, crypto flags and the Crypto Carry replication), fix round 1',
                               dict(B2.arm_config(arm), fix_round=1, variant=name.split('-')[-1]), win, code_files(), kind='variant', note=FIX1_NOTE)
    return K

# ===================================================================================================================== (3) B2.1 by era
def era_of(d):
    for k, (a, b) in ERAS.items():
        if a <= d <= b: return k
    return None

def brier_cell(pa, p0, y):
    out = dict(n=int(len(y)), events=int(np.sum(y)))
    if not len(y): return out
    out.update(arm=LS.brier_decomp(pa, y), l0=LS.brier_decomp(p0, y), mean_pa=float(np.mean(pa)), mean_p0=float(np.mean(p0)), obs_rate=float(np.mean(y)))
    return out

def b21_eras(D, I, K, J0, check=True):
    log('fix round 1 (3): B2.1 blocks rebuilt for the Brier decomposition by era')
    key = K['B2.1-F7-era']
    PN = dict(BTC=B2.build_btc_panel(D, key), ETH=B2.build_eth_panel(D, key))
    FL = dict(BTC=B2.flags_for('BTC', D.btc_close, I), ETH=B2.flags_for('ETH', D.eth_close, I))
    ser = pd.read_csv(os.path.join(OUTD, 'b2_series.csv')) if check else None
    out = dict(l0_check=PN['BTC'].l0_check, checks={}); rows = []
    for e in ('F7', 'F30'):
        arm = f'B2.1-{e}'; Ss = {}
        for w in ('S1', 'S2'):
            S = B2.b21_sample([PN['BTC'], PN['ETH']], FL, e, B2.WIN21[w]); Ss[w] = S
            if check:
                r = ser[(ser.arm == arm) & (ser.window == w)]
                mine = pd.DataFrame(dict(origin=[str(d.date()) for d in S['dates']], asset=S['asset'], d=S['d'])).sort_values(['origin', 'asset']).reset_index(drop=True)
                reg = r[['origin', 'asset', 'dlogscore']].sort_values(['origin', 'asset']).reset_index(drop=True)
                if len(mine) != len(reg) or list(mine.origin) != list(reg.origin) or list(mine.asset) != list(reg.asset):
                    raise RuntimeError(f'{arm} {w}: rebuilt blocks differ from out/B2/b2_series.csv')
                dmax = float(np.max(np.abs(mine.d.values - reg.dlogscore.values))) if len(mine) else 0.
                if not np.allclose(mine.d.values, reg.dlogscore.values, rtol=1e-8, atol=1e-12): raise RuntimeError(f'{arm} {w}: dLS differs from b2_series.csv (max {dmax})')
                bd = {}
                for nm, p in (('brier_arm', S['pa']), ('brier_l0', S['p0'])):
                    mine_b = LS.brier_decomp(p, S['y']); reg_b = J0['R21'][arm]['win'][w][nm]
                    bd[nm] = max(abs(mine_b[k] - reg_b[k]) for k in ('bs', 'reliability', 'resolution', 'uncertainty'))
                if max(bd.values()) > 0: raise RuntimeError(f'{arm} {w}: Brier decomposition differs from B2.json: {bd}')
                out['checks'][f'{arm}|{w}'] = dict(blocks=int(len(mine)), dls_max_abs_diff_vs_csv=dmax, brier_max_abs_diff_vs_json=max(bd.values()))
            for i in range(len(S['d'])):
                d = S['dates'][i]
                rows.append(dict(arm=arm, window=w, origin=str(d.date()), asset=S['asset'][i], era=era_of(d) or 'none', y=int(S['y'][i]),
                                 p_l0=float(S['p0'][i]), p_arm=float(S['pa'][i]), n_flags=int(S['nfl'][i]), dlogscore=float(S['d'][i])))
        Sp = B2.concat_samples(Ss['S1'], Ss['S2'])
        eras = np.array([era_of(d) or 'none' for d in Sp['dates']])
        o = dict(pooled={}, by_asset={}, none=dict(n=int(np.sum(eras == 'none')), dates=sorted({str(d.date()) for d, x in zip(Sp['dates'], eras) if x == 'none'})))
        for k in ERAS:
            m = eras == k
            c = brier_cell(Sp['pa'][m], Sp['p0'][m], Sp['y'][m])
            if m.any():
                c['episodes'] = B1.episodes(Sp['dates'][m], Sp['y'][m] > 0); c['active_share'] = float(np.mean(Sp['nfl'][m] > 0))
                c['span'] = [str(Sp['dates'][m].min().date()), str(Sp['dates'][m].max().date())]
                c['windows'] = sorted({w for w in ('S1', 'S2') if (Ss[w] is not None) and any(era_of(d) == k for d in Ss[w]['dates'])})
            o['pooled'][k] = c
            for a in ('BTC', 'ETH'):
                ma = m & (Sp['asset'] == a)
                o['by_asset'][f'{k}|{a}'] = brier_cell(Sp['pa'][ma], Sp['p0'][ma], Sp['y'][ma])
        out[arm] = o
    return out, pd.DataFrame(rows)

# ===================================================================================================================== (1) B2.4 co-primary
def b24_eval(F, E, base, grp, key, seed):
    """the registered B2.4 evaluation (run_b24 / verdicts) for one arm on one event definition, S1 and S2 only"""
    o = dict(win={})
    for w in ('S1', 'S2'):
        a, b = B2.WIN24[grp][w]
        o['win'][w] = B2.b24_window(F, E, E, base, grp, a, b, key, seed + (0 if grp == 'A' else 100) + 10 * int(w[1]))
        o['win'][w].pop('ref_from_origin', None)                       # the registered reference column (meaningless with Eref = E)
    m = o['win']['S1'].get('_m', np.zeros(len(F), bool)) | o['win']['S2'].get('_m', np.zeros(len(F), bool))
    idx = F.index[m]; Ev = E.values[m]; bv = base.values[m]
    a1, a2 = B2.WIN24[grp]['S1'][0], B2.WIN24[grp]['S2'][0]
    cl = np.where(idx < a2, B2.block_ids(idx, a1, 30), 100000 + B2.block_ids(idx, a2, 30))
    J = (F.JA.values[m] if grp == 'A' else F.JB.values[m]) > 0
    def lr(idx_):
        s = bv[idx_][J[idx_]].sum(); return float(np.log(Ev[idx_][J[idx_]].sum() / s)) if s > 0 and Ev[idx_][J[idx_]].sum() > 0 else np.nan
    o['pooled_logratio'] = B2.cboot_stat(len(Ev), cl, lr, seed + 500 + (0 if grp == 'A' else 1), key) if J.any() else dict(days=0)
    if grp == 'B':
        AS = F.AS.values[m] > 0; C = F.C.values[m] > 0
        def lr2(idx_):
            def rr(Fm):
                s = bv[idx_][Fm[idx_]].sum(); return Ev[idx_][Fm[idx_]].sum() / s if s > 0 else np.nan
            rj, ra, rc = rr(J), rr(AS), rr(C); mx = np.nanmax([ra, rc]) if np.isfinite([ra, rc]).any() else np.nan
            return float(np.log(rj / mx)) if (np.isfinite(rj) and np.isfinite(mx) and rj > 0 and mx > 0) else np.nan
        o['pooled_log_joint_over_single'] = B2.cboot_stat(len(Ev), cl, lr2, seed + 600, key) if J.any() else dict(days=0)
    # conditions (b2_crash.verdicts, B2.4 part)
    c = {}; ps = []
    for w in ('S1', 'S2'):
        x = o['win'][w]; rb = x.get('Rbase_J', {})
        okb = bool(rb.get('days') and rb['est'] is not None and np.isfinite(rb['est']) and rb['est'] >= 1.5 and rb['ci95'][0] > 1); ps.append(rb.get('p_two') or 1.)
        cw = dict(Rbase=rb.get('est'), Rbase_ok=okb)
        if grp == 'A':
            rm = x.get('Rmatch', {}); okm = bool(rm.get('est') is not None and np.isfinite(rm['est']) and rm['est'] >= 1.5 and rm['ci95'][0] > 1); ps.append(rm.get('p_two') or 1.)
            cw.update(Rmatch=rm.get('est'), Rmatch_ok=okm, ok=bool(okb and okm))
        else:
            ra = x.get('Rbase_AS', {}).get('est'); rc = x.get('Rbase_C', {}).get('est')
            mx = np.nanmax([v for v in (ra, rc) if v is not None]) if any(v is not None for v in (ra, rc)) else None
            ab = bool(rb.get('est') is not None and mx is not None and rb['est'] > mx)
            cw.update(max_single=mx, above_single=ab, ok=bool(okb and ab))
        c[w] = cw
    if grp == 'B':
        pt = o['pooled_logratio']; c['hurdle_t'] = pt.get('t'); c['hurdle'] = bool(pt.get('t') is not None and pt['t'] >= 3.8)
    o['conditions'] = c; o['p'] = float(max(ps))
    return o

def strip(x):
    if isinstance(x, dict): return {k: strip(v) for k, v in x.items() if not str(k).startswith('_')}
    return x

def cmp_registered(mine, reg, path=''):
    """paths where the recomputed peak-to-trough numbers differ from B2.json (floats exactly, after the JSON round trip)"""
    bad = []
    if isinstance(reg, dict):
        for k, v in reg.items():
            if k in ('ref_from_origin',): continue
            if k not in mine: bad.append(path + '/' + k + ' missing'); continue
            bad += cmp_registered(mine[k], v, path + '/' + k)
    elif isinstance(reg, list):
        if not isinstance(mine, list) or len(mine) != len(reg): return [path]
        for i, (a, b) in enumerate(zip(mine, reg)): bad += cmp_registered(a, b, f'{path}[{i}]')
    else:
        if reg is None and mine is None: return []
        if isinstance(reg, (int, float)) and not isinstance(reg, bool):
            if mine is None or not np.isfinite(mine) or float(mine) != float(reg): return [f'{path}: {mine} vs {reg}']
        elif mine != reg: return [f'{path}: {mine} vs {reg}']
    return bad

def b24_coprimary(D, I, K, J0, check=True):
    log('fix round 1 (1): B2.4 from-origin event with its own base rate (co-primary), S1 and S2 only')
    F, info = B2.b24_flags(D, I)
    c = D.btc_close[D.btc_close.index <= S2_END]                          # no S3 price enters an event
    dd30 = B2.mdd_forward(c, 30).reindex(F.index); E = (dd30 >= .15).astype(float).where(dd30.notna())
    mn30 = B2.min_forward(c, 30).reindex(F.index); Efo = (mn30 <= -.15).astype(float).where(mn30.notna())
    res = dict(flags_check=None, last_event_origin=str(E.dropna().index[-1].date()))
    if check:                                                              # flags identical to the registered daily panel
        P = pd.read_csv(os.path.join(OUTD, 'b2_btc_flags_daily.csv'))
        P.index = pd.DatetimeIndex(pd.to_datetime(P.date)).tz_localize('UTC')
        bad = [col for col in ('HR', 'AS', 'C', 'JA', 'JB') if not np.array_equal(P[col].values.astype(float), F[col].reindex(P.index).values.astype(float))]
        if bad: raise RuntimeError(f'B2.4 flags differ from out/B2/b2_btc_flags_daily.csv: {bad}')
        res['flags_check'] = 'HR, AS, C, JA, JB identical to out/B2/b2_btc_flags_daily.csv'
    s3a, s3b = lib.S3
    s3m = (F.index >= s3a) & (F.index <= s3b - pd.Timedelta(days=30))
    res['s3_flag_days'] = dict(JA=int((F.JA.values[s3m] > 0).sum()), JB=int((F.JB.values[s3m] > 0).sum()), AS=int((F.AS.values[s3m] > 0).sum()),
                               C=int((F.C.values[s3m] > 0).sum()), HR=int((F.HR.values[s3m] > 0).sum()))
    daily = pd.DataFrame(index=F.index)
    for nm, Ev in (('p2t', E), ('fromorigin', Efo)):
        ok = Ev.notna(); oi = Ev.index[ok.values]
        base = pd.Series(np.nan, index=Ev.index)
        res[nm] = {}
        for grp in ('A', 'B'):
            key = K[f'B2.4-{grp}-fromorigin']
            if grp == 'A':
                base[oi] = LS.wf_base_rate(oi, Ev[oi].values, 30, key=key)
            o = b24_eval(F, Ev, base, grp, key, B2.SEEDS['B2.4'])
            res[nm][f'B2.4-{grp}'] = o
        daily[f'E_{nm}'] = Ev; daily[f'base_{nm}'] = base
        res[nm]['base_mean'] = {w: float(base[(base.index >= a) & (base.index <= b - pd.Timedelta(days=30))].mean()) for w, (a, b) in B2.WIN24['A'].items() if w != 'S3'}
    # the registered peak-to-trough numbers, recomputed by this code path
    if check:
        diffs = {}
        for grp in ('A', 'B'):
            arm = f'B2.4-{grp}'; mine = json.loads(json.dumps(B2.jsonable(strip(res['p2t'][arm])), default=str)); reg = J0['R24'][arm]
            d = []
            for w in ('S1', 'S2'): d += cmp_registered(mine['win'][w], reg['win'][w], f'{arm}/{w}')
            d += cmp_registered(mine['pooled_logratio'], reg['pooled_logratio'], f'{arm}/pooled_logratio')
            if grp == 'B': d += cmp_registered(mine['pooled_log_joint_over_single'], reg['pooled_log_joint_over_single'], f'{arm}/joint_over_single')
            for w in ('S1', 'S2'):
                for k_, v_ in J0['V'][arm]['conditions'][w].items():
                    m_ = mine['conditions'][w].get(k_)
                    if (isinstance(v_, float) and (m_ is None or float(m_) != v_)) or (not isinstance(v_, float) and m_ != v_): d.append(f'{arm}/conditions/{w}/{k_}: {m_} vs {v_}')
            if float(res['p2t'][arm]['p']) != float(J0['V'][arm]['p']): d.append(f'{arm}/p')
            diffs[arm] = d
        n_bad = sum(len(v) for v in diffs.values())
        if n_bad: raise RuntimeError(f'B2.4 peak-to-trough recomputation differs from B2.json: {diffs}')
        res['p2t_identity'] = 'every registered B2.4 number of S1, S2 and the pooled statistics recomputed identically (0 differences)'
        # the registered reference column, reproduced (from-origin events over the peak-to-trough base rate)
        res['registered_reference'] = {}
        for grp in ('A', 'B'):
            arm = f'B2.4-{grp}'; r = {}
            for w in ('S1', 'S2'):
                m = res['p2t'][arm]['win'][w]['_m']; J = (F.JA.values[m] if grp == 'A' else F.JB.values[m]) > 0
                r[w] = float(np.nansum(Efo.values[m][J]) / daily['base_p2t'].values[m][J].sum()) if J.any() else None
                regv = J0['R24'][arm]['win'][w]['ref_from_origin'].get('Rbase_J')
                if (r[w] is None) != (regv is None) or (r[w] is not None and abs(r[w] - regv) > 1e-12): raise RuntimeError(f'{arm} {w}: registered reference not reproduced ({r[w]} vs {regv})')
            res['registered_reference'][arm] = r
    for col in ('HR', 'AS', 'C', 'JA', 'M', 'JB'): daily[col] = F[col]
    daily = daily[(daily.index >= B2.WIN24['A']['S1'][0]) & (daily.index <= S2_END - pd.Timedelta(days=30))]
    return res, daily

# ===================================================================================================================== verdict and Holm
def verdict_24(R, HF, J0):
    """B2.4's rule (b2_crash.verdicts) on each event definition; family p = the larger of the registered Holm-2 p (peak-to-trough only)
    and the Holm p over F-CRASH's ratio and slope members (2.8); the arm passes only if both definitions meet the rule (and S3 allows)"""
    V = {}
    for nm in ('p2t', 'fromorigin'):
        for grp in ('A', 'B'):
            arm = f'B2.4-{grp}'; o = R[nm][arm]; c = o['conditions']
            fam = HF['holm_ratio'][arm if nm == 'p2t' else f'{arm}-fromorigin']; fam_all = HF['holm_all'][arm if nm == 'p2t' else f'{arm}-fromorigin']
            used = max(fam, J0['H']['holm_b24_2'][arm]) if nm == 'p2t' else fam
            V[f'{arm}|{nm}'] = dict(conditions=c, p=o['p'], holm_ratio_members=fam, holm_all_members=fam_all, family_p_used=used,
                                    registered_holm2_p=J0['H']['holm_b24_2'][arm] if nm == 'p2t' else None,
                                    windows_ok=bool(all(c[w]['ok'] for w in ('S1', 'S2'))), hurdle=c.get('hurdle') if grp == 'B' else None,
                                    rule_met=bool(all(c[w]['ok'] for w in ('S1', 'S2')) and used < .05 and (grp == 'A' or c['hurdle'])))
    for grp in ('A', 'B'):
        arm = f'B2.4-{grp}'; s3_none = R['s3_flag_days']['J' + grp] == 0
        ok = V[f'{arm}|p2t']['rule_met'] and V[f'{arm}|fromorigin']['rule_met'] and (s3_none or J0['V'][arm]['s3_ok'])
        V[arm] = dict(status='passed' if ok else 'failed', registered_status=J0['V'][arm]['status'],
                      p2t_rule_met=V[f'{arm}|p2t']['rule_met'], fromorigin_rule_met=V[f'{arm}|fromorigin']['rule_met'],
                      s3='S3 kill not applicable (no joint-flag day in S3, from the flags alone)' if s3_none else J0['V'][arm]['s3'])
    return V

def holm_family(J0, p_fo):
    J1 = json.load(open(os.path.join(lib.OUT, 'B1', 'B1.json')))
    raw1 = J1['H']['raw_p']; H0 = J0['H']; V0 = J0['V']
    p = {}
    for a in ('B1.1-F3F4', 'B1.1-F4b', 'B1.2-bottom', 'B1.2-top'): p[a] = float(raw1[a])
    p['B1.3'] = 1.
    for a in ('B1.4-drop3sd-E7', 'B1.4-drop3sd-E30', 'B1.4-oiflush-E7', 'B1.4-oiflush-E30'): p[a] = float(raw1[a])
    for a in ('B2.1-F7', 'B2.1-F30'): p[a] = float(H0['b2wide_p'][a])
    for a in ('B2.2-BTC-skew1m', 'B2.2-BTC-skew3m', 'B2.2-BTC-ret1m', 'B2.2-BTC-ret3m', 'B2.2-ETH-skew1m', 'B2.2-ETH-skew3m'): p[a] = float(V0[a]['p'])
    p['B2.3'] = float(H0['b2wide_p']['B2.3'])
    for a in ('B2.4-A', 'B2.4-B'): p[a] = float(V0[a]['p'])
    p['B8.4-tail (not yet run)'] = 1.
    for a, v in p_fo.items(): p[f'{a}-fromorigin'] = float(v)
    ratio = [a for a in p if a.startswith(('B1.4', 'B2.2', 'B2.4', 'B8.4'))]
    allm = list(p)
    h15 = dict(zip(ratio, LS.holm([p[a] for a in ratio]))); h23 = dict(zip(allm, LS.holm([p[a] for a in allm])))
    return dict(p=p, ratio_members=ratio, all_members=allm, holm_ratio=h15, holm_all=h23,
                notes=dict(B1='B1.json H.raw_p (each arm\'s own p); B1.3 has no p (tolerance rule): 1', B8_4='the tail arm of B8.4 has not run: 1 (conservative)',
                           B2='B2.1, B2.3: the largest one-sided p over S1, S2; B2.2: the arm p (max of HAC and bootstrap); B2.4: the largest over windows and comparisons'))

# ===================================================================================================================== run
def compute(D, I, K, J0, check=True):
    t0 = time.time()
    R24, daily = b24_coprimary(D, I, K, J0, check)
    p_fo = {f'B2.4-{g}': R24['fromorigin'][f'B2.4-{g}']['p'] for g in ('A', 'B')}
    HF = holm_family(J0, p_fo)
    V24 = verdict_24(R24, HF, J0)
    R21, blocks = b21_eras(D, I, K, J0, check)
    return dict(R24=R24, V24=V24, HF=HF, R21_eras=R21, elapsed=time.time() - t0), blocks, daily

def update_register(REG, K, res, J0):
    tr = {}
    for name, arm in FIX_ARMS:
        if arm.startswith('B2.1'):
            sr = J0['R21'][arm]['pooled']['delta']['t']; n = int(J0['R21'][arm]['pooled']['n_blocks']); st = J0['V'][arm]['status']
            note = f'fix round 1 (verifier); {name}: identical recomputation of the registered S1/S2 blocks, Brier reliability by era (descriptive); sr = the registered pooled t'
        else:
            o = res['R24']['fromorigin'][arm]; v = res['V24'][f'{arm}|fromorigin']
            sr = o['pooled_logratio'].get('t'); n = o['pooled_logratio'].get('n'); st = 'passed' if v['rule_met'] else 'failed'
            note = f"fix round 1 (verifier); {name}: from-origin event with its own base rate (co-primary); rule {'met' if v['rule_met'] else 'not met'}; label descriptive-shadow"
        sr = float(sr) if sr is not None and np.isfinite(sr) else None
        REG.update(K[name], 'ran', sr=sr, n=n); REG.update(K[name], st, sr=sr, n=n, note=note)
        tr[name] = dict(status=st, sr=sr, n=n, note=note, key=K[name])
    return tr

def main():
    t0 = time.time(); B2.LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot()
    J0 = json.load(open(os.path.join(OUTD, 'B2.json')))
    if J0.get('fix_round_1'): raise SystemExit('fix round 1 already ran (B2.json has fix_round_1)')
    p = os.path.join(HERE, 'b2_crash.py'); sha_now = lib.sha256_file(p); ah = ast_hash(p)
    if ah != REGISTERED_AST: raise SystemExit('b2_crash.py code differs from the registered run (docstring-free AST hash)')
    if J0['code_sha256']['b2_crash.py'] != REGISTERED_SHA: raise SystemExit('B2.json code hash is not the registered one')
    REG = lib.register()
    log('fix round 1: start; PREREG', prereg[:16])
    I = B2.load_inputs(); D = B2.load_prices_real(I)
    K = register_fix(REG); log('fix round 1: registered', len(K), 'counted variant trials')
    started = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    res, blocks, daily = compute(D, I, K, J0, check=True)
    res['trial_status'] = update_register(REG, K, res, J0)
    res.update(keys=K, prereg_sha256=prereg, prereg_sha256_after=lib.check_prereg(), run_started=started, run_ended=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
               elapsed_s=time.time() - t0, code_sha256={os.path.basename(f): lib.sha256_file(f) for f in code_files() if os.path.exists(f)},
               b2_crash=dict(registered_sha256=REGISTERED_SHA, sha256_now=sha_now, ast_sha256_registered=REGISTERED_AST, ast_sha256_now=ah,
                             note='docstring only (ETH Layer 0 seeds corrected); code identical to the registered run'),
               vault_open=False, vault_note='no S3 outcome enters any fix-round number (the close is cut at 2025-12-08 for B2.4; only S1/S2 blocks of B2.1 are used)')
    out = B2.jsonable(res)
    with open(os.path.join(OUTD, 'B2_fix1.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    blocks.to_csv(os.path.join(OUTD, 'b2_fix1_blocks.csv'), index=False, float_format='%.10g')
    dd = daily.copy(); dd.insert(0, 'date', [str(d.date()) for d in dd.index]); dd.to_csv(os.path.join(OUTD, 'b2_fix1_b24_daily.csv'), index=False, float_format='%.10g')
    J0['fix_round_1'] = dict(when=res['run_ended'], file='out/B2/B2_fix1.json', keys=K, note=FIX1_NOTE,
                             verdicts={a: out['V24'][a]['status'] for a in ('B2.4-A', 'B2.4-B')},
                             b2_crash_sha256_now=sha_now, b2_fix1_sha256=out['code_sha256'].get('b2_fix1.py'))
    with open(os.path.join(OUTD, 'B2.json'), 'w') as f: json.dump(J0, f, indent=1, default=str)
    log('fix round 1 done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development on synthetic outcome prices with a throw-away register (2.13); identity checks against the registered numbers are off"""
    B2.LOGF = None
    J0 = json.load(open(os.path.join(OUTD, 'B2.json')))
    I = B2.load_inputs()
    with lib.temp_register() as REG:
        K = register_fix(REG)
        D = B2.load_prices_synth(I, seed)
        res, blocks, daily = compute(D, I, K, J0, check=False)
        res['trial_status'] = update_register(REG, K, res, J0)
        json.dumps(B2.jsonable(res), default=str)
    return res, blocks, daily

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        r, b, d = dev()
        print('DEV (synthetic prices): B2.4 statuses', {a: r['V24'][a]['status'] for a in ('B2.4-A', 'B2.4-B')}, '; era blocks', len(b), '; daily rows', len(d))
