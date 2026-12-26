"""research_V0.11 batch D12: writes out/D12/RESULTS_D12.md from out/D12/D12.json and the register (no computation on outcome data beyond
formatting the stored numbers and the alternative readings named in the report)."""
import os, sys, json, math
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

OUTD = os.path.join(lib.OUT, 'D12')

def f(x, d=2, pct=False):
    if x is None: return 'n/a'
    try:
        x = float(x)
        if not math.isfinite(x): return 'n/a'
        return f'{x:.{d}f}' + ('%' if pct else '')
    except Exception: return str(x)

def ci(c, d=2):
    if not c or c[0] is None: return 'n/a'
    return f'[{f(c[0], d)}, {f(c[1], d)}]'

def main():
    D = json.load(open(os.path.join(OUTD, 'D12.json'))); E = D['entries']; L = []
    disc = json.load(open(os.path.join(lib.OUT, 'D6', 'contamination_discount.json')))
    dsr95 = disc['best_annualized_sr_null_q95']
    regs = [json.loads(l) for l in open(os.path.join(lib.OUT, 'trials.jsonl')) if '(batch D12)' in l or 'research_V0.11 D12' in l or 'batch D12 post-run' in l]
    P = L.append
    P('# RESULTS_D12: batch D12, pre-registered diagnostics of the core and trend (research_V0.11)')
    P('')
    X2 = D['fix2']
    P(f"PREREG.md SHA-256 {D['prereg_sha256']} (checked before the run, after it, and before and after fix rounds 1 and 2: {X2['prereg_sha256_after']}, unchanged). "
      f"Code: b_D12.py (the registered run; SHA-256 {X2['bD12_sha256'][:16]}..., not edited after the run), b_D12_fix1.py (fix round 1: one counted D12.1 rerun and a post-run descriptive check; SHA-256 {X2['bD12_fix1_sha256'][:16]}..., not edited after it), "
      f"b_D12_fix2.py (fix round 2, after the adversarial verifier: one counted D12.1 variant with the Ledoit-Wolf studentized CI and one counted rerun of all D12.4 arms; SHA-256 {X2['bD12_fix2_sha256'][:16]}...), "
      f"b_D12_report.py (this file). lib.py, b4_core.py and b_D13.py were imported, not edited. Registered run started {D['started']} UTC ({D['secs']} s, 2 threads, no download); "
      f"fix round 1 at {D['fix1']['utc']} UTC ({D['fix1']['secs']} s); fix round 2 at {X2['utc']} UTC ({X2['secs']} s, 2 threads, no download). Deterministic entries, family `deterministic` (PREREG sections 14 and 26). "
      'Reproduction checks inside the run: the six B4.3 engine runs reproduce out/B4/b43_daily_returns.csv (max |diff| '
      f"{max(v['max_abs_diff'] for k, v in D['checks']['b43_reproduction'].items() if isinstance(v, dict)):.1e} on 4,724 days; the file has 10 significant digits) and the harvest sleeve reproduces "
      f"B4.2's 'none' sleeve at 85 USD (max relative diff {D['checks']['b42_reproduction']['max_rel_diff']:.1e}). "
      f"Reproduction checks in fix round 2: the D12.1 recomputation equals fix round 1 on all {X2['compare_D121_with_fix1']['n_leaves']} leaves (max |diff| {X2['compare_D121_with_fix1']['max_abs_diff_existing']:.1e}); "
      f"the D12.4 rerun reproduces every registered window (span, S1, S2, S3) of every source on all {X2['compare_D124_registered_windows']['n_leaves']} leaves (max |diff| {X2['compare_D124_registered_windows']['max_abs_diff_existing']:.1e}) "
      f"and the stored daily file (max relative diff {X2['checks']['daily_file_reproduction']['max_rel_diff']:.1e}, the file's 8 significant digits); the harvest again reproduces B4.2 ({'ok' if X2['checks']['b42_reproduction']['ok'] else 'NOT ok'}).")
    P('')
    # ------------------------------------------------------------------ verdicts
    e1 = E['D12.1']; e2 = E['D12.2']; e3 = E['D12.3']; e4 = E['D12.4']; e5 = E['D12.5']
    f0 = e1['fees']['f0']; f25 = e1['fees']['f25']
    S = e1['studentized']; s0 = S['fees']['f0']['PRE_POST']; s25 = S['fees']['f25']['PRE_POST']
    P('## Verdict')
    P('')
    P('| entry | hypothesis | result (as pre-registered) | consequence | register status |')
    P('|---|---|---|---|---|')
    P(f"| D12.1 | trend_momentum-H3V (merged H3) | **rule not met at 0%** (G = {f(f0['G'])}; Ledoit-Wolf studentized 95% CI {ci(s0['ci95_sym'])}, the primary method of 2.8; percentile 95% CI {ci(f0['boot']['G_ci95'])}); met at 0.25% (G = {f(f25['G'])}; studentized {ci(s25['ci95_sym'])}; percentile {ci(f25['boot']['G_ci95'])}); the pre-set reading needs both fees | **equal weights stay** in the forward ensemble (no amendment). Reading-dependent: see the flag below | failed (fix round 2 variant on the studentized CI; the registered run and fix round 1 gave the same on the percentile CI) |")
    P(f"| D12.2 | trend_momentum-H7 | output: over 8 major troughs the trend components forgo {f(min(e2['strategies'][k]['total_foregone'] for k in ('R3','R5','ZCombo','EWMAC')))}-{f(max(e2['strategies'][k]['total_foregone'] for k in ('R3','R5','ZCombo','EWMAC')))} log points of the 60-day rebounds and lose {f(-max(e2['strategies'][k]['total_whipsaw'] for k in ('R3','R5','ZCombo','EWMAC')))}-{f(-min(e2['strategies'][k]['total_whipsaw'] for k in ('R3','R5','ZCombo','EWMAC')))} in 16 choppy quarters; V7ns forgoes {f(e2['strategies']['V7ns']['total_foregone'])} and loses {f(-e2['strategies']['V7ns']['total_whipsaw'])} | output only (feeds the owner's expectations and the H1 component discussion) | ran |")
    v = e3['fees']['cex0']['V7ns']
    P(f"| D12.3 | trend_momentum-H9V | output: V7ns slope {f(v['nonoverlap']['slope'])} (non-overlapping 2-year blocks, R² {f(v['nonoverlap']['r2'])}) / {f(v['overlap']['slope'])} (overlapping, NW24 SE {f(v['overlap']['se_slope_nw24'])}); intercept (SR at zero drift) {f(v['nonoverlap']['intercept'])} / {f(v['overlap']['intercept'])}; components slope 0.77-0.96 | output only (owner's forward expectations) | ran |")
    killed_rows = [k for k, x in e4['sources'].items() if x['label'] == 'edge killed in S3' and not x['reference']]
    q = e4['sources']['p9_dir0e']
    P(f"| D12.4 | ml_forecasting-H9 | **edge**: {', '.join(e4['edge_sources'])}; **edge killed in S3**: {', '.join(killed_rows) if killed_rows else 'none'}; **average exposure**: {', '.join(k for k, x in e4['sources'].items() if x['label'] == 'average exposure' and not x['reference'])} | labels as written; p9_dir0e's S3 kill is read on 2.3's Coin Metrics window ({q['kill_window_dates'][0]}..{q['kill_window_dates'][1]}: excess {f(q['S3_cm']['excess_yr'], 1)}%/yr; after it 'S3 kill not applicable (inputs missing)'; on the full S3, the registered reading, it was 'edge killed in S3'); excess is gross of costs for the board sources (net of 2 bp per unit of turnover printed beside; break-even cost printed); reading-dependent for 5 of the 7 edge labels (S2 alone does not exclude 0) | passed (at least one source keeps an edge label; fix round 2 rerun; the registered run gave the same status) |")
    P(f"| D12.5 | books_systematic-H12V | no module has both its monthly and its annual skew 90% CI entirely below 0 (monthly skew is positive for V7ns, the crash-buy, the ladder and the harvest; negative but with a CI across 0 for the range bid) | **the R13 skew budget applies to no module** | failed (budget applies to none) |")
    P('')
    P(f"Vault: D12.1, D12.2, D12.4 and D12.5 read S3 (2025-12-09..2026-12-08); one vault_open was counted for the run, one more for fix round 1 (D12.1 recomputed its S3 numbers) and one more for fix round 2 (D12.1 and D12.4 recomputed theirs). Every S3 number below is kill-only or descriptive; the contamination discount of D6.3 (2.11 e) is printed beside them: an S3 annualized Sharpe ratio or t below {f(dsr95)} is consistent with selection noise (D6.3, K = {disc['K']}).")
    P('')
    P('Crash registry: no D12 entry uses a crash-registry event (D12.2\'s troughs are price swing lows defined for this entry, not E/F events of 2.7), so the borderline set of L.1 does not apply here.')
    P('')
    P('### Flags for the owner or the architect (reading-dependent results)')
    P('')
    oneside = all(e1['fees'][k]['G'] >= .3 and S['fees'][k]['PRE_POST']['ci90_sym'][0] > 0 for k in ('f0', 'f25'))
    P(f"- **D12.1: the decision depends on two readings fixed before the run.** The rule ('fast lose >= 0.3 more Delta-Sharpe than slow with a bootstrap CI excluding 0') was read (a) at both fee levels and (b) with the two-sided 95% CI, because the hypothesis states a two-sided prior; both readings are written in b_D12.py's docstring, which predates the registered run. Under (a)+(b) the rule fails at 0% only (Ledoit-Wolf studentized 95% CI lower bound {f(s0['ci95_sym'][0], 3)}; the registered percentile CI gave {f(f0['boot']['G_ci95'][0], 3)}) and equal weights stay. With a one-sided 5% reading (the 90% two-sided CI), G clears the bar at both fees (studentized 90% CI at 0%: {ci(s0['ci90_sym'], 3)}, one-sided p {f(s0['p_one_pos'], 3)}; at 0.25%: {ci(s25['ci90_sym'], 3)}; percentile 90% CIs {ci(f0['boot']['G_ci90'])} and {ci(f25['boot']['G_ci90'])}) {'and' if oneside else 'but'} the S3 statistic has the same sign at both fees (G_S3 {f(f0['G_S3'])} / {f(f25['G_S3'])}, studentized SE {f(S['fees']['f0']['PRE_S3']['se'])} / {f(S['fees']['f25']['PRE_S3']['se'])}), so the slow tilt would have been proposed; reading the rule at 0.25% alone would also have proposed it on the symmetric studentized CI and the percentile CI, though not on the equal-tailed studentized CI ({ci(s25['ci95_eqt'], 3)}). The rule also fails at the measured primary fee (0%) alone, so 'equal weights stay' holds under the two most natural readings (both fees, or the measured fee). The registered result is 'equal weights stay'. The point estimates say the decay after 2021-11 sits in the lookbacks of 5 to 30 days (loss 0.30 to 1.15 Delta-Sharpe across the two fees), while 60 to 360 days lost at most 0.08; the 30-day lookback is in SLOW by the entry's own split (<= 20 days fast), which lowers G. Owner or architect review is advised before any later PREREG cites D12.1 either way.")
    alt = [k for k, x in e4['sources'].items() if not x['reference'] and x['label'] == 'edge' and all((x[w].get('boot') or {}).get('ci95_yr', [None])[0] is not None and x[w]['boot']['ci95_yr'][0] > 0 for w in ('S1', 'S2'))]
    nedge = len(e4['edge_sources']); TO = D['post_run_turnover']
    P(f"- **D12.4: {nedge - len(alt)} of the {nedge} edge labels rest on S1.** The rule was read on each source's whole pre-S3 span (fixed before the run). Read separately in S1 and S2 (both 95% CIs above 0), only {' and '.join(alt)} keep the label; the ladder, p9_dir0, p9_dir0e, gbm28 and analog2 have S2 CIs that include 0. The board sources' excess is gross of costs (the entry fixes no cost model). Net of 2 bp per unit of one-way turnover on each source's own grid (the engine's slippage, 2.6; fix round 2, descriptive, decides nothing) the four board edge sources keep span CIs above 0 (lower bounds: p9_dir0 {f(e4['sources']['p9_dir0']['net2bp']['span']['boot']['ci95_yr'][0], 1)}, p9_dir0e {f(e4['sources']['p9_dir0e']['net2bp']['span']['boot']['ci95_yr'][0], 1)}, gbm28 {f(e4['sources']['gbm28']['net2bp']['span']['boot']['ci95_yr'][0], 1)}, analog2 {f(e4['sources']['analog2']['net2bp']['span']['boot']['ci95_yr'][0], 1)} %/yr), but the two hourly p9 books are negative net in S2 (p9_dir0 {f(e4['sources']['p9_dir0']['net2bp']['S2']['excess_yr'], 1)}, p9_dir0e {f(e4['sources']['p9_dir0e']['net2bp']['S2']['excess_yr'], 1)} %/yr). The post-run turnover check (decides nothing) shows that p9_dir0's hourly book turns over about {f(TO['p9_dir0']['turnover_yr'], 0)} times a year one-way and breaks even at about {f(TO['p9_dir0']['breakeven_cost_bp'], 1)} bp per unit of turnover and p9_dir0e at about {f(TO['p9_dir0e']['breakeven_cost_bp'], 1)} bp, both below the 0.25% declared taker fee; gbm28 and analog2 break even at about {f(TO['gbm28']['breakeven_cost_bp'], 0)} bp. An 'edge' label here says the timing is not average exposure; it is not a claim that the source pays its costs.")
    P(f"- **D12.4: p9_dir0e's label depends on the S3 window (fix round 2, D-D12-11).** Its three Coin Metrics inputs end on 2026-05-23, and 2.3 cuts S3 for Coin Metrics sources there. On that window its S3 excess is {f(q['S3_cm']['excess_yr'], 1)}%/yr ({q['S3_cm']['n']} days, mean exposure {f(q['S3_cm']['ebar'])}), so it keeps 'edge'. On {q['S3_post_cm']['first']}..{q['S3_post_cm']['last']}, after its on-chain inputs stop, the model runs with those features missing (mean exposure {f(q['S3_post_cm']['ebar'])}) and its excess is {f(q['S3_post_cm']['excess_yr'], 1)}%/yr; this part is 'S3 kill not applicable (inputs missing)'. On the full S3 (the registered reading) it is {f(q['S3']['excess_yr'], 1)}%/yr, which would kill it. Read the 'edge' label with its other caveats: its S2 CI includes 0 ({f(q['S2']['excess_yr'], 1)} {ci(q['S2']['boot']['ci95_yr'], 1)}) and it breaks even at about {f(TO['p9_dir0e']['breakeven_cost_bp'], 1)} bp per unit of turnover. The register status (passed) does not depend on it.")
    P('')
    # ------------------------------------------------------------------ D12.1
    P('## D12.1 trend_momentum-H3V: fast vs slow decay of the Zarattini lookbacks')
    P('')
    P("Each lookback n is B4.3's fidelity-gated Zarattini model (entry when the close equals the n-day high, ratcheting Donchian-midline trailing stop), binary, cap 1, position known at the close and held over the next day; cost = fee + 2 bp per unit of exposure change. Engine close (Coin Metrics PriceUSD before 2011-08-18). Delta-Sharpe = SR(model) - SR(hold), annualized with 365 days. PRE = 2015-01-01..2021-10-31, POST = 2021-11-01..2025-12-08. Loss = dSR(PRE) - dSR(POST) (positive: the lookback lost after 2021-11). G = mean loss of {5, 10, 20} - mean loss of {30, 60, 90, 150, 250, 360}. Stationary bootstrap, independent in PRE and POST, the same draws for the ten series and both fees, 5,000 draws, mean block "
      f"{f(f0['boot']['blocks']['PRE'], 0)} days (the floor; Politis-White on the fast-minus-slow spread). Seed 20261216 + 1201 = 20262417. "
      "**Primary CI (fix round 2, D-D12-12): the Ledoit-Wolf studentized time-series bootstrap that 2.8 names for Sharpe differences.** G is a contrast of Sharpe ratios (hold cancels exactly in G), G = c'(SR_PRE - SR_POST) with c = 1/3 on {5, 10, 20} and -1/6 on {30..360}; per-day ratios with the population SD (Ledoit-Wolf 2008); SE by the delta method with a Bartlett HAC of lag b in each window (lib_stats.ledoit_wolf_sharpe's choice), the two windows independent; circular block bootstrap, block b = "
      f"{S['blocks']['PRE']} days in each window, the same draws at both fees, {S['B']:,} draws, seed 20262417; in each draw the natural block-bootstrap SE (block sums, as lib_stats.ledoit_wolf_sharpe) and t* = (G* - G) / SE*. "
      "CI = G +- q95(|t*|) SE (symmetric, Ledoit-Wolf 2008); the equal-tailed studentized interval and the registered percentile interval are printed beside. The rule is read on the symmetric studentized CI.")
    P('')
    for fk, lab in (('f0', '0% fee + 2 bp'), ('f25', '0.25% fee + 2 bp')):
        x = e1['fees'][fk]; t = x['table']
        P(f'**{lab}** (hold SR: PRE {f(t["PRE"]["sr_hold"])}, POST {f(t["POST"]["sr_hold"])}, 2015-2025 {f(t["FULL"]["sr_hold"])}, 2014 {f(t["Y2014"]["sr_hold"])}, S3 {f(t["S3"]["sr_hold"])})')
        P('')
        P('| lookback | dSR PRE | dSR POST | loss | loss 95% CI (percentile) | dSR 2015-2025 | dSR 2014 | dSR S3 (kill-only) | exposure 2015-2025 | changes/yr |')
        P('|---|---|---|---|---|---|---|---|---|---|')
        for n in e1['lookbacks']:
            s = str(n)
            P(f"| {n}{' (fast)' if n in e1['fast'] else ''} | {f(t['PRE']['dsr'][s])} | {f(t['POST']['dsr'][s])} | {f(x['loss'][s])} | {ci(x['boot']['loss_ci95'][s])} | {f(t['FULL']['dsr'][s])} | {f(t['Y2014']['dsr'][s])} | {f(t['S3']['dsr'][s])} | {f(t['FULL']['mean_exposure'][s])} | {f(t['FULL']['changes_yr'][s], 1)} |")
        P('')
        y = S['fees'][fk]['PRE_POST']; y3 = S['fees'][fk]['PRE_S3']
        P(f"G = {f(x['G'], 3)}. **Ledoit-Wolf studentized (primary, 2.8):** SE {f(y['se'], 3)} (HAC delta method), t = {f(y['t'], 2)}, 95% CI {ci(y['ci95_sym'], 3)}, 90% CI {ci(y['ci90_sym'], 3)}; equal-tailed 95% CI {ci(y['ci95_eqt'], 3)}; bootstrap p two-sided {f(y['p_two'], 3)}, one-sided (G > 0) {f(y['p_one_pos'], 3)} (G with the population SD: {f(y['G'], 4)}). "
          f"Registered percentile bootstrap (beside): SE {f(x['boot']['G_se'], 3)}; 95% CI {ci(x['boot']['G_ci95'], 3)}; 90% CI {ci(x['boot']['G_ci90'], 3)}. "
          f"Rule (G >= 0.3 and the 95% CI's lower bound > 0): **{'met' if y['rule_met'] else 'not met'}** on the studentized CI ({'met' if x['rule_met'] else 'not met'} on the percentile CI; {'met' if y['rule_met_eqt'] else 'not met'} on the equal-tailed studentized CI). Opposite direction (slow lost >= 0.3 more, CI below 0): {'met' if y['opposite_met'] else 'not met'}. "
          f"S3 (kill-only, PRE vs S3): G_S3 = {f(x['G_S3'], 3)} (studentized SE {f(y3['se'], 3)}, 95% CI {ci(y3['ci95_sym'], 3)}; percentile SE {f(x['boot']['G_S3_se'], 3)}, 95% CI {ci(x['boot']['G_S3_ci95'], 3)}); S3 Delta-Sharpe of the flat lookbacks (250 and 360 held cash all of S3) equals minus hold's S3 Sharpe. Contamination discount (D6.3): {f(dsr95)}.")
        P('')
    P(f"**Decision: {e1['decision']}** (on the studentized CI; the registered percentile CI gave the same decision). The rule holds at 0.25% but not at 0%, and the pre-set reading needs both fees; the S3 kill therefore does not apply (it would not have killed: G_S3 > 0 at both fees). 2014 (reported separately): at 0% the fast lookbacks beat hold by 0.46-1.21 Sharpe in a year when hold's Sharpe was {f(f0['table']['Y2014']['sr_hold'])}; the 150-360-day models held cash all year (Delta-Sharpe = minus hold's).")
    P('')
    # ------------------------------------------------------------------ D12.2
    P('## D12.2 trend_momentum-H7: episode attribution of trend crash costs (output only)')
    P('')
    P("Strategies at 85 USD cex0 from 2014-01-01 (engine): V7ns (the L.5 benchmark) and B4.3's components R3, R5, ZCombo (form a), EWMAC as the whole target with the range bid off; the B4.3 ensemble and blend are reference rows. Exposure = the engine's end-of-day exposure (in force during the day). "
      "Major troughs: zigzag swing lows (30% reversal) with a decline >= 50% from the preceding swing high, 2014-01-01..2025-12-08; reference: all-time-high drawdown troughs of depth >= 50%. Foregone F = hold's 60-day log return after the trough minus the strategy's (log points; positive = missed rebound). "
      "Choppy quarters: the lowest third (16 of 48) of calendar quarters 2014Q1..2025Q4 by Kaufman efficiency ratio of the daily close. Whipsaw W = the strategy's log return in the quarter minus that of a constant exposure at its own mean exposure in the quarter (negative = timing lost).")
    P('')
    P('Major troughs (zigzag): ' + '; '.join(f"{t['trough']} ({f(t['decline'] * 100, 0)}% from {t['peak']})" for t in e2['troughs_zigzag']) + '. Reference (all-time-high drawdowns >= 50%): ' + '; '.join(f"{t['trough']} ({f(t['decline'] * 100, 0)}%)" for t in e2['troughs_ath']) + '. No major trough has its 60 days in S3.')
    P('')
    P('Choppy quarters (ER, BTC log return): ' + '; '.join(f"{q['quarter']} ({f(q['er'], 3)}, {f(q['btc_log_return'], 3)})" for q in e2['quarters'] if q['choppy']) + '.')
    P('')
    P('| strategy | foregone over 8 major troughs (log pts) | per trough | ATH reference (4 troughs) | whipsaw over 16 choppy quarters (log pts) | per quarter | whipsaw share of the two costs |')
    P('|---|---|---|---|---|---|---|')
    for k, o in e2['strategies'].items():
        P(f"| {k}{' (reference)' if k in e2['reference_rows'] else ''} | {f(o['total_foregone'], 3)} | {f(o['mean_foregone_per_trough'], 3)} | {f(o['total_foregone_ath'], 3)} | {f(o['total_whipsaw'], 3)} | {f(o['mean_whipsaw_per_quarter'], 3)} | {f(o['whipsaw_share'], 2)} |")
    P('')
    P('Per trough: F (log points) / mean exposure over the 60 days / first day with exposure >= 0.5 (- = not within 60 days):')
    P('')
    names = list(e2['strategies'])
    P('| trough | hold 60-day log return | ' + ' | '.join(names) + ' |')
    P('|---|---|' + '---|' * len(names))
    for t in e2['troughs_zigzag']:
        tt = t['trough']; h = e2['strategies']['V7ns']['troughs'][tt]['hold']
        cells = []
        for k in names:
            a = e2['strategies'][k]['troughs'].get(tt)
            cells.append(f"{f(a['F'])} / {f(a['mean_exposure'])} / {a['first_day_exp_ge_half'] if a['first_day_exp_ge_half'] is not None else '-'}" if a else 'n/a')
        P(f'| {tt} | {f(h)} | ' + ' | '.join(cells) + ' |')
    P('')
    P('Per choppy quarter: W (log points) / exposure changes:')
    P('')
    P('| quarter | hold log return | ' + ' | '.join(names) + ' |')
    P('|---|---|' + '---|' * len(names))
    for q in e2['quarters']:
        if not q['choppy']: continue
        cells = [f"{f(e2['strategies'][k]['choppy'][q['quarter']]['W'], 3)} / {e2['strategies'][k]['choppy'][q['quarter']]['changes']}" for k in names]
        P(f"| {q['quarter']} | {f(e2['strategies']['V7ns']['choppy'][q['quarter']]['hold'], 3)} | " + ' | '.join(cells) + ' |')
    P('')
    P("Reading: for the four trend components the rebound missed after major troughs costs 2.7-4.1 times what whipsaw in choppy quarters costs (whipsaw share 0.20-0.27); V7ns is back at >= 0.5 exposure on the first day after 6 of the 8 troughs and forgoes a quarter or less of what the components forgo, while its whipsaw loss is half theirs or less. The blend sits between. This is the trade-off the H1 component choice faces; it is output only.")
    P('')
    # ------------------------------------------------------------------ D12.3
    P('## D12.3 trend_momentum-H9V: drift attribution (output only)')
    P('')
    P("Rolling Sharpe ratios (daily simple returns, 365-day annualization) of each series regressed on hold's. Non-overlapping: 2014-15, 2016-17, 2018-19, 2020-21, 2022-23, 2024-01-01..2025-12-08 (6 points, classical SE). Overlapping: 730-day windows ending on 121 month ends 2015-12-31..2025-11-30 and 2025-12-08 (Newey-West SE, lag 24; lag 36 beside). Engine runs at 85 USD.")
    P('')
    for fk in ('cex0', 'cex25'):
        o = e3['fees'][fk]
        P(f"**{fk}** (hold's Sharpe 2014-01-01..2025-12-08: {f(o['hold_full_sr'])}{"; the cex25 series are B4.3's published runs" if fk == 'cex25' else "; this batch's engine reruns"})")
        P('')
        P('| series | full Sharpe | slope (non-overlap) | SE | intercept | SE | R² | slope (overlap) | NW24 SE | NW36 SE | intercept | NW24 SE | R² |')
        P('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for k, x in o.items():
            if not isinstance(x, dict): continue
            a = x['nonoverlap']; b = x['overlap']
            P(f"| {k}{' (reference)' if k in ('EWMAC', 'ensemble') else ''} | {f(x['full_sr'])} | {f(a['slope'])} | {f(a['se_slope'])} | {f(a['intercept'])} | {f(a['se_intercept'])} | {f(a['r2'])} | {f(b['slope'])} | {f(b['se_slope_nw24'])} | {f(b['se_slope_nw36'])} | {f(b['intercept'])} | {f(b['se_intercept_nw24'])} | {f(b['r2'])} |")
        P('')
    o = e3['fees']['cex0']
    P('2-year block Sharpe ratios (cex0): hold ' + ', '.join(f(x) for x in o['V7ns']['nonoverlap']['sr_hold']) + '; ' + '; '.join(f"{k} " + ', '.join(f(x) for x in o[k]['nonoverlap']['sr']) for k in ('V7ns', 'R3', 'R5', 'ZCombo')) + '.')
    P('')
    a = o['V7ns']['nonoverlap']
    P(f"For the owner's forward expectations: about {f(a['slope'] * 100, 0)}% of a change in BTC's own Sharpe ratio carries into V7ns's (overlapping: {f(o['V7ns']['overlap']['slope'] * 100, 0)}%), and V7ns's Sharpe at zero drift is about {f(a['intercept'])} (overlapping {f(o['V7ns']['overlap']['intercept'])}). Example: if hold's Sharpe halves from its 2014-2025 level of {f(o['hold_full_sr'])} to {f(o['hold_full_sr'] / 2)}, the regression expects V7ns's 2-year Sharpe near {f(a['intercept'] + a['slope'] * o['hold_full_sr'] / 2)} (against {f(o['V7ns']['full_sr'])} in 2014-2025). The trend components lean more on drift (slopes 0.77-0.96, intercepts 0.24-0.54), close to Carver's 0.7-0.9 range for good trend converters (R5's overlapping slope is 0.96); the slopes and intercepts rest on six non-overlapping points and are imprecise.")
    P('')
    # ------------------------------------------------------------------ D12.4
    P('## D12.4 ml_forecasting-H9: beta vs timing of every timing source')
    P('')
    P("Per source on its own pre-S3 span: excess = mean(r - ebar R) x 365 with ebar = the source's mean daily exposure in the sample (the constant-exposure benchmark), stationary-bootstrap 95% CI; Jensen alpha (OLS r on R, x 365) and Treynor-Mazuy gamma (r on R and R²), Newey-West t (lag max(10, horizon)). Engine and sleeve sources include their simulators' 2 bp costs; the board sources are gross (no cost). "
      "Board calls: long when the call leans long (p >= 0.5; lean +1 for the crowd sources), each call holds 1/H of the book over its horizon; the crowd sources read the metrics row of t-2 (D13.3's strict join, the live collector's lag). Rule: 'edge' iff the span's excess > 0 with the 95% CI above 0, then the S3 kill (2.3); otherwise 'average exposure'. Rows marked (ref) and the next-call variants are reference rows and do not decide the status.")
    P('')
    T = D['post_run_turnover']
    P('| source | label | span | days | ebar | mean return %/yr | average-exposure part %/yr | excess %/yr | 95% CI | fixed-b t | Jensen alpha %/yr (t) | beta | TM gamma (t) | excess S1 [95% CI] | excess S2 [95% CI] | excess S3, kill window (kill-only) | turnover/yr | break-even bp |')
    P('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for k, x in e4['sources'].items():
        s = x['span']; b = s.get('boot') or {}; tt = T.get(k, {})
        def w(n):
            y = x[n]
            return f"{f(y['excess_yr'], 1)} {ci((y.get('boot') or {}).get('ci95_yr'), 1)}" if y.get('n', 0) >= 60 else 'n/a'
        c23 = 'S1_23' in x; kw = x.get('kill_window', 'S3')
        P(f"| {k} | {x['label']}{' (contradicted in S3)' if x.get('contradicted_in_S3') else ''} | {s['first']}..{s['last']} | {s['n']} | {f(s['ebar'])} | {f(s['mean_r_yr'], 1)} | {f(s['avg_exposure_part_yr'], 1)} | {f(s['excess_yr'], 1)} | {ci(b.get('ci95_yr'), 1)} | {f(s.get('excess_t_fixedb'))} | {f(s['jensen']['alpha_yr'], 1)} ({f(s['jensen']['alpha_t_nw'])}) | {f(s['jensen']['beta'])} | {f(s['tm']['gamma'])} ({f(s['tm']['gamma_t_nw'])}) | {w('S1_23' if c23 else 'S1')}{' (2.3 Binance window)' if c23 else ''} | {w('S2_23' if c23 else 'S2')}{' (2.3 Binance window)' if c23 else ''} | {w(kw)}{' (2.3 Coin Metrics window)' if kw == 'S3_cm' else ''} | {f(tt.get('turnover_yr'), 0)} | {f(tt.get('breakeven_cost_bp'), 1)} |")
    P('')
    P(f"S1 and S2 follow 2.3's window for each source's data: the standard split for every source except the two crowd sources and their variants, which read Binance metrics files and use 2.3's Binance window (S1 from the first call, 2020-12-01, to 2023-06-30; S2 2023-07-01..2025-12-08; fix round 2, D-D12-13; their standard-split numbers are in the last table below). S3 excesses are kill-only and are shown on each source's kill window: the full S3 for every source except p9_dir0e and its variant, whose Coin Metrics inputs end on 2026-05-23 (2.3's Coin Metrics window; D-D12-11). Contamination discount (D6.3) {f(dsr95)} in annualized Sharpe units. Turnover and break-even (post-run descriptive check, infrastructure, decides nothing; D-D12-8): one-way turnover a year on the source's own grid (engine sources and the harvest: from daily exposure, a lower bound; the ladder: lots of 1/5 of the starting sleeve, approximate); break-even = the extra one-way cost per unit of turnover at which the span's excess would be 0. Board sources recomputed: {', '.join(k for k in e4['board_info'])}; not timing sources here: mag_1d, mag_7d, mag_1d_cal (volatility, not direction), ai / ai_local and arena_meta (not reproducible, D13.3), the board's v7 row (= V7ns); the other directional board sources and why they are not here: D-D12-5.")
    P('')
    P('**S3 split at the end of the Coin Metrics data (2.3; fix round 2, D-D12-11).** Every source whose span has an edge label before S3 (the S3 kill applies only to them), on the full S3, on 2.3\'s Coin Metrics window and after it. The kill window is the full S3 unless the source reads Coin Metrics columns without a coded fallback; the column \'label, Coin Metrics window\' applies that window to every source for comparison only.')
    P('')
    P('| source | Coin Metrics inputs | kill window | S3 full: excess [95% CI] (ebar) | 2025-12-09..2026-05-23 | 2026-05-24..2026-12-08 | label, full S3 (registered reading) | label, Coin Metrics window | label as applied |')
    P('|---|---|---|---|---|---|---|---|---|')
    for k, x in e4['sources'].items():
        if not x['edge_pre_s3']: continue
        def w3(n):
            y = x[n]
            return f"{f(y['excess_yr'], 1)} {ci((y.get('boot') or {}).get('ci95_yr'), 1)} ({f(y['ebar'])}, {y['n']} d)" if y.get('n', 0) >= 60 else 'n/a'
        P(f"| {k} | {x.get('cm_inputs') or 'none'} | {x['kill_window_dates'][0]}..{x['kill_window_dates'][1]} | {w3('S3')} | {w3('S3_cm')} | {w3('S3_post_cm')}{' (S3 kill not applicable: inputs missing)' if x['kill_window'] == 'S3_cm' else ''} | {x['label_full_s3']} | {x['label_cm_s3']} | **{x['label']}** |")
    P('')
    P("The engine sources (V7ns, and the range bid, harvest and swing, which are average exposure so the kill does not apply) also read Coin Metrics columns, but the frozen engine replaces a missing MVRV by the 200-day ratio (reverse_bot_v2.value_percentile), so its S3 path after 2026-05-23 is the bot's own coded behaviour, read on the full S3 as in B4; V7ns's label is the same on either window. p9_dir0e has no such fallback: after 2026-05-25 (the 2-day lag) its three on-chain features are missing and the model is a different, unvalidated one. The criterion was fixed by the inputs, not by the outcome, and the registered full-S3 reading is printed beside. p9_dir0's next-call variant reads no Coin Metrics column, so its full-S3 kill stands.")
    P('')
    P('**Board sources net of 2 bp per unit of one-way turnover** (fix round 2, D-D12-13; descriptive, decides nothing, the entry fixes no cost model): the cost is charged on the source\'s own decision grid at each exposure change (the engine\'s 2 bp slippage, 2.6; the first exposure, and the first after a day without a call, is entered from cash); S1 and S2 as in the main table. Turnover here is per year of sample days, the unit in which the excess is annualized; for the crowd sources, which have 283 (next-call variants 315) days without a call in their span (dropped from their sample, as in the registered mapping), it is higher than the main table\'s calendar-year turnover.')
    P('')
    P('| source | turnover per sample year (span) | gross excess span [95% CI] | net excess span [95% CI] | net S1 [95% CI] | net S2 [95% CI] |')
    P('|---|---|---|---|---|---|')
    for k, x in e4['sources'].items():
        if 'net2bp' not in x: continue
        nb = x['net2bp']
        def wn(y): return f"{f(y['excess_yr'], 1)} {ci((y.get('boot') or {}).get('ci95_yr'), 1)}" if y.get('n', 0) >= 60 else 'n/a'
        P(f"| {k} | {f(nb['turnover_yr'], 0)} | {wn(x['span'])} | {wn(nb['span'])} | {wn(nb['S1'])} | {wn(nb['S2'])} |")
    P('')
    P('**Crowd sources: 2.3\'s Binance window against the standard split** (fix round 2, D-D12-13). The labels read the whole span and are the same either way.')
    P('')
    P('| source | S1 2.3 (2020-12-01..2023-06-30) | S2 2.3 (2023-07-01..2025-12-08) | standard S1 (2020-12-01..2021-12-31) | standard S2 (2022-01-01..2025-12-08) |')
    P('|---|---|---|---|---|')
    for k, x in e4['sources'].items():
        if 'S1_23' not in x: continue
        def wc(y): return f"{f(y['excess_yr'], 1)} {ci((y.get('boot') or {}).get('ci95_yr'), 1)} ({y['n']} d)" if y.get('n', 0) >= 60 else 'n/a'
        P(f"| {k} | {wc(x['S1_23'])} | {wc(x['S2_23'])} | {wc(x['S1'])} | {wc(x['S2'])} |")
    P('')
    P(f"Reading. V7ns earns about 24 points a year more than a constant exposure at its own average exposure (0.68), in S1 and in S2 separately; its Treynor-Mazuy gamma is not significant, so the excess is not convex timing but a lower beta with a positive alpha. The crash-buy's excess is timing in both windows (net of the simulator's 2 bp spread), but its S2 size is about a seventh of its S1 size. The ladder, p9_dir0, p9_dir0e, gbm28 and analog2 keep the label on the whole span while their S2 CIs include 0; net of 2 bp per unit of turnover the four board edge sources keep span CIs above 0, but the hourly p9 books are negative net in S2 and would not survive the declared 0.25% fee. p9_dir0e keeps its label on 2.3's Coin Metrics S3 window and would have lost it on the full S3 (the S3 after its inputs stop is not applicable); its excess after 2026-05-23 comes from a model running without its on-chain features. The range bid, the harvest, the two crowd sources and the swing are average exposure; the range bid and the harvest show negative Treynor-Mazuy gamma (t {f(e4['sources']['range-bid']['span']['tm']['gamma_t_nw'])} and {f(e4['sources']['harvest-85']['span']['tm']['gamma_t_nw'])}), the short-volatility shape a dip-buying sleeve is expected to have.")
    P('')
    # ------------------------------------------------------------------ D12.5
    P('## D12.5 books_systematic-H12V: skew of every module at matched horizons')
    P('')
    P("Non-overlapping blocks of 1, 7, 30 and 365 days anchored at the span's end (2025-12-08), returns compounded (the range bid, a difference of account returns, summed). Skew = adjusted Fisher-Pearson G1; 90% CI = stationary bootstrap of the block series (mean block max(Politis-White, ceil(10/h)), 5,000 draws); trimmed = G1 without the k = max(1, floor(1% n)) largest and smallest blocks; Bowley quartile skew and the overlapping-window skew for reference. Rule: the R13 skew budget applies only if the 30-day and 365-day CIs both lie entirely below 0.")
    P('')
    P('| module | horizon | blocks | skew | 90% CI | trimmed | Bowley | overlapping |')
    P('|---|---|---|---|---|---|---|---|')
    for k, x in e5['modules'].items():
        for h in ('h1', 'h7', 'h30', 'h365'):
            c = x['span'][h]
            P(f"| {k} | {h[1:]} d | {c['n']} | {f(c['skew'])} | {ci(c.get('ci90'))} | {f(c.get('trimmed'))} | {f(c.get('bowley'))} | {f(c.get('overlap_skew'))} |")
    P('')
    P('| module | span | R13 budget applies | S3 skew 1 d [90% CI] | S3 7 d | S3 30 d (12 blocks) |')
    P('|---|---|---|---|---|---|')
    for k, x in e5['modules'].items():
        s3 = x['S3']
        P(f"| {k} | {x['span']['first']}..{x['span']['last']} | {'yes' if x['budget_applies'] else 'no'}{' (reference row)' if x['reference'] else ''} | {f(s3['h1']['skew'])} {ci(s3['h1'].get('ci90'))} | {f(s3['h7']['skew'])} {ci(s3['h7'].get('ci90'))} | {f(s3['h30']['skew'])} {ci(s3['h30'].get('ci90'))} |")
    P('')
    P("Reading. At the monthly horizon V7ns, v7z, the crash-buy, the ladder and the 85 USD harvest have positive skew with CIs above 0; the range bid's monthly skew is negative but its CI crosses 0; nothing is significantly negative at the monthly horizon, so the budget applies to no module. Daily skew is negative for V7ns, the range bid and the harvest (point estimates; CIs cross 0); for V7ns and the harvest it turns positive by the monthly horizon (Carver's pattern), while the range bid's stays negative at every horizon up to a month. The annual horizon has only 9-11 blocks; its CIs are wide and their upper ends sit near the point estimates (a small-sample percentile bootstrap of a skew), so the annual condition carries little information either way.")
    P('')
    # ------------------------------------------------------------------ deviations
    P('## Deviations and choices the PREREG leaves open (2.14)')
    P('')
    for d in DEVS(D): P(f'- {d}')
    P('')
    # ------------------------------------------------------------------ trials
    P('## Trial records (2.9)')
    P('')
    P('Register: out/trials.jsonl (written through trials.Trials). Every D12 line:')
    P('')
    P('| time (UTC) | key | kind | family | name | status | n | note |')
    P('|---|---|---|---|---|---|---|---|')
    for r in regs:
        P(f"| {r['t']} | {r['key'][:16]} | {r['kind']} | {r['family']} | {r['name']} | {r['status']} | {r.get('n', '')} | {r.get('note', '') or ''} |")
    P('')
    P('Counted: 5 deterministic tests (D12.1-D12.5), 3 deterministic variants (fix round 1: the D12.1 rerun; fix round 2: the D12.1 studentized CI and the D12.4 rerun), 1 infrastructure line (the post-run turnover check; decides nothing), 3 vault_open lines (vault_2025). D12 adds nothing to any F-* family N (deterministic family).')
    P('')
    P('## Verification log')
    P('')
    P('**Fix round 1** (before the adversarial verifier): the zero-variance Sharpe bug of D12.1 (D-D12-7: fixed, counted rerun, decision unchanged) and the post-run turnover check of D12.4 (D-D12-8: infrastructure, decides nothing).')
    P('')
    P('**Fix round 2** (the adversarial verifier: five findings, all minor):')
    P('')
    for i, (what, outcome) in enumerate(VLOG(D), 1): P(f'{i}. **{what}** Outcome: {outcome}')
    P('')
    P('## Files')
    P('')
    P('- out/D12/D12.json: every number (entries: D12.1 with the studentized block, D12.4 from the fix round 2 rerun; superseded: the registered D12.1 and D12.4 results and fix round 1\'s D12.1; fix1 and fix2 with their leaf-by-leaf comparisons and checks; post_run_turnover; keys, keys_fix1, keys_fix2).')
    P('- out/D12/D12_1_lookbacks.csv (fix-round numbers, unchanged in fix round 2), D12_1_studentized.csv (fix round 2), D12_2_episodes.csv, D12_3_rolling_sr.csv, D12_4_sources.csv (fix round 2: every window, including S3_cm, S3_post_cm, S1_23, S2_23 and the net-of-2-bp rows), D12_4_daily.csv.gz (daily r, R and exposure of every D12.4 source; fix round 2 adds r_net2bp for the board sources), D12_5_skew.csv, run_log.txt.')
    P('- Code: research_V0.11/b_D12.py, b_D12_fix1.py, b_D12_fix2.py, b_D12_report.py.')
    open(os.path.join(OUTD, 'RESULTS_D12.md'), 'w').write('\n'.join(L) + '\n')
    print('written', len(L), 'lines')

def VLOG(D):
    e4 = D['entries']['D12.4']['sources']; q = e4['p9_dir0e']; S = D['entries']['D12.1']['studentized']['fees']
    s0 = S['f0']['PRE_POST']; s25 = S['f25']['PRE_POST']; C4 = D['fix2']['compare_D124_registered_windows']
    return [
        ("D12.4: p9_dir0e's 'edge killed in S3' used the full S3 although its on-chain inputs come from Coin Metrics, for which 2.3 cuts S3 at 2026-05-23; the departure was not recorded.",
         f"accepted and fixed (D-D12-11). All D12.4 arms were rerun as a counted variant; the registered windows reproduce exactly ({C4['n_changed']} changed leaves). The S3 kill of p9_dir0e and its variant is read on 2025-12-09..2026-05-23: excess {f(q['S3_cm']['excess_yr'], 1)}%/yr ({q['S3_cm']['n']} days), so the label is **edge**; 2026-05-24..2026-12-08 ({f(q['S3_post_cm']['excess_yr'], 1)}%/yr, mean exposure {f(q['S3_post_cm']['ebar'])} against {f(q['S3_cm']['ebar'])}) is 'S3 kill not applicable (inputs missing)'. The full-S3 reading ({f(q['S3']['excess_yr'], 1)}%/yr, 'edge killed in S3') is printed beside. The caveats go with the label: the S2 CI includes 0 ({ci(q['S2']['boot']['ci95_yr'], 1)}) and break-even is about {f(D['post_run_turnover']['p9_dir0e']['breakeven_cost_bp'], 1)} bp per unit of turnover. The verifier's numbers (+26.8 / -29.9 / -2.4, exposure 0.60 to 0.47) are reproduced. V7ns ({f(e4['V7ns']['S3_cm']['excess_yr'], 1)} on the Coin Metrics window, {f(e4['V7ns']['S3']['excess_yr'], 1)} on the full S3) and the range bid keep their labels either way. The register status (passed) does not change."),
        ("D12.1 built its CI with a plain percentile stationary bootstrap, while 2.8 names the Ledoit-Wolf studentized time-series bootstrap as primary for Sharpe differences; the departure was not recorded.",
         f"accepted and fixed (D-D12-12). The studentized CI was computed as a counted variant and is now the CI the rule reads; the percentile CI is printed beside. 0%: G {f(D['entries']['D12.1']['fees']['f0']['G'], 3)}, SE {f(s0['se'], 3)}, 95% CI {ci(s0['ci95_sym'], 3)}, rule not met; 0.25%: G {f(D['entries']['D12.1']['fees']['f25']['G'], 3)}, SE {f(s25['se'], 3)}, 95% CI {ci(s25['ci95_sym'], 3)}, met. The decision 'equal weights stay' does not change, in line with the verifier's own studentized bootstrap ([-0.088, 1.489] and [0.038, 1.659])."),
        ("D12.4 coverage: the entry asks for every timing source, but the directional board sources scen4/scen24, analog_1d/7d/30d, the tf28 frame learners, brain/planner and comb1/7/30 were neither listed nor given a reason.",
         "accepted (D-D12-5 now lists each omitted directional source with its reason: not reproducible here, or an app module outside the batch-L snapshot that would need porting). No run: adding sources cannot change the register status (passed), and porting modules outside the snapshot is outside this batch's scope (2.1). The omission is stated as a scope limit, not a finding about those sources."),
        ("D12.4: the crowd sources' S1/S2 used the standard split, not 2.3's Binance-metrics windows; optionally print the excess net of 2 bp per unit of turnover.",
         f"accepted and fixed (D-D12-13) in the same counted D12.4 rerun: the crowd sources' S1 and S2 are now on 2.3's Binance window (main table; the standard split beside); no label changes (they are average exposure on both). The board sources' excess net of 2 bp per unit of one-way turnover is printed with its bootstrap CI (descriptive, decides nothing): span lower bounds p9_dir0 {f(e4['p9_dir0']['net2bp']['span']['boot']['ci95_yr'][0], 1)}, p9_dir0e {f(e4['p9_dir0e']['net2bp']['span']['boot']['ci95_yr'][0], 1)}, gbm28 {f(e4['gbm28']['net2bp']['span']['boot']['ci95_yr'][0], 1)}, analog2 {f(e4['analog2']['net2bp']['span']['boot']['ci95_yr'][0], 1)} %/yr, close to the verifier's approximations (18, 4, 8, 7). The whole-span reading and the gross-of-cost board sources stay as fixed before the run and flagged."),
        ("D12.1: the verdict depends on readings fixed before the run (both fees; two-sided 95% CI); under 0.25% alone or a one-sided reading the rule would be met.",
         "no change needed (as the verifier says). The flag for the owner or architect stays and now carries the studentized numbers: the one-sided 5% reading (90% studentized CI) is met at both fees, the 0.25%-only reading is met (on the symmetric studentized and the percentile CI; not on the equal-tailed studentized CI), and the rule fails at the measured primary fee (0%) alone and at both fees, so 'equal weights stay' holds under the two most natural readings. The readings are in b_D12.py's docstring, written before the registered run."),
    ]

def DEVS(D):
    c = D['fix1']['compare_with_registered']; X = D['keys_fix2']; C4 = D['fix2']['compare_D124_registered_windows']; C1 = D['fix2']['compare_D121_with_fix1']
    S0 = D['entries']['D12.1']['studentized']['fees']['f0']['PRE_POST']; S25 = D['entries']['D12.1']['studentized']['fees']['f25']['PRE_POST']
    return [
        "**D-D12-1 Choppy windows (D12.2).** The entry names 'pre-listed choppy windows' but the PREREG lists none. The list was fixed in b_D12.py before the run from BTC prices only, by a mechanical rule: the lowest third (16 of 48) of calendar quarters 2014Q1..2025Q4 by Kaufman efficiency ratio of the daily engine close; no strategy number was computed before it.",
        "**D-D12-2 Major troughs (D12.2).** 'Defined ex post as the largest drawdown troughs' gives no size. Fixed before the run: zigzag swing lows with a 30% reversal and a decline >= 50% from the preceding swing high (8 troughs, including the V-shaped 2020-03-12), with all-time-high drawdown troughs >= 50% (4) printed as the reference definition.",
        "**D-D12-3 Bars and paths of the sleeves (D12.4, D12.5).** D12.5 names '5-minute logs from replays'. The crash-buy and the ladder are the L.6 minute rules, so they replay on 1-minute Bitstamp bars (as B3.4, D-B3-4); the engine and the harvest run on 5-minute bars. The sleeves are one continuous path from 2014-01-01 (S1 reproduces B3.4's no-stop sleeve file exactly; in S2 the ladder differs from B3.4's because B3.4 restarted each window flat while here it carries its 2021 lots), sleeve-level fractions with the minimum-order check off (as B3.4); the harvest is B4.2's 'none' sleeve at 85 USD (1,000 USD reported).",
        "**D-D12-4 D12.1 readings.** Cost = fee + 2 bp per unit of exposure change (the engine's slippage, 2.6); the rule is read at both fee levels (the measured 0% and the declared 0.25%) and with the two-sided 95% CI because H3V states a two-sided prior; the S3 kill (2.3) applies only to a rule met at both fees. These readings decide the result (flag above). The CI method was the percentile stationary bootstrap in the registered run; fix round 2 adds the Ledoit-Wolf studentized CI that 2.8 names as primary (D-D12-12).",
        "**D-D12-5 D12.4 sources and mapping.** 'Board forecasters' = the directional board sources D13.3 recomputed (p9_dir0, p9_dir0e, gbm28, analog2, crowd_contra, top_vs_crowd, swing), extended to 2026-12-08; the crowd sources on D13.3's strict join (row t-2 on day t), because D13.3 found the current join a data fault for top_vs_crowd and the live collector has that lag. A long-leaning call holds a long position, any other call cash, each call 1/H of the book over its horizon (next-call variant reported); no cost model (the entry fixes none; see D-D12-8). The rule is read on each source's whole pre-S3 span with the S3 kill; S1 and S2 are reported (flag above). Each source starts at its first call: gbm28 and analog2 from 2014-01-02 (D13.3 scored them from 2016), p9 from 2016-01-01, swing from 2017-01-01, the crowd sources from 2020-12-01, the harvest from 2016-01-02. The next-call variants of gbm28 and analog2 equal their primary mapping (H = 1) and differ only in bootstrap draws. **Directional board sources not in D12.4 (fix round 2; listed after the verifier found them unnamed; adding sources cannot change the register status, which is passed):** comb1 / comb7 / comb30 (the combined direction forecast: not reproducible here, its learning layer app/learner.py with data/updates and learn/oos.pkl is outside the batch-L snapshot and its inputs are owner-PC files; D13.3 did not run it either); ai, ai_local and arena_meta (not reproducible: model calls and an owner key, the fear-and-greed index that is not reachable, a state-dependent population; D13.3); brain (app/brainshadow.py) and planner (the P9 plans of app/pathmodel.py: D13 ported only pathmodel's direction features for p9): plan sources (entry and exit levels, not a probability), modules outside the batch-L snapshot that would need porting, and a plan has no exposure mapping in the entry; scen4 / scen24 (app/scen.py, app/scenlive.py), analog_1d / 7d / 30d (app/analog.py) and the tf28_<frame> learners (app/learn28.py; only tf28.py is in the snapshot): modules outside the batch-L snapshot that would need porting with their walk-forward state, which D13.3 also did not recompute (out of scope there: no cross-timeframe join). These omissions are a scope limit of D12.4, not a finding about those sources.",
        "**D-D12-6 Exposures.** Engine sources (V7ns, v7z, components): the end-of-day exposure is taken as the exposure in force during the day (the daily target is set at the day's first bars from the previous close). Harvest: lots value / sleeve value at the previous close. Crash-buy: the day's share of minutes in position; ladder: the day's mean position value over equity. Range bid: the V7ns - v7z return and exposure differences. Only the mean exposure enters the constant-exposure benchmark, so the timing convention moves the D12.4 numbers by at most one day's exposure change in the mean.",
        f"**D-D12-7 Bug found after the run, fixed with a counted rerun (D12.1).** b_D12's Sharpe functions returned 'missing' for an all-zero return series, so a lookback that held cash for a whole window had no Delta-Sharpe (2014: 150, 250, 360; S3: 250, 360) and G_S3 was missing. Fixed in b_D12_fix1.py (b_D12.py is unchanged): the Sharpe ratio of an all-zero series is 0 (cash, no cost). D12.1 was rerun once with the registered code, seeds and draws as a counted variant (2.9) plus one vault_open. Leaf-by-leaf against the registered result: {c['n_leaves']} leaves, {c['n_filled']} missing values filled, {c['n_changed']} changed (the two S3 'same sign' flags, false only because G_S3 was missing), max |difference| on existing numbers {c['max_abs_diff_existing']:.1e}. The decision did not change (the rule fails at 0% in PRE vs POST, where no lookback was flat). The registered result is kept in D12.json under superseded.",
        "**D-D12-8 Post-run descriptive check (D12.4).** Added after the run and registered as infrastructure (decides nothing): one-way turnover and the break-even cost per unit of turnover of every D12.4 source, because the entry's excess is gross of costs for the board sources and an 'edge' label could otherwise be read as a money claim. No label was changed by it.",
        "**D-D12-9 D12.3 inputs.** cex0 uses this batch's engine reruns (which reproduce B4.3's files); cex25 uses B4.3's published cex25 component returns and the L.5 V7ns cex25 benchmark. D12.3 has no S3 part (the entry gives no window; section 14: windows end before S3).",
        "**D-D12-10 Seeds (a note, not a departure).** Seeds are lib.seed_of(1201..1205) = 20261216 + 1201..1205 for D12.1-D12.5, the convention D13 used (1301-1304).",
        f"**D-D12-11 S3 kill window for Coin Metrics inputs (D12.4; fix round 2, found by the verifier after the outcomes were seen).** 2.3 cuts S3 for Coin Metrics sources at 2026-05-23 (lib.WINDOWS['coinmetrics']); the registered run read every source's S3 kill on the full S3. p9_dir0e (and its next-call variant) reads CapMVRVCur, AdrActCnt and HashRate (frozen/cm_btc.csv, last non-empty row 2026-05-23, lagged 2 days), with no coded fallback, so its S3 kill is now read on 2025-12-09..2026-05-23 and its S3 after 2026-05-23 is 'S3 kill not applicable (inputs missing)'. The engine sources keep the full S3 (the frozen engine's coded MVRV fallback, as in B4). This changes p9_dir0e's label from 'edge killed in S3' to 'edge' (and its variant's); no other label changes, and the register status (passed) does not change. 2.14: all D12.4 arms were rerun once as a counted variant (key {X['D12_4'][:16]}) with the registered code and seeds; the registered windows reproduce exactly ({C4['n_changed']} of {C4['n_leaves']} leaves changed, max |diff| {C4['max_abs_diff_existing']:.1e}); the registered result is kept in D12.json under superseded. Both readings are printed (table above).",
        f"**D-D12-12 Ledoit-Wolf studentized CI (D12.1; fix round 2).** 2.8 names the Ledoit-Wolf studentized time-series bootstrap as the primary method for Sharpe differences; the entry only says 'bootstrap CI', so 2.8's default applies, and the registered run used a percentile stationary bootstrap without recording the departure. Fix round 2 computes the studentized CI (method in the D12.1 section) as a counted variant (key {X['D12_1'][:16]}) and reads the rule on it; the percentile CI is printed beside. The recomputation of D12.1 equals fix round 1 on all {C1['n_leaves']} leaves. The decision is the same: at 0% the studentized 95% CI is {ci(S0['ci95_sym'], 3)} (rule not met), at 0.25% {ci(S25['ci95_sym'], 3)} (met); the rule needs both fees, so equal weights stay. The verifier's independent studentized stationary bootstrap gave [-0.088, 1.489] and [0.038, 1.659], the same decision.",
        "**D-D12-13 Reporting windows and costs of D12.4 (fix round 2).** (a) The crowd sources read Binance metrics files, so their S1 and S2 now follow 2.3's Binance window (S1 2020-09-01..2023-06-30 from their first call on 2020-12-01, S2 2023-07-01..2025-12-08; lib.WINDOWS['binance_deriv']) instead of the standard split, which the registered run used for every source; both are printed and no label depends on them (the labels read the whole span; the crowd sources are average exposure either way). gbm28, analog2 and swing keep the standard split: they run from 2014 or 2017 on Bitstamp prices and take Binance funding as one input among many (gbm28 and analog2 drop it by their own >50% coverage rule, D13.3); the funding cache ends on 2026-11-30, so the swing's last 8 S3 days run without it (the swing is average exposure, so the S3 kill does not apply to it). (b) Descriptive, decides nothing: the board sources' excess net of 2 bp per unit of one-way turnover on their own grid, with its bootstrap CI (seeds 20262420 + 100000 + 10 i + k, i the source's position, k the window). The whole-span reading of the edge rule and the gross-of-cost board sources remain reading choices fixed before the run.",
    ]

if __name__ == '__main__': main()
