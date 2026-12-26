"""research_V0.11 batch D6: summaries, decisions, register updates and RESULTS_D6.md (called by b_D6.py after all worlds have run).
Every decision rule here is the one written in b_D6.py's docstring before the run; nothing is chosen after a result is seen."""
import os, json, time, math
import numpy as np, pandas as pd
import lib
import b_D6 as M

def _j(o):
    if isinstance(o, dict): return {str(k): _j(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_j(v) for v in o]
    if isinstance(o, np.ndarray): return _j(o.tolist())
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o); return f if math.isfinite(f) else (None if math.isnan(f) else ('inf' if f > 0 else '-inf'))
    if isinstance(o, (np.bool_,)): return bool(o)
    return o

def _unj(o):
    """inverse of _j for the stored summaries ('inf' strings back to floats)"""
    if isinstance(o, dict): return {k: _unj(v) for k, v in o.items()}
    if isinstance(o, list): return [_unj(v) for v in o]
    if o == 'inf': return float('inf')
    if o == '-inf': return float('-inf')
    return o

def fmt(v, d=3):
    if v is None: return 'n/a'
    if isinstance(v, str): return v
    if isinstance(v, (bool, np.bool_)): return 'yes' if v else 'no'
    if not np.isfinite(v): return 'never' if v > 0 else '-inf'
    return f'{v:.{d}f}'

def mc_se(p, n): return float(np.sqrt(max(p * (1 - p), 1e-12) / n))

# ------------------------------------------------------------------------------------------------------------------- D6.1
def summarize_61(res, bnd):
    """D6.1 summaries and decisions. Fix round (verification): (c) = the placebo false-pass bar AND (a)'s days condition (D-D6-16; the
    docstring fixed before the run says "(c) ... inherits (a)'s days"); '<= 5%' = the point estimate against 0.05 (D-D6-14; the pre-run band
    0.0543 is printed beside); the pooled-cell reading of the days condition is printed for information only (D-D6-15)."""
    out = {'worlds': {}}
    arms = ('raw', 'a', 'b')
    days = {}                                                     # (world, arm, cfg) -> (days designed, days at equal fp), for the pooled reading
    for w, R in res.items():
        W = {}
        fp_raw = float((M.days_to_pass(R[('raw', 'null')], bnd) < np.inf).mean())
        for arm in arms:
            Tn = R[(arm, 'null')].astype(np.float64)
            fp = float((M.days_to_pass(Tn, bnd) < np.inf).mean())
            c = M.calib_c(Tn, bnd, fp_raw)
            A = dict(fp_designed=fp, fp_se=mc_se(fp, len(Tn)), c_equal_fp=c, fp_at_c=float((M.days_to_pass(Tn, bnd, c) < np.inf).mean()), cells={})
            for cfg in sorted(k[1] for k in R if k[0] == arm and k[1] != 'null'):
                Tp = R[(arm, cfg)].astype(np.float64)
                d1 = M.days_to_pass(Tp, bnd); dc = M.days_to_pass(Tp, bnd, c); days[(w, arm, cfg)] = (d1, dc)
                A['cells'][cfg] = dict(median_days_designed=M.med_days(d1), power730_designed=float((d1 < np.inf).mean()),
                                       median_days_equal_fp=M.med_days(dc), power730_equal_fp=float((dc < np.inf).mean()),
                                       q25_days_equal_fp=float(np.quantile(dc, .25)))
            W[arm] = A
        out['worlds'][w] = W
    # decisions (arms a and b; c = a's statistic on the placebo pairs plus a's days condition)
    dec = {}
    pair_w = [w for w in ('v7z', 'v7q', 'V7') if w in out['worlds']]
    fp_worlds = [w for w in pair_w + ['placebo'] if w in out['worlds']]
    for arm in ('a', 'b'):
        fps = {w: out['worlds'][w][arm]['fp_designed'] for w in fp_worlds}
        fp_ok = all(v <= M.BAR5 for v in fps.values()); fp_ok_band = all(v <= M.BAND5 for v in fps.values())
        cells = []; pr, pa = [], []
        for w in pair_w:
            for ed in ('CM', 'CS'):
                raw = out['worlds'][w]['raw']['cells']; arm_c = out['worlds'][w][arm]['cells']
                ir = 2 if np.isfinite(raw[f'{ed}2']['median_days_designed']) else 3
                mr = raw[f'{ed}{ir}']['median_days_designed']; ma = arm_c[f'{ed}{ir}']['median_days_equal_fp']
                ok = bool(np.isfinite(mr) and np.isfinite(ma) and ma <= .9 * mr)
                cells.append(dict(world=w, edge=ed, ir=ir, raw_median=mr, arm_median_equal_fp=ma, ratio=(ma / mr if np.isfinite(mr) and np.isfinite(ma) else None), ok=ok))
                pr.append(days[(w, 'raw', f'{ed}{ir}')][0]); pa.append(days[(w, arm, f'{ed}{ir}')][1])
        # D-D6-15, for information only: the days condition read on all paths of the 6 primary cells pooled, and the median of the 6 cell ratios
        mpr, mpa = M.med_days(np.concatenate(pr)), M.med_days(np.concatenate(pa))
        rats = [c['ratio'] for c in cells if c['ratio'] is not None]
        pooled = dict(raw_median=mpr, arm_median_equal_fp=mpa, ratio=(mpa / mpr if np.isfinite(mpr) and np.isfinite(mpa) else None),
                      ok=bool(np.isfinite(mpr) and np.isfinite(mpa) and mpa <= .9 * mpr),
                      median_cell_ratio=(float(np.median(rats)) if len(rats) == len(cells) else None),
                      median_cell_ratio_ok=bool(len(rats) == len(cells) and float(np.median(rats)) <= .9))
        faster_all = all(c['ok'] for c in cells)
        dec[arm] = dict(fp=fps, fp_ok=fp_ok, fp_ok_band=fp_ok_band, cells=cells, faster_all=faster_all, passed=bool(fp_ok and faster_all),
                        passed_band=bool(fp_ok_band and faster_all), pooled_info=pooled,
                        passed_pooled_info=bool(fp_ok and pooled['ok']))
    pl = out['worlds'].get('placebo', {})
    fpc = pl.get('a', {}).get('fp_designed', 1.)
    days_ok = bool(dec.get('a', {}).get('faster_all', False))
    dec['c'] = dict(placebo_fp=pl.get('a', {}).get('fp_designed'), fp_ok=bool(fpc <= M.BAR5), fp_ok_band=bool(fpc <= M.BAND5),
                    days_ok_from_a=days_ok, passed=bool(fpc <= M.BAR5 and days_ok), passed_band=bool(fpc <= M.BAND5 and days_ok),
                    placebo_fp_raw=pl.get('raw', {}).get('fp_designed'), placebo_fp_b=pl.get('b', {}).get('fp_designed'),
                    rule="placebo false pass of (a)'s statistic <= 5% AND (a)'s days condition (D6.1: >= 10% fewer days at equal false pass)")
    out['decision'] = dec
    return out

def redecide_c(s61):
    """the corrected (c) decision (D-D6-16) for a stored D6.1 summary of a superseded run (main run, D-D6-11 rerun): its placebo false pass of
    (a) against 0.05 and the band, and its own (a) days condition"""
    d = s61['decision']; fpc = d['c']['placebo_fp']; days_ok = bool(d['a'].get('faster_all', all(c['ok'] for c in d['a']['cells'])))
    return dict(placebo_fp=fpc, fp_ok=bool(fpc <= M.BAR5), fp_ok_band=bool(fpc <= M.BAND5), days_ok_from_a=days_ok, passed=bool(fpc <= M.BAR5 and days_ok))

# ------------------------------------------------------------------------------------------------------------------- D6.2
def summarize_62(res):
    seeds = sorted(res); out = {'seeds': len(seeds), 'configs': {}, 'n_plant': len(res[seeds[0]]['plant'])}
    for ir in (0., .5, 1.):
        C = {}
        for proc in ('stepm', 'holm', 'bh', 'by', 'naive'):
            V = np.array([res[s][ir][proc]['V'] for s in seeds]); S = np.array([res[s][ir][proc]['S'] for s in seeds]); R = V + S
            npl = len(res[seeds[0]]['plant']) if ir > 0 else 0
            C[proc] = dict(fwer=float((V > 0).mean()), fdr=float(np.mean(V / np.maximum(R, 1))), power=float(S.mean() / npl) if npl else None,
                           mean_false=float(V.mean()), mean_true=float(S.mean()))
        out['configs'][str(ir)] = C
    fw = {p: max(out['configs'][str(ir)][p]['fwer'] for ir in (0., .5, 1.)) for p in ('stepm', 'holm', 'bh', 'by', 'naive')}
    pw = {p: float(np.mean([out['configs']['0.5'][p]['power'], out['configs']['1.0'][p]['power']])) for p in ('stepm', 'holm', 'bh', 'by', 'naive')}
    stepm_ok = bool(fw['stepm'] <= .05 and pw['stepm'] >= 1.2 * pw['holm'])
    out['decision'] = dict(fwer_max=fw, power_pooled=pw, ratio_stepm_holm=(pw['stepm'] / pw['holm'] if pw['holm'] > 0 else np.inf),
                           stepm_stays_primary=stepm_ok, primary='stepm' if stepm_ok else 'holm', fwer_se=mc_se(.05, len(seeds)))
    return out

# ------------------------------------------------------------------------------------------------------------------- D6.3
def summarize_63(res):
    out = {'worlds': {}}
    for w, R in res.items():
        out['worlds'][w] = {str(K): {s: dict(q95=float(np.quantile(v, .95)), q50=float(np.quantile(v, .5)), q99=float(np.quantile(v, .99)))
                                     for s, v in d.items()} for K, d in R.items()}
    prim = {}
    for K in M.K_LIST:
        for s in ('sr', 't', 'tnw'):
            vals = {w: out['worlds'][w][str(K)][s]['q95'] for w in out['worlds']}
            wmax = max(vals, key=vals.get); prim[f'{K}|{s}'] = dict(q95_max=vals[wmax], world=wmax, q95_min=min(vals.values()))
    out['primary'] = dict(K=M.K_PRIMARY, best_sr_q95=prim[f'{M.K_PRIMARY}|sr']['q95_max'], best_t_q95=prim[f'{M.K_PRIMARY}|t']['q95_max'],
                          best_tnw_q95=prim[f'{M.K_PRIMARY}|tnw']['q95_max'], world=prim[f'{M.K_PRIMARY}|sr']['world'],
                          dedup=dict(K=M.K_DEDUP, best_sr_q95=prim[f'{M.K_DEDUP}|sr']['q95_max'], best_t_q95=prim[f'{M.K_DEDUP}|t']['q95_max']),
                          k300=dict(best_sr_q95=prim['300|sr']['q95_max'], best_t_q95=prim['300|t']['q95_max']))
    out['by_K'] = prim
    return out

PUBLISHED_OLD_VAULT = [('V0.05 mag_1d (HAR magnitude, vault t)', 5.59, 't'), ('V0.05 direction from 30 positioning tests (best t)', -1.83, 't'),
                       ('V0.05 direction from volatility and returns (t)', 0.59, 't'), ('V0.03 R3 lots from 2022, 0.25% (t)', 0.43, 't'),
                       ('V0.03 R3 lots from 2022, 0% (t)', 1.01, 't')]

# ------------------------------------------------------------------------------------------------------------------- D6.5
def summarize_65(res):
    out = {'worlds': {}}
    for w, R in res.items():
        W = dict(h_pys=R['h_pys'], h_note=R['h_note'], arl_pys=R['arl_pys'], arl_note=R['arl_note'], arl_pys_calibration=R['arl_pys_calibration'],
                 ratio_pys=R['arl_pys'] / 1825., ratio_note=R['arl_note'] / 1825., alarms_pys=R['alarms_pys'], alarms_note=R['alarms_note'], delays={})
        for ir, d in R['delays'].items():
            mp_, sp = M.med_first(d['pys'], 3650); mn, sn = M.med_first(d['note'], 3650)
            W['delays'][str(ir)] = dict(median_pys=mp_, detect3650_pys=sp, median_note=mn, detect3650_note=sn,
                                        within180_pys=float(((d['pys'] > 0) & (d['pys'] <= 180)).mean()), within180_note=float(((d['note'] > 0) & (d['note'] <= 180)).mean()))
        if 'oos' in R: W['oos'] = dict(R['oos'], ratio_s2=R['oos']['arl_s2'] / 1825., ratio_note_s2=R['oos']['arl_note_s2'] / 1825.)
        out['worlds'][w] = W
    pw = [w for w in ('v7z', 'v7q', 'V7') if w in res]
    inb = lambda r: .7 <= r <= 1.5
    pys_ok = all(inb(out['worlds'][w]['ratio_pys']) for w in pw); note_ok = all(inb(out['worlds'][w]['ratio_note']) for w in pw)
    pooled = {}
    for arm in ('pys', 'note'):
        f = np.concatenate([res[w]['delays'][-3][arm] for w in pw]); pooled[arm] = M.med_first(f, 3650)[0]
    better = 'pys' if pooled['pys'] < pooled['note'] else ('note' if pooled['note'] < pooled['pys'] else 'tie')
    out['decision'] = dict(pys_in_band=pys_ok, note_in_band=note_ok, both_in_band=bool(pys_ok and note_ok), pooled_median_delay_ir3=pooled,
                           lower_delay=better, proposed=(better if (pys_ok and note_ok) else None))
    return out

# ------------------------------------------------------------------------------------------------------------------- D6.6
def summarize_66(res, meta):
    out = {'streams': {}}
    for fq in ('daily', 'hourly'):
        b = res.get(f'{fq}|boot'); d = res.get(f'{fq}|design'); dr = res.get(f'{fq}|design_own_raw'); ds = res.get(f'{fq}|design_own_std')
        if b is None: continue
        n = b['n_obs']; S = dict(n_obs=n, rows={})
        def arl(c): return n / c if c > 0 else np.inf
        for det in ('ADWIN', 'PH', 'PH0', 'DDM'):
            for arm in ('raw', 'std'):
                real = b[f'{det}|{arm}']
                des = d[f'DDM|{arm}'] if det == 'DDM' else d[det]
                own = None if det == 'DDM' else (dr if arm == 'raw' else ds)[det]
                a_r, a_d = arl(real), arl(des)
                lo, hi = None, None                       # bounds on the ratio when one side has no alarm (ARL0 > n observations)
                if real == 0 and des == 0: ratio, est = None, 'not estimable (no alarm in the design or the bootstrap)'
                elif des == 0: ratio, hi, est = None, a_r / n, f'design ARL0 > {n} obs, so the ratio is < {a_r / n:.2f}'
                elif real == 0: ratio, lo, est = None, n / a_d, f'realized ARL0 > {n} obs, so the ratio is > {n / a_d:.1f}'
                else: ratio, est = a_r / a_d, ''
                if own is not None:
                    a_o = arl(own); ratio_own = (a_r / a_o) if (own > 0 and real > 0) else (np.inf if (own > 0 and real == 0) else None)
                else: ratio_own = None
                inb = ratio is not None and .7 <= ratio <= 1.5
                outb = (ratio is not None and not (.7 <= ratio <= 1.5)) or (lo is not None and lo > 1.5) or (hi is not None and hi < .7)
                S['rows'][f'{det}|{arm}'] = dict(alarms=real, design_alarms=des, arl_realized=a_r, arl_design=a_d, ratio=ratio, ratio_lower=lo, ratio_upper=hi, note=est, in_band=inb, outside_band=bool(outb),
                                                 own_scale_design_alarms=own, ratio_own_scale=ratio_own, err_rate=b.get(f'err_rate|{arm}') if det == 'DDM' else None)
        S['meta'] = meta.get(fq)
        out['streams'][fq] = S
    dec = {}
    for fq, S in out['streams'].items():
        std_ok = all(S['rows'][f'{d}|std']['in_band'] for d in ('ADWIN', 'PH', 'DDM'))
        raw_out = sum(S['rows'][f'{d}|raw']['outside_band'] for d in ('ADWIN', 'PH', 'DDM'))
        dec[fq] = dict(std_all_in_band=std_ok, raw_outside_count=int(raw_out), met=bool(std_ok and raw_out >= 2))
    out['decision'] = dict(per_stream=dec, met=bool(dec and all(v['met'] for v in dec.values())))
    return out

# ------------------------------------------------------------------------------------------------------------------- report
def report(out):
    log, res, keys, REG = out['log'], out['results'], out['keys'], out['REG']
    bnd = out['bounds']; arms64 = out['arms64']
    s61 = summarize_61(res['D6.1'], bnd)
    s62 = summarize_62(res['D6.2'])
    s63 = summarize_63(res['D6.3'])
    worlds64 = [res['D6.4'][k] for k in sorted(res['D6.4'])]
    s64 = M.d64_summary(worlds64, arms64)
    prim = s62['decision']['primary']
    wr, tg = s64[f'written|{prim}'], s64[f'tight|{prim}']
    written_ok = bool(wr['FDR'] <= .10 and wr['FWER'] <= .05)
    tight_ok = bool(tg['FDR'] <= .10)
    s64['decision'] = dict(primary=prim, written_FDR=wr['FDR'], written_FWER=wr['FWER'], verdicts_stand=written_ok,
                           tighter_gate_applies=not written_ok, tight_FDR=tg['FDR'], tight_FWER=tg['FWER'],
                           descriptive_only=bool((not written_ok) and (not tight_ok)))
    s65 = summarize_65(res['D6.5'])
    s66 = summarize_66(res['D6.6'], log.get('d66_meta', {}))

    # ---------------------------------------------------------------- register (2.9): ran, then passed / failed per arm
    def up(e, a, ok, note, n=None, sr=None):
        k = keys[(e, a)]; REG.update(k, 'ran', n=n); REG.update(k, 'passed' if ok else 'failed', sr=sr, n=n, note=note)
    d1 = s61['decision']
    up('D6.1', 'a vol-scaled', d1['a']['passed'], 'decision rule of D6.1 (see RESULTS_D6.md)', n=M.R_RUNS)
    up('D6.1', 'b beta-adjusted', d1['b']['passed'], 'decision rule of D6.1', n=M.R_RUNS)
    up('D6.1', 'c sigma-standardized placebo', d1['c']['passed'], f"placebo false pass {d1['c']['placebo_fp']}", n=M.R_RUNS)
    up('D6.2', 'StepM vs Holm', s62['decision']['stepm_stays_primary'], f"primary: {prim}", n=s62['seeds'])
    up('D6.3', 'discount', True, f"published: best SR q95 {s63['primary']['best_sr_q95']:.2f}, best t q95 {s63['primary']['best_t_q95']:.2f} (K {M.K_PRIMARY})", n=M.R_RUNS)
    up('D6.4', 'gate as written', written_ok, f"FDR {wr['FDR']:.3f} FWER {wr['FWER']:.3f} ({prim})", n=len(worlds64))
    up('D6.4', 'tighter gate', tight_ok, f"FDR {tg['FDR']:.3f} FWER {tg['FWER']:.3f}; applies: {not written_ok}", n=len(worlds64))
    d5 = s65['decision']
    up('D6.5', 'PYS replica', d5['pys_in_band'], f"ARL0 in band: {d5['pys_in_band']}; proposed: {d5['proposed']}", n=2000 * 7300)
    up('D6.5', 'note design', d5['note_in_band'], f"ARL0 in band: {d5['note_in_band']}; proposed: {d5['proposed']}", n=2000 * 7300)
    for det, nm in (('ADWIN', 'ADWIN'), ('PH', 'PH'), ('DDM', 'DDM'), ('PH0', 'PH no-forgetting')):
        for arm in ('raw', 'std'):
            rows = [s66['streams'][fq]['rows'][f'{det}|{arm}'] for fq in s66['streams']]
            ok = all(r['in_band'] for r in rows) if arm == 'std' else all(r['outside_band'] for r in rows)
            up('D6.6', f'{nm} {arm}', ok, ('std: ratio in [0.7, 1.5]' if arm == 'std' else 'raw: ratio outside [0.7, 1.5]') + ' (daily, hourly): ' +
               ', '.join(fmt(r['ratio'], 2) if r['ratio'] is not None else (r['note'] or 'n/a') for r in rows))

    summary = dict(D61=s61, D62=s62, D63=s63, D64=s64, D65=s65, D66=s66)
    os.makedirs(M.OUTD, exist_ok=True)
    json.dump(_j(dict(log=log, summary=summary)), open(os.path.join(M.OUTD, 'D6.json'), 'w'), indent=1)
    disc = dict(written=time.strftime('%Y-%m-%d %H:%M:%S'), prereg_sha256=log['prereg_sha256'], entry='D6.3 methodology-H9',
                use='printed beside every S3 number (PREREG 2.11 e): an S3 annualized SR or t below these is consistent with selection noise',
                K=M.K_PRIMARY, openings=M.OPENINGS_PRIMARY, best_annualized_sr_null_q95=s63['primary']['best_sr_q95'],
                best_t_null_q95=s63['primary']['best_t_q95'], best_t_nw10_null_q95=s63['primary']['best_tnw_q95'],
                dedup_K=M.K_DEDUP, dedup_best_sr_q95=s63['primary']['dedup']['best_sr_q95'], dedup_best_t_q95=s63['primary']['dedup']['best_t_q95'])
    json.dump(_j(disc), open(os.path.join(M.OUTD, 'contamination_discount.json'), 'w'), indent=1)
    fdr = dict(written=time.strftime('%Y-%m-%d %H:%M:%S'), entry='D6.4 methodology-H10', primary_family_test=prim,
               gate_as_written=dict(FDR=wr['FDR'], FWER=wr['FWER'], power=wr['power']), tighter_gate=dict(FDR=tg['FDR'], FWER=tg['FWER'], power=tg['power']),
               verdicts_stand=written_ok, tighter_gate_applies=not written_ok, descriptive_only=s64['decision']['descriptive_only'],
               use='the measured FDR is printed next to every family verdict in RESULTS.md (section 1, D6.4)')
    json.dump(_j(fdr), open(os.path.join(M.OUTD, 'program_fdr.json'), 'w'), indent=1)
    json.dump(_j(dict(primary=prim, stepm_stays_primary=s62['decision']['stepm_stays_primary'], written=time.strftime('%Y-%m-%d %H:%M:%S'),
                      rule='D6.2: StepM FWER <= 5% and power >= 1.2 x Holm -> StepM stays primary; otherwise Holm becomes primary in every family')),
              open(os.path.join(M.OUTD, 'family_test_primary.json'), 'w'), indent=1)
    write_md(log, summary, keys, REG)
    print('RESULTS_D6.md written', flush=True)

def _h12(d, f): return (d or {}).get(f, '?')[:12]

def _ratio_txt(r):
    if r is None: return 'n/a'
    if r['ratio'] is not None: return fmt(r['ratio'], 2)
    if r.get('ratio_lower') is not None: return f"> {r['ratio_lower']:.1f} (no realized alarm)"
    if r.get('ratio_upper') is not None: return f"< {r['ratio_upper']:.2f} (no design alarm)"
    return 'not estimable'

def write_md(log, S, keys, REG):
    L = []; A = L.append
    s61, s62, s63, s64, s65, s66 = S['D61'], S['D62'], S['D63'], S['D64'], S['D65'], S['D66']
    r61, r13 = log.get('rerun61'), log.get('rerun13'); rend = (log.get('renders') or [{}])[-1]
    A('# RESULTS_D6: batch D6, forward-test machinery B (research_V0.11)\n')
    A(f"PREREG.md SHA-256 {log['prereg_sha256']} (unchanged; out/prereg.sha256). Run started {log['t_start']}, ended {log['t_end']} (UTC on this machine), "
      f"{log['elapsed_s'] / 60:.0f} minutes with 2 worker processes. Code: b_D6.py, b_D6_report.py; lib.py, lib_stats.py, lib_engine.py, lib_power.py of batch L (unchanged). "
      f"No B batch has run; no outcome of any later batch is used. Every input ends on 2025-12-08 (S3 is not read), so no vault_open trial." +
      (f" D6.1 was rerun in full after a bug fix (D-D6-11) at {r61['t']} as 3 counted variant trials." if r61 else '') +
      (f" After the adversarial verification, every D6.1 and D6.6 arm was rerun after the exposure-alignment fix (D-D6-13) at {r13['t']} as 11 counted variant trials; "
       f"**the D6.1 and D6.6 numbers below are the D-D6-13 rerun's**; D6.2-D6.5 are the main run's (they do not use the exposure)." if r13 else '') +
      (f" This file was rendered at {rend.get('t')} by b_D6.py {_h12(rend.get('code_sha256'), 'b_D6.py')} and b_D6_report.py {_h12(rend.get('code_sha256'), 'b_D6_report.py')} (SHA-256, first 12 hex; D-D6-12)." if rend else '') + "\n")
    d1, d2, d4, d5, d6 = s61['decision'], s62['decision'], s64['decision'], s65['decision'], s66['decision']
    A('## Verdict\n')
    A('| entry | decision rule met | consequence |'); A('|---|---|---|')
    A(f"| D6.1 methodology-H4 (a) vol-scaled excess | {fmt(d1['a']['passed'])} | " + ('reported next to the raw test in the vault' if d1['a']['passed'] else 'not reported as a faster test (rule not met)') + ' |')
    A(f"| D6.1 methodology-H4 (b) beta-adjusted skill test | {fmt(d1['b']['passed'])} | " + ('reported next to the raw money test in the vault' if d1['b']['passed'] else 'not reported as a faster test (rule not met)') + ' |')
    dc = d1['c']
    A(f"| D6.1 (c) volatility_regimes-H9: sigma-standardized differences (placebo false-pass part and (a)'s days part) | {fmt(dc['passed'])} | " +
      ('the sigma-standardized test is reported next to the raw test in the vault' if dc['passed'] else
       f"rule not met (D-D6-16): false-pass part, the placebo false pass of (a)'s statistic, {fmt(dc['placebo_fp'], 4)} (<= 0.05: {fmt(dc['fp_ok'])}); days part = (a)'s: {'met' if dc['days_ok_from_a'] else 'not met'}. "
       "**The sigma-standardized test is not reported next to the raw test in the vault, and no later batch may cite (c) as a reason to do so.**") + ' |')
    A(f"| D6.2 methodology-H5 (StepM vs Holm) | {fmt(d2['stepm_stays_primary'])} | **{'StepM stays primary' if d2['stepm_stays_primary'] else 'Holm becomes primary in every family of this PREREG (automatic, pre-specified)'}** |")
    A(f"| D6.3 methodology-H9 (contamination discount) | descriptive | null 95th percentile of the best annualized SR {s63['primary']['best_sr_q95']:.2f} and best t {s63['primary']['best_t_q95']:.2f} (K = {M.K_PRIMARY}; K = {M.K_DEDUP}: {s63['primary']['dedup']['best_t_q95']:.2f}; K = 300: {s63['primary']['k300']['best_t_q95']:.2f}); out/D6/contamination_discount.json, printed beside every S3 number with its sensitivity rows |")
    A(f"| D6.4 methodology-H10 (program error rates) | {fmt(d4['verdicts_stand'])} | written gate: FDR {fmt(d4['written_FDR'])}, FWER {fmt(d4['written_FWER'])}; " +
      ('verdicts stand as written' if d4['verdicts_stand'] else f"**the tighter gate of D6.4 applies to every family** (its FDR {fmt(d4['tight_FDR'])}" + ('; **every pass is descriptive-only**' if d4['descriptive_only'] else '') + ')') + ' |')
    A(f"| D6.5 continuous_learning-H10V (harm CUSUM) | {fmt(d5['both_in_band'])} | " + (f"the {'PYS replica' if d5['proposed'] == 'pys' else 'note design'} is proposed as the loop's automatic-rollback detector (shadow first, owner approval, 2.12)" if d5['proposed'] in ('pys', 'note') else 'no detector is proposed: ' + ('PYS replica ' if not d5['pys_in_band'] else '') + ('and ' if (not d5['pys_in_band'] and not d5['note_in_band']) else '') + ('note design ' if not d5['note_in_band'] else '') + 'outside ARL0 x [0.7, 1.5]') + ' |')
    A(f"| D6.6 continuous_learning-H11V (detector standardization) | {fmt(d6['met'])} | " + ('proposal: every drift detector standardizes its input (shadow beside the live ones, owner approval, 2.12)' if d6['met'] else 'no proposal (rule not met)') + ' |')
    A('')
    A(f"**Program FDR (D6.4), to be printed next to every family verdict in RESULTS.md:** gate as written ({d4['primary']} primary) FDR {fmt(d4['written_FDR'])}, FWER {fmt(d4['written_FWER'])}; tighter gate FDR {fmt(d4['tight_FDR'])}, FWER {fmt(d4['tight_FWER'])} (out/D6/program_fdr.json).\n")
    A(f"Inputs: published pairs over {log['inputs']['n_days']} days 2014-01-01..2025-12-08 (85 USD, cex0): " +
      '; '.join(f"{k} SD {v['sd']:.5f}, active share {v['pact']:.3f}, PW block x {v['block_x']:.1f}, d {v['block_d']:.1f}" for k, v in log['inputs']['pairs'].items()) +
      f". HAR sigma-hat switch date {log['inputs']['switch_date']}. Validation before the run (synthetic data, guarded lib calls): {json.dumps({k: v for k, v in log['validation'].items() if not isinstance(v, list)})}; "
      f"ADWIN lib vs numba alarm counts {log['validation']['adwin_lib_vs_numba']}; Page-Hinkley {log['validation']['ph_lib_vs_numba']}; DDM river transcription vs numba {log['validation']['ddm_river_vs_numba']} (lib_stats.DDM on the same streams: {log['validation']['ddm_lib_counts']}); PYS R transcription vs numba (alarms, first) {log['validation']['pys_ref_vs_numba']}." +
      (f" Exposure alignment (D-D6-13): corr(exposure x BTC return, engine V7ns return) {r13['d61_meta']['alignment']['e_force']:.4f} with exposure[t] (used now, as D5) and {r13['d61_meta']['alignment']['e_prev']:.4f} with exposure[t-1] (the main run and the D-D6-11 rerun)." if r13 else '') + "\n")

    # ---------------- D6.1
    A('## D6.1 methodology-H4 (+ volatility_regimes-H9): variance reduction\n')
    A(f"Promotion test: D5's choice (tLD, fixed-b Bartlett b = 0.1, 26 looks, alpha 0.05; boundaries {', '.join(f'{v:.2f}' for v in log['d61_bounds'][:3])} ... {', '.join(f'{v:.2f}' for v in log['d61_bounds'][-3:])}), no futility, no floor. 10,000 paths per world. "
      f"'equal fp' = the arm's boundaries scaled by c so its null false pass equals the raw test's in that world. Days: median over all paths (never = no pass within 728 days).\n")
    pm = (r13 or {}).get('d61_meta', {}).get('placebo')
    for w, W in s61['worlds'].items():
        if w in log.get('d61_meta', {}):
            A(f"**World {w}** (full-sample intercept of x on R {log['d61_meta'][w]['alpha_full']:.2e}, slope {log['d61_meta'][w]['beta_full']:.3f})")
        else:
            A(f"**World {w}** (placebo pairs: V7ns rebuilt as the exposure in force on day t (exposure[t], D-D6-13) x BTC return, against the same with each exposure change delayed one day with probability 1/2; 20 draws" +
              (f"; exposure changes on {pm['exposure_change_share']:.3f} of days, placebo SD {pm['sd']:.5f}, zero share {pm['zero_share']:.3f}" if pm else '') + ')')
        A('')
        A('| arm | false pass as designed (SE) | c at equal fp | ' + ' | '.join(f'{c}: median days designed / equal fp (power 730)' for c in sorted(W['raw']['cells'])) + ' |')
        A('|---|---|---|' + '---|' * len(W['raw']['cells']))
        for arm, R in W.items():
            A(f"| {arm} | {fmt(R['fp_designed'], 4)} ({fmt(R['fp_se'], 4)}) | {fmt(R['c_equal_fp'])} | " +
              ' | '.join(f"{fmt(R['cells'][c]['median_days_designed'], 0)} / {fmt(R['cells'][c]['median_days_equal_fp'], 0)} ({fmt(R['cells'][c]['power730_equal_fp'], 2)})" for c in sorted(R['cells'])) + ' |')
        A('')
    if r13 and r13.get('pair_worlds_identical_to_rerun61'):
        A("Pair worlds v7z, v7q and V7 do not use the exposure; with the same seeds they reproduce the D-D6-11 rerun exactly: " +
          ', '.join(f"{w} {fmt(v)}" for w, v in r13['pair_worlds_identical_to_rerun61'].items()) + '.\n')
    for arm in ('a', 'b'):
        D = d1[arm]
        A(f"Decision {arm}: (i) false pass <= 0.05 in every world (point estimate, D-D6-14): {fmt(D['fp_ok'])} (" + ', '.join(f"{w} {v:.4f}" for w, v in D['fp'].items()) +
          f"; with the pre-run band {M.BAND5:.4f}: {fmt(D['fp_ok_band'])}); (ii) at least 10% fewer median days at equal fp than raw in every one of the 6 primary cells (D-D6-15): " +
          '; '.join(f"{c['world']} {c['edge']} IR {c['ir']}: {fmt(c['arm_median_equal_fp'], 0)} vs {fmt(c['raw_median'], 0)} (ratio {fmt(c['ratio'], 2)}, {'ok' if c['ok'] else 'no'})" for c in D['cells']) +
          f" -> **{'met' if D['passed'] else 'not met'}**" + ('' if D['passed'] == D['passed_band'] else f" (with the band: {'met' if D['passed_band'] else 'not met'})") + '.\n')
        pi = D['pooled_info']
        A(f"For information only (D-D6-15; not the rule): all paths of the 6 primary cells pooled, {arm} {fmt(pi['arm_median_equal_fp'], 0)} vs raw {fmt(pi['raw_median'], 0)} median days (ratio {fmt(pi['ratio'], 2)}, 10% fewer: {fmt(pi['ok'])}); "
          f"median of the 6 cell ratios {fmt(pi['median_cell_ratio'], 2)} (<= 0.9: {fmt(pi['median_cell_ratio_ok'])}); the pooled reading with (i) would be {'met' if D['passed_pooled_info'] else 'not met'}.\n")
    A(f"Decision (c) volatility_regimes-H9 (the sigma-standardized statistic of (a) on placebo pairs; D6.1's rule has two parts, false pass <= 5% and >= 10% fewer days): "
      f"false-pass part: placebo false pass of (a) {fmt(dc['placebo_fp'], 4)} (<= 0.05: {fmt(dc['fp_ok'])}; band: {fmt(dc['fp_ok_band'])}) [raw {fmt(dc['placebo_fp_raw'], 4)}, (b) {fmt(dc['placebo_fp_b'], 4)}, for reference]; "
      f"days part = (a)'s (the same statistic): {'met' if dc['days_ok_from_a'] else 'not met'} -> **{'met' if dc['passed'] else 'not met'}** (D-D6-16). "
      "volatility_regimes-H9's own CI-width metric (>= 20% narrower) is replaced in the PREREG by D6.1's days metric and is not measured here.\n")
    # superseded runs
    runs = [(nm, S[k]) for nm, k in (('main run', 'D61_first_run'), ('D-D6-11 rerun', 'D61_rerun61')) if k in S] + [('D-D6-13 rerun (current)', s61)]
    if len(runs) > 1:
        A("**Superseded runs (for the record).** The main run had no guard for degenerate windows: arm (b)'s null subtracts the full-sample intercept on every day, so a window made only of structural-zero days became a small constant, "
          "the OLS residuals were floating-point dust and the intercept t ran to about 1e15 (D-D6-11). The main run and the D-D6-11 rerun also built the placebo pairs with exposure[t-1] (D-D6-13). False pass as designed / c at equal fp:\n")
        A('| world | run | raw | a | b |'); A('|---|---|---|---|---|')
        for w in s61['worlds']:
            for nm, Sx in runs:
                if w not in Sx['worlds']: continue
                W = Sx['worlds'][w]
                A(f"| {w} | {nm} | " + ' | '.join(f"{fmt(W[a]['fp_designed'], 4)} / " + (f"{W[a]['c_equal_fp']:.3f}" if W[a]['c_equal_fp'] < 1e6 else f"{W[a]['c_equal_fp']:.3g}") for a in ('raw', 'a', 'b')) + ' |')
        A('')
        for nm, Sx in runs[:-1]:
            dd = Sx['decision']; cc = dd.get('c_corrected', {})
            A(f"- {nm}: (a) {'met' if dd['a']['passed'] else 'not met'}, (b) {'met' if dd['b']['passed'] else 'not met'}, (c) recorded {'met' if dd['c']['passed'] else 'not met'}"
              + (f", corrected **{'met' if cc.get('passed') else 'not met'}** (D-D6-16: placebo false pass of (a) {fmt(cc.get('placebo_fp'), 4)}, days part = (a)'s: {'met' if cc.get('days_ok_from_a') else 'not met'})" if cc else '') + '.')
        A("\nArms raw and (a) never meet the degenerate case of D-D6-11 (their zero days stay exactly 0, so such a window has variance 0 and t = 0 in every run).\n")

    # ---------------- D6.2
    A('## D6.2 methodology-H5: StepM vs Holm on the 143 loop rules\n')
    di = log['d62_inputs']
    A(f"Rebuilt with lib: {di['n_rules']} rules x {di['T']} days, zero share {di['zero_share']:.3f}, median pairwise correlation {di['median_corr']:.2f}, world block {di['block_world']:.1f}. "
      f"Reproduction check against the loop study (before demeaning): mean excess of a rule over V7ns {di['reproduction']['mean_excess_pts_a_year']:.2f} points a year "
      f"(as a 25% satellite {di['reproduction']['mean_satellite_pts_a_year']:.2f}), {di['reproduction']['n_negative']} of {di['n_rules']} negative, best {di['reproduction']['best']} {di['reproduction']['best_pts']:.2f} "
      f"(published: {di['reproduction']['published']}). {s62['seeds']} seeds; {s62.get('n_plant', '?')} rules planted per seed. FWER Monte Carlo SE at 5%: {d2['fwer_se']:.3f}.\n")
    A('| configuration | procedure | FWER | FDR | power | mean false rejections | mean true rejections |'); A('|---|---|---|---|---|---|---|')
    for ir, C in s62['configs'].items():
        for p, v in C.items():
            A(f"| {'null' if ir == '0.0' else 'IR ' + ir} | {p} | {fmt(v['fwer'])} | {fmt(v['fdr'])} | {fmt(v['power']) if v['power'] is not None else '-'} | {fmt(v['mean_false'], 2)} | {fmt(v['mean_true'], 2)} |")
    A(f"\nDecision: StepM FWER (max over configurations) {fmt(d2['fwer_max']['stepm'])} (<= 0.05, the point estimate as fixed before the run and the one convention of D-D6-14: {fmt(d2['fwer_max']['stepm'] <= .05)}); pooled power StepM {fmt(d2['power_pooled']['stepm'])} vs Holm {fmt(d2['power_pooled']['holm'])} "
      f"(ratio {fmt(d2['ratio_stepm_holm'], 2)}, bar 1.2) -> **{'StepM stays primary' if d2['stepm_stays_primary'] else 'Holm becomes primary in every family (automatic)'}**. The pre-registered expectation was a small gain (Schultzberg 2026).\n")

    # ---------------- D6.3
    A('## D6.3 methodology-H9: contamination discount of the old vault\n')
    A(f"Openings simulated (primary, the PREREG list read literally): {', '.join(f'{n} {k}' for n, k in M.OPENINGS_PRIMARY)} = {M.K_PRIMARY} tests in one null year of 365 days; "
      f"de-duplicated reading (the three 'uncounted' openings are 9.9.24, V0.03 and V0.05 themselves): {M.K_DEDUP}. 10,000 null years per world (lib.synthetic of each published pair, correlation across the year's tests 0.3/0.6/0.9).\n")
    A('| world (pair, rho) | ' + ' | '.join(f'K {K}: best SR q95 / best t q95 / best NW t q95' for K in M.K_LIST) + ' |'); A('|---|' + '---|' * len(M.K_LIST))
    for w, W in s63['worlds'].items():
        A(f"| {w} | " + ' | '.join(f"{W[str(K)]['sr']['q95']:.2f} / {W[str(K)]['t']['q95']:.2f} / {W[str(K)]['tnw']['q95']:.2f}" for K in M.K_LIST) + ' |')
    pr = s63['primary']
    A(f"\n**Discount (primary, the largest over the 9 worlds, K = {M.K_PRIMARY}): best annualized SR {pr['best_sr_q95']:.2f}, best t {pr['best_t_q95']:.2f} (Newey-West t {pr['best_tnw_q95']:.2f}).** "
      f"De-duplicated K = {M.K_DEDUP}: SR {pr['dedup']['best_sr_q95']:.2f}, t {pr['dedup']['best_t_q95']:.2f}; K = 300: SR {pr['k300']['best_sr_q95']:.2f}, t {pr['k300']['best_t_q95']:.2f}. "
      'An S3 statistic below the discount is "consistent with selection noise". The K = 78 and K = 300 rows are sensitivities of the test count (D-D6-5) and are printed beside the discount wherever it is used.\n')
    A('Published old-vault results against the discount (t statistics as published; they are of different kinds and are compared only as written):\n')
    A('| result | t | above the discount t? |'); A('|---|---|---|')
    for nm, v, _ in PUBLISHED_OLD_VAULT: A(f"| {nm} | {v:.2f} | {fmt(v > pr['best_t_q95'])} |")
    A('')

    # ---------------- D6.4
    A('## D6.4 methodology-H10: calibration of this program\'s own error rates\n')
    nn = s64[f"written|{d4['primary']}"]['n_null']; npl = s64[f"written|{d4['primary']}"]['n_planted']
    A(f"{nn} null and {npl} planted worlds (the first half of the planted worlds at IR 0.5, the second at IR 1.0; 9 planted arms per planted world: F-VOL 3, F-DIST 3, F-SLEEVE 2, F-RISK 1). Family test primary per D6.2: **{d4['primary']}**. Monte Carlo SE of a 5% rate on {nn} worlds: {mc_se(.05, max(nn, 1)):.3f}.\n")
    A('| gate | family test | FWER null worlds | FWER planted worlds | FDR planted worlds | FWER (max) | FDR (max) | power IR 0.5 | power IR 1.0 | null worlds with a pass |'); A('|---|---|---|---|---|---|---|---|---|---|')
    for k in ('written|stepm', 'written|holm', 'tight|stepm', 'tight|holm'):
        v = s64[k]; g, p = k.split('|')
        A(f"| {g} | {p} | {fmt(v['fwer_null'])} | {fmt(v['fwer_planted'])} | {fmt(v['fdr_planted'])} | {fmt(v['FWER'])} | {fmt(v['FDR'])} | {fmt(v['power_ir05'])} | {fmt(v['power_ir10'])} | {v['null_worlds_with_pass']} of {v['n_null']} |")
    A(f"\nPer-family pass rate of null arms in null worlds (gate as written, {d4['primary']}): " + ', '.join(f"{f} {v:.4f}" for f, v in sorted(s64[f"written|{d4['primary']}"]['fam_null_pass_rate'].items())) + '.\n')
    A(f"Decision: FDR <= 10% and FWER <= 5% for the gate as written (point estimates, D-D6-14): **{'met: verdicts stand as written' if d4['verdicts_stand'] else 'not met: the tighter gate (t >= 3.8 for every member, family FWER 1%, SPA p < 0.05) applies to every family'}**" +
      ('' if d4['verdicts_stand'] else f"; tighter-gate FDR {fmt(d4['tight_FDR'])} -> " + ('**every pass of this PREREG is labelled descriptive-only**' if d4['descriptive_only'] else 'passes keep their labels under the tighter gate')) + '.\n')

    # ---------------- D6.5
    A('## D6.5 continuous_learning-H10V (+ -H1): harm CUSUM, replicated first\n')
    A(f"Design ARL0 1,825 days (5 years). Note's design threshold (Siegmund, reference IR -2, unit variance): h = {log['d65_h_note']:.3f}. PYS replica: reference IR -1 (midpoint of 0 and -2), h recalibrated per series by bootstrap (mean block 10 days).\n")
    A('| world | PYS h | PYS ARL0 (ratio) | note ARL0 (ratio) | IR -2 median delay PYS / note | IR -3 | IR -5 | within 180 days at IR -3 PYS / note | PYS S1-calibrated on S2 (ratio) | note on S2 (ratio) |'); A('|---|---|---|---|---|---|---|---|---|---|')
    for w, W in s65['worlds'].items():
        dl = W['delays']; oo = W.get('oos')
        A(f"| {w} | {W['h_pys']:.3g} | {fmt(W['arl_pys'], 0)} ({fmt(W['ratio_pys'], 2)}) | {fmt(W['arl_note'], 0)} ({fmt(W['ratio_note'], 2)}) | "
          f"{fmt(dl['-2']['median_pys'], 0)} / {fmt(dl['-2']['median_note'], 0)} | {fmt(dl['-3']['median_pys'], 0)} / {fmt(dl['-3']['median_note'], 0)} | {fmt(dl['-5']['median_pys'], 0)} / {fmt(dl['-5']['median_note'], 0)} | "
          f"{fmt(dl['-3']['within180_pys'], 2)} / {fmt(dl['-3']['within180_note'], 2)} | " + (f"{fmt(oo['arl_s2'], 0)} ({fmt(oo['ratio_s2'], 2)})" if oo else '-') + ' | ' + (f"{fmt(oo['arl_note_s2'], 0)} ({fmt(oo['ratio_note_s2'], 2)})" if oo else '-') + ' |')
    A(f"\nDecision: PYS ARL0 within [0.7, 1.5] x design in every published world: {fmt(d5['pys_in_band'])}; note design: {fmt(d5['note_in_band'])}. Pooled median delay at IR -3: PYS {fmt(d5['pooled_median_delay_ir3']['pys'], 0)}, note {fmt(d5['pooled_median_delay_ir3']['note'], 0)} days -> "
      + (f"**the {'PYS replica' if d5['proposed'] == 'pys' else 'note design'} is proposed** (shadow, owner approval, 2.12)." if d5['proposed'] in ('pys', 'note') else '**no proposal** (both arms must meet the ARL0 band; H10V: record the miss; the e-CUSUM fallback of H1 is not part of this PREREG entry).') + '\n')

    # ---------------- D6.6
    A('## D6.6 continuous_learning-H11V (+ -H2): detector calibration needs standardization\n')
    if r13: A("Streams built with the exposure in force on day t = exposure[t] (D-D6-13), on the day and on each of its hours. Numbers of the D-D6-13 rerun; the main run's (exposure[t-1]) follow the tables.\n")
    for fq, Sx in s66['streams'].items():
        m = Sx['meta'] or {}
        A(f"**{fq}** ({Sx['n_obs']:,} bootstrap observations; stream: {m.get('n', 0):,} observations, SD raw {m.get('sd_x', float('nan')):.5f}, SD standardized {m.get('sd_z', float('nan')):.3f}, zero share {m.get('zero_share', float('nan')):.3f}, block {m.get('block', float('nan')):.1f}; "
          f"DDM error rates raw {m.get('err_rate_raw', float('nan')):.3f}, standardized {m.get('err_rate_std', float('nan')):.3f})\n")
        A('| detector | input | alarms (bootstrap) | alarms (design) | ARL0 realized | ARL0 design | ratio | in [0.7, 1.5] | outside the band | ratio vs own-scale Gaussian design | note |'); A('|---|---|---|---|---|---|---|---|---|---|---|')
        for k, r in Sx['rows'].items():
            d_, a_ = k.split('|')
            A(f"| {d_ if d_ != 'PH0' else 'PH without forgetting'} | {a_} | {r['alarms']} | {r['design_alarms']} | {fmt(r['arl_realized'], 0)} | {fmt(r['arl_design'], 0)} | {fmt(r['ratio'], 2)} | {fmt(r['in_band'])} | {fmt(r['outside_band'])} | {fmt(r['ratio_own_scale'], 2)} | {r['note']} |")
        dd = d6['per_stream'][fq]
        A(f"\n{fq}: standardized in band for ADWIN, PH, DDM: {fmt(dd['std_all_in_band'])}; raw outside the band for {dd['raw_outside_count']} of 3 -> {'met' if dd['met'] else 'not met'}.\n")
    A(f"Decision (daily and hourly): **{'met' if d6['met'] else 'not met'}**.\n")
    if 'D66_first_run' in S:
        f6 = S['D66_first_run']
        A("**Superseded run (main run, exposure[t-1]; D-D6-13).** Realized / design ARL0 ratio, main run vs D-D6-13 rerun (own-scale ratio in brackets):\n")
        A('| detector | input | daily: main run | daily: D-D6-13 | hourly: main run | hourly: D-D6-13 |'); A('|---|---|---|---|---|---|')
        for k in s66['streams']['daily']['rows']:
            d_, a_ = k.split('|'); cells = []
            for fq in ('daily', 'hourly'):
                for Sx in (f6, s66):
                    r = Sx['streams'].get(fq, {}).get('rows', {}).get(k)
                    cells.append(_ratio_txt(r) + (f" [{fmt(r['ratio_own_scale'], 2)}]" if r and r.get('ratio_own_scale') is not None else ''))
            A(f"| {d_ if d_ != 'PH0' else 'PH without forgetting'} | {a_} | " + ' | '.join(cells) + ' |')
        A('\nStreams, main run vs D-D6-13: ' + '; '.join(f"{fq} SD standardized {(f6['streams'][fq]['meta'] or {}).get('sd_z', float('nan')):.3f} vs {(s66['streams'][fq]['meta'] or {}).get('sd_z', float('nan')):.3f}, "
                                                        f"DDM error rate raw {(f6['streams'][fq]['meta'] or {}).get('err_rate_raw', float('nan')):.3f} vs {(s66['streams'][fq]['meta'] or {}).get('err_rate_raw', float('nan')):.3f}, standardized {(f6['streams'][fq]['meta'] or {}).get('err_rate_std', float('nan')):.3f} vs {(s66['streams'][fq]['meta'] or {}).get('err_rate_std', float('nan')):.3f}" for fq in s66['streams'] if fq in f6['streams']) +
          f". Main-run decision: {'met' if f6['decision']['met'] else 'not met'}; D-D6-13: {'met' if d6['met'] else 'not met'}.\n")

    # ---------------- notes on reading (facts from the tables above; no decision is changed by them)
    A('## Notes on reading the results\n')
    from scipy import stats as _sst
    nf = int(round(s62['configs']['0.0']['stepm']['fwer'] * s62['seeds']))
    band200 = .05 + 1.96 * np.sqrt(.05 * .95 / s62['seeds'])
    A(f"- D6.2: StepM's FWER estimate in the unplanted worlds is {s62['configs']['0.0']['stepm']['fwer']:.3f} ({nf} of {s62['seeds']} seeds); a procedure whose true FWER is exactly 5% shows {nf} or more in {1 - _sst.binom.cdf(nf - 1, s62['seeds'], .05):.2f} of such experiments, so this run alone is weak evidence that lib's StepM is oversized "
      f"(the verifier's independent run gave {17 / 200:.3f}, 17 of 200). The rule is on the point estimate (D-D6-14), so the pre-specified switch to Holm applies; a Monte Carlo band at {s62['seeds']} seeds ({band200:.3f}) would have kept StepM, and that reading is not used. StepM found {d2['ratio_stepm_holm']:.2f}x Holm's planted edges.")
    A(f"- D6.4: with the primary family test ({d4['primary']}) no null world produced a pass, and the program's power is small: {s64[f'written|' + d4['primary']]['power_ir05']:.3f} at IR 0.5 and {s64[f'written|' + d4['primary']]['power_ir10']:.3f} at IR 1.0 (share of planted arms passing), in line with batch L's power table (most arms descriptive-shadow). The gate stack is conservative, not leaky, in these worlds.")
    A("- D6.5: the published family-minus-V7ns series are exactly 0 on 57-70% of days. An EWMA sigma decays during a zero run and the next non-zero day becomes a very large standardized value, so the note's design with its Gaussian threshold alarms every 7-10 months (ARL0 228-296 days against 1,825; on i.i.d. data it is 0.87 x design). The PYS replica meets its ARL0 only because its threshold is recalibrated on the same series (h 1,700-5,100 against 33 on i.i.d. data); that makes its median delay at IR -3 one to two years, and calibrated on S1 and run on S2 its ARL0 is 0.63 to 17 x design. Neither arm is a usable automatic-rollback detector on these streams as specified.")
    parts = []
    for fq, Sx in s66['streams'].items():
        rw = Sx['rows']; m = Sx['meta'] or {}
        raw_never = [d for d in ('ADWIN', 'PH', 'PH0') if rw[f'{d}|raw']['alarms'] == 0]
        parts.append(f"{fq}: raw inputs never alarm for {', '.join(x if x != 'PH0' else 'PH without forgetting' for x in raw_never) or 'no detector'}; standardized ratios to the unit-scale design " +
                     ', '.join(f"{d if d != 'PH0' else 'PH without forgetting'} {_ratio_txt(rw[f'{d}|std'])}" for d in ('ADWIN', 'PH', 'PH0', 'DDM')) +
                     f"; against an i.i.d. Gaussian at the standardized stream's own SD ({m.get('sd_z', float('nan')):.2f}; the excess is exactly 0 on {m.get('zero_share', float('nan')):.0%} of the {'days' if fq == 'daily' else 'hours'}, when V7ns is fully invested) " +
                     ', '.join(f"{d if d != 'PH0' else 'PH without forgetting'} {fmt(rw[f'{d}|std']['ratio_own_scale'], 2)}" for d in ('ADWIN', 'PH', 'PH0')) +
                     " (inside the band: " + (', '.join(d if d != 'PH0' else 'PH without forgetting' for d in ('ADWIN', 'PH', 'PH0') if rw[f'{d}|std']['ratio_own_scale'] is not None and .7 <= rw[f'{d}|std']['ratio_own_scale'] <= 1.5) or 'none') + ')')
    A("- D6.6 (D-D6-13 numbers): " + '. '.join(parts) + '. The own-scale ratios are secondary and decide nothing.')
    A("- Trial statuses: for D6.6 a raw arm's 'passed' means its ratio is outside the band as the rule requires, a standardized arm's 'passed' means inside the band; D6.4's 'tighter gate' status records whether its FDR is <= 10%, and that gate is not applied because the gate as written met the rule.\n")
    # ---------------- deviations
    A('## Deviations and interpretations (2.14)\n')
    for t in deviations(log, S): A(f'- {t}')
    A('')
    # ---------------- verification log
    A('## Verification log (adversarial verification of D6, fix round)\n')
    for t in verification_log(log, S): A(f'- {t}')
    A('')
    # ---------------- trial records
    A('## Trial records (2.9)\n')
    A('out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch D6 registered 17 counted trials in family deterministic (one per listed arm) and updated each to ran and passed / failed; '
      'the 17 keys of the aborted first start are archived (D-D6-10); the D6.1 rerun (D-D6-11) added 3 counted variant trials; the D-D6-13 rerun added 11 (3 D6.1, 8 D6.6). '
      "Correcting status lines of the fix round: the (c) keys of the main run and of the D-D6-11 rerun got a 'failed' line (D-D6-16); the 8 D6.6 keys of the main run got an 'archived' line with n (superseded by the D-D6-13 rerun; D-D6-17). "
      'sr is empty on every D6 row (a deterministic arm has no t or Sharpe; D-D6-17). Every key stays counted.\n')
    A('| entry | arm | key (first 16) | final status | n |'); A('|---|---|---|---|---|')
    rows = REG.T.rows()
    for (e, a), k in keys.items():
        st = [r for r in rows if r.get('key') == k]
        nn_ = next((r['n'] for r in reversed(st) if r.get('n') is not None), None)
        A(f"| {e} | {a} | {k[:16]} | {st[-1]['status'] if st else '?'} | {nn_ if nn_ is not None else '-'} |")
    A('\nNo vault_open trial (no S3 outcome was read).\n')
    A('## Files\n')
    A('- research_V0.11/b_D6.py, b_D6_report.py')
    A('- out/D6/D6.json (all numbers and the run log; summary.D61 and summary.D66 are the D-D6-13 rerun, summary.D61_first_run, D61_rerun61 and D66_first_run the superseded runs; log.renders holds the code hashes of every rendering), out/D6/RESULTS_D6.md, out/D6/contamination_discount.json (D6.3, for 2.11 e), out/D6/program_fdr.json (D6.4, for every family verdict), out/D6/family_test_primary.json (D6.2)')
    open(os.path.join(M.OUTD, 'RESULTS_D6.md'), 'w').write('\n'.join(L) + '\n')

def deviations(log, S):
    d1 = S['D61']['decision']
    same_band = all(d1[a]['passed'] == d1[a].get('passed_band', d1[a]['passed']) for a in ('a', 'b', 'c'))
    runs_c = [S[k]['decision'].get('c_corrected', S[k]['decision']['c']) for k in ('D61_first_run', 'D61_rerun61') if k in S] + [d1['c']]
    c_txt = ("(a)'s days condition is not met in any run, so (c) is not met in every run. " if not any(c.get('days_ok_from_a') for c in runs_c)
             else "(c)'s corrected decision per run is printed in the D6.1 section. ")
    r13 = log.get('rerun13') or {}; al = (r13.get('d61_meta') or {}).get('alignment') or {}
    ren = log.get('renders') or []
    h = lambda d, f: (d or {}).get(f, '?')[:12]
    same = r13.get('pair_worlds_identical_to_rerun61') or {}
    return [
    'D-D6-1 Seeds. 2.8 says seed = 20261216 + the entry number; the D entries have no single number, so D6.k uses 20261216 + 600 + k (D5 used + 5 for its batch).',
    "D-D6-2 Demeaning. The published pairs are demeaned on their active (non-zero) days, as D5 did, so the structural zero days (family and V7ns in the same position) stay exactly 0; plain demeaning would turn 57-70% of the days into a small constant. Planted effects on those series are put on the active days, scaled by 1/p_active (D5's D-D5-2).",
    "D-D6-3 D6.1. 'Pass' = D5's promotion test as D5 chose it (tLD), without futility and floor; 'equal false pass' = a constant multiple of each arm's boundaries; arm (c) merges volatility_regimes-H9, whose statistic is (a)'s: it is (a)'s statistic on the placebo pairs, judged by both parts of D6.1's rule, its placebo false pass <= 5% and (a)'s days condition (the docstring fixed before the run says '(c) inherits (a)'s days'; the report code of the main run applied the first part only: D-D6-16); each arm runs on its own centred null; arm (b)'s null removes the full-sample intercept on every day. The decision cells (IR 2, IR 3 where the raw median is not reached) were fixed before the run.",
    "D-D6-4 D6.2. The loop rules are rebuilt on lib's engine close and lib's V7ns at 1,000 USD (the loop used goal_research/competitive's daily close and vol_core's V7ns); IR 0.5 and IR 1.0 are run as two configurations on the same 14 planted rules (not mixed in one world); StepM is lib's procedure, vectorized and checked against lib.stepm; Holm/BH/BY use the marginal bootstrap p-values of the same draws (with 5,000 draws a p-value is a multiple of 0.0002).",
    "D-D6-5 D6.3. The PREREG adds 'the three earlier uncounted openings at their recorded counts' to the four counted openings; app/trials.py and research_V0.06/RESULTS.md say those three are 9.9.24, V0.03 and V0.05 themselves (counted later in BACKFILL). The literal reading (K = 145, the larger discount, counting those three twice) is primary; the de-duplicated K = 78 is printed beside it. V0.03 counts its 2 R3 lot tests (its 28-frame cells and the 324-cell grid of that opening had no proposal alive in the vault and are not counted). The openings by the goal_research studies (self_loop, zero_fee_edge, vol_targeted_core, competitive, market_making; self_improving_loop.md) are not in the PREREG list; K = 300 is printed as a sensitivity. The tests of a year share one common factor at the pre-set correlation; they are modelled as return-difference series (annualized SR and t), although the recorded openings scored different statistics.",
    "D-D6-6 D6.4 is a model of the gate stack, not a rerun of every entry's own conditions: each arm is a studentized mean of a synthetic loss-differential series with its sample size and horizon; the entries' own extra conditions (CVaR and MaxDD bars, CAGR margins, calibration slopes, coverage) are not modelled (they can only remove passes, so the measured FWER and FDR are upper bounds in that respect); families are independent (the conservative direction for a union); the 7 non-passable arms are members that never pass; Holm members (2.8) get their own bootstrap p-values and Holm at the family level, separately from the StepM members (2.8 names no split); the tighter gate's 1% also applies to the Holm members; sub-daily arms (B7.5 1 h and 4 h) are capped at 2,922 observations; arms with fewer than 200 observations in a window are spread over the window as event samples; extra sub-windows (window ids 2 and 3 of spans_by_arm.csv) are not modelled; DSR uses the S2 series (as L.11).",
    "D-D6-7 D6.5. The PYS replica follows cusumActMgr.R on the daily difference x_t instead of monthly log excess returns, with lambda 0.10 / 0.20 per day as written; harm good IR 0 and bad IR -2 put its reference at -1; the note's design uses lambda 0.94 (2.5's EWMA) and PYS's initial sigma; sigma is floored at 1e-12 (a zero day gives IR 0). ARL0 is the renewal estimate (days / alarms) with the restart rule; harm is present from day 1. The PREREG's mean block of 10 days is used (not Politis-White).",
    "D-D6-8 D6.6. 'V7ns excess returns' = V7ns over hold, built as (exposure in force - 1) x BTC return for days and hours, with the exposure in force on day t = the frozen engine's exposure[t] (the day's rebalance trades at its first 5-minute bar), on the day and on each of its 24 hours; corr(exposure[t] x R_t, the engine's V7ns return) = " + (f"{al['e_force']:.4f}" if al else '0.9925') + ", the alignment of D5's A/A (corrected wording: the main run used exposure[t-1], corr " + (f"{al['e_prev']:.4f}" if al else '0.966') + ", and cited D5's 0.9925, which belongs to exposure[t]: D-D6-13). sigma-hat standardization = the forecast SD of the excess, |e - 1| x HAR sigma-hat (hourly / sqrt 24); design ARL0 = i.i.d. N(0, 1) for ADWIN and PH (the defaults' unit scale; own-scale Gaussian printed beside), i.i.d. Bernoulli at the stream's error rate for DDM; DDM's binary stream is 'a large loss' (raw below -SD, standardized below -1), since the excess series has no natural binary error stream. ADWIN and PH are lib_stats' forms (lib's ADWIN checks every split of an exact window capped at 5,000 points; river's ADWIN compresses the window into exponential buckets and adjusts m by the minimum window, which this machine cannot read: the ADWIN numbers describe lib's form). DDM follows river's source (checks from n > 30); lib_stats.DDM checks from n >= 30, a one-step difference: a corrected copy is in b_D6.py (lib.py is not edited) and both counts are printed in the validation line.",
    "D-D6-9 D6.3 draws its null years with lib.synthetic's construction vectorized (b_D6.synth_fast: the same standardization, stationary bootstrap and common-factor mixing; a different random stream), because 90,000 calls of lib.synthetic with 300 series each would take about an hour; a check on 200 draws matched lib.synthetic's SD, cross-correlation and kurtosis. The verifier's re-derivation with lib.synthetic itself (V7 | rho 0.3, K = 145) gave 2.57 and 2.68 on 4,000 and 1,500 years against 2.59 here; D6.4 calls lib.synthetic itself.",
    "D-D6-10 Aborted first attempt. The first registered start stopped while building the D6.6 inputs (pandas 3 keeps this index at a non-nanosecond resolution, so the epoch-day arithmetic in d66_streams failed) after registering its 17 trials and running the synthetic validation, before any world ran; no result was computed or printed. The day and hour arithmetic was fixed, the 17 orphaned keys were closed as archived (they stay counted, 2.9) and the batch was started again under new keys (the code hash changed).",
    "D-D6-11 Bug found after the first run, D6.1 rerun (2.14). Arm (b)'s null (the full-sample intercept removed on every day) turns a window of structural-zero days into a small constant; the OLS residuals of such a window are floating-point dust and the fixed-b intercept t ran to about 1e15 (first run: placebo false pass of (b) 0.081 and an equal-fp constant of 2e15). Fix: a window whose long-run variance is below 1e-12 x its mean square has t = 0 (b_D6.REL_V, in both t functions; it cannot bind on raw and (a), whose zero days stay exactly 0). All D6.1 arms were rerun on the same inputs and seeds as counted variant trials. The fix was found by its impossible value (an equal-fp constant of 2e15), not chosen for an outcome. That rerun is itself superseded by D-D6-13; both earlier runs are printed for the record.",
    "D-D6-12 Code edited after the main run (provenance; extended in the fix round). SHA-256 (first 12 hex) of b_D6.py / b_D6_report.py: main run (its 17 keys) " + f"{h(log.get('code_sha256'), 'b_D6.py')} / {h(log.get('code_sha256'), 'b_D6_report.py')}" +
    "; D-D6-11 rerun (its 3 keys) " + f"{h((log.get('rerun61') or {}).get('code_sha256'), 'b_D6.py')} / {h((log.get('rerun61') or {}).get('code_sha256'), 'b_D6_report.py')}" +
    "; after that rerun b_D6_report.py was edited once more without its hash being recorded (baee0b2e1666; it wrote no trial line and ran no world) and that version rendered the RESULTS_D6.md of 19:59, which this file replaces; "
    "fix round (verification): the D-D6-13 rerun's 11 keys hash " + f"{h(r13.get('code_sha256'), 'b_D6.py')} / {h(r13.get('code_sha256'), 'b_D6_report.py')}" +
    "; every rendering of this file now appends its hashes to D6.json log.renders (" + '; '.join(f"{x.get('t')}: {h(x.get('code_sha256'), 'b_D6.py')} / {h(x.get('code_sha256'), 'b_D6_report.py')}" for x in ren) + "; the last is this file). "
    "Edits after the main run: b_D6.py gained the D-D6-11 guard (used only by D6.1's t functions), the rerun paths, the exposure fix (D-D6-13: published, placebo_pairs, d66_streams, d61_inputs, d66_tasks) and the fix-round paragraph of its docstring (the pre-run text is unchanged); b_D6_report.py gained the rerun sections, the corrected D6.1 decision code (D-D6-14 to D-D6-16), the reading notes and the verification log. D6.2-D6.5 never call the changed code paths, so their results stand as run.",
    "D-D6-13 Exposure alignment bug (found by the verification), D6.1 and D6.6 rerun (2.14). published() set the exposure in force on day t to exposure[t-1]; in the frozen engine exposure[t] is already in force on day t (the day's rebalance trades at its first 5-minute bar and exposure[t] is written at its last bar). Check on the inputs: corr(exposure x R, engine V7ns return) " +
    (f"{al['e_force']:.4f} with exposure[t] and {al['e_prev']:.4f} with exposure[t-1]" if al else '0.9925 with exposure[t] and 0.966 with exposure[t-1]') + " (D6.json log.rerun13.d61_meta.alignment; D5's A/A used exposure[t]). The bug mis-specified D6.1's placebo pairs (every arm's placebo world) and D6.6's daily and hourly V7ns excess streams; D6.1's pair worlds and D6.2-D6.5 do not use the exposure. "
    "Fix: exposure[t] (b_D6.EXPO_LAG = 0). Every D6.1 arm (3) and every D6.6 arm (8) was rerun on the same seeds as 11 counted variant trials" + (f" at {r13.get('t')}" if r13 else '') + "; the D6.1 pair worlds reproduce the D-D6-11 rerun exactly (" + (', '.join(f"{w} {'yes' if v else 'no'}" for w, v in same.items()) or 'n/a') + "). "
    "The fix follows the engine's definition and D5's alignment; it was not chosen for an outcome. The superseded numbers are printed beside the new ones.",
    "D-D6-14 One convention for '<= 5%' across D6 (verification). The PREREG writes 'false pass <= 5%' (D6.1), 'FWER <= 5%' (D6.2, D6.4) and 'FDR <= 10%' (D6.4), and volatility_regimes-H9 writes '<= the nominal 5%'. The one convention: the Monte Carlo point estimate against the nominal value. D6.2 and D6.4 used it as fixed before the run; D6.1's pre-run text used D5's band 0.0543 (the upper Monte Carlo band of 5% at 10,000 runs); D6.1 now uses 0.05 and prints the band beside it" + ("; every D6.1 decision is the same under both. " if same_band else "; **a D6.1 decision differs between the two** (both are printed; the one convention decides). ") +
    "A band at D6.2's own 200 seeds would be 0.080, which would put StepM's 0.070 inside and keep StepM primary (power ratio 1.36 >= 1.2); that reading is not used, because D6.2's rule was fixed on the point estimate before the run (and the verifier's independent run gave StepM 0.085, 17 of 200, above even 0.080). The switch to Holm stands.",
    "D-D6-15 Interpretation of D6.1's days condition: '>= 10% fewer median days at equal false pass in every one of the 6 primary cells (3 published pairs x 2 edge types at IR 2)'. The PREREG and methodology-H4 do not say 'in every world'; this reading was written in b_D6.py's docstring before the run, and it decides (a) (v7z and v7q ratios 0.75-0.79, V7 1.00). "
    "Beside it, for information only, the pooled reading (median days on all paths of the 6 cells pooled) and the median of the 6 cell ratios are printed; the verdict as pre-specified stands.",
    "D-D6-16 D6.1 (c) relabelled (verification). (c) is (a)'s statistic on the placebo pairs, so it is judged by both parts of D6.1's rule: placebo false pass <= 5% and (a)'s days condition; the report code of the main run and of the D-D6-11 rerun applied the false-pass part only and recorded (c) 'passed'. " + c_txt + "summarize_61 now applies both parts; the two earlier (c) keys got a correcting 'failed' line in out/trials.jsonl; the D-D6-13 (c) trial carries the corrected rule. No later batch may read (c) as a reason to report the sigma-standardized test next to the raw test in the vault.",
    "D-D6-17 Trial fields (2.9). sr = 'its t or Sharpe': a deterministic arm of D6 has neither, so sr is left empty on every D6 row (as D5 did) and each row's note carries its decision statistic. n = paths (D6.1: 10,000 per world), seeds or worlds (D6.2: 200; D6.4: 100), null years (D6.3: 10,000), bootstrap observations (D6.5: 2,000 x 7,300; D6.6: daily + hourly bootstrap observations, 32,120,000). The main run's D6.6 rows had no n; they got an 'archived' line with n when the D-D6-13 rerun superseded them.",
    ]

def verification_log(log, S):
    s61 = S['D61']; d1 = s61['decision']; dc = d1['c']
    f1 = S.get('D61_first_run', {}); fr = S.get('D61_rerun61', {})
    r13 = log.get('rerun13') or {}; al = (r13.get('d61_meta') or {}).get('alignment') or {}
    plw = s61['worlds'].get('placebo', {}); plo = fr.get('worlds', {}).get('placebo', {})
    s66, f66 = S['D66'], S.get('D66_first_run')
    def ph(Sx, fq, k): return _ratio_txt(Sx['streams'][fq]['rows'][k]) if Sx and fq in Sx['streams'] else 'n/a'
    rend = (log.get('renders') or [{}])[-1]
    a_cells = '; '.join(f"{c['world']} {c['edge']} {fmt(c['ratio'], 2)}" for c in d1['a']['cells'])
    pa, pb = d1['a']['pooled_info'], d1['b']['pooled_info']
    return [
    f"1 (serious) D6.1 (c) verdict did not follow the rule. **Fixed.** (c) is now judged by both parts of D6.1's rule (D-D6-16): placebo false pass of (a)'s statistic {fmt(dc['placebo_fp'], 4)} (<= 0.05: {fmt(dc['fp_ok'])}) and (a)'s days condition ({'met' if dc['days_ok_from_a'] else 'not met'}; (a)'s cell ratios {a_cells}) -> **{'met' if dc['passed'] else 'not met'}**; "
    f"also not met in the main run and the D-D6-11 rerun (corrected decisions printed in the D6.1 section). The verdict table, the summary and the trial records are corrected (a 'failed' line on the two earlier (c) keys; the D-D6-13 (c) trial is '{'passed' if dc['passed'] else 'failed'}'), with the sentence that no later batch may cite (c) as a reason to report the sigma-standardized test beside the raw one. "
    f"On the fragility of the false-pass part: the verifier's draws in the mis-aligned world (0.045-0.060) are superseded; in the corrected world it is {fmt(dc['placebo_fp'], 4)} (SE {fmt(plw.get('a', {}).get('fp_se'), 4)}), read against 0.05 (D-D6-14).",
    f"2 (serious) Off-by-one exposure alignment. **Confirmed and fixed** (D-D6-13): corr(exposure x R, engine V7ns return) {al.get('e_force', float('nan')):.4f} at lag 0 vs {al.get('e_prev', float('nan')):.4f} at lag 1 on this machine. Every D6.1 arm and every D6.6 arm rerun on the same seeds as 11 counted variant trials. "
    f"D6.1 placebo false pass (raw / a / b): mis-aligned {fmt(plo.get('raw', {}).get('fp_designed'), 4)} / {fmt(plo.get('a', {}).get('fp_designed'), 4)} / {fmt(plo.get('b', {}).get('fp_designed'), 4)} -> corrected {fmt(plw.get('raw', {}).get('fp_designed'), 4)} / {fmt(plw.get('a', {}).get('fp_designed'), 4)} / {fmt(plw.get('b', {}).get('fp_designed'), 4)}; pair worlds unchanged (identical). "
    f"D6.6 PH std ratio daily {ph(f66, 'daily', 'PH|std')} -> {ph(s66, 'daily', 'PH|std')}, hourly {ph(f66, 'hourly', 'PH|std')} -> {ph(s66, 'hourly', 'PH|std')}; ADWIN std daily {ph(f66, 'daily', 'ADWIN|std')} -> {ph(s66, 'daily', 'ADWIN|std')}, hourly {ph(f66, 'hourly', 'ADWIN|std')} -> {ph(s66, 'hourly', 'ADWIN|std')}; DDM std daily {ph(f66, 'daily', 'DDM|std')} -> {ph(s66, 'daily', 'DDM|std')}, hourly {ph(f66, 'hourly', 'DDM|std')} -> {ph(s66, 'hourly', 'DDM|std')}. "
    f"Verdicts: D6.1 (a) {'met' if d1['a']['passed'] else 'not met'}, (b) {'met' if d1['b']['passed'] else 'not met'}, (c) {'met' if dc['passed'] else 'not met'}; D6.6 {'met' if s66['decision']['met'] else 'not met'} (main run: {'met' if f66 and f66['decision']['met'] else 'not met'}). D-D6-8's wording is corrected.",
    f"3 (minor) 'every one of the 6 cells' reading not listed. **Fixed** (D-D6-15): listed as an interpretation fixed before the run; the pooled reading is printed for information: (a) {fmt(pa['arm_median_equal_fp'], 0)} vs raw {fmt(pa['raw_median'], 0)} days pooled (ratio {fmt(pa['ratio'], 2)}; 10% fewer: {fmt(pa['ok'])}), median cell ratio {fmt(pa['median_cell_ratio'], 2)}; "
    f"(b) {fmt(pb['arm_median_equal_fp'], 0)} vs {fmt(pb['raw_median'], 0)} (ratio {fmt(pb['ratio'], 2)}; {fmt(pb['ok'])}), median cell ratio {fmt(pb['median_cell_ratio'], 2)}. The verdicts as pre-specified stand.",
    "4 (minor) '<= 5%' read two ways. **Fixed** (D-D6-14): one convention for D6, the point estimate against the nominal value; D6.1 now uses 0.05 with the pre-run band 0.0543 printed beside (" + ('no D6.1 decision changes' if all(d1[a]['passed'] == d1[a].get('passed_band', d1[a]['passed']) for a in ('a', 'b', 'c')) else 'a D6.1 decision differs between the two; both are printed') + "); D6.2 unchanged (0.070 > 0.05; a band at 200 seeds, 0.080, would have kept StepM and is not used, as disclosed). The switch to Holm stands.",
    f"5 (minor) Provenance and trial fields. **Fixed**: D-D6-12 now lists every code hash, including the unrecorded b_D6_report.py baee0b2e1666 that rendered the superseded 19:59 file, and every rendering appends its hashes to D6.json log.renders (this file: b_D6.py {_h12(rend.get('code_sha256'), 'b_D6.py')}, b_D6_report.py {_h12(rend.get('code_sha256'), 'b_D6_report.py')}). "
    "n: the D-D6-13 D6.6 rows carry n (32,120,000 bootstrap observations); the main run's D6.6 rows got an 'archived' line with n. sr: **not filled, with reason** (D-D6-17): a deterministic D6 arm has no t or Sharpe, as in D5; the decision statistic is in each row's note.",
    "6 (minor) D6.3 test counts. **No change needed**: K = 145 (literal, counts the three uncounted openings twice, the conservative choice) stays primary with K = 78 and K = 300 printed beside it; D-D6-5 now also says that V0.03's 324-cell grid is not counted. The verifier's re-derivation with lib.synthetic itself (2.57 and 2.68 against 2.59 for V7 | rho 0.3; 2.29 against 2.34 for v7z | 0.3) is within the Monte Carlo spread of the different random streams (D-D6-9).",
    ]


def rerun61():
    """D-D6-11: the counted rerun of every D6.1 arm after the degenerate-window fix (2.14); the other entries are not run again. The first
    run's D6.1 numbers are kept in D6.json (D61_first_run) and summarized in RESULTS_D6.md."""
    import multiprocessing as mp
    lib.check_prereg(); lib.check_snapshot()
    REG = lib.register(); window = (str(M.S_START.date()), str(M.S_END.date())); k61 = {}
    for a in M.ARMS['D6.1']:
        cfg = dict(entry='D6.1', hyp=M.ENTRY['D6.1'], arm=a, runs=M.R_RUNS, seed=M.SEEDS['D6.1'], rerun='D-D6-11',
                   worlds='published v7z/v7q/V7 - V7ns (85 USD, cex0) bootstrap; placebo pairs; see b_D6.py docstring')
        k61[a] = REG.register('deterministic', f"D6.1 {M.ENTRY['D6.1']} [{a}]: batch D6 rerun after the D-D6-11 fix", cfg, window, M.code_files(),
                              kind='variant', note='rerun of every D6.1 arm after the D-D6-11 degenerate-window fix (counted, 2.9 and 2.14)')
    print('registered the D6.1 rerun', flush=True)
    tasks, meta = M.d61_inputs(k61[M.ARMS['D6.1'][0]]); res = {}; t0 = time.time()
    with mp.get_context('fork').Pool(2) as pool:
        for kind, r, dt in pool.imap_unordered(M.run_task, tasks): res[r[0]] = r[1]; print(f'  done D6.1 {r[0]} {dt:.0f}s', flush=True)
    bnd, _ = M.d5_bounds(); s61 = summarize_61(res, bnd)
    D = json.load(open(os.path.join(M.OUTD, 'D6.json'))); log = _unj(D['log']); S = _unj(D['summary'])
    S['D61_first_run'] = S['D61']; S['D61'] = s61
    log['rerun61'] = dict(keys={a: k for a, k in k61.items()}, t=time.strftime('%Y-%m-%d %H:%M:%S'), elapsed_s=time.time() - t0, d61_meta=meta,
                          code_sha256={os.path.basename(p): lib.sha256_file(p) for p in M.code_files()})
    d1 = s61['decision']
    def up(a, ok, note):
        k = k61[a]; REG.update(k, 'ran', n=M.R_RUNS); REG.update(k, 'passed' if ok else 'failed', n=M.R_RUNS, note=note)
    up('a vol-scaled', d1['a']['passed'], 'rerun (D-D6-11): decision rule of D6.1')
    up('b beta-adjusted', d1['b']['passed'], 'rerun (D-D6-11): decision rule of D6.1')
    up('c sigma-standardized placebo', d1['c']['passed'], f"rerun (D-D6-11): placebo false pass {d1['c']['placebo_fp']}")
    json.dump(_j(dict(log=log, summary=S)), open(os.path.join(M.OUTD, 'D6.json'), 'w'), indent=1)
    keys = {tuple(k.split('|', 1)): v for k, v in log['keys'].items()}
    for a, v in k61.items(): keys[('D6.1 rerun', a)] = v
    write_md(log, S, keys, REG)
    print('RESULTS_D6.md rewritten with the D6.1 rerun', flush=True)


# ------------------------------------------------------------------------------------------------------------------- fix round (verification)
RAW13 = os.path.join(lib.SCRATCH, 'd6_raw13.pkl')

def rerun13():
    """D-D6-13: the counted rerun of every D6.1 and D6.6 arm after the exposure-alignment fix (2.14): D6.1's placebo world and D6.6's
    streams used exposure[t-1] in the main run and the D-D6-11 rerun. D6.2-D6.5 do not use the exposure and are not run again."""
    import multiprocessing as mp, pickle
    lib.check_prereg(); lib.check_snapshot()
    REG = lib.register(); window = (str(M.S_START.date()), str(M.S_END.date())); kk = {}
    code_h = {os.path.basename(p): lib.sha256_file(p) for p in M.code_files()}
    for e in ('D6.1', 'D6.6'):
        for a in M.ARMS[e]:
            cfg = dict(entry=e, hyp=M.ENTRY[e], arm=a, runs=(M.R_RUNS if e == 'D6.1' else '2000 x 7300 daily, 200 x 87600 hourly'), seed=M.SEEDS[e],
                       rerun='D-D6-13', expo_lag=M.EXPO_LAG, worlds='published v7z/v7q/V7 - V7ns (85 USD, cex0) bootstrap; placebo pairs; V7ns excess streams; see b_D6.py docstring')
            kk[(e, a)] = REG.register('deterministic', f"{e} {M.ENTRY[e]} [{a}]: batch D6 rerun after the D-D6-13 fix (exposure alignment)", cfg, window, M.code_files(),
                                      kind='variant', note='rerun of every D6.1 and D6.6 arm after the D-D6-13 exposure-alignment fix (counted, 2.9 and 2.14)')
    print('registered the D-D6-13 rerun:', len(kk), 'variant trials', flush=True)
    t0 = time.time()
    tasks61, meta61 = M.d61_inputs(kk[('D6.1', M.ARMS['D6.1'][0])])
    pub = M.published(kk[('D6.6', M.ARMS['D6.6'][0])])
    tasks66, meta66 = M.d66_tasks(pub, kk[('D6.6', M.ARMS['D6.6'][0])])
    print('alignment check', meta61['alignment'], flush=True)
    tasks = sorted(tasks66, key=lambda t: -t['paths'] * t['T'] * (3 if t['kind'] == 'boot' else 1))[:2] + tasks61 + sorted(tasks66, key=lambda t: -t['paths'] * t['T'] * (3 if t['kind'] == 'boot' else 1))[2:]
    res61, res66 = {}, {}
    with mp.get_context('fork').Pool(2) as pool:
        for kind, r, dt in pool.imap_unordered(M.run_task, tasks):
            (res61 if kind == 'D6.1' else res66)[r[0]] = r[1]; print(f'  done {kind} {r[0]} {dt:.0f}s', flush=True)
    raw = dict(keys={f'{e}|{a}': k for (e, a), k in kk.items()}, meta61=meta61, meta66=meta66, res61=res61, res66=res66,
               t=time.strftime('%Y-%m-%d %H:%M:%S'), elapsed_s=time.time() - t0, code_sha256=code_h)
    pickle.dump(raw, open(RAW13, 'wb'), protocol=5)                 # scratch copy so that a reporting error never forces a rerun
    report13()

def report13():
    """summaries, register updates, correcting status lines and D6.json for the D-D6-13 rerun (from the scratch pickle of the run)"""
    import pickle
    lib.check_prereg(); lib.check_snapshot()
    raw = pickle.load(open(RAW13, 'rb')); REG = lib.register()
    kk = {tuple(k.split('|', 1)): v for k, v in raw['keys'].items()}
    res61 = {w: raw['res61'][w] for w in ('v7z', 'v7q', 'V7', 'placebo') if w in raw['res61']}
    bnd, _ = M.d5_bounds(); s61 = summarize_61(res61, bnd); s66 = summarize_66(raw['res66'], raw['meta66'])
    D = json.load(open(os.path.join(M.OUTD, 'D6.json'))); log = _unj(D['log']); S = _unj(D['summary'])
    if 'rerun13' not in log:
        S['D61_rerun61'] = S['D61']; S['D66_first_run'] = S['D66']; log['d66_meta_first_run'] = log.get('d66_meta')
    S['D61'] = s61; S['D66'] = s66; log['d66_meta'] = raw['meta66']
    for k in ('D61_first_run', 'D61_rerun61'): S[k]['decision']['c_corrected'] = redecide_c(S[k])
    # pair worlds do not use the exposure: the same seeds must give the same numbers as the D-D6-11 rerun
    same = {}
    for w in ('v7z', 'v7q', 'V7'):
        a_, b_ = S['D61_rerun61']['worlds'][w], s61['worlds'][w]
        same[w] = bool(all(abs(a_[arm]['fp_designed'] - b_[arm]['fp_designed']) < 1e-12 and abs(a_[arm]['c_equal_fp'] - b_[arm]['c_equal_fp']) < 1e-9 and
                           all(a_[arm]['cells'][c]['median_days_equal_fp'] == b_[arm]['cells'][c]['median_days_equal_fp'] for c in b_[arm]['cells']) for arm in ('raw', 'a', 'b')))
    n66 = int(sum(Sx['n_obs'] for Sx in s66['streams'].values()))
    log['rerun13'] = dict(keys=raw['keys'], t=raw['t'], elapsed_s=raw['elapsed_s'], d61_meta=raw['meta61'], d66_meta=raw['meta66'],
                          code_sha256=raw['code_sha256'], pair_worlds_identical_to_rerun61=same, n_obs_d66=n66)
    # register (2.9): ran, then passed / failed, with n
    def up(k, ok, note, n):
        REG.update(k, 'ran', n=n); REG.update(k, 'passed' if ok else 'failed', n=n, note=note)
    d1 = s61['decision']
    up(kk[('D6.1', 'a vol-scaled')], d1['a']['passed'], 'rerun (D-D6-13): decision rule of D6.1', M.R_RUNS)
    up(kk[('D6.1', 'b beta-adjusted')], d1['b']['passed'], 'rerun (D-D6-13): decision rule of D6.1', M.R_RUNS)
    up(kk[('D6.1', 'c sigma-standardized placebo')], d1['c']['passed'],
       f"rerun (D-D6-13): placebo false pass of (a) {d1['c']['placebo_fp']:.4f} (<= 0.05: {d1['c']['fp_ok']}); days component = (a)'s: {d1['c']['days_ok_from_a']} (D-D6-16)", M.R_RUNS)
    for det, nm in (('ADWIN', 'ADWIN'), ('PH', 'PH'), ('DDM', 'DDM'), ('PH0', 'PH no-forgetting')):
        for arm in ('raw', 'std'):
            rows = [s66['streams'][fq]['rows'][f'{det}|{arm}'] for fq in s66['streams']]
            ok = all(r['in_band'] for r in rows) if arm == 'std' else all(r['outside_band'] for r in rows)
            up(kk[('D6.6', f'{nm} {arm}')], ok, 'rerun (D-D6-13); ' + ('std: ratio in [0.7, 1.5]' if arm == 'std' else 'raw: ratio outside [0.7, 1.5]') + ' (daily, hourly): ' +
               ', '.join(fmt(r['ratio'], 2) if r['ratio'] is not None else (r['note'] or 'n/a') for r in rows), n66)
    # correcting status lines (verification): (c) of the main run and of the D-D6-11 rerun; n of the main run's D6.6 rows
    for k, nm in ((log['keys']['D6.1|c sigma-standardized placebo'], 'main run'), (log['rerun61']['keys']['c sigma-standardized placebo'], 'D-D6-11 rerun')):
        dc = S['D61_first_run' if nm == 'main run' else 'D61_rerun61']['decision']['c_corrected']
        REG.update(k, 'failed', n=M.R_RUNS, note=f"correction (verification, D-D6-16): (c) needs (a)'s days condition, not met in the {nm}; its placebo false pass {dc['placebo_fp']:.4f} was also in the mis-aligned placebo world (D-D6-13); the earlier 'passed' line is void")
    n66_first = int(sum(Sx['n_obs'] for Sx in S['D66_first_run']['streams'].values()))
    for a in M.ARMS['D6.6']:
        REG.update(log['keys'][f'D6.6|{a}'], 'archived', n=n66_first, note=f"superseded by the counted D-D6-13 rerun (exposure alignment); n = {n66_first} bootstrap observations (daily + hourly), filled in by the verification fix round")
    json.dump(_j(dict(log=log, summary=S)), open(os.path.join(M.OUTD, 'D6.json'), 'w'), indent=1)
    os.remove(RAW13)
    render()

def render():
    """rewrite RESULTS_D6.md from the stored D6.json; records the hashes of the code that rendered it (D-D6-12)"""
    D = json.load(open(os.path.join(M.OUTD, 'D6.json'))); log = _unj(D['log']); S = _unj(D['summary'])
    log.setdefault('renders', []).append(dict(t=time.strftime('%Y-%m-%d %H:%M:%S'), code_sha256={os.path.basename(p): lib.sha256_file(p) for p in M.code_files()[:2]}))
    json.dump(_j(dict(log=log, summary=S)), open(os.path.join(M.OUTD, 'D6.json'), 'w'), indent=1)
    keys = {tuple(k.split('|', 1)): v for k, v in log['keys'].items()}
    for a, v in log.get('rerun61', {}).get('keys', {}).items(): keys[('D6.1 rerun (D-D6-11)', a)] = v
    for ea, v in log.get('rerun13', {}).get('keys', {}).items():
        e, a = ea.split('|', 1); keys[(f'{e} rerun (D-D6-13)', a)] = v
    write_md(log, S, keys, lib.register())
    print('RESULTS_D6.md rendered', flush=True)
