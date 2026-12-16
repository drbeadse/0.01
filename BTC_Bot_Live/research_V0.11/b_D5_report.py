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
    A('- **D-D5-2 Structural zero days: demeaning and planting in proportion to each day\'s magnitude.** The published difference series are exactly 0 on %.0f%%, %.0f%% and %.0f%% of days (v7z, v7q, V7 minus V7ns: identical positions), and about 47%% of 28-day windows of v7z - V7ns are all zero. Demeaning every day by the same amount (as lib.synthetic does) turns those days into a constant, and a constant drift on every day turns all-zero windows into constant windows, where every variance-based test divides by ~0 and passes or fails by arithmetic. D5 therefore demeans as x - mean(x) |x| / mean|x| (zero days stay 0, no day changes sign; up- and down-days are rescaled by 1 -+ |mean| / mean|x| = %.3f, %.3f, %.3f) and plants the drift as mu |x| / mean|x| (expected daily drift = the IR x SD / sqrt(365) of section 19; a family can differ from its twin only on days its positions differ, and by as much as they differ). Section 19 says "a constant drift": this is the deviation. Synthetic worlds (iid, t3, GARCH, AR) have no zero days and get the constant drift as written; the lib.synthetic() worlds (joint and multi-family) are planted in proportion too (their mean |x| measured on each chunk of 2,500 x 730 values). Run 1 used active-day shifts instead (D-D5-17).'
      % (100 * pr['v7z']['zero_share'], 100 * pr['v7q']['zero_share'], 100 * pr['V7']['zero_share'], pr['v7z']['demean_ratio'], pr['v7q']['demean_ratio'], pr['V7']['demean_ratio']))
    A('- **D-D5-3 Identical days.** |r_a - r_b| < 1e-9 is set to exactly 0 in x and d: the engine value series carry float noise down to 1e-16 (and d down to 1e-21).')
    A('- **D-D5-4 Zero-variance looks.** A look or fixed test whose variance estimate is <= 1e-18 is uninformative (t = 0); lib.fixedb_t would divide by 1e-300. The mSPRT keeps seqtest\'s floor (v >= 1e-10).')
    A('- **D-D5-5 Vectorized statistics.** The variance estimators, fixed-b and Newey-West t, the mSPRT, the e-processes and the GST are re-implemented in b_D5.py for 10,000 x 730-day paths (the procedures are the object of study); before the run they were checked against lib\'s guarded fixedb_t (Bartlett b = 0.1) and newey_west (called with D5.4\'s registered key), lib_stats.lrv (the other kernels: lib.fixedb_t with them would write new simulated tables into batch L\'s cache/fixedb_cv.json) and seqtest.judge (max abs diff of t %.1e).' % log['validation']['vectorized_t_vs_lib_max_abs_diff'])
    A('- **D-D5-6 r* not checked against the typeset equation.** arxiv.org is not an allowed host, so Johari et al. eq. (12) could not be read here; r* uses the methodology note\'s reading, gamma*^2 = tau^2 Phi(-b) / (phi(b)/b - Phi(-b)), b = sqrt(2 log(1/alpha) / (M tau^2)), tau = 0.1 a day: r* = %.4f (M = 365), %.4f (M = 730), as the note\'s 0.165 and 0.13. A numerical plausibility check is printed in D5.6. D5.6\'s result is conditional on this reading; the check against the paper is open.' % (inp['rstar'][365]['r'], inp['rstar'][730]['r']))
    A('- **D-D5-7 Operational readings fixed before the run** (PREREG leaves them open): (a) looks: a family starting on a grid date looks at days 28, 56, ..., 728 (26 looks, information time n/728; final look day 728, the last grid date in the box); the 365-day design has 13 looks; a start 14 days before a grid date (looks 14..714) is a reported sensitivity. (b) "futility when conditional power < 10%% at any look from the 13th": conditional power under the current trend (Lan-Wittes B-value, with the final boundary of the method in use) < 10%% at looks 13-25 of 26 (7-12 of 13); boundaries are computed non-binding. (c) t-based boundaries: each LD-OBF z boundary is mapped to the same marginal tail of the exact finite-n null distribution of the fixed-b t under iid normal data (t = Z / sqrt(Q_n), Z independent of Q_n; 40,000 draws of Q_n per look); Student t for the iid t (n - 1 df) and weekly sums (weeks - 1 df); zCal: OBF shape c sqrt(K/k), c from 20,000 independent iid-normal paths. (d) calendar floor: look >= 7 (day 196); 2027-06-27 is implied for any family starting on or after 2026-12-13; "a top-decile realized-volatility episode" = at least one day with sigma_RV5 above its 2014-01-01..2025-12-08 90th percentile (%.5f) inside the window up to the look (bootstrap worlds: the day\'s RV resampled with the day; synthetic worlds: an independent stationary bootstrap of sigma_RV5). With this whole-sample threshold the floor binds rarely in the bootstrap worlds but often after calm starts in later years (market history in the OC section); whether the vault spec should use a trailing threshold is an open point for the owner, not decided here. (e) a crossing of (i) at a look where (ii) or the floor fails does not stop the family; it can be promoted at a later look where all hold; a stop (e-process kill, harm bound, futility) on the day of an eligible promotion wins. (f) the return harm bound uses the KV value 1.866 (lib) at every look from the first; the e-process kill on the return difference is applied in the full rule as well, although 2.10\'s power statement lists only futility, floor and harm bound (its share is printed separately). (g) tolerances and decision readings: see the docstring of b_D5_report.py (5%% = at or below 0.0543; D5.5 band = exact binomial band of alpha*(t_k), simultaneous 95%%, Bonferroni over 26 looks; D5.1 "at equal size" = the mSPRT threshold set per null world so that its false pass equals the GST\'s, "power >=" within two paired MC SE; D5.3 "at least as fast" = median day to kill censored at 731 <= the mSPRT\'s at IR -1, -2, -3; D5.6 gain = mean over (world x direction) cells of the ratio of summed power at IR 1-3, minus 1). (h) decision worlds: D5.1, D5.2, D5.4 the three published-series bootstraps; D5.3 GARCH and the bootstraps; D5.5 iid, t(3) and the bootstraps; D5.6 iid, t(3), GARCH and the bootstraps.' % inp['rv_q90'])
    A('- **D-D5-8 Betting e-process with an unknown scale.** C4 clipped at +-6 known SDs; the vault does not know the SD, so D5\'s betting e-process uses B_t = 6 x the running SD of the past raw values (burn-in 10 days), clips y_t to [-B_t, B_t] and caps the bet at 0.5 / B_t (wealth stays positive). The C4 known-SD version is reported in the synthetic worlds (betor). Symmetric clipping keeps the null mean only for conditionally symmetric data; D5.3\'s validity check on the real series is what tests it.')
    aa = inp['aa']
    A('- **D-D5-9 A/A placebo (methodology-H16V) construction.** V7ns reconstructed as exposure_t x BTC return_t (the hold series of batch L; correlation %.4f with the engine\'s V7ns returns); placebo = the same with each exposure change delayed one day with probability 1/2 (%d draws); kappa = VR(28) of the demeaned placebo difference, pooled (%.3f). A/A variance = kappa x the iid variance.' % (aa['corr_reconstruction'], aa['draws'], aa['kappa']))
    A('- **D-D5-10 Wang-Ramdas e-process.** The closed-form scale-invariant normal mixture (Lai), prior delta ~ N(0, 1/c), c = 1/0.1^2 = 100, two-sided mixture with the harm-sign condition (as seqtest\'s mSPRT uses m > 0); a one-sided prior was not implemented.')
    A('- **D-D5-11 Fixed-horizon critical values.** Bartlett: the KV polynomial of lib (b = 0.1: 1.866, b = 0.2: 2.092). QS: lib simulates a limit that is not in batch L\'s cache, so D5 simulated it itself (n = 1,000, 40,000 draws) instead of letting lib write into that cache. Exact finite-n values are in out/D5/D5.json.')
    A('- **D-D5-12 Alpha split across families.** Reported only (no D5 decision rule names it); no futility and no floor, so the FWER printed is an upper bound for the full rule.')
    A('- **D-D5-13 Development and blinding (2.13).** The code was developed on synthetic series in throw-away registers (lib.temp_register) at 500-1,000 runs. The code paths of the published-series worlds were exercised at 1,000 runs in a throw-away register; only array shapes, timing and the synthetic-world rows were looked at. One display artifact found there (the spending band used 10,000 as the run count) was fixed before the run. In the last development check (after the recursion fix of D-D5-16, with every method frozen), the trial-record section of the throw-away output printed the development run\'s decision notes (1,000 runs), which include pass or fail of the decision rules in the published-series worlds: an unintended interim look, disclosed here. Nothing in any world, test, boundary or decision rule was changed after it (the only later edit before run 1 is this sentence). After run 1, whose results were read in full, one change was made: the world-construction bug fix of D-D5-17 (2.14), with every arm rerun.')
    A('- **D-D5-14 D5b not run.** D5b is a post-B step (section 19, 2.10); b_D5.d5b_plan is a stub that refuses to run. Open point for D5b: 2.10 names the family\'s in-sample mean d_t and annualized return difference as inputs; whether the worlds\' noise is used as is or rescaled to the family\'s own in-sample SD must be fixed before D5b runs (the power depends on it).')
    A('- **D-D5-15 Sample.** Worlds use S1 + S2 (2014-01-01..2025-12-08) at 85 USD, cex0; S3 is not read (no vault_open). The 85 USD paths start in 2014 (D-L18); the difference series are scale-free except for the minimum order. D5 produces no crash result, so the L.1 borderline set is not needed here.')
    A('- **D-D5-16 Aborted first attempt.** The first registered run was stopped by this batch after 2 of 19 worlds (iid, t3; nothing printed but timings) when the pre-run validation showed the LD-OBF recursion slightly conservative (known-variance overall 0.0486 with 200,000 paths; 0.0494 with 4,000,000): the tail mass was a rectangle sum, which put every cut about half a grid cell too high. Fixed to a trapezoid sum (4,000,000-path check: 0.0499, SE 0.0001) and rerun under new keys; the 7 keys of the aborted attempt are closed as archived in out/trials.jsonl and stay counted (2.9).')
    A('- **D-D5-17 World-construction bug found after run 1; all arms rerun (2.14).** Run 1 (complete, registered, every arm) demeaned the published difference series by subtracting the mean from the active (non-zero) days only and planted the drift as a constant on active days. 11-14%% of the active days of v7z and v7q minus V7ns, and 26%% of V7\'s, are dust-level (|x| < 1e-5: float residue, or V7\'s interest-only days), in runs of up to 8-10 (75 for V7) days; the constant shift (+5.4e-4, +4.0e-4 and -2.8e-4 a day) turned each such run into an artificial constant same-sign run. The symptom was unambiguous: in the v7z and v7q nulls the fixed-b GST crossed its first-look boundary (t > 23 at 28 days) in 0.5%% of runs and the shipped mSPRT passed 10-12%% of the nulls; in the V7 null every harm e-process, including the Wang-Ramdas t e-process, killed 24-29%% of the runs, and the risk rule\'s harm bound stopped 25%%. The fix keeps the stated intent of D-D5-2 (no artificial constant windows or runs): demeaning and planting in proportion to each day\'s magnitude (above). Every arm of every D5 entry was rerun under new keys (kind variant, note rerun; counted). The fix was chosen because of the symptom, after run 1\'s results were seen; run 1\'s outputs are kept unchanged in out/D5/run1/ and its verdicts are printed beside the rerun\'s in the section "Run 1 (superseded)", so the reader can see which conclusions depend on the world construction.' % ())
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
    A(f"PREREG.md SHA-256 {log['prereg_sha256']} (unchanged; out/prereg.sha256). Run started {log['t_start']} (UTC on this machine). Code: b_D5.py, b_D5_report.py; lib.py, lib_stats.py, lib_engine.py of batch L (unchanged). "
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
    A(f"Choices written for D5b and the vault specs (out/D5/D5_choices.json): boundary method **{choices['boundary_method']}**; harm e-process **{choices['harm_eprocess_id']}**; variance: {choices['variance']}; iid variance banned in research: {choices['iid_variance_banned_in_research']}; r* adopted: {choices['rstar_adopted']}.\n")
    A('**D5b** (post-B, per family) is not run by this batch: its inputs (the B batches\' in-sample family effects) do not exist yet. It runs after the B batches that create shadow families and before any family\'s vault record is hashed, with the choices above (b_D5.d5b_plan is a stub that refuses to run).\n')
    # inputs
    A('## Inputs (published series, S1 + S2, 85 USD, cex0)\n')
    A('| pair (minus V7ns) | days | zero-day share | SD of x | block (PW, floor 10) | joint block (x, d) | SD of d | d active share | raw mean x (per day) |\n|---|---|---|---|---|---|---|---|---|')
    for nm, pr in inp['pairs'].items():
        A(f"| {nm} | {inp['n_days']} | {pr['zero_share']:.3f} | {pr['sd']:.5f} | {pr['block']:.1f} | {pr['block_joint']:.1f} | {pr['sd_d']:.6f} | {pr['pact_d']:.3f} | {pr['raw_mean_x']:.6f} |")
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
    A('| world | IR | GST-730 within 365 / 730 (median day) | GST-365 within 365 (median day) | mSPRT e>=20 365 / 730 (median) | e>=4.0 within 365 | e>=5.0 within 730 | size-adj. mSPRT 365 / 730 | GST - size-adj. 730 (2 SE) |\n|---|---|---|---|---|---|---|---|---|')
    for w in SINGLE:
        for IR in (1, 2, 3):
            x = S['D5.1']['worlds'][w][f'IR{IR}']
            A(f"| {w} | {IR} | {f3(x['gst730_pw365'])} / {f3(x['gst730_pw730'])} ({x['gst730_med_day']}) | {f3(x['gst365_pw365'])} ({x['gst365_med_day']}) | {f3(x['msprt20_pw365'])} / {f3(x['msprt20_pw730'])} ({x['msprt20_med_day']}) | {f3(x['msprt4_pw365'])} | {f3(x['msprt5_pw730'])} | {f3(x['msprt_sizeadj_pw365'])} / {f3(x['msprt_sizeadj_pw730'])} | {x['diff730']:+.3f} ({2 * x['diff730_se']:.3f}) |")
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
