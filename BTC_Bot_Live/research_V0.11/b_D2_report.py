"""research_V0.11 batch D2: writes out/D2/RESULTS_D2.md from out/D2/D2.json and the register (reads no market data, runs nothing)."""
import os, sys, json
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, 'out', 'D2')

def f(x, d=1, pct=False, sign=False):
    if x is None: return 'n/a'
    if isinstance(x, str): return x
    v = x * 100 if pct else x
    s = f'{v:+,.{d}f}' if sign else f'{v:,.{d}f}'
    return s + ('%' if pct else '')

def usd(x): return 'n/a' if x is None else f'{x:,.0f}'

def main():
    J = json.load(open(os.path.join(OUTD, 'D2.json')))
    FX = json.load(open(os.path.join(OUTD, 'D2_fix1.json'))) if os.path.exists(os.path.join(OUTD, 'D2_fix1.json')) else None
    fxmin = f" (fix round 1: {FX['elapsed_s'] / 60:.1f} min)" if FX else ''
    rows = [json.loads(l) for l in open(os.path.join(HERE, 'out', 'trials.jsonl')) if l.strip()]
    mine = [r for r in rows if str(r.get('name', '')).startswith(('D2.', 'D2-', 'batch D2'))]
    o = []; w = o.append
    A21, A22, A23, A24, A25, CAL = J['D21'], J['D22'], J['D23'], J['D24'], J['D25'], J['exact_calibration']
    w('# RESULTS_D2: batch D2, tax lots and after-tax comparisons under generic rule types (research_V0.11)\n')
    w(f"PREREG.md SHA-256 {J['prereg_sha256']} (checked before and after the run: {'unchanged' if J['prereg_after'] == J['prereg_sha256'] else 'CHANGED'}). "
      f"Code: b_D2.py (registered run; imports b_D1.py read-only for D1's switchable engine), b_D2_fix1.py (fix round 1: the 2.6 minimum-order variant and two "
      f"register status lines), b_D2_report.py (this file; fix round 2 changed only its D2.5 verdict cells, no rerun). lib*.py not edited. Runtime {J['elapsed_s'] / 60:.1f} min"
      f"{fxmin}, one process, numba limited to 2 threads.\n")
    w('Section 16 of PREREG (D2.1-D2.5), deterministic entries (family `deterministic`, 2.9), on the full frozen engine with the BID track through the engine\'s deposit hook '
      '(section 14): V7ns = short 0, no interest, range bid on, cex0 (0% fees + 2 bp), price-dependent minimum at 85 USD, fixed 10 USD at 1,000 USD (2.6; the other rule '
      'of 2.6 at each size is reported in the fix-round section, D-D2-13), 2014-01-01..2025-12-08. **No jurisdiction is assumed.** Every rate is a round number for a generic rule type (F20/F40 flat on net realized gains with '
      'carry-forward; X20/X40 short-held gains taxed, long-held (>= 365 days) exempt; RR 40% short / 20% long; B45 business-income reclassification at 45%; '
      'NO no loss offset; AVG average-cost pooling). Any recommendation about lots or tax is a question for the owner\'s accountant. '
      'No S3 value was read or printed: every arm and benchmark run is cut at its window end (by 2025-12-08); the five neutral checks run lib_engine.run, '
      'which computes to the end of the store in memory, and compare only the days up to the window end, so no S3 value reaches any output (D-D2-12); the D2.4 '
      'bootstrap source ends 2025-12-08; CEX.IO quotes are read to 2025-12-08 23:59. No vault_open is owed (2.9). This batch has no crash result, so the crash-registry borderline set (batch L, L.1 fail branch) '
      'does not apply here.\n')
    # ---------------------------------------------------------------- verdict
    d21 = A21['decision']
    if FX:
        C = FX['compare']; P_ = FX['paths']; WX = FX['windows']
        same21 = all(C[f'D21|{nm}']['max_abs_diff'] == 0 for nm in ('85', '85+25', '1000')) and P_['1000|V7ns']['max_abs_diff_value'] == 0
        same25 = all(C[f'D25|{nm}']['max_abs_diff'] == 0 for nm in ('85', '85+25', '1000'))
        v21 = (f"; 2.6 minimum-order variant (price-dependent minimum at 1,000 USD, fixed 10 USD at 85 and 85 + 25 USD): "
               f"{'the same daily path and every number identical (max abs difference 0)' if same21 else 'numbers differ, see the fix-round section'}")
        v25 = (f"; 2.6 minimum-order variant: {'every number identical (max abs difference 0)' if same25 else 'numbers differ, see the fix-round section'}")
        pb_same = not any('p_beat' in d['path'] for d in C['D22']['differ']); p1_same = not any('/part1/' in d['path'] or 'flag' in d['path'] for d in C['D22']['differ'])
        gmax = max([abs(d['variant'] - d['registered']) for d in C['D22']['differ'] if 'gap_med' in d['path']] or [0.])
        v22 = (f"; 2.6 variant (fixed 10 USD at 85 USD): t* and flag {'unchanged' if p1_same else 'CHANGED'}; {WX['rows_differ']} of {WX['rows']} window runs differ "
               f"(starts 2018-2020); all P(beat) values {'unchanged' if pb_same else 'change'}, median gaps within {gmax:.2f} pts")
    else: v21 = v25 = v22 = ''
    w('## Verdict\n')
    w('| arm | what | verdict (PREREG rule) | key numbers |\n|---|---|---|---|')
    for m in ('HIFO', 'TAXMIN'):
        d = d21[m]; ups = '; '.join(f"{r}: " + ', '.join(f"{nm} {f(d['per_rule'][r]['uplift'][nm], 1, pct=True, sign=True)}" for nm in ('85', '85+25', '1000')) for r in ('F20', 'F40', 'X20', 'X40', 'RR')) + v21
        w(f"| D2.1-{m} | {m} vs FIFO on identical trades | {'passed: listed as a question for the accountant under ' + ', '.join(d['listed_rules']) if d['met'] else 'failed (no rule type with >= +2% at all three sizes)'} | {ups} |")
    p1 = A22['part1']
    nv = [(k, v) for k, v in p1.items() if k.endswith('never_sold')]
    def ts(v): return '>= 99.9%' if v['tstar'] is None else f"{v['tstar'] * 100:.1f}%"
    w(f"| D2.2 | after-tax V7ns vs hold: t*, 5-year windows | ran (output only); flag t* < 50% (never sold): **{'RAISED' if A22['flag_tstar_below_50_never_sold'] else 'not raised'}** | "
      + '; '.join(f"t* {k.replace('|', ' ')} {ts(v)}" for k, v in p1.items() if '|FIFO|flat|' in k) + v22 + ' |')
    d23 = A23['85']
    w(f"| D2.3 | BID-off / low-turnover core (output only) | ran (screening) | 85 USD: sells/yr V7ns {d23['V7ns']['sells_yr']:.1f}, v7z {d23['v7z']['sells_yr']:.1f}, v7z+absorb {d23['v7z+absorb']['sells_yr']:.1f}; "
      f"after-tax gap v7z(F20) - V7ns(B45) {f(d23['v7z']['gap_F20_vs_V7ns_B45_pts'], 2, sign=True)} pts/yr (full-span in-sample history ledgers, no timing haircut; "
      f"not the note's central-row 5-year metric, D-D2-14); pre-tax gap v7z - V7ns {f(d23['v7z']['pre_gap_vs_V7ns_pts'], 2, sign=True)} pts/yr |")
    c0 = A24['cells']['H1|dep0']['decision']['per_horizon']
    w(f"| D2.4-HS30 | 30% never-sold hold sleeve vs V-TAXMIN under X40 | {'passed (recorded as an option to raise privately with the accountant)' if A24['met_all_cells'] else 'failed; the fail rests on the central row, which fails under the registered 60-day block and under the Politis-White block alike (D-D2-15)'} | "
      f"central, no deposits: CAGR diff 3 y {f(c0['3y']['cagr_diff_pts'], 2, sign=True)} / 5 y {f(c0['5y']['cagr_diff_pts'], 2, sign=True)} pts (bar +0.5), MaxDD diff 3 y {f(c0['3y']['mdd_diff_pts'], 2, sign=True)} / 5 y {f(c0['5y']['mdd_diff_pts'], 2, sign=True)} pts (bar -3); all four cells: {'met' if A24['met_all_cells'] else 'not met'}; registered block: no cell meets the rule; Politis-White block (counted variant): central row "
      f"{'met' if any(A24['pw_variant']['cells'][c]['decision']['met'] for c in ('H1|dep0', 'H1|dep25')) else 'not met'} |")
    for L in (10, 20):
        # fix round 2: one share of the PV of tax per rate (the first report gave only the 40% share next to both rates)
        x = A25['85']; w(f"| D2.5-L{L} | 0%-fee loss harvesting at L = {L}% (upper bound) | ran (output only) | 85 USD: net PV value (share of the PV of tax without harvesting) "
                         f"{usd(x[f'r20|L{L}']['net_value'])} USD ({f(x[f'r20|L{L}']['net_pct_of_pv_tax'], 1, pct=True)}) at 20%, "
                         f"{usd(x[f'r40|L{L}']['net_value'])} USD ({f(x[f'r40|L{L}']['net_pct_of_pv_tax'], 1, pct=True)}) at 40%; harvests/yr {x[f'r40|L{L}']['harvests_yr']:.1f}{v25} |")
    w('')
    w('Every consequence is at most a question for the owner\'s accountant or an owner report (2.12); nothing live changes, and no lot method or rule type is set '
      'by this research. Evidence rung: L1 in-sample (2.4).\n')
    # ---------------------------------------------------------------- checks
    w('## Engine and kernel checks (before any arm)\n')
    w('| check | max abs difference of the daily value (USD) | ledger rows equal |\n|---|---|---|')
    for k, v in J['checks'].items():
        if isinstance(v, dict): w(f"| D2 engine vs lib_engine.run: {k} ({v['start']}..{v['end']}, capital {v['capital']:.0f}, monthly {v['monthly']:.0f}, share {v['share']:.0f}) | {v['max_abs_diff']} | {'yes' if v['ledger_rows_equal'] else 'no'} |")
    w(f"\nAll neutral checks: {'pass' if J['checks']['ok'] else 'FAIL'}. Lot book vs m x engine BTC on every day (F40, FIFO and HIFO, all three ledgers): max relative difference {J['lots_check_max_rel']:.2e}.\n")
    w('Kernel checks on synthetic ledgers only (development, before the run; scratchpad test, not part of the registered run): the exact-ledger kernel equals the '
      'source taxlib.after_tax without deposits (max relative difference 2e-16, FIFO and HIFO, 20% and 40%); with 25 USD a month it equals a synthetic '
      'fixed-fraction strategy that really pays its taxes (every rule kind and lot method, max relative difference 2e-15), where taxlib\'s scaling of later '
      'deposits was 4.5% too low (F40 FIFO); hand-computed examples for F20, X40, RR, NO40, AVG20, the TAXMIN orders and hold; the taxkern port equals the '
      'source kernel on synthetic inputs bit for bit.\n')
    w('**Exact engine calibration of the scaling kernel (D-D2-9; decides nothing).** The tax is paid inside the engine as a withdrawal on 1 January, iterated year by year; '
      'after-tax terminal wealth of that run vs the kernel\'s (the kernel scales the pre-tax ledger):\n')
    w('| ledger | rule | lot | exact TW (USD) | kernel TW (USD) | kernel / exact - 1 | exact taxes | kernel taxes | min engine cash (USD) |\n|---|---|---|---|---|---|---|---|---|')
    for k, v in CAL.items():
        if k.endswith('HIFO_uplift'): continue
        nm, rule, m = k.split('|'); w(f"| {nm} | {rule} | {m} | {usd(v['exact_tw'])} | {usd(v['kernel_tw'])} | {f(v['rel_diff'], 2, pct=True, sign=True)} | {usd(v['exact_taxes'])} | {usd(v['kernel_taxes'])} | {f(v['min_cash'], 2)} |")
    w('\n| ledger | rule | HIFO uplift, exact engine | HIFO uplift, kernel |\n|---|---|---|---|')
    for k, v in CAL.items():
        if k.endswith('HIFO_uplift'):
            nm, rule, _ = k.split('|'); w(f"| {nm} | {rule} | {f(v['exact'], 2, pct=True, sign=True)} | {f(v['kernel'], 2, pct=True, sign=True)} |")
    w('')
    # ---------------------------------------------------------------- D2.1
    w('## D2.1 gap_after_tax_goal_by_rule_type-H1: lot method on identical trades\n')
    w('Merged: deposits_custody_tax-H4. Exact frozen-engine ledgers 2014-01-01..2025-12-08; annual netting by calendar year with carry-forward, the tax paid on 1 January '
      'out of the account (its BTC part sold by the same lot method), liquidation of every lot at the 2025-12-08 close. TAXMIN = the lot with the least tax per unit at each '
      'sale under the rule type (= HIFO under F rules). Rule: uplift >= +2% vs FIFO at all three account sizes -> listed as a question for the accountant.\n')
    w('| ledger | rule | after-tax TW FIFO | HIFO | TAXMIN | uplift HIFO | uplift TAXMIN | after-tax CAGR FIFO | taxes paid + liquidation, FIFO | long-held share of realized gains FIFO / HIFO / TAXMIN |\n|---|---|---|---|---|---|---|---|---|---|')
    for nm in ('85', '85+25', '1000'):
        C = A21['cells'][nm]
        for r in ('F20', 'F40', 'X20', 'X40', 'RR'):
            c = C[r]; ls = lambda x: f(x['rL'] / (x['rS'] + x['rL']), 1, pct=True) if (x['rS'] + x['rL']) else 'n/a'
            w(f"| {nm} | {r} | {usd(c['FIFO']['tw'])} | {usd(c['HIFO']['tw'])} | {usd(c['TAXMIN']['tw'])} | {f(c['HIFO']['uplift'], 2, pct=True, sign=True)} | {f(c['TAXMIN']['uplift'], 2, pct=True, sign=True)} | "
              f"{f(c['FIFO']['cagr'], 1, pct=True)} | {usd(c['FIFO']['tax_paid'] + c['FIFO']['liq'])} | {ls(c['FIFO'])} / {ls(c['HIFO'])} / {ls(c['TAXMIN'])} |")
        t = C['T0']; w(f"| {nm} | T0 (pre-tax) | {usd(t['tw'])} |  |  |  |  | {f(t['cagr'], 1, pct=True)} (MaxDD {f(t['mdd'], 1, pct=True)}) |  |  |")
    w('\n| method | rule | sizes meeting +2% | listed | size-dependent |\n|---|---|---|---|---|')
    for m in ('HIFO', 'TAXMIN'):
        for r in ('F20', 'F40', 'X20', 'X40', 'RR'):
            x = d21[m]['per_rule'][r]; w(f"| {m} | {r} | {', '.join(x['sizes_met']) or 'none'} | {'yes' if x['listed'] else 'no'} | {'yes' if x['size_dependent'] else 'no'} |")
    w('')
    # ---------------------------------------------------------------- D2.2
    w('## D2.2 deposits_custody_tax-H5: after-tax V7ns vs hold\n')
    w('Merged: out_of_box-H6, gap_after_tax_goal_by_rule_type-H2. **Part 1, t\\*** (full span 2014-01-01..2025-12-08): the flat rate at which V7ns\'s after-tax CAGR '
      '(time-weighted; deposits as flows, taxes as losses) equals hold\'s; "disc" = long-held gains at half the rate. Hold buys at the daily close of the start and of each deposit day.\n')
    w('| ledger | lot | rule | hold | t* | grid sign changes | gap at t = 0 (pts) | gap at 20% | gap at 40% |\n|---|---|---|---|---|---|---|---|---|')
    for k, v in p1.items():
        nm, m, kind, hv = k.split('|'); g = dict(zip(v['grid'], v['gap']))
        w(f"| {nm} | {m} | {kind} | {hv.replace('_', ' ')} | {ts(v)} | {v['sign_changes']}{' (flagged: more than one)' if v['multiple_crossings'] else ''} | {f(g[0.0] * 100, 2, sign=True)} | {f(g[0.2] * 100, 2, sign=True)} | {f(g[0.4] * 100, 2, sign=True)} |")
    w(f"\nFlag (t* < 50% in any never-sold cell): **{'raised' if A22['flag_tstar_below_50_never_sold'] else 'not raised'}**.\n")
    w(f"**Part 2, 5-year windows** ({A22['n_windows']} starts 2014-01..2020-12, 85 USD, FIFO lots; halves 2014-01..2017-06 and 2017-07..2020-12). P(beat) = share of windows where "
      "V7ns's after-tax terminal wealth exceeds hold's (hold liquidated under the same rule; F20 for B45); gap = median paired after-tax CAGR difference.\n")
    for mo in ('0', '25'):
        S = A22['windows'][mo]
        w(f"*{'No deposits' if mo == '0' else '25 USD a month'}* (pre-tax: P(beat) {f(S['pre_tax']['p_beat'], 1, pct=True)}, median gap {f(S['pre_tax']['gap_med_pts'], 2, sign=True)} pts)\n")
        w('| rule (hold rule) | P(beat) | first half | second half | P(beat hold never sold) | median gap (pts) | p10 / p90 gap | median gap halves | median CAGR V7ns / hold |\n|---|---|---|---|---|---|---|---|---|')
        for r in ('F20', 'F40', 'NO20', 'NO40', 'AVG20', 'AVG40', 'B45'):
            x = S[r]
            w(f"| {r} ({x['hold_rule']}) | {f(x['p_beat'], 1, pct=True)} | {f(x['p_beat_h1'], 1, pct=True)} | {f(x['p_beat_h2'], 1, pct=True)} | {f(x['p_beat_never_sold'], 1, pct=True)} | "
              f"{f(x['gap_med_pts'], 2, sign=True)} | {f(x['gap_p10_pts'], 1, sign=True)} / {f(x['gap_p90_pts'], 1, sign=True)} | {f(x['gap_med_h1'], 2, sign=True)} / {f(x['gap_med_h2'], 2, sign=True)} | "
              f"{f(x['v_cagr_med'], 1, pct=True)} / {f(x['h_cagr_med'], 1, pct=True)} |")
        for v in ('sold', 'never'):
            x = S[f'tstar_{v}']
            w(f"\nt* per window (FIFO, flat, hold {'sold at the end' if v == 'sold' else 'never sold'}; descriptive): median {'>= 99.9%' if x['median'] is None else f(x['median'], 1, pct=True)}, "
              f"p10 {'>= 99.9%' if x['p10'] is None else f(x['p10'], 1, pct=True)}, share < 50% {f(x['share_below_50'], 1, pct=True)}, share 0 (hold ahead pre-tax) {f(x['share_zero'], 1, pct=True)}, share >= 99.9% {f(x['share_ge_999'], 1, pct=True)}.")
        w('')
    w('Per-window rows: out/D2/D2_2_windows.csv.\n')
    # ---------------------------------------------------------------- D2.3
    w('## D2.3 gap_after_tax_goal_by_rule_type-H3: cost of a BID-off, low-turnover core\n')
    w('Engine with and without the BID track (V7ns vs v7z) and with D1.3\'s drift absorption, 2014-01-01..2025-12-08; after-tax CAGR on the exact ledgers (FIFO). '
      'Output only (screening). The note\'s informational bar ("BID-off under F20 beats BID-on under B45 by >= 2 pts/yr") is printed, not applied. '
      'The last column (the note\'s classification-hedge number) is computed here on the full-span in-sample history ledgers (exact, no timing haircut); '
      'the note defined its bar on its central bootstrap row at 5 years (50% timing haircut), so this column is not the note\'s metric and is not compared '
      'with that bar as if it were (D-D2-14). The central-row figure was not computed.\n')
    w('| ledger | variant | sells/yr (core / BID) | buys/yr | pre-tax CAGR | MaxDD | after-tax CAGR F20 | B45 | gap vs V7ns, F20 (pts) | gap vs V7ns, B45 (pts) | variant F20 - V7ns B45 (pts) |\n|---|---|---|---|---|---|---|---|---|---|---|')
    for nm in ('85', '85+25'):
        for var in ('V7ns', 'v7z', 'V7ns+absorb', 'v7z+absorb'):
            x = A23[nm][var]
            w(f"| {nm} | {var} | {x['sells_yr']:.1f} ({x['core_sells_yr']:.1f} / {x['bid_sells_yr']:.1f}) | {x['buys_yr']:.1f} | {f(x['pre_cagr'], 1, pct=True)} | {f(x['pre_mdd'], 1, pct=True)} | "
              f"{f(x['cagr_F20'], 1, pct=True)} | {f(x['cagr_B45'], 1, pct=True)} | {f(x['gap_F20_vs_V7ns_F20_pts'], 2, sign=True)} | {f(x['gap_B45_vs_V7ns_B45_pts'], 2, sign=True)} | {f(x['gap_F20_vs_V7ns_B45_pts'], 2, sign=True)} |")
    w('')
    # ---------------------------------------------------------------- D2.4
    s = A24['src']
    w('## D2.4 gap_after_tax_goal_by_rule_type-H5: conditional hold sleeve under an X40-type rule\n')
    w(f"The note's kernel (taxkern.sim, ported unchanged) on a stationary bootstrap (mean block 60 days, 10,000 paths, seed {J['seeds']['D2.4']}) of this research's V7ns "
      f"(85 USD, no deposits) daily series {s['first']}..{s['last']} ({s['n_days']} days; {s['trade_days']} trade days, {s['cut_days']} target-cut days; in-sample timing "
      f"{s['timing_pts_yr']:.1f} pts/yr; central drift shift {s['drift_shift_bp_day_H1']:.2f} bp/day). Rule X40. Decision (strict): in all four cells at 3 y and 5 y, "
      'median CAGR(HS30) >= median CAGR(TAXMIN) + 0.5 point and median MaxDD(HS30) >= median MaxDD(TAXMIN) - 3 points.\n')
    w('| row | deposits | horizon | V-TAXMIN CAGR / MaxDD | V-HS30 CAGR / MaxDD | V-FIFO CAGR / MaxDD | hold CAGR / MaxDD | HS30 - TAXMIN CAGR (pts) | MaxDD (pts) | P(beat hold) TAXMIN / HS30 | CVaR5 TAXMIN / HS30 | met |\n|---|---|---|---|---|---|---|---|---|---|---|---|')
    for ck, c in A24['cells'].items():
        row, dep = ck.split('|')
        for hi, hn in ((0, '1y'), (1, '3y'), (2, '5y')):
            a = c['V_TAXMIN'][hi]; b = c['V_HS30'][hi]; fi = c['V_FIFO'][hi]; h = c['hold'][hi]; dec = c['decision']['per_horizon'].get(hn)
            w(f"| {row} | {dep[3:]} | {hn} | {f(a['cagr_v'], 1, pct=True)} / {f(a['mdd_v_p50'], 1, pct=True)} | {f(b['cagr_v'], 1, pct=True)} / {f(b['mdd_v_p50'], 1, pct=True)} | "
              f"{f(fi['cagr_v'], 1, pct=True)} / {f(fi['mdd_v_p50'], 1, pct=True)} | {f(h['cagr'], 1, pct=True)} / {f(h['mdd'], 1, pct=True)} | {f((b['cagr_v'] - a['cagr_v']) * 100, 2, sign=True)} | "
              f"{f((b['mdd_v_p50'] - a['mdd_v_p50']) * 100, 2, sign=True)} | {f(a['p_beat'], 1, pct=True)} / {f(b['p_beat'], 1, pct=True)} | {f(a['cvar5_v'], 1, pct=True)} / {f(b['cvar5_v'], 1, pct=True)} | "
              f"{'' if dec is None else ('yes' if dec['met'] else 'no')} |")
    w(f"\nAll four cells: {'met' if A24['met_all_cells'] else 'not met'}; the note's own pre-set cell (central, no deposits): {'met' if A24['met_note_cell'] else 'not met'}; "
      f"cells meeting the rule with the registered block: {', '.join(c for c, v in A24['cells'].items() if v['decision']['met']) or 'none'}.\n")
    w('**Calibration (the note\'s pre-set bar: after-tax wealth within 10%, long-held share within 5 points):** the kernel in historical order (one path) vs the exact-ledger kernel, 85 USD.\n')
    w('| rule, lot | reconstruction after-tax (USD) | exact (USD) | difference | long-held share recon / exact | difference (pts) |\n|---|---|---|---|---|---|')
    for k, v in A24['calibration']['cells'].items():
        w(f"| {k} | {usd(v['recon_after_tax'])} | {usd(v['exact_after_tax'])} | {f(v['rel_diff'], 1, pct=True, sign=True)} | {f(v['recon_long_share'], 1, pct=True)} / {f(v['exact_long_share'], 1, pct=True)} | {f(v['long_share_diff_pts'], 1, sign=True)} |")
    w(f"\nCalibration: {'pass' if A24['calibration']['ok'] else 'FAIL (the bias is printed beside every D2.4 number)'}.\n")
    pv = A24.get('pw_variant')
    if pv:
        w(f"**Counted variant D2.4-HS30-pwblock (decides nothing):** mean block = Politis-White of V7ns's daily returns = {pv['block']:.1f} days.\n")
        w('| row | deposits | HS30 - TAXMIN CAGR 3 y / 5 y (pts) | MaxDD 3 y / 5 y (pts) | met |\n|---|---|---|---|---|')
        for ck, c in pv['cells'].items():
            row, dep = ck.split('|'); d = c['decision']['per_horizon']
            w(f"| {row} | {dep[3:]} | {f(d['3y']['cagr_diff_pts'], 2, sign=True)} / {f(d['5y']['cagr_diff_pts'], 2, sign=True)} | {f(d['3y']['mdd_diff_pts'], 2, sign=True)} / {f(d['5y']['mdd_diff_pts'], 2, sign=True)} | {'yes' if c['decision']['met'] else 'no'} |")
        w('\n**Reading of the D2.4 decision (D-D2-15).** The "all four cells" reading is this batch\'s own (fixed in b_D2.py\'s docstring before the run). With the '
          'registered 60-day block no cell meets the rule, so D2.4 fails under every reading (all cells, any cell, the note\'s central cell). Under the Politis-White '
          'block (counted variant) an "any cell" reading would be met by the history row without deposits; the central row fails under both blocks, so any reading '
          'that includes the note\'s own central cell gives "failed". The verdict rests on the central row.\n')
    # ---------------------------------------------------------------- D2.5
    w('## D2.5 out_of_box-H7: 0%-fee loss harvesting (upper bound)\n')
    w('FIFO lots of the D2.1 ledgers; at each day\'s close every lot at least L below its basis is sold at the bid and rebought at the ask (half-spread from CEX.IO quotes '
      'from 2024-09-30, else 2.2 bp a side); no tax feedback. Value = PV at 5% a year of the tax without harvesting minus with harvesting, minus the PV of the spread. '
      '**Upper bound: wash-sale-type and same-day matching rules are not modelled; whether this is allowed at all is the accountant\'s question.**\n')
    w('| ledger | rate | L | PV tax, no harvest | PV tax, harvest | PV spread | net value (USD) | net / PV tax | harvests/yr | total tax no harvest / harvest |\n|---|---|---|---|---|---|---|---|---|---|')
    for nm in ('85', '85+25', '1000'):
        for rate in (20, 40):
            for L in (10, 20):
                x = A25[nm][f'r{rate}|L{L}']
                w(f"| {nm} | {rate}% | {L}% | {usd(x['pv_tax_no_harvest'])} | {usd(x['pv_tax_harvest'])} | {f(x['pv_spread'], 2)} | {usd(x['net_value'])} | {f(x['net_pct_of_pv_tax'], 1, pct=True)} | {x['harvests_yr']:.1f} | {usd(x['total_tax_no_harvest'])} / {usd(x['total_tax_harvest'])} |")
    hi = A25['85']['half_spread']; w(f"\nCEX.IO half-spread used on {hi['days_quoted']} days (median {f(hi['median_quoted_bp'], 2)} bp); 2.2 bp on the other days.\n")
    # ---------------------------------------------------------------- fix round 1: 2.6 minimum-order variant
    if FX:
        w('## 2.6 minimum-order variant (fix round 1, D-D2-13; decides nothing)\n')
        w(f"PREREG 2.6: at 1,000 USD the fixed lot is the default and the hook result (the price-dependent minimum) is reported; at 85 USD the price-dependent minimum is "
          f"the default and the fixed lot is the reported variant. The registered run used the defaults only. Fix round 1 (b_D2_fix1.py, counted variant "
          f"`D2-minorder`, key {FX['key_variant'][:16]}, {FX['n_engine_runs']} engine runs) reran every D2 arm with b_D2.py's own functions and the other rule: "
          "the price-dependent minimum at 1,000 USD (D2.1, D2.5) and the fixed 10 USD minimum at 85 and 85 + 25 USD (D2.1-D2.5). Every full-span configuration "
          "was run under both rules in the fix round and compared day by day; every arm number was compared with out/D2/D2.json.\n")
        w('| full-span run (2014-01-01..2025-12-08) | registered rule | variant rule | max abs difference of the daily value (USD) | ledger rows registered / variant | ledgers equal |\n|---|---|---|---|---|---|')
        for k, v in FX['paths'].items():
            nm, var = k.split('|'); rr = 'price-dependent' if v['registered_rule']['minbtc'] > 0 else 'fixed 10 USD'; vr = 'price-dependent' if v['variant_rule'] == 'price' else 'fixed 10 USD'
            w(f"| {nm} {var} | {rr} | {vr} | {v['max_abs_diff_value']} | {v['ledger_rows'][0]} / {v['ledger_rows'][1]} | {'yes' if v['ledger_equal'] else 'no'} |")
        w('\n| arm | numeric fields compared | fields that differ | max abs difference |\n|---|---|---|---|')
        for k in ('D21|85', 'D21|85+25', 'D21|1000', 'D22', 'D23', 'D24', 'D25|85', 'D25|85+25', 'D25|1000'):
            v = FX['compare'][k]; w(f"| {k.replace('D2', 'D2.', 1).replace('|', ' at ')} | {v['numeric_fields']} | {v['n_differ']} | {v['max_abs_diff']:.4g} |")
        WX = FX['windows']
        w(f"\nAt 1,000 USD the price-dependent minimum gives the same path as the fixed lot (difference 0.0), so D2.1 and D2.5 are unchanged; at 85 and 85 + 25 USD the "
          f"full-span paths are also identical (the account is far above the minimum by 2021, D-L18), so D2.1, D2.2 part 1 (t*), D2.3, D2.4 and D2.5 are unchanged.\n")
        w(f"D2.2 part 2 (5-year windows at 85 USD): {WX['rows_differ']} of {WX['rows']} window runs differ ({WX['rows_differ_by_deposit']['0']} without deposits, "
          f"{WX['rows_differ_by_deposit']['25']} with 25 USD a month; starts {WX['starts_differ'][0]}..{WX['starts_differ'][-1]}, whose small accounts "
          f"reach 2021 and later, when the price-dependent minimum is above 10 USD (BTC above about 38,500 USD); pre-tax terminal value at most {WX['pre_v_rel_diff_max'] * 100:.1f}% apart). The summary fields that change "
          "(every P(beat), the part 1 t* values and the flag are unchanged):\n")
        w('| field | registered | variant (fixed 10 USD) |\n|---|---|---|')
        for d in FX['compare']['D22']['differ']:
            pth = d['path'].strip('/').split('/')
            nmf = dict(gap_med_pts='median pre-tax CAGR gap' if pth[2] == 'pre_tax' else 'median after-tax CAGR gap', gap_med_h2='median gap, second half', v_cagr_med='median after-tax CAGR of V7ns', median='median t*')
            rl = dict(pre_tax='pre-tax', tstar_never='t* per window, hold never sold', tstar_sold='t* per window, hold sold').get(pth[2], pth[2])
            lab = f"{'no deposits' if pth[1] == '0' else '25 USD a month'}, {rl}, {nmf.get(pth[3], pth[3])}"
            sc = 100 if pth[3] in ('v_cagr_med', 'median') else 1; unit = '%' if sc == 100 else ' pts'
            w(f"| {lab} | {d['registered'] * sc:+.2f}{unit} | {d['variant'] * sc:+.2f}{unit} |")
        dv, dr = FX['decisions_variant'], FX['decisions_registered']
        w(f"\nDecisions under the variant: {'identical to the registered run' if dv == dr else 'DIFFERENT: ' + json.dumps(dv)} (D2.1 listed rules, D2.2 flag, D2.4 all cells and "
          "the note's cell, the pw-block cells). Per-window rows of the variant: out/D2/D2_fix1_minorder_windows.csv; all numbers: out/D2/D2_fix1.json.\n")
    o.append('%%BODY%%')
    # ---------------------------------------------------------------- trial records
    w('## Trial records (2.9)\n')
    w('out/trials.jsonl lines of this batch (append-only). Registered run: 7 arms in family `deterministic` (D2.1-HIFO, D2.1-TAXMIN, D2.2, D2.3, D2.4-HS30, '
      'D2.5-L10, D2.5-L20), each registered before the run and updated to `ran` (and `passed` or `failed` where the entry has a decision rule; sr is empty: '
      'no entry of D2 has a t statistic); one counted variant (D2.4-HS30-pwblock); infrastructure keys for the development neutral checks, the benchmark runs '
      'and the post-run diagnostic (D-D2-11). The 9 keys of the aborted first attempt are `archived` (D-D2-10). Fix round 1 added one counted variant '
      '(`D2-minorder`, the 2.6 minimum-order rule, `ran`, decides nothing) and the `ran` lines of the development and benchmark infrastructure keys (D-D2-16).\n')
    w('| kind | family | name | status | sr | n | key (first 16) | note |\n|---|---|---|---|---|---|---|---|')
    for r in mine:
        w(f"| {r.get('kind')} | {r.get('family')} | {str(r.get('name'))[:95]} | {r.get('status')} | {'' if r.get('sr') is None else round(r['sr'], 3)} | {'' if r.get('n') is None else r['n']} | {str(r.get('key', ''))[:16]} | {r.get('note') or ''} |")
    w('')
    txt = '\n'.join(o)
    extra = os.path.join(OUTD, 'RESULTS_D2_text.md')
    body = open(extra).read() if os.path.exists(extra) else ''
    open(os.path.join(OUTD, 'RESULTS_D2.md'), 'w').write(txt.replace('%%BODY%%', body))
    print('written', len(txt) + len(body), 'chars')

if __name__ == '__main__':
    main()
