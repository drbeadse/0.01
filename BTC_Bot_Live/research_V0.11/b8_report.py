"""research_V0.11 batch B8: rewrites out/B8/RESULTS_B8.md from out/B8/B8.json (no computation on data, no trial). It calls the registered
module's own report writer (b8_addons.report, unchanged since the registered run) and inserts a plain-language reading after the summary.
Fix round 1 (b8_fix1.py): when B8.json has a 'fix_round_1' key, it also adds the fix-round note, the 'Fix round 1' and 'Verification log'
sections, D-B8-20 and the fix-round trial record. Every number below is read from B8.json."""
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
      f"S3 (kill-only, descriptive) has a gain of {f(h['s3']['gain'])} (DM t {f(h['s3']['dm'], 2)}); S3 cannot make a test pass. The pattern fits the break the hypothesis itself names (an effect that appears after November 2021); confirming it would need a new mechanism statement and a new PREREG, judged forward."
      + alt_note(d))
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

# ===================================================================================================================== fix round 1
def alt_note(d):
    fx = d.get('fix_round_1')
    if not fx: return ''
    a = fx['alt_reading_b83_holiday']; r = fx['readings']['B8.3-holiday']['reading']['h1']
    return (f" A second reading of 'with the same sign before' was raised by the verifier: the sign of the matched-date contrast, which does agree before November 2021 "
            f"({f(a['contrast_pre']['mean_log_rv5_diff'])}, SE {f(a['contrast_pre']['se'])}, against {f(a['contrast_post']['mean_log_rv5_diff'])} after); under it the arm's own rule would read met, "
            "and the arm would have gone on to the specification curve (2.11 d) and a family condition pending B9 (at most 'ran', never 'passed' in B8). "
            "The registered reading (the sign of the QLIKE gain, D-B8-8) was fixed before the run and is kept, so the fail stands (Verification log 2). "
            f"The sign of the pre-sample gain does not depend on the start: from the first forecast origin (2017-12-31) it is {f(r['gain'], 5)} (DM {f(r['dm'], 2)}) (D-B8-20).")

def _c(x, holm=True):
    hp = x.get('holm5') if x.get('holm5') is not None else x.get('holm2')
    return f"{x['first']} | {x['n']} | {f(x['gain'])} | {f(x['dm'], 2)} | {B.fp(x['p'])} | {B.fp(hp) if hp is not None else '-'}"

def dp_max(fx, holm_only=False):
    """the largest change of a p (raw or Holm; or Holm only) between the two start conventions, and where"""
    dp = []
    for a, x in fx['readings'].items():
        for h in x['reading']:
            for k in (('holm5', 'holm2') if holm_only else ('p', 'holm5', 'holm2')):
                u, v = x['registered'][h].get(k), x['reading'][h].get(k)
                if u is not None and v is not None: dp.append((abs(u - v), f"{a} {x['window'].split()[0]} at {h[1:]} day{'s' if h != 'h1' else ''}, {'Holm p' if k != 'p' else 'p'} {f(u)} to {f(v)}"))
    return max(dp)

def dp_text(fx):
    a, b = dp_max(fx), dp_max(fx, True)
    return f"the largest change of a raw p between the two conventions is {f(a[0])} ({a[1]}), of a Holm-adjusted p {f(b[0])} ({b[1]})"

def fix_sections(d):
    fx = d['fix_round_1']; L = []; w = L.append; rd = fx['readings']; a = fx['alt_reading_b83_holiday']; g = fx['guard_relabel']
    w('## Fix round 1 (adversarial verification)\n')
    w(f"Run {fx['time']} UTC, {fx['elapsed_s']} s, one process; b8_fix1.py {fx['code_sha256']['b8_fix1.py'][:12]}; b8_addons.py {fx['code_sha256']['b8_addons.py'][:12]} (the registered file, asserted unchanged); "
      f"PREREG.md SHA-256 {fx['prereg_sha256'][:16]}... before and {fx['prereg_sha256_after'][:16]}... after (unchanged). The verifier reported three minor findings and no serious one. "
      "No arm was rerun and no verdict was re-chosen; one infrastructure record (not a hypothesis test, D-L7 convention) covers the recomputation below; no S3 row was scored, so no vault_open was added.\n")
    w(f"**Event guard label (finding 1).** The registered run wrote the guard's verdict as '{g['before']['status']}' ('{g['before']['verdict']}'), while the trial register has its '{g['register_status'][0]}' line followed by '{g['register_status'][-1]}' and PREREG B8.2 runs the guard only if a dummy passes. "
      f"B8.json's verdict is now '{g['after']['status']}' ('{g['after']['verdict']}'); the registered label is kept beside it (status_registered_run). The register already read 'archived' and was not touched.\n")
    w(f"**One-origin window start (finding 3, D-B8-20).** har5_cal_bc's first forecast origin is {fx['first_forecast_origin']} (target day 2018-01-01). The registered daily forecasts were recomputed with the registered module's own functions and reproduce B8.json at the registered windows "
      f"(max abs difference of n, gain, DM and p {f(fx['reproduction']['max_abs_diff'])} over {len(fx['reproduction']['cells'])} cells). Registered cells (they decided and stand) beside the other start convention; each arm's own rule is re-read with the changed cell and its other cells as registered.\n")
    w('| arm | other-convention window | h | registered: first origin | n | gain | DM | p | Holm p | other convention: first origin | n | gain | DM | p | Holm p | own rule met (registered / reading) |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for arm, x in rd.items():
        for h in x['reading']:
            w(f"| {arm} | {x['window']} | {h[1:]} | {_c(x['registered'][h])} | {_c(x['reading'][h])} | {x['rule_met_registered']} / {x['rule_met']} |")
    w(f"\nHolm p: over the 5 add-ons (B8.1, 1 day; the 7-day cells are secondary and not Holm-adjusted) or over the 2 signed terms per horizon (B8.4). "
      f"Own-rule changes: {', '.join(fx['verdict_changes']) or 'none'}; {dp_text(fx)}. "
      "B8.1 needs all three sub-samples and B and C fail for every add-on; B8.4 needs 2 of 3 sub-periods and P2 and P3 count for neither term; B8.2 needs S2, which fails for every dummy; "
      "B8.3-holiday's pre-sample gain stays negative. Family statuses were not recomputed: they only matter once an own rule is met.\n")
    w(f"**B8.3-holiday, 'with the same sign before' (finding 2).** Registered reading: {a['registered_reading']}; pre-sample gain {f(a['registered_pre_gain'], 5)} (DM {f(a['registered_pre_dm'], 2)}); "
      f"with the add-on's own Duan factor {f(a['own_factor_pre_gain'], 5)} (DM {f(a['own_factor_pre_dm'], 2)}); from the first forecast origin {f(rd['B8.3-holiday']['reading']['h1']['gain'], 5)} (DM {f(rd['B8.3-holiday']['reading']['h1']['dm'], 2)}). "
      f"Alternative reading: {a['alternative_reading']}: post {f(a['contrast_post']['mean_log_rv5_diff'])} (SE {f(a['contrast_post']['se'])}, {a['contrast_post']['n']} closures), "
      f"pre {f(a['contrast_pre']['mean_log_rv5_diff'])} (SE {f(a['contrast_pre']['se'])}, {a['contrast_pre']['n']} closures): same sign {'yes' if a['contrast_same_sign'] else 'no'}; under this reading: {a['would_have_led_to']}. "
      f"Not adopted: {a['why']}. The verdict stays 'failed' (the verifier agrees).\n")
    return '\n'.join(L)

def verification_log(d):
    fx = d['fix_round_1']; rd = fx['readings']; a = fx['alt_reading_b83_holiday']; g = fx['guard_relabel']; L = []; w = L.append
    h = rd['B8.3-holiday']['reading']['h1']
    w('## Verification log\n')
    w('| # | severity | issue | outcome | where |'); w('|---|---|---|---|---|')
    w(f"| 1 | minor | The event guard (B8.2-guard) was labelled 'failed' in the Summary and Verdict table (verdict text 'not run ... gated; counted'), although it never ran: the trial register has it archived, and PREREG B8.2 runs it only if a dummy passes. | "
      f"Accepted. B8.json verdicts['B8.2-guard'] relabelled '{g['after']['status']}' (registered label '{g['before']['status']}' kept beside as status_registered_run); the Summary, Verdict table and F-SLEEVE line now read 'not run (gated)', and the text says archived, not counted in N. "
      f"The register already had the guard's '{g['register_status'][-1]}' line (after '{g['register_status'][0]}') and was not changed. Nothing rerun. | Summary, Verdict, Fix round 1 |")
    w(f"| 2 | minor | B8.3-holiday's near-miss fail depends on reading 'with the same sign before' as the sign of the QLIKE gain; under the matched-date contrast the pre sign agrees and the own rule would be met. | "
      f"Accepted as a reporting point; verdict unchanged (the verifier agrees). The registered reading was fixed before the run (D-B8-8, docstring, code SHA 51db1256e58b) and stands: pre gain {f(a['registered_pre_gain'], 5)} (DM {f(a['registered_pre_dm'], 2)}), "
      f"own factor {f(a['own_factor_pre_gain'], 5)}, from 2017-12-31 {f(h['gain'], 5)} (DM {f(h['dm'], 2)}): negative under every start and factor. The alternative (contrast pre {f(a['contrast_pre']['mean_log_rv5_diff'])}, SE {f(a['contrast_pre']['se'])}; post {f(a['contrast_post']['mean_log_rv5_diff'])}) "
      "is now stated in the near-miss note and in Fix round 1, with what it would have led to (specification curve, family pending B9; at most 'ran'), and is not adopted: PREREG ties the sign to the DM-tested effect, the contrast is listed under Metric only, "
      "and choosing the reading after seeing which one advances the arm would be tuning on outcomes (2.12). No specification curve was run for it. | Reading (B8.3), Fix round 1, D-B8-8 |")
    w(f"| 3 | minor | Window starts differ by one origin: B8.1 A and B8.4 P1 include the first forecast origin 2017-12-31 (n 1734 and 730 at 1 day), while B8.2 S1 and B8.3 pre start at 2018-01-01, the start PREREG 2.5 gives for F-VOL scoring. | "
      f"Accepted, report only (as the verifier advised); logged as D-B8-20. The registered cells stand; the 2.5-consistent cells (B8.1 A, B8.4 P1, both horizons) and the first-origin cells (B8.2 S1, B8.3 pre) are printed in Fix round 1 from forecasts that reproduce the registered cells exactly "
      f"(max abs difference {f(fx['reproduction']['max_abs_diff'])}). Own-rule changes: {', '.join(fx['verdict_changes']) or 'none'}; {dp_text(fx)}. | Fix round 1, D-B8-20, B8.1, B8.4 |")
    w('')
    return '\n'.join(L)

D20 = ("- **D-B8-20 Window start by one origin (fix round 1).** har5_cal_bc's first daily forecast origin is 2017-12-31 (target day 2018-01-01). Windows whose stated start is earlier "
       "(B8.1 A from 2016-01-01, B8.4 P1 from 2017-08-17) were scored from that origin (1 and 7 days), while B8.2 S1, B8.3 pre, the pooled, S1F / S2F (StepM, DSR, PBO) and every hourly window start at 2018-01-01, "
       "the start PREREG 2.5 gives ('F-VOL ... arms are scored only from 2018-01-01') and B7 used; D-B8-18's 'from about 2018-01-01' did not say so. The extra origin in A and P1 follows from window starts written "
       "before the run (not chosen on outcomes); the registered cells decided and stand, and both conventions are printed in 'Fix round 1': no own rule changes.")

def main():
    path = B.report()
    d = json.load(open(os.path.join(B.OUTD, 'B8.json')))
    txt = open(path).read(); cut = txt.index('## Verdict')
    txt = txt[:cut] + reading(d) + '\n' + txt[cut:]
    txt = txt.replace("- research_V0.11/b8_addons.py (all of B8, the report writer included)",
                      "- research_V0.11/b8_addons.py (all of B8, the report writer included; SHA-256 51db1256e58b at the registered run, unchanged), research_V0.11/b8_report.py (this file's reading section; reads B8.json only)")
    fx = d.get('fix_round_1')
    if fx:
        secs = fix_sections(d) + '\n' + verification_log(d) + '\n'
        cut = txt.index('## B8.1 onchain_valuation'); txt = txt[:cut] + secs + txt[cut:]
        cut = txt.index('\n## Summary')
        txt = txt[:cut] + (f"\nFix round 1 (adversarial verification: three minor findings; {fx['time']} UTC; code b8_fix1.py {fx['code_sha256']['b8_fix1.py'][:12]}, b8_addons.py unchanged; PREREG hash checked again): "
                           "the event guard is relabelled 'not run (gated)', the alternative reading of B8.3's 'same sign before' is stated and not adopted, and the one-origin difference in window starts is logged (D-B8-20) "
                           "with both conventions printed; no verdict changed. See 'Fix round 1' and 'Verification log'.\n") + txt[cut:]
        txt = txt.replace("A 2016-01-01..2022-09-30 (scored from the first forecast)",
                          "A 2016-01-01..2022-09-30 (scored from the first forecast origin, 2017-12-31, one origin before PREREG 2.5's 2018-01-01; D-B8-20)")
        txt = txt.replace("the Holm (2 terms) p < 0.05 (D-B8-9).\n",
                          "the Holm (2 terms) p < 0.05 (D-B8-9). P1 is scored from the first forecast origin, 2017-12-31 (D-B8-20).\n")
        txt = txt.replace("The pre-2021-11 condition is the sign of the gain, as written.",
                          "The pre-2021-11 condition is the sign of the gain, as written. (Fix round 1: the matched-date contrast reading of 'the same sign before' is stated beside and not adopted; Verification log 2.)")
        cut = txt.index('\n## Trial records'); txt = txt[:cut] + '\n' + D20 + '\n' + txt[cut:]
        rows = []
        for ln in open(os.path.join(B.lib.OUT, 'trials.jsonl')):
            x = json.loads(ln)
            if x.get('key') == fx['infra_key']: rows.append(x)
        add = ''.join(f"| {x.get('t')} | {x.get('kind')} | {x.get('family')} | {x.get('name', '')[:60]} | {x.get('status')} | {x.get('sr', '')} | {x.get('n', '')} | {x.get('key', '')[:16]} | {x.get('note', '')[:120]} |\n" for x in rows)
        cut = txt.index('\nEvery arm was registered before the run')
        txt = txt[:cut] + add + txt[cut:]
        txt = txt.replace("**F-SLEEVE (B8.2-guard)**: not run (no dummy met its rule).", "**F-SLEEVE (B8.2-guard)**: not run (gated): no dummy met its rule.")
        txt = txt.replace("**Event guard:** not run: no B8.2 dummy met its rule", "**Event guard:** not run (gated): no B8.2 dummy met its rule")
        cut = txt.index('\n## Files')
        txt = txt[:cut] + ("\nFix round 1 added one infrastructure record (the last lines above: family 'infrastructure', kind 'research', not a hypothesis test; registered, then ran): it covers the reproduction of the registered daily forecasts "
                           "and the one-origin readings. No arm was rerun, no status line of an arm was added (the guard's register line was already 'archived'), and no vault_open was added (no S3 row was scored).\n") + txt[cut:]
        txt = txt.rstrip('\n') + ("\n- Fix round 1: research_V0.11/b8_fix1.py (one run on real data; a synthetic dev run with a throw-away register first), out/B8/run_log_fix1.txt; out/B8/B8.json gained a `fix_round_1` key "
                                  "(every fix-round number; the registered content is kept, and verdicts['B8.2-guard'] is relabelled with its registered label kept beside).\n")
    open(path, 'w').write(txt)
    print(path)

if __name__ == '__main__':
    main()
