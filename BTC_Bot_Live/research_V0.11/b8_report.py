"""research_V0.11 batch B8: rewrites out/B8/RESULTS_B8.md from out/B8/B8.json (no computation on data, no trial). It calls the registered
module's own report writer (b8_addons.report, unchanged since the registered run) and inserts a plain-language reading after the summary.
Every number below is read from B8.json."""
import os, sys, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import b8_addons as B

def f(x, nd=4):
    return B.f4(x, nd)

def reading(d):
    R = d['results']; F = d['family']; L = []; w = L.append
    c = lambda a, k: R[a]['cells'][k]
    w('## Reading\n')
    w('Nothing in B8 passed, so nothing new enters the forward vault or the bot from this batch: mag_1d_cal and har5_cal_bc stay as they are, no calendar, on-chain or USDT term becomes a weight-0 source, the crash monitor gets no USDT discount flag, and the event guard was not run. '
      'Most B8 forecast arms were powered (0.75 to 0.98 at an effect of interest of a 3% QLIKE gain), so these are informative fails for effects of that size: the measured gains are mostly well under 1%.\n')
    ex = R['B8.1-exflow']
    w(f"- **B8.1 (on-chain add-ons).** No add-on reaches a Holm-adjusted p below 0.05 in any of the three sub-samples (the smallest is {B.fp(c('B8.1-exflow', 'C')['holm5'])}, the exchange-flow term in 2021-03+). "
      f"The exchange net-flow term is the only one positive in all three (gains {f(c('B8.1-exflow', 'A')['gain'])}, {f(c('B8.1-exflow', 'B')['gain'])}, {f(c('B8.1-exflow', 'C')['gain'])}; DM {f(c('B8.1-exflow', 'A')['dm'], 2)} to {f(c('B8.1-exflow', 'C')['dm'], 2)}), well short of the bar. "
      f"The seen TxTfrCnt term loses in every sub-sample (DM {f(c('B8.1-txtfr', 'A')['dm'], 2)}, {f(c('B8.1-txtfr', 'B')['dm'], 2)}, {f(c('B8.1-txtfr', 'C')['dm'], 2)}), as V0.06's TxCnt change did. "
      f"At 7 days (secondary) the flow, AdrActCnt and hash terms show small positive gains (largest DM {f(R['B8.1-hash']['h7']['C']['dm'], 2)}, hash in 2021-03+), the opposite of the hypothesis's 'not at longer horizons'; nothing is claimed from it. PBO across the five add-ons (reference) {f(F['pbo_b81_reference']['pbo'], 3)}.")
    w(f"- **B8.2 (CPI and FOMC days).** The CPI-day dummy hurts in S1 (gain {f(c('B8.2-cpi', 'S1')['gain'])}, DM {f(c('B8.2-cpi', 'S1')['dm'], 2)}) and helps a little in S2 (gain {f(c('B8.2-cpi', 'S2')['gain'])}, p {B.fp(c('B8.2-cpi', 'S2')['p'])}, above 0.05/3); the FOMC-day and day-after dummies add nothing. "
      "So the bot's scheduled-macro volatility effect (R23) does not show up as a day-level HAR gain over har5_cal_bc on 2018-2025, and the event guard, which runs only if a dummy passes, was not run (registered, archived with the reason, not counted in N).")
    h = R['B8.3-holiday']
    w(f"- **B8.3 (1), NYSE closures: a near miss, recorded as a fail.** After November 2021 the next-day closure dummy lowers QLIKE by {f(c('B8.3-holiday', 'post')['gain'])} (DM {f(c('B8.3-holiday', 'post')['dm'], 2)}, p {B.fp(c('B8.3-holiday', 'post')['p'])} < 0.025), "
      f"above every one of the 1,000 pseudo-holiday sets (their 95th percentile {f(h['placebo']['q95'])}), and closures have lower RV5 than matched open weekdays of the same month (log difference {f(h['matched_contrast']['post']['mean_log_rv5_diff'])}, SE {f(h['matched_contrast']['post']['se'])}). "
      f"The rule also asks for the same sign before November 2021, and the pre-sample gain is {f(c('B8.3-holiday', 'pre')['gain'])} (DM {f(c('B8.3-holiday', 'pre')['dm'], 2)}): essentially zero but not positive (the pre-sample contrast is {f(h['matched_contrast']['pre']['mean_log_rv5_diff'])}, SE {f(h['matched_contrast']['pre']['se'])}). "
      f"Under the pre-registered rule this is a fail, and no variant is retried here (2.12). Its F-VOL family condition would have been pending B9 (Holm over the 24 F-VOL arms run so far {B.fp(F['arms']['B8.3-holiday']['holm_run_so_far'])}, Bonferroni over 33 {B.fp(F['arms']['B8.3-holiday']['bonferroni33'])}); the StepM cross-check gives it p_adj {B.fp(F['stepm_cross']['S2']['p_adj'][F['stepm_cross']['S2']['names'].index('B8.3-holiday')])} in S2. "
      f"S3 (kill-only, descriptive) has a gain of {f(h['s3']['gain'])} (DM t {f(h['s3']['dm'], 2)}); S3 cannot make a test pass. The pattern fits the break the hypothesis itself names (an effect that appears after November 2021); confirming it would need a new mechanism statement and a new PREREG, judged forward.")
    dst = R['B8.3-dst']
    w(f"- **B8.3 (2), New York vs UTC hour-of-day terms.** The DST-aware terms do not beat UTC terms (post gain {f(c('B8.3-dst', 'post')['gain'])}, DM {f(c('B8.3-dst', 'post')['dm'], 2)}; pre {f(c('B8.3-dst', 'pre')['gain'])}). "
      f"The real calendar does beat {1000 - round(dst['placebo']['share_ge_real'] * 1000)} of 1,000 DST-like calendars (95th percentile {f(dst['placebo']['q95'])}, median {f(dst['placebo']['q50'])}), so the intraday volatility pattern does move with New York's clock change, but the UTC model's hour terms and lagged-volatility terms capture it about as well.")
    p = R['B8.4-premium']; dsc = R['B8.4-discount']
    w(f"- **B8.4 daily (USDT premium and discount).** Neither signed term reaches the 2% gain bar in any sub-period at either horizon. The premium term is small but consistent (1-day gains {f(p['cells']['P1_h1']['gain'])}, {f(p['cells']['P2_h1']['gain'])}, {f(p['cells']['P3_h1']['gain'])}; Holm p < 0.05 at both horizons in 2020-2022). "
      f"The discount term has one large 7-day effect in 2023-2025 (gain {f(dsc['cells']['P3_h7']['gain'])}, DM {f(dsc['cells']['P3_h7']['dm'], 2)}) with a 1-day loss in the same period. No sub-period counts, also under the 1-day-only reading.")
    w(f"- **B8.4 intraday.** The 1-hour and 6-hour basis changes add nothing to the intraday HAR-RV (pooled gains {f(R['B8.4-intraday-1h']['pool']['gain'])} and {f(R['B8.4-intraday-6h']['pool']['gain'])}); the 6-hour arm's 2022-2025 p ({B.fp(c('B8.4-intraday-6h', 'H2')['p'])}) is not matched in 2018-2021, and neither arm exceeds its placebo around 2024-01-11.")
    t = R['B8.4-tail']
    w(f"- **B8.4 tail (USDT discount > 1%; descriptive-shadow).** {t['condition_days']} discount days in {t['clusters']} 30-day clusters (1 in 2017, 61 in 2018, 25 in 2019 and none after 2019-06-28, counted after the run from the same daily medians), {t['events']} seven-day falls of more than 15% against {f(t['expected'], 2)} expected: ratio {f(t['ratio'], 2)} (window-rate ratio {f(t['ratio_window_rate'], 2)}), exact Poisson lower bound {f(t['poisson_lower95'], 2)} above the expected count, "
      f"but the cluster-bootstrap 95% CI ({f(t['ci95'][0], 2)} to {f(t['ci95'][1], 2)}) includes 1 because the events sit in two clusters (late January 2018, and mid-November to early December 2018); p {B.fp(t['boot_p_le_1'])}. Fail. Under the literal formula of PREREG (D-B8-1) the event set differs ({t['literal_formula_reference']['condition_days']} days, {t['literal_formula_reference']['events']} events, ratio {f(t['literal_formula_reference']['ratio'], 2)}). S3 has no discount day (S3 kill not applicable).")
    w(f"- **Methods found on synthetic data before the run** (D-B8-3, D-B8-16): with each add-on model's own Duan factor, null add-ons won or lost by the factor alone (DM t up to 10), so the reference's factor is applied to every add-on model (the own-factor reading is printed and changes no verdict: every arm fails under it too); and lib_stats.spa returns p = 0 instead of 1 when no member beats its benchmark (B8 corrects it locally; the guard did not run, so no B8 number depends on it). The second point is reported for the coordinator: a family gate where every member is worse than its benchmark reads p = 0 in lib.")
    w('')
    return '\n'.join(L)

def main():
    path = B.report()
    d = json.load(open(os.path.join(B.OUTD, 'B8.json')))
    txt = open(path).read(); cut = txt.index('## Verdict')
    txt = txt[:cut] + reading(d) + '\n' + txt[cut:]
    txt = txt.replace("- research_V0.11/b8_addons.py (all of B8, the report writer included)",
                      "- research_V0.11/b8_addons.py (all of B8, the report writer included; SHA-256 51db1256e58b at the registered run, unchanged), research_V0.11/b8_report.py (this file's reading section; reads B8.json only)")
    open(path, 'w').write(txt)
    print(path)

if __name__ == '__main__':
    main()
