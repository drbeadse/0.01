"""research_V0.11 batch D5: summaries, the pre-specified decision rules of D5.1-D5.6, the 2.10 operating characteristics, the choices
D5b will read (out/D5/D5_choices.json), the register updates and RESULTS_D5.md. Called once by b_D5.py after all worlds have run.

Decision rules as fixed before the run (PREREG section 19 wording; the operational readings are listed in RESULTS_D5.md, Deviations):
  * "<= 5%" for a false-pass or false-kill rate means at or below the Monte Carlo band of 5%: 0.05 + 1.96 sqrt(0.05 x 0.95 / 10,000) = 0.0543.
  * Decision worlds: D5.1, D5.2, D5.4 the three published-series bootstraps (v7z, v7q, V7 minus V7ns; section 19 preamble; the H1/H2/H14V
    notes: "every real-series null"); D5.3 GARCH and the three bootstraps (D5.3 names them); D5.5 iid normal, t(3) and the three
    bootstraps (D5.5 names them); D5.6 iid, t(3), GARCH and the three bootstraps (D5.6 names them). Other worlds are reported.
  * D5.5 per-look spending band: the cumulative number of null crossings by look k must lie inside the exact binomial band of
    alpha*(t_k) at simultaneous level 95% (Bonferroni over the 26 looks); overall <= 0.0543. Order of candidates: LD-OBF with t-based
    boundaries from day 28 (tLD), then with the first look at day 56 (tLD56); the first valid in every D5.5 world is the 2.10 method
    (both are LD-OBF spending in information time, so 2.10 holds as written); if neither is valid and the simulation-calibrated z
    boundaries (zCal) are, an amendment is needed before the first family's vault record is hashed (2.10).
  * D5.1: the GST of 2.10 (fixed-b, D5.5's method, futility) has false pass within 730 days <= 0.0543 and power within 730 days >= the
    size-adjusted mSPRT's (threshold set so that its false pass equals the GST's in the same null world) at IR 1, 2 and 3, within two
    paired Monte Carlo SE, in every decision world.
  * D5.2: iid variance is invalid if, for some test type, its false pass exceeds 0.0543 in at least one published-series world while
    Newey-West (lag 10) or weekly sums stay <= 0.0543 in all three for that test type.
  * D5.3: the betting e-process is valid (false kill within 730 days <= 0.0543 in every D5.3 world) and at least as fast (its median day
    to kill, censored at 731, <= the plug-in mSPRT's at IR -1, -2 and -3 in every D5.3 world).
  * D5.4: fixed-b (Bartlett, b = 0.1, KV critical value) has false pass <= 0.0543 in the fixed tests at 365 and 730 days and in the GST
    within 365 and 730 days, and fixed-test power >= 0.9 x Newey-West's at IR 1 and 2 at both horizons, in every decision world.
  * D5.6: r* is adopted if the mean over (world x direction) cells of [sum over IR 1-3 of power(r*) / same for r = 0.1] - 1 is >= 0.10 at
    both horizons for the anytime mSPRT (e >= 20), with r*'s false pass <= 0.0543 in every null cell.
"""
import os, sys, json, time
import numpy as np, pandas as pd
from scipy import stats as sst
import lib
import b_D5 as D

BANDU = 0.05 + 1.96 * np.sqrt(.05 * .95 / D.R_RUNS)
BOOT = ('bs_v7z', 'bs_v7q', 'bs_V7')
SYN = ('iid', 't3', 'garch', 'ar02')
SINGLE = SYN + BOOT
JOINT = ('J_v7z', 'J_v7q', 'J_V7', 'J_syn_0.3', 'J_syn_0.6', 'J_syn_0.9')
f3 = lambda v: '-' if v is None or (isinstance(v, float) and not np.isfinite(v)) else f'{v:.3f}'
f4 = lambda v: '-' if v is None or (isinstance(v, float) and not np.isfinite(v)) else f'{v:.4f}'

def gpass(arr, h_look=25, fut=True, K=26):
    fc, fu = arr[0].astype(int), arr[1].astype(int)
    ok = (fc < K) & (fc <= h_look)
    if fut: ok &= fc < fu
    return ok, fc

def within(days, h): return np.asarray(days) <= h

def classify(pr, fu, hl, kd):
    """the first event in time of a family's 730-day box: promotion at look pr (if eligible), return-harm-bound stop at look hl,
    futility stop at look fu, e-process kill on day kd (looks 0..25, 26 = none; kd 731 = none). Ties: a stop on the day of an eligible
    promotion wins (safety actions first); kill before harm before futility."""
    big = 10 ** 6
    tp = np.where(pr < 26, D.LOOKS26[np.minimum(pr, 25)], big); th = np.where(hl < 26, D.LOOKS26[np.minimum(hl, 25)], big)
    tf = np.where(fu < 26, D.LOOKS26[np.minimum(fu, 25)], big); tk = np.where(kd <= 730, kd, big)
    stop = np.minimum(np.minimum(th, tf), tk)
    promo = (tp < big) & (tp < stop)
    kill = ~promo & (tk < big) & (tk <= th) & (tk <= tf)
    harm = ~promo & ~kill & (th < big) & (th <= tf)
    futs = ~promo & ~kill & ~harm & (tf < big)
    return promo, harm, futs, kill, tp
def cmed(days): return float(np.median(np.minimum(np.asarray(days, float), 731.)))
def med_pass(days, ok): return float(np.median(np.asarray(days)[ok])) if ok.any() else None
def pse(a, b):
    d = a.astype(float) - b.astype(float); return float(d.std(ddof=1) / np.sqrt(len(d)))

def binom_band(p, R=None, K=26, level=.05):
    R = R or D.R_RUNS; q = level / (2 * K)
    if p <= 0: return 0, 0
    return int(sst.binom.ppf(q, R, p)), int(sst.binom.isf(q, R, p))

# =====================================================================================================================================
def summarize(out):
    global BANDU
    BANDU = 0.05 + 1.96 * np.sqrt(.05 * .95 / D.R_RUNS)               # the run count actually used
    res, P, log = out['results'], out['P'], out['log']
    S = {}
    spend = D.ld_spend(D.LOOKS26 / 728., D.ALPHA)
    # ------------------------------------------------------------------ D5.5 boundaries
    d55 = {}
    for w in SINGLE:
        r = res[w]; row = {}
        for cand in D.CANDS:
            g = r[f'gst|fbB1|L26|{cand}|0.05|0']; fc = g[0].astype(int)
            cnt = np.array([(fc <= k).sum() for k in range(26)])
            sp = np.r_[0., spend[1:]] if cand == 'tLD56' else spend
            bands = [binom_band(p) for p in sp]
            inside = [lo <= c <= hi for c, (lo, hi) in zip(cnt, bands)]
            out_looks = [int(k + 1) for k, ok in enumerate(inside) if not ok]
            g13 = r[f'gst|fbB1|L13|{cand}|0.05|0']
            row[cand] = dict(look1=float(cnt[0] / D.R_RUNS), look2=float(cnt[1] / D.R_RUNS), look3=float(cnt[2] / D.R_RUNS),
                             within365=float(cnt[12] / D.R_RUNS), overall=float(cnt[25] / D.R_RUNS),
                             overall_with_futility=float(gpass(g)[0].mean()), L13_overall=float((g13[0] < 13).mean()),
                             spend_inside_all=bool(all(inside)), looks_outside_band=out_looks,
                             cum_rate=(cnt / D.R_RUNS).round(5).tolist())
        for sk, cand in (('iid', 'zLD'), ('iid', 'tStud')):
            g = r[f'gst|{sk}|L26|{cand}|0.05|0']; fc = g[0].astype(int)
            row[f'{sk}-{cand}'] = dict(look1=float((fc <= 0).mean()), look2=float((fc <= 1).mean()), look3=float((fc <= 2).mean()),
                                       within365=float((fc <= 12).mean()), overall=float((fc <= 25).mean()))
        go = r['gstoff|0']; row['tLD-offset14'] = dict(overall=float((go[0] < 26).mean()), within365=float((go[0] <= 12).mean()))
        d55[w] = row
    dec_worlds55 = ('iid', 't3') + BOOT
    valid = {c: all(d55[w][c]['overall'] <= BANDU and d55[w][c]['spend_inside_all'] for w in dec_worlds55) for c in D.CANDS}
    valid_size_only = {c: all(d55[w][c]['overall'] <= BANDU for w in dec_worlds55) for c in D.CANDS}
    if valid['tLD']: sel, sel_note = 'tLD', 'LD-OBF spending with t-based (fixed-b) boundaries from day 28: valid in every D5.5 world; 2.10 holds as written'
    elif valid['tLD56']: sel, sel_note = 'tLD56', 'LD-OBF spending with t-based boundaries and the first look at day 56: the only valid LD form; 2.10 (LD-OBF spending) holds, the skipped day-28 look goes into each family spec'
    elif valid['zCal']: sel, sel_note = 'zCal', 'only the simulation-calibrated z boundaries are valid: an amendment is needed before the first family vault record is hashed (2.10)'
    else:
        sel = 'tLD'; sel_note = ('no candidate is valid in every D5.5 world; 2.10 stays as written (LD-OBF) and the size distortion is reported; '
                                 'the t-based form (tLD) is used for the operating characteristics below')
    S['D5.5'] = dict(worlds=d55, decision_worlds=dec_worlds55, valid=valid, valid_size_only=valid_size_only, selected=sel, note=sel_note,
                     passed=bool(valid['tLD'] or valid['tLD56']), band_upper=BANDU)
    # ------------------------------------------------------------------ D5.1 promotion test
    d51 = {}
    for w in SINGLE:
        r = res[w]; row = {}
        g0 = r[f'gst|fbB1|L26|{sel}|0.05|0']; g13_0 = r[f'gst|fbB1|L13|{sel}|0.05|0']
        fp = {h: float(gpass(g0, 12 if h == 365 else 25)[0].mean()) for h in (365, 730)}
        fp13 = float(gpass(g13_0, 12, K=13)[0].mean())
        row['null'] = dict(gst730_fp365=fp[365], gst730_fp730=fp[730], gst730_fp730_nofut=float(gpass(g0, 25, fut=False)[0].mean()), gst365_fp365=fp13,
                           msprt20_fp365=float(within(r['ms|iid|0.1000|20.0000|0'], 365).mean()), msprt20_fp730=float(within(r['ms|iid|0.1000|20.0000|0'], 730).mean()),
                           msprt4_fp365=float(within(r['ms|iid|0.1000|4.0000|0'], 365).mean()), msprt5_fp730=float(within(r['ms|iid|0.1000|5.0000|0'], 730).mean()),
                           gst_iid_fp730=float(gpass(r['gst|iid|L26|zLD|0.05|0'], 25)[0].mean()), gstoff_fp730=float(gpass(r['gstoff|0'], 25)[0].mean()),
                           zero_first28_share=float(r['zero28'].mean()))
        thr = {}
        for h in (365, 730):
            mx0 = r[f'mx|iid|0.1000|{h}|0']; target = fp[h] if h == 730 else fp13
            thr[h] = float(np.quantile(mx0, 1 - target)) if target > 0 else float(np.max(mx0[np.isfinite(mx0)]) + 1e-9)
        row['sizeadj_loge_thr'] = thr
        for IR in (1, 2, 3):
            g = r[f'gst|fbB1|L26|{sel}|0.05|{IR}']; g13 = r[f'gst|fbB1|L13|{sel}|0.05|{IR}']
            ok730, fc = gpass(g, 25); ok365, _ = gpass(g, 12); ok13, fc13 = gpass(g13, 12, K=13)
            ms = r[f'ms|iid|0.1000|20.0000|{IR}']
            sa = {h: r[f'mx|iid|0.1000|{h}|{IR}'] >= thr[h] for h in (365, 730)}
            c4, c5 = r[f'ms|iid|0.1000|4.0000|{IR}'], r[f'ms|iid|0.1000|5.0000|{IR}']
            row[f'IR{IR}'] = dict(gst730_pw365=float(ok365.mean()), gst730_pw730=float(ok730.mean()), gst730_med_day=med_pass(D.LOOKS26[np.minimum(fc, 25)], ok730),
                                  gst730_pw730_nofut=float(gpass(g, 25, fut=False)[0].mean()),
                                  gst365_pw365=float(ok13.mean()), gst365_med_day=med_pass(D.LOOKS13[np.minimum(fc13, 12)], ok13),
                                  msprt20_pw365=float(within(ms, 365).mean()), msprt20_pw730=float(within(ms, 730).mean()), msprt20_med_day=med_pass(ms, within(ms, 730)),
                                  msprt4_pw365=float(within(c4, 365).mean()), msprt4_med_day=med_pass(c4, within(c4, 365)),
                                  msprt5_pw730=float(within(c5, 730).mean()), msprt5_med_day=med_pass(c5, within(c5, 730)),
                                  msprt_sizeadj_pw365=float(sa[365].mean()), msprt_sizeadj_pw730=float(sa[730].mean()),
                                  diff730=float(ok730.mean() - sa[730].mean()), diff730_se=pse(ok730, sa[730]),
                                  diff365=float(ok13.mean() - sa[365].mean()), diff365_se=pse(ok13, sa[365]),
                                  gst_iid_pw730=float(gpass(r[f'gst|iid|L26|zLD|0.05|{IR}'], 25)[0].mean()),
                                  gstoff_pw730=float(gpass(r[f'gstoff|{IR}'], 25)[0].mean()))
        d51[w] = row
    cond = {w: dict(size=d51[w]['null']['gst730_fp730'] <= BANDU,
                    power=all(d51[w][f'IR{k}']['diff730'] >= -2 * d51[w][f'IR{k}']['diff730_se'] for k in (1, 2, 3))) for w in BOOT}
    S['D5.1'] = dict(worlds=d51, boundary=sel, decision=cond, passed=bool(all(c['size'] and c['power'] for c in cond.values())))
    # ------------------------------------------------------------------ D5.2 variance validity
    d52 = {}
    for w in SINGLE:
        r = res[w]; row = {}
        for k in ('iid', 'nw10', 'weekly', 'aa', 'fbB1'):
            row[f'fix365|{k}'] = float(r[f'fix|{k}|365|0'].mean()); row[f'fix730|{k}'] = float(r[f'fix|{k}|730|0'].mean())
        for sk, c in (('iid', 'zLD'), ('iid', 'tStud'), ('nw10', 'zLD'), ('weekly', 'tStud'), ('aa', 'zLD'), ('fbB1', sel)):
            g = r[f'gst|{sk}|L26|{c}|0.05|0']
            nm = sk if (sk, c) != ('iid', 'tStud') else 'iid_tStud'
            row[f'gst365|{nm}'] = float(gpass(g, 12)[0].mean()); row[f'gst730|{nm}'] = float(gpass(g, 25)[0].mean())
            row[f'gst730nofut|{nm}'] = float(gpass(g, 25, fut=False)[0].mean())
        for k in ('iid', 'nw10', 'weekly', 'aa'):
            row[f'ms20_365|{k}'] = float(within(r[f'ms|{k}|0.1000|20.0000|0'], 365).mean()); row[f'ms20_730|{k}'] = float(within(r[f'ms|{k}|0.1000|20.0000|0'], 730).mean())
            row[f'mscal_365|{k}'] = float(within(r[f'ms|{k}|0.1000|4.0000|0'], 365).mean()); row[f'mscal_730|{k}'] = float(within(r[f'ms|{k}|0.1000|5.0000|0'], 730).mean())
        d52[w] = row
    types = ('fix365', 'fix730', 'gst365', 'gst730', 'ms20_365', 'ms20_730', 'mscal_365', 'mscal_730')
    dec = {}
    for tp in types:
        bad = [w for w in BOOT if d52[w][f'{tp}|iid'] > BANDU]
        nw_ok = all(d52[w][f'{tp}|nw10'] <= BANDU for w in BOOT); wk_ok = all(d52[w][f'{tp}|weekly'] <= BANDU for w in BOOT)
        dec[tp] = dict(iid_bad_in=bad, nw10_ok_all=nw_ok, weekly_ok_all=wk_ok, triggers=bool(bad and (nw_ok or wk_ok)))
    S['D5.2'] = dict(worlds=d52, decision=dec, kappa=out['aa'], passed=bool(any(v['triggers'] for v in dec.values())))
    # ------------------------------------------------------------------ D5.3 harm e-processes
    d53 = {}
    for w in SINGLE:
        r = res[w]; row = {}
        procs = ['bet', 'hm', 'wr'] + (['betor'] if w in SYN else [])
        levels = [0, -1, -2, -3] + (['p-1', 'p-5', 'p-20'] if w in BOOT else [])
        for L in levels:
            for p in procs:
                key = f'hm|0.1000|20|{L}' if p == 'hm' else f'{p}|{L}'
                dd = r[key]
                row[f'{p}|{L}'] = dict(k365=float(within(dd, 365).mean()), k730=float(within(dd, 730).mean()), cmed=cmed(dd),
                                       med_killed=med_pass(dd, within(dd, 730)), rmean=float(np.minimum(dd, 731).mean()))
        d53[w] = row
    dw53 = ('garch',) + BOOT
    valid_bet = all(d53[w]['bet|0']['k730'] <= BANDU for w in dw53)
    fast_bet = all(d53[w][f'bet|{L}']['cmed'] <= d53[w][f'hm|{L}']['cmed'] for w in dw53 for L in (-1, -2, -3))
    valid_wr = all(d53[w]['wr|0']['k730'] <= BANDU for w in dw53)
    harm_proc = 'bet' if (valid_bet and fast_bet) else 'wr'
    S['D5.3'] = dict(worlds=d53, decision_worlds=dw53, valid_bet=valid_bet, fast_bet=fast_bet, valid_wr=valid_wr, selected=harm_proc,
                     passed=bool(valid_bet and fast_bet))
    # ------------------------------------------------------------------ D5.4 fixed-b
    d54 = {}
    for w in SINGLE:
        r = res[w]; row = {}
        for k in ('fbB1', 'fbB2', 'fbQ1', 'fbQ2', 'nw10', 'weekly', 'iid'):
            for n in (365, 730):
                row[f'fix{n}|{k}|fp'] = float(r[f'fix|{k}|{n}|0'].mean())
                for IR in (1, 2): row[f'fix{n}|{k}|IR{IR}'] = float(r[f'fix|{k}|{n}|{IR}'].mean())
        for sk, c in (('fbB1', 'tLD'), ('fbB2', 'tLD'), ('fbQ1', 'tLD'), ('fbQ2', 'tLD'), ('nw10', 'zLD'), ('weekly', 'tStud')):
            g0 = r[f'gst|{sk}|L26|{c}|0.05|0']
            row[f'gst|{sk}|fp365'] = float(gpass(g0, 12)[0].mean()); row[f'gst|{sk}|fp730'] = float(gpass(g0, 25)[0].mean())
            for IR in (1, 2): row[f'gst|{sk}|IR{IR}'] = float(gpass(r[f'gst|{sk}|L26|{c}|0.05|{IR}'], 25)[0].mean())
        d54[w] = row
    cond54 = {}
    for w in BOOT:
        x = d54[w]
        size = all(x[f'fix{n}|fbB1|fp'] <= BANDU for n in (365, 730)) and x['gst|fbB1|fp365'] <= BANDU and x['gst|fbB1|fp730'] <= BANDU
        power = all(x[f'fix{n}|fbB1|IR{k}'] >= .9 * x[f'fix{n}|nw10|IR{k}'] for n in (365, 730) for k in (1, 2))
        cond54[w] = dict(size=size, power=power)
    S['D5.4'] = dict(worlds=d54, decision=cond54, fixed_cv=log['boundaries']['fixed_cv'], passed=bool(all(c['size'] and c['power'] for c in cond54.values())))
    # ------------------------------------------------------------------ D5.6 mixing scale
    rs = {h: P['rstar'][h] for h in (365, 730)}; thr = P['msprt_thr']
    d56 = {}; cells = {}
    for w in ('iid', 't3', 'garch') + BOOT:
        r = res[w]; row = {}
        for h in (365, 730):
            rr = rs[h]; cal_r01 = thr['0.1000'][3 if h == 365 else 4]; cal_rs = thr[f'{rr:.4f}'][1]
            for direc in ('promo', 'harm'):
                def days(rval, th, L):
                    if direc == 'promo': return r[f'ms|iid|{rval:.4f}|{th:.4f}|{L}']
                    return r[f'hm|{rval:.4f}|20|{L}'] if th == 20. else r[f'hm|{rval:.4f}|{th:.4f}|{L}']
                sgn = 1 if direc == 'promo' else -1
                e = {}
                for lab, rval, th in (('r01_e20', .1, 20.), ('rstar_e20', rr, 20.), ('r01_cal', .1, cal_r01), ('rstar_cal', rr, cal_rs)):
                    e[lab] = dict(fp=float(within(days(rval, th, 0), h).mean()), pw={IR: float(within(days(rval, th, sgn * IR), h).mean()) for IR in (1, 2, 3)})
                gain_any = sum(e['rstar_e20']['pw'].values()) / max(sum(e['r01_e20']['pw'].values()), 1e-12) - 1
                gain_cal = sum(e['rstar_cal']['pw'].values()) / max(sum(e['r01_cal']['pw'].values()), 1e-12) - 1
                row[f'{h}|{direc}'] = dict(e, gain_anytime=gain_any, gain_calibrated=gain_cal)
                cells.setdefault(h, []).append((w, direc, gain_any, e['rstar_e20']['fp'], e['r01_e20']['fp'], gain_cal))
        d56[w] = row
    G = {h: float(np.mean([c[2] for c in cells[h]])) for h in cells}
    Gc = {h: float(np.mean([c[5] for c in cells[h]])) for h in cells}
    v56 = {h: all(c[3] <= BANDU for c in cells[h]) for h in cells}
    S['D5.6'] = dict(worlds=d56, rstar=rs, mean_gain_anytime=G, mean_gain_calibrated=Gc, valid=v56, cal_thr=log['boundaries']['msprt_cal_thr'],
                     passed=bool(all(G[h] >= .10 and v56[h] for h in G)))
    # ------------------------------------------------------------------ 2.10 operating characteristics: risk rule and return rule
    hp = harm_proc
    oc_risk = {}
    for w in JOINT:
        r = res[w]; row = {}
        for cand in D.CANDS:
            for a in D.ALPHAS:
                for IR in (0, 1, 2, 3):
                    for dx in (0.0, -0.01):
                        arr = r[f'risk|{cand}|{a}|{IR}|{dx}'].astype(int); icr, pr, fu, hl = arr
                        kd = r[f'kill|{hp}|{IR}|{dx}'].astype(int)
                        promo, harm, futs, kill, prd = classify(pr, fu, hl, kd)
                        row[f'{cand}|{a}|{IR}|{dx}'] = dict(promote365=float((promo & (prd <= 365)).mean()), promote730=float(promo.mean()),
                                                           med_day=med_pass(prd, promo), harm_stop=float(harm.mean()), futility_stop=float(futs.mean()),
                                                           e_kill=float(kill.mean()), i_crossed=float((icr < 26).mean()),
                                                           i_crossed_not_promoted=float(((icr < 26) & ~promo).mean()))
        row['vol_after_196'] = float((r['volday'] > 196).mean())
        oc_risk[w] = row
    oc_ret = {}
    for w in SINGLE:
        r = res[w]; row = {}
        for cand in D.CANDS:
            for a in D.ALPHAS:
                for IR in (0, 1, 2, 3):
                    ok, fu = r[f'ret|{cand}|{a}|{IR}'].astype(int)
                    kd = r[f'{hp}|{IR}'].astype(int)
                    promo, _, futs, kill, okd = classify(ok, fu, np.full_like(ok, 26), kd)
                    row[f'{cand}|{a}|{IR}'] = dict(promote365=float((promo & (okd <= 365)).mean()), promote730=float(promo.mean()), med_day=med_pass(okd, promo),
                                                   futility_stop=float(futs.mean()), e_kill=float(kill.mean()))
        row['vol_after_196'] = float((r['volday'] > 196).mean())
        oc_ret[w] = row
    S['OC'] = dict(risk=oc_risk, ret=oc_ret, boundary=sel, harm_process=hp)
    mf = {}
    for name, acc in res.items():
        if not name.startswith('M_'): continue
        mf[name] = {k: dict(fwer_or_nullfam=(v['any_all'] / v['n'] if k.endswith('|0') else v['any_nullfam'] / v['n']), power_fam0=v['fam0'] / v['n'], n=v['n'])
                    for k, v in acc.items()}
    S['multi'] = mf
    # descriptive: in-sample history of the first top-decile RV day after a start (market data 2014-01-01..2025-12-08)
    rv = P['rv']; q = P['rv_q90']; hi = np.flatnonzero(rv > q); N = len(rv)
    starts = np.arange(0, N - 730)
    delay = []
    for s in starts:
        j = np.searchsorted(hi, s + 1)
        delay.append(hi[j] - s if j < len(hi) else 10 ** 6)
    delay = np.array(delay)
    S['floor_history'] = dict(q90=q, share_starts_no_episode_by_196=float((delay > 196).mean()), share_no_episode_by_730=float((delay > 730).mean()),
                              median_wait_days=float(np.median(np.minimum(delay, 10 ** 6))), starts=int(len(starts)),
                              share_by_year={str(y): float((delay[(pd.DatetimeIndex(out['pub_index'][starts]).year == y)] > 196).mean()) for y in range(2014, 2024)})
    return S

# =====================================================================================================================================
def prior_check():
    """plausibility check of r* (the typeset Johari eq. 12 could not be read here): on iid normal paths with the daily effect drawn from
    the prior half-normal |N(0, 0.1^2)|, the anytime mSPRT's (e >= 20) average power within M and E[min(T, M)] over an r grid"""
    rng = np.random.default_rng(D.SEED + 990); grid = (0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25); out = {}
    for M in (365, 730):
        th = np.abs(rng.normal(0, D.TAU_PRIOR, 10_000))[:, None]
        X = rng.standard_normal((10_000, M)) + th
        n_, m_, v_, _, _ = D.running(X); row = {}
        for r in grid:
            le = D.msprt_loge(n_, m_, v_, r); f = D.msprt_first(le, m_, n_, 20.)
            row[r] = dict(power=float((f <= M).mean()), mean_stop=float(np.minimum(f, M).mean()))
        out[M] = dict(grid=row, argmax_power=max(row, key=lambda k: row[k]['power']), argmin_stop=min(row, key=lambda k: row[k]['mean_stop']))
    return out

# =====================================================================================================================================
def report(out, outdir=None):
    outdir = outdir or D.OUTD; os.makedirs(outdir, exist_ok=True)
    S = summarize(out); S['prior_check'] = prior_check()
    log = out['log']; keys = out['keys']; REG = out['REG']
    choices = dict(
        written=time.strftime('%Y-%m-%d %H:%M:%S'), prereg_sha256=log['prereg_sha256'],
        boundary_method=S['D5.5']['selected'], boundary_note=S['D5.5']['note'], boundary_valid=S['D5.5']['valid'],
        variance='fixed-b HAC, Bartlett, b = 0.1 (2.8)' + ('' if S['D5.4']['passed'] else ' -- D5.4 did not confirm it; see RESULTS_D5.md'),
        harm_eprocess={'bet': 'betting e-process (B_t = 6 x running SD, aGRAPA bet, kill at e >= 20 from day 28)', 'wr': 'Wang-Ramdas scale-invariant t e-process (c = 100, kill at e >= 20 from day 28)'}[S['D5.3']['selected']],
        harm_eprocess_id=S['D5.3']['selected'], iid_variance_banned_in_research=S['D5.2']['passed'], rstar_adopted=S['D5.6']['passed'],
        rstar=S['D5.6']['rstar'], futility='conditional power under the current trend < 10% at any look from the 13th (of 26), final boundary',
        calendar_floor='look >= day 196 and >= 1 day with sigma_RV5 above the 2014-01-01..2025-12-08 90th percentile (%.5f) inside the window' % out['P']['rv_q90'],
        return_harm_bound='365 x (mean + 1.866 x fixed-b SE) < -0.01 at any look', alpha_split='alpha / m (Bonferroni), Maurer-Bretz equal recycling',
        boundaries_t_scale={f'{a}': out['P']['bounds'][('fbB1', 'L26', S['D5.5']['selected'])][a].tolist() for a in D.ALPHAS},
        looks_days=D.LOOKS26.tolist(), worlds='D5 joint worlds J_v7z, J_v7q, J_V7, J_syn_0.3/0.6/0.9 (seeds SeedSequence([20261221, id, chunk]))')
    md = render(S, out, choices) + run1_md(S) + deviations_md(S, out)  # render first: nothing is written or registered if it fails
    json.dump(choices, open(os.path.join(outdir, 'D5_choices.json'), 'w'), indent=1, default=_conv)
    json.dump(dict(summary=S, log=log), open(os.path.join(outdir, 'D5.json'), 'w'), indent=1, default=_conv)
    open(os.path.join(outdir, 'RESULTS_D5.md'), 'w').write(md)
    # register: ran, then passed / failed by each entry's decision rule (D5-OC has no decision rule)
    for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6'):
        REG.update(keys[e], 'ran', n=D.R_RUNS)
        REG.update(keys[e], 'passed' if S[e]['passed'] else 'failed', n=D.R_RUNS, note=json.dumps(dict(decision=S[e].get('decision', S[e].get('valid')), selected=S[e].get('selected')), default=_conv)[:900])
    REG.update(keys['D5-OC'], 'ran', n=D.R_RUNS, note='operating characteristics of the 2.10 promotion rules; no decision rule')
    md += records_md(out, REG)
    open(os.path.join(outdir, 'RESULTS_D5.md'), 'w').write(md)
    print('written', outdir, flush=True)
    return S

def records_md(out, REG):
    L = ['\n## Trial records (2.9)\n', 'out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault), every line of batch D5 (the aborted attempt, run 1 and the bug-fix rerun):\n',
         '| t | kind | family | name | status | key (first 16) | n | note |', '|---|---|---|---|---|---|---|---|']
    for r in REG.T.rows():
        if 'batch D5 (forward-test machinery A)' in r.get('name', ''):
            L.append(f"| {r['t']} | {r['kind']} | {r['family']} | {r['name'][:70]} | {r['status']} | {r['key'][:16]} | {r.get('n', '')} | {str(r.get('note') or '')[:160].replace('|', '/')} |")
    L.append('\nCounted in family `deterministic`: 21 trials, 7 per attempt (one per D5 entry D5.1-D5.6 and one for the 2.10 operating characteristics, D5-OC): the aborted attempt (archived, D-D5-16), run 1 (ran, then passed or failed; superseded, D-D5-17) and the bug-fix rerun (kind variant, note rerun). No vault_open (S3 is not read). D5b registers one trial per family when it runs (not now).\n')
    L.append('## Files\n')
    L.append('- research_V0.11/b_D5.py (worlds, statistics, boundaries, e-processes, registration; d5b_plan stub), research_V0.11/b_D5_report.py (summaries, decision rules, this file)')
    L.append('- out/D5/D5.json (every number above and per-look detail), out/D5/D5_choices.json (the methods D5b and the vault specs use), out/D5/RESULTS_D5.md')
    L.append('- cache/D5_snapshot/seqtest.py and seqtest.sha256 (read-only copy of app/seqtest.py; not committed, like cache/)')
    L.append(f"- code SHA-256 at run: {jd(out['log'].get('code_sha256', {}))}")
    return '\n'.join(L) + '\n'

def deviations_md(S, out):
    log = out['log']; inp = log['inputs']; pr = inp['pairs']
    L = ['\n## Deviations (2.14) and operational readings\n']
    A = L.append
    A('- **D-D5-1 seqtest snapshot.** app/seqtest.py is not among the modules batch L snapshotted (lib does not import it). D5 copied it once, read-only, to cache/D5_snapshot/seqtest.py (SHA-256 %s; app/seqtest.py at run time %s) and ported its formula in vectorized form; the port reproduces seqtest.judge on the validation paths (e to %.1e relative, identical pass decisions). app/ was not imported.'
      % (log['seqtest_snapshot_sha256'][:16], log['seqtest_app_sha256_at_run'][:16], log['validation']['msprt_vs_seqtest_judge']['max_rel_diff_e']))
    A('- **D-D5-2 Structural zero days: demeaning and planting in proportion to each day\'s magnitude.** The published difference series are exactly 0 on %.0f%%, %.0f%% and %.0f%% of days (v7z, v7q, V7 minus V7ns: identical positions), and about 47%% of 28-day windows of v7z - V7ns are all zero. Demeaning every day by the same amount (as lib.synthetic does) turns those days into a constant, and a constant drift on every day turns all-zero windows into constant windows, where every variance-based test divides by ~0 and passes or fails by arithmetic. D5 therefore demeans as x - mean(x) |x| / mean|x| (zero days stay 0, no day changes sign; up- and down-days are rescaled by 1 -+ |mean| / mean|x| = %.3f, %.3f, %.3f) and plants the drift as mu |x| / mean|x| (expected daily drift = the IR x SD / sqrt(365) of section 19; a family can differ from its twin only on days its positions differ, and by as much as they differ). Section 19 says "a constant drift": this is the deviation. Synthetic worlds (iid, t3, GARCH, AR) have no zero days and get the constant drift as written; the lib.synthetic() worlds (joint and multi-family) are planted in proportion too (their mean |x| measured on each chunk of 2,500 x 730 values). Run 1 used active-day shifts instead (D-D5-17). **Correction (fix round, F1):** this construction keeps zero days, dust days and every day\'s sign, but it does not keep the shape of the series: it rescales up-days and down-days by different factors and so changes the third moment (skewness of x raw -> sign-preserving: %s), which skews the null distribution of every one-sided t statistic (one tail conservative, the other liberal; section "Null-construction sensitivity"). It was chosen after run 1\'s results had been read (D-D5-17), so it is a post-hoc choice, and it departs from section 19\'s "demeaned" as well as from its "constant drift". The proportional plant is x (1 + c sign(x)) with c = mu / mean|x| (%s at IR 1 / 2 / 3): an effect that scales with each day\'s magnitude, not a constant drift; with c >= 1 no day stays negative.'
      % (100 * pr['v7z']['zero_share'], 100 * pr['v7q']['zero_share'], 100 * pr['V7']['zero_share'], pr['v7z']['demean_ratio'], pr['v7q']['demean_ratio'], pr['V7']['demean_ratio'], skew_str(inp), cx_str(inp)))
    A('- **D-D5-3 Identical days.** |r_a - r_b| < 1e-9 is set to exactly 0 in x and d: the engine value series carry float noise down to 1e-16 (and d down to 1e-21).')
    A('- **D-D5-4 Zero-variance looks.** A look or fixed test whose variance estimate is <= 1e-18 is uninformative (t = 0); lib.fixedb_t would divide by 1e-300. The mSPRT keeps seqtest\'s floor (v >= 1e-10).')
    A('- **D-D5-5 Vectorized statistics.** The variance estimators, fixed-b and Newey-West t, the mSPRT, the e-processes and the GST are re-implemented in b_D5.py for 10,000 x 730-day paths (the procedures are the object of study); before the run they were checked against lib\'s guarded fixedb_t (Bartlett b = 0.1) and newey_west (called with D5.4\'s registered key), lib_stats.lrv (the other kernels: lib.fixedb_t with them would write new simulated tables into batch L\'s cache/fixedb_cv.json) and seqtest.judge (max abs diff of t %.1e).' % log['validation']['vectorized_t_vs_lib_max_abs_diff'])
    A('- **D-D5-6 r* not checked against the typeset equation.** arxiv.org is not an allowed host, so Johari et al. eq. (12) could not be read here; r* uses the methodology note\'s reading, gamma*^2 = tau^2 Phi(-b) / (phi(b)/b - Phi(-b)), b = sqrt(2 log(1/alpha) / (M tau^2)), tau = 0.1 a day: r* = %.4f (M = 365), %.4f (M = 730), as the note\'s 0.165 and 0.13. A numerical plausibility check is printed in D5.6. D5.6\'s result is conditional on this reading; the check against the paper is open.' % (inp['rstar'][365]['r'], inp['rstar'][730]['r']))
    A('- **D-D5-7 Operational readings fixed before the run** (PREREG leaves them open): (a) looks: a family starting on a grid date looks at days 28, 56, ..., 728 (26 looks, information time n/728; final look day 728, the last grid date in the box); the 365-day design has 13 looks; a start 14 days before a grid date (looks 14..714) is a reported sensitivity. (b) "futility when conditional power < 10%% at any look from the 13th": conditional power under the current trend (Lan-Wittes B-value, with the final boundary of the method in use) < 10%% at looks 13-25 of 26 (7-12 of 13); boundaries are computed non-binding. (c) t-based boundaries: each LD-OBF z boundary is mapped to the same marginal tail of the exact finite-n null distribution of the fixed-b t under iid normal data (t = Z / sqrt(Q_n), Z independent of Q_n; 40,000 draws of Q_n per look); Student t for the iid t (n - 1 df) and weekly sums (weeks - 1 df); zCal: OBF shape c sqrt(K/k), c from 20,000 independent iid-normal paths. (d) calendar floor: look >= 7 (day 196); 2027-06-27 is implied for any family starting on or after 2026-12-13; "a top-decile realized-volatility episode" = at least one day with sigma_RV5 above its 2014-01-01..2025-12-08 90th percentile (%.5f) inside the window up to the look (bootstrap worlds: the day\'s RV resampled with the day; synthetic worlds: an independent stationary bootstrap of sigma_RV5). With this whole-sample threshold the floor binds rarely in the bootstrap worlds (1-3%% of runs) and in market history mainly after calm starts in 2023 (0.7%% of 2014-2023 start days, 7.9%% of 2023 starts; the run-2 text said "often", corrected in its addendum A5); whether the vault spec should use a trailing threshold is an open point for the owner, not decided here. (e) a crossing of (i) at a look where (ii) or the floor fails does not stop the family; it can be promoted at a later look where all hold; a stop (e-process kill, harm bound, futility) on the day of an eligible promotion wins. (f) the return harm bound uses the KV value 1.866 (lib) at every look from the first; the e-process kill on the return difference is applied in the full rule as well, although 2.10\'s power statement lists only futility, floor and harm bound (its share is printed separately). (g) tolerances and decision readings: see the docstring of b_D5_report.py (5%% = at or below 0.0543; D5.5 band = exact binomial band of alpha*(t_k), simultaneous 95%%, Bonferroni over 26 looks; D5.1 "at equal size" = the mSPRT threshold set per null world so that its false pass equals the GST\'s, "power >=" within two paired MC SE; D5.3 "at least as fast" = median day to kill censored at 731 <= the mSPRT\'s at IR -1, -2, -3; D5.6 gain = mean over (world x direction) cells of the ratio of summed power at IR 1-3, minus 1). (h) decision worlds: D5.1, D5.2, D5.4 the three published-series bootstraps; D5.3 GARCH and the bootstraps; D5.5 iid, t(3) and the bootstraps; D5.6 iid, t(3), GARCH and the bootstraps.' % inp['rv_q90'])
    A('- **D-D5-8 Betting e-process with an unknown scale.** C4 clipped at +-6 known SDs; the vault does not know the SD, so D5\'s betting e-process uses B_t = 6 x the running SD of the past raw values (burn-in 10 days), clips y_t to [-B_t, B_t] and caps the bet at 0.5 / B_t (wealth stays positive). The C4 known-SD version is reported in the synthetic worlds (betor). Symmetric clipping keeps the null mean only for conditionally symmetric data; D5.3\'s validity check on the real series is what tests it.')
    aa = inp['aa']
    A('- **D-D5-9 A/A placebo (methodology-H16V) construction.** V7ns reconstructed as exposure_t x BTC return_t (the hold series of batch L; correlation %.4f with the engine\'s V7ns returns); placebo = the same with each exposure change delayed one day with probability 1/2 (%d draws); kappa = VR(28) of the demeaned placebo difference, pooled (%.3f). A/A variance = kappa x the iid variance.' % (aa['corr_reconstruction'], aa['draws'], aa['kappa']))
    A('- **D-D5-10 Wang-Ramdas e-process.** The closed-form scale-invariant normal mixture (Lai), prior delta ~ N(0, 1/c), c = 1/0.1^2 = 100, two-sided mixture with the harm-sign condition (as seqtest\'s mSPRT uses m > 0); a one-sided prior was not implemented.')
    A('- **D-D5-11 Fixed-horizon critical values.** Bartlett: the KV polynomial of lib (b = 0.1: 1.866, b = 0.2: 2.092). QS: lib simulates a limit that is not in batch L\'s cache, so D5 simulated it itself (n = 1,000, 40,000 draws) instead of letting lib write into that cache. Exact finite-n values are in out/D5/D5.json.')
    A('- **D-D5-12 Alpha split across families.** Reported only (no D5 decision rule names it); no futility and no floor, so the FWER printed is an upper bound for the full rule.')
    A('- **D-D5-13 Development and blinding (2.13).** The code was developed on synthetic series in throw-away registers (lib.temp_register) at 500-1,000 runs. The code paths of the published-series worlds were exercised at 1,000 runs in a throw-away register; only array shapes, timing and the synthetic-world rows were looked at. One display artifact found there (the spending band used 10,000 as the run count) was fixed before the run. In the last development check (after the recursion fix of D-D5-16, with every method frozen), the trial-record section of the throw-away output printed the development run\'s decision notes (1,000 runs), which include pass or fail of the decision rules in the published-series worlds: an unintended interim look, disclosed here. Nothing in any world, test, boundary or decision rule was changed after it (the only later edit before run 1 is this sentence). After run 1, whose results were read in full, one change was made: the world-construction bug fix of D-D5-17 (2.14), with every arm rerun. Fix round (verification round 2): the new code paths (the constant construction, the tails task, the corrected joint-world scale) were exercised once at 500 runs per world in a throw-away register with the output written to scratch and deleted unread (only exceptions were looked at); the registered fix run then computed every arm once.')
    A('- **D-D5-14 D5b not run.** D5b is a post-B step (section 19, 2.10); b_D5.d5b_plan is a stub that refuses to run. Open point for D5b: 2.10 names the family\'s in-sample mean d_t and annualized return difference as inputs; whether the worlds\' noise is used as is or rescaled to the family\'s own in-sample SD must be fixed before D5b runs (the power depends on it).')
    A('- **D-D5-15 Sample.** Worlds use S1 + S2 (2014-01-01..2025-12-08) at 85 USD, cex0; S3 is not read (no vault_open). The 85 USD paths start in 2014 (D-L18); the difference series are scale-free except for the minimum order. D5 produces no crash result, so the L.1 borderline set is not needed here.')
    A('- **D-D5-16 Aborted first attempt.** The first registered run was stopped by this batch after 2 of 19 worlds (iid, t3; nothing printed but timings) when the pre-run validation showed the LD-OBF recursion slightly conservative (known-variance overall 0.0486 with 200,000 paths; 0.0494 with 4,000,000): the tail mass was a rectangle sum, which put every cut about half a grid cell too high. Fixed to a trapezoid sum (4,000,000-path check: 0.0499, SE 0.0001) and rerun under new keys; the 7 keys of the aborted attempt are closed as archived in out/trials.jsonl and stay counted (2.9).')
    A('- **D-D5-17 World-construction bug found after run 1; all arms rerun (2.14).** Run 1 (complete, registered, every arm) demeaned the published difference series by subtracting the mean from the active (non-zero) days only and planted the drift as a constant on active days. 11-14%% of the active days of v7z and v7q minus V7ns, and 26%% of V7\'s, are dust-level (|x| < 1e-5: float residue, or V7\'s interest-only days), in runs of up to 8-10 (75 for V7) days; the constant shift (+5.4e-4, +4.0e-4 and -2.8e-4 a day) turned each such run into an artificial constant same-sign run. The symptom was unambiguous: in the v7z and v7q nulls the fixed-b GST crossed its first-look boundary (t > 23 at 28 days) in 0.5%% of runs and the shipped mSPRT passed 10-12%% of the nulls; in the V7 null every harm e-process, including the Wang-Ramdas t e-process, killed 24-29%% of the runs, and the risk rule\'s harm bound stopped 25%%. The fix keeps the stated intent of D-D5-2 (no artificial constant windows or runs): demeaning and planting in proportion to each day\'s magnitude (above). Every arm of every D5 entry was rerun under new keys (kind variant, note rerun; counted). The fix was chosen because of the symptom, after run 1\'s results were seen; run 1\'s outputs are kept unchanged in out/D5/run1/ and its verdicts are printed beside the rerun\'s in the section "Run 1 (superseded)", so the reader can see which conclusions depend on the world construction. The fix-round sensitivity (D-D5-20) adds section 19\'s literal construction on the same bootstrap indices, so all three constructions can be compared.' % ())
    A(extra_deviations_md(S, out))
    return '\n'.join(L) + '\n'

def run1_md(S):
    p = os.path.join(D.OUTD, 'run1', 'D5_run1.json')
    if not os.path.exists(p): return ''
    R1 = json.load(open(p))['summary']
    L = ['\n## Run 1 (superseded by the bug-fix rerun, D-D5-17)\n', 'Run 1 used active-day shifts in the published-series worlds; its outputs are unchanged in out/D5/run1/. Verdicts of both runs (decision rule met):\n',
         '| entry | run 1 | rerun (this file) |', '|---|---|---|']
    for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6'):
        L.append(f"| {e} | {R1[e]['passed']} | {S[e]['passed']} |")
    def g(d, *ks):
        for k in ks: d = d[k]
        return d
    L.append('\nArtifact indicators, run 1 vs rerun (null worlds):\n')
    L.append('| indicator | run 1 | rerun |\n|---|---|---|')
    for w in ('bs_v7z', 'bs_v7q', 'bs_V7'):
        L.append(f"| {w}: fixed-b GST (tLD) crossings at look 1 | {f4(g(R1, 'D5.5', 'worlds', w, 'tLD', 'look1'))} | {f4(g(S, 'D5.5', 'worlds', w, 'tLD', 'look1'))} |")
        L.append(f"| {w}: shipped mSPRT false pass within 730 | {f3(g(R1, 'D5.1', 'worlds', w, 'null', 'msprt20_fp730'))} | {f3(g(S, 'D5.1', 'worlds', w, 'null', 'msprt20_fp730'))} |")
        for pk in ('bet', 'hm', 'wr'):
            L.append(f"| {w}: {pk} false kill within 730 | {f3(g(R1, 'D5.3', 'worlds', w, pk + '|0', 'k730'))} | {f3(g(S, 'D5.3', 'worlds', w, pk + '|0', 'k730'))} |")
    L.append(f"\nRun 1 choices: boundary {R1['D5.5']['selected']}, harm e-process {R1['D5.3']['selected']}.\n")
    return '\n'.join(L) + '\n'

# =====================================================================================================================================
def _conv(o):
    if isinstance(o, np.bool_): return bool(o)
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    if hasattr(o, 'tolist'): return o.tolist()
    return str(o)

def jd(o): return json.dumps(o, default=_conv)

def render(S, out, choices):
    log = out['log']; P = out['P']; L = []
    A = L.append
    inp = log['inputs']
    A('# RESULTS_D5: batch D5, forward-test machinery A (research_V0.11)\n')
    fixr = ('Fix round (verification round 2): every arm rerun after the joint-world bug fix F2 (D-D5-18), plus a post-hoc null-construction sensitivity (D-D5-20); the previous run is kept in out/D5/run2/. ' if log.get('fix_round') else '')
    A(f"PREREG.md SHA-256 {log['prereg_sha256']} (unchanged; out/prereg.sha256). {fixr}Run started {log['t_start']} (UTC on this machine). Code: b_D5.py, b_D5_report.py; lib.py, lib_stats.py, lib_engine.py of batch L (unchanged). "
      f"10,000 runs per world, 730 days per run, seeds SeedSequence([{D.SEED}, world, chunk]). No B batch has run; no outcome of any later batch is used. S3 is not read (worlds end 2025-12-08), so no vault_open trial.\n")
    A('## Verdict\n')
    v = [('D5.1 methodology-H1 (promotion test)', S['D5.1']['passed'], 'the GST of 2.10 keeps false pass <= 5% with power >= the size-adjusted mSPRT in every published-series world' if S['D5.1']['passed'] else 'condition not met in every published-series world (table D5.1)'),
         ('D5.2 methodology-H2 (+H16V, variance validity)', S['D5.2']['passed'], 'iid variance is banned in research at once; banning it in the loop is an owner proposal (2.12)' if S['D5.2']['passed'] else 'the ban condition is not met (table D5.2); iid variance is not banned by this rule'),
         ('D5.3 methodology-H3 (betting e-process)', S['D5.3']['passed'], 'the betting e-process is the harm e-process of 2.10' if S['D5.3']['passed'] else ('not valid' if not S['D5.3']['valid_bet'] else 'valid but not at least as fast') + ': the Wang-Ramdas t e-process is the harm e-process of 2.10'),
         ('D5.4 methodology-H14V (fixed-b HAC)', S['D5.4']['passed'], 'fixed-b stays the standard (2.8)' if S['D5.4']['passed'] else 'the rule for keeping fixed-b is not met (table D5.4)'),
         ('D5.5 methodology-H15V (boundaries)', S['D5.5']['passed'], S['D5.5']['note']),
         ('D5.6 methodology-H17V (mSPRT mixing scale)', S['D5.6']['passed'], 'r* in any mSPRT that is kept' if S['D5.6']['passed'] else 'r = 0.1 is kept (gain below 10% or validity not met)')]
    A('| entry | decision rule met | consequence |\n|---|---|---|')
    for nm, ok, c in v: A(f'| {nm} | {"yes" if ok else "no"} | {c} |')
    A('')
    if out.get('fix'): A(verdict_caveat_md(S, out['fix']))
    A(f"Choices written for D5b and the vault specs (out/D5/D5_choices.json): boundary method **{choices['boundary_method']}**; harm e-process **{choices['harm_eprocess_id']}**; variance: {choices['variance']}; iid variance banned in research: {choices['iid_variance_banned_in_research']}; r* adopted: {choices['rstar_adopted']}.\n")
    A('**D5b** (post-B, per family) is not run by this batch: its inputs (the B batches\' in-sample family effects) do not exist yet. It runs after the B batches that create shadow families and before any family\'s vault record is hashed, with the choices above (b_D5.d5b_plan is a stub that refuses to run).\n')
    # inputs
    A('## Inputs (published series, S1 + S2, 85 USD, cex0)\n')
    A('| pair (minus V7ns) | days | zero-day share | SD of x (raw / sign-preserving world) | block (PW, floor 10) | joint block (x, d) | SD of d (raw / sign-preserving world) | d active share | raw mean x (per day) |\n|---|---|---|---|---|---|---|---|---|')
    for nm, pr in inp['pairs'].items():
        A(f"| {nm} | {inp['n_days']} | {pr['zero_share']:.3f} | {pr['sd']:.5f} / {pr.get('sd_w', float('nan')):.5f} | {pr['block']:.1f} | {pr['block_joint']:.1f} | {pr['sd_d']:.6f} / {pr.get('sd_d_w', float('nan')):.6f} | {pr['pact_d']:.3f} | {pr['raw_mean_x']:.6f} |")
    aa = inp['aa']
    A(f"\nA/A placebo (H16V): reconstructed V7ns (exposure x BTC return) correlates {aa['corr_reconstruction']:.4f} with the engine's V7ns; exposure changes on {aa['change_day_share']:.3f} of days; variance ratios of the placebo difference VR(7) {aa['VR7']:.3f}, VR(28) {aa['VR28']:.3f} (= kappa), VR(91) {aa['VR91']:.3f} ({aa['draws']} placebo draws).")
    A(f"Top-decile RV threshold (sigma_RV5, 2014-01-01..2025-12-08): {inp['rv_q90']:.5f}; RV block {inp['rv_block']:.1f}. r* (Johari eq. 12 as read in the note, tau = 0.1/day, alpha 0.05): {inp['rstar'][365]['r']:.4f} (M = 365), {inp['rstar'][730]['r']:.4f} (M = 730).\n")
    val = log['validation']
    A('Validation before the run: vectorized t vs lib.fixedb_t / lib_stats.lrv / lib.newey_west max abs diff %.1e (%d zero-variance windows skipped); daily NW variance vs lib %.1e; mSPRT vs seqtest.judge max rel diff of e %.1e, pass decisions agree: %s; LD-OBF boundaries with known variance (200,000 paths): 26 looks overall %.4f, power IR 1/2/3 %s (gsd.py: 0.390/0.865/0.994); 13 looks overall %.4f, power %s (gsd.py: 0.249/0.618/0.900); fixed-b b = 0.1 exact 95%% quantile at n = 728: %.3f (KV polynomial %.3f).\n'
      % (val['vectorized_t_vs_lib_max_abs_diff'], val['vectorized_t_skipped_zero_variance_windows'], val['nw_daily_vs_lib_max_rel_diff'], val['msprt_vs_seqtest_judge']['max_rel_diff_e'], val['msprt_vs_seqtest_judge']['pass_agree'],
         val['LD_L26_known_variance']['overall'], '/'.join(f3(val['LD_L26_known_variance']['power'][k]) for k in (1, 2, 3)), val['LD_L13_known_variance']['overall'], '/'.join(f3(val['LD_L13_known_variance']['power'][k]) for k in (1, 2, 3)),
         val['fixedb_b01_q95_n728_exact'], val['fixedb_b01_kv']))
    bz = log['boundaries']['z']['L26|0.05']; bt = P['bounds'][('fbB1', 'L26', 'tLD')][0.05]
    A('LD-OBF boundaries (alpha 0.05, 26 looks): z scale looks 1-3 %s ... last 3 %s; t-based (fixed-b b = 0.1) looks 1-3 %s ... last 3 %s; zCal constant %.4f (OBF shape c sqrt(26/k)).\n'
      % (', '.join(f3(x) for x in bz[:3]), ', '.join(f3(x) for x in bz[-3:]), ', '.join(f3(x) for x in bt[:3]), ', '.join(f3(x) for x in bt[-3:]), log['boundaries']['zcal']['L26|0.05']))
    # D5.5
    A('## D5.5 methodology-H15V: boundaries with estimated variance (fixed-b statistic, alpha 0.05, 26 looks, no futility)\n')
    A(f'Null false pass (cumulative) at looks 1, 2, 3, within 365 days and overall; "band" = cumulative spending inside the simultaneous binomial band of alpha*(t) at every look (looks outside listed). Upper MC band of 5%: {BANDU:.4f}. Decision worlds: iid, t3 and the three bootstraps.\n')
    A('| world | method | look 1 | look 2 | look 3 | within 365 | overall | overall with futility | 13-look design | band |\n|---|---|---|---|---|---|---|---|---|---|')
    for w in SINGLE:
        for c in D.CANDS:
            x = S['D5.5']['worlds'][w][c]
            A(f"| {w} | {c} | {f4(x['look1'])} | {f4(x['look2'])} | {f4(x['look3'])} | {f3(x['within365'])} | {f3(x['overall'])} | {f3(x['overall_with_futility'])} | {f3(x['L13_overall'])} | {'inside' if x['spend_inside_all'] else 'outside at ' + ','.join(map(str, x['looks_outside_band'][:8]))} |")
        for c in ('iid-zLD', 'iid-tStud'):
            x = S['D5.5']['worlds'][w][c]
            A(f"| {w} | {c} (reference) | {f4(x['look1'])} | {f4(x['look2'])} | {f4(x['look3'])} | {f3(x['within365'])} | {f3(x['overall'])} | | | |")
        x = S['D5.5']['worlds'][w]['tLD-offset14']
        A(f"| {w} | tLD, start 14 days before a grid date (sensitivity) | | | | {f3(x['within365'])} | {f3(x['overall'])} | | | |")
    A(f"\nValid in every D5.5 world (size and band): {S['D5.5']['valid']}; size only: {S['D5.5']['valid_size_only']}. **Selected: {S['D5.5']['selected']}** ({S['D5.5']['note']}).\n")
    # D5.1
    A('## D5.1 methodology-H1: promotion test\n')
    A(f"GST = 2.10's test: fixed-b t (b = 0.1), LD-OBF boundaries ({S['D5.1']['boundary']}), futility from look 13 (look 7 in the 13-look design). mSPRT = app/seqtest.py (plug-in variance, r = 0.1, min_n 28), daily. Size-adjusted mSPRT: its e threshold set so that its false pass equals the GST's in the same null world.\n")
    A('| world | GST-730 fp 365 / 730 | GST-365 fp | mSPRT e>=20 fp 365 / 730 | mSPRT e>=4.0 fp 365 | e>=5.0 fp 730 | GST iid-variance fp 730 | first 28 days all zero |\n|---|---|---|---|---|---|---|---|')
    for w in SINGLE:
        x = S['D5.1']['worlds'][w]['null']
        A(f"| {w} | {f3(x['gst730_fp365'])} / {f3(x['gst730_fp730'])} | {f3(x['gst365_fp365'])} | {f3(x['msprt20_fp365'])} / {f3(x['msprt20_fp730'])} | {f3(x['msprt4_fp365'])} | {f3(x['msprt5_fp730'])} | {f3(x['gst_iid_fp730'])} | {f3(x['zero_first28_share'])} |")
    A('\nPower (probability of passing within the horizon) and median day of passing:\n')
    A('Column c: for the bootstrap worlds the drift is planted in proportion to each day\'s magnitude (D-D5-2), x (1 + c sign(x)) with c = mu / mean|x|: down-days shrink by the share c and up-days grow by it (an effect that scales with |x|, not a constant drift); "const" = the constant drift of section 19 (synthetic worlds).\n')
    A('| world | IR | c | GST-730 within 365 / 730 (median day) | GST-365 within 365 (median day) | mSPRT e>=20 365 / 730 (median) | e>=4.0 within 365 | e>=5.0 within 730 | size-adj. mSPRT 365 / 730 | GST - size-adj. 730 (2 SE) |\n|---|---|---|---|---|---|---|---|---|---|')
    for w in SINGLE:
        for IR in (1, 2, 3):
            x = S['D5.1']['worlds'][w][f'IR{IR}']
            A(f"| {w} | {IR} | {cval(inp, w, IR)} | {f3(x['gst730_pw365'])} / {f3(x['gst730_pw730'])} ({x['gst730_med_day']}) | {f3(x['gst365_pw365'])} ({x['gst365_med_day']}) | {f3(x['msprt20_pw365'])} / {f3(x['msprt20_pw730'])} ({x['msprt20_med_day']}) | {f3(x['msprt4_pw365'])} | {f3(x['msprt5_pw730'])} | {f3(x['msprt_sizeadj_pw365'])} / {f3(x['msprt_sizeadj_pw730'])} | {x['diff730']:+.3f} ({2 * x['diff730_se']:.3f}) |")
    A(f"\nDecision worlds: {jd(S['D5.1']['decision'])}. **Rule met: {S['D5.1']['passed']}.**\n")
    # D5.2
    A('## D5.2 methodology-H2 (merged -H16V): variance validity (null false pass)\n')
    A(f"A/A kappa = {S['D5.2']['kappa']['kappa']:.3f}. Fixed tests: normal critical value for iid, NW lag 10 and A/A; Student t for weekly sums; KV for fixed-b. GST: LD-OBF z boundaries for iid, NW and A/A, Student-mapped for weekly sums and iid_tStud, {S['D5.5']['selected']} for fixed-b; with futility. mSPRT: daily (weekly sums read weekly), r = 0.1.\n")
    cols = [('fix365', 'fixed 365'), ('fix730', 'fixed 730'), ('gst365', 'GST within 365'), ('gst730', 'GST within 730'), ('ms20_730', 'mSPRT e>=20, 730'), ('mscal_365', 'mSPRT e>=4.0, 365'), ('mscal_730', 'mSPRT e>=5.0, 730')]
    A('| world | variance | ' + ' | '.join(c[1] for c in cols) + ' |\n|---|---|' + '---|' * len(cols))
    for w in SINGLE:
        x = S['D5.2']['worlds'][w]
        for k in ('iid', 'iid_tStud', 'nw10', 'weekly', 'aa', 'fbB1'):
            A(f'| {w} | {k} | ' + ' | '.join(f3(x.get(f'{c}|{k}')) for c, _ in cols) + ' |')
    A(f"\nPer test type (decision worlds = the three bootstraps): {jd(S['D5.2']['decision'])}. **Rule met: {S['D5.2']['passed']}.**\n")
    # D5.3
    A('## D5.3 methodology-H3: e-processes for harm and kill (harm direction, kill at e >= 20 from day 28)\n')
    A('bet = betting e-process (B_t = 6 x running SD of the past, burn-in 10 days); betor = the C4 version with the known SD (synthetic worlds only); hm = the shipped mSPRT mirrored (plug-in, r = 0.1); wr = Wang-Ramdas scale-invariant t e-process (c = 100). Kill within 365 / 730 days; median day censored at 731.\n')
    A('| world | level | bet | betor | mSPRT (hm) | WR |\n|---|---|---|---|---|---|')
    for w in SINGLE:
        x = S['D5.3']['worlds'][w]
        for Lv in [0, -1, -2, -3] + (['p-1', 'p-5', 'p-20'] if w in BOOT else []):
            cells = []
            for p in ('bet', 'betor', 'hm', 'wr'):
                y = x.get(f'{p}|{Lv}')
                cells.append('' if y is None else f"{f3(y['k365'])} / {f3(y['k730'])} (med {y['cmed']:.0f})")
            lab = {0: 'null', -1: 'IR -1', -2: 'IR -2', -3: 'IR -3', 'p-1': '-1 pt/yr', 'p-5': '-5 pt/yr', 'p-20': '-20 pt/yr'}[Lv]
            A(f'| {w} | {lab} | ' + ' | '.join(cells) + ' |')
    A(f"\nDecision worlds {S['D5.3']['decision_worlds']}: betting valid {S['D5.3']['valid_bet']}, at least as fast {S['D5.3']['fast_bet']}; Wang-Ramdas valid {S['D5.3']['valid_wr']}. **Harm e-process of 2.10: {S['D5.3']['selected']}.**\n")
    # D5.4
    A('## D5.4 methodology-H14V: fixed-b HAC\n')
    fc = S['D5.4']['fixed_cv'][730]
    A(f"Fixed-horizon one-sided 95% critical values: Bartlett b 0.1 {fc['fbB1']:.3f}, b 0.2 {fc['fbB2']:.3f} (KV polynomial, as lib); QS b 0.1 {fc['fbQ1']:.3f}, b 0.2 {fc['fbQ2']:.3f} (simulated limit, n = 1,000); NW lag 10 1.645; weekly sums Student t. GST: LD-OBF boundaries mapped to each statistic.\n")
    A('| world | statistic | fixed 365: fp / IR1 / IR2 | fixed 730: fp / IR1 / IR2 | GST fp 365 / 730 | GST power 730 IR1 / IR2 |\n|---|---|---|---|---|---|')
    for w in SINGLE:
        x = S['D5.4']['worlds'][w]
        for k in ('fbB1', 'fbB2', 'fbQ1', 'fbQ2', 'nw10', 'weekly'):
            A(f"| {w} | {k} | {f3(x[f'fix365|{k}|fp'])} / {f3(x[f'fix365|{k}|IR1'])} / {f3(x[f'fix365|{k}|IR2'])} | {f3(x[f'fix730|{k}|fp'])} / {f3(x[f'fix730|{k}|IR1'])} / {f3(x[f'fix730|{k}|IR2'])} | {f3(x[f'gst|{k}|fp365'])} / {f3(x[f'gst|{k}|fp730'])} | {f3(x[f'gst|{k}|IR1'])} / {f3(x[f'gst|{k}|IR2'])} |")
    A('\nc = mu / mean|x| of the proportional plant in the bootstrap worlds (IR 1 / 2): ' + '; '.join(f"{w} {cval(inp, w, 1)} / {cval(inp, w, 2)}" for w in BOOT) + ' (down-days shrink by c, up-days grow by c; synthetic worlds: constant drift).')
    A(f"\nDecision worlds: {jd(S['D5.4']['decision'])}. **Rule met: {S['D5.4']['passed']}.**\n")
    # D5.6
    A('## D5.6 methodology-H17V: mSPRT mixing scale\n')
    A(f"r* = {S['D5.6']['rstar'][365]:.4f} (365 days), {S['D5.6']['rstar'][730]:.4f} (730 days) vs r = 0.1. Anytime version e >= 20; calibrated version: threshold for 5% within the horizon on an independent iid-normal sample ({jd({k: round(v, 3) for k, v in S['D5.6']['cal_thr'].items()})}).\n")
    A('| world | horizon | direction | fp r=0.1 / r* (e>=20) | power IR 1/2/3 r=0.1 | power IR 1/2/3 r* | gain (anytime) | gain (calibrated) |\n|---|---|---|---|---|---|---|---|')
    for w, row in S['D5.6']['worlds'].items():
        for h in (365, 730):
            for direc in ('promo', 'harm'):
                x = row[f'{h}|{direc}']
                A(f"| {w} | {h} | {direc} | {f3(x['r01_e20']['fp'])} / {f3(x['rstar_e20']['fp'])} | {'/'.join(f3(x['r01_e20']['pw'][k]) for k in (1, 2, 3))} | {'/'.join(f3(x['rstar_e20']['pw'][k]) for k in (1, 2, 3))} | {x['gain_anytime']:+.3f} | {x['gain_calibrated']:+.3f} |")
    A(f"\nMean gain over cells: anytime {jd({k: round(v, 4) for k, v in S['D5.6']['mean_gain_anytime'].items()})}, calibrated {jd({k: round(v, 4) for k, v in S['D5.6']['mean_gain_calibrated'].items()})}; r* valid in every null cell: {S['D5.6']['valid']}. **Rule met: {S['D5.6']['passed']}.**")
    pc = S['prior_check']
    A(f"Plausibility check of r* (the typeset equation could not be read, D-D5-6): with the daily effect drawn from the prior |N(0, 0.1^2)| on iid normal paths, the anytime mSPRT's power within M is highest at r = {pc[365]['argmax_power']} (M = 365) and r = {pc[730]['argmax_power']} (M = 730); E[min(T, M)] is smallest at r = {pc[365]['argmin_stop']} and {pc[730]['argmin_stop']} (grid 0.05-0.25; out/D5/D5.json).\n")
    # OC
    sel = S['OC']['boundary']; hp = S['OC']['harm_process']
    A('## Operating characteristics of the 2.10 promotion rules (D5, outcome-free)\n')
    A(f"Boundary {sel}, harm e-process {hp}, alpha 0.05 (one family). **Risk rule**: (i) GST on d_t crosses, (ii) 365 x mean return difference >= -1 point, calendar floor (look >= day 196 and a top-decile RV day by then), futility from look 13, return harm bound (UCB < -1 point at any look), e-process kill on the return difference. The return difference is planted at 0 or at -1 point a year.\n")
    A('| world | IR on d | return diff. | promoted within 365 / 730 | median day | harm-bound stop | futility stop | e-kill | (i) crossed at some look | (i) crossed, not promoted |\n|---|---|---|---|---|---|---|---|---|---|')
    for w in JOINT:
        for IR in (0, 1, 2, 3):
            for dx in (0.0, -0.01):
                x = S['OC']['risk'][w][f'{sel}|0.05|{IR}|{dx}']
                A(f"| {w} | {IR} | {'0' if dx == 0 else '-1 pt'} | {f3(x['promote365'])} / {f3(x['promote730'])} | {x['med_day']} | {f3(x['harm_stop'])} | {f3(x['futility_stop'])} | {f3(x['e_kill'])} | {f3(x['i_crossed'])} | {f3(x['i_crossed_not_promoted'])} |")
    if inp.get('constructions'):
        cc = inp['constructions']
        A('\nPublished-pair joint worlds (J_v7z, J_v7q, J_V7): d_t is planted in proportion to |d| with c = mu / mean|d| at IR 1 / 2 / 3 of ' + '; '.join(f"{nm} {'/'.join(f'{v:.2f}' for v in irvals(cc[nm]['c_d_P_fixed']))}" for nm in ('v7z', 'v7q', 'V7')) + ' (fix round, F2; run 2 scaled the IR by the raw d\'s SD: c ' + '; '.join(f"{nm} {'/'.join(f'{v:.1f}' for v in irvals(cc[nm]['c_d_P_run2']))}" for nm in ('v7z', 'v7q', 'V7')) + '). With c >= 1 no day of d stays negative, so the rows at IR 2 and 3 of these three worlds are saturated and not informative; IR 1 (c about 0.5) is the only planted level they describe. Their x side (return difference) is unaffected.')
    A('\nRisk rule at alpha / 2 and alpha / 4 (the 2.10 split for m = 2 and 4 families), return difference 0, promoted within 730 days, IR 0 / 1 / 2 / 3:\n')
    A('| world | alpha 0.05 | alpha 0.025 | alpha 0.0125 |\n|---|---|---|---|')
    for w in JOINT:
        A(f'| {w} | ' + ' | '.join('/'.join(f3(S['OC']['risk'][w][f'{sel}|{a}|{IR}|0.0']['promote730']) for IR in (0, 1, 2, 3)) for a in D.ALPHAS) + ' |')
    A(f"\nShare of runs whose first top-decile RV day comes after day 196: " + ', '.join(f"{w} {f3(S['OC']['risk'][w]['vol_after_196'])}" for w in JOINT) + '.\n')
    A('**Return rule** (F-FALLBACK): GST on the mean return difference with futility, the calendar floor and the e-process kill:\n')
    A('| world | IR | promoted within 365 / 730 (alpha 0.05) | median day | futility stop | e-kill | promoted within 730 at alpha 0.025 / 0.0125 |\n|---|---|---|---|---|---|---|')
    for w in SINGLE:
        for IR in (0, 1, 2, 3):
            x = S['OC']['ret'][w][f'{sel}|0.05|{IR}']
            A(f"| {w} | {IR} | {f3(x['promote365'])} / {f3(x['promote730'])} | {x['med_day']} | {f3(x['futility_stop'])} | {f3(x['e_kill'])} | {f3(S['OC']['ret'][w][f'{sel}|0.025|{IR}']['promote730'])} / {f3(S['OC']['ret'][w][f'{sel}|0.0125|{IR}']['promote730'])} |")
    A('\n**Alpha split across families (2.10; reported, no decision rule)**: m families of lib.synthetic() series (base v7z - V7ns) at pairwise correlation rho, GST (fixed-b, 26 looks) at alpha / m with Maurer-Bretz equal recycling; no futility and no floor (both only remove passes). Family 0 planted at IR 0-3, the others null.\n')
    A('| m | rho | method | FWER (global null) | null family promoted at IR 1 / 2 / 3 of family 0 | power of family 0 at IR 1 / 2 / 3 |\n|---|---|---|---|---|---|')
    for name in sorted(S['multi']):
        _, m, rho = name.split('_')
        for cand in ('tLD', 'tLD56', 'zCal'):
            x = S['multi'][name]
            A(f"| {m} | {rho} | {cand} | {f3(x[f'{cand}|0']['fwer_or_nullfam'])} | {'/'.join(f3(x[f'{cand}|{k}']['fwer_or_nullfam']) for k in (1, 2, 3))} | {'/'.join(f3(x[f'{cand}|{k}']['power_fam0']) for k in (1, 2, 3))} |")
    fh = S['floor_history']
    A(f"\nMarket history (descriptive, 2014-01-01..2025-12-08; not an outcome): of {fh['starts']} possible start days, {fh['share_starts_no_episode_by_196']:.3f} had no day with sigma_RV5 above the in-sample 90th percentile within their first 196 days and {fh['share_no_episode_by_730']:.3f} none within 730 days; by start year: {jd({k: round(v, 3) for k, v in fh['share_by_year'].items()})}. With the whole-sample threshold the floor's volatility condition binds mainly in calm, later years (see Deviations D-D5-7).\n")
    return '\n'.join(L)

# =====================================================================================================================================
# fix round (verification round 2): F1 null-construction sensitivity, F2 joint-world planting scale, the verification log
# =====================================================================================================================================
PAIRS = ('v7z', 'v7q', 'V7')
CNAME = {'P': 'sign-preserving (registered; run 2 and fix round)', 'A': 'run 1 active-day shift', 'C': 'section 19 literal: dust snapped, constant demeaning, constant drift',
         'C0': 'constant demeaning without snapping dust (tails only)'}

def irvals(d):
    """values of a {IR: value} dict in IR order 1, 2, 3 (int keys in memory, str keys after JSON)"""
    return [float(d[k] if k in d else d[str(k)]) for k in (1, 2, 3)]

def cval(inp, w, IR):
    if not w.startswith('bs_'): return 'const'
    c = inp.get('constructions')
    if not c: return '-'
    return f"{irvals(c[w[3:]]['c_x_P'])[IR - 1]:.2f}"

def skew_str(inp):
    c = inp.get('constructions')
    if not c: return '-'
    return ', '.join(f"{nm} {c[nm]['x']['raw']['skew']:.2f} -> {c[nm]['x']['P']['skew']:.2f}" for nm in PAIRS)

def cx_str(inp):
    c = inp.get('constructions')
    if not c: return '-'
    return '; '.join(f"{nm} {'/'.join(f'{v:.2f}' for v in irvals(c[nm]['c_x_P']))}" for nm in PAIRS)

def tails_summary(res):
    T = {}
    for nm in PAIRS:
        r = res[f'tails_{nm}']; row = {}
        for cn in ('P', 'A', 'C', 'C0'):
            x = {}
            for k in D.TAIL_KINDS:
                for n in (365, 730):
                    x[f'{k}|{n}|up'] = float(r[f'{cn}|fix|{k}|{n}|up'].mean()); x[f'{k}|{n}|lo'] = float(r[f'{cn}|fix|{k}|{n}|lo'].mean())
            for k in ('gst_up', 'gst_lo', 'gst_look1_up', 'gst_look1_lo', 'harm_bound'): x[k] = float(r[f'{cn}|{k}'].mean())
            tl = r[f'{cn}|t_last'].astype(float)
            x['t_last_q05'], x['t_last_q50'], x['t_last_q95'] = (float(np.quantile(tl, q)) for q in (.05, .5, .95))
            row[cn] = x
        T[nm] = row
    return T

def verdicts(S):
    return {e: dict(passed=bool(S[e]['passed']), selected=S[e].get('selected')) for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6')}

def vtxt(v, e):
    x = v[e]; s = 'met' if x['passed'] else 'not met'
    if e in ('D5.3', 'D5.5'): s += f" ({x['selected']})"
    return s

def _json(o): return json.loads(json.dumps(o, default=_conv))

def max_abs_diff(a, b, path='', out=None):
    """max |a - b| over the numeric leaves the two nested summaries share; also lists leaves that differ in type or presence"""
    out = out if out is not None else dict(max=0., where='', mismatch=[])
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            if k not in a or k not in b: out['mismatch'].append(path + '/' + str(k)); continue
            max_abs_diff(a[k], b[k], path + '/' + str(k), out)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b): out['mismatch'].append(path)
        else:
            for i, (x, y) in enumerate(zip(a, b)): max_abs_diff(x, y, f'{path}[{i}]', out)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if not (np.isfinite(a) and np.isfinite(b)):
            if not (a == b or (np.isnan(a) and np.isnan(b))): out['mismatch'].append(path)
        elif abs(a - b) > out['max']: out['max'] = abs(a - b); out['where'] = path
    elif a != b: out['mismatch'].append(path)
    return out

def determinism(S, R2):
    """the fix run against run 2: every arm whose code path did not change must reproduce exactly (same seeds)"""
    Sj = _json(S); res = {}
    for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6', 'multi', 'floor_history', 'prior_check'):
        res[e] = max_abs_diff(Sj[e], R2[e])
    res['OC_ret'] = max_abs_diff(Sj['OC']['ret'], R2['OC']['ret'])
    res['OC_risk_J_syn'] = max_abs_diff({w: Sj['OC']['risk'][w] for w in JOINT if w.startswith('J_syn')}, {w: R2['OC']['risk'][w] for w in JOINT if w.startswith('J_syn')})
    res['OC_risk_J_pairs_changed'] = max_abs_diff({w: Sj['OC']['risk'][w] for w in ('J_v7z', 'J_v7q', 'J_V7')}, {w: R2['OC']['risk'][w] for w in ('J_v7z', 'J_v7q', 'J_V7')})
    unchanged = [k for k in res if k != 'OC_risk_J_pairs_changed']
    res['all_unchanged_reproduce'] = bool(all(res[k]['max'] == 0. and not res[k]['mismatch'] for k in unchanged))
    return res

def verdict_caveat_md(S, fix):
    vA, vC, vP = verdicts(fix['R1']), verdicts(fix['SC']), verdicts(S)
    L = ['**Dependence on the null construction (fix round, F1; read with every verdict above).** The bootstrap worlds are the only decision worlds of D5.1, D5.2 and D5.4 and part of those of D5.3, D5.5 and D5.6. The verdicts above use the registered sign-preserving construction (D-D5-2), which was chosen after run 1\'s results had been read (D-D5-17) and is not the construction section 19 names. The same decision rules applied to the same bootstrap days under run 1\'s active-day shift (A) and under section 19\'s literal construction (C: dust-level days snapped to 0, constant demeaning, constant drift) give (section "Null-construction sensitivity"; post hoc, selects nothing):\n',
         '| entry | run 1, active shift (A) | section 19 literal (C) | registered, sign-preserving (P) |', '|---|---|---|---|']
    for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6'):
        L.append(f'| {e} | {vtxt(vA, e)} | {vtxt(vC, e)} | {vtxt(vP, e)} |')
    diff = [e for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6') if len({(v[e]['passed'], v[e]['selected']) for v in (vA, vC, vP)}) > 1]
    L.append('\nEntries whose verdict or choice differs across the three constructions: ' + (', '.join(diff) if diff else 'none') + '. '
             '**D5.3\'s adoption of the betting e-process as the harm and kill e-process of 2.10 rests on the post-hoc sign-preserving construction** '
             f"(run 1 selected {vA['D5.3']['selected']}, the literal construction selects {vC['D5.3']['selected']}); it is marked for owner or architect review "
             'before D5b runs and before any family\'s vault record is hashed (D5_choices.json, key review).'
             + (' The other choices written for D5b (tLD boundaries, fixed-b variance, r = 0.1) are 2.10 as written; no D5 rule switches them under any of the three constructions.'
                if all(v['D5.5']['selected'] == 'tLD' and not v['D5.6']['passed'] for v in (vA, vC, vP)) else
                ' The boundary or mixing-scale choice also differs across constructions (table above); those choices are under the same review.') + '\n')
    return '\n'.join(L)

def _g(Sx, *ks):
    d = Sx
    for k in ks:
        if isinstance(d, dict) and k not in d and str(k) in d: k = str(k)
        d = d[k]
    return d

def sensitivity_md(S, fix, inp):
    SC, R1, T = fix['SC'], fix['R1'], fix['tails']; cc = inp['constructions']
    L = ['\n## Null-construction sensitivity (fix round F1; post hoc, reported only, selects nothing)\n',
         'Section 19 builds the null worlds from the published series "demeaned" and plants "a constant drift". The three published difference series are 0 on 57-70% of days and carry dust-level days (|x| < 1e-5: float residue, V7\'s interest-only days), so how they are made mean-zero matters. Three constructions are compared on the same stationary-bootstrap days (same seeds as the registered bs_ and J_ worlds):\n',
         f"- **P** {CNAME['P']}: x - mean(x) |x| / mean|x|, drift mu |x| / mean|x| (D-D5-2). Chosen after run 1's results had been read (D-D5-17).",
         f"- **A** {CNAME['A']}: the mean subtracted from the active days, the drift added on active days (numbers from out/D5/run1/, except the tails table, recomputed here).",
         f"- **C** {CNAME['C']}: days with |x| < 1e-5 set to 0 (d on the same days), then x - mean(x) on every day, constant drift; all arms rerun here (worlds bsC_ and JC_, registered as counted variants). **C0**: the same without snapping (tails table only).\n",
         'In C and C0 the zero days become the constant -mean, so all-zero stretches (about 47% of 28-day windows of v7z - V7ns) become constant or near-constant windows; a constant window has zero variance (t = 0, D-D5-4), and a near-constant one a tiny variance and a huge |t|. In P the zero days stay 0 but up- and down-days are rescaled differently, which skews the series; in A the dust days move by the shift and form artificial same-sign runs (D-D5-17). None of the three is a faithful null for a family whose daily difference is zero whenever its positions equal the twin\'s; each distorts a different feature.\n',
         '**S1. Moments of the null source** (whole 2014-01-01..2025-12-08 series; skewness; SD relative to the raw series):\n',
         '| pair | series | skew raw | skew P | skew A | skew C | SD P / raw | SD C / raw | zero-day share raw / P / C | dust share of active days |', '|---|---|---|---|---|---|---|---|---|---|']
    for nm in PAIRS:
        for sd_ in ('x', 'd'):
            m = cc[nm][sd_]
            L.append(f"| {nm} | {sd_} | {m['raw']['skew']:.2f} | {m['P']['skew']:.2f} | {m['A']['skew']:.2f} | {m['C']['skew']:.2f} | {m['P']['sd'] / m['raw']['sd']:.4f} | {m['C']['sd'] / m['raw']['sd']:.4f} | {m['raw']['zero_share']:.3f} / {m['P']['zero_share']:.3f} / {m['C']['zero_share']:.3f} | {cc[nm]['dust_share_of_active']:.3f} |")
    L.append('\nc = mu / mean|.| of the proportional plant (P) at IR 1 / 2 / 3: x: ' + '; '.join(f"{nm} {'/'.join(f'{v:.2f}' for v in irvals(cc[nm]['c_x_P']))}" for nm in PAIRS)
             + '; d (fix round): ' + '; '.join(f"{nm} {'/'.join(f'{v:.2f}' for v in irvals(cc[nm]['c_d_P_fixed']))}" for nm in PAIRS)
             + '. Down-days shrink by c and up-days grow by c; c >= 1 leaves no negative day (saturated). C and A plant a constant (on every day, or on active days).\n')
    L.append('**S2. Two-sided null sizes** (10,000 runs; one-sided 5% critical values: KV 1.866 for fixed-b b = 0.1, 1.645 for NW lag 10 and iid, Student t for weekly sums; "up" = false pass in the promotion direction, "lo" = the mirror in the harm direction; GST = fixed-b tLD, 26 looks, no futility; harm bound = 2.10\'s return harm bound at a zero return difference, 365 x (mean + 1.866 SE) < -1 point at any look; t at day 728 = fixed-b t at the last look, 5% / 50% / 95% quantiles):\n')
    L.append('| pair | construction | fixed-b 365 up / lo | fixed-b 730 up / lo | NW 730 up / lo | weekly 730 up / lo | iid 730 up / lo | GST up / lo | GST look-1 up | harm bound at 0 | t at day 728 |')
    L.append('|---|---|---|---|---|---|---|---|---|---|---|')
    for nm in PAIRS:
        for cn in ('P', 'A', 'C', 'C0'):
            x = T[nm][cn]
            L.append(f"| {nm} | {cn} | {f3(x['fbB1|365|up'])} / {f3(x['fbB1|365|lo'])} | {f3(x['fbB1|730|up'])} / {f3(x['fbB1|730|lo'])} | {f3(x['nw10|730|up'])} / {f3(x['nw10|730|lo'])} | {f3(x['weekly|730|up'])} / {f3(x['weekly|730|lo'])} | {f3(x['iid|730|up'])} / {f3(x['iid|730|lo'])} | {f3(x['gst_up'])} / {f3(x['gst_lo'])} | {f4(x['gst_look1_up'])} | {f3(x['harm_bound'])} | {x['t_last_q05']:.2f} / {x['t_last_q50']:.2f} / {x['t_last_q95']:.2f} |")
    ck = fix['tails_check']
    L.append(f"\nCheck: the P rows use the registered worlds' bootstrap days and reproduce the registered numbers (fixed-b and NW fixed tests at 365 and 730 days, upper tail, table D5.4): max abs difference {ck['max_abs_diff']:.1e}.\n")
    # S3 decision-relevant numbers
    L.append('**S3. Decision-relevant numbers in the published-series worlds under each construction** (A = run 1, C = literal, P = registered; same definitions as the entry tables above):\n')
    L.append('| entry | quantity | world | A | C | P |\n|---|---|---|---|---|---|')
    def row(e, q, fn):
        for nm in PAIRS:
            w = f'bs_{nm}'; vals = []
            for Sx in (R1, SC, S):
                try: vals.append(fn(Sx, w, nm))
                except (KeyError, TypeError): vals.append('-')
            L.append(f'| {e} | {q} | {nm} | ' + ' | '.join(vals) + ' |')
    row('D5.5', 'tLD overall false pass / spending band', lambda Sx, w, nm: f"{f3(_g(Sx, 'D5.5', 'worlds', w, 'tLD', 'overall'))} / {'inside' if _g(Sx, 'D5.5', 'worlds', w, 'tLD', 'spend_inside_all') else 'outside'}")
    row('D5.5', 'tLD look-1 crossings; zCal overall', lambda Sx, w, nm: f"{f4(_g(Sx, 'D5.5', 'worlds', w, 'tLD', 'look1'))}; {f3(_g(Sx, 'D5.5', 'worlds', w, 'zCal', 'overall'))}")
    row('D5.1', 'GST-730 false pass (with futility)', lambda Sx, w, nm: f3(_g(Sx, 'D5.1', 'worlds', w, 'null', 'gst730_fp730')))
    row('D5.1', 'GST power 730 at IR 1/2/3', lambda Sx, w, nm: '/'.join(f3(_g(Sx, 'D5.1', 'worlds', w, f'IR{k}', 'gst730_pw730')) for k in (1, 2, 3)))
    row('D5.1', 'size-adj. mSPRT power 730 at IR 1/2/3', lambda Sx, w, nm: '/'.join(f3(_g(Sx, 'D5.1', 'worlds', w, f'IR{k}', 'msprt_sizeadj_pw730')) for k in (1, 2, 3)))
    row('D5.1', 'rule: size / power', lambda Sx, w, nm: f"{_g(Sx, 'D5.1', 'decision', w, 'size')} / {_g(Sx, 'D5.1', 'decision', w, 'power')}")
    row('D5.1', 'shipped mSPRT (e >= 20) false pass 730', lambda Sx, w, nm: f3(_g(Sx, 'D5.1', 'worlds', w, 'null', 'msprt20_fp730')))
    row('D5.2', 'fixed 730 false pass iid / NW / weekly', lambda Sx, w, nm: '/'.join(f3(_g(Sx, 'D5.2', 'worlds', w, f'fix730|{k}')) for k in ('iid', 'nw10', 'weekly')))
    row('D5.2', 'GST 730 false pass iid / NW / weekly', lambda Sx, w, nm: '/'.join(f3(_g(Sx, 'D5.2', 'worlds', w, f'gst730|{k}')) for k in ('iid', 'nw10', 'weekly')))
    row('D5.2', 'mSPRT e>=20 730 false pass iid / NW / weekly', lambda Sx, w, nm: '/'.join(f3(_g(Sx, 'D5.2', 'worlds', w, f'ms20_730|{k}')) for k in ('iid', 'nw10', 'weekly')))
    row('D5.3', 'false kill 730 bet / hm / wr', lambda Sx, w, nm: '/'.join(f3(_g(Sx, 'D5.3', 'worlds', w, f'{p}|0', 'k730')) for p in ('bet', 'hm', 'wr')))
    row('D5.3', 'median day to kill IR -1/-2/-3: bet vs hm', lambda Sx, w, nm: '/'.join(f"{_g(Sx, 'D5.3', 'worlds', w, f'bet|{k}', 'cmed'):.0f}" for k in (-1, -2, -3)) + ' vs ' + '/'.join(f"{_g(Sx, 'D5.3', 'worlds', w, f'hm|{k}', 'cmed'):.0f}" for k in (-1, -2, -3)))
    row('D5.4', 'fixed-b fixed false pass 365 / 730; GST 365 / 730', lambda Sx, w, nm: f"{f3(_g(Sx, 'D5.4', 'worlds', w, 'fix365|fbB1|fp'))} / {f3(_g(Sx, 'D5.4', 'worlds', w, 'fix730|fbB1|fp'))}; {f3(_g(Sx, 'D5.4', 'worlds', w, 'gst|fbB1|fp365'))} / {f3(_g(Sx, 'D5.4', 'worlds', w, 'gst|fbB1|fp730'))}")
    row('D5.4', 'fixed-b / NW power, fixed 365 and 730, IR 1 / IR 2', lambda Sx, w, nm: ', '.join(f"{_g(Sx, 'D5.4', 'worlds', w, f'fix{n}|fbB1|IR{k}') / max(_g(Sx, 'D5.4', 'worlds', w, f'fix{n}|nw10|IR{k}'), 1e-12):.2f}" for n in (365, 730) for k in (1, 2)))
    row('D5.4', 'rule: size / power', lambda Sx, w, nm: f"{_g(Sx, 'D5.4', 'decision', w, 'size')} / {_g(Sx, 'D5.4', 'decision', w, 'power')}")
    row('D5.6', 'anytime gain of r*, promotion 365 / 730', lambda Sx, w, nm: f"{_g(Sx, 'D5.6', 'worlds', w, '365|promo', 'gain_anytime'):+.3f} / {_g(Sx, 'D5.6', 'worlds', w, '730|promo', 'gain_anytime'):+.3f}")
    row('D5.6', 'r* (e >= 20) false pass, promotion 365 / 730', lambda Sx, w, nm: f"{f3(_g(Sx, 'D5.6', 'worlds', w, '365|promo', 'rstar_e20', 'fp'))} / {f3(_g(Sx, 'D5.6', 'worlds', w, '730|promo', 'rstar_e20', 'fp'))}")
    def ocr(Sx, w, nm):
        sel = Sx['OC']['boundary']; r = Sx['OC']['risk'][f'J_{nm}']
        return '/'.join(f3(r[f'{sel}|0.05|{k}|0.0']['promote730']) for k in (0, 1, 2, 3)) + f"; harm {f3(r[f'{sel}|0.05|0|0.0']['harm_stop'])}"
    row('OC', 'risk rule J_ world: promoted 730 at IR 0/1/2/3; harm-bound stop at IR 0 (return diff. 0)', ocr)
    L.append('\n(For C the OC rows use C\'s own D5.3 choice for the e-kill; A and C plant d as a constant, P in proportion with the fix-round scale.)\n')
    L.append(sensitivity_reading_md(S, fix, inp))
    return '\n'.join(L) + '\n'

def sensitivity_reading_md(S, fix, inp):
    SC, R1, T = fix['SC'], fix['R1'], fix['tails']
    t = lambda nm, cn, k: T[nm][cn][k]
    zq = ('v7z', 'v7q')
    rng_ = lambda cn, k: f"{min(t(nm, cn, k) for nm in zq):.3f}-{max(t(nm, cn, k) for nm in zq):.3f}"
    hi = lambda cn, k: max(t(nm, cn, k) for nm in zq); lo_ = lambda cn, k: min(t(nm, cn, k) for nm in zq)
    L = ['**Reading (fix round; every statement below is conditioned on the numbers in S2 and S3).**\n']
    b1 = (f"- **Fixed tests, both tails.** In v7z and v7q the fixed-b test at 730 days has an upper-tail size of {rng_('P', 'fbB1|730|up')} and a lower-tail (harm-direction) size of {rng_('P', 'fbB1|730|lo')} under P; "
          f"under C0 {rng_('C0', 'fbB1|730|up')} up and {rng_('C0', 'fbB1|730|lo')} down, under C {rng_('C', 'fbB1|730|up')} / {rng_('C', 'fbB1|730|lo')}, under A {rng_('A', 'fbB1|730|up')} / {rng_('A', 'fbB1|730|lo')}; "
          f"NW lag 10 under P {rng_('P', 'nw10|730|up')} up, {rng_('P', 'nw10|730|lo')} down. The median fixed-b t at day 728 under P is {t('v7z', 'P', 't_last_q50'):.2f} (v7z) and {t('v7q', 'P', 't_last_q50'):.2f} (v7q).")
    if hi('P', 'fbB1|730|up') < 0.03 and lo_('P', 'fbB1|730|lo') > 0.04:
        b1 += " So the low upward size under P comes with a near-nominal or liberal downward size: the construction shifts and skews the t distribution, and run 2's reading 'the fixed-b test is very conservative where the differences are often zero' describes the sign-preserving construction, not the test."
    if lo_('C0', 'fbB1|730|up') >= 0.04 and hi('C0', 'fbB1|730|up') <= BANDU:
        b1 += " Under section 19's literal demeaning without snapping (C0) the fixed test is close to nominal upward."
    L.append(b1)
    L.append(f"- **Return harm bound at a zero return difference** (null stop rate within 730 days): P {t('v7z', 'P', 'harm_bound'):.3f} / {t('v7q', 'P', 'harm_bound'):.3f} / {t('V7', 'P', 'harm_bound'):.3f}, A {t('v7z', 'A', 'harm_bound'):.3f} / {t('v7q', 'A', 'harm_bound'):.3f} / {t('V7', 'A', 'harm_bound'):.3f}, C {t('v7z', 'C', 'harm_bound'):.3f} / {t('v7q', 'C', 'harm_bound'):.3f} / {t('V7', 'C', 'harm_bound'):.3f} (v7z / v7q / V7); lower-tail fixed-b sizes at 730 days under P: {t('v7z', 'P', 'fbB1|730|lo'):.3f} / {t('v7q', 'P', 'fbB1|730|lo'):.3f} / {t('V7', 'P', 'fbB1|730|lo'):.3f}.")
    gs = {cn: [t(nm, cn, 'gst_up') for nm in PAIRS] for cn in ('P', 'A', 'C', 'C0')}
    b3 = ('- **Fixed-b GST (tLD, no futility), null crossing upward (v7z / v7q / V7):** ' + '; '.join(f"{cn} {' / '.join(f'{v:.3f}' for v in gs[cn])}" for cn in ('P', 'A', 'C', 'C0'))
          + f"; look-1 crossings (t above {fix.get('bound1', 0) or 23.37:.1f} at day 28) for v7z: P {t('v7z', 'P', 'gst_look1_up'):.4f}, A {t('v7z', 'A', 'gst_look1_up'):.4f}, C {t('v7z', 'C', 'gst_look1_up'):.4f}, C0 {t('v7z', 'C0', 'gst_look1_up'):.4f}.")
    over = [f'{cn} ({nm})' for cn in ('P', 'A', 'C', 'C0') for nm, v in zip(PAIRS, gs[cn]) if v > BANDU]
    b3 += (' Above the 5% band: ' + ', '.join(over) + '.' if over else ' None of the four constructions puts it above the 5% band.')
    rat = max(max(v) for v in gs.values()) / max(min(min(v) for v in gs.values()), 1e-4)
    b3 += f" Across constructions the GST's null rate in the same bootstrap days varies by a factor of about {rat:.0f}."
    L.append(b3)
    L.append("- **What this means for the decisions.** No construction is a clean null for a zero-inflated paired difference: P skews it (and was chosen post hoc), A and C/C0 create artificial constant or same-sign stretches. The registered verdicts are P's; the verdict caveat under the verdict table shows which of them hold under the other two. A construction-free check (a block sign-flip null of the paired days, or worlds without zero days) would be the natural next step; the choice of null for D5b is open (A2) for the owner or architect.")
    return '\n'.join(L) + '\n'

def history_md(S, fix):
    R1, R2 = fix['R1'], fix['R2']; vA, v2, vP = verdicts(R1), verdicts(R2), verdicts(S)
    L = ['\n## Run history\n', 'Run 1 (active-day shift; superseded, D-D5-17) is kept in out/D5/run1/, run 2 (sign-preserving construction; the run the round-2 verifier checked) in out/D5/run2/ (with its code, SHA-256 as recorded there). The fix round reran every arm with the joint-world scale fixed (F2). Verdicts (decision rule met; D5.3 and D5.5 with the selected method):\n',
         '| entry | run 1 | run 2 | fix round (this file) |', '|---|---|---|---|']
    for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6'):
        L.append(f'| {e} | {vtxt(vA, e)} | {vtxt(v2, e)} | {vtxt(vP, e)} |')
    det = fix['det']
    L.append(f"\nReproduction check of the fix run against run 2 (same seeds): every arm whose code path did not change reproduces run 2 exactly: {det['all_unchanged_reproduce']} "
             f"(max abs difference over D5.1-D5.6, the return rule, the J_syn worlds, the alpha split, the floor history and the r* check: {max(det[k]['max'] for k in det if isinstance(det[k], dict) and k != 'OC_risk_J_pairs_changed'):.1e}). "
             f"The published-pair risk-rule rows changed (bug F2): max abs difference {det['OC_risk_J_pairs_changed']['max']:.3f}.\n")
    def g(d, *ks): return _g(d, *ks)
    L.append('Artifact indicators of run 1 against the fix round (null worlds):\n')
    L.append('| indicator | run 1 | fix round |\n|---|---|---|')
    for w in BOOT:
        L.append(f"| {w}: fixed-b GST (tLD) crossings at look 1 | {f4(g(R1, 'D5.5', 'worlds', w, 'tLD', 'look1'))} | {f4(g(S, 'D5.5', 'worlds', w, 'tLD', 'look1'))} |")
        L.append(f"| {w}: shipped mSPRT false pass within 730 | {f3(g(R1, 'D5.1', 'worlds', w, 'null', 'msprt20_fp730'))} | {f3(g(S, 'D5.1', 'worlds', w, 'null', 'msprt20_fp730'))} |")
        for pk in ('bet', 'hm', 'wr'):
            L.append(f"| {w}: {pk} false kill within 730 | {f3(g(R1, 'D5.3', 'worlds', w, pk + '|0', 'k730'))} | {f3(g(S, 'D5.3', 'worlds', w, pk + '|0', 'k730'))} |")
    return '\n'.join(L) + '\n'

def extra_deviations_md(S, out):
    inp = out['log']['inputs']; cc = inp.get('constructions')
    if not cc: return ''
    L = []
    A = L.append
    A('- **D-D5-18 Bug F2 (found by the round-2 verifier): the planted IR on d_t in the published-pair joint worlds was scaled by the wrong SD; all arms rerun (2.14).** joint_world planted d at IR x SD / sqrt(365) with the SD of the raw d (v7z %.6f, v7q %.6f, V7 %.6f), but the world draws from the sign-preserving demeaned d, whose SD is %.2e, %.2e and %.6f. So c = mu / mean|d| was %s at IR 1 / 2 / 3 instead of %s, every non-zero day became positive, and J_v7z and J_v7q showed the same promotion rate at IR 1, 2 and 3. Fixed (joint_world scales by the world\'s own SD, sd_d_w; d5b_plan has no default worlds any more). Every arm of every D5 entry was rerun once under new keys (kind variant, counted, note fix round); arms whose code path did not change reproduce run 2 exactly (Run history). Even with the right scale the proportional plant saturates (c >= 1) at IR 2 and 3 in all three pair worlds, so those rows stay uninformative (A1).'
      % (inp['pairs']['v7z']['sd_d'], inp['pairs']['v7q']['sd_d'], inp['pairs']['V7']['sd_d'], inp['pairs']['v7z']['sd_d_w'], inp['pairs']['v7q']['sd_d_w'], inp['pairs']['V7']['sd_d_w'],
         '; '.join(f"{nm} {'/'.join(f'{v:.1f}' for v in irvals(cc[nm]['c_d_P_run2']))}" for nm in PAIRS), '; '.join(f"{nm} {'/'.join(f'{v:.2f}' for v in irvals(cc[nm]['c_d_P_fixed']))}" for nm in PAIRS)))
    A('- **D-D5-19 The 143 loop rules are not among D5\'s worlds.** Section 19\'s preamble lists "the 143 loop rules where D6.2 can rebuild them" among the published series for the null worlds of D5 and D6. D5 does not use them: the rebuild is D6.2\'s (batch D6 ported goal_research/self_loop/scripts/e2_loop.py and rebuilt them at 1,000 USD), which did not exist when D5\'s worlds and decision worlds were fixed (both batches run after L), and D5\'s questions concern one family against its twin, for which the three candidate-minus-V7ns series are the direct analogues. Adding them after D5\'s results were read would be a new, post-hoc analysis, so it is not done here. Consequence: D5\'s real-series evidence rests on three series with 57-70% zero days; the loop rules\' excess series (zero share 0.18 in D6.2) have a different structure that D5 does not cover.')
    xr = ', '.join(f"{nm} {inp['pairs'][nm]['sd_w'] / inp['pairs'][nm]['sd']:.4f}" for nm in PAIRS)
    A(f'- **D-D5-20 Null-construction sensitivity (fix round F1; post hoc, counted).** The round-2 verifier showed that the decision-world numbers depend on how the published series is made mean-zero (sign-preserving, chosen after run 1; run 1\'s active shift; section 19\'s literal constant demeaning) and that RESULTS_D5.md did not say so. The fix round adds the literal construction C (and C0, tails only) on the same bootstrap days, all arms rerun under it (worlds bsC_, JC_) and a two-sided tails table for P, A, C and C0, registered as one counted variant per entry (note: null-construction sensitivity; status ran, no pass or fail). It selects nothing and changes no registered verdict; the verdicts are reported per construction beside the verdict table, and D5.3\'s choice is marked for review. Section "Null-construction sensitivity".')
    A(f'- **D-D5-21 IR scale on the x side.** Single bootstrap worlds, the J_ x side and the lib.synthetic() worlds scale the planted IR by the raw published series\' SD; the SD of the sign-preserving world differs from it by a factor {xr} (x), and the lib.synthetic() d by 1.005, so the planted IR there is within 0.6% of nominal. Not rerun (immaterial at Monte Carlo precision); only d in the published-pair joint worlds was materially wrong (D-D5-18).')
    return '\n'.join(L)

def addendum_md(S, out):
    fix = out['fix']; T = fix['tails']; sel = S['OC']['boundary']; R = S['OC']['risk']
    def rr(w, IR, dx, k): return R[w][f'{sel}|0.05|{IR}|{dx}'][k]
    jsyn = [w for w in JOINT if w.startswith('J_syn')]; jp = ('J_v7z', 'J_v7q', 'J_V7')
    share = lambda w, IR, dx: rr(w, IR, dx, 'i_crossed_not_promoted') / max(rr(w, IR, dx, 'i_crossed'), 1e-12)
    rng_ = lambda vals, fmt='{:.3f}': f"{fmt.format(min(vals))}-{fmt.format(max(vals))}"
    s0 = [share(w, IR, 0.0) for w in jsyn for IR in (2, 3)]; s1 = [share(w, IR, -0.01) for w in jsyn for IR in (2, 3)]
    a0 = [rr(w, IR, 0.0, 'i_crossed_not_promoted') for w in jsyn for IR in (2, 3)]; a1 = [rr(w, IR, -0.01, 'i_crossed_not_promoted') for w in jsyn for IR in (2, 3)]
    hs_null = [rr(w, 0, 0.0, 'harm_stop') for w in jsyn]; hs_eff = [rr(w, IR, 0.0, 'harm_stop') for w in jsyn for IR in (1, 2, 3)]
    hs_pair = [rr(w, IR, 0.0, 'harm_stop') for w in jp for IR in (0, 1)]
    cc = out['log']['inputs']['constructions']
    L = ['\n## Addendum (written after run 2; corrected in the fix round)\n',
         'Read together with the verdict table and the null-construction sensitivity. A1, A4 and A6 were corrected in the fix round (round-2 verifier); the others are run 2\'s text with the fix round\'s numbers where they changed.\n']
    pr = '; '.join(f"{w} " + '/'.join(f3(rr(w, IR, 0.0, 'promote730')) for IR in (0, 1, 2, 3)) for w in jp)
    L.append(f"- **A1 (corrected). The risk-rule rows of the published-pair joint worlds are informative at IR 0 and 1 only.** Run 2 put their degeneracy down to the sign-preserving construction alone; the round-2 verifier found the larger cause, bug F2 (D-D5-18): the IR on d was scaled by the raw d's SD, about 61x the world's for v7z and v7q, so c = mu / mean|d| was about 32-96 and every non-zero day became positive (hence J_v7z 0.418 at IR 1, 2 and 3 alike). With the fix, c = " + '; '.join(f"{nm} {'/'.join(f'{v:.2f}' for v in irvals(cc[nm]['c_d_P_fixed']))}" for nm in PAIRS) + " at IR 1 / 2 / 3: the proportional plant still saturates whenever c >= 1, i.e. at IR 2 and 3 in all three worlds (no negative day of d is left), so those rows remain uninformative. The construction adds to it: d of v7z and v7q is nearly one-signed by mass (|mean d| / mean|d| 0.986), so the sign-preserving null shrinks its positive days by 98.6% and its SD falls to 1.6% of the raw SD. Fix-round rows, promoted within 730 days at IR 0 / 1 / 2 / 3 (return difference 0): " + pr + f". Informative risk-rule numbers remain those of the lib.synthetic() joint worlds (J_syn): promoted within 730 days {', '.join(f3(rr(w, 0, 0.0, 'promote730')) for w in jsyn)} under the null, {', '.join(f3(rr(w, 2, 0.0, 'promote730')) for w in jsyn)} at IR 2 and {', '.join(f3(rr(w, 3, 0.0, 'promote730')) for w in jsyn)} at IR 3 (rho 0.3 / 0.6 / 0.9). The x side of the pair worlds is not affected.")
    L.append('- **A2. Open point for D5b (to settle before D5b runs and before any family\'s vault record is hashed).** Section 19 has D5b use "D5\'s null and planted worlds". For the d_t side of a real risk family none of the constructions D5 tried gives a clean null (sensitivity section): constant demeaning makes constant windows, run 1\'s shift makes artificial runs on dust days, and the sign-preserving rescaling is degenerate for a one-signed d and skews x. Candidates: a block sign-flip (exchangeability) null for the paired days, or D5\'s synthetic correlated worlds only; in any case the planted effect must be scaled by the world\'s own SD (F2) and a proportional plant must keep c < 1. Which one D5b uses is an owner or architect decision; if it departs from "D5\'s worlds", it should be written as an amendment. b_D5.d5b_plan no longer has default worlds.')
    L.append(f"- **A3. The return harm bound of 2.10 stops many families that are not harmful.** With the return difference at zero, the harm bound (a one-sided 95% upper bound read at every look, not alpha-spent) stops {rng_(hs_null)} of risk-family runs within 730 days in the J_syn worlds under the d-null and {rng_(hs_eff)} when d_t carries a real effect (the families then run longer). In the published-pair worlds it is {rng_(hs_pair)} at IR 0-1 (x side, sign-preserving). Its null rate depends on the construction: in the bootstrap x worlds it is {T['v7z']['P']['harm_bound']:.3f} / {T['v7q']['P']['harm_bound']:.3f} / {T['V7']['P']['harm_bound']:.3f} under P and {T['v7z']['C']['harm_bound']:.3f} / {T['v7q']['C']['harm_bound']:.3f} / {T['V7']['C']['harm_bound']:.3f} under C (v7z / v7q / V7). D5b's \"probability of a false harm stop at a zero return difference\" will be of this size.")
    L.append(f"- **A4 (corrected). Condition (ii) is close to a coin flip at a zero return difference.** The annualized SE of the mean return difference over 1-2 years is about 20 points or more, so the point estimate is at or above -1 point only about half the time. In the J_syn worlds at IR 2-3, {rng_([100 * v for v in s0], '{:.0f}')}% of the runs whose d_t test crosses are not promoted with the return difference at 0, and {rng_([100 * v for v in s1], '{:.0f}')}% at -1 point a year (because of (ii), the calendar floor, the harm bound or a kill; the causes are not decomposed here; as shares of all runs: {rng_(a0)} and {rng_(a1)}; run 2 printed these shares of all runs as if they were shares of the crossing runs).")
    L.append('- **A5. The calendar floor\'s volatility condition rarely binds.** It bound in 1-3% of simulated runs; in market history 0.7% of 2014-2023 start days had no top-decile RV day within 196 days (7.9% of 2023 starts, none earlier). D-D5-7 (d) is corrected accordingly.')
    d51 = S['D5.1']['worlds']; d54 = S['D5.4']['worlds']
    c0u, cg, ag = T['v7z']['C0']['fbB1|730|up'], T['v7z']['C']['gst_up'], T['v7z']['A']['gst_up']
    lit = f"under section 19's literal demeaning the v7z fixed test has {c0u:.3f} upward without snapping (C0) and the GST {cg:.3f} upward with snapping (C)" + (', oversized, mostly from early looks on near-constant windows (table S2)' if cg > BANDU else '')
    L.append(f"- **A6 (corrected). What the failed decision rules mean.** PREREG names no automatic switch for D5.1, D5.4 or D5.5, so 2.10 stays as written: GST, LD-OBF spending in information time, fixed-b HAC, with the t-based boundaries (tLD) as the form used. Evidence an amendment would rest on (owner or architect, before the first family's vault record is hashed, 2.10), each with its dependence on the null construction: (a) under the registered sign-preserving construction the fixed-b GST's upward false pass in the v7z and v7q worlds is {f3(S['D5.5']['worlds']['bs_v7z']['tLD']['overall'])} and {f3(S['D5.5']['worlds']['bs_v7q']['tLD']['overall'])} ({f3(S['D5.5']['worlds']['bs_V7']['tLD']['overall'])} for V7) and it fails the spending band; **this is construction-dependent and is not evidence that the test is conservative**: the same construction gives harm-direction (lower-tail) fixed-b sizes of {T['v7z']['P']['fbB1|730|lo']:.3f} / {T['v7q']['P']['fbB1|730|lo']:.3f} / {T['V7']['P']['fbB1|730|lo']:.3f} at 730 days, {lit}, and run 1's shift gives a GST rate of {ag:.3f} (table S2). Newey-West (lag 10) has more power than fixed-b in every world of table D5.4 (at 365 days, IR 1: {f3(d54['bs_v7z']['fix365|nw10|IR1'])} vs {f3(d54['bs_v7z']['fix365|fbB1|IR1'])} in v7z; in iid {f3(d54['iid']['fix365|nw10|IR1'])} vs {f3(d54['iid']['fix365|fbB1|IR1'])}), at a size cost that also depends on the construction (table S2). Under P the size-adjusted mSPRT beats the GST at IR 2-3 in v7z and v7q (by {abs(d51['bs_v7z']['IR2']['diff730']):.2f}-{abs(d51['bs_v7z']['IR3']['diff730']):.2f} in v7z), and in the iid world at IR 3 the GST - size-adjusted mSPRT difference is {d51['iid']['IR3']['diff730']:+.3f} (SE {d51['iid']['IR3']['diff730_se']:.3f}){', beyond two SE: it would fail D5.1' + chr(39) + 's power condition if iid, a world that needs no construction, were a decision world' if d51['iid']['IR3']['diff730'] < -2 * d51['iid']['IR3']['diff730_se'] else ''}. (b) In the V7 world under P the shipped mSPRT is invalid (false pass {f3(d51['bs_V7']['null']['msprt20_fp730'])} within 730 days), as are iid-variance tests; under A and C see table S3. (c) In iid, t(3), GARCH and AR(0.2) worlds, which have no zero days and need no construction, the t-based LD-OBF boundaries are valid in size and spending.")
    L.append('- **A7. Why the V7 world is hard for every mean test.** V7 - V7ns has interest-only days: 77% of its non-zero days are positive, in runs of up to 75 days. The sign-preserving null keeps these runs (it also flips the sign of V7\'s skewness, S1); the literal construction snaps them to 0 as dust. iid-variance tests and the plug-in mSPRT over-reject there under P; HAC, weekly sums and fixed-b do not.')
    L.append(f"- **A8. D5.2's ban rests on one world and one construction.** The iid-variance false pass exceeds 5% only in the V7 world under P (GST {f3(S['D5.2']['worlds']['bs_V7']['gst730|iid'])}, mSPRT {f3(S['D5.2']['worlds']['bs_V7']['ms20_730|iid'])}), while Newey-West and weekly sums stay at or below 5% in all three published-series worlds. That meets the pre-registered rule; its verdict under the other constructions is in the verdict caveat. In the v7z and v7q worlds iid variance is conservative upward under P, not liberal.")
    return '\n'.join(L) + '\n'

def verification_md(S, out):
    fix = out['fix']; det = fix['det']; T = fix['tails']
    vA, vC, vP = verdicts(fix['R1']), verdicts(fix['SC']), verdicts(S)
    L = ['\n## Verification log\n', 'Round 2 (adversarial verifier, 2026-12-16): each issue and its outcome in the fix round.\n',
         '| # | severity | issue | outcome |', '|---|---|---|---|',
         f"| 1 | serious | The published-series decision worlds depend on the null construction, which was chosen after run 1's results had been read (D-D5-17) and departs from section 19; prop_demean's docstring and D-D5-2 claimed it keeps every structural feature (it doubles the skewness of x for v7z and v7q and flips V7's); the 'fixed-b very conservative' finding and A6(a) rested on it; D5.3's verdict flipped between constructions; no sensitivity analysis. | Fixed (disclosure; registered arms unchanged): section 'Null-construction sensitivity' with S1 moments, S2 two-sided sizes for P, A, C and C0, S3 decision-relevant numbers for A, C and P (C = section 19's literal construction, all arms rerun on the same bootstrap days as counted variants); verdicts per construction beside the verdict table (D5.3: A {vtxt(vA, 'D5.3')}, C {vtxt(vC, 'D5.3')}, P {vtxt(vP, 'D5.3')}); prop_demean docstring and D-D5-2 corrected; A6(a) and the run-2 'very conservative' reading restated as construction-dependent with the lower-tail (harm-side) sizes; D5.3's adoption of bet marked for owner or architect review before D5b and before any vault record is hashed (verdict caveat, D5_choices.json key review); D-D5-20. |",
         f"| 2 | minor | Bug: joint_world planted the IR on d with the raw d's SD instead of the world's (about 61x for v7z and v7q); A1's diagnosis incomplete; d5b_plan defaulted to these worlds. | Fixed: joint_world scales by sd_d_w (the world's own SD); every arm rerun as a counted variant (2.14); unchanged arms reproduce run 2 exactly ({det['all_unchanged_reproduce']}); A1 corrected (the bug plus saturation whenever c >= 1, i.e. IR 2-3 in all three pair worlds); d5b_plan has no default worlds; D-D5-18. |",
         '| 3 | minor | A4: "28-38% of crossing runs are not promoted" were shares of all runs. | Fixed: A4 now gives the share of crossing runs (computed from the fix-round rows) and labels the shares of all runs. |',
         '| 4 | minor | The proportional plant reshapes the alternative; its strength (c) was not stated. | Fixed: c per world and IR in the D5.1 power table, beside the D5.4 table, in table S1 and in D-D5-2; the saturation at c >= 1 is stated. |',
         '| 5 | minor | Section 19\'s 143 loop rules are not used by D5 and not mentioned. | Fixed: deviation D-D5-19 (not rebuilt by D5; the rebuild is D6.2\'s; adding them now would be post hoc). |',
         '| 6 | minor (record) | Blinding slip D-D5-13, r* unchecked against the typeset equation (D-D5-6), aborted attempt counted (D-D5-16). | No change beyond what was disclosed; r* is still unchecked against the paper (arxiv.org is not an allowed host). D-D5-13 gains the fix round\'s development note. |',
         f"| 7 | none | Verification summary (hashes, slicing, verdict booleans, key numbers reproduce independently). | Nothing to fix. The fix run reproduces run 2 exactly for every unchanged arm, and the tails table's P rows reproduce the registered fixed-test numbers (max abs difference {fix['tails_check']['max_abs_diff']:.1e}). |"]
    return '\n'.join(L) + '\n'

def records_md2(out, REG):
    L = ['\n## Trial records (2.9)\n', 'out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault), every line of batch D5 (the aborted attempt, run 1, run 2 and the fix round):\n',
         '| t | kind | family | name | status | key (first 16) | n | note |', '|---|---|---|---|---|---|---|---|']
    keys = []
    for r in REG.T.rows():
        if 'batch D5 (forward-test machinery A)' in r.get('name', ''):
            L.append(f"| {r['t']} | {r['kind']} | {r['family']} | {r['name'][:95]} | {r['status']} | {r['key'][:16]} | {r.get('n', '')} | {str(r.get('note') or '')[:160].replace('|', '/')} |")
            if r['key'] not in keys: keys.append(r['key'])
    L.append(f"\nCounted in family `deterministic`: {len(keys)} trials (distinct keys), 7 per attempt (one per D5 entry D5.1-D5.6 and one for the 2.10 operating characteristics, D5-OC): the aborted attempt (archived, D-D5-16), run 1 (superseded, D-D5-17), run 2 (kind variant, note rerun), the fix-round rerun after bug F2 (kind variant, D-D5-18) and the fix-round null-construction sensitivity (kind variant, status ran only, D-D5-20). No vault_open (S3 is not read). D5b registers one trial per family when it runs (not now).\n")
    L.append('## Files\n')
    L.append('- research_V0.11/b_D5.py (worlds, statistics, boundaries, e-processes, registration; the fix round: `python3 b_D5.py fix`; d5b_plan stub), research_V0.11/b_D5_report.py (summaries, decision rules, this file)')
    L.append('- out/D5/D5.json (every number above and per-look detail; key fix_round: the construction sensitivity, the tails table, the reproduction check), out/D5/D5_choices.json (the methods D5b and the vault specs use, with the review flags), out/D5/RESULTS_D5.md')
    L.append('- out/D5/run1/ (run 1) and out/D5/run2/ (run 2, with its code in run2/code/: b_D5.py f444d1b34b8d67b8, b_D5_report.py 3bd262e0e803778c), both kept unchanged')
    L.append('- cache/D5_snapshot/seqtest.py and seqtest.sha256 (read-only copy of app/seqtest.py; not committed, like cache/)')
    L.append(f"- code SHA-256 at the fix run: {jd(out['log'].get('code_sha256', {}))}")
    return '\n'.join(L) + '\n'

def report_fix(out, register=True, outdir=None):
    """the fix round's summaries, register updates and outputs (F1 sensitivity, F2 rerun, verification log)"""
    outdir = outdir or D.OUTD; os.makedirs(outdir, exist_ok=True)
    S = summarize(out); S['prior_check'] = prior_check()
    res = out['results']; log = out['log']; REG = out['REG']
    resC = dict(res)
    for nm in PAIRS: resC[f'bs_{nm}'] = res[f'bsC_{nm}']; resC[f'J_{nm}'] = res[f'JC_{nm}']
    SC = summarize(dict(out, results=resC))
    R1 = json.load(open(os.path.join(D.OUTD, 'run1', 'D5_run1.json')))['summary']
    R2 = json.load(open(os.path.join(D.OUTD, 'run2', 'D5_run2.json')))['summary']
    T = tails_summary(res)
    dd = 0.
    for nm in PAIRS:
        for n in (365, 730):
            for k, kk in (('fbB1', 'fbB1'), ('nw10', 'nw10')):
                dd = max(dd, abs(T[nm]['P'][f'{k}|{n}|up'] - S['D5.4']['worlds'][f'bs_{nm}'][f'fix{n}|{kk}|fp']))
    fix = dict(SC=SC, R1=R1, R2=R2, tails=T, det=determinism(S, R2), tails_check=dict(max_abs_diff=dd), bound1=float(out['P']['bounds'][('fbB1', 'L26', 'tLD')][D.ALPHA][0]))
    out['fix'] = fix
    vA, vC, vP = verdicts(R1), verdicts(SC), verdicts(S)
    old = json.load(open(os.path.join(D.OUTD, 'run2', 'D5_choices_run2.json')))
    choices = dict(
        written=time.strftime('%Y-%m-%d %H:%M:%S'), prereg_sha256=log['prereg_sha256'],
        boundary_method=S['D5.5']['selected'], boundary_note=S['D5.5']['note'], boundary_valid=S['D5.5']['valid'],
        variance='fixed-b HAC, Bartlett, b = 0.1 (2.8)' + ('' if S['D5.4']['passed'] else ' -- D5.4 did not confirm it; see RESULTS_D5.md'),
        harm_eprocess={'bet': 'betting e-process (B_t = 6 x running SD, aGRAPA bet, kill at e >= 20 from day 28)', 'wr': 'Wang-Ramdas scale-invariant t e-process (c = 100, kill at e >= 20 from day 28)'}[S['D5.3']['selected']],
        harm_eprocess_id=S['D5.3']['selected'], iid_variance_banned_in_research=S['D5.2']['passed'], rstar_adopted=S['D5.6']['passed'],
        rstar=S['D5.6']['rstar'], futility=old['futility'], calendar_floor=old['calendar_floor'], return_harm_bound=old['return_harm_bound'], alpha_split=old['alpha_split'],
        boundaries_t_scale={f'{a}': out['P']['bounds'][('fbB1', 'L26', S['D5.5']['selected'])][a].tolist() for a in D.ALPHAS},
        looks_days=D.LOOKS26.tolist(), worlds=old['worlds'],
        review=dict(
            status='owner or architect review needed before D5b runs and before any family vault record is hashed (round-2 verification, fix round)',
            harm_eprocess=f"D5.3's choice ({S['D5.3']['selected']}) rests on the post-hoc sign-preserving null construction: run 1's construction selected {vA['D5.3']['selected']}, section 19's literal construction selects {vC['D5.3']['selected']} (RESULTS_D5.md, null-construction sensitivity); 2.10's fallback is the Wang-Ramdas t e-process",
            verdicts_by_construction=dict(A_run1=vA, C_literal=vC, P_registered=vP),
            construction_dependence='every published-series decision world depends on the null construction (sign-preserving P, chosen after run 1; run-1 active shift A; literal constant demeaning C); sizes range by an order of magnitude (table S2)',
            d5b_worlds='open (A2): published-pair joint worlds are informative at IR 0-1 only (saturation c >= 1 at IR 2-3); planted effects must be scaled by the world\'s own SD (F2)'),
        addendum_after_run=dict(old.get('addendum_after_run', {}),
            risk_rule_worlds='published-pair joint worlds (J_v7z, J_v7q, J_V7): run 2 rows were wrong (bug F2, IR scaled by the raw d SD); fixed in the fix round; with the fix they are informative at IR 0-1 only (the proportional plant saturates at c >= 1, IR 2-3); use J_syn or a block sign-flip null for d (owner/architect decision before D5b; an amendment if it departs from D5 worlds)',
            failed_rules_consequence='D5.1, D5.4 and D5.5 failed; PREREG names no automatic switch; 2.10 stays as written (GST, LD-OBF, fixed-b) with tLD boundaries; the published-world evidence for a switch is construction-dependent (RESULTS_D5.md A6); any change needs an amendment before the first family vault record is hashed',
            world_construction='x: sign-preserving demeaning x - mean |x| / mean|x| and planting mu |x| / mean|x| (D-D5-2, D-D5-17); not shape-preserving (skewness changes) and chosen post hoc; sensitivity to section 19 literal construction in RESULTS_D5.md'))
    md = render(S, out, choices) + sensitivity_md(S, fix, log['inputs']) + history_md(S, fix) + deviations_md(S, out) + addendum_md(S, out) + verification_md(S, out)
    fix_json = dict(SC=SC, tails=T, determinism=fix['det'], tails_check=fix['tails_check'], verdicts=dict(A_run1=vA, C_literal=vC, P_registered=vP),
                    constructions=log['inputs']['constructions'], keys=out['keys'], sens_keys=out['skeys'],
                    note='F1 null-construction sensitivity (post hoc, selects nothing) and F2 rerun; see RESULTS_D5.md, Verification log')
    json.dump(choices, open(os.path.join(outdir, 'D5_choices.json'), 'w'), indent=1, default=_conv)
    json.dump(dict(summary=S, log=log, fix_round=fix_json), open(os.path.join(outdir, 'D5.json'), 'w'), indent=1, default=_conv)
    open(os.path.join(outdir, 'RESULTS_D5.md'), 'w').write(md)
    if register:
        keys, skeys = out['keys'], out['skeys']
        for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6'):
            REG.update(keys[e], 'ran', n=D.R_RUNS)
            REG.update(keys[e], 'passed' if S[e]['passed'] else 'failed', n=D.R_RUNS, note=json.dumps(dict(decision=S[e].get('decision', S[e].get('valid')), selected=S[e].get('selected')), default=_conv)[:900])
        REG.update(keys['D5-OC'], 'ran', n=D.R_RUNS, note='operating characteristics of the 2.10 promotion rules (fix round, F2 fixed); no decision rule')
        for e in ('D5.1', 'D5.2', 'D5.3', 'D5.4', 'D5.5', 'D5.6'):
            REG.update(skeys[e], 'ran', n=D.R_RUNS, note=('sensitivity only, selects nothing; under the literal construction C: ' + json.dumps(dict(rule_met=SC[e]['passed'], selected=SC[e].get('selected')), default=_conv))[:900])
        REG.update(skeys['D5-OC'], 'ran', n=D.R_RUNS, note='sensitivity only, selects nothing; OC rows under the literal construction C (JC_ worlds)')
    md += records_md2(out, REG)
    open(os.path.join(outdir, 'RESULTS_D5.md'), 'w').write(md)
    print('written', outdir, flush=True)
    return S
