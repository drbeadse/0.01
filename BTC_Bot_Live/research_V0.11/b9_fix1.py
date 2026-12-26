"""research_V0.11 batch B9, fix round 1 (adversarial verification of the registered B9 run: four minor findings, no serious one).

b9_addons.py and b8_addons.py are NOT edited (their SHA-256 are asserted equal to the registered files named in B9.json: b9_addons.py
8d8495e464bb..., b8_addons.py 51db1256e58b...). No arm is rerun and no verdict is re-chosen. What this round does (repeated in
RESULTS_B9.md, 'Fix round 1' and 'Verification log'):

1. MSE OF LOG RV FOR B9.2 (finding 1; D-B9-17). PREREG B9.2's Metric line names 'QLIKE and MSE of log RV'; the registered run computed and
   reported only QLIKE. The B9.2 forecasts are recomputed with the registered module's own functions (b92_inputs, b8_addons.var_forecast,
   walk_gbm on the reference's schedule) and first reproduced against B9.json (every registered S1 / S2 QLIKE cell of both arms and the
   descriptive GBM-without-attention cells; asserted, max abs diff <= 1e-9). MSE of log RV is then scored on the same origins with B7.1's
   definition (the only earlier F-VOL implementation of this metric, b7_forecasts.eval_race): (log RV - log f)^2, RV the realized h-day RV5
   variance and f the same variance forecast that QLIKE scores (with the reference's Duan factor, D-B8-3); relative gain 1 - MSE(arm) /
   MSE(benchmark) and the one-sided DM-HLN as for QLIKE (lag max(h - 1, 5)). Beside it, the log forecast without the Duan factor (2 y-hat,
   the log model's own point forecast of log RV) is scored the same way. Neither decides: the registered reading (the pass's DM t on QLIKE,
   F-VOL's loss, as the module docstring fixed before the run) stands; each arm's rule is re-read with the DM t on MSE in place of the QLIKE t,
   with both t, and on MSE alone, and printed.
2. B9.1-s2 LABEL (finding 2; D-B9-19). verdicts['B9.1-s2'].status 'failed' -> 'not run (gated by stage 1)' (PREREG 2.12: a gated arm is
   recorded as not run with its reason); the registered label is kept beside (status_registered_run). The trial register already has it
   archived with the reason, so it is not touched; its F-VOL family p stays 1.
3. B9.3 (2) BENCHMARK (finding 3). No change: D-B9-15 stands (fixed on synthetic null worlds before the run). The comparison with
   har5_cal_bc as written is re-read from B9.json against the arm's own rule and printed with its p-values.
4. DOCUMENTATION (finding 4; D-B9-18). (1) B9.1's H1 cells start at the first forecast origin 2017-12-31 (target day 2018-01-01), n = 730,
   not at 2018-01-01 as D-B9-2 said, while PREREG 2.5 scores F-VOL arms from 2018-01-01. The registered numbers stand (they decided); the
   2.5-consistent H1 cells (origins 2018-01-01..2019-12-30, n = 729) are printed with each stage-1 rule re-read (as B8's D-B8-20). The
   B9.1 forecasts are recomputed with the registered b91_models and first reproduced against B9.json (H1 and H2 of both stage-1 arms).
   (2) D-B9-3 and the module docstring said 'traded (flag-0) minutes'; the code (daily_ohlcv) uses every minute with flag != 1 (flags 0, 2
   and 3), which is what PREREG 2.1 prescribes (flag-1 zero-volume minutes are excluded from trade-based features). The text is corrected in
   RESULTS_B9.md; the registered module's docstring is left as run (its SHA-256 is part of every B9 trial key). The minute counts by flag
   behind the B9.1 inputs are printed. (3) The registered StepM cross-check covered B9's arms only. A StepM over the whole F-VOL family is
   added (a cross-check; Holm stays primary, D6.2): the members of the three batches' own StepM cross-checks in one test, one 1-day loss-
   differential series per member on the F-VOL windows S1 and S2 (B7.1's 10 passable arms at 1 day, B8's 14 arms with its hourly arms
   averaged per day, B9's 7 arms that ran with B9.3-3's weekly 7-day series), 5,000 draws, seeds lib.seed_of(90) + 11 (S1) and + 12 (S2).
   The B7.1 and B8 series are rebuilt from their registered forecast files (out/B7/B7_1_forecasts_h1.csv.gz on each race's common scored
   origins; out/B8/B8_daily_forecasts_h1.csv.gz, out/B8/B8_hourly_forecasts.csv.gz) and their window gains checked against B7.json and
   B8.json; B9's come from the recomputed forecasts (B9.3-3 from out/B9/B9_3_3_band_losses_h7.csv.gz), checked by reproducing B9's
   registered StepM t.
No S3 row is scored (no vault_open). Trial counting (2.9, the D-L7 convention of B6's and B8's fix rounds): one infrastructure record
('research' kind, family 'infrastructure'; not a hypothesis test), registered before the computation and marked ran after it; every DM and
StepM call runs under its key.
Outputs: out/B9/B9.json gains a 'fix_round_1' key (the registered content is kept; only verdicts['B9.1-s2'] is relabelled, with the registered
label beside), out/B9/run_log_fix1.txt; RESULTS_B9.md is rewritten by `report` (b9_addons.report with the corrected deviation texts, then
the post-run reading, the fix-round section and the verification log).
Usage: python3 b9_fix1.py dev (synthetic minutes, throw-away register, no reproduction assert, no family StepM value printed)
       | run (once, real data) | report."""
import os
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMEXPR_NUM_THREADS'): os.environ.setdefault(_v, '1')
import sys, json, time, argparse
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import b8_addons as B8
import b9_addons as B9

T = lib.T
REGISTERED_SHA = {'b9_addons.py': '8d8495e464bbf2af65dd5eb72f79546f64a0f80fc624e85fd3f47ec0efb89a82',
                  'b8_addons.py': '51db1256e58bbd816e42f9b5d6ac20eb365f9c807ac096fdd6ebafa084ec4fdb'}
FIRST_ORIGIN = T('2017-12-31')
H1_25 = (T('2018-01-01'), B9.W91['H1'][1])             # B9.1 H1 with origins from 2018-01-01 (PREREG 2.5)
INFRA_NAME = 'batch B9 fix round 1: MSE of log RV for B9.2, one-origin H1 reading of B9.1, whole-F-VOL StepM cross-check (not a hypothesis test)'
SEED_FVOL = {'S1': lib.seed_of(90) + 11, 'S2': lib.seed_of(90) + 12}
FWIN = {'S1': B9.S1F, 'S2': B9.S2F}
LOGF = None
READING_HEAD = '## Reading (written after the run; it changes no verdict)'

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    return B9.code_files() + [os.path.join(HERE, 'b9_fix1.py')]

def diff(mine, reg, keys=('n', 'gain', 'dm', 'p')):
    """max abs difference of n, gain, dm, p (and the first origin) between a recomputed cell and the registered one"""
    out = 0.
    for k in keys:
        a, b = mine.get(k), reg.get(k)
        if a is None and b is None: continue
        if a is None or b is None: return float('inf')
        out = max(out, abs(float(a) - float(b)))
    if mine.get('first') != reg.get('first'): return float('inf')
    return out

def cell(c, extra=()):
    return {k: c.get(k) for k in ('n', 'first', 'last', 'gain', 'dm', 'p') + tuple(extra) if k in c}

# ===================================================================================================================== MSE of log RV
def cmp_mse(fr, fa, Fh, win, h, key, fac=None):
    """MSE of log RV on exactly the origins of b8_addons.cmp_d (window, finite forecasts, RV > 0); fac: divide both forecasts by the
    reference's Duan factor (the log model's own point forecast of log RV)"""
    rv, idx = Fh['rv'], Fh['idx']
    m = B8.wmask(idx, win, h) & np.isfinite(fr) & np.isfinite(fa) & np.isfinite(rv) & (rv > 0)
    if m.sum() < 30: return dict(n=int(m.sum()), gain=None, p=1., dm=None, ok=False)
    f_r, f_a = (fr[m], fa[m]) if fac is None else (fr[m] / fac[m], fa[m] / fac[m])
    lr = np.log(rv[m]); er = (lr - np.log(f_r)) ** 2; ea = (lr - np.log(f_a)) ** 2; d = er - ea
    dm = LS.dm_hln(d, h=h, key=key)
    return dict(n=int(m.sum()), first=str(idx[m][0].date()), last=str(idx[m][-1].date()), mse_ref=float(er.mean()), mse_arm=float(ea.mean()),
                gain=float(1 - ea.mean() / er.mean()), dm=float(dm['stat']), p=float(dm['p_one']), lag=int(dm['lag']), ok=True)

def b92_forecasts(D, F, REF):
    """exactly run_b92's forecasts (linear; GBM with and without the attention terms; the reference's Duan factor)"""
    FC = {}
    for h in (1, 7):
        Fh = F[h]; x0, xn = B9.b92_inputs(D, Fh)
        fa = B8.var_forecast(Fh, h, x0)
        g0p, _ = B9.walk_gbm(Fh['X'], Fh['ly'], h); g1p, _ = B9.walk_gbm(np.c_[Fh['X'], xn], Fh['ly'], h)
        FC[h] = dict(ref=REF[h], lin=fa, g0=np.exp(2 * g0p) * Fh['fac'], g1=np.exp(2 * g1p) * Fh['fac'])
    return FC

def b92_cells():
    """(arm, cell name, benchmark, model, h, window name) of every registered S1 / S2 cell, plus the descriptive GBM-without-attention cells"""
    out = []
    for h in (1, 7):
        for w in B9.W92:
            out.append(('B9.2-linear', f'{w}_h{h}', 'ref', 'lin', h, w))
            out.append(('B9.2-gbm', f'{w}_h{h}_vs_gbm0', 'g0', 'g1', h, w))
            out.append(('B9.2-gbm', f'{w}_h{h}_vs_har', 'ref', 'g1', h, w))
            out.append(('B9.2-gbm0', f'{w}_h{h}', 'ref', 'g0', h, w))
    return out

def run_mse(FC, F, R9, Kinf, real):
    rep = {}; Q = {}; M = {}; MU = {}
    for arm, nm, b, a, h, w in b92_cells():
        win = B9.W92[w]; Fh = F[h]
        q = B8.cmp_d(FC[h][b], FC[h][a], Fh['rv'], Fh['idx'], win, h, Kinf)
        reg = R9['B9.2-gbm'][f'gbm0_vs_har_h{h}'][w] if arm == 'B9.2-gbm0' else R9[arm]['cells'][nm]
        rep[f'{arm}|{nm}'] = diff(q, reg); Q[(arm, nm)] = q
        M[(arm, nm)] = cmp_mse(FC[h][b], FC[h][a], Fh, win, h, Kinf)
        MU[(arm, nm)] = cmp_mse(FC[h][b], FC[h][a], Fh, win, h, Kinf, fac=Fh['fac'])
        if M[(arm, nm)]['n'] != q['n']: raise RuntimeError(f'MSE origins differ from QLIKE origins: {arm} {nm}')
    rep_max = float(max(rep.values()))
    if real and rep_max > 1e-9: raise RuntimeError(f'registered B9.2 cells not reproduced: max diff {rep_max}: {rep}')
    log('B9.2 reproduction max abs diff', rep_max)
    tab = {}
    for (arm, nm), q in Q.items():
        tab.setdefault(arm, {})[nm] = dict(qlike=cell(q, ('qlike_ref', 'qlike_arm')), mse=cell(M[(arm, nm)], ('mse_ref', 'mse_arm')),
                                           mse_no_duan=cell(MU[(arm, nm)], ('mse_ref', 'mse_arm')))
    readings = {}
    for defn, MM in (('mse', M), ('mse_no_duan', MU)):
        rl = {}; L = {nm: (Q[('B9.2-linear', nm)], MM[('B9.2-linear', nm)]) for arm, nm, *_ in b92_cells() if arm == 'B9.2-linear'}
        c = {}
        for nm, (q, m) in L.items(): c[f'{nm}_mse_dm_ge_2'] = bool(m['ok'] and m['dm'] >= 2); c[f'{nm}_qlike_gain_ge_.02'] = bool(q['ok'] and q['gain'] >= .02)
        rl['dm_on_mse_in_place_of_qlike'] = dict(met=all(c.values()), failing=[k for k, v in c.items() if not v])
        c2 = dict(c)
        for nm, (q, m) in L.items(): c2[f'{nm}_qlike_dm_ge_2'] = bool(q['ok'] and q['dm'] >= 2)
        rl['dm_on_both'] = dict(met=all(c2.values()), failing=[k for k, v in c2.items() if not v])
        c3 = {}
        for nm, (q, m) in L.items(): c3[f'{nm}_mse_dm_ge_2'] = bool(m['ok'] and m['dm'] >= 2); c3[f'{nm}_mse_gain_ge_.02'] = bool(m['ok'] and m['gain'] >= .02)
        rl['mse_alone'] = dict(met=all(c3.values()), failing=[k for k, v in c3.items() if not v])
        rg = {}; G = {nm: (Q[('B9.2-gbm', nm)], MM[('B9.2-gbm', nm)]) for arm, nm, *_ in b92_cells() if arm == 'B9.2-gbm'}
        c = {f'{nm}_mse_dm_ge_2': bool(m['ok'] and m['dm'] >= 2) for nm, (q, m) in G.items()}
        rg['dm_on_mse_in_place_of_qlike'] = dict(met=all(c.values()), failing=[k for k, v in c.items() if not v])
        c2 = dict(c); c2.update({f'{nm}_qlike_dm_ge_2': bool(q['ok'] and q['dm'] >= 2) for nm, (q, m) in G.items()})
        rg['dm_on_both'] = dict(met=all(c2.values()), failing=[k for k, v in c2.items() if not v])
        readings[defn] = {'B9.2-linear': rl, 'B9.2-gbm': rg}
    out = dict(reproduction=dict(max_abs_diff=rep_max, cells=rep), table=tab, readings=readings,
               registered_rule_met={a: bool(R9[a]['rule_met']) for a in ('B9.2-linear', 'B9.2-gbm')},
               any_reading_met=bool(any(x['met'] for d_ in readings.values() for arm in d_.values() for x in arm.values())))
    return out

# ===================================================================================================================== B9.1 H1 from 2018-01-01
def run_h1(D, F, L1, R9, Kinf, real):
    fb, fa, pb, pa, _ = B9.b91_models(D, F, L1)
    first5 = str(pd.DatetimeIndex(F[1]['idx'])[np.flatnonzero(np.isfinite(fb))[0]].date())
    first1 = str(pd.DatetimeIndex(L1['idx'])[np.flatnonzero(np.isfinite(pb))[0]].date())
    rep = {}
    for w, win in B9.W91.items():
        rep[f'B9.1-s1-logloss|{w}'] = diff(B9.cmp_ll(pb, pa, L1['y'], L1['idx'], win, 1, Kinf), R9['B9.1-s1-logloss']['cells'][w])
        rep[f'B9.1-s1-qlike|{w}'] = diff(B8.cmp_d(fb, fa, F[1]['rv'], F[1]['idx'], win, 1, Kinf), R9['B9.1-s1-qlike']['cells'][w])
    rep_max = float(max(rep.values()))
    if real and (rep_max > 1e-9 or first5 != str(FIRST_ORIGIN.date()) or first1 != str(FIRST_ORIGIN.date())):
        raise RuntimeError(f'registered B9.1 cells not reproduced: first origins {first5} {first1}, max diff {rep_max}: {rep}')
    log('B9.1 reproduction', first5, first1, rep_max)
    cl = B9.cmp_ll(pb, pa, L1['y'], L1['idx'], H1_25, 1, Kinf); cq = B8.cmp_d(fb, fa, F[1]['rv'], F[1]['idx'], H1_25, 1, Kinf)
    adj = B9.holm([cl['p'], cq['p']]); cl['holm2'] = adj[0]; cq['holm2'] = adj[1]
    rd = {}
    for arm, c, bar in (('B9.1-s1-logloss', cl, .01), ('B9.1-s1-qlike', cq, .02)):
        r = R9[arm]; cond = dict(r['conditions'])
        cond[f'H1_gain_ge_{bar:g}'] = bool(c['ok'] and c['gain'] >= bar); cond['H1_holm2_p_lt_.05'] = bool(c['ok'] and c['holm2'] < .05)
        rd[arm] = dict(window='H1 origins from 2018-01-01 (PREREG 2.5)', registered=cell(r['cells']['H1'], ('holm2',)), reading=cell(c, ('holm2', 'brier_gain', 'brier_dm')),
                       conditions=cond, rule_met=all(cond.values()), rule_met_registered=bool(r['rule_met']),
                       family_p=float(max(c['p'], r['cells']['H2']['p'])), family_p_registered=float(r['family_p']))
    return dict(first_forecast_origin=dict(rv5=first5, rv1=first1), reproduction=dict(max_abs_diff=rep_max, cells=rep), readings=rd,
                verdict_changes=[a for a, x in rd.items() if x['rule_met'] != x['rule_met_registered']])

# ===================================================================================================================== whole-F-VOL StepM
def b71_members(Kinf):
    d = pd.read_csv(os.path.join(lib.OUT, 'B7', 'B7_1_forecasts_h1.csv.gz'))
    J7 = json.load(open(os.path.join(lib.OUT, 'B7', 'B7.json')))['B7.1']['h']['1']
    idx = pd.DatetimeIndex(pd.to_datetime(d.origin, utc=True)); rv = d.realized.values; ref = d.ref.values
    S = {}; chk = {}
    for w, win in FWIN.items():
        m0 = B8.wmask(idx, win, 1) & np.isfinite(rv) & (rv > 0) & np.isfinite(ref)
        mm = m0 & np.all([np.isfinite(d[a].values) for a in B8.B71_PASSABLE if a != 'j2'], 0)       # the main race's common origins (eval_race)
        jw = tuple(T(x) for x in J7['j_windows'][w]['window'])                                         # the j race's own window (B7: S1 from 2020-09-01)
        mj = B8.wmask(idx, jw, 1) & np.isfinite(rv) & (rv > 0) & np.isfinite(ref) & np.isfinite(d.j1.values) & np.isfinite(d.j2.values)
        S[w] = {}
        for a in B8.B71_PASSABLE:
            m = mj if a == 'j2' else mm; qr = LS.qlike(rv[m], ref[m]); qa = LS.qlike(rv[m], d[a].values[m])
            S[w][f'B7.1-{a}'] = pd.Series(qr - qa, index=idx[m])
            reg = J7['j_windows' if a == 'j2' else 'windows'][w]
            chk[f'B7.1-{a}|{w}'] = dict(n=int(m.sum()), n_registered=int(reg['n']), gain=float(1 - qa.mean() / qr.mean()), gain_registered=float(reg['arms'][a]['gain']))
    return S, chk

def b8_members(Kinf):
    e = pd.read_csv(os.path.join(lib.OUT, 'B8', 'B8_daily_forecasts_h1.csv.gz')); R8 = json.load(open(os.path.join(lib.OUT, 'B8', 'B8.json')))['results']
    idx = pd.DatetimeIndex(pd.to_datetime(e.iloc[:, 0], utc=True))
    hf = pd.read_csv(os.path.join(lib.OUT, 'B8', 'B8_hourly_forecasts.csv.gz')); ts = pd.DatetimeIndex(pd.to_datetime(hf.t, utc=True))
    hourly = {'B8.3-dst': ('ref_h1', 'dst', 'rv_h1', 1), 'B8.4-intraday-1h': ('ref_h1', 'intraday_1h', 'rv_h1', 1), 'B8.4-intraday-6h': ('ref_h6', 'intraday_6h', 'rv_h6', 6)}
    S = {}; chk = {}
    for w, win in FWIN.items():
        S[w] = {}; key = f'{w}F'
        for a in B8.DAILY_H1:
            c = B8.cmp_d(e.ref_h1.values, e[a].values, e.rv_h1.values, idx, win, 1, Kinf, keep=True); S[w][a] = c['_d']
            chk[f'{a}|{w}'] = dict(n=c['n'], n_registered=R8[a][key]['n'], gain=c['gain'], gain_registered=R8[a][key]['gain'])
        for a, (rc, ac, vc, h) in hourly.items():
            c = B8.cmp_h(hf[rc].values, hf[ac].values, hf[vc].values, ts, win, h, Kinf, keep=True); s = c['_d']; S[w][a] = s.groupby(s.index.normalize()).mean()
            chk[f'{a}|{w}'] = dict(n=c['n'], n_registered=R8[a][key]['n'], gain=c['gain'], gain_registered=R8[a][key]['gain'])
    return S, chk

def b9_members(D, F, REF, L1, FC92, Kinf, R9):
    """B9's StepM series exactly as run_b91 / run_b92 / run_b93 build their S1F / S2F cells (B9.3-3 from its registered loss file)"""
    fb, fa, pb, pa, _ = B9.b91_models(D, F, L1); idx = F[1]['idx']
    xd, xp, av = B9.dvol_cols(D, idx); f31a = B8.var_forecast(F[1], 1, np.c_[xd, av]); f31b = B8.var_forecast(F[1], 1, np.c_[xp, av])
    xb, ab = B9.late_input(D.iv_bv, idx, B9.BV0); f32a = B8.var_forecast(F[1], 1, np.c_[xb, ab]); f32b = B8.var_forecast(F[1], 1, ab[:, None])
    g = pd.read_csv(os.path.join(B9.OUTD, 'B9_3_3_band_losses_h7.csv.gz')); gi = pd.DatetimeIndex(pd.to_datetime(g.iloc[:, 0], utc=True))
    days = pd.date_range(T('2016-01-01'), lib.LAST_FULL, freq='D', tz='UTC'); g = g.set_index(gi).reindex(days)
    have = np.all([np.isfinite(g[f'{p}_{k}'].values) for p in ('crps7', 'is7') for k in ('har', 'dvol', 'comb')], 0)
    rv1 = F[1]['rv']; S = {}; chk = {}
    for w, win in FWIN.items():
        s = {}
        s['B9.1-s1-logloss'] = B9.cmp_ll(pb, pa, L1['y'], L1['idx'], win, 1, Kinf, keep=True)
        s['B9.1-s1-qlike'] = B8.cmp_d(fb, fa, rv1, idx, win, 1, Kinf, keep=True)
        s['B9.2-linear'] = B8.cmp_d(FC92[1]['ref'], FC92[1]['lin'], rv1, idx, win, 1, Kinf, keep=True)
        s['B9.2-gbm'] = B8.cmp_d(FC92[1]['g0'], FC92[1]['g1'], rv1, idx, win, 1, Kinf, keep=True)
        s['B9.3-1'] = B8.cmp_d(f31b, f31a, rv1, idx, win, 1, Kinf, keep=True)
        if w == 'S2':
            s['B9.3-2'] = B8.cmp_d(f32b, f32a, rv1, idx, win, 1, Kinf, keep=True)
            m = B9.grid_mask(days, B9.WDV['S2'], 7, 7, have)
            c = B9.cmp_loss(g['crps7_har'].values[m], g['crps7_comb'].values[m], days[m], B9.WDV['S2'], 7, Kinf, keep=True, min_n=20, dm_h=1)
            reg = R9['B9.3-3']['cells']['S2_crps_vs_har']
            chk['B9.3-3|S2'] = dict(n=c['n'], n_registered=reg['n'], gain=c['gain'], gain_registered=reg['gain'])
            s['B9.3-3'] = c
        S[w] = {a: c['_d'] for a, c in s.items() if c.get('ok') and '_d' in c}
    return S, chk

def stepm(cols, seed, key):
    Df = pd.concat(cols, axis=1).sort_index()
    r = LS.stepm(Df, B=B9.NB, seed=seed, key=key)
    return dict(names=list(r['names']), t=[float(x) for x in r['t']], p_adj=[float(x) for x in r['p_adj']], reject=[bool(x) for x in r['reject']],
                mean=[float(x) for x in r['mean']], block=float(r['block']), days=int(len(Df)), n_members=int(len(r['names'])))

def run_stepm(D, F, REF, L1, FC92, R9, FAM9, Kinf, real):
    S7, c7 = b71_members(Kinf); S8, c8 = b8_members(Kinf); S9, c9 = b9_members(D, F, REF, L1, FC92, Kinf, R9)
    chk = {**c7, **c8, **c9}
    rebuild = dict(max_abs_gain_diff=float(max(abs(x['gain'] - x['gain_registered']) for x in chk.values())),
                   n_mismatch=[k for k, x in chk.items() if int(x['n']) != int(x['n_registered'])], cells=chk)
    # reproduction of B9's registered StepM cross-check (same members, seeds, draws)
    rp = {}
    for w in FWIN:
        r = stepm(S9[w], lib.seed_of(90) + (1 if w == 'S1' else 2), Kinf); reg = FAM9['stepm_cross'][w]
        rp[w] = dict(names_equal=r['names'] == reg['names'], max_abs_t_diff=float(np.max(np.abs(np.array(r['t']) - np.array(reg['t'])))) if r['names'] == reg['names'] else None,
                     max_abs_padj_diff=float(np.max(np.abs(np.array(r['p_adj']) - np.array(reg['p_adj'])))) if r['names'] == reg['names'] else None)
    if real:
        if rebuild['n_mismatch'] or rebuild['max_abs_gain_diff'] > 1e-4: raise RuntimeError(f'B7.1 / B8 / B9.3-3 series not rebuilt: {rebuild}')
        if not all(x['names_equal'] and x['max_abs_t_diff'] < 1e-2 for x in rp.values()): raise RuntimeError(f"B9's registered StepM not reproduced: {rp}")
    log('StepM inputs rebuilt: max gain diff', rebuild['max_abs_gain_diff'], 'n mismatches', rebuild['n_mismatch'], "B9 StepM reproduction", rp)
    out = dict(rebuild_check=rebuild, b9_stepm_reproduction=rp, windows={})
    for w in FWIN:
        cols = {**S7[w], **S8[w], **S9[w]}
        out['windows'][w] = stepm(cols, SEED_FVOL[w], Kinf)
        out['windows'][w]['members_by_batch'] = dict(B7=len(S7[w]), B8=len(S8[w]), B9=len(S9[w]))
    return out

# ===================================================================================================================== minute flags (finding 4.2)
FLAGS = {}
def _ohlcv_counting(A):
    """b9_addons.daily_ohlcv, unchanged, with the minute counts by flag recorded (2014-01-01..2025-12-08)"""
    em = A['em']; f = A['flag']; end = int((T('2025-12-09') - T('1970-01-01')) / pd.Timedelta(minutes=1)); m = em < end
    FLAGS.update({f'flag_{k}': int(np.sum(f[m] == k)) for k in (0, 1, 2, 3)})
    day = em[m] // 1440; d23 = np.unique(day[(f[m] == 2) | (f[m] == 3)])
    FLAGS.update(days_with_flag_2_or_3=int(len(d23)), days_total=int(len(np.unique(day))),
                 first_day_flag_2_or_3=str(pd.to_datetime(d23[0] * 86400, unit='s').date()) if len(d23) else None)
    return _ohlcv_orig(A)
_ohlcv_orig = B9.daily_ohlcv

# ===================================================================================================================== relabel and B9.3 (2) literal reading
def relabel_s2(V):
    g = dict(V['B9.1-s2'])
    if g.get('status') == 'not run (gated by stage 1)': return g
    g['status_registered_run'] = g.get('status'); g['verdict_registered_run'] = g.get('verdict'); g['family_registered_run'] = g.get('family')
    g['status'] = 'not run (gated by stage 1)'
    g['verdict'] = ('not run (gated by stage 1): neither stage-1 arm met its rule, and PREREG B9.1 runs stage 2 only after a stage-1 pass '
                    '(both stage-1 arms, D-L10); the 1-minute klines were not downloaded; trial register: archived with the reason')
    g['family'] = 'not run (p = 1)'
    return g

def literal_b932(R9):
    r = R9['B9.3-2']; L = r['literal_vs_har5_cal_bc']; c = {}
    for k, cw in L.items(): c[f'{k}_gain_ge_.02'] = bool(cw['ok'] and cw['gain'] >= .02); c[f'{k}_p_lt_.05'] = bool(cw['ok'] and cw['p'] < .05)
    return dict(cells={k: cell(v) for k, v in L.items()}, conditions=c, rule_met=all(c.values()), failing=[k for k, v in c.items() if not v],
                registered_rule_met=bool(r['rule_met']), family_p_literal=float(max(v['p'] for v in L.values())))

# ===================================================================================================================== main
def run(real=True, seed=1):
    global LOGF
    t0 = time.time()
    outdir = B9.OUTD if real else os.path.join(lib.SCRATCH, 'rB9_fix1_dev'); os.makedirs(outdir, exist_ok=True)
    LOGF = os.path.join(outdir, 'run_log_fix1.txt')
    pre = lib.check_prereg(); lib.check_snapshot()
    for fn, sha in REGISTERED_SHA.items():
        have = lib.sha256_file(os.path.join(HERE, fn))
        if have != sha: raise SystemExit(f'{fn} differs from the registered file: {have}')
    J = json.load(open(os.path.join(B9.OUTD, 'B9.json')))
    if any(J.get('code_sha256', {}).get(fn) != sha for fn, sha in REGISTERED_SHA.items()) or not J.get('real'): raise SystemExit('B9.json does not name the registered files')
    if real and 'fix_round_1' in J: raise SystemExit('fix round 1 already written to B9.json (results are written once)')
    log('PREREG', pre[:16], 'b9_addons.py / b8_addons.py registered', 'real' if real else f'synthetic seed {seed}')
    REG = lib.register()
    Kinf = REG.register('infrastructure', INFRA_NAME, dict(batch='B9', stage='fix1-infra', prereg=pre, H1_25=B9.wtxt(H1_25), W92={k: B9.wtxt(v) for k, v in B9.W92.items()},
                                                           fvol=dict(S1=B9.wtxt(B9.S1F), S2=B9.wtxt(B9.S2F)), seeds=SEED_FVOL, nb=B9.NB),
                        ('2014-01-01', '2025-12-08'), code_files(), kind='research',
                        note='infrastructure of batch B9 fix round 1 (D-L7 convention): reproduction of registered B9.1 / B9.2 forecasts, MSE of log RV, one-origin H1 reading, whole-F-VOL StepM; no arm rerun, no S3 row')
    log('registered infrastructure', Kinf[:16])
    B9.daily_ohlcv = _ohlcv_counting
    try: D = B9.build_data(real, seed)
    finally: B9.daily_ohlcv = _ohlcv_orig
    log('data built', D.checks, 'flags', FLAGS)
    F = B9.frames(D.G); REF = {h: B8.var_forecast(F[h], h) for h in (1, 7)}; L1 = B9.logit_frame(D.D1)
    R9 = J['results']
    FC92 = b92_forecasts(D, F, REF)
    fx = dict(mse_b92=run_mse(FC92, F, R9, Kinf, real)); log('B9.2 MSE done; any MSE reading met:', fx['mse_b92']['any_reading_met'] if real else '(dev)')
    fx['h1_from_2018'] = run_h1(D, F, L1, R9, Kinf, real); log('B9.1 H1 reading; rule changes:', fx['h1_from_2018']['verdict_changes'] if real else '(dev)')
    fx['stepm_fvol'] = run_stepm(D, F, REF, L1, FC92, R9, J['family'], Kinf, real)
    if real: log('whole-F-VOL StepM rejections:', {w: [n for n, r_ in zip(x['names'], x['reject']) if r_] for w, x in fx['stepm_fvol']['windows'].items()})
    fx['minute_flags'] = dict(FLAGS)
    fx['b93_2_literal'] = literal_b932(R9)
    s2_new = relabel_s2(J['verdicts'])
    fx['s2_relabel'] = dict(before=dict(status=J['verdicts']['B9.1-s2'].get('status_registered_run', J['verdicts']['B9.1-s2'].get('status')),
                                        verdict=J['verdicts']['B9.1-s2'].get('verdict_registered_run', J['verdicts']['B9.1-s2'].get('verdict'))),
                            after=dict(status=s2_new['status'], verdict=s2_new['verdict']),
                            register_status=[x.get('status') for x in REG.T.rows() if x.get('key') == J['keys']['B9.1-s2']])
    rs = os.path.join(B9.OUTD, 'RESULTS_B9.md'); txt = open(rs).read() if os.path.exists(rs) else ''
    i0 = txt.find(READING_HEAD); i1 = txt.find('\n## Verdict', i0)
    fx['reading_registered'] = txt[i0:i1].strip() if (i0 >= 0 and i1 > i0) else J.get('fix_round_1', {}).get('reading_registered')
    if real and not fx['reading_registered']: raise SystemExit('the post-run reading of RESULTS_B9.md was not found')
    fx.update(time=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), prereg_sha256=pre, prereg_sha256_after=lib.check_prereg(), infra_key=Kinf,
              code_sha256={os.path.basename(p): lib.sha256_file(p) for p in (os.path.join(HERE, 'b9_fix1.py'), os.path.join(HERE, 'b9_addons.py'), os.path.join(HERE, 'b8_addons.py'))},
              elapsed_s=round(time.time() - t0, 1), real=real)
    REG.update(Kinf, 'ran', note=(f"B9 fix round 1: reproduction max abs diff B9.2 {fx['mse_b92']['reproduction']['max_abs_diff']:.2e}, B9.1 {fx['h1_from_2018']['reproduction']['max_abs_diff']:.2e}; "
                                  f"MSE readings met: {fx['mse_b92']['any_reading_met']}; H1 rule changes: {fx['h1_from_2018']['verdict_changes'] or 'none'}"))
    if real:
        J['verdicts']['B9.1-s2'] = s2_new
        J['fix_round_1'] = B9.jsafe(fx)
        with open(os.path.join(B9.OUTD, 'B9.json'), 'w') as f: json.dump(B9.jsafe(J), f, indent=1)
        log('written', os.path.join(B9.OUTD, 'B9.json'))
    else:   # dev: a scratch copy of B9.json and RESULTS_B9.md (synthetic B9 numbers; the whole-F-VOL StepM values are masked: they mix real B7 / B8 series)
        for x in fx['stepm_fvol']['windows'].values():
            for k in ('t', 'p_adj', 'mean'): x[k] = [float('nan')] * len(x[k])
            x['reject'] = [False] * len(x['reject'])
        J['verdicts']['B9.1-s2'] = s2_new; J['fix_round_1'] = B9.jsafe(fx)
        with open(os.path.join(outdir, 'B9.json'), 'w') as f: json.dump(B9.jsafe(J), f, indent=1)
        log('dev written', outdir, report(outdir))
    log('done', round(time.time() - t0, 1), 's')
    return fx

# ===================================================================================================================== report
f4, fp = B9.f4, B9.fp

D2_TEXT = ("The mag_1d and har5_cal benchmarks have rows from 2016-01-01 and 730 rows of training, so their first forecast origin is 2017-12-31 "
           "(target day 2018-01-01). The first half '2014-2019' is scored on origins 2017-12-31..2019-12-30 (n = 730, as L.11's power world) and the "
           "second on 2020-01-01..2025-12-07 (window 2020-01-01..2025-12-08). Bitstamp minutes from 2014 feed the rolling regressors. (Corrected in "
           "fix round 1: the registered text said the first half is scored from 2018-01-01. PREREG 2.5 scores F-VOL arms from 2018-01-01; the "
           "reading with that start, n = 729, is printed under D-B9-18 and changes nothing.)")
D3_TEXT = ("PREREG names 'log volume' and 'absolute return' without units: log volume = log of the UTC day's Bitstamp volume in BTC over every "
           "minute except the flag-1 zero-volume minutes (flags 0, 2 and 3: traded, repaired and live-recorded; PREREG 2.1 excludes only flag 1 "
           "from trade-based features); absolute return = |log close-to-close| of the model frame's own daily close (the RV5 frame for QLIKE, the "
           "rv1 frame for log loss). The spread proxies are B5.5's construction (daily OHLC of the same minutes, flag != 1; the pair (t-1, t) "
           "assigned to day t, half-spread in bp, negative estimates set to 0) and enter together as one block (the entry has 2 stage-1 tests, "
           "not 2 per proxy). The logistic is the bot's magnitude._logit with magnitude.walk's schedule; with no extra column it reproduces "
           "magnitude.walk(D, 1).p (asserted on real data). (Corrected in fix round 1: the registered text and the module docstring said "
           "'traded (flag-0) minutes'; the code, daily_ohlcv, has always used flag != 1. The docstring of the registered b9_addons.py is left as "
           "run because its SHA-256 is part of every B9 trial key.)")

def new_deviations(fx):
    mse = fx['mse_b92']; h1 = fx['h1_from_2018']; fl = fx['minute_flags']; sm = fx['stepm_fvol']
    return [
        ('D-B9-17', 'MSE of log RV for B9.2 (fix round 1, verifier finding 1)',
         "PREREG B9.2's Metric line reads 'QLIKE and MSE of log RV; DM-HLN'. The registered run computed and reported only QLIKE and logged no "
         "deviation for leaving MSE out. Added in fix round 1 (b9_fix1.py): the B9.2 forecasts were recomputed with the registered module's own "
         f"functions and reproduced every registered S1 / S2 QLIKE cell (max abs. diff {mse['reproduction']['max_abs_diff']:.1e}); MSE of log RV "
         "was then scored on the same origins with B7.1's definition (b7_forecasts.eval_race, the only earlier F-VOL implementation): (log RV - "
         "log f)^2 with f the same Duan-corrected variance forecast that QLIKE scores, relative gain and one-sided DM-HLN as for QLIKE. The log "
         "forecast without the Duan factor is printed beside. MSE is read as a secondary metric (as B7.1: QLIKE primary, MSE of log RV5 "
         "secondary), and the pass's DM t is QLIKE's, as fixed in the module docstring before the run. That reading decides. The rule was also "
         "re-read with the DM t on MSE in place of QLIKE's, with both t, and on MSE alone, for both MSE definitions; "
         + ('no arm meets its rule under any of them, so no verdict depends on the reading.' if not mse['any_reading_met'] else
            'one reading would be met (see Fix round 1); it is not adopted (choosing a reading after seeing which one passes would be tuning on outcomes, 2.12).')),
        ('D-B9-18', 'Window start of B9.1 H1 and the minute flags (fix round 1, verifier finding 4)',
         f"(1) The registered H1 cells of both stage-1 arms start at the first forecast origin {h1['first_forecast_origin']['rv5']} (target day "
         "2018-01-01), one origin before PREREG 2.5's '(F-VOL arms) scored only from 2018-01-01'. This is the same one-origin difference as B8's "
         "D-B8-20. The registered numbers stand (they decided). The 2.5-consistent cells (origins 2018-01-01..2019-12-30) are printed under Fix round 1 "
         f"with each stage-1 rule re-read; rule changes: {', '.join(h1['verdict_changes']) or 'none'}. (2) Minutes behind the B9.1 inputs "
         f"(2014-01-01..2025-12-08): flag 0 {fl.get('flag_0')}, flag 1 {fl.get('flag_1')} (excluded), flag 2 {fl.get('flag_2')}, flag 3 "
         f"{fl.get('flag_3')}; days with a flag-2 or flag-3 minute {fl.get('days_with_flag_2_or_3')} of {fl.get('days_total')}. "
         + ("No flag-2 or flag-3 minute exists in these dates, so 'flag 0' and 'flag != 1' select the same minutes there: the erratum is textual and nothing was recomputed for it. "
            if not (fl.get('flag_2') or fl.get('flag_3')) else "The corrected D-B9-3 text describes what the code did; nothing was recomputed for it. ")
         + "(3) The registered StepM cross-check covered B9's arms only. "
         f"A StepM over the whole F-VOL family ({sm['windows']['S1']['n_members']} members with a series in S1, {sm['windows']['S2']['n_members']} in S2) is "
         "added under Fix round 1 as a cross-check; Holm stays primary (D6.2)."),
        ('D-B9-19', 'Label of the gated stage 2 (fix round 1, verifier finding 2)',
         "The registered run wrote verdicts['B9.1-s2'].status = 'failed' (its verdict text already said 'not run'), while PREREG 2.12 records a "
         "gated arm as 'not run' with its reason. B9.json's verdict is relabelled 'not run (gated by stage 1)'; the registered label is kept "
         f"beside it (status_registered_run). The trial register already had it archived with the reason ({', '.join(fx['s2_relabel']['register_status'])}), "
         "so it was not touched. Its F-VOL family p stays 1 (an arm that did not run, D-B9-11)."),
    ]

RD_LABEL = {'dm_on_mse_in_place_of_qlike': "DM t >= 2 on MSE in place of QLIKE's",
            'dm_on_both': 'DM t >= 2 on both QLIKE and MSE', 'mse_alone': 'MSE alone (DM t >= 2 and MSE gain >= 2%)'}

def mse_tables(w, fx):
    T_ = fx['mse_b92']['table']
    for arm, title in (('B9.2-linear', 'Linear (har5_cal + ab_tr + ab_vol vs har5_cal_bc)'), ('B9.2-gbm', 'GBM (with vs without attention, and with attention vs har5_cal_bc)'),
                       ('B9.2-gbm0', 'GBM without attention vs har5_cal_bc (descriptive)')):
        w(f'{title}:\n')
        w('| cell | n | MSE ref | MSE arm | MSE gain | MSE DM | MSE p | QLIKE gain (registered) | QLIKE DM | no-Duan MSE gain | no-Duan DM |')
        w('|---|---|---|---|---|---|---|---|---|---|---|')
        for nm, x in T_[arm].items():
            m, q, u = x['mse'], x['qlike'], x['mse_no_duan']
            w(f"| {nm} | {m.get('n')} | {f4(m.get('mse_ref'))} | {f4(m.get('mse_arm'))} | {f4(m.get('gain'))} | {f4(m.get('dm'), 2)} | {fp(m.get('p'))} | "
              f"{f4(q.get('gain'))} | {f4(q.get('dm'), 2)} | {f4(u.get('gain'))} | {f4(u.get('dm'), 2)} |")
        w('')
    R = fx['mse_b92']['readings']
    for defn, lab in (('mse', 'MSE (B7.1 definition)'), ('mse_no_duan', 'MSE without the Duan factor')):
        parts = []
        for arm in ('B9.2-linear', 'B9.2-gbm'):
            for rd, x in R[defn][arm].items(): parts.append(f"{arm}, {RD_LABEL[rd]}: {'met' if x['met'] else 'not met'} ({len(x['failing'])} of its conditions fail)")
        w(f"Rule re-read on {lab}: " + '; '.join(parts) + '. (The linear arm keeps its 2% QLIKE gain bar in the first two readings.)')
    w('')

def fix_section(fx, J):
    L = []; w = L.append
    w('## Fix round 1 (adversarial verification; nothing here changes a verdict)\n')
    w(f"Run {fx['time']} UTC, {fx['elapsed_s']} s, one process (b9_fix1.py, SHA-256 {fx['code_sha256']['b9_fix1.py'][:12]}; b9_addons.py {fx['code_sha256']['b9_addons.py'][:12]} and b8_addons.py "
      f"{fx['code_sha256']['b8_addons.py'][:12]} asserted equal to the registered files{after_note(fx)}). PREREG.md SHA-256 {fx['prereg_sha256'][:16]}... before and {fx['prereg_sha256_after'][:16]}... after. "
      f"One infrastructure trial (key {fx['infra_key'][:16]}; D-L7 convention, not a hypothesis test). No S3 row was scored, so no vault_open. The registered forecasts were reproduced first: "
      f"B9.2 (all S1 / S2 QLIKE cells, max abs. diff {fx['mse_b92']['reproduction']['max_abs_diff']:.1e}), B9.1 (H1 and H2 of both stage-1 arms, max abs. diff "
      f"{fx['h1_from_2018']['reproduction']['max_abs_diff']:.1e}; first forecast origin {fx['h1_from_2018']['first_forecast_origin']['rv5']}).\n")
    w('### (1) B9.2: MSE of log RV (D-B9-17; secondary, never decides)\n')
    w('Same origins as the QLIKE cells (S1 2018-01-01..2021-12-31, S2 2022-01-01..2025-12-08). MSE = mean of (log RV - log f)^2 on the h-day RV5 variance, f the Duan-corrected variance forecast that QLIKE scores (B7.1); gain = 1 - MSE(arm) / MSE(benchmark); one-sided DM-HLN. The no-Duan columns score the log forecast without the factor.\n')
    mse_tables(w, fx)
    w('### (2) B9.1: H1 with origins from 2018-01-01 (D-B9-18 (1); PREREG 2.5)\n')
    w('| arm | n | first | last | gain | DM | p | Holm (2) p | registered H1 (n, gain, DM, Holm p) | rule met (this reading / registered) |'); w('|---|---|---|---|---|---|---|---|---|---|')
    for a, x in fx['h1_from_2018']['readings'].items():
        r, g = x['reading'], x['registered']
        w(f"| {a} | {r['n']} | {r['first']} | {r['last']} | {f4(r['gain'])} | {f4(r['dm'], 2)} | {fp(r['p'])} | {fp(r['holm2'])} | {g['n']}, {f4(g['gain'])}, {f4(g['dm'], 2)}, {fp(g['holm2'])} | {x['rule_met']} / {x['rule_met_registered']} |")
    w(f"\nFamily p with this H1 cell (never decides): " + ', '.join(f"{a} {fp(x['family_p'])} (registered {fp(x['family_p_registered'])})" for a, x in fx['h1_from_2018']['readings'].items()) + '.\n')
    fl = fx['minute_flags']
    w(f"Minutes behind the B9.1 inputs, 2014-01-01..2025-12-08 (D-B9-18 (2)): flag 0 {fl.get('flag_0')}, flag 1 {fl.get('flag_1')} (excluded from the volume and the daily OHLC), flag 2 {fl.get('flag_2')}, flag 3 {fl.get('flag_3')}; "
      f"days with a flag-2 or flag-3 minute: {fl.get('days_with_flag_2_or_3')} of {fl.get('days_total')}" + (f" (first {fl.get('first_day_flag_2_or_3')})" if fl.get('first_day_flag_2_or_3') else '') + ".\n")
    lb = fx['b93_2_literal']
    w('### (3) B9.3 (2): the benchmark as written (verifier finding 3; no change)\n')
    w('B9.3 (2) is decided against har5_cal + the availability dummy (D-B9-15, fixed on synthetic null worlds before the run). Against har5_cal_bc alone, as PREREG B9.3 (2) writes the benchmark, with the arm\'s own rule (gain >= 2% and one-sided DM p < 0.05 at 1 and 7 days in both BVOL windows):\n')
    w('| cell | n | first | last | gain | DM | p |'); w('|---|---|---|---|---|---|---|')
    for k, c in lb['cells'].items(): w(f"| {k} | {c.get('n')} | {c.get('first')} | {c.get('last')} | {f4(c.get('gain'))} | {f4(c.get('dm'), 2)} | {fp(c.get('p'))} |")
    w(f"\nRule met as written: {lb['rule_met']} (failing: {', '.join(lb['failing']) or 'none'}); registered reading: {lb['registered_rule_met']}. The verdict is the same under both benchmarks: the 121-day S1 decides it. "
      "D-B9-15 and D-B9-16 are method notes for the program (they apply to every late-starting input and every nested add-on comparison), not B9 results.\n")
    sm = fx['stepm_fvol']
    w('### (4) StepM over the whole F-VOL family (D-B9-18 (3); cross-check, Holm stays primary)\n')
    rb = sm['rebuild_check']
    w(f"One 1-day loss-differential series per member on the F-VOL windows (B7.1's 10 passable arms on each race's common origins, B8's 14 with its hourly arms averaged per day, B9's arms that ran with B9.3-3's weekly 7-day series); "
      f"5,000 draws, Romano-Wolf studentized step-down (lib_stats.stepm). Inputs checked: the B7.1 and B8 series rebuilt from their registered forecast files match B7.json / B8.json (max abs. gain diff {rb['max_abs_gain_diff']:.1e}, "
      f"origin counts equal: {not rb['n_mismatch']}); B9's registered StepM was reproduced from the recomputed series (" + '; '.join(f"{w_} max abs. t diff {x['max_abs_t_diff']:.1e}" for w_, x in sm['b9_stepm_reproduction'].items()) + ').\n')
    for w_, x in sm['windows'].items():
        rej = [n for n, r_ in zip(x['names'], x['reject']) if r_]
        w(f"**{w_}** ({x['days']} days; members B7 {x['members_by_batch']['B7']}, B8 {x['members_by_batch']['B8']}, B9 {x['members_by_batch']['B9']}; mean block {f4(x['block'], 1)}; rejected at 5%: {', '.join(rej) if rej else 'none'}): " +
          ', '.join(f"{n} t {f4(t, 2)} p_adj {fp(p)}" for n, t, p in sorted(zip(x['names'], x['t'], x['p_adj']), key=lambda z: (z[2] is None, z[2] or 0.))) + '.\n')
    return '\n'.join(L)

def reading_addendum(fx):
    T_ = fx['mse_b92']['table']; lb = fx['b93_2_literal']; sm = fx['stepm_fvol']['windows']
    g = lambda arm, nm, k='mse': T_[arm][nm][k]
    lin = ', '.join(f"{nm} {f4(g('B9.2-linear', nm)['gain'])} (DM {f4(g('B9.2-linear', nm)['dm'], 2)})" for nm in T_['B9.2-linear'])
    gb = ', '.join(f"{nm} {f4(g('B9.2-gbm', nm)['gain'])} (DM {f4(g('B9.2-gbm', nm)['dm'], 2)})" for nm in T_['B9.2-gbm'] if nm.endswith('vs_gbm0'))
    gh = [g('B9.2-gbm', nm)['dm'] for nm in T_['B9.2-gbm'] if nm.endswith('vs_har')]
    rej = {w: [n for n, r_ in zip(x['names'], x['reject']) if r_] for w, x in sm.items()}
    out = [
        f"- **Fix round 1: B9.2 on MSE of log RV** (D-B9-17; secondary, never decides). The MSE reading changes nothing. Linear vs har5_cal_bc: {lin}. "
        f"GBM with vs without attention: {gb}; GBM with attention vs har5_cal_bc: DM {f4(min(gh), 2)} to {f4(max(gh), 2)}. "
        + ('No reading of the DM t >= 2 rule (on MSE instead of QLIKE, on both, or on MSE alone; with or without the Duan factor) is met by either arm.'
           if not fx['mse_b92']['any_reading_met'] else 'One re-reading would be met; it is not adopted (2.12).'),
        f"- **Fix round 1: B9.3 (2) against har5_cal_bc as written** (verifier finding 3). It also fails: " + ', '.join(f"{k} {f4(v['gain'])} (DM {f4(v['dm'], 2)}, p {fp(v['p'])})" for k, v in lb['cells'].items() if k.startswith('S1')) +
        '. The benchmark change of D-B9-15 therefore decides nothing here.',
        f"- **Fix round 1: StepM over the whole F-VOL family** (cross-check). Members rejected at 5%: S1 {', '.join(rej['S1']) or 'none'}; S2 {', '.join(rej['S2']) or 'none'}"
        + (f" ({stepm_context(sm)})" if rej['S2'] or rej['S1'] else '') + ". "
        "Holm is primary (D6.2), every F-VOL pass needs both S1 and S2, and every F-VOL member failed its own rule, so no verdict depends on the StepM.",
    ]
    return '\n'.join(out)

STEPM_CONTEXT = {
    'B7.1-j2': "B7.1-j2 was already rejected in S2 by B7's own StepM (1 day, p_adj 0.0055) and failed its own rule (every S1 condition, 'j2 beats j1' in both windows and the 7-day PBO bar)",
    'B8.3-holiday': "B8.3-holiday was already rejected in S2 by B8's own StepM (p_adj 0.0278) and failed its own rule (the pre-2021-11 sign, D-B8-8)"}

def stepm_context(W):
    t = {n: (w, x['t'][i], x['p_adj'][i]) for w, x in W.items() for i, (n, r_) in enumerate(zip(x['names'], x['reject'])) if r_}
    return '; '.join(f"{n}: {w} t {tt:.2f}, p_adj {pa:.4f}; " + STEPM_CONTEXT.get(n, 'failed its own rule in its batch') for n, (w, tt, pa) in t.items())

def after_note(fx):
    cur = lib.sha256_file(os.path.join(HERE, 'b9_fix1.py'))
    return '' if cur == fx['code_sha256']['b9_fix1.py'] else f"; the report-writing part of b9_fix1.py was edited after the run to add context (current SHA-256 {cur[:12]}); no computed number changed"

def verification_log(fx):
    mse = fx['mse_b92']; h1 = fx['h1_from_2018']; lb = fx['b93_2_literal']; sm = fx['stepm_fvol']
    rows = [
        ('1', 'minor', "B9.2's pre-registered secondary metric 'MSE of log RV' (PREREG B9.2 Metric) was never computed or reported, and no deviation was logged.",
         f"Fixed. MSE of log RV computed for both arms, both horizons, S1 and S2 (and GBM without attention vs har5_cal_bc), with B7.1's definition and without the Duan factor, after reproducing the registered B9.2 forecasts (max abs. diff {mse['reproduction']['max_abs_diff']:.1e}). "
         f"Logged as D-B9-17. No arm meets its rule under any MSE reading ({'confirmed' if not mse['any_reading_met'] else 'NOT confirmed: see Fix round 1'}); verdicts unchanged (both failed). "
         "The no-Duan columns agree with the verifier's own recomputation (GBM with vs without attention: " + ', '.join(f"{nm.replace('_vs_gbm0', '')} {100 * x['mse_no_duan']['gain']:+.1f}% (DM {x['mse_no_duan']['dm']:.2f})" for nm, x in mse['table']['B9.2-gbm'].items() if nm.endswith('vs_gbm0')) + ").",
         "Fix round 1 (1); D-B9-17; B9.json fix_round_1.mse_b92"),
        ('2', 'minor', "B9.1-s2 was shown as 'failed' in the verdict table and in B9.json, while PREREG 2.12 records a gated arm as 'not run' with its reason.",
         f"Fixed. B9.json verdicts['B9.1-s2'].status is now '{fx['s2_relabel']['after']['status']}' (registered label kept beside as status_registered_run); the verdict table and the summary say so. The trial register line was already 'archived' with the reason; family p stays 1.",
         'Verdict table; Summary; D-B9-19; B9.json verdicts'),
        ('3', 'minor', "B9.3 (2)'s benchmark was changed from 'HAR alone' to 'HAR + availability dummy' (D-B9-15).",
         f"No change needed (as the verifier says). The literal comparison is now read against the arm's own rule: met {lb['rule_met']} (S1 fails at both horizons), so the verdict is the same under both benchmarks. D-B9-15 and D-B9-16 are flagged for the coordinator as program-level method notes, not B9 results.",
         'Fix round 1 (3); Reading'),
        ('4.1', 'minor', "D-B9-2 said B9.1 H1 is scored from 2018-01-01; the first scored origin is 2017-12-31 (n = 730).",
         f"Fixed. D-B9-2 corrected. The registered cells stand; the PREREG 2.5-consistent H1 cells (origins from 2018-01-01, n = {next(iter(h1['readings'].values()))['reading']['n']}) are printed with both stage-1 rules re-read: rule changes {', '.join(h1['verdict_changes']) or 'none'}. Logged as D-B9-18 (1).",
         'D-B9-2; D-B9-18; Fix round 1 (2)'),
        ('4.2', 'minor', "D-B9-3 and the docstring said log volume uses 'traded (flag-0) minutes', but the code uses flag != 1 (flags 0, 2, 3), which is what PREREG 2.1 prescribes.",
         "Fixed in RESULTS (D-B9-3 corrected; the spread proxies' daily OHLC uses the same minutes). The registered b9_addons.py docstring is left as run because its SHA-256 is part of every B9 trial key; the correction is recorded here and in b9_fix1.py. "
         + (f"The minute counts by flag show no flag-2 or flag-3 minute in 2014-01-01..2025-12-08 (flag 0 {fx['minute_flags'].get('flag_0')}, flag 1 {fx['minute_flags'].get('flag_1')}), so the two descriptions select the same minutes there and no number changes."
            if not (fx['minute_flags'].get('flag_2') or fx['minute_flags'].get('flag_3')) else 'The minute counts by flag are printed.'),
         'D-B9-3; D-B9-18 (2); Fix round 1 (2)'),
        ('4.3', 'minor', "The StepM cross-check covers only B9's arms, not all of F-VOL.",
         f"Done (optional fix). A StepM over the whole F-VOL family was added (S1 {sm['windows']['S1']['n_members']} members, S2 {sm['windows']['S2']['n_members']}), with inputs checked against the registered files. Rejections at 5%: "
         + '; '.join(f"{w} {', '.join(n for n, r_ in zip(x['names'], x['reject']) if r_) or 'none'}" for w, x in sm['windows'].items()) + f" ({stepm_context(sm['windows'])}). Holm stays primary (D6.2); no verdict depends on it.",
         'Fix round 1 (4); D-B9-18 (3)'),
    ]
    L = ['## Verification log\n', '| # | severity | finding | outcome | where |', '|---|---|---|---|---|']
    for r in rows: L.append('| ' + ' | '.join(r) + ' |')
    L.append('\nFinal arm verdicts after fix round 1 (unchanged): B9.1-s1-logloss failed; B9.1-s1-qlike failed; B9.1-s2 not run (gated by stage 1); B9.2-linear failed; B9.2-gbm failed; B9.3-1 failed; B9.3-2 failed; B9.3-3 failed.')
    return '\n'.join(L) + '\n'

def sub1(txt, old, new):
    if txt.count(old) != 1: raise RuntimeError(f'expected exactly one occurrence of {old[:80]!r}, found {txt.count(old)}')
    return txt.replace(old, new)

def report(outdir=None):
    outdir = outdir or B9.OUTD
    J = json.load(open(os.path.join(outdir, 'B9.json'))); fx = J.get('fix_round_1')
    if not fx: raise SystemExit('fix round 1 has not been run')
    devs = []
    for k, title, txt in B9.DEVIATIONS:
        if k == 'D-B9-2': txt = D2_TEXT
        elif k == 'D-B9-3': txt = D3_TEXT
        devs.append((k, title, txt))
    B9.DEVIATIONS[:] = devs + new_deviations(fx)              # in memory only: b9_addons.py is not edited
    path = B9.report(outdir); txt = open(path).read()
    hdr_end = 'so one vault_open trial is counted (vault_2025: B9).\n'
    txt = sub1(txt, hdr_end, hdr_end + f"\n**Fix round 1** ({fx['time']} UTC, b9_fix1.py): the adversarial verifier reported four minor findings and no serious one. All are handled below (section 'Fix round 1', deviations D-B9-17..19, corrected D-B9-2 and D-B9-3, and the 'Verification log' at the end). No verdict changed and no registered number changed. Corrected: B9.1-s2's label ('not run (gated by stage 1)', PREREG 2.12), the description of B9.1's first half, and the texts of D-B9-2 and D-B9-3.\n")
    txt = sub1(txt, '- Passed: none. Every other arm failed (B9.1-s2: not run, gated by stage 1).', '- Passed: none. Failed: the other 7 arms. B9.1-s2 was not run (gated by stage 1; recorded as not run, PREREG 2.12).')
    reading = fx['reading_registered'] + '\n' + reading_addendum(fx) + '\n'
    txt = sub1(txt, '\n## Verdict\n', '\n' + reading + '\n## Verdict\n')
    txt = sub1(txt, 'Halves H1 (scored 2018-01-01..2019-12-31) and H2 (2020-01-01..2025-12-08)',
               'Halves H1 (origins 2017-12-31..2019-12-30: the first forecast origin to the end of 2019; D-B9-2, and the 2018-01-01 reading under Fix round 1) and H2 (2020-01-01..2025-12-08)')
    txt = sub1(txt, '\n## Deviations and interpretations (2.14)\n', '\n' + fix_section(fx, J) + '\n## Deviations and interpretations (2.14)\n')
    rows = [json.loads(ln) for ln in open(os.path.join(lib.OUT, 'trials.jsonl')) if json.loads(ln).get('key') == fx['infra_key']]
    fr = '\n'.join(f"| {x.get('t')} | {x.get('kind')} | {x.get('family')} | {x.get('name', '')[:60]} | {x.get('status')} | {x.get('sr', '')} | {x.get('n', '')} | {x.get('key', '')[:16]} | {x.get('note', '')[:120]} |" for x in rows)
    txt = sub1(txt, '\n\nEvery arm was registered before the run', '\n' + fr + '\n\nEvery arm was registered before the run')
    txt = sub1(txt, 'were not registered again.\n', "were not registered again. Fix round 1 added one infrastructure record (registered, then ran; family 'infrastructure', not a hypothesis test, D-L7 convention as B6's and B8's fix rounds): it reran no arm and scored no S3 row.\n")
    txt = txt.rstrip('\n') + '\n- research_V0.11/b9_fix1.py (fix round 1: the MSE of log RV, the H1 reading, the whole-F-VOL StepM, the relabel and this report), out/B9/run_log_fix1.txt\n\n' + verification_log(fx)
    open(path, 'w').write(txt)
    return path

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['dev', 'run', 'report']); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    if a.mode == 'dev':
        with lib.temp_register():
            run(real=False, seed=a.seed)
    elif a.mode == 'run':
        run(real=True); print(report())
    else:
        print(report())
