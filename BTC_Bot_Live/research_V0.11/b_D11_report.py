"""research_V0.11 batch D11: writes out/D11/RESULTS_D11.md from out/D11/D11.json and the register (no computation on outcome data)."""
import os, sys, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
OUT = os.path.join(HERE, 'out'); OUTD = os.path.join(OUT, 'D11')
SIZES = ('85', '250', '1000')
SLEEVES = ('R', 'H', 'CB', 'LD')
SLEEVE_NAME = dict(R='range bid (inside V7ns)', H='harvest ladder (live N)', CB='crash-buy (-4%/60 min, +1% or 240 min)', LD='no-stop ladder (EMA-1440, g 2%, K 5)')
ARM_NAME = dict(U='unrounded (target every decision)', a='(a) nearest lot of the target', b="(b) trade when |gap| >= 1 lot (today's rule)", c='(c) 0.5-lot buffer',
                d='(d) partial adjustment 1/3 a day', e2='(e) no-trade band 2% of equity', e5='(e) no-trade band 5% of equity')
D4_ARMS = ('a', 'c', 'd', 'e2', 'e5')

def f(x, d=2, pct=False):
    if x is None: return 'n/a'
    try:
        if x != x: return 'n/a'
    except Exception: return str(x)
    return f'{x * 100:.{d}f}%' if pct else f'{x:,.{d}f}'

def pv(x):
    if x is None: return 'n/a'
    return '<0.0002' if x < .0002 else f'{x:.4f}'

def yn(b): return 'yes' if b else 'no'

def table(head, rows):
    o = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    for r in rows: o.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    return '\n'.join(o)

def trial_rows():
    rows = []
    for ln in open(os.path.join(OUT, 'trials.jsonl')):
        r = json.loads(ln); nm = r.get('name', '')
        if nm.startswith('D11') or nm.startswith('batch D11') or (r.get('kind') == 'vault_open' and nm.endswith(' D11')): rows.append(r)
    return rows

DOC_DEVIATIONS = None

def verification_log(w, R, FX, A1, A4, A5, PR0, label):
    """the findings of the adversarial verifier and what fix round 1 did (numbers from D11.json, D11_postrun.json and D11_fix1.json)"""
    mp = A1['windows']['pre']['main']; fxd = A1['windows']['pre']['fixed_D']; ms = A1['windows']['S3']['main']
    r85 = A5['cells']['R|85']['f0']; HSX = FX['D11.5_H_spread']; ld = PR0.get('d113_LD_85', {}); B7 = FX['B7_edit']; SR = FX['D11.4_sr']
    reg = FX['register_rows_added']
    w('## Verification log\n')
    w('### Fix round 1\n')
    w(f"Findings of the adversarial verifier on the first D11 report (6, all rated minor) and what was done in fix round 1 (b_D11_fix1.py, one run, 2026-12-22; first run on synthetic series under a throw-away "
      f"register, which reads no outcome data). No D11 entry was rerun and no registered number changed: the registered keys were recomputed from the current b_D11.py and lib files and are equal "
      f"({'yes' if FX['keys_recomputed']['all_equal'] else 'NO'}); PREREG's SHA-256 is unchanged before and after. No S3 data were read (the D11.4 returns end on 2025-12-08; other numbers come from D11.json), so no vault_open is owed. "
      f"{len(reg)} register lines were added (listed under Trial records).\n")
    w(f"1. **D11.1's 'not met' depends on an assumed outage-length distribution and is a noisy point estimate.** Outcome: accepted (D-D11-10). The mechanical verdict and the register status ('failed') stay; "
      f"RESULTS, the verdict table and the consequences now label D11.1 \"{label}\". Numbers (D11.json, unchanged): reduction {mp['reduction'] * 100:.1f}% (90% CI {mp['reduction_ci90'][0] * 100:.0f}%..{mp['reduction_ci90'][1] * 100:.0f}%); "
      f"fixed D = 30 min {fxd['D30']['reduction'] * 100:.1f}%, 2 h {fxd['D120']['reduction'] * 100:.1f}%, 8 h {fxd['D480']['reduction'] * 100:.1f}%; S3 (kill-only) {ms['reduction'] * 100:.1f}%. The verifier also confirmed "
      "that the distribution was fixed before the single run (file time before the run start; one run, no rerun) and re-derived E(loss) 1.4811 / 1.3324 bp and S3 -233.8% with its own reader.")
    w(f"2. **D11.5 counts the range bid among the \"5-minute sleeves\", so it proposes shadowing part of the live V7ns benchmark; the trigger is the net-SR CI, not cost.** Outcome: accepted, wording fixed "
      f"(D-D11-11); no rerun. The D11.5 decision, the verdict table and the consequences now say that the range bid passes the cost limit ({r85['cost_sr']:.4f} against {r85['limit']:.2f} SR a year) and is "
      f"\"not eligible\" only because its net-SR CI includes 0 ({r85['net_sr_ci90'][0]:.2f}..{r85['net_sr_ci90'][1]:.2f} at 85 USD), and that the proposal duplicates the existing v7z (share 0) and v7q "
      "(share 0.25) shadow families (PREREG 2.5) and adds no new one. The reading itself (D-D11-6) was fixed before the run and is kept.")
    w(f"3. **The harvest ladder's net run never applies the half-spread.** Outcome: accepted, noted (D-D11-12); no rerun. Checked on the stored numbers: pre-cost SR = net SR at 0% in every H cell "
      f"({'yes' if all(v['pre_eq_net_f0'] for v in HSX.values()) else 'no'}); the analytic spread cost is " + ', '.join(f"{v['spread_cost_sr']:.4f}" for v in HSX.values())
      + " SR a year (85, 250, 1,000 USD) and is charged in the cost line, so the cost verdicts are right; the net-SR CI's lower end minus that cost stays > 0 at 0% and 0.25% in every H cell "
      f"(smallest {min(min(v['ci_lo_f0_minus_spread'], v['ci_lo_f25_minus_spread']) for v in HSX.values()):.3f}). No verdict changes.")
    w(f"4. **Register gaps.** Outcome: fixed (D-D11-13). (a) A 'ran' line was added for the infrastructure registration 872091a1 (the reference runs and equivalence checks of the registered run). "
      f"(b) D11.4's sr: trials.Trials.add() does not write a second line with the same key and status, so each arm's sr is on a counted variant D11.4-x-sr-fix1 ('ran'; decides nothing): the TOST t of "
      "|dCAGR| < 0.3 point, the smallest over the arm's sizes and cost levels (" + ', '.join(f"{a} {v['sr']:.3f} at {v['at']}" for a, v in SR['arms'].items())
      + f"), recomputed with the registered bootstrap from the registered daily returns; every registered dCAGR, p and CI reproduced (max abs difference {SR['repro_max_abs_diff']:.1e}). PREREG 2.9 asks for "
      "\"its t or Sharpe\", so the t is used rather than the Holm p (the Holm p by size and the cross-family p are in each variant's note). These 5 variants raise the deterministic family's count by 5 "
      "(conservative; the family carries no alpha). (c) The post-run checks' first run under a throw-away register is now recorded as a counted infrastructure variant ('ran'; its printed output was not "
      "kept; the registered run of the same checks is key 2d6189f0). (d) One infrastructure registration for this fix round.")
    w(f"5. **PREREG 2.6's deposit paths were not applied to D11.3 and D11.4 (nor D11.2 and D11.5), and this was not listed.** Outcome: accepted (D-D11-9): recorded as an interpretation, static capital at "
      "each size as in B4.2, whose account D11.3 copies; nothing rerun. Not measured: with deposits the account outgrows the minimum order sooner, so the 85 and 250 USD rows describe the static account.")
    w(f"6. **Wording and labels.** Outcome: fixed (D-D11-14). (i) D11.4 at 85 and 250 USD: \"(b) stays\" is now stated as the default (no arm eligible and (b) not within 0.3 point of U), not as the lowest "
      f"TE among eligible arms; at 1,000 USD (b) is within 0.3 point and the only candidate. (ii) D11.5-LD at 85 USD is labelled \"not testable at this size\" (lot {ld.get('lot_usd', 8.5):.1f} USD below the "
      f"minimum on {ld.get('days', 0) - ld.get('days_lot_ge_min', 0)} of {ld.get('days', 0)} days) and removed from the shadow-proposal list; its registered 'failed' is mechanical. (iii) RESULTS_B7.md: B7.5-4h's cross-family "
      f"column now reads \"not met (complete Holm over 18: 0.4023)\", and the two sentences that said \"pending D1, D11\" note that the list is complete (exact string replacement, each found once; "
      f"SHA-256 {B7['sha256_before'][:12]} -> {B7['sha256_after'][:12]}). B7.json and b7_report.py were not edited, so a regeneration of RESULTS_B7.md would restore the old wording; the complete Holm lives "
      "in out/D11/D11.json (cross_family) and RESULTS_D1.md.\n")

def report(R=None):
    R = R or json.load(open(os.path.join(OUTD, 'D11.json')))
    import b_D11 as X                                    # only for its docstring (the pre-run design) and constants
    fp = os.path.join(OUTD, 'D11_fix1.json'); FX = json.load(open(fp)) if os.path.exists(fp) else None
    PRp = os.path.join(OUTD, 'D11_postrun.json'); PR0 = json.load(open(PRp)) if os.path.exists(PRp) else {}
    ld85_untestable = bool(R['D11.5']['cells']['LD|85']['entries'] == 0 and PR0.get('d113_LD_85', {}).get('days_lot_ge_min', 1) == 0)

    def d115_verdict(s, c):
        o = R['D11.5']['cells'][f'{s}|{c}']
        if s == 'LD' and c == '85' and ld85_untestable:
            return "not testable at this size (the 8.5 USD lot is below the minimum on every day; registered 'failed' is mechanical)"
        v = o['verdict']
        if v.startswith('not eligible') and o['f0']['cost_ok'] and not o['f0']['net_ci_above_0']:
            v = 'not eligible (net-SR CI includes 0; cost within the limit): proposed for shadow'
        return v
    D11_1_LABEL = 'inconclusive (rule not met on a noisy point estimate; verdict depends on the assumed outage-length distribution)'
    A1, A2, A3, A4, A5, XF = R['D11.1'], R['D11.2'], R['D11.3'], R['D11.4'], R['D11.5'], R['cross_family']
    CD = json.load(open(os.path.join(OUT, 'D6', 'contamination_discount.json'))); FDR = json.load(open(os.path.join(OUT, 'D6', 'program_fdr.json')))
    cd_txt = (f"D6.3 contamination discount (2.11 e): under K = {CD['K']} tests a year the null 95th percentile of the best annualized SR / t is {CD['best_annualized_sr_null_q95']:.2f} "
              f"(Newey-West t {CD['best_t_nw10_null_q95']:.2f}); none of D11's S3 numbers is a Sharpe or t claim, they are kill-only and descriptive.")
    W = []; w = W.append
    w('# RESULTS_D11: batch D11, execution and rounding simulations (research_V0.11)\n')
    w(f"PREREG.md SHA-256 {R['prereg_sha256']} (checked before and after the run: {'unchanged' if R['prereg_after'] == R['prereg_sha256'] else 'CHANGED'}). Code: b_D11.py (run), b_D11_post.py (post-run descriptive checks, decide nothing), " + ('b_D11_fix1.py (fix round 1), ' if FX else '') + "b_D11_report.py (this file). "
      f"lib*.py not edited; app/, frozen/ and tests/ not touched; no download (all inputs on disk). Runtime {R['elapsed_s'] / 60:.1f} min, one process (OpenMP 2 threads)."
      + (f" Fix round 1 (b_D11_fix1.py, one run, {FX['elapsed_s']:.0f} s; PREREG unchanged after it: {'yes' if FX['prereg_after'] == R['prereg_sha256'] else 'NO'}): six minor findings of the adversarial verifier, "
         "no D11 entry rerun, registered numbers reproduced exactly where recomputed; see the Verification log at the end." if FX else '') + '\n')
    w('Section 25 of PREREG (D11.1-D11.6), deterministic entries (family `deterministic`, 2.9; section 14). The batch read S3 (D11.1\'s S3 quotes and D11.2\'s kill-only window), so one vault_open '
      'trial was counted (vault_2025, research_V0.11 D11). Every number a decision rule reads comes from data up to 2025-12-08; S3 numbers are kill-only and descriptive. D11 makes no crash '
      'result, so the crash registry\'s borderline set (L.1 fail branch) does not apply here.\n')
    # ------------------------------------------------------------------ verdict table
    w('## Verdict\n')
    rows = []
    d1 = A1['decision']; m1 = A1['windows']['pre']['main']; a1 = A1['windows']['pre']['actions']
    fx1 = A1['windows']['pre']['fixed_D']
    rows.append(['D11.1', 'execution_small-H4: GTD 20 min vs 2 h as a dead-man\'s switch', ('met' if d1['met'] else (D11_1_LABEL + "; registered status 'failed' (mechanical), no GTD proposal" if FX else 'not met')),
                 f"E(loss) per outage 2 h {f(m1['E120_bp'], 3)} bp, 20 min {f(m1['E20_bp'], 3)} bp, reduction {f(m1['reduction'], 1, True) if m1['reduction'] is not None else 'n/a (no expected loss at 2 h)'} "
                 f"(90% CI {f(m1['reduction_ci90'][0], 0, True)}..{f(m1['reduction_ci90'][1], 0, True)}); with a fixed outage length: 30 min {f(fx1['D30']['reduction'], 1, True)}, 2 h {f(fx1['D120']['reduction'], 1, True)}, 8 h {f(fx1['D480']['reduction'], 1, True)}; "
                 f"extra actions {f(a1['extra_per_hour_T20'], 2)}/h; S3 rule {'met' if d1['S3_same'] else 'not met'}"])
    w2 = A2['85']['win']
    rows.append(['D11.2', 'patents_formal-H8: V7ns on a Bitstamp + Binance median feed', 'met (single-venue feed acceptable)' if A2['decision']['acceptable'] else 'not met (blended feed proposed as a shadow decision feed)',
                 f"different target on {f(w2['diff_share'], 2, True)} of days ({w2['diff_days']} of {w2['days_with_target']}); dCAGR {f(w2['d_cagr'], 2)} pts, dSharpe {f(w2['d_sharpe'], 3)} (85 USD cex0, 2017-08-17..2025-12-08); kill window {'violates' if A2['decision']['kill_window_violation'] else 'agrees'}"])
    for g, lab in (('k1', '1%'), ('k2', '2% (Elder)')):
        cells = {k: v for k, v in A3['cells'].items() if k.endswith('|' + g)}; met = [k for k, v in cells.items() if v['met']]
        rows.append([f'D11.3-{g}', f'tricks_lore-H10: risk-at-stop gate at {lab} of equity', 'met in ' + ', '.join(met) if met else 'not met in any cell',
                     '; '.join(f"{k.split('|')[0]}@{k.split('|')[1]}: dCVaR {f(v['cvar_improvement'], 1, True) if v['cvar_improvement'] is not None else 'n/a'}, CAGR cost {f(v['cagr_cost'], 2)} pts, blocked {f(v['blocked_share'], 0, True) if v['blocked_share'] is not None else 'n/a'}"
                               for k, v in cells.items() if k.split('|')[1] == '85')])
    for a in D4_ARMS:
        ch = [s for s in SIZES if A4['sizes'][s]['chosen'] == a]; el = [s for s in SIZES if A4['sizes'][s]['arms'][a]['eligible']]
        c = A4['cells'][f'85|cex0|{a}']
        rows.append([f'D11.4-{a}', f'tricks_lore-H11V: {ARM_NAME[a]}', ('shadow default at ' + ', '.join(s + ' USD' for s in ch)) if ch else ('eligible at ' + ', '.join(el) + ' USD but not the lowest TE' if el else 'not met'),
                     f"85 USD cex0: TE {f(c['te_ann'], 2)}%/yr, dCAGR {f(c['d_cagr'], 3)} pts (90% CI {f(c['d_cagr_ci90'][0], 2)}..{f(c['d_cagr_ci90'][1], 2)}), orders {f(c['orders_yr'], 1)}/yr vs (b) {f(c['orders_yr_b'], 1)}; cross-family p {pv(A4['cross_family_p'][a])}"])
    for s in SLEEVES:
        o = A5['cells'][f'{s}|85']
        vv = '85 USD: ' + d115_verdict(s, '85') + (' (cannot trade at 85 USD: every lot is below the minimum)' if o['entries'] == 0 and not ld85_untestable else '')
        if s == 'R': vv += '; the shadow proposal duplicates the existing v7z/v7q shadow families (D-D11-11)'
        rows.append([f'D11.5-{s}', f"books_systematic-H6V: {SLEEVE_NAME[s]}", vv,
                     f"cost {f(o['f0']['cost_sr'], 4)} SR/yr vs limit {f(o['f0']['limit'], 4)}; net SR {f(o['f0']['net_sr'], 2)} (90% CI {f(o['f0']['net_sr_ci90'][0], 2)}..{f(o['f0']['net_sr_ci90'][1], 2)}); "
                     + '; '.join(f"{c} USD: {d115_verdict(s, c)}" for c in SIZES[1:])])
    rows.append(['D11.6', 'sizing_risk_drawdown-H4 (+ -H5): lot rounding for a continuous target', 'not run', 'condition not met: B4.3 failed (blend-family PBO 0.643, out/B4/RESULTS_B4.md); registered and archived'])
    w(table(['arm', 'what', 'verdict (PREREG rule)', 'key numbers'], rows) + '\n')
    sd = {s: A4['sizes'][s]['shadow_default'] for s in SIZES}
    w(f"- **D11.4 shadow default by account size:** {', '.join(f'{s} USD: {v}' for s, v in sd.items())}. "
      f"Cross-family Holm over the 18 proposal arms of 2.8 (i), now complete: met by {', '.join(XF['primary']['met']) if XF['primary']['met'] else 'none'} (details in the D11.4 section).")
    w(f"- Program FDR (D6.4, gate as written, Holm primary): {FDR['gate_as_written']['FDR']:.3f}, FWER {FDR['gate_as_written']['FWER']:.3f}; D6.4's tighter gate does not apply (out/D6/program_fdr.json), printed beside the proposal arms of D11.4.")
    w(f"- {cd_txt}\n")
    # ------------------------------------------------------------------ checks
    ce = R['checks']['engine']; cs = R['checks']['sleeves']
    w('## Implementation checks (before any arm)\n')
    w('The D11 engine is a source transformation of lib_engine\'s hooked engine with five switches that are neutral at 0 (the D11.4 core arms, the D11.3 range-bid lot rounding and gate). '
      'With every switch off it reproduces lib_engine.run exactly, with the run cut at 2025-12-08 (max abs difference of the daily value; ledger rows):\n')
    w(table(['run', 'same days', 'max abs diff', 'ledger rows equal'], [[k, yn(v['same_days']), v['max_abs_diff'], yn(v['ledger_rows_equal'])] for k, v in ce.items() if k != 'ok']) + '\n')
    w(f"Sleeve kernels with lot rounding and gate off vs the originals on a synthetic minute path (no real outcome): ladder vs lib_engine.sim_ladder max abs diff {cs['ladder_vs_lib']:.2e} (buys equal: {yn(cs['ladder_buys_equal'])}); "
      f"crash-buy vs b4_core.cb_lim {cs['crashbuy_vs_b4']:.2e} (exits equal: {yn(cs['crashbuy_exits_equal'])}); harvest vs b4_core.hv_sim {cs['harvest_vs_b4']:.2e} (buys equal: {yn(cs['harvest_buys_equal'])}). "
      f"D11.2: the blended-feed pipeline with the Binance weight 0 reproduces batch L's E0 exactly (equal: {yn(A2['neutral']['equal'])}, max abs diff {A2['neutral']['max_abs_diff']}).\n")
    # ------------------------------------------------------------------ D11.1
    w('## D11.1 execution_small-H4: exchange-side expiry as a dead-man\'s switch\n')
    w('Design (D-D11-2): 1,000 outage starts per window drawn uniformly among the minutes whose next 24 h all have CEX.IO quotes; outage length log-uniform on [10 min, 24 h]; at the start the bot has just placed a '
      'minimum-size buy at the bid open and a sell at the ask open, GTD T after; fills on strict quote crossing at the order\'s price; loss = the signed composite-reference move from the fill to the bot\'s return '
      '(bp of the order\'s price), 0 if unfilled; per outage the mean of the two orders. Extra actions an hour from the V0.10 chase in normal running on the same starts.\n')
    for wn, lab in (('pre', '2024-09-30..2025-12-08 (decision)'), ('S3', '2025-12-09..2026-12-08 (S3, kill-only, descriptive)')):
        o = A1['windows'][wn]; m = o['main']
        w(f"**{lab}.** {m['n']} outages (from {o['candidates']:,} eligible start minutes); outage length median {o['D_median']:.0f} min (quartiles {o['D_quartiles'][0]:.0f}-{o['D_quartiles'][1]:.0f}).\n")
        rows = [['main (log-uniform D)', f(m['E120_bp'], 3), f(m['E20_bp'], 3), f(m['reduction'], 1, True) if m['reduction'] is not None else 'n/a',
                 f"{f(m['reduction_ci90'][0], 0, True) if m['reduction_ci90'][0] is not None else 'n/a'}..{f(m['reduction_ci90'][1], 0, True) if m['reduction_ci90'][1] is not None else 'n/a'}",
                 f"{f(m['fills120'], 1, True)} / {f(m['fills20'], 1, True)}", f(m['markout120_bp'], 3), f(m['markout20_bp'], 3), f"{f(m['p_gt20_120'], 1, True)} / {f(m['p_gt20_20'], 1, True)}", f"{m['usd120']:.5f} / {m['usd20']:.5f}"]]
        for k, v in o['fixed_D'].items():
            rows.append([f"fixed D = {k[1:]} min (sensitivity)", f(v['E120_bp'], 3), f(v['E20_bp'], 3), f(v['reduction'], 1, True) if v['reduction'] is not None else 'n/a',
                         f"{f(v['reduction_ci90'][0], 0, True) if v['reduction_ci90'][0] is not None else 'n/a'}..{f(v['reduction_ci90'][1], 0, True) if v['reduction_ci90'][1] is not None else 'n/a'}",
                         f"{f(v['fills120'], 1, True)} / {f(v['fills20'], 1, True)}", f(v['markout120_bp'], 3), f(v['markout20_bp'], 3), f"{f(v['p_gt20_120'], 1, True)} / {f(v['p_gt20_20'], 1, True)}", f"{v['usd120']:.5f} / {v['usd20']:.5f}"])
        v = o['ref_bitstamp']
        rows.append(['reference = Bitstamp alone', f(v['E120_bp'], 3), f(v['E20_bp'], 3), f(v['reduction'], 1, True) if v['reduction'] is not None else 'n/a', '', f"{f(v['fills120'], 1, True)} / {f(v['fills20'], 1, True)}",
                     f(v['markout120_bp'], 3), f(v['markout20_bp'], 3), f"{f(v['p_gt20_120'], 1, True)} / {f(v['p_gt20_20'], 1, True)}", ''])
        if wn == 'S3' and 'E120_bp' in o.get('slice_post_2026_11_21', {}):
            v = o['slice_post_2026_11_21']
            rows.append([f"post-2026-11-21 slice ({v['n']} outages)", f(v['E120_bp'], 3), f(v['E20_bp'], 3), f(v['reduction'], 1, True) if v['reduction'] is not None else 'n/a', '', f"{f(v['fills120'], 1, True)} / {f(v['fills20'], 1, True)}",
                         f(v['markout120_bp'], 3), f(v['markout20_bp'], 3), f"{f(v['p_gt20_120'], 1, True)} / {f(v['p_gt20_20'], 1, True)}", ''])
        w(table(['case', 'E(loss) 2 h (bp)', 'E(loss) 20 min (bp)', 'reduction', 'reduction 90% CI (outage bootstrap)', 'orders filled 2 h / 20 min', 'markout 2 h (bp)', 'markout 20 min (bp)',
                 'P(loss > 20 bp) 2 h / 20 min', 'E(loss) USD at min size 2 h / 20 min'], rows) + '\n')
        a = o['actions']
        w(table(['GTD', 'actions', 'resting minutes', 'expiries', 'reprices', 'fills', 'actions per hour'],
                [[k, a[k]['actions'], a[k]['minutes'], a[k]['expiries'], a[k]['reprices'], a[k]['fills'], f(a['per_hour'][k], 2)] for k in ('T120', 'T20', 'Tprop')]) + '\n')
        w(f"Extra actions an hour with T = 20 min: {f(a['extra_per_hour_T20'], 2)}; with the proposal GTD = reprice interval + 5 min: {f(a['extra_per_hour_prop'], 2)}.\n")
    w(f"**Decision (as written):** expected loss at 2 h > 0: {yn(d1['e120_positive'])}; 20 min cuts it by >= 50%: {yn(d1['reduction_ge_50'])}; <= 3 extra actions an hour: {yn(d1['actions_le_3'])} -> "
      f"**{'met: GTD = reprice interval + 5 min is proposed as the V0.11 default (shadow first, owner approval and the 24-hour wait, 2.12)' if d1['met'] else 'not met: no GTD proposal from this entry'}**. "
      f"S3 (kill-only): the same rule is {'met' if d1['S3_same'] else 'not met'} in S3{'' if d1['S3_same'] == d1['met'] else ' (S3 disagrees with the pre-S3 verdict: reported; a pre-S3 pass would be blocked until reviewed, section 14)'}. {cd_txt}\n")
    if FX and not d1['met']:
        mp = A1['windows']['pre']['main']; fxd = A1['windows']['pre']['fixed_D']
        w(f"**Label (fix round 1, D-D11-10): {D11_1_LABEL}.** The mechanical verdict stands (rule not met; no GTD proposal), but it is not evidence that a 20-minute GTD does not help: "
          f"the reduction is a noisy point estimate ({f(mp['reduction'], 1, True)}, 90% outage-bootstrap CI {f(mp['reduction_ci90'][0], 0, True)}..{f(mp['reduction_ci90'][1], 0, True)}, which contains both 0 and the 50% bar), "
          f"and it depends on the outage-length distribution, which PREREG does not give (D-D11-2 chose log-uniform on [10 min, 24 h] before the run, with no rerun): on the same starts a fixed length of "
          f"2 h gives {f(fxd['D120']['reduction'], 1, True)} and 8 h {f(fxd['D480']['reduction'], 1, True)} (both >= 50% as point estimates; their CIs {f(fxd['D120']['reduction_ci90'][0], 0, True)}..{f(fxd['D120']['reduction_ci90'][1], 0, True)} "
          f"and {f(fxd['D480']['reduction_ci90'][0], 0, True)}..{f(fxd['D480']['reduction_ci90'][1], 0, True)} contain 0), while 30 min gives {f(fxd['D30']['reduction'], 1, True)}. A decision on exchange-side expiry needs the "
          "distribution of the bot's own outage lengths (its logs), fixed before any rerun (a later PREREG).\n")
    # ------------------------------------------------------------------ D11.2
    w('## D11.2 patents_formal-H8: V7ns on a blended feed\n')
    w(f"Design (D-D11-3): the blended minute OHLC = the mean (median of two) of Bitstamp and Binance USD-adjusted by the rolling 60-minute median ratio ({A2['blended_minutes']:,} minutes blended, from 2017-08-17); "
      "V.build on the blend gives the targets; the engine runs V7ns with those targets and Bitstamp execution, at 85 USD (primary) and 1,000 USD, cex0, from 2014-01-01 (paths identical before 2017-08-17).\n")
    E0r = A2['E0_raw']; Ec = A2['Ec_confirmed']
    w(f"Raw daily target E0: differs on {E0r['win']['diff']} of {E0r['win']['days']} days ({f(E0r['win']['share'], 2, True)}) in 2017-08-17..2025-12-08, on {E0r['before_binance']['diff']} of {E0r['before_binance']['days']} days before 2017-08-17; "
      f"5-day confirmed target: {Ec['win']['diff']} of {Ec['win']['days']} days ({f(Ec['win']['share'], 2, True)}); kill window E0 {f(E0r['kill']['share'], 2, True)}, confirmed {f(Ec['kill']['share'], 2, True)}.\n")
    rows = []
    for c in ('85', '1000'):
        for wn, lab in (('win', '2017-08-17..2025-12-08'), ('kill', '2025-12-09..2026-11-30 (kill-only)')):
            o = A2[c][wn]
            rows.append([f'{c} USD', lab, f"{o['diff_days']} / {o['days_with_target']} ({f(o['diff_share'], 2, True)})", f"{f(o['changes_per_year_bitstamp'], 1)} / {f(o['changes_per_year_blend'], 1)}",
                         f"{o['change_days_not_common']} of {o['change_days_any']}", f"{f(o['cagr_bitstamp'], 2)} / {f(o['cagr_blend'], 2)}", f"{f(o['d_cagr'], 2)} ({f(o['d_cagr_ci90'][0], 2)}..{f(o['d_cagr_ci90'][1], 2)})",
                         f"{f(o['sharpe_bitstamp'], 3)} / {f(o['sharpe_blend'], 3)}", f(o['d_sharpe'], 3), f"{f(o['maxdd_bitstamp'], 1)} / {f(o['maxdd_blend'], 1)}", f"{o['trades_bitstamp']} / {o['trades_blend']}",
                         f"{yn(o['rule']['diff_lt_2pct'])} / {yn(o['rule']['abs_dcagr_lt_1'])}"])
    w(table(['size', 'window', 'days with a different target', 'target changes / yr (Bitstamp / blend)', 'change days not common', 'CAGR % (Bitstamp / blend)', 'dCAGR pts (90% CI)', 'Sharpe (Bitstamp / blend)',
             'dSharpe', 'MaxDD % (B / blend)', 'core trades (B / blend)', '< 2% / |dCAGR| < 1'], rows) + '\n')
    w(f"Before 2017-08-17 the two engine paths are identical (max abs value difference {A2['85']['max_abs_value_diff_before_2017_08_17']} at 85 USD, {A2['1000']['max_abs_value_diff_before_2017_08_17']} at 1,000 USD).\n")
    w(f"**Decision (as written, 85 USD cex0):** {A2['decision']['verdict']}. This is a robustness result, not an edge: the blended feed's in-sample CAGR is {f(A2['85']['win']['d_cagr'], 2)} points "
      f"against Bitstamp's (90% CI {f(A2['85']['win']['d_cagr_ci90'][0], 2)}..{f(A2['85']['win']['d_cagr_ci90'][1], 2)}); what the rule records is that V7ns's daily decisions depend on the venue feed on about "
      f"{f(A2['85']['win']['diff_share'], 0, True)} of days. A switch of the live feed needs the owner's approval and the 24-hour wait (2.12). {cd_txt}\n")
    # ------------------------------------------------------------------ D11.3
    w('## D11.3 tricks_lore-H10: risk-at-stop gate for sleeve orders\n')
    w('Design (D-D11-4): every sleeve is a no-stop sleeve, so the worst case is a -20% gap and the gate blocks a buy whose 0.20 x notional exceeds k x the account equity at that moment. (R) range bid inside V7ns at '
      'capital C; (H, CB, LD) a sleeve of C/2 beside a V7ns core of C/2 (B4.2\'s account), 2016-01-01..2025-12-08, cex0, lot rounding to 0.00026 BTC and CEX.IO\'s minimum in both arms. Only buys are gated. '
      'Decision per cell: account CVaR 5% better by >= 10%, CAGR cost <= 0.5 point, and the one-sided paired-bootstrap p of dCVaR Holm-adjusted over the 24 cells < 0.05 (2.8).\n')
    rows = []
    for s in SLEEVES:
        for c in SIZES:
            rn = A3['runs'][f'{s}|{c}|none']
            for g in ('k1', 'k2'):
                v = A3['cells'][f'{s}|{c}|{g}']; rg = A3['runs'][f'{s}|{c}|{g}']
                blk = f(v['blocked_share'], 0, True) if v['blocked_share'] is not None else 'n/a (no entries)'
                extra = f" ({rg.get('blocked', rg.get('blocked_days'))} blocked {'placements' if s == 'R' else 'days'})"
                rows.append([SLEEVE_NAME[s] if c == '85' and g == 'k1' else '', c, g.replace('k', '') + '%', f"{v['entries_none']} -> {v['entries_gate']}", blk + extra,
                             f"{f(v['sleeve_pnl_none'], 2)} -> {f(v['sleeve_pnl_gate'], 2)}", f"{f(v['cvar_none'], 3)} -> {f(v['cvar_gate'], 3)}", f(v['cvar_improvement'], 1, True) if v['cvar_improvement'] is not None else 'n/a',
                             pv(v['p']), pv(v['holm_p']), f"{f(v['cagr_none'], 2)} -> {f(v['cagr_gate'], 2)}", f(v['cagr_cost'], 3),
                             f"{f(v['worst_month_none'] * 100, 1)} ({v['worst_month_none_at']}) -> {f(v['worst_month_gate'] * 100, 1)} ({v['worst_month_gate_at']})", f"{f(v['maxdd_none'], 1)} -> {f(v['maxdd_gate'], 1)}",
                             'yes' if v['met'] else 'no'])
    w(table(['sleeve', 'USD', 'k', 'sleeve entries (no gate -> gate)', 'share of trades blocked', 'sleeve P&L USD', 'account CVaR 5% (%)', 'CVaR improvement', 'p', 'Holm p (24)',
             'account CAGR %', 'CAGR cost (pts)', 'worst month %', 'MaxDD % (descriptive)', 'rule met'], rows) + '\n')
    met = A3['passes']
    w(f"**Decision (as written):** {'the gate meets the rule in ' + ', '.join('|'.join(str(x) for x in c) for c in met) + ': a candidate money rule is proposed to the owner for those sleeves and sizes (2.12)' if met else 'the rule is met in no sleeve x size cell: no money rule is proposed from D11.3'}.\n")
    # ------------------------------------------------------------------ D11.4
    w('## D11.4 tricks_lore-H11V: lot-rounding buffer for the single-instrument core\n')
    w('Design (D-D11-5): the V7ns core track alone (share 0) on the frozen targets and decision bars, 2014-01-01..2025-12-08, lot 0.00026 BTC, CEX.IO\'s minimum max(10 USD, 1 lot) at every size. '
      'TE = RMS of the daily return difference against the unrounded core (U) at the same cost level. p = the TOST equivalence p of |dCAGR| < 0.3 point (paired stationary bootstrap), the largest over the cost '
      'levels the arm\'s pass names, Holm over the 5 arms per size; the one-sided non-inferiority reading (dCAGR > -0.3) is printed beside and decides nothing.\n')
    for c in SIZES:
        rows = []
        for ex in ('cex0', 'cex25'):
            for a in ('U', 'b') + D4_ARMS:
                r = A4['runs'][f'{c}|{ex}|{a}']; cc = A4['cells'].get(f'{c}|{ex}|{a}')
                if a == 'U':
                    rows.append([ex, ARM_NAME[a], '0 (reference)', f(r['cagr'], 2), '', '', '', f(r['orders_yr'], 1), f(r['turnover_yr'], 2), f(r['mean_abs_exp_gap_pts'], 2), f(r['maxdd'], 1), '', ''])
                    continue
                rows.append([ex, ARM_NAME[a], f(cc['te_ann'], 3), f(r['cagr'], 2), f(cc['d_cagr'], 3), f"{f(cc['d_cagr_ci90'][0], 2)}..{f(cc['d_cagr_ci90'][1], 2)}", f"{pv(cc['p_tost'])} / {pv(cc['p_ni'])}",
                             f(r['orders_yr'], 1), f(r['turnover_yr'], 2), f(r['mean_abs_exp_gap_pts'], 2), f(r['maxdd'], 1),
                             (f"{f(cc['te_vs_b']['est'] * 1e6, 3)} (p {pv(cc['te_vs_b']['p'])})" if 'te_vs_b' in cc else ''), ''])
        S = A4['sizes'][c]
        w(f"**{c} USD.**\n")
        w(table(['cost', 'arm', 'TE (%/yr)', 'CAGR %', 'dCAGR vs U (pts)', 'dCAGR 90% CI', 'p TOST / p NI', 'orders/yr', 'turnover/yr', 'mean |exp - target| (pts)', 'MaxDD %',
                 'TE gain vs (b): mean d (x1e-6; p)', ''], rows) + '\n')
        rows = []
        for a in D4_ARMS:
            ar = S['arms'][a]
            pts = '; '.join(f"{ex}: within {yn(x['within'])}, NI {yn(x['ni'])}, orders <= (b) {yn(x['orders_ok'])}" for ex, x in ar['points'].items())
            rows.append([ARM_NAME[a], pv(S['p'][a]), pv(S['holm'][a]), pv(S['p_ni'][a]), pv(S['holm_ni'][a]), pts, yn(ar['eligible']), yn(ar['eligible_ni_reading'])])
        w(table(['arm', 'p (TOST, max over its costs)', 'Holm p (5 arms)', 'p NI', 'Holm p NI', 'point conditions', 'eligible', 'eligible (NI reading, decides nothing)'], rows) + '\n')
        no_el = not any(S['arms'][a]['eligible'] for a in D4_ARMS)
        why = ('by default: no arm is eligible and (b) itself is not within 0.3 point of U at cex0, so no arm qualifies' if (no_el and not S['b_within'])
               else ('no arm is eligible; (b) is within 0.3 point of U at cex0 and is the only candidate' if no_el else f"lowest cex0 TE among the eligible arms{' and (b)' if S['b_within'] else ''}"))
        w(f"(b) within 0.3 point of U at cex0: {yn(S['b_within'])}. **Shadow default at {c} USD: {S['shadow_default']}** ({why}). "
          f"Under the non-inferiority reading (decides nothing) the choice would be: {S['chosen_ni_reading'] if S['chosen_ni_reading'] not in (None, 'b') else '(b) stays'}.\n")
    rows = [[n, pv(XF['primary']['p'][n]), pv(XF['primary']['holm'][n]), yn(n in XF['primary']['met']), pv(XF['ni_reading']['holm'].get(n))] for n in XF['primary']['p']]
    w('**Cross-family Holm on proposals (2.8 (i)), complete with D11.4.** The list after L.11 has 18 arms: B7.5-1h and B7.5-4h (their F-DIST family-adjusted p, the largest over S1 and S2, out/B7/B7.json), '
      'D1.1\'s 11 cells (their within-entry Holm p, out/D1/D1.json) and D11.4\'s 5 arms (the largest of each arm\'s Holm-adjusted p over the three sizes). '
      f"Program FDR (D6.4) {FDR['gate_as_written']['FDR']:.3f}, FWER {FDR['gate_as_written']['FWER']:.3f}.\n")
    w(table(['arm', 'own p', 'Holm over 18', 'met at 5%', 'Holm over 18 (NI reading for D11.4; decides nothing)'], rows) + '\n')
    w(f"Met: {', '.join(XF['primary']['met']) if XF['primary']['met'] else 'none'}. Every proposal of this PREREG that rests on these arms needs this to hold (2.8 (i)); "
      f"B7.5-4h's cross-family status, 'pending D1, D11' in RESULTS_B7, is now {'met' if 'B7.5-4h' in XF['primary']['met'] else 'not met'}"
      + ("; RESULTS_B7.md's cross-family column and its two 'pending' sentences were updated in fix round 1 (D-D11-14)." if FX else '.') + '\n')
    # ------------------------------------------------------------------ D11.5
    HS = A5['half_spread']
    w('## D11.5 books_systematic-H6V: cost speed limit for the intraday sleeves\n')
    w(f"Design (D-D11-6): cost SR a year = turnover x (half-spread + fee) / sigma, with the time-weighted CEX.IO half-spread of 2024-09-30..2025-12-08 = {HS['mean'] * 1e4:.3f} bp (median {HS['p50'] * 1e4:.4f} bp, "
      f"p90 {HS['p90'] * 1e4:.3f} bp, {HS['minutes']:,} minutes; B5.5 failed, so no model), turnover and sigma from the pre-cost run (half-spread 0, fee 0), the net SR from the sleeve rerun at that half-spread "
      'and fee with a 90% stationary-bootstrap CI. Eligible iff cost <= min(0.08, pre-cost SR / 3) and the CI\'s lower end > 0. Sleeves as D11.3 without the gate, 2016-01-01..2025-12-08; (R) = r(V7ns) - r(v7z).\n')
    rows = []
    for s in SLEEVES:
        for c in SIZES:
            o = A5['cells'][f'{s}|{c}']
            for fk, lab in (('f0', '0%'), ('f25', '0.25%')):
                x = o[fk]
                rows.append([SLEEVE_NAME[s] if c == '85' and fk == 'f0' else '', c if fk == 'f0' else '', lab, o['entries'] if fk == 'f0' else '', f(o['turnover_yr'], 1) if fk == 'f0' else '',
                             f(o['sigma_ann'] * 100, 2) if fk == 'f0' else '', f(o['pre_sr'], 3) if fk == 'f0' else '', f(x['cost_sr'], 4), f"{f(x['limit_carver_008'], 2)} / {f(x['limit_sr3'], 4)}", f(x['limit'], 4), yn(x['cost_ok']),
                             f"{f(x['net_sr'], 3)} ({f(x['net_sr_ci90'][0], 2)}..{f(x['net_sr_ci90'][1], 2)})", yn(x['net_ci_above_0']), yn(x['eligible']), yn(x['ceiling_013']), f"{f(x['cost_sr_2bp'], 4)} / {f(x['cost_sr_p90'], 4)}",
                             d115_verdict(s, c) if fk == 'f0' else ''])
    w(table(['sleeve', 'USD', 'fee', 'entries', 'turnover/yr', 'sigma %/yr', 'pre-cost SR', 'cost SR/yr', 'limits 0.08 / SR/3', 'limit', 'cost ok', 'net SR (90% CI)', 'CI > 0', 'eligible',
             'cost <= 0.13 ceiling', 'cost SR at 2 bp / p90 (decide nothing)', 'verdict'], rows) + '\n')
    fails_all = [f"{s}@{c}" for s in SLEEVES for c in SIZES if not A5['cells'][f'{s}|{c}']['f0']['eligible']]
    untest = ['LD@85'] if (ld85_untestable and FX) else []
    fails = [x for x in fails_all if x not in untest]
    w(f"**Decision (as written):** sleeves not eligible at the measured 0% fee are proposed for shadow in the V0.11 configuration (an owner decision, 2.12): {', '.join(fails) if fails else 'none'}"
      + (f"; {', '.join(untest)}: not testable at this size (the ladder's lot is below the minimum on every day, so it never trades; its registered 'failed' is mechanical, not a cost result, D-D11-14)" if untest else '') + '. '
      'A sleeve eligible at 0% but not at 0.25% is flagged "eligible only while the fee is 0%" (the fee watchdog\'s concern).\n')
    if FX:
        r85 = A5['cells']['R|85']['f0']
        w(f"**What drives the range bid's verdict (fix round 1, D-D11-11).** The range bid passes the cost limit at 0% (cost {f(r85['cost_sr'], 4)} SR a year against {f(r85['limit'], 2)}) and fails only because its net-SR CI "
          f"includes 0 ({f(r85['net_sr_ci90'][0], 2)}..{f(r85['net_sr_ci90'][1], 2)} at 85 USD; the same at 250 and 1,000 USD). It is part of V7ns (2.5: share 1, the live default), so \"proposed for shadow\" means running V7ns without it, which the existing "
          "v7z (share 0) and v7q (share 0.25) shadow families already do (2.5, research V0.06 test 4): the proposal adds no new shadow family. It rests on D-D11-6's pre-run reading that the range bid is one of the note's "
          "\"5-minute sleeves\" (books_systematic.md names \"range harvest, volatility\").\n")
        HSX = FX['D11.5_H_spread']
        w("**Harvest net series and the half-spread (fix round 1, D-D11-12).** The harvest kernel has no half-spread input (it fills at its limit prices), so the H \"net\" rerun applies the fee but not the half-spread: "
          f"at 0% the net series equals the pre-cost series (pre-cost SR = net SR in every H cell: {yn(all(v['pre_eq_net_f0'] for v in HSX.values()))}). The cost line does charge the half-spread "
          + '(' + ', '.join(f"{f(v['spread_cost_sr'], 4)} SR a year at {c} USD" for c, v in HSX.items()) + '), so the cost verdict is right. '
          "The net-SR CI's lower end minus that analytic spread cost stays > 0 everywhere: "
          + '; '.join(f"{c} USD 0% {f(v['ci_lo_f0_minus_spread'], 3)}, 0.25% {f(v['ci_lo_f25_minus_spread'], 3)}" for c, v in HSX.items())
          + f" (CI condition unchanged in every cell: {yn(all(v['ci_condition_unchanged'] for v in HSX.values()))}). No verdict changes.\n")
    # ------------------------------------------------------------------ D11.6
    w('## D11.6 sizing_risk_drawdown-H4: lot-rounding policy for a continuous target (conditional)\n')
    w('Not run. PREREG: "Runs only if B4.3 (the blend) passes." B4.3 failed (blend-family PBO 0.643 >= 0.25; out/B4/RESULTS_B4.md), so there is no continuous blend target. The trial was registered and archived '
      'with that reason (the convention of B3.2-Mstar). sizing_risk_drawdown-H5 (merged) is not run either.\n')
    # ------------------------------------------------------------------ post-run notes
    pp = os.path.join(OUTD, 'D11_postrun.json')
    if os.path.exists(pp):
        PR = json.load(open(pp)); rr = PR['d113_R_85']; ld = PR['d113_LD_85']
        w('## Post-run notes (descriptive; decide nothing)\n')
        w('Written after the registered run by b_D11_post.py (registered as infrastructure, key ' + PR['key'][:16] + '; the same checks were first run once under a throw-away register while verifying the numbers). '
          'Nothing below changes a verdict or was used to choose anything.\n')
        w(f"- **D11.2, why the 85 and 1,000 USD rows coincide.** Batch L's V7ns benchmarks at 85 and 1,000 USD have the same daily returns over 2017-08-17..2025-12-08 (max abs difference "
          f"{PR['d112_v7ns_85_vs_1000_max_abs_daily_return_diff']:.1e}): by August 2017 the 85 USD account is large enough that the minimum order never binds, so both sizes trade the same path. "
          'Days with a different target, by year (blend vs Bitstamp): ' + ', '.join(f"{y} {v['diff']}/{v['days']}" for y, v in PR['d112_diff_days_by_year'].items())
          + f" (2017 from 08-17; 2025-12-09 on is the kill window). The differences are spread over every year, not one data event; on those days the targets differ by {PR['d112_mean_abs_target_gap_on_diff_days']:.2f} on average (a quarter or half step).")
        w(f"- **D11.3 (R), the range bid's sleeve P&L.** The column is the realized round-trip P&L in USD of the range bid's trades (ledger prices, before the 2 bp sell slippage). At 85 USD without the gate: "
          f"{rr['trips']} round trips, {rr['win_share'] * 100:.1f}% winners, mean trip return {rr['mean_trip_ret'] * 100:.2f}%, compounded factor of the trip returns {rr['compounded_factor']:.3f}, but the USD sum is "
          f"{rr['pnl_usd_total']:,.0f} because the account is largest at the end: by year " + ', '.join(f"{y} {v:,.0f}" for y, v in rr['pnl_usd_by_year'].items())
          + '. So the USD sum and the account CAGR effect (V7ns above the fully gated account, which is v7z) have opposite signs; both are as computed.')
        w(f"- **D11.3 / D11.5 (LD) at 85 USD.** The ladder's lot is 1/5 of the 42.5 USD sleeve = {ld['lot_usd']:.1f} USD, below CEX.IO's minimum on every day of the window (minimum {ld['min_usd_min']:.0f}..{ld['min_usd_max']:.1f} USD; "
          f"{ld['days_lot_ge_min']} of {ld['days']} days with lot >= minimum), so the ladder never trades at 85 USD. Its D11.5 'not eligible' at 85 USD means 'cannot run at this size', not a cost failure.")
        w('- **D11.5 (R), what drives the verdict.** The range bid passes the cost limit at 0% (cost 0.012 SR a year against 0.08) but its net SR CI includes 0 at every size, so it is not eligible. '
          'Including the range bid among the "5-minute sleeves" is this batch\'s pre-run reading (D-D11-6: it trades on 5-minute bars inside the frozen engine); the range bid is also part of the V7ns '
          'benchmark (2.5, share 1, the live default), so its "proposed for shadow" is an owner decision that rests on that reading.')
        w('- **D11.1, loss reading.** The PREREG loss (the reference move after the fill until the return) has a small mean because most of the cost of a stale fill is the immediate gap between the fill '
          'price and the reference, which the markout column includes; under both readings the 20-minute GTD cuts the expected loss by far less than 50% on the pre-S3 outages.\n')
    # ------------------------------------------------------------------ consequences
    w('## Consequences (2.12)\n')
    cons = []
    cons.append(f"- D11.1: {'GTD = reprice interval + 5 min becomes a shadow default and an owner proposal' if d1['met'] else 'no proposal; the 2 h GTD stays'}{'' if d1['S3_same'] == d1['met'] else ' (S3 disagrees; blocked until reviewed if it was a pass)'}"
                + (f". The result is {D11_1_LABEL}: it does not show that a 20-minute GTD fails to help; a later PREREG needs the bot's measured outage-length distribution (D-D11-10)." if (FX and not d1['met']) else '.'))
    cons.append(f"- D11.2: {'the single-venue Bitstamp feed stays; no proposal' if A2['decision']['acceptable'] and not A2['decision']['kill_window_violation'] else A2['decision']['verdict']}.")
    cons.append(f"- D11.3: {'candidate money rule for ' + ', '.join('|'.join(str(x) for x in c) for c in met) + ' (owner proposal; shadow first)' if met else 'no money rule proposed'}.")
    cons.append(f"- D11.4: shadow default {', '.join(f'{s} USD: {v}' for s, v in sd.items())}; an owner proposal only where the arm also meets the cross-family Holm (met: {', '.join(n for n in XF['primary']['met'] if n.startswith('D11.4')) or 'none'}).")
    cons.append(f"- D11.5: proposed for shadow (owner decision): {', '.join(fails) if fails else 'none'}"
                + ("; for the range bid (R) the proposal comes from its net-SR CI including 0, not from cost (cost 0.0117 SR a year against the 0.08 limit), and it duplicates the existing v7z/v7q shadow families "
                   "(V7ns without, or with a quarter-size, range bid), so it adds no new shadow family (D-D11-11)" if FX and any(x.startswith('R@') for x in fails) else '')
                + (f"; {', '.join(untest)} is not testable at this size (no shadow proposal from it)" if untest else '') + '.')
    cons.append('- Nothing here changes a live parameter: every consequence is a shadow default plus a written owner proposal, with the owner\'s approval and the 24-hour wait (2.12). No guard here delays an exposure-reducing order.')
    w('\n'.join(cons) + '\n')
    # ------------------------------------------------------------------ deviations
    w('## Deviations and interpretations (2.14)\n')
    w('All choices below were fixed in b_D11.py\'s module docstring before the registered run (the full text is there); none was changed after the run.\n')
    doc = X.__doc__.split('Choices the PREREG\nleaves open (D-D11-*; repeated in RESULTS_D11.md):')[-1] if 'leaves open' in X.__doc__ else X.__doc__
    w('```\n' + doc.strip() + '\n```\n')
    for d in (R.get('deviations_after') or []): w(f"- {d}")
    if FX:
        fdoc = __import__('b_D11_fix1').__doc__
        w('Fix round 1 (b_D11_fix1.py, after the run, decided nothing; its docstring was fixed before its single real run and is the record): D-D11-9 is an interpretation that should have been listed before the run '
          '(static capital instead of 2.6\'s deposit paths); D-D11-10 to D-D11-14 are labels, wording and register corrections.\n')
        w('```\n' + fdoc.split('round (repeated in RESULTS_D11.md, section "Verification log"):')[-1].strip() + '\n```\n')
    # ------------------------------------------------------------------ trial records
    w('\n## Trial records (2.9)\n')
    TR = trial_rows(); byk = {}
    for r in TR: byk.setdefault((r.get('key') or '').split('|rerun')[0], []).append(r)
    rows = []
    for k, rs in byk.items():
        r0 = rs[0]; st = ', '.join(r.get('status', '') for r in rs); last = rs[-1]
        rows.append([r0.get('kind'), r0.get('family'), r0.get('name', '')[:90], st, '' if last.get('sr') is None else f"{last['sr']:.3f}", last.get('n', ''), (k or '')[:16], (last.get('note') or '')[:240]])
    w(table(['kind', 'family', 'name', 'statuses', 'sr', 'n', 'key', 'note (last line)'], rows) + '\n')
    n_det = len([k for k, rs in byk.items() if rs[0].get('family') == 'deterministic' and rs[0].get('kind') == 'test'])
    n_var = len([k for k, rs in byk.items() if rs[0].get('family') == 'deterministic' and rs[0].get('kind') == 'variant'])
    n_inf = len([k for k, rs in byk.items() if rs[0].get('family') == 'infrastructure'])
    w(f"{n_det} deterministic trials (D11.1, D11.2, 2 D11.3, 5 D11.4, 4 D11.5, D11.6 archived)"
      + (f", {n_var} counted deterministic variants (fix round 1: the D11.4 arms' sr, D-D11-13; they decide nothing)" if n_var else '')
      + f", {n_inf} infrastructure registrations (the run's references and checks; the post-run descriptive checks"
      + ('; the record of their first, throw-away run; fix round 1' if FX else '') + '), 1 vault_open. Seeds: '
      + ', '.join(f'{k} {v}' for k, v in R['seeds'].items()) + '.\n')
    if FX:
        w(f"sr on the register: D11.4's own status lines carry no sr (written by the registered run); the register does not write a second line with the same key and status, so each arm's sr "
          "(the TOST t of |dCAGR| < 0.3 point, the smallest over its sizes and cost levels) is on its variant line D11.4-x-sr-fix1: "
          + ', '.join(f"{a} {v['sr']:.3f} ({v['at']})" for a, v in FX['D11.4_sr']['arms'].items())
          + f" (recomputed from the registered daily returns with the registered seed and draws; every registered d, p and CI reproduced, max abs difference {FX['D11.4_sr']['repro_max_abs_diff']:.1e}). "
          "D11.1 and D11.2 decide on a threshold of a simulated mean or share (no t). D11.3's and D11.5's status lines each summarise several cells (12 per gate level; 3 sizes x 2 fees per sleeve); their per-cell "
          "statistics (the dCVaR bootstrap p; the net SR with its CI) are in the tables above and were not put on the register (left as written; the verifier did not ask for them).\n")
    # ------------------------------------------------------------------ files
    w('## Files\n')
    w('- out/D11/D11.json: every number of this file (and more), keys and checks.\n- out/D11/D11_1_outages_pre.csv.gz, D11_1_outages_S3.csv.gz: each simulated outage and order (T = 20 and 120).\n'
      '- out/D11/D11_2_daily_85.csv.gz: daily value and target of V7ns on the Bitstamp and the blended feed (85 USD).\n- out/D11/D11_3_account_values.csv.gz: account values per sleeve, size and gate.\n'
      '- out/D11/D11_4_daily_returns.csv.gz: daily returns of every D11.4 arm, size and cost.\n- out/D11/D11_postrun.json: the post-run descriptive checks (b_D11_post.py).\n- out/D11/run_log.txt: the run log.\n'
      + ('- out/D11/D11_fix1.json: fix round 1 (b_D11_fix1.py): key check, D11.4 TOST t per cell and arm with the reproduction, the harvest spread check, the RESULTS_B7 edits and the register rows added.\n' if FX else ''))
    if FX: verification_log(w, R, FX, A1, A4, A5, PR0, D11_1_LABEL)
    txt = '\n'.join(W)
    open(os.path.join(OUTD, 'RESULTS_D11.md'), 'w').write(txt)
    return txt

if __name__ == '__main__':
    report()
