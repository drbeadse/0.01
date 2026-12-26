"""research_V0.11 batch B2: write out/B2/RESULTS_B2.md from out/B2/B2.json, out/B2/B2_fix1.json (fix round 1) and the register. No
computation on outcomes here."""
import os, sys, json
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

OUTD = os.path.join(lib.OUT, 'B2')

def f(x, nd=4, sign=False):
    if x is None: return 'n/a'
    try:
        if isinstance(x, (int, np.integer)) and not isinstance(x, bool): return str(x)
        v = float(x)
        if not np.isfinite(v): return 'n/a'
        return (f'{v:+.{nd}f}' if sign else f'{v:.{nd}f}')
    except Exception: return str(x)

def ci(c, nd=4):
    if not c or c[0] is None: return 'n/a'
    return f'[{f(c[0], nd)}, {f(c[1], nd)}]'

def yn(b): return 'yes' if b else 'no'

def deviations():
    return [
        "**D-B2-1 Download cache.** Public downloads (Binance spot and quarterly futures klines, ETHUSDT funding and daily metrics) are cached under the session scratchpad (r2data/) through lib.dl and logged in out/downloads.jsonl, as batch L set up (D-L1).",
        "**D-B2-2 B2.1 pooled sample (interpretation).** The entry's statement and data line pool BTC and ETH; the power table modelled BTC alone. The pass conditions are applied to the pooled BTC + ETH blocks (the entry's sample), with date clusters shared across the two assets (co-crashes count once, 2.8); per-asset numbers are printed. The fixed F7 and F30 thresholds (2.7 writes them for BTC) are applied unchanged to ETH, whose Layer 0 is the filtered historical simulation on its own EWMA sigma-hat (2.7: sigma-hat = EWMA for non-BTC assets).",
        "**D-B2-3 F1 construction (interpretation).** 'Annualized front-quarter basis, or the 30-day mean of funding as the pre-declared second proxy when the basis is missing': the coin-margined front quarter is the basis (it starts first); the USDT-margined front quarter fills days with no coin-margined kline; the basis counts as missing on days before it has 365 days of history (2.7's rule for a flag's input), so the funding proxy carries F1 then. Spot for the basis: the engine close for BTC (the 'BTC daily closes' of B2 shared), the Binance ETHUSDT spot close for ETH. Basis = (F / S - 1) x 365 / days to expiry.",
        "**D-B2-4 F2 construction (interpretation).** '30-day change of open interest in BTC terms minus the 30-day price change' = log(OI_t / OI_t-30) - log(P_t / P_t-30), OI = Binance sum_open_interest (coin units) at the end of the engine day, P = the coin's daily close; zero open-interest rows are missing (as D-B1-17).",
        "**D-B2-5 Family test (interpretation).** B2 shared names StepM across the BTC members of F-CRASH in B1 and B2 with a Holm cross-check; D6.2 made Holm primary in every family (out/D6/family_test_primary.json), so Holm over the seven BTC forecast members (B1.1 x 2, B1.2 x 2, B2.1 x 2, B2.3) per window is the family p and StepM is printed beside it. B2.1's pass needs this family p < 0.05 in S1 and S2 as well as its raw CI (the stricter reading: 2.8's within-family multiplicity control applies to every member unless the entry says otherwise; the power table did not include it). B2.3's pass names 'p < 0.05 after StepM/Holm in F-CRASH' and uses the same family p (its own p = the larger of its two one-sided p, since it must beat both benchmarks). B2.2 uses Holm over its two BTC skew arms, as the power table's bar text fixed (D-L10); Holm over the four BTC regressions is printed. B2.4 has no family wording of its own; 2.8 says ratio members enter their family through Holm, so its two arms get Holm on their own p (the largest over windows and comparisons). A B2-wide Holm over the seven arms that can pass is printed as a cross-check. (Fix round 1: the B2.4 part is a narrower family than 2.8's; see D-B2-17.)",
        "**D-B2-6 B2.2 construction (interpretation).** 1 month = 30 days and 3 months = 90 days (calendar days of the BTC daily close); realized skewness = the sample skewness g1 = m3 / m2^1.5 of the h daily log returns after the origin; the standardized basis uses an expanding mean and SD (at least 30 values) and is lagged one day (2.1: daily inputs from day t are first used on day t+1). 'Sampled on non-overlapping windows; HAC (Newey-West lag >= horizon in days) plus a block bootstrap': non-overlapping origins every h days from 2022-02-01 (46 and 15 periods, the power table's samples) with Newey-West lag 3 periods, i.e. 3h days (>= the horizon in days; the power table's lag), and a stationary block bootstrap of the pairs (mean block 3 periods); the arm's p is the larger of the two (both named inferences must agree). The overlapping daily regression with Newey-West lag h days and the Hjalmarsson t / sqrt(h) are printed as the cross-check the entry names. ETH (kill-only) uses the ETH quarterlies and the Binance ETHUSDT spot close.",
        "**D-B2-7 B2.3 construction (interpretation).** The realized-price distance is log(price / realized price) = log(CapMVRVCur); MVRV-Z = (CapMrktCurUSD - realized cap) / the SD of CapMrktCurUSD over the trailing 730 Coin Metrics rows; the price-only inputs are log(Mayer multiple) and log(price / all-time high) (the high seeded by the ext_d1 closes before 2011-08-18); every input is lagged one day. Both logistic models train expanding from the first row where all four inputs exist and are refit on the first day of each calendar quarter on label-closed rows; the base rate is lib wf_base_rate on the same rows. S3 origins are 2025-12-09..2026-05-23 as the entry writes (their 90-day outcomes close inside the standard S3 window). 'Block bootstrap with 90-day blocks' = resampling non-overlapping 90-day blocks of the daily origins (lib cluster_boot), one-sided percentile p.",
        "**D-B2-8 Drawdown events of B2.3 and B2.4 (interpretation).** B2.3 writes 'peak-to-trough drawdown'; B2.4 writes 'drawdown'. Both use the peak-to-trough drawdown of the daily-close path from the origin through t + H (the peak may come after the origin). The from-origin drop (min_j P_t+j / P_t - 1 <= -15%), the convention of 2.7's fixed events and of the power table's base rates, is printed beside B2.4 as a reference only and decides nothing. (Fix round 1: the from-origin event is now co-primary with its own base rate, D-B2-19; the registered reference column was computed with the wrong base rate, D-B2-16.)",
        "**D-B2-9 B2.4 construction (interpretation).** Abnormal trade count = the residual of log(Binance daily trades) on log RV5 and log Binance volume of the previous day, with OLS coefficients from all earlier rows (expanding, at least 30 rows); 'top-decile funding or premium' = the daily funding sum or the premium-index daily close above its own expanding 90th percentile. The base rate is 2.5's expanding past-only frequency (label-closed, from the first engine-close origin, 2011-08-18, B1's convention for Layer 0), and R_base = observed / expected events on flag days; the in-window lift is printed as a reference. (A) must clear 1.5 with a CI excluding 1 against both of its named benchmarks (the base rate and the matched high-return/no-spike group; the stricter reading); (B) against the base rate, above the larger single-flag ratio (point estimate), and the pooled bootstrap t of log R_base(J_B) >= 3.8 (the seen hurdle on its primary statistic; the power table's reading); the t of log(R_base(J_B) / max single) is printed beside it. '30-day block bootstrap' = resampling non-overlapping 30-day blocks (lib cluster_boot).",
        "**D-B2-10 S3 kill readings.** B2.1: the combined model where any flag is active in S3, and each flag alone where it is active (F1's own check is 'S3 kill not applicable' if F1 is never active in S3, as the entry writes). B2.2: the S3 slope from non-overlapping origins from 2025-12-09 (point estimate; with fewer than 5 points no HAC SE, the OLS SE is printed). B2.3: both S3 BSS must be > 0. B2.4: the S3 ratios must be > 1 where the joint flag has S3 days. S3 decides only arms whose rule was met in S1 and S2 (B1's reading).",
        "**D-B2-11 DSR.** Not computed: 2.8's DSR bar applies to passes that create a shadow family or a weight-0 money source; B2's passes feed M* (B3 tests the money arms) and the weight-0 crash monitor (D-B1-14's reading).",
        "**D-B2-12 Development (2.13).** The pipeline was developed on synthetic outcome prices (the BTC engine close and the ETHUSDT close replaced by a stationary bootstrap of their demeaned log returns, B1's synth_close) with the real non-outcome inputs (basis, funding, premium, open interest, trade counts, Coin Metrics) and a throw-away register (lib.temp_register); only synthetic numbers were printed.",
        "**D-B2-13 Borderline sets.** The registry's borderline set (L.1 fail branch, D-L19) covers E7, E30, F7 and F30; it is printed beside B2.1 (F7, F30, BTC blocks). B2.3's and B2.4's events are not registry events, so the registry set does not apply; B2.3 prints its event's own borderline origins (within +-0.25 percentage points of the 30% threshold) with the BSS recomputed with their flags flipped (reference). B2.2 has no event.",
        "**D-B2-14 B2.3 S0 span.** Check (b) 'S0 with Coin Metrics from 2011' is scored where the walk-forward model has a forecast: MVRV-Z needs 730 Coin Metrics rows of market cap (from 2012-07-17) and the first fit needs label-closed rows of both classes, so the S0 origins scored are those from the first forecast to 2013-10-02 (the S0 end minus 90 days); reported only.",
        "**D-B2-15 lib.split_assets (D-B1-16) does not affect B2.** B2 reads Binance klines through lib.binance_klines, whose asset split has the unit bug B1 found; B2 drops the asset id after checking that the spot symbols have no gap of 30 days or more (none), and never uses it for the quarterly contracts (each contract is its own symbol). lib.py is not edited.",
    ] + FIX_DEVIATIONS

FIX_DEVIATIONS = [
    "**D-B2-16 B2.4 reference column used the wrong base rate (bug, found in fix round 1).** The registered 'ref: from-origin R_base' divided the from-origin events on joint-flag days by the expected count under the base rate of the PEAK-TO-TROUGH event (run_b24 passed one base series to both definitions; mean base in S1 0.512 against 0.335 for the from-origin event's own rate), so it understated the from-origin ratio: registered 0.73 / 0.00 (A) and 0.95 / 0.12 (B) in S1 / S2, corrected 1.12 / 0.00 and 1.48 / 0.19. The column decided nothing; it is kept in the B2.4 tables, labelled superseded, and b2_fix1.py reproduces it exactly before replacing it. The verifier's reproduction of the registered reference values used the same denominator.",
    "**D-B2-17 B2.4 Holm family (interpretation, logged in fix round 1).** The registered B2.4 family p is Holm over its own two arms. That choice was in the code before the run (b2_crash.py docstring, registered SHA-256 2207d98641ca) but was not listed as a departure from 2.8, which says ratio and slope members enter F-CRASH through Holm. Fix round 1 prints two family-wide readings from the stored p values: Holm over F-CRASH's ratio and slope members (B1.4 x 4, B2.2 x 6, B2.4 x 2 plus the 2 from-origin variants, B8.4's tail arm (not yet run) at p = 1: 15 members) and over every F-CRASH arm (the 21 planned arms plus the 2 variants: 23; B1.3, which has no p, at 1). In the fix-round verdict B2.4's family p is the larger of Holm-2 and the 15-member Holm. Every reading gives 1.000 for B2.4-A and B2.4-B, so no verdict changes. B8.4's tail arm, when it runs, should enter this 15-member family, with B1's and B2's members at their recorded p.",
    "**D-B2-18 B2.1 Brier reliability by era (omission in the registered run, fixed in fix round 1).** The entry's metric line names 'Brier reliability by era'; the registered run printed the Brier decomposition per window only and did not log the omission. Fix round 1 adds it for the BTC eras of B1.3 (2.7; b1_crash.ERAS) inside the B2.1 span: 2018-21 (2020-09-01..2021-12-31), 2022-23, and 2024-01-11 onward (to 2025-12-08). The registered S1 and S2 blocks are rebuilt by b2_crash's own functions (identical to the registered run, asserted); a block belongs to the era of its origin, so 2022-23 holds blocks of both S1 and S2; blocks with an origin in 2024-01-01..2024-01-10 belong to no era (2 F7 blocks, origin 2024-01-06) and are listed; S3 blocks are not used. Murphy decomposition with 10 equal-width bins (lib brier_decomp), pooled BTC + ETH (the entry's sample) and per asset. Descriptive; no pass depends on it.",
    "**D-B2-19 B2.4 co-primary event definitions (fix round 1, at the verifier's request).** D-B2-8 made the peak-to-trough drawdown the only primary event. Because the entry writes only 'drawdown' and the power table's base rate (and 2.7's fixed events) use the from-origin drop, both definitions are now co-primary: an arm passes only if both meet B2.4's rule. The from-origin event gets its own expanding, label-closed base rate (lib wf_base_rate, H = 30, every engine-close origin from 2011-08-18); everything else is the registered evaluation (b2_crash.b24_window, the registered seeds, so both definitions share the resampled blocks). The engine close is cut at 2025-12-08 before either event is computed, so no S3 outcome enters; the S3 reading rests on flag days alone (J_A and J_B have no S3 day). The registered peak-to-trough numbers were recomputed by the same code path and are identical (0 differences). Counted as 2 variant trials (2.9).",
    "**D-B2-20 Docstring seeds (fix round 1).** b2_crash.py's docstring gave the ETH Layer 0 seeds as 20261237 / 20261260; the code uses SEEDS['B2.1'] + 7 / + 30 = 20261244 / 20261267. The docstring is corrected. The code is unchanged: its docstring-free AST hash equals the registered file's (3959f5b0cfde...); the file's SHA-256 is now 0acfbb35beb5 (registered 2207d98641ca).",
]

# ===================================================================================================================== fix round 1 sections
ERA_LABEL = dict(E2='2018-21', E3='2022-23', E4='2024-01-11 onward')

def era_table(A, FX, arm):
    E = FX['R21_eras'][arm]
    A("Brier reliability by era (fix round 1, D-B2-18): the registered S1 and S2 blocks by origin (2022-23 holds blocks of both windows), BTC and ETH pooled; Murphy decomposition, 10 equal-width bins; arm / Layer 0. Descriptive: no pass depends on it.")
    A('')
    A('| era | blocks (BTC / ETH) | span of origins | windows | events (episodes) | flag active | mean p arm / L0 | observed rate | reliability arm / L0 | resolution arm / L0 | Brier arm / L0 | reliability BTC arm / L0 | reliability ETH arm / L0 |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for k in ('E2', 'E3', 'E4'):
        c = E['pooled'][k]
        if not c.get('n'): A(f'| {ERA_LABEL[k]} | 0 |' + ' |' * 11); continue
        b = E['by_asset'][f'{k}|BTC']; e = E['by_asset'][f'{k}|ETH']
        def rl(x): return f"{f(x['arm']['reliability'], 5)} / {f(x['l0']['reliability'], 5)}" if x.get('n') else 'n/a'
        A(f"| {ERA_LABEL[k]} | {c['n']} ({b.get('n', 0)} / {e.get('n', 0)}) | {c['span'][0]}..{c['span'][1]} | {', '.join(c['windows'])} | {c['events']} ({c['episodes']}) | {f(c['active_share'], 3)} | "
          f"{f(c['mean_pa'], 4)} / {f(c['mean_p0'], 4)} | {f(c['obs_rate'], 4)} | {rl(c)} | {f(c['arm']['resolution'], 5)} / {f(c['l0']['resolution'], 5)} | {f(c['arm']['bs'], 5)} / {f(c['l0']['bs'], 5)} | {rl(b)} | {rl(e)} |")
    A('')
    A(f"Blocks in no era (origin 2024-01-01..2024-01-10): {E['none']['n']}" + (f" ({', '.join(E['none']['dates'])})" if E['none']['n'] else '') + '.')
    A('')

def coprimary_table(A, FX, arm):
    o = FX['R24']['fromorigin'][arm]; v = FX['V24'][f'{arm}|fromorigin']; c = v['conditions']; isA = arm.endswith('A')
    A(f"**{arm}, from-origin event (co-primary; fix round 1, D-B2-19).** Event: min over j = 1..30 of P_t+j / P_t - 1 <= -15%, against its own expanding, label-closed base rate; the same flags, windows, seeds and rule; S1 and S2 only (the engine close is cut at 2025-12-08 before any event is computed).")
    A('')
    if isA:
        A('| window | origins | event rate | mean base | J_A days (blocks) | events on J_A | R_base(J_A) (95% CI) | p | R_match (95% CI) | p | M days | lift in window |'); A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    else:
        A('| window | origins | event rate | mean base | J_B days (blocks) | events on J_B | R_base(J_B) (95% CI) | p | R_base(AS) | R_base(C) | lift in window |'); A('|---|---|---|---|---|---|---|---|---|---|---|')
    for w in ('S1', 'S2'):
        x = o['win'][w]; rb = x.get('Rbase_J', {})
        head = f"| {w} | {x['n']} | {f(x['event_rate'], 3)} | {f(x['mean_base'], 3)} | {rb.get('days', 0)} ({x.get('j_clusters')}) | {rb.get('events', 0)} | {f(rb.get('est'), 2)} {ci(rb.get('ci95'), 2)} | {f(rb.get('p_two'), 4)} | "
        if isA:
            rm = x.get('Rmatch', {})
            A(head + f"{f(rm.get('est'), 2)} {ci(rm.get('ci95'), 2)} | {f(rm.get('p_two'), 4)} | {rm.get('days_M', 0)} | {f(x.get('lift_in_window'), 2)} |")
        else:
            A(head + f"{f(x.get('Rbase_AS', {}).get('est'), 2)} {ci(x.get('Rbase_AS', {}).get('ci95'), 2)} ({x.get('Rbase_AS', {}).get('days', 0)} days) | {f(x.get('Rbase_C', {}).get('est'), 2)} {ci(x.get('Rbase_C', {}).get('ci95'), 2)} ({x.get('Rbase_C', {}).get('days', 0)} days) | {f(x.get('lift_in_window'), 2)} |")
    pl = o['pooled_logratio']
    A('')
    A("p = the two-sided percentile p against 1 (the registered convention). A small p with a ratio below 1 (S2) points against the hypothesis's direction, not for it" + ("; with 0 events on J_A days in 2 blocks the S2 bootstrap CI is degenerate." if isA else '.'))
    A(f"Pooled S1 + S2 bootstrap t of log R_base(J): {f(pl.get('t'), 2)} (log ratio {f(pl.get('est'), 3, True)}, SE {f(pl.get('se'), 3)}, finite draws {f(pl.get('finite_share'), 3)})" + (' (seen hurdle 3.8)' if not isA else ' (reported; (A) has no hurdle)') + '.'
      + (f" Pooled t of log(R_base(J_B) / max single): {f(o.get('pooled_log_joint_over_single', {}).get('t'), 2)} (reference)." if not isA else ''))
    A("Conditions: " + '; '.join(f"{w} " + ', '.join(f'{k} {f(x_, 3) if isinstance(x_, float) else x_}' for k, x_ in c[w].items()) for w in ('S1', 'S2')) + (f"; hurdle t {f(c.get('hurdle_t'), 2)} ({yn(c.get('hurdle'))})" if not isA else '')
      + f"; arm p {f(v['p'], 4)}, family p (F-CRASH ratio-member Holm) {f(v['family_p_used'], 4)}. Rule met: {yn(v['rule_met'])}. S3: {FX['V24'][arm]['s3']} (S3 flag days: J_A {FX['R24']['s3_flag_days']['JA']}, J_B {FX['R24']['s3_flag_days']['JB']}).")
    A(f"Arm verdict with both definitions co-primary: **{FX['V24'][arm]['status']}** (peak-to-trough rule met {yn(FX['V24'][arm]['p2t_rule_met'])}, from-origin rule met {yn(FX['V24'][arm]['fromorigin_rule_met'])}). The registered peak-to-trough numbers above were recomputed by the fix-round code path: {FX['R24'].get('p2t_identity')}.")
    A('')

def verification_log(A, J, FX, V):
    F24 = FX['R24']; E = FX['R21_eras']; HF = FX['HF']; bc = FX['b2_crash']; rr = F24['registered_reference']
    fo = lambda a, w: F24['fromorigin'][a]['win'][w]['Rbase_J'].get('est')
    pt = lambda a, w: J['R24'][a]['win'][w]['Rbase_J'].get('est')
    rel = lambda arm, k: f"{f(E[arm]['pooled'][k]['arm']['reliability'], 4)} / {f(E[arm]['pooled'][k]['l0']['reliability'], 4)}"
    chk = E['checks']; dmax = max(v['dls_max_abs_diff_vs_csv'] for v in chk.values()); bmax = max(v['brier_max_abs_diff_vs_json'] for v in chk.values())
    A('## Verification log'); A('')
    A('Adversarial verification of the registered run: 4 findings, all minor. While fixing finding 1 the implementer found a bug in a reference column of the registered B2.4 tables (1b). Each item and what was done (fix round 1, b2_fix1.py):')
    A('')
    A('| # | severity | finding | outcome | what was done |'); A('|---|---|---|---|---|')
    A(f"| 1 | minor | B2.4's primary event is the peak-to-trough drawdown (D-B2-8), while the power table (b_L.py dd_rate, out/L/setup.json DD15_30) and 2.7's fixed events use the drop from the origin; the headline R_base values change direction with the definition (registered {f(pt('B2.4-A', 'S1'), 2)} / {f(pt('B2.4-A', 'S2'), 2)} (A), {f(pt('B2.4-B', 'S1'), 2)} / {f(pt('B2.4-B', 'S2'), 2)} (B) against the from-origin reference {f(rr['B2.4-A']['S1'], 2)} / {f(rr['B2.4-A']['S2'], 2)}, {f(rr['B2.4-B']['S1'], 2)} / {f(rr['B2.4-B']['S2'], 2)}) | **fixed** (both B2.4 arms rerun under the from-origin event: 2 counted variant trials) | "
      f"The from-origin event is co-primary in the verdict table, with full inference against its own base rate (D-B2-19): R_base S1 / S2 {f(fo('B2.4-A', 'S1'), 2)} / {f(fo('B2.4-A', 'S2'), 2)} (A), {f(fo('B2.4-B', 'S1'), 2)} / {f(fo('B2.4-B', 'S2'), 2)} (B); B2.4-B's pooled t {f(F24['fromorigin']['B2.4-B']['pooled_logratio'].get('t'), 2)} ({f(J['R24']['B2.4-B']['pooled_logratio'].get('t'), 2)} under peak-to-trough). The verdict notes now say that the sign of the S2 effect depends on the definition and that R_base above 1 is not evidence that euphoria plus attention raises crash risk. Neither definition meets the rule: B2.4-A {FX['V24']['B2.4-A']['status']}, B2.4-B {FX['V24']['B2.4-B']['status']} (unchanged). The registered peak-to-trough numbers were recomputed by the same code path with 0 differences. |")
    A(f"| 1b | minor (found in fix round 1) | The registered column 'ref: from-origin R_base' divided from-origin events by the expected count under the peak-to-trough base rate (mean base in S1 {f(F24['p2t']['base_mean']['S1'], 3)} against {f(F24['fromorigin']['base_mean']['S1'], 3)} for the from-origin event), so the reference values (which the verifier reproduced) were too low, and part of the reported change of direction came from this denominator | **fixed** (D-B2-16) | Reproduced exactly, then replaced by the co-primary evaluation. With the right base both definitions give R_base above 1 in S1 (the from-origin CIs include 1); they part only in S2. The column decided nothing; it stays in the B2.4 tables labelled superseded. |")
    A(f"| 2 | minor | B2.4's family correction is Holm over its own 2 arms, more lenient than 2.8's rule that ratio members enter F-CRASH through Holm | **accepted; logged as a deviation** (D-B2-17), family-wide Holm printed | Holm over F-CRASH's 15 ratio and slope members and over all 23 F-CRASH arms (the from-origin variants included; B1.3 and B8.4's not-yet-run tail arm at p = 1): B2.4-A {f(HF['holm_ratio']['B2.4-A'], 3)} / {f(HF['holm_all']['B2.4-A'], 3)}, B2.4-B {f(HF['holm_ratio']['B2.4-B'], 3)} / {f(HF['holm_all']['B2.4-B'], 3)}, from-origin {f(HF['holm_ratio']['B2.4-A-fromorigin'], 3)} / {f(HF['holm_all']['B2.4-A-fromorigin'], 3)} (A) and {f(HF['holm_ratio']['B2.4-B-fromorigin'], 3)} / {f(HF['holm_all']['B2.4-B-fromorigin'], 3)} (B). B2.4's fix-round family p is the larger of Holm-2 and the 15-member Holm. No verdict changes. Later batches: B8.4's tail arm should enter the 15-member family. |")
    A(f"| 3 | minor | B2.1's secondary metric 'Brier reliability by era' was reported per window only, and the omission was not logged | **fixed** (D-B2-18; 2 counted variant trials, an identical recomputation) | Brier decomposition by BTC era (2018-21, 2022-23, 2024-01-11 onward, inside 2020-09-01..2025-12-08), pooled and per asset, in the B2.1 sections. The rebuilt blocks are identical to the registered run (dLS against b2_series.csv max abs difference {dmax:.1e}, the CSV's 10-digit rounding; Brier decompositions against B2.json {bmax:.1e}; BTC Layer 0 identical to B1's file). Reliability arm / Layer 0 by era: F7 {rel('B2.1-F7', 'E2')}, {rel('B2.1-F7', 'E3')}, {rel('B2.1-F7', 'E4')}; F30 {rel('B2.1-F30', 'E2')}, {rel('B2.1-F30', 'E3')}, {rel('B2.1-F30', 'E4')}. No pass depends on it. |")
    A(f"| 4 | minor | b2_crash.py's docstring gave the wrong ETH Layer 0 seeds (20261237 / 20261260; the code uses 20261244 / 20261267) | **fixed** (D-B2-20; documentation only) | Docstring corrected. The code's docstring-free AST hash equals the registered file's ({bc['ast_sha256_now'][:12]}); the file's SHA-256 is now {bc['sha256_now'][:12]} (registered {bc['registered_sha256'][:12]}). No number changes. |")
    A('')
    A("Seen in passing (for the coordinator and batch L; nothing changed here): the power table's base rate for B2.3 (DD30_90 in b_L.py dd_rate) is also the drop from the origin, while B2.3 writes 'peak-to-trough drawdown >= 30%'. B2.3 is scored on the peak-to-trough event as written; its power-table label (descriptive-shadow) stays as hashed, since no label changes after an outcome is seen (2.8). B2.3 failed on its point estimates (BSS against the base rate below 0 in S1 and S2), so the label decides nothing.")
    A('')
    A("Final arm verdicts after fix round 1: B2.1-F7 failed, B2.1-F30 failed, B2.2 skew and return arms failed (does not replicate; ETH arms kill-only), B2.3 failed, B2.4-A failed and B2.4-B failed, each under both event definitions. Nothing changed from the registered run.")
    A('')

def main():
    J = json.load(open(os.path.join(OUTD, 'B2.json')))
    V = J['V']; P = J['power']; FAM = J['FAM']; H = J['H']; info = J['info']
    fxp = os.path.join(OUTD, 'B2_fix1.json'); FX = json.load(open(fxp)) if os.path.exists(fxp) else None
    D6 = json.load(open(os.path.join(lib.OUT, 'D6', 'program_fdr.json'))); D6c = json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json')))
    fdr = f"Program FDR (D6.4, gate as written, Holm primary) {f(D6['gate_as_written']['FDR'], 3)}, FWER {f(D6['gate_as_written']['FWER'], 3)}"
    disc = f"D6.3 contamination discount: an S3 t below {D6c['best_t_null_q95']:.2f} (K = {D6c['K']}; {D6c['dedup_best_t_q95']:.2f} at K = {D6c['dedup_K']}) is consistent with selection noise"
    L = []; A = L.append
    A('# RESULTS_B2: batch B2, crash model, crypto flags and the Crypto Carry replication (research_V0.11)')
    A('')
    cs = J.get('code_sha256', {})
    A(f"PREREG.md SHA-256 {J['prereg_sha256']} (unchanged; out/prereg.sha256; checked before the run and after it: {J.get('prereg_sha256_after', 'n/a')[:16]}...). "
      f"Registered run {J.get('run_started')} to {J.get('run_ended')} UTC ({f(J.get('elapsed_s', 0) / 60, 1)} minutes, one process). Code: b2_crash.py (run), b2_report.py (this file); "
      f"b1_crash.py (B1's Layer 0, panel and cluster helpers, imported unchanged); lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Code SHA-256 (first 12 hex): "
      + ', '.join(f'{k} {v[:12]}' for k, v in cs.items()) + '.')
    A('')
    if FX:
        fcs = FX['code_sha256']; bc = FX['b2_crash']
        A(f"**Fix round 1** (adversarial verifier, 4 minor findings; Verification log below): b2_fix1.py, one counted run on real data {FX['run_started']} to {FX['run_ended']} UTC "
          f"(PREREG.md SHA-256 before and after: {FX['prereg_sha256'][:16]}... / {FX['prereg_sha256_after'][:16]}..., unchanged). b2_crash.py: docstring corrected only "
          f"(SHA-256 now {bc['sha256_now'][:12]}, registered {bc['registered_sha256'][:12]}; docstring-free AST hash {bc['ast_sha256_now'][:12]} = registered {bc['ast_sha256_registered'][:12]}); "
          f"b2_fix1.py {fcs.get('b2_fix1.py', '')[:12]}. 4 counted variant trials (F-CRASH); no vault_open: {FX['vault_note']}. The registered numbers below are unchanged; fix-round additions are marked.")
        A('')
    A(f"Family F-CRASH. {fdr} (out/D6/program_fdr.json), printed beside every family verdict; D6.4's tighter gate does not apply. The registry stays on the engine close (L.1 failed; coordinator decision D-L19): every BTC crash result below prints the registry's borderline set (+-0.25% of a threshold) beside it. Every S3 number is read with the {disc}.")
    A('')
    # ------------------------------------------------------------------ verdict
    A('## Verdict'); A('')
    A('| arm | hypothesis | label (power table) | power at delta* | rule met | S3 | status | key numbers |'); A('|---|---|---|---|---|---|---|---|')
    hyp = {'B2.1': 'crash_tail_model-H4', 'B2.2': 'derivatives_positioning-H12V', 'B2.3': 'onchain_valuation-H1', 'B2.4': 'sentiment_attention_news-H2'}
    R21, R22, R23, R24 = J['R21'], J['R22'], J['R23'], J['R24']
    def key21(arm):
        o = R21[arm]; s = []
        for w in ('S1', 'S2'):
            x = o['win'][w]
            if x.get('n_blocks'): s.append(f"{w} dLS {f(x['delta']['est'], 5, True)} (95% CI {ci(x['delta']['ci95'], 5)}, family Holm p {f(V[arm]['family_p'][w], 4)}, slope {f(x.get('calib', {}).get('slope'), 2)})")
        s.append(f"pooled t {f(o['pooled'].get('delta', {}).get('t'), 2)} (hurdle 3.8)"); s.append(V[arm]['calibration'])
        return '; '.join(s)
    def key22(arm):
        hn = 'm1' if arm.endswith('1m') else 'm3'; coin = 'btc' if '-BTC-' in arm else 'eth'; nm = 'skew' if 'skew' in arm else 'ret'
        o = R22[hn][coin][nm]; v = V[arm]
        s = f"slope {f(o.get('slope'), 4, True)} (HAC SE {f(o.get('se_hac'), 4)}, p HAC {f(o.get('p_hac'), 4)}, p boot {f(o.get('p_boot'), 4)}, n {o.get('n')})"
        if 'holm2_p' in v: s += f"; Holm-2 p {f(v['holm2_p'], 4)}, Holm-4 p {f(v['holm4_p'], 4)}; ETH slope {f(R22[hn]['eth']['skew'].get('slope'), 4, True)}"
        elif 'holm4_p' in v: s += f"; Holm-4 p {f(v['holm4_p'], 4)}"
        return s
    def key23():
        s = []
        for w in ('S1', 'S2'):
            x = R23['win'][w]
            if x.get('n'): s.append(f"{w} BSS vs base {f(x['vs_base']['est'], 4, True)} (p {f(x['vs_base']['p_le'], 4)}), vs price-only {f(x['vs_price']['est'], 4, True)} (p {f(x['vs_price']['p_le'], 4)}), family Holm p {f(V['B2.3']['family_p'][w], 4)}")
        return '; '.join(s)
    def key24(arm, o=None, cond=None, fam=None):
        o = R24[arm] if o is None else o; cond = V[arm]['conditions'] if cond is None else cond; s = []
        for w in ('S1', 'S2'):
            x = o['win'][w]; rb = x.get('Rbase_J', {})
            t = f"{w} R_base {f(rb.get('est'), 2)} (CI {ci(rb.get('ci95'), 2)}, {rb.get('events', 0)} event{'' if rb.get('events', 0) == 1 else 's'} on {rb.get('days', 0)} days, {x.get('j_clusters', 0)} blocks)"
            if arm.endswith('A'): rm = x.get('Rmatch', {}); t += f", R_match {f(rm.get('est'), 2)} (CI {ci(rm.get('ci95'), 2)})"
            else: t += f", max single {f(cond[w].get('max_single'), 2)}"
            s.append(t)
        if fam is None:
            s.append(f"Holm-2 p {f(V[arm]['holm2_p'], 4)}" + (f", F-CRASH ratio-member Holm p {f(FX['HF']['holm_ratio'][arm], 4)} (fix round 1)" if FX else ''))
        else: s.append(f"family p (F-CRASH ratio-member Holm) {f(fam, 4)}")
        if arm.endswith('B'): s.append(f"pooled log-ratio t {f(o['pooled_logratio'].get('t'), 2)} (hurdle 3.8)")
        return '; '.join(s)
    for arm, v in V.items():
        e = arm.split('-')[0]; p = P.get(arm, {})
        kn = key21(arm) if e == 'B2.1' else key22(arm) if e == 'B2.2' else key23() if e == 'B2.3' else key24(arm)
        s3 = v.get('s3') if isinstance(v.get('s3'), str) else ('; '.join(f'{k}: {x}' for k, x in v['s3'].items()) if isinstance(v.get('s3'), dict) else 'n/a')
        if not v.get('rule_met') and e != 'B2.2': s3 = f'not reached (rule not met); {s3}'
        elif not v.get('rule_met'): s3 = 'not reached (rule not met)' + (f'; {s3}' if s3 and s3 != 'n/a' else '')
        st = '**' + v['status'] + '**' + (f" ({v['note']})" if v.get('note') else '')
        A(f"| {arm} | {hyp[e]} | {p.get('label')} | {f(p.get('power'), 3)} | {yn(v.get('rule_met'))} | {s3} | {st} | {kn} |")
        if e == 'B2.4' and FX:
            vf = FX['V24'][f'{arm}|fromorigin']; of = FX['R24']['fromorigin'][arm]; vv = FX['V24'][arm]
            A(f"| {arm} (from-origin event, co-primary; fix round 1) | {hyp[e]} | {p.get('label')} (the power table's base rate is the from-origin event's) | {f(p.get('power'), 3)} | {yn(vf['rule_met'])} | "
              f"not reached (rule not met); {vv['s3']} | **{vv['status']}** (fails under both event definitions) | {key24(arm, of, vf['conditions'], vf['family_p_used'])} |")
    A('')
    A(f"{fdr} (out/D6/program_fdr.json), printed beside every family verdict; D6.4's tighter gate does not apply.")
    A('')
    rep = H.get('replicates')
    A(f"- B2.2 entry verdict: **{'replicates' if rep else 'does not replicate'}** (Crypto Carry Table 8, post-publication, 2022-02..2025-12-08).")
    dep = [a for a in V if V[a].get('depends_on_reading')]
    A(f"- Arms whose pass depends on the Holm reading (B2-wide Holm >= 0.05): {', '.join(dep) if dep else 'none'}.")
    h4d = [a for a in V if V[a].get('holm4_differs')]
    if h4d: A(f"- B2.2 arms whose Holm-2 and Holm-4 decisions differ: {', '.join(h4d)}.")
    A('- S3 kill labels apply only to arms whose rule was met (2.3); for the other arms the S3 numbers are reported in their sections and decide nothing.')
    # reading of the results (generated from B2.json; decides nothing)
    rf = {a: [R24[a]['win'][w]['ref_from_origin'].get('Rbase_J') for w in ('S1', 'S2')] for a in ('B2.4-A', 'B2.4-B')}
    rb_ = {a: [R24[a]['win'][w].get('Rbase_J', {}).get('est') for w in ('S1', 'S2')] for a in ('B2.4-A', 'B2.4-B')}
    ref_pass = {a: all(x is not None and x >= 1.5 for x in rf[a]) for a in rf}
    if FX:
        F24 = FX['R24']; fo = {a: [F24['fromorigin'][a]['win'][w]['Rbase_J'].get('est') for w in ('S1', 'S2')] for a in ('B2.4-A', 'B2.4-B')}
        rr = F24['registered_reference']; bm = F24['fromorigin']['base_mean']; bp = F24['p2t']['base_mean']
        xa2 = F24['fromorigin']['B2.4-A']['win']['S2']['Rbase_J']; xb2 = F24['fromorigin']['B2.4-B']['win']['S2']['Rbase_J']
        A(f"- **B2.4 event definition (fix round 1; D-B2-8, D-B2-16, D-B2-19).** The entry writes only 'drawdown >= 15% within 30 days'. The registered primary event is the peak-to-trough drawdown (B2.3's wording); the power table (b_L.py dd_rate, out/L/setup.json DD15_30) and 2.7's fixed events use the drop from the origin. Both are now co-primary (the 'from-origin event' rows above), each against its own expanding base rate (mean in S1 / S2: peak-to-trough {f(bp['S1'], 3)} / {f(bp['S2'], 3)}, from-origin {f(bm['S1'], 3)} / {f(bm['S2'], 3)}). "
          f"R_base(J) in S1 / S2: peak-to-trough {f(rb_['B2.4-A'][0], 2)} / {f(rb_['B2.4-A'][1], 2)} (A) and {f(rb_['B2.4-B'][0], 2)} / {f(rb_['B2.4-B'][1], 2)} (B); from-origin {f(fo['B2.4-A'][0], 2)} / {f(fo['B2.4-A'][1], 2)} (A) and {f(fo['B2.4-B'][0], 2)} / {f(fo['B2.4-B'][1], 2)} (B). "
          f"The registered reference column ({f(rr['B2.4-A']['S1'], 2)} / {f(rr['B2.4-A']['S2'], 2)} and {f(rr['B2.4-B']['S1'], 2)} / {f(rr['B2.4-B']['S2'], 2)}) divided from-origin events by the peak-to-trough base rate and is superseded (D-B2-16). "
          f"With the right base both definitions put S1 above 1 (the from-origin CIs include 1) and they part in S2, where the from-origin ratios are below 1 (A: {xa2.get('events')} events on {xa2.get('days')} J_A days in {F24['fromorigin']['B2.4-A']['win']['S2'].get('j_clusters')} blocks, a degenerate bootstrap CI; B: {xb2.get('events')} event on {xb2.get('days')} J_B days). "
          "**The sign of the S2 effect depends on the event definition, so an R_base above 1 under the peak-to-trough event must not be read as evidence that euphoria plus attention (A) or attention plus carry (B) raises crash risk.** "
          + ("Neither definition meets B2.4's rule in either arm, so the verdicts (failed, failed) do not depend on the definition." if not any(FX['V24'][f'B2.4-{g}|{d}']['rule_met'] for g in ('A', 'B') for d in ('p2t', 'fromorigin')) else "The rule is met under one definition only for " + ', '.join(f'B2.4-{g} ({d})' for g in ('A', 'B') for d in ('p2t', 'fromorigin') if FX['V24'][f'B2.4-{g}|{d}']['rule_met']) + '; co-primary means the arm fails.'))
    else: A(f"- B2.4 event definition (D-B2-8; reference only): with the registered peak-to-trough event R_base(J) is {f(rb_['B2.4-A'][0], 2)} / {f(rb_['B2.4-A'][1], 2)} (A) and {f(rb_['B2.4-B'][0], 2)} / {f(rb_['B2.4-B'][1], 2)} (B) in S1 / S2; with the from-origin drop it is {f(rf['B2.4-A'][0], 2)} / {f(rf['B2.4-A'][1], 2)} (A) and {f(rf['B2.4-B'][0], 2)} / {f(rf['B2.4-B'][1], 2)} (B). "
      + ("Neither definition reaches 1.5 in both windows, so the verdicts do not depend on the definition; " if not any(ref_pass.values()) else "The verdict would differ under the reference definition for " + ', '.join(a for a in ref_pass if ref_pass[a]) + '; ')
      + "the two definitions point in different directions (the peak-to-trough event also counts a further rally followed by a 15% pull-back; the from-origin drop does not).")
    vb = V['B2.4-B']; cb = vb['conditions']
    if cb.get('hurdle'):
        A(f"- B2.4-B clears the seen hurdle under the peak-to-trough event (pooled t of log R_base {f(cb.get('hurdle_t'), 2)} >= 3.8, driven by S1)" + (f", but not under the from-origin event (t {f(FX['R24']['fromorigin']['B2.4-B']['pooled_logratio'].get('t'), 2)})," if FX else '') + f" and fails its window conditions: S2 R_base {f(cb['S2'].get('Rbase'), 2)} with a CI that includes 1, and the joint flag is not above the larger single flag in S1 ({f(cb['S1'].get('Rbase'), 3)} vs {f(cb['S1'].get('max_single'), 3)}) or S2 ({f(cb['S2'].get('Rbase'), 3)} vs {f(cb['S2'].get('max_single'), 3)}). A hurdle met alone is not support (2.8).")
    x2 = R23['win']['S2']; x1 = R23['win']['S1']
    A(f"- B2.3: the valuation model does not beat the expanding base rate in either window (BSS {f(x1['vs_base']['est'], 4, True)} in S1, {f(x2['vs_base']['est'], 4, True)} in S2), although it beats the price-only model in S2 (BSS {f(x2['vs_price']['est'], 4, True)}, one-sided p {f(x2['vs_price']['p_le'], 4)}); the pass needs both benchmarks in both windows.")
    A(f"- B2.2: post-publication BTC skew slopes are {f(R22['m1']['btc']['skew'].get('slope'), 3, True)} (1 month, the paper's sign, p {f(V['B2.2-BTC-skew1m']['p'], 3)}) and {f(R22['m3']['btc']['skew'].get('slope'), 3, True)} (3 months, the opposite sign); the paper's OKEx in-sample values are -0.21 and -0.14. ETH slopes are {f(R22['m1']['eth']['skew'].get('slope'), 3, True)} and {f(R22['m3']['eth']['skew'].get('slope'), 3, True)}. A failed replication (decay or no effect) is the recorded result.")
    A(f"- PREREG.md SHA-256 after the run: {J.get('prereg_sha256_after')} (unchanged).")
    A('')
    if FX: verification_log(A, J, FX, V)
    # ------------------------------------------------------------------ family tests
    A('## Family tests (F-CRASH)'); A('')
    A('BTC forecast members of F-CRASH in B1 and B2 (mean loss statistics), per window, each member on its own window (2.8). Holm is primary (D6.2), StepM the cross-check (5,000 stationary-bootstrap draws on the union of block dates; B2.3 as 90-day block means of its two Brier differentials, its StepM p the larger). One-sided p: B1 members from out/B1/B1.json; B2.1 the cluster-bootstrap P*(dLS <= 0); B2.3 the larger of its two block-bootstrap P*(BSS <= 0).')
    A('')
    A('| window | member | one-sided p | Holm (7 members) | StepM t | StepM adjusted p |'); A('|---|---|---|---|---|---|')
    for w in ('S1', 'S2'):
        F = FAM[w]; sm = F.get('stepm') or {}
        for m in F['members']:
            smm = sm.get(m) or {}
            A(f"| {w} | {m} | {f(F['p_one'][m], 4)} | {f(F['holm'][m], 4)} | {f(smm.get('t'), 2)} | {f(smm.get('p_adj'), 4)} |")
    A('')
    A('Holm-entering members (2.8: slopes and ratios):'); A('')
    HF = FX['HF'] if FX else None
    def hf(a, k):
        if not HF: return ''
        return f(HF[k][a], 4) if a in HF[k] else '-'
    A('| arm | own p | Holm (entry family) | Holm (cross-check) | B2-wide Holm (7 arms that can pass) | F-CRASH ratio/slope-member Holm (15; fix round 1) | F-CRASH-wide Holm (23; fix round 1) |'); A('|---|---|---|---|---|---|---|')
    for a in ('B2.2-BTC-skew1m', 'B2.2-BTC-skew3m'):
        A(f"| {a} | {f(V[a]['p'], 4)} | {f(H['holm_b22_2'][a], 4)} (2 skew arms) | {f(H['holm_b22_4'][a], 4)} (4 BTC regressions) | {f(H['b2wide_holm'][a], 4)} | {hf(a, 'holm_ratio')} | {hf(a, 'holm_all')} |")
    for a in ('B2.2-BTC-ret1m', 'B2.2-BTC-ret3m'):
        A(f"| {a} | {f(V[a]['p'], 4)} | (report-only) | {f(H['holm_b22_4'][a], 4)} (4 BTC regressions) | (cannot pass) | {hf(a, 'holm_ratio')} | {hf(a, 'holm_all')} |")
    for a in ('B2.4-A', 'B2.4-B'):
        A(f"| {a} | {f(V[a]['p'], 4)} | {f(H['holm_b24_2'][a], 4)} (2 B2.4 arms; registered, D-B2-17) | | {f(H['b2wide_holm'][a], 4)} | {hf(a, 'holm_ratio')} | {hf(a, 'holm_all')} |")
        if HF: A(f"| {a} (from-origin, co-primary) | {f(HF['p'][a + '-fromorigin'], 4)} | | | | {hf(a + '-fromorigin', 'holm_ratio')} | {hf(a + '-fromorigin', 'holm_all')} |")
    for a in ('B2.1-F7', 'B2.1-F30', 'B2.3'):
        A(f"| {a} | {f(H['b2wide_p'][a], 4)} (largest over S1, S2) | (BTC-member Holm above) | | {f(H['b2wide_holm'][a], 4)} | - | {hf(a, 'holm_all')} |")
    A('')
    if HF:
        A("Fix round 1 (D-B2-17): the two family-wide readings use each arm's own p (B1: " + HF['notes']['B1'].replace(" (each arm's own p)", '') + '; ' + HF['notes']['B2'] + '; ' + HF['notes']['B8_4'] + "). Ratio/slope members: " + ', '.join(HF['ratio_members']) + '. Every member of the 23: ' + ', '.join(f"{a} {f(HF['p'][a], 4)}" for a in HF['all_members']) + '. '
          "Members with an F-CRASH-wide Holm p below 0.05: " + (', '.join(f"{a} {f(HF['holm_all'][a], 4)}" for a in HF['all_members'] if HF['holm_all'][a] < .05) or 'none') + " (B1 arms whose B1 verdict, failed, rests on other conditions); no B1 or B2 verdict changes.")
        A('')
    # ------------------------------------------------------------------ B2.1
    A('## B2.1 crash_tail_model-H4: unified crypto crash model (Layer 0 + F1 + F2), BTC and ETH pooled'); A('')
    A('Layer 0 = filtered historical simulation (BTC: lib.sigma_hat, identical to out/B1/btc_layer0_flags.csv; ETH: EWMA sigma-hat); B1.3 failed, so no recalibration. Arm: logit P0 + 0.4 x (F1 + F2). Non-overlapping 7- or 30-day blocks per asset and window; dLS = mean log-score difference (arm - Layer 0); date-cluster bootstrap (5,000 draws; clusters shared across BTC and ETH). Pass in S1 and S2: dLS > 0 with the 95% CI excluding 0, family Holm p < 0.05, calibration slope point in [0.7, 1.3] with its 90% CI not excluding 1; pooled S1 + S2 t >= 3.8 (seen); S3 kill.')
    A(f"Layer 0 check: {info.get('l0_check')}. ETH Layer 0 first value: {info.get('eth_l0_first')}.")
    A('')
    for arm in ('B2.1-F7', 'B2.1-F30'):
        o = R21[arm]; v = V[arm]
        A(f'### {arm}'); A('')
        A('| window | blocks (BTC / ETH) | events (episodes) | flag active (any / F1 / F2) | dLS | 95% CI | two-sided p | one-sided p | family Holm p | Brier skill | calib slope (90% CI) | established |')
        A('|---|---|---|---|---|---|---|---|---|---|---|---|')
        for w in ('S1', 'S2', 'S3'):
            x = o['win'][w]
            if not x.get('n_blocks'): A(f'| {w} | 0 | | | | | | | | | | |'); continue
            d = x['delta']; ba = x['by_asset']; cal = x.get('calib', {})
            A(f"| {w} | {x['n_blocks']} ({ba.get('BTC', {}).get('n', 0)} / {ba.get('ETH', {}).get('n', 0)}) | {x['events']} ({x['episodes']}) | {f(x['active_share'], 3)} / {f(x['f1_share'], 3)} / {f(x['f2_share'], 3)} | "
              f"{f(d['est'], 5, True)} | {ci(d['ci95'], 5)} | {f(d['p_two'], 4)} | {f(d['p_le'], 4)} | {f(v['family_p'].get(w), 4) if w != 'S3' else '-'} | {f(x.get('brier_skill'), 4, True)} | "
              f"{f(cal.get('slope'), 2)} {ci(cal.get('ci90'), 2) if cal.get('ok') else '(' + str(cal.get('reason', '-')) + ')'} | {yn(cal.get('established')) if w != 'S3' else '-'} |")
        pt = o['pooled'].get('delta', {})
        A('')
        A(f"Pooled S1 + S2: {o['pooled'].get('n_blocks')} blocks, {o['pooled'].get('events')} events, dLS {f(pt.get('est'), 5, True)} (SE {f(pt.get('se'), 5)}), t {f(pt.get('t'), 2)} (seen hurdle 3.8: {yn(v['conditions'].get('hurdle'))}).")
        A('')
        A('Per asset (dLS mean, blocks, events, blocks with an active flag):')
        for w in ('S1', 'S2', 'S3'):
            x = o['win'][w]
            if x.get('n_blocks'): A(f"- {w}: " + '; '.join(f"{a} {f(b['delta'], 5, True)} ({b['n']} blocks, {b['events']} events, {b['active']} active)" for a, b in x['by_asset'].items()))
        A('')
        A('Brier decomposition (arm / Layer 0): ' + '; '.join(f"{w} reliability {f(o['win'][w].get('brier_arm', {}).get('reliability'), 5)} / {f(o['win'][w].get('brier_l0', {}).get('reliability'), 5)}, resolution {f(o['win'][w].get('brier_arm', {}).get('resolution'), 5)} / {f(o['win'][w].get('brier_l0', {}).get('resolution'), 5)}" for w in ('S1', 'S2') if o['win'][w].get('n_blocks')))
        A('')
        if FX: era_table(A, FX, arm)
        c = v['conditions']
        A(f"Conditions: S1 CI excl 0 {yn(c['S1']['ci_excl_0'])}, family {yn(c['S1']['family'])}, calibration {yn(c['S1']['calib'])}; S2 CI excl 0 {yn(c['S2']['ci_excl_0'])}, family {yn(c['S2']['family'])}, calibration {yn(c['S2']['calib'])}; hurdle {yn(c['hurdle'])}. Rule met: {yn(v['rule_met'])}. {v['calibration']}.")
        s3s = o['s3_single']
        A(f"S3 (2.3; {disc}): combined dLS {f(o['win']['S3'].get('delta', {}).get('est'), 5, True)} (SE {f(o['win']['S3'].get('delta', {}).get('se'), 5)}, t {f(o['win']['S3'].get('delta', {}).get('t'), 2)}, active share {f(o['win']['S3'].get('active_share'), 3)}); "
          f"F1 alone {f(s3s['F1'].get('delta', {}).get('est'), 5, True)} (active {f(s3s['F1'].get('active_share'), 3)}); F2 alone {f(s3s['F2'].get('delta', {}).get('est'), 5, True)} (active {f(s3s['F2'].get('active_share'), 3)}). S3 reading: " + '; '.join(f'{k} {x}' for k, x in v['s3'].items()) + '.')
        A('')
        A('Borderline set (registry, +-0.25% of the threshold; BTC blocks only):')
        for w in ('S1', 'S2', 'S3'):
            b = o['win'][w].get('borderline')
            if b: A(f"- {w}: {b['window_set_n']} borderline origins in the window ({', '.join(b['window_set'][:12])}{' ...' if b['window_set_n'] > 12 else ''}); {b['n']} scored BTC blocks borderline ({', '.join(b['dates'])}); dLS with their flags flipped {f(b['delta_flipped'], 5, True)}.")
        A('')
    # ------------------------------------------------------------------ B2.2
    A('## B2.2 derivatives_positioning-H12V: post-publication replication of Crypto Carry Table 8'); A('')
    A(f"Standardized annualized front-quarter basis (expanding, lagged one day) regressed on the next 1-month (30-day) and 3-month (90-day) realized skewness of daily returns and on the log return; non-overlapping origins from 2022-02-01; Newey-West lag 3 periods and a stationary block bootstrap (mean block 3 periods); the arm's p is the larger of the two. Paper (BIS WP 1087, Table 8, OKEx): skew -0.21 (1m), -0.14 (3m); returns -0.05, -0.14. Basis z first value: BTC {R22['z_info'].get('btc_first')}, ETH {R22['z_info'].get('eth_first')}.")
    A('')
    A('| horizon | series | n | slope | HAC SE | t (HAC) | p HAC | p bootstrap (95% CI) | p (arm) | R2 | daily overlapping: n, slope, NW-lag-h t, Hjalmarsson t |')
    A('|---|---|---|---|---|---|---|---|---|---|---|')
    for hn in ('m1', 'm3'):
        for coin, nm in (('btc', 'skew'), ('btc', 'ret'), ('eth', 'skew'), ('eth', 'ret')):
            o = R22[hn][coin][nm]; dd = o.get('daily_overlapping', {})
            A(f"| {hn[1]}m | {coin.upper()} {nm} | {o.get('n')} | {f(o.get('slope'), 4, True)} | {f(o.get('se_hac'), 4)} | {f(o.get('t_hac'), 2)} | {f(o.get('p_hac'), 4)} | {f(o.get('p_boot'), 4)} {ci(o.get('boot_ci95'), 3)} | {f(o.get('p'), 4)} | {f(o.get('r2'), 3)} | "
              f"{dd.get('n')}, {f(dd.get('slope'), 4, True)}, {f(dd.get('t_hac'), 2)}, {f(dd.get('t_hjalmarsson'), 2)} |")
    A('')
    A('S3 (kill-only, non-overlapping origins from 2025-12-09; ' + disc + '):')
    for hn in ('m1', 'm3'):
        o = R22[hn]['s3']['skew']; dd = o.get('daily_overlapping', {})
        A(f"- {hn[1]}m BTC skew: n {o.get('n')}, slope {f(o.get('slope'), 4, True)} (HAC SE {f(o.get('se_hac'), 4)}, OLS SE {f(o.get('se_ols'), 4)}){' (' + o['note'] + ')' if o.get('note') else ''}; daily overlapping slope {f(dd.get('slope'), 4, True)} (n {dd.get('n')}); reading: {V['B2.2-BTC-skew' + hn[1] + 'm']['s3']}.")
    A('')
    for a in ('B2.2-BTC-skew1m', 'B2.2-BTC-skew3m'):
        v = V[a]; A(f"- {a}: slope negative {yn(v['slope'] is not None and v['slope'] < 0)}, Holm-2 p {f(v['holm2_p'], 4)} (Holm-4 {f(v['holm4_p'], 4)}); rule met {yn(v['rule_met'])}; ETH sign {v['eth_sign']}; S3 {v['s3']}; status {v['status']}.")
    A('')
    # ------------------------------------------------------------------ B2.3
    A('## B2.3 onchain_valuation-H1: valuation as a tail-risk predictor'); A('')
    A(f"Event: peak-to-trough drawdown >= 30% within the next 90 days (engine close). Valuation logistic [MVRV-Z (730-row sigma), log MVRV] vs (a) the expanding base rate and (b) the price-only logistic [log Mayer, log(P / ATH)]; refit quarterly, label-closed (embargo 90 days), expanding from {R23.get('first_row')} (first refit {R23.get('first_refit')}, {R23.get('n_refits')} refits). BSS = 1 - Brier(model) / Brier(benchmark); 90-day block bootstrap (5,000 draws), one-sided p of BSS <= 0.")
    A('')
    A('| window | origins | events (rate) | 90-day blocks | BSS vs base (95% CI) | p | BSS vs price-only (95% CI) | p | arm p | family Holm p | AUC model / base / price | own borderline n |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for w in ('S0', 'S1', 'S2', 'S3'):
        x = R23['win'][w]
        if not x.get('n'): A(f'| {w} | 0 | | | | | | | | | | |'); continue
        A(f"| {w} | {x['n']} ({x['span'][0]}..{x['span'][1]}) | {x['events']} ({f(x['event_rate'], 3)}) | {x['blocks90']} | {f(x['vs_base']['est'], 4, True)} {ci(x['vs_base']['ci95'], 3)} | {f(x['vs_base']['p_le'], 4)} | "
          f"{f(x['vs_price']['est'], 4, True)} {ci(x['vs_price']['ci95'], 3)} | {f(x['vs_price']['p_le'], 4)} | {f(x['p_arm'], 4)} | {f(V['B2.3']['family_p'].get(w), 4) if w in ('S1', 'S2') else '-'} | "
          f"{f(x.get('auc_vs_base', {}).get('model'), 3)} / {f(x.get('auc_vs_base', {}).get('bench'), 3)} / {f(x.get('auc_vs_price', {}).get('bench'), 3)} | {x['own_borderline']['n']} |")
    A('')
    A(f"Effective N (non-overlapping 90-day blocks) S1 + S2: {sum(R23['win'][w].get('blocks90', 0) for w in ('S1', 'S2'))}. S0 is check (b) (reported). S3: {V['B2.3']['s3']} ({disc}). The registry has no 30%/90-day event, so its borderline set does not apply; the event's own borderline origins and the BSS with their flags flipped: "
      + '; '.join(f"{w} {R23['win'][w]['own_borderline']['n']} (vs base {f(R23['win'][w]['own_borderline'].get('bss_base_flipped'), 4, True)}, vs price {f(R23['win'][w]['own_borderline'].get('bss_price_flipped'), 4, True)})" for w in ('S1', 'S2', 'S3') if R23['win'][w].get('n')) + '.')
    A('')
    # ------------------------------------------------------------------ B2.4
    A('## B2.4 sentiment_attention_news-H2: euphoria with attention (A) and attention x carry (B)'); A('')
    fi = R24['flag_info']
    A(f"Event: peak-to-trough drawdown >= 15% within 30 days. Flags (lagged one day): HR (30-day return top decile, first active {fi.get('HR_first')}), AS (abnormal Binance trade count top decile, first active {fi.get('AS_first')}; residual regression on {fi['abnormal']['rows']} rows from {fi['abnormal']['first']}), C (funding or premium top decile, first active {fi.get('C_first')}). R_base = observed / expected events on flag days (expected = the expanding past-only base rate); 30-day block bootstrap (5,000 draws), 95% percentile CI.")
    A('')
    for arm in ('B2.4-A', 'B2.4-B'):
        o = R24[arm]; v = V[arm]
        A(f'### {arm}'); A('')
        if arm.endswith('A'):
            A('| window | origins | event rate | mean base | J_A days (blocks) | events on J_A | R_base(J_A) (95% CI) | p | R_match (95% CI) | p | M days | lift in window | registered ref: from-origin R_base (wrong base, superseded; D-B2-16) |')
            A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        else:
            A('| window | origins | event rate | mean base | J_B days (blocks) | events on J_B | R_base(J_B) (95% CI) | p | R_base(AS) | R_base(C) | lift in window | registered ref: from-origin R_base (wrong base, superseded; D-B2-16) |')
            A('|---|---|---|---|---|---|---|---|---|---|---|---|')
        for w in ('S1', 'S2', 'S3'):
            x = o['win'][w]
            if not x.get('n'): A(f'| {w} | 0 |' + ' |' * (11 if arm.endswith('A') else 10)); continue
            rb = x.get('Rbase_J', {})
            if arm.endswith('A'):
                rm = x.get('Rmatch', {})
                A(f"| {w} | {x['n']} | {f(x['event_rate'], 3)} | {f(x['mean_base'], 3)} | {rb.get('days', 0)} ({x.get('j_clusters')}) | {rb.get('events', 0)} | {f(rb.get('est'), 2)} {ci(rb.get('ci95'), 2)} | {f(rb.get('p_two'), 4)} | "
                  f"{f(rm.get('est'), 2)} {ci(rm.get('ci95'), 2)} | {f(rm.get('p_two'), 4)} | {rm.get('days_M', 0)} | {f(x.get('lift_in_window'), 2)} | {f(x['ref_from_origin'].get('Rbase_J'), 2)} |")
            else:
                A(f"| {w} | {x['n']} | {f(x['event_rate'], 3)} | {f(x['mean_base'], 3)} | {rb.get('days', 0)} ({x.get('j_clusters')}) | {rb.get('events', 0)} | {f(rb.get('est'), 2)} {ci(rb.get('ci95'), 2)} | {f(rb.get('p_two'), 4)} | "
                  f"{f(x.get('Rbase_AS', {}).get('est'), 2)} ({x.get('Rbase_AS', {}).get('days', 0)} days) | {f(x.get('Rbase_C', {}).get('est'), 2)} ({x.get('Rbase_C', {}).get('days', 0)} days) | {f(x.get('lift_in_window'), 2)} | {f(x['ref_from_origin'].get('Rbase_J'), 2)} |")
        pl = o['pooled_logratio']
        A('')
        A(f"Pooled S1 + S2 bootstrap t of log R_base(J): {f(pl.get('t'), 2)} (log ratio {f(pl.get('est'), 3, True)}, SE {f(pl.get('se'), 3)}, finite draws {f(pl.get('finite_share'), 3)})" + (" (seen hurdle 3.8 for (B))" if arm.endswith('B') else " (reported; (A) has no hurdle)") + '.')
        if arm.endswith('B'):
            pj = o.get('pooled_log_joint_over_single', {})
            A(f"Pooled t of log(R_base(J_B) / max single): {f(pj.get('t'), 2)} (estimate {f(pj.get('est'), 3, True)}; reference).")
        c = v['conditions']
        A(f"Conditions: " + '; '.join(f"{w} " + ', '.join(f'{k} {f(x_, 3) if isinstance(x_, float) else x_}' for k, x_ in c[w].items()) for w in ('S1', 'S2')) + (f"; hurdle t {f(c.get('hurdle_t'), 2)} ({yn(c.get('hurdle'))})" if arm.endswith('B') else '') +
          f"; arm p {f(v['p'], 4)}, Holm-2 p {f(v['holm2_p'], 4)}. Rule met: {yn(v['rule_met'])}. S3 ({disc}): {v['s3']}.")
        A('')
        if FX: coprimary_table(A, FX, arm)
    # ------------------------------------------------------------------ consequences
    A('## Consequences (PREREG B2.1-B2.4, 2.12)'); A('')
    p21 = V['B2.1-F7']['passed'] or V['B2.1-F30']['passed']
    A(f"- **B2.1: {'passed (' + ', '.join(a for a in ('B2.1-F7', 'B2.1-F30') if V[a]['passed']) + ')' if p21 else 'failed'}.** " + ("F1 and F2 enter M* (B3's second arm); descriptive-shadow label (power table): the pass can create only a forward shadow or weight-0 source." if p21 else "F1 and F2 stay out of M*; the crash monitor logs them at weight 0."))
    A(f"- **B2.2: {'replicates' if rep else 'does not replicate'}.** " + ("F1's prior is the paper's; the crash monitor records the basis." if rep else "F1's prior drops to [?]; B2.1's result is read with that label.") + " The return regressions are report-only and the ETH arms kill-only sign checks.")
    A(f"- **B2.3: {V['B2.3']['status']}.** " + ("An MVRV flag (top decile of the model's probability) enters M* with beta = +0.4; it reaches B3.2 only through M*." if V['B2.3']['passed'] else "Valuation stays a display item ('no tail evidence')."))
    for grp in ('A', 'B'):
        a = f'B2.4-{grp}'
        st_ = FX['V24'][a]['status'] if FX else V[a]['status']
        A(f"- **{a}: {st_}" + (' (under both event definitions, fix round 1)' if FX else '') + ".** " + ("The flag enters M* (beta = +0.4), not M0." if st_ == 'passed' else "Recorded; nothing changes."))
    A("- M* composition choices decided by B2 (for B3, which registers the 9 choices, D-L8): " + ', '.join([
        f"F1+F2 {'in' if p21 else 'out'}", f"MVRV flag {'in' if V['B2.3']['passed'] else 'out'}", f"attention flag (A) {'in' if V['B2.4-A']['passed'] else 'out'}", f"joint flag (B) {'in' if V['B2.4-B']['passed'] else 'out'}"]) +
      ". The daily BTC panel of B2's flags and model probabilities is in out/B2/b2_btc_flags_daily.csv.")
    A('- No live parameter changes (2.12); every B2 arm is descriptive-shadow, report-only or a kill-only check in the power table, so no pass of this batch could make an owner proposal.')
    A('')
    # ------------------------------------------------------------------ data notes
    A('## Data and construction notes'); A('')
    for coin in ('BTC', 'ETH'):
        b = info['basis'][coin]; fl = info['flags'][coin]
        A(f"- {coin} basis: coin-margined days {b['cm_days']} (from {b['cm_first']}), USDT-margined days {b['um_days']} (from {b['um_first']}), USDT-margined fills {b['filled_from_um']} days; correlation of the two on {b['common']} common days {f(b['corr_cm_um'], 3)}; combined {b['first']}..{b['last']}; contracts cm {len(b['contracts_cm'])}, um {len(b['contracts_um'])}.")
        A(f"- {coin} flags: funding from {info['fund_first'][coin]} (F1 funding proxy eligible from {fl['F1_funding_eligible_from']}), basis from {fl['basis_first']} (eligible from {fl['F1_basis_eligible_from']}), open interest from {info['oi_first'][coin]} (F2 eligible from {fl['F2_eligible_from']}; zero rows {info['oi_zero_rows'][coin]}, read as missing); first active F1 {fl['F1_first_active']}, F2 {fl['F2_first_active']}; F1 source days: basis {fl['F1_basis_days']}, funding {fl['F1_funding_days']}.")
    A(f"- ETHUSDT spot daily: {info['eth']['first']}..{info['eth']['last']} ({info['eth']['rows']} rows; monthly zips to 2026-11 and daily zips 2026-12-01..08). Switch date (2.5): {info.get('switch')}.")
    A('')
    # ------------------------------------------------------------------ deviations
    A('## Deviations (2.14)'); A('')
    for d in deviations(): A('- ' + d)
    A('')
    # ------------------------------------------------------------------ trial records
    A('## Trial records (2.9)'); A('')
    A("Every arm was registered before the run (status registered, family F-CRASH) and updated after it (ran, then passed or failed, with sr = its t and n = observations; report-only and kill-only arms are recorded failed with a note, B7's convention). B2 read S3 outcomes (the S3 kill checks of every entry), so one vault_open trial was added (vault_2025). V0.06 test 7's 2 trials (the seen tail signal of B2.1 F1 and B2.4 (B)) are in trials.BACKFILL ('tail', n = 2) and were not registered again (D-L8).")
    A('')
    keys = set(J['keys'].values())
    if FX:
        keys |= set(FX['keys'].values())
        A(f"Fix round 1 registered {len(FX['keys'])} counted variant trials (kind variant, family F-CRASH: " + ', '.join(FX['keys']) + ") before its computation and updated them after it (ran, then the status; sr = the pooled t: for the B2.1 era recomputations the registered pooled t, the blocks being identical; for the from-origin variants the pooled bootstrap t of log R_base(J)). No vault_open: no S3 outcome entered a fix-round number.")
        A('')
    rows = [json.loads(l) for l in open(os.path.join(lib.OUT, 'trials.jsonl'))]
    A('| time | kind | family | name | status | sr | n | key (16) | note |'); A('|---|---|---|---|---|---|---|---|---|')
    for r in rows:
        if r.get('key') in keys or (r.get('kind') == 'vault_open' and 'research_V0.11 B2' in r.get('name', '')):
            A(f"| {r['t']} | {r['kind']} | {r['family']} | {r['name'][:60]} | {r['status']} | {f(r.get('sr'), 3) if r.get('sr') is not None else ''} | {r.get('n', '') if r.get('n') is not None else ''} | {r['key'][:16]} | {r.get('note', '') or ''} |")
    A('')
    A('## Files'); A('')
    A('- out/B2/B2.json (every number of this file; keys, code hashes), out/B2/RESULTS_B2.md, out/B2/run_log.txt')
    A('- out/B2/b2_series.csv (per-block B2.1 dLS by window and asset; B2.3 daily Brier differentials vs the base rate and the price-only model)')
    A('- out/B2/b2_btc_flags_daily.csv (BTC daily: Layer 0 F7/F30, F1, F2 and their inputs, the B2.3 probabilities and MVRV flag, the B2.4 flags)')
    A('- research_V0.11/b2_crash.py, research_V0.11/b2_report.py')
    if FX:
        A('- out/B2/B2_fix1.json (fix round 1: B2.4 under both event definitions with the identity checks, the family-wide Holm readings, B2.1 Brier by era, trial keys, code hashes); B2.json carries a fix_round_1 key pointing to it (its registered content is unchanged)')
        A('- out/B2/b2_fix1_blocks.csv (fix round 1: every B2.1 S1/S2 block with its era, outcome, Layer 0 and arm probabilities, number of active flags and dLS)')
        A('- out/B2/b2_fix1_b24_daily.csv (fix round 1: B2.4 origins 2018-08-17..2025-11-08 with both events, both base rates and the flags HR, AS, C, J_A, M, J_B)')
        A('- research_V0.11/b2_fix1.py (fix round 1)')
    open(os.path.join(OUTD, 'RESULTS_B2.md'), 'w').write('\n'.join(L) + '\n')
    print('wrote', os.path.join(OUTD, 'RESULTS_B2.md'))

if __name__ == '__main__':
    if len(sys.argv) > 1: OUTD = sys.argv[1]
    main()
