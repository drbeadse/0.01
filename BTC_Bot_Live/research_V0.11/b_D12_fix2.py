"""research_V0.11 batch D12, fix round 2 (PREREG 2.14), run once after fix round 1 (out/D12/D12.json has 'fix1').

The adversarial verifier's findings on D12 and what this module does about them (RESULTS_D12.md, 'Verification log'):

(1) D-D12-11, D12.4. p9_dir0e reads three Coin Metrics columns (CapMVRVCur, AdrActCnt, HashRate; frozen/cm_btc.csv has its last
    non-empty row on 2026-05-23, lagged 2 days into the hourly features). PREREG 2.3 cuts S3 for Coin Metrics sources at 2026-05-23
    (lib.WINDOWS['coinmetrics']); the registered run read the S3 kill on the full S3 for every source. Fixed here: the S3 kill of a source
    whose Coin Metrics inputs have no coded fallback (p9_dir0e and its next-call variant) is read on 2025-12-09..2026-05-23; its S3 after
    2026-05-23 is reported as 'S3 kill not applicable (inputs missing)'. The engine sources keep the full S3 (as in B4): the frozen engine
    replaces a missing MVRV by the 200-day ratio (reverse_bot_v2.value_percentile), so its S3 path is the bot's own coded behaviour; their
    Coin Metrics-window S3 is printed beside, and the criterion is fixed by the inputs, not by the outcome. Every source also gets its
    S3 on 2025-12-09..2026-05-23 and on 2026-05-24..2026-12-08 (descriptive).
(2) D-D12-13, D12.4 reporting. The crowd sources (Binance metrics files) get S1 and S2 on 2.3's Binance-derivatives windows (S1 =
    2020-09-01..2023-06-30, from the source's first call; S2 = 2023-07-01..2025-12-08). Descriptive only, decides nothing: the board
    sources' excess net of 2 bp per unit of one-way turnover on the source's own grid (the engine's slippage, 2.6), with its bootstrap CI.
(1)+(2) are one counted rerun of all D12.4 arms (kind variant, 2.9, 2.14): the sources are rebuilt with the registered code (b_D12.py,
    unchanged), every registered window is recomputed with its registered seed and must reproduce the stored numbers (checked leaf by
    leaf); the new windows use seed 20262420 + 100000 + 10 i + k.
(3) D-D12-12, D12.1. PREREG 2.8 names the Ledoit-Wolf studentized time-series bootstrap as the primary method for Sharpe differences;
    the registered D12.1 CI was a percentile stationary bootstrap. Added here, as a counted variant (2.9): G = c'(SR_PRE - SR_POST)
    (hold cancels exactly in G) with c = 1/3 on {5, 10, 20} and -1/6 on {30..360}; per-day Sharpe ratios with the population SD, as
    Ledoit-Wolf (2008); SE by the delta method with a Bartlett HAC of lag b (lib_stats.ledoit_wolf_sharpe's choice) in each window, the
    two windows independent; circular block bootstrap with block b = the registered mean block (10 days) in each window independently,
    the same draws at both fees, 5,000 draws, seed 20262417; in each draw the natural block-bootstrap SE (block sums, Goetze-Kuensch, as
    lib_stats.ledoit_wolf_sharpe); t* = (G* - G) / SE*. Primary CI = the symmetric studentized interval G +- q95(|t*|) SE (Ledoit-Wolf
    2008); the equal-tailed studentized interval is printed beside. The rule (G >= 0.3 and the 95% CI's lower bound > 0, at both fees)
    is read on the primary CI. The same for G_S3 (PRE vs S3; kill-only). The registered D12.1 computation is rerun first and must
    reproduce fix round 1's numbers leaf by leaf.
(4) D-D12-5 (documentation; no run): the directional board sources not in D12.4 and why (RESULTS_D12.md).
One vault_open is counted (D12.1 and D12.4 read S3 again). b_D12.py, b_D12_fix1.py and lib.py are imported, not edited."""
import os, sys, json, time, math, shutil, copy
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '2'
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_engine as LE
import b_D12 as M
import b_D12_fix1 as F1

T = lib.T
S3CM = lib.WINDOWS['coinmetrics']['S3']                                   # (2025-12-09, 2026-05-23)
S3POST = (S3CM[1] + pd.Timedelta(days=1), M.S3END)                        # (2026-05-24, 2026-12-08)
BD = lib.WINDOWS['binance_deriv']                                         # S1 2020-09-01..2023-06-30, S2 2023-07-01..2025-12-08
CM_NO_FALLBACK = ('p9_dir0e', 'p9_dir0e (next-call variant)')            # Coin Metrics inputs without a coded fallback
CM_INPUTS = {'V7ns': 'engine (MVRV, active addresses; coded fallback to the 200-day ratio)', 'range-bid': 'engine (as V7ns)',
             'harvest-85': 'meta_gate on the engine features (coded fallback)', 'harvest-1000 (ref)': 'as harvest-85',
             'swing': 'the core target E0 as a feature (engine)', 'swing (next-call variant)': 'as swing',
             'p9_dir0e': 'CapMVRVCur, AdrActCnt, HashRate (no fallback; NaN after 2026-05-25)', 'p9_dir0e (next-call variant)': 'as p9_dir0e'}
CROWD = ('crowd_contra', 'crowd_contra (next-call variant)', 'top_vs_crowd', 'top_vs_crowd (next-call variant)')
COST = .0002                                                              # 2 bp per unit of one-way turnover (2.6), descriptive
SEED4 = M.SEED['D12.4']; SEED1 = M.SEED['D12.1']
NB = M.NB

# ====================================================================================================================== (3) Ledoit-Wolf contrast
def _sr_grad(X):
    """X (..., T, k): per-day Sharpe ratios with the population SD and their delta-method gradients w.r.t. (mean, mean of squares);
    a column with zero variance (cash all window) gets SR 0 and gradient 0 (fix round 1's convention)"""
    mu = X.mean(-2); g = (X * X).mean(-2); v = g - mu * mu; ok = v > 1e-30
    s = np.sqrt(np.where(ok, v, 1.))
    sr = np.where(ok, mu / s, 0.); dmu = np.where(ok, g / s ** 3, 0.); dg = np.where(ok, -mu / (2 * s ** 3), 0.)
    return sr, dmu, dg, mu, g

def _influence(X, c, mu, g, dmu, dg):
    """u_t = grad' V_t for the contrast c'SR: V_t = (x_t - mu, x_t^2 - g)"""
    return ((X - mu[..., None, :]) * (c * dmu)[..., None, :]).sum(-1) + ((X * X - g[..., None, :]) * (c * dg)[..., None, :]).sum(-1)

def lw_window(X, c, b):
    """c'SR of one window and its delta-method variance with a Bartlett HAC of lag b (weights 1 - k/(b+1)), as lib_stats._sr_diff_se"""
    sr, dmu, dg, mu, g = _sr_grad(X); u = _influence(X, c, mu, g, dmu, dg); n = len(u)
    v = float(u @ u / n)
    for k in range(1, int(b) + 1): v += 2 * (1 - k / (b + 1.)) * float(u[k:] @ u[:-k] / n)
    return float(c @ sr), max(v, 1e-300) / n

def cbb_idx(n, B, b, rng):
    """circular block bootstrap indices (B, n), block b (lib_stats.ledoit_wolf_sharpe's scheme)"""
    l = int(np.ceil(n / b)); st = rng.integers(0, n, (B, l))
    return ((st[:, :, None] + np.arange(b)[None, None]) % n).reshape(B, l * b)[:, :n]

def lw_boot_window(X, c, idx, b):
    """per draw: c'SR* and its natural block-bootstrap variance (block sums of u*, Goetze-Kuensch), as lib_stats.ledoit_wolf_sharpe"""
    Xb = X[idx]; sr, dmu, dg, mu, g = _sr_grad(Xb); u = _influence(Xb, c, mu, g, dmu, dg); n = u.shape[1]; nb = n // b
    Z = u[:, :nb * b].reshape(len(u), nb, b).sum(-1) / np.sqrt(b)
    return (sr * c).sum(-1), np.maximum((Z * Z).mean(-1), 1e-300) / n

def lw_contrast(XA, XB, c, bA, bB, IA, IB, chunk=250):
    """G = c'SR(A) - c'SR(B), two independent windows; studentized circular-block bootstrap (Ledoit-Wolf 2008) with the given draws"""
    gA, vA = lw_window(XA, c, bA); gB, vB = lw_window(XB, c, bB); G = gA - gB; se = math.sqrt(vA + vB); ts = []
    for s in range(0, len(IA), chunk):
        a, va = lw_boot_window(XA, c, IA[s:s + chunk], bA); bb, vb = lw_boot_window(XB, c, IB[s:s + chunk], bB)
        ts.append(((a - bb) - G) / np.sqrt(va + vb))
    ts = np.concatenate(ts); A = math.sqrt(365.); t0 = G / se
    q = lambda p: float(np.percentile(ts, p)); qa = lambda p: float(np.percentile(np.abs(ts), p))
    return dict(G=G * A, se=se * A, t=t0, B=int(len(ts)), blocks=[int(bA), int(bB)],
                ci95_sym=[(G - qa(95) * se) * A, (G + qa(95) * se) * A], ci90_sym=[(G - qa(90) * se) * A, (G + qa(90) * se) * A],
                ci95_eqt=[(G - q(97.5) * se) * A, (G - q(2.5) * se) * A], ci90_eqt=[(G - q(95) * se) * A, (G - q(5) * se) * A],
                q_abs95=qa(95), p_two=float((np.sum(np.abs(ts) >= abs(t0)) + 1) / (len(ts) + 1)), p_one_pos=float((np.sum(ts >= t0) + 1) / (len(ts) + 1)))

def run_D121_lw(P, key, stored):
    """the registered D12.1 recomputed (must equal fix round 1), then the Ledoit-Wolf studentized CI of G and G_S3 at both fees"""
    lib.register().require(key)
    new = M.run_D121(P, key)
    px = M.B4.px_series(P.close); rets = {fk: M.d121_returns(px, fee)[0] for fk, fee in M.FEES.items()}
    ZN = list(M.ZN); c = np.array([1 / 3. if n in M.FAST else -1 / 6. for n in ZN])
    blocks = {w: int(round(stored['fees']['f0']['boot']['blocks'][w])) for w in ('PRE', 'POST', 'S3')}
    Xw = {fk: {w: M.wcut(rets[fk], M.W121[w])[ZN].values.astype(float) for w in ('PRE', 'POST', 'S3')} for fk in M.FEES}
    rng = np.random.default_rng(SEED1)
    I = {w: cbb_idx(Xw['f0'][w].shape[0], NB, blocks[w], rng) for w in ('PRE', 'POST', 'S3')}
    out = dict(method='Ledoit-Wolf (2008) studentized circular block bootstrap of the contrast G = c\'(SR_A - SR_B); delta-method SE, Bartlett HAC lag b; '
                      'natural block-bootstrap SE per draw; windows independent; same draws at both fees', B=NB, seed=SEED1, blocks=blocks, fees={})
    for fk in M.FEES:
        r = lw_contrast(Xw[fk]['PRE'], Xw[fk]['POST'], c, blocks['PRE'], blocks['POST'], I['PRE'], I['POST'])
        r3 = lw_contrast(Xw[fk]['PRE'], Xw[fk]['S3'], c, blocks['PRE'], blocks['S3'], I['PRE'], I['S3'])
        G_reg = new['fees'][fk]['G']
        r['G_registered_estimator'] = G_reg
        r['rule_met'] = bool(G_reg >= .3 and r['ci95_sym'][0] > 0)
        r['rule_met_eqt'] = bool(G_reg >= .3 and r['ci95_eqt'][0] > 0)
        r['rule_met_one_sided_5pct'] = bool(G_reg >= .3 and r['ci90_sym'][0] > 0)
        r['opposite_met'] = bool(G_reg <= -.3 and r['ci95_sym'][1] < 0)
        out['fees'][fk] = dict(PRE_POST=r, PRE_S3=r3)
    both = all(out['fees'][fk]['PRE_POST']['rule_met'] for fk in M.FEES)
    s3 = {fk: dict(G_S3=new['fees'][fk]['G_S3'], se=out['fees'][fk]['PRE_S3']['se'], same_sign=bool(new['fees'][fk]['G_S3'] > 0),
                   contradicted=bool(new['fees'][fk]['G_S3'] < -out['fees'][fk]['PRE_S3']['se'])) for fk in M.FEES}
    killed = both and not all(s3[fk]['same_sign'] for fk in M.FEES)
    out['rule_met_both_fees'] = bool(both); out['s3_kill'] = dict(applies=bool(both), by_fee=s3, killed=bool(killed))
    out['decision'] = 'slow tilt proposed for the forward ensemble (by amendment; shadow and owner proposal only, 2.12)' if (both and not killed) else \
        ('equal weights stay (rule met at both fees but killed in S3)' if killed else 'equal weights stay')
    return new, out

# ====================================================================================================================== (1)+(2) D12.4 rerun
def map_board_net(src, Hn=None, cost=COST):
    """M.map_board with a second return column net of `cost` per unit of one-way exposure change on the source's own grid (the first
    exposure is entered from cash); the rows and the gross columns are those of M.map_board"""
    g = src['grid'].astype(float); call = src['call'].reindex(g.index); H = src['H'] if Hn is None else Hn
    e = call.rolling(H, min_periods=1).mean()
    if src['shift']: e = e.shift(1)
    rg = g.pct_change(); de = e.diff().abs(); de = de.where(de.notna(), e.abs())
    df = pd.DataFrame(dict(x=e * rg, xn=e * rg - cost * de, r=rg, e=e, de=de)).dropna(subset=['x', 'r', 'e'])
    if src['label'] == 'left': day = df.index.floor('D')
    elif src['label'] == 'right': day = (df.index - pd.Timedelta(seconds=1)).floor('D')
    else: day = df.index
    gb = df.groupby(day)
    out = pd.DataFrame(dict(r=gb.x.apply(lambda v: float(np.prod(1 + v.values) - 1)), r_net=gb.xn.apply(lambda v: float(np.prod(1 + v.values) - 1)),
                            R=gb.r.apply(lambda v: float(np.prod(1 + v.values) - 1)), e=gb.e.mean(), turn=gb.de.sum()))
    out['e_in'] = out.e
    first = call.dropna().index.min()
    return out[(out.index >= (first.floor('D') if first is not None and first == first else out.index.min())) & (out.index <= M.S3END)]

def build_sources(P, key):
    """the D12.4 sources exactly as b_D12.compute builds them (same order, so the registered seeds apply)"""
    src = {}; checks = {}
    close = P.close; close = close[close.index <= lib.LAST_FULL]
    V7 = M.strat_frame(P.bench('V7ns', 'cex0')); V7z = M.strat_frame(P.bench('v7z', 'cex0'))
    R = close.pct_change().iloc[1:]
    for df in (V7, V7z): df['R'] = R.reindex(df.index)
    rb = pd.DataFrame(dict(r=V7.r - V7z.r, e_in=V7.e_in - V7z.e_in, e=V7.e - V7z.e)); rb['R'] = R.reindex(rb.index)
    src['V7ns'] = (V7, 1., 'core', T('2014-01-01')); src['range-bid'] = (rb, 1., 'sleeve (incremental, V7ns - v7z)', T('2014-01-01'))
    cbf, ldf, sinfo = M.sleeves(P, key); checks['sleeves'] = sinfo
    for df in (cbf, ldf): df['R'] = R.reindex(df.index)
    src['crash-buy'] = (cbf, 1., 'sleeve', T('2014-01-01')); src['ladder'] = (ldf, 1., 'sleeve', T('2014-01-01'))
    HI = P.harvest_inputs()
    hv85, D85 = M.harvest(P, key, HI, 85.); hv1k, _ = M.harvest(P, key, HI, 1000.)
    checks['b42_reproduction'] = M.reproduce_b42(P, D85); M.log('fix2: sleeves done; b42 reproduction', checks['b42_reproduction'].get('ok'))
    for df in (hv85, hv1k): df['R'] = R.reindex(df.index)
    src['harvest-85'] = (hv85, 1., 'sleeve', T('2016-01-01')); src['harvest-1000 (ref)'] = (hv1k, 1., 'sleeve (reference size)', T('2016-01-01'))
    bd, binfo = P.board(T('2016-01-01'), M.S3END); M.log('fix2: board forecasts done')
    for nm, s in bd.items():
        df = map_board_net(s); src[nm] = (df, s['horizon_days'], 'board forecaster', df.index.min())
        dv = map_board_net(s, 1); src[nm + ' (next-call variant)'] = (dv, max(s['horizon_days'] / s['H'], 1 / 24.), 'board forecaster (reference mapping)', dv.index.min())
    return src, binfo, checks

def run_D124_fix2(key, sources, board_info):
    """the registered windows with the registered seeds (must reproduce), then the 2.3 kill window, the Coin Metrics S3 split, the crowd
    sources' 2.3 windows and the net-of-cost reading (descriptive)"""
    res = dict(sources={}, board_info=board_info)
    for i, (nm, (df, Hd, kind, span0)) in enumerate(sources.items()):
        o = dict(kind=kind, horizon_days=Hd)
        w_span = (max(span0, df.dropna(subset=['r', 'R', 'e_in']).index.min()), M.WEND)
        for wn, w in (('span', w_span), ('S1', (max(lib.S1[0], w_span[0]), lib.S1[1])), ('S2', lib.S2), ('S3', M.S3W)):
            o[wn] = M.window_stats(df, key, Hd, SEED4 + 7 * i + {'span': 0, 'S1': 1, 'S2': 2, 'S3': 3}[wn], w)
        s0 = SEED4 + 100000 + 10 * i
        o['S3_cm'] = M.window_stats(df, key, Hd, s0 + 0, S3CM); o['S3_post_cm'] = M.window_stats(df, key, Hd, s0 + 1, S3POST)
        if nm in CROWD:
            o['S1_23'] = M.window_stats(df, key, Hd, s0 + 2, (max(BD['S1'][0], w_span[0]), BD['S1'][1])); o['S2_23'] = M.window_stats(df, key, Hd, s0 + 3, BD['S2'])
            o['windows_23'] = 'binance_deriv (2.3): S1 2020-09-01..2023-06-30 from the first call, S2 2023-07-01..2025-12-08'
        if 'r_net' in df:
            dn = df.copy(); dn['r'] = dn['r_net']
            w1 = (max(BD['S1'][0], w_span[0]), BD['S1'][1]) if nm in CROWD else (max(lib.S1[0], w_span[0]), lib.S1[1]); w2 = BD['S2'] if nm in CROWD else lib.S2
            o['net2bp'] = dict(span=M.window_stats(dn, key, Hd, s0 + 4, w_span), S1=M.window_stats(dn, key, Hd, s0 + 5, w1), S2=M.window_stats(dn, key, Hd, s0 + 6, w2),
                               turnover_yr=float(M.wcut(df.turn, w_span).sum() / (len(M.wcut(df.turn, w_span)) / 365.)), cost_per_unit=COST)
        sp = o['span']; ci = (sp.get('boot') or {}).get('ci95_yr')
        edge = bool(sp.get('excess_yr') is not None and sp['excess_yr'] > 0 and ci is not None and ci[0] > 0)
        def kill(s3):
            if s3.get('excess_yr') is None or s3.get('n', 0) < 60: return None, False
            k = not (s3['excess_yr'] > 0); se = (s3.get('boot') or {}).get('se_yr')
            return k, bool(k and se is not None and s3['excess_yr'] < -se)
        kw = 'S3_cm' if nm in CM_NO_FALLBACK else 'S3'
        o['kill_window'] = 'S3_cm' if nm in CM_NO_FALLBACK else 'S3'
        o['kill_window_dates'] = [str(S3CM[0].date()), str(S3CM[1].date())] if nm in CM_NO_FALLBACK else [str(M.S3W[0].date()), str(M.S3W[1].date())]
        o['cm_inputs'] = CM_INPUTS.get(nm)
        killed = contradicted = False
        if edge:
            k, c = kill(o[kw])
            if k is None: o['s3_note'] = 'S3 kill not applicable (no S3 rows)'
            else: killed, contradicted = k, c
            if nm in CM_NO_FALLBACK: o['s3_note'] = f'S3 kill read on the 2.3 Coin Metrics window {S3CM[0].date()}..{S3CM[1].date()}; {S3POST[0].date()}..{S3POST[1].date()}: S3 kill not applicable (inputs missing)'
        o['label'] = 'edge' if (edge and not killed) else ('edge killed in S3' if edge else 'average exposure')
        o['contradicted_in_S3'] = contradicted; o['edge_pre_s3'] = edge; o['reference'] = bool('(ref)' in nm or 'variant' in nm)
        # the registered reading (full S3 for every source) and the Coin Metrics window for every source, beside
        kf, cf = kill(o['S3']) if edge else (False, False); kc, cc = kill(o['S3_cm']) if edge else (False, False)
        o['label_full_s3'] = 'edge' if (edge and not kf) else ('edge killed in S3' if edge else 'average exposure')
        o['label_cm_s3'] = 'edge' if (edge and not kc) else ('edge killed in S3' if edge else 'average exposure')
        res['sources'][nm] = o
    res['n'] = int(sum(v['span'].get('n', 0) for v in res['sources'].values()))
    res['edge_sources'] = [k for k, v in res['sources'].items() if v['label'] == 'edge' and not v['reference']]
    res['edge_reference_rows'] = [k for k, v in res['sources'].items() if v['label'] == 'edge' and v['reference']]
    return res

# ====================================================================================================================== run
def strip(x): return M.jsonable(x)

def main():
    t0 = time.time(); M.LOGF = os.path.join(M.OUTD, 'run_log.txt')
    pre = lib.check_prereg(); lib.check_snapshot(); M.log('fix round 2 start; PREREG', pre[:16])
    p = os.path.join(M.OUTD, 'D12.json'); res = json.load(open(p))
    if not res.get('fix1'): raise SystemExit('fix round 1 missing')
    if res.get('fix2'): raise SystemExit('fix round 2 already applied')
    R = lib.register(); R.require(res['keys']['D12.4']); R.require(res['keys_fix1']['D12_1'])
    files = M.code_files() + [os.path.join(HERE, 'b_D12_fix1.py'), os.path.abspath(__file__)]
    a1, b1 = M.WINDOWS['D12.1']; a4, b4 = M.WINDOWS['D12.4']
    k1 = R.register('deterministic', M.NAMES['D12.1'] + ' (batch D12)', dict(M.CONFIG['D12.1'], fix='fix round 2: Ledoit-Wolf studentized CI (2.8 primary), D-D12-12'),
                    (str(a1.date()), str(b1.date())), files, kind='variant', note='fix round 2 (2.14): Ledoit-Wolf studentized CI of G, the primary method of 2.8')
    k4 = R.register('deterministic', M.NAMES['D12.4'] + ' (batch D12)', dict(M.CONFIG['D12.4'], fix='fix round 2: 2.3 Coin Metrics S3 window for p9_dir0e; 2.3 Binance windows for the crowd sources; net of 2 bp (descriptive)'),
                    (str(a4.date()), str(b4.date())), files, kind='variant', note='fix round 2 rerun (2.14): S3 kill on the 2.3 Coin Metrics window for sources without a fallback; D-D12-11, D-D12-13')
    R.vault_open('D12 fix round 2'); M.log('registered D12.1 variant', k1[:16], 'D12.4 variant', k4[:16], '+ vault_open')
    M.sharpe = F1.sharpe_fixed; M.sharpe_rows = F1.sharpe_rows_fixed
    P = M.Real()
    # ---- D12.1
    t1 = time.time(); old1 = res['entries']['D12.1']
    new1, lw = run_D121_lw(P, k1, old1)
    chk1 = F1.compare_old_new({k: v for k, v in old1.items() if k != 'secs'}, M.jsonable({k: v for k, v in new1.items() if not k.startswith('_') and k != 'secs'}))
    M.log('fix2 D12.1: recomputation filled', chk1['n_filled'], 'changed', chk1['n_changed'], 'max diff', chk1['max_abs_diff_existing'], '; LW decision:', lw['decision'],
          '; f0 ci', [round(x, 3) for x in lw['fees']['f0']['PRE_POST']['ci95_sym']], 'f25 ci', [round(x, 3) for x in lw['fees']['f25']['PRE_POST']['ci95_sym']])
    R.update(k1, 'ran', n=new1['n'], note='fix round 2: Ledoit-Wolf studentized CI')
    st1 = 'passed' if lw['decision'].startswith('slow tilt proposed') else 'failed'
    R.update(k1, st1, n=new1['n'], note=M.NOTES['D12.1'] + ' (fix round 2: Ledoit-Wolf studentized CI, the primary method of 2.8)')
    e1 = copy.deepcopy(old1); e1['studentized'] = strip(lw); e1['decision_registered_percentile'] = old1['decision']; e1['decision'] = lw['decision']
    e1['rule_met_both_fees'] = lw['rule_met_both_fees']; e1['primary_ci'] = 'Ledoit-Wolf studentized (symmetric), 2.8; the percentile CI is printed beside'
    e1['secs_fix2'] = round(time.time() - t1, 1)
    # ---- D12.4
    t1 = time.time(); old4 = res['entries']['D12.4']
    src, binfo, checks = build_sources(P, k4)
    new4 = run_D124_fix2(k4, src, binfo); new4['secs'] = round(time.time() - t1, 1)
    reg_w = ('span', 'S1', 'S2', 'S3')
    chk4 = F1.compare_old_new({nm: {w: o[w] for w in reg_w} for nm, o in old4['sources'].items()},
                              M.jsonable({nm: {w: o[w] for w in reg_w} for nm, o in new4['sources'].items()}))
    lab = {nm: (old4['sources'][nm]['label'], new4['sources'][nm]['label']) for nm in new4['sources'] if old4['sources'].get(nm, {}).get('label') != new4['sources'][nm]['label']}
    M.log('fix2 D12.4: registered windows changed', chk4['n_changed'], 'max diff', chk4['max_abs_diff_existing'], '; label changes', lab)
    R.update(k4, 'ran', n=new4['n'], note='fix round 2 rerun')
    st4 = 'passed' if new4['edge_sources'] else 'failed'
    R.update(k4, st4, n=new4['n'], note=M.NOTES['D12.4'] + ' (fix round 2 rerun)')
    # ---- daily file check and outputs
    old_daily = pd.read_csv(os.path.join(M.OUTD, 'D12_4_daily.csv.gz'), index_col=0, parse_dates=True)
    daily = {}
    for nm, (df, *_r) in src.items():
        for c in ('r', 'R', 'e_in'): daily[f'{nm}|{c}'] = df[c]
        if 'r_net' in df: daily[f'{nm}|r_net2bp'] = df['r_net']
    daily = pd.DataFrame(daily)
    common = [c for c in old_daily.columns if c in daily.columns]
    dd = (daily[common].reindex(old_daily.index) - old_daily[common]).abs(); rel = float(np.nanmax((dd / old_daily[common].abs().clip(lower=1e-6)).values))
    checks['daily_file_reproduction'] = dict(columns=len(common), max_abs_diff=float(np.nanmax(dd.values)), max_rel_diff=rel, ok=bool(rel < 1e-6))
    res.setdefault('superseded', {})[f"D12.4|{res['keys']['D12.4'][:16]}"] = old4
    res['superseded'][f"D12.1|fix1|{res['keys_fix1']['D12_1'][:16]}"] = old1
    res['entries']['D12.1'] = M.jsonable(e1); res['entries']['D12.4'] = M.jsonable(new4)
    res['keys_fix2'] = dict(D12_1=k1, D12_4=k4)
    res['final_status']['D12.1'] = st1; res['final_status']['D12.4'] = st4
    res['fix2'] = dict(note='D-D12-11 (2.3 Coin Metrics S3 window, D12.4), D-D12-12 (Ledoit-Wolf studentized CI, D12.1), D-D12-13 (crowd sources on the 2.3 Binance windows; net of 2 bp, descriptive), D-D12-5 (omitted sources listed)',
                       compare_D121_with_fix1=chk1, compare_D124_registered_windows=chk4, label_changes=lab, checks=M.jsonable(checks),
                       utc=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t0)), secs=round(time.time() - t0, 1), prereg_sha256_before=pre, prereg_sha256_after=lib.check_prereg(),
                       bD12_sha256=lib.sha256_file(os.path.join(HERE, 'b_D12.py')), bD12_fix1_sha256=lib.sha256_file(os.path.join(HERE, 'b_D12_fix1.py')),
                       bD12_fix2_sha256=lib.sha256_file(os.path.abspath(__file__)))
    json.dump(res, open(p, 'w'), indent=1, default=str)
    daily.to_csv(os.path.join(M.OUTD, 'D12_4_daily.csv.gz'), float_format='%.8g')
    rows = []
    for nm, o in new4['sources'].items():
        ws = [('span', o['span']), ('S1', o['S1']), ('S2', o['S2']), ('S3', o['S3']), ('S3_cm', o['S3_cm']), ('S3_post_cm', o['S3_post_cm'])]
        if 'S1_23' in o: ws += [('S1_23', o['S1_23']), ('S2_23', o['S2_23'])]
        if 'net2bp' in o: ws += [('span_net2bp', o['net2bp']['span']), ('S1_net2bp', o['net2bp']['S1']), ('S2_net2bp', o['net2bp']['S2'])]
        for wn, s in ws:
            if s.get('n', 0) < 60: continue
            rows.append(dict(source=nm, window=wn, n=s['n'], first=s['first'], last=s['last'], ebar=s['ebar'], mean_r_yr=s['mean_r_yr'], avg_exposure_part_yr=s['avg_exposure_part_yr'],
                             excess_yr=s['excess_yr'], ci95_lo=(s.get('boot') or {}).get('ci95_yr', [None, None])[0], ci95_hi=(s.get('boot') or {}).get('ci95_yr', [None, None])[1],
                             se_yr=(s.get('boot') or {}).get('se_yr'), jensen_alpha_yr=s['jensen']['alpha_yr'], jensen_t=s['jensen']['alpha_t_nw'], beta=s['jensen']['beta'],
                             tm_gamma=s['tm']['gamma'], tm_gamma_t=s['tm']['gamma_t_nw'], label=o['label'] if wn == 'span' else None,
                             label_full_s3=o['label_full_s3'] if wn == 'span' else None, kill_window=o['kill_window'] if wn == 'span' else None))
    pd.DataFrame(rows).to_csv(os.path.join(M.OUTD, 'D12_4_sources.csv'), index=False, float_format='%.6g')
    lw_rows = []
    for fk, x in lw['fees'].items():
        for cmp_, r in x.items():
            lw_rows.append(dict(fee=fk, contrast=cmp_, G=r['G'], G_registered_estimator=r.get('G_registered_estimator'), se=r['se'], t=r['t'], ci95_sym_lo=r['ci95_sym'][0], ci95_sym_hi=r['ci95_sym'][1],
                                ci90_sym_lo=r['ci90_sym'][0], ci90_sym_hi=r['ci90_sym'][1], ci95_eqt_lo=r['ci95_eqt'][0], ci95_eqt_hi=r['ci95_eqt'][1], p_two=r['p_two'], p_one_pos=r['p_one_pos'],
                                rule_met=r.get('rule_met')))
    pd.DataFrame(lw_rows).to_csv(os.path.join(M.OUTD, 'D12_1_studentized.csv'), index=False, float_format='%.6g')
    shutil.rmtree(M.TMP, ignore_errors=True)
    M.log('fix round 2 finished', res['fix2']['secs'], 's; statuses', res['final_status'])

def dev(seed=11):
    """development on synthetic series (2.13): checks the Ledoit-Wolf pieces against lib_stats.ledoit_wolf_sharpe; nothing real is read"""
    import lib_stats as LS
    rng = np.random.default_rng(seed); n = 1500
    x = rng.standard_t(4, n) * .03 + .001; y = .6 * x + rng.standard_t(4, n) * .02
    with lib.temp_register() as REG:
        k = REG.register('deterministic', 'dev', {}, ('a', 'b'))
        ref = LS.ledoit_wolf_sharpe(x, y, B=200, block=10, seed=1, key=k)
    g, v = lw_window(np.c_[x, y], np.array([1., -1.]), 10)
    print('diff', g * math.sqrt(365), ref['diff_ann'], 'se', math.sqrt(v * 365), ref['se_ann'])
    XA = rng.standard_normal((2000, 9)) * .03 + .0005; XB = rng.standard_normal((1400, 9)) * .03
    XA[:, 7:] = 0.; c = np.array([1 / 3.] * 3 + [-1 / 6.] * 6)
    IA = cbb_idx(2000, 2000, 10, rng); IB = cbb_idx(1400, 2000, 10, rng)
    r = lw_contrast(XA, XB, c, 10, 10, IA, IB); print({k: r[k] for k in ('G', 'se', 't', 'ci95_sym', 'ci95_eqt', 'p_two')})
    # size check under the null (no difference between the windows): the 95% CI should cover 0 about 95% of the time
    cov = 0; reps = 60
    for j in range(reps):
        XA = rng.standard_t(5, (1200, 9)) * .03; XB = rng.standard_t(5, (900, 9)) * .03
        r = lw_contrast(XA, XB, c, 10, 10, cbb_idx(1200, 400, 10, rng), cbb_idx(900, 400, 10, rng)); cov += r['ci95_sym'][0] <= 0 <= r['ci95_sym'][1]
    print('coverage under the null', cov / reps)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev': dev()
    else: print('usage: b_D12_fix2.py run | dev')
