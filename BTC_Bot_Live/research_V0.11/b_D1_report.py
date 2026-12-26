"""research_V0.11 batch D1: writes out/D1/RESULTS_D1.md from out/D1/D1.json, the per-window CSVs and out/trials.jsonl (formatting only;
every verdict is computed in b_D1.py)."""
import os, sys, json, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib

OUTD = os.path.join(lib.OUT, 'D1')

def f(x, d=3):
    if x is None: return 'n/a'
    if isinstance(x, bool): return 'yes' if x else 'no'
    if isinstance(x, (int, np.integer)): return f'{int(x):,}'
    return f'{x:.{d}f}'
def pct(x, d=1): return 'n/a' if x is None else f'{100 * x:.{d}f}%'
def pp(p):
    if p is None: return 'n/a'
    return '<0.0002' if p < 2e-4 else f'{p:.4f}'
def usd(x): return 'n/a' if x is None else f'{x:,.0f}'
def table(rows, head):
    out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
    out += ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]
    return '\n'.join(out)

CELL_TXT = {'b': '(b) DCA over 4 weeks', 'c20': '(c) dip 20% below the 52-week high', 'c40': '(c) dip 40% below the 52-week high',
            'd': '(d) value averaging (g = 25%/yr)', 'e': '(e) sigma-tranching', 'd-g0': '(d) value averaging, g = 0 (sensitivity)'}
for x in (5, 10, 15):
    for D in (10, 20): CELL_TXT[f"c'{x}-{D}"] = f"(c') {x}% below the 30-day high or day {D}"

def delay_days(rb, ra):
    """derived after the run from the two pre-defined PV ratios: the shift of the gain-weighted realization time, in days, at 5% a year"""
    import math
    return math.log(rb / ra) / math.log(1.05) * 365.25

def timing_section(w, FX, prim):
    """fix round 1, D-D1-10: when the gains are realized (descriptive, decides nothing)"""
    w('**Realization timing (fix round 1, D-D1-10; descriptive, decides nothing).** The same FIFO lot pool, costs and ledger as above, per sell. PV = present value at '
      '2014-01-01 with each sell discounted at 5% a year (the generic rate PREREG fixes for deferred tax in D2.5); PV ratio = PV / undiscounted total (lower = later '
      'realization); equivalent delay = ln(PV ratio band / PV ratio absorb) / ln(1.05) x 365.25 days (derived after the run from the two pre-defined ratios: the shift of '
      'the gain-weighted realization time). Taxable base = generic annual netting with loss carry-forward (no carry-back), each year discounted from 31 December; a flat '
      'rate multiplies it, so no rate is chosen. Final liquidation = the sells after the run\'s last buy (fixed before the rerun).\n')
    rows = []
    for k in list(prim) + ['1000+50|price']:
        v = FX['sizes'][k]; tb, ta = v['band']['timing'], v['absorb']['timing']; c = v['timing_cmp']
        rows.append([k.replace('|', ' / ') + ('' if k in prim else ' (variant)'), f"{usd(tb['total'])} -> {usd(ta['total'])}", pct(c['total_change'], 2),
                     f"{usd(tb['pv5'])} -> {usd(ta['pv5'])}", pct(c['pv5_change'], 2), f"{tb['pv5_ratio']:.5f} -> {ta['pv5_ratio']:.5f}",
                     f"{delay_days(tb['pv5_ratio'], ta['pv5_ratio']):.1f}", f"{usd(tb['pv5_taxable_base'])} -> {usd(ta['pv5_taxable_base'])}", pct(c['pv5_taxable_change'], 2),
                     f"{tb['last_buy'][:16]} / {ta['last_buy'][:16]}", f"{tb['n_sells_after_last_buy']} / {ta['n_sells_after_last_buy']}",
                     f"{usd(tb['realized_final'])} -> {usd(ta['realized_final'])}", f"{pct(tb['share_before_final'])} -> {pct(ta['share_before_final'])}"])
    w(table(rows, ['size / minimum', 'realized total (USD)', 'change', 'PV5 realized (USD)', 'change', 'PV ratio', 'equivalent delay (days)', 'PV5 taxable base (USD)', 'change',
                   'last buy (band / absorb, UTC)', 'sells after it', 'realized in them (USD)', 'share realized before them']))
    k = prim[0]; v = FX['sizes'][k]; tb, ta = v['band']['timing'], v['absorb']['timing']
    w(f"\nRealized gains by calendar year and the position at each year end, {k.replace('|', ' / ')} (primary size; the other sizes are in out/D1/D1_fix1.json):\n")
    rows = []
    for y, xb, xa in zip(tb['by_year'], tb['year_end'], ta['year_end']):
        gb, ga = tb['by_year'][y], ta['by_year'][y]
        rows.append([y, usd(gb), usd(ga), f"{ga - gb:+,.0f}", usd(xb['cum_realized']), usd(xa['cum_realized']), xb['date'],
                     usd(xb['unrealized']), usd(xa['unrealized']), usd(tb['taxable_base'][y]), usd(ta['taxable_base'][y])])
    w(table(rows, ['year', 'realized band', 'realized absorb', 'difference', 'cumulative band', 'cumulative absorb', 'at', 'unrealized band', 'unrealized absorb',
                   'taxable base band', 'taxable base absorb']))
    mx = max(max(v['band']['timing']['max_pool_vs_engine_btc_diff'], v['absorb']['timing']['max_pool_vs_engine_btc_diff']) for v in FX['sizes'].values())
    dl = [delay_days(FX['sizes'][k]['band']['timing']['pv5_ratio'], FX['sizes'][k]['absorb']['timing']['pv5_ratio']) for k in prim]
    w(f"\nCheck: the lot pool's BTC equals the engine's BTC (incl. an open range-bid lot) at every year end (max abs difference {mx:.1e} BTC).\n")
    w(f"Reading: drift absorption leaves the timing of realized gains almost unchanged. Year by year the realized gains move by small amounts in both directions "
      f"(slightly more in most years, in line with the higher wealth), the PV ratio falls by about 0.0003 at every size, i.e. the gain-weighted realization is later by "
      f"{min(dl):.1f}-{max(dl):.1f} days, and the PV of the taxable base changes by about as much as terminal wealth. So the rule cuts core sell events by about 30% but in this "
      "sample defers realized gains only negligibly. The split at the last buy does not isolate the exit to cash: the last buy is on 2025-12-04 and only one sell follows (a "
      "realized loss); most of the exit came through earlier sells interleaved with buys, so the gains realized before it exceed the total (about 103%). For D2.3, which "
      "reuses D1.3, the after-tax comparison should use these timing measures (or D2's own tax kernel), not the change of the total realized gain.\n")

def main():
    R = json.load(open(os.path.join(OUTD, 'D1.json')))
    W11 = pd.read_csv(os.path.join(OUTD, 'D1_1_windows.csv')); W12 = pd.read_csv(os.path.join(OUTD, 'D1_2_windows.csv')); W14 = pd.read_csv(os.path.join(OUTD, 'D1_4_windows.csv'))
    A11, A12, A13, A14 = R['D11'], R['D12'], R['D13'], R['D14']; C = A11['cells']
    FX = json.load(open(os.path.join(OUTD, 'D1_fix1.json'))); FX2 = json.load(open(os.path.join(OUTD, 'D1_fix2.json')))
    cells = ['b', 'c20', 'c40'] + [f"c'{x}-{D}" for x in (5, 10, 15) for D in (10, 20)] + ['d', 'e']
    L = []; w = L.append
    w('# RESULTS_D1: batch D1, deposit policy (research_V0.11)\n')
    w(f"PREREG.md SHA-256 {R['prereg_sha256']} (checked before and after the run and both fix rounds: {'unchanged' if R['prereg_after'] == R['prereg_sha256'] == FX['prereg_after'] == FX['prereg_sha256'] == FX2['prereg_after'] == FX2['prereg_sha256'] else 'CHANGED'}). "
      f"Code: b_D1.py (run), b_D1_fix1.py (fix round 1, D1.3 rerun), b_D1_fix2.py (fix round 2: D1.2 ratio-path rerun, complete cross-family Holm, trial-filter count; "
      f"see Verification log), b_D1_report.py (this file). lib*.py not edited. "
      f"Runtime {R['elapsed_s'] / 60:.1f} min (fix round 1: {FX['elapsed_s']:.0f} s; fix round 2: {FX2['elapsed_s']:.0f} s), one process.\n")
    w('Section 15 of PREREG (D1.1-D1.4), deterministic entries (family `deterministic`, 2.9), on the full frozen engine with the BID track through the '
      'engine\'s deposit hook (section 14): V7ns = short 0, no interest, range bid on, cex0 (0% fees + 2 bp), price-dependent minimum at 85 and 250 USD, '
      'fixed 10 USD at 1,000 USD (2.6). Every arm and benchmark run is cut at its window end (by 2025-12-08). No S3 value was read or printed: the three neutral '
      'equivalence checks, the engine set-up and the input series span the full store, but every comparison is cut at the window end (D-D1-12), so no vault_open is '
      'owed (2.9). Consequences are owner proposals only (2.12); nothing live changes.\n')
    # ---------------------------------------------------------------- verdict
    w('## Verdict\n')
    rows = []
    for c in cells:
        x = C[c]; d = x['decision']; ok = d['met'] and (c not in A11.get('cex25', {}) or A11['cex25'][c]['decision']['met'])
        rows.append([f'D1.1-{c}', CELL_TXT[c], 'passed (replaces (a))' if ok else 'failed (a) stays',
                     f"wins {pct(x['win_h1'])} / {pct(x['win_h2'])}; p10 ratio {f(x['p10_ratio'], 4)}; median ratio {f(x['median_ratio'], 4)}; Holm p {pp(x['holm_p'])}"])
    f12 = A12['fixed10']; cnd = f12['conditional']
    rows.append(['D1.2-lump', '1,000 USD lump vs 12-month DCA: keep lump?', 'passed (keep lump)' if f12['keep_lump']['met'] else 'failed (keep-lump rule not met)',
                 f"lump wins {pct(f12['win_h1'])} / {pct(f12['win_h2'])}; p10 lump/DCA {f(f12['p10_ratio'], 3)}; median {f(f12['median_ratio'], 3)}"])
    rows.append(['D1.2-cond', 'conditional DCA (start 20-70% below the ATH)', 'passed (replaces lump)' if cnd['met'] else 'failed (lump stays)',
                 f"in-bucket C > lump {pct(cnd['win_vs_lump_h1'])} / {pct(cnd['win_vs_lump_h2'])} (n {cnd['n_bucket_h1']} / {cnd['n_bucket_h2']}); p10 C/lump {f(cnd['p10_c_over_lump_bucket'], 3)}"])
    s13 = A13['sizes']; prim = A13['primary']
    rows.append(['D1.3-absorb', 'deposit-funded drift absorption', 'passed (enters the shadow configuration)' if A13['met_all_sizes'] else 'failed (band rule stays)',
                 '; '.join(f"{k.split('|')[0]}: core sells {pct(s13[k]['sells_change'])}, TW {pct(s13[k]['tw_change'], 2)}, TE {s13[k]['te_change_pts']:+.2f} pts" for k in prim)])
    p14 = A14['price']
    rows.append(['D1.4-glide', 'deposit-aware glide dial vs fixed 0.75', 'passed (reported to the owner as an option)' if p14['met_all_levels'] else 'failed',
                 '; '.join(f"{a} USD/mo: median {usd(p14[a]['stats']['glide']['median_tw'])} vs {usd(p14[a]['stats']['dial0.75']['median_tw'])}, p10 {usd(p14[a]['stats']['glide']['p10_tw'])} vs {usd(p14[a]['stats']['dial0.75']['p10_tw'])}" for a in ('10', '25', '50'))])
    w(table(rows, ['arm', 'what', 'verdict (PREREG rule)', 'key numbers']))
    w('')
    npass = sum(1 for c in cells if C[c]['decision']['met'])
    w(f"- **D1.1:** {npass} of 11 policy cells meet the within-entry rule; " + ('every cell fails, so the live deposit rule stays "invest at once at the target" (policy (a)).' if npass == 0 else 'see the cross-family Holm below before any proposal.'))
    w(f"- **D1.2:** keep-lump rule {'met' if f12['keep_lump']['met'] else 'NOT met'} (wins >= 65% in both halves: {f(f12['keep_lump']['wins_both_halves_ge_65'])}; p10 >= 0.80: {f(f12['keep_lump']['p10_ge_080'])}); "
      f"conditional arm {'replaces lump' if cnd['met'] else 'does not replace lump'}.")
    w(f"- **D1.3:** {'met at all three sizes' if A13['met_all_sizes'] else 'not met at all three sizes, so failed'} (the source note's test, D-D1-13; per size below). "
      "The fix-round rerun reproduces every registered D1.3 number exactly; the 1,000 + 50 USD price-dependent-minimum variant gives the same path as the fixed lot (decides nothing).")
    w(f"- **D1.4:** glide vs fixed 0.75 {'met at all three deposit levels' if p14['met_all_levels'] else 'not met at all three deposit levels'} (per level below).")
    w('- Every consequence is an owner proposal at most (2.12). D1.1 and D1.2 are in-sample screens on overlapping 4-year and 2-year windows (L1 in 2.4).\n')
    # ---------------------------------------------------------------- checks
    ck = R['checks']
    w('## Engine checks (implementation, before any arm)\n')
    w('The D1 engine (a source transformation of lib_engine\'s hooked engine with three switches: value-averaging reserve, glide dial, drift absorption; '
      'and the run cut at the window end) was checked inside the registered run before any arm ran:\n')
    w(table([['switches off vs lib_engine.run, 85 + 25 USD, 2014-01-01..2025-12-08', f(ck['neutral_full']['max_abs_diff'], 1), f(ck['neutral_full']['ledger_rows_equal'])],
             ['switches off vs lib_engine.run, 85 + 25 USD, 2018-03-01..2022-02-28', f(ck['neutral_window']['max_abs_diff'], 1), f(ck['neutral_window']['ledger_rows_equal'])],
             ['switches off vs lib_engine.run, 1,000 USD, no deposits, 2016-05-01..2018-04-30', f(ck['neutral_1000_nodep']['max_abs_diff'], 1), f(ck['neutral_1000_nodep']['ledger_rows_equal'])],
             ['value averaging with an infinite target = invest at once', f(ck['va_inf_target_eq_now'], 1), ''],
             ['glide with H = 0 = the fixed 0.75 dial hook', f(ck['glide_H0_eq_fixed075'], 1), ''],
             ['glide with H = infinity = V7ns', f(ck['glide_Hinf_eq_v7ns'], 1), ''],
             ['drift rule off = V7ns', f(ck['drift_off_eq_v7ns'], 1), '']], ['check', 'max abs difference of the daily value (USD)', 'ledger rows equal']))
    w(f"\nAll checks: {'pass' if ck['ok'] else 'FAIL'}. Sigma-hat switch date (2.5): {R['sigma_switch']}.\n")
    # ---------------------------------------------------------------- D1.1
    w('## D1.1 deposits_custody_tax-H1: deposit-deployment horse race\n')
    w('Merged: tricks_lore-H5, out_of_box-H2, out_of_box-H3, volatility_regimes-H10. 95 four-year windows (starts 2014-01 .. 2021-11; the last ends 2025-10-31), '
      '85 USD account at the start (invested by V7ns in every policy) and 47 deposits of 25 USD at the following month starts; cash not yet released waits outside '
      'the engine at 0% and counts at face value. Benchmark (a): each deposit invested at once at the V7ns target (the engine\'s band and minimum decide the order). '
      'Ratio = TW(policy) / TW(a) per window; halves = starts 2014-01..2017-12 (48) and 2018-01..2021-11 (47); p = one-sided stationary bootstrap over start '
      f'months of the mean log ratio (Politis-White block, floor 10; 5,000 draws; seed {R["seeds"]["D1.1"]}); Holm over the 11 cells.\n')
    rows = []
    for c in cells:
        x = C[c]; d = x['decision']; b = x['boot']
        rows.append([c, pct(x['win_h1']), pct(x['win_h2']), pct(x['win_all']), f(x['p10_ratio'], 4), f(x['median_ratio'], 4), f(x['min_ratio'], 3), f(x['max_ratio'], 3),
                     f(x['mean_log_ratio'], 4), f(b['t'], 2), f(b['block'], 1), pp(b['p']), pp(x['holm_p']), ''.join('Y' if d[k] else 'n' for k in ('wins_both_halves_ge_60', 'p10_ge_098', 'holm_p_lt_005')), f(d['met'])])
    w(table(rows, ['cell', 'wins H1', 'wins H2', 'wins all', 'p10 ratio', 'median', 'min', 'max', 'mean log', 'boot t', 'block', 'p', 'Holm p', 'conds (wins/p10/Holm)', 'met']))
    w('\nConditions: wins >= 60% in both halves; p10 ratio >= 0.98; Holm p < 0.05. All three are needed.\n')
    w('**Descriptive metrics** (medians across the 95 windows; price-dependent minimum):\n')
    D_ = A11['desc']; rows = []
    for c in ['a'] + cells + ['d-g0']:
        x = D_[c]; extra = C.get(c, {})
        rows.append([c, usd(x['median_tw']), pct(x['median_twr']), pct(x['median_mdd']), pct(x['worst_mdd']), f(x['median_btc'], 5), usd(x['median_outside_end']), f(x['core_orders_per_year'], 1),
                     f(extra.get('median_btc_ratio'), 3) if c != 'a' else '1', f(extra.get('median_twr_diff_pts'), 2) if c != 'a' else '0', f(extra.get('median_mdd_diff_pts'), 2) if c != 'a' else '0'])
    w(table(rows, ['policy', 'median TW (USD)', 'median TWR', 'median unit-NAV MaxDD', 'worst MaxDD', 'median BTC held', 'median cash outside at end', 'core orders / yr',
                   'median BTC ratio vs (a)', 'median TWR diff (pts)', 'median MaxDD diff (pts)']))
    w('\n**Fixed 10 USD minimum (2.6 variant; decides nothing):**\n')
    w(table([[c, pct(C[c]['fixed10']['win_h1']), pct(C[c]['fixed10']['win_h2']), f(C[c]['fixed10']['p10_ratio'], 4), f(C[c]['fixed10']['median_ratio'], 4)] for c in cells + ['d-g0']],
            ['cell', 'wins H1', 'wins H2', 'p10 ratio', 'median ratio']))
    g0 = C['d-g0']
    w(f"\n**Value averaging sensitivity (g = 0, the target rising by the deposit only; registered as a counted variant, decides nothing):** wins {pct(g0['win_h1'])} / {pct(g0['win_h2'])}, "
      f"p10 ratio {f(g0['p10_ratio'], 4)}, median ratio {f(g0['median_ratio'], 4)}, mean log ratio {f(g0['mean_log_ratio'], 4)}.\n")
    xf = A11['cross_family']; x2 = FX2['cross_family']
    w(f"**Cross-family Holm on proposals (2.8 (i)), complete (fix round 2, D-D1-18).** Proposal list after L.11: B7.5-1h, B7.5-4h, D1.1's 11 cells, D11.4's 5 arms (18). "
      f"At the registered run D11.4 had not run, so the run gave bounds: Holm over the {xf['arms_known']} arms with a known p (lower) and Bonferroni over 18 (upper). D11 has "
      f"since run; fix round 2 reads the complete list from out/D11/D11.json (SHA-256 {x2['d11_json_sha256'][:16]}...), checks that its D1.1 and B7.5 p-values equal this "
      f"batch's (max abs difference {x2['max_abs_diff_d1_p']:g} and {x2['max_abs_diff_b75_p']:g}) and recomputes the Holm step-down over the 18 (max abs difference from "
      f"D11's {x2['max_abs_diff_holm_vs_d11']:g}). Met at 5%: {', '.join(x2['met']) if x2['met'] else 'none'}. B7.5 own p (largest F-DIST Holm p over S1, S2): "
      + ', '.join(f"{a} {pp(v['p'])}" for a, v in A11['b75_p_source'].items()) + '; D11.4 own p: '
      + ', '.join(f"{a} {pp(v)}" for a, v in x2['own_p'].items() if a.startswith('D11.4')) + '.\n')
    w(table([[f'D1.1-{c}', pp(x2['d1_cells'][f'D1.1-{c}']['own_p']), pp(x2['d1_cells'][f'D1.1-{c}']['holm18']), pp(C[c]['cross_family']['holm_lower']),
              pp(C[c]['cross_family']['bonferroni_upper']), 'met' if x2['d1_cells'][f'D1.1-{c}']['met'] else 'not met'] for c in cells],
            ['cell', 'own p (within-entry Holm)', 'Holm over the 18 (complete)', 'registered lower bound', 'registered upper bound', 'cross-family status']))
    if A11.get('cex25'):
        w('\n**Turnover rule (2.6): passing cells with more core orders than (a), rerun at cex25:**\n')
        w(table([[c, pct(v['stats']['win_h1']), pct(v['stats']['win_h2']), f(v['stats']['p10_ratio'], 4), pp(v['stats']['boot']['p']), f(v['decision']['met'])] for c, v in A11['cex25'].items()],
                ['cell', 'wins H1', 'wins H2', 'p10 ratio', 'p', 'met at cex25']))
    else:
        w('\nTurnover rule (2.6): no cell passed within the entry, so no cex25 rerun was needed.\n')
    b = C['b']
    w(f"**Comparison with the earlier result.** gap_verify Q6 found (a) ahead of DCA4 in 95.4% of 108 windows (2014-01..2022-12 starts; median DCA4/immediate 0.983). Here (b) beats (a) in "
      f"{pct(b['win_all'])} of 95 windows (so (a) is ahead in {pct(1 - b['win_all'])}), median ratio {f(b['median_ratio'], 4)}, p10 {f(b['p10_ratio'], 4)} (different start range, the "
      "price-dependent minimum, and the windows end by 2025-10-31).\n")
    # ---------------------------------------------------------------- D1.2
    w('## D1.2 deposits_custody_tax-H2: a large one-off deposit\n')
    w('1,000 USD into the V7ns target at once (lump) vs 12 parts of 83.33 USD at S and the next 11 month starts (DCA12; the rest waits as cash at 0%); 96 starts 2014-01 .. 2021-12; '
      'terminal day S + 24 months - 1 day (12 months after the DCA period). Halves 2014-01..2017-12 and 2018-01..2021-12 (48 each). Primary: fixed 10 USD minimum (2.6 default at '
      f'1,000 USD); price-dependent minimum beside. Bootstrap: stationary over start months, Politis-White block floor 10, 5,000 draws, seed {R["seeds"]["D1.2"]}.\n')
    rows = []
    for mr in ('fixed10', 'price'):
        x = A12[mr]
        rows.append([mr, pct(x['win_h1']), pct(x['win_h2']), pct(x['win_all']), f(x['p10_ratio'], 3), f(x['median_ratio'], 3), f(x['min_ratio'], 3), f(x['max_ratio'], 3),
                     pct(x['median_mdd_lump']), pct(x['median_mdd_dca']), f(x['keep_lump']['met'])])
    w(table(rows, ['minimum', 'lump wins H1', 'H2', 'all', 'p10 lump/DCA', 'median', 'min', 'max', 'median MaxDD lump', 'median MaxDD DCA12', 'keep-lump rule met']))
    bt = A12['fixed10'].get('boot', {})
    if bt:
        w(f"\nBootstrap 90% CIs (fixed minimum): win share all {f(bt['win']['est'], 3)} [{f(bt['win']['ci90'][0], 3)}, {f(bt['win']['ci90'][1], 3)}] (block {f(bt['win']['block'], 1)}); "
          f"H1 [{f(bt['win_h1']['ci90'][0], 3)}, {f(bt['win_h1']['ci90'][1], 3)}]; H2 [{f(bt['win_h2']['ci90'][0], 3)}, {f(bt['win_h2']['ci90'][1], 3)}]; "
          f"p10 ratio {f(bt['p10']['est'], 3)} [{f(bt['p10']['ci90'][0], 3)}, {f(bt['p10']['ci90'][1], 3)}] (block {f(bt['p10']['block'], 1)}). The rule reads the point values.\n")
    w('By the start\'s drawdown from the all-time high (descriptive; fixed minimum):\n')
    w(table([[k, v['n'], pct(v['lump_wins'])] for k, v in A12['fixed10']['by_bucket'].items()], ['start drawdown', 'n', 'lump wins']))
    w(f"\n**Conditional arm** (DCA12 when the start is 20-70% below the ATH at S - 1, lump otherwise): in-bucket starts {cnd['n_bucket_h1']} (H1) and {cnd['n_bucket_h2']} (H2); "
      f"C beats lump in {pct(cnd['win_vs_lump_h1'])} / {pct(cnd['win_vs_lump_h2'])} of them (bar 65% in each half); p10 of C/lump in the bucket {f(cnd['p10_c_over_lump_bucket'], 3)} "
      f"(bar 0.80); median {f(cnd['median_c_over_lump_bucket'], 3)}. Rule {'met' if cnd['met'] else 'not met'}. Reference reading against DCA12 (degenerate, decides nothing): wins "
      f"{pct(cnd['vs_dca12_reference']['win_h1'])} / {pct(cnd['vs_dca12_reference']['win_h2'])}, p10 {f(cnd['vs_dca12_reference']['p10'], 3)}.")
    if cnd.get('boot'): w(f" Bootstrap 90% CI of C's in-bucket win share vs lump [{f(cnd['boot']['win']['ci90'][0], 3)}, {f(cnd['boot']['win']['ci90'][1], 3)}], of the p10 [{f(cnd['boot']['p10']['ci90'][0], 3)}, {f(cnd['boot']['p10']['ci90'][1], 3)}].")
    pc = A12['price']['conditional']
    w(f"\nPrice-dependent minimum: conditional arm wins {pct(pc['win_vs_lump_h1'])} / {pct(pc['win_vs_lump_h2'])}, p10 {f(pc['p10_c_over_lump_bucket'], 3)}, rule {'met' if pc['met'] else 'not met'}.\n")
    w('Earlier result (gap_verify Q6, 108 starts 2014-01..2022-12, 12-month horizon): lump wins 72.2%, median 1.192, p10 0.830.\n')
    d2 = FX2['d12_paths']; g = d2['fixed10']; rp = g['reproduction']
    w(f"**Post-DCA horizon (fix round 2, D-D1-19; counted rerun D1.2-lump-fix2, descriptive, decides nothing).** The rerun reproduces the registered terminal values (max abs "
      f"difference {max(rp['tw_lump_max_abs_diff'], rp['tw_dca_max_abs_diff']):.1e} USD) and every registered D1.2 statistic and decision (max abs difference {max(rp['stats_max_abs_diff'], rp['cond_max_abs_diff']):g}; "
      f"decisions equal: {f(rp['decisions_equal'])}). Once the DCA period ends, both accounts follow the same V7ns target fraction and the engine scales with the account, "
      f"so the lump/DCA12 ratio barely moves: from S + 12 months - 1 day to the terminal day its largest relative change is below 1e-9 in "
      f"{g['n'] - g['maxdev_from_dca_end']['n_above_1e9']} of {g['n']} starts and at most {pct(g['maxdev_from_dca_end']['max'], 2)} in the other "
      f"{g['maxdev_from_dca_end']['n_above_1e9']} (after the DCA period the two ledgers have the same order times, tracks and sides in {g['orders_after']['n_same']} of "
      f"{g['orders_after']['n_starts']} starts; in the deviating starts an order is in only one ledger or an order's size departs from the account ratio; the cause was not "
      "analysed). No win flips. The keep-lump statistics are the same at every horizon "
      "(the 12-month post-DCA horizon does not affect the D1.2 result; price-dependent minimum identical):\n")
    rows = []
    for h, lab in (('12', 'S + 12 months - 1 day (end of the DCA period)'), ('18', 'S + 18 months - 1 day'), ('24', 'S + 24 months - 1 day (registered)')):
        k = g['horizons'][h]
        rows.append([lab, f"{pct(k['win_h1'])} ({k['n_win_h1']}/48)", f"{pct(k['win_h2'])} ({k['n_win_h2']}/48)", f(k['p10_ratio'], 4), f(k['median_ratio'], 4), f(k['met'])])
    w(table(rows, ['terminal day', 'lump wins H1', 'lump wins H2', 'p10 lump/DCA', 'median', 'keep-lump rule met']))
    dev = [r for r in FX2['d12_rows'] if r['min_rule'] == 'fixed10' and r['maxdev_from_dca_end'] > 1e-9]
    w('\nStarts whose post-DCA ratio moves by more than 1e-9 (fixed minimum):\n')
    w(table([[r['start'], f(r['r_12'], 4), f(r['r_18'], 4), f(r['r_T'], 4), f"{r['maxdev_from_dca_end']:.1e}", f"{r['orders_after']['lump']} / {r['orders_after']['dca']}",
              f(r['orders_after']['same_times_tracks_sides'])] for r in dev],
            ['start', 'ratio at 12 m', 'at 18 m', 'at 24 m', 'max rel. change', 'orders after DCA (lump / DCA12)', 'same order times and sides']))
    w('')
    # ---------------------------------------------------------------- D1.3
    w('## D1.3 deposits_custody_tax-H3: deposit-funded drift absorption\n')
    w('Merged: out_of_box-H1. One run per size, 2014-01-01..2025-12-08, deposits at every month start from 2014-02-01 invested at once. Rule: at a core decision a sell is skipped '
      'when the target is not below the previous decision\'s target and the overweight is under 2 x the band (4% of the account); a target cut, or an overweight of 4% or more, sells as '
      'today. Pass at all three sizes (the source note\'s proposed test, deposits_custody_tax.md H3 row: "... at all three sizes"; D-D1-13): core sells -30% or more, '
      'TW >= -0.5%, mean |exposure - target| <= +2 points. The last row is the 1,000 + 50 USD price-dependent-minimum variant run in fix round 1 (2.6 hook result; decides nothing).\n')
    rows = []
    s13 = dict(s13); s13['1000+50|price'] = FX['sizes']['1000+50|price']
    for k, v in s13.items():
        bnd, ab, d = v['band'], v['absorb'], v['decision']
        rows.append([k.replace('|', ' / '), f"{bnd['core_sells']} -> {ab['core_sells']}", pct(v['sells_change']), f"{bnd['all_sells']} -> {ab['all_sells']}", ab['absorbed'],
                     f"{usd(bnd['realized_fifo'])} -> {usd(ab['realized_fifo'])}", pct(v['realized_change']), f"{bnd['mean_abs_te_pts']:.2f} -> {ab['mean_abs_te_pts']:.2f}",
                     f"{usd(bnd['tw'])} -> {usd(ab['tw'])}", pct(v['tw_change'], 2), ''.join('Y' if d[x] else 'n' for x in ('sells_cut_ge_30', 'tw_ge_m05', 'te_le_p2')), f(d['met']),
                     'primary' if k in prim else ('variant (fix round 1)' if k == '1000+50|price' else 'variant')])
    w(table(rows, ['size / minimum', 'core sells', 'change', 'all sells', 'sells absorbed', 'FIFO realized (USD)', 'change', 'mean |exp - target| (pts)', 'TW (USD)', 'change',
                   'conds (sells/TW/TE)', 'met', 'role']))
    w('')
    sp = FX['same_path_1000_fixed_vs_price']
    w(f"At 1,000 + 50 USD the price-dependent minimum gives the same daily value as the fixed lot (max abs difference: band rule {f(sp['band'], 1)} USD, drift absorption "
      f"{f(sp['absorb'], 1)} USD), as D-D1-7 states for the 85 and 250 USD runs. **The FIFO realized column is not a timing measure:** every D1.3 run holds no BTC on "
      "2025-12-08, so the total FIFO realized gain equals terminal wealth minus deposits by construction (checked in the rerun: max abs difference "
      f"{max(max(v['timing_cmp']['realized_equals_tw_minus_deposits']) for v in FX['sizes'].values()):.1e} USD) and its change repeats the TW change.\n")
    timing_section(w, FX, prim)
    # ---------------------------------------------------------------- D1.4
    w('## D1.4 out_of_box-H5: deposit-aware glide path (dial capped at 1.0)\n')
    w('Merged: sizing_risk_drawdown-H7. The D1.1 windows (95) with deposits of 10, 25 and 50 USD a month from 85 USD, invested at once. Glide dial = min(1, 0.75 x (1 + H/W)), '
      'H = 36 x the monthly deposit, W = equity at the decision (binds only when W > 3H: 1,080, 2,700 and 5,400 USD). Rule: glide median TW > fixed 0.75\'s and glide p10 TW >= fixed '
      '0.75\'s (applied at each level; stated overall only at all three). Dollar drawdown share = max over days of (running peak of the account value - value) / deposits so far.\n')
    for mr in ('price', 'fixed10'):
        w(f"**{'Price-dependent minimum (primary)' if mr == 'price' else 'Fixed 10 USD minimum (variant)'}:**\n")
        rows = []
        for a in ('10', '25', '50'):
            st = A14[mr][a]['stats']
            for pol in ('dial0.5', 'dial0.75', 'dial1.0', 'glide'):
                x = st[pol]
                rows.append([a, pol, usd(x['median_tw']), usd(x['p10_tw']), pct(x['median_dd_share']), pct(x['worst_dd_share']), pct(x['median_mdd']),
                             f(x.get('median_ratio_vs_075'), 4) if pol == 'glide' else '', x.get('windows_dial_bound', '') if pol == 'glide' else '',
                             f(A14[mr][a]['decision']['met']) if pol == 'glide' else ''])
        w(table(rows, ['USD/mo', 'policy', 'median TW', 'p10 TW', 'median $DD share', 'worst $DD share', 'median unit-NAV MaxDD', 'glide/0.75 median ratio', 'windows where the dial bound', 'rule met']))
        w(f"\nAll three levels: {'met' if A14[mr]['met_all_levels'] else 'not met'}.\n")
    # post-hoc descriptive (computed after the run from the per-window file; decides nothing): the glide against dial 1.0 (V7ns, today's rule)
    w('**Glide against dial 1.0 (V7ns, today\'s rule): descriptive, computed after the run from out/D1/D1_4_windows.csv, decides nothing.** The rule above compares the glide only '
      'with fixed 0.75; the glide dial is never below 0.75 and equals 1.0 while W <= 3H, so beating fixed 0.75 in a sample where V7ns\'s exposure earned a large premium is close to '
      'mechanical. Paired per window (price-dependent minimum):\n')
    rows = []
    X = W14[W14.min_rule == 'price']
    for a in (10., 25., 50.):
        G = X[(X.monthly == a) & (X.policy == 'glide')].set_index('start'); V = X[(X.monthly == a) & (X.policy == 'dial1.0')].set_index('start')
        r = G.tw / V.tw; dds = (G.dollar_dd_share - V.dollar_dd_share) * 100
        rows.append([int(a), f(float(r.median()), 4), f(float(np.percentile(r, 10)), 4), f(float(r.min()), 4), f(float(r.max()), 4), pct(float((r > 1).mean())),
                     f(float(dds.median()), 1), f(float(((G.mdd - V.mdd) * 100).median()), 2)])
    w(table(rows, ['USD/mo', 'median TW glide / dial 1.0', 'p10', 'min', 'max', 'windows glide > dial 1.0', 'median change of the $DD share (pts)', 'median change of unit-NAV MaxDD (pts)']))
    w('')
    return '\n'.join(L), R

TAIL = '''
## Borderline results (stated; nothing re-chosen after the run)

- **D1.2 keep-lump rule fails by one window.** Lump beats DCA12 in 35 of 48 starts in the first half (72.9%) and 31 of 48 in the second (64.6%); 65% needs 32. Two of the
  second-half losses are within 0.3% (lump/DCA ratios 0.9981 and 0.9997). The 10th-percentile condition holds (0.822 >= 0.80). Under the rule as written, "keep lump" is
  **not confirmed**. Nothing in D1.2 shows DCA12 better: DCA12 wins only 27.1% / 35.4% of the windows, the median lump/DCA ratio is 1.227, and the conditional arm fails
  clearly (in-bucket wins against lump 45.8% / 40.0%, p10 0.562). PREREG gives no branch in which a failed keep-lump rule installs DCA, so per 2.12 nothing changes; the
  owner report states that the pre-registered confirmation of lump for a large deposit failed narrowly and that no alternative passed. The miss does not depend on
  the 12-month horizon after the DCA period: at S + 12 months - 1 day and at S + 18 months - 1 day the wins (35 / 31 of 48), the p10 and the median are the same as at the
  registered terminal day (fix round 2, D-D1-19).
- **D1.3 fails at 250 USD by one sell.** The rule's "at all three sizes" is the source note's own proposed test (deposits_custody_tax.md, H3 row: "Pass: sells -30% AND
  terminal wealth >= -0.5% AND mean tracking error <= +2 percentage points, at all three sizes"), which PREREG transcribes with the three sizes and b_D1.py fixed before the
  run; D1.3 is recorded as **failed** (2.12). Descriptive remark: the miss is narrow. Core sells fall 30.1% at 85 + 25 USD, 29.9% at 250 + 25 (157 -> 110; 109 would meet the
  bar; reproduced in the fix-round rerun) and 31.5% at 1,000 + 50 (fixed lot and price-dependent minimum alike); terminal wealth rises 0.7-1.1% and the tracking error by
  about 0.1 point at every size. The total FIFO realized gain cannot show deferral (it equals terminal wealth minus deposits in every run); the timing measures of fix round 1
  show that the rule defers realized gains only negligibly (gain-weighted realization about 3 days later; D1.3 section).
- **D1.4 passes almost by construction** against fixed 0.75 (the post-hoc paired table above compares it with dial 1.0, today's rule).

## Consequences (2.12)

- **D1.1:** every alternative deposit policy fails; the live rule stays "invest each deposit at once at the V7ns target" (deposits_custody_tax-R1). No proposal is needed;
  the owner report states the result. No D1.1 cell enters the cross-family Holm as a candidate (none met its own rule).
- **D1.2:** no change. Owner report: lump for a large one-off deposit is the incumbent; its pre-registered confirmation failed by one window in the second half; DCA12 and the
  conditional DCA were not better. In this engine the lump/DCA12 comparison is settled when the DCA period ends: the 12 months after it leave the ratio unchanged in 85 of
  96 starts (at most 0.28% in the others) and the result the same (D-D1-19).
- **D1.3:** the drift-absorption rule does **not** enter the shadow configuration (failed: the sells bar is missed at 250 + 25 USD).
  D2.3 reuses the rule: its after-tax comparison should rest on realization timing (D1.3 section) or D2's tax kernel, not on the change of the total realized gain.
- **D1.4:** the glide dial is **reported to the owner as an option** (decision rule met at all three deposit levels; no leverage; the dial goes below 1 only when the account
  exceeds three times the next 36 months of planned deposits). It is not a live change: real use needs the owner's explicit approval and then the 24-hour wait (2.12). The
  deposit plan (H) belongs in the bot's private state (deposits_custody_tax-R4).
- Evidence rung: L1 in-sample screen (2.4); nothing here is confirmed beyond that.

## Deviations and interpretations (2.14)

The interpretive choices were fixed in b_D1.py's docstring before the registered run (2.13); none was changed after it. The docstring uses its own labels, which differ from
the numbers below (D-D1-17): the choices of D-D1-1, -2, -4, -5 and -6 here are the docstring's D-D1-1 (ENGINE), D-D1-2 (D1.1), D-D1-3 (D1.2), D-D1-4 (D1.3) and D-D1-5
(D1.4); the minimum-order variants of D-D1-7 are named in its ENGINE and entry paragraphs; D-D1-8 is its unlabelled development paragraph; D-D1-9's choice (bounds while
D11.4 had not run) ends its D1.1 paragraph. Written after the run: D-D1-3 (including the remark that the capped bootstrap block makes the p anti-conservative) and the
observed values quoted in D-D1-4 (the 2 USD difference between the minimum rules), D-D1-7 (identical paths) and D-D1-9 (the bounds coincide). D-D1-10..15 were added in fix
round 1 (fixed in b_D1_fix1.py's docstring before its run), D-D1-16..19 in fix round 2 (fixed in b_D1_fix2.py's docstring before its run); where they correct wording of
D-D1-1, D-D1-5, D-D1-7 or D-D1-9, the corrected text is given below and b_D1.py (registered) is left as it is.

- **D-D1-1 Engine.** Value averaging (the contribution depends on the account value), the glide dial (it depends on the current equity) and drift absorption (a sell rule)
  need the engine's own state at a decision, which no lib hook provides. They run in a source transformation of lib_engine's hooked engine made in b_D1.py (lib*.py not
  edited), with three switches that are neutral by default; with every switch off it reproduces lib_engine.run exactly, and each switch has an exact equivalence check (Engine
  checks above). Every arm and benchmark run is cut at its window's last day (the engine loop stops after that day's last bar); the three neutral checks, the engine set-up
  and the input series span the full store, but every comparison is cut at the window end and no S3 value was read or printed (D-D1-12). Each engine call requires a registered
  key (lib.register().require). One capture of the engine's set-up per start date is reused across policies; capital, deposits and the minimum are substituted (checked by the
  same equivalence tests).
- **D-D1-2 D1.1.** The initial 85 USD is the existing account (invested by V7ns in every policy); only the 25 USD deposits follow the policy. Deposits at S + 1 .. S + 47 months,
  terminal day S + 48 months - 1 day. Releases at the start of a UTC day on the previous day's close; 52-week and 30-day highs and the all-time high from daily closes (2.2), not
  intraday highs. (c) releases every pending deposit at once when the condition holds; (c') has a deadline per deposit. (d) is the no-sell form with a reserve (cash at 0%), target
  growth g = 25%/yr, fixed a priori from the published planning basis (goal_feasibility central row, goal_feasibility-R1) so that the expected contribution is the deposit ("same
  expected contributions"); g = 0 is reported as a counted sensitivity. (e) uses lib.sigma_hat (EWMA before 2017-12-31, har5_cal_bc after) for the deposit day and its
  expanding 2/3 quantile. Halves by start date (48 / 47). The 10th percentile uses numpy's linear interpolation. The Holm-adjusted p is lib_stats.paired_boot on the log terminal
  wealth (stat mean), the guarded paired stationary bootstrap of 2.8, over start months in start order.
- **D-D1-3 Overlapping windows.** Consecutive 4-year windows share 47 of 48 months, but the Politis-White block is capped at min(3 sqrt(n), n/3), about 29 start months for 95
  starts, so the bootstrap p understates the dependence (anti-conservative for a challenger). No cell came close (every p >= 0.95), so this decides nothing here.
- **D-D1-4 D1.2.** The account is the deposit alone (1,000 USD). DCA12 tranches at S and the next 11 month starts; terminal day S + 24 months - 1 day. Minimum: fixed 10 USD
  (2.6 default at 1,000 USD), price-dependent beside (it changes no statistic: max difference 2 USD in one DCA window). "The conditional arm replaces lump only if it beats
  lump on both" is read as: on the windows where it differs from lump (the in-bucket starts), it meets both of lump's bars against lump itself (wins >= 65% in each half; p10
  of C/lump >= 0.80). The other reading (its statistics against DCA12) is degenerate (ties in the bucket) and is printed only. The all-time high is the running maximum of the
  engine close from 2011-08-18.
- **D-D1-5 D1.3.** "Target unchanged" is read as "not below the previous decision's target" (a target rise with an overweight under 2 x the band is also absorbed); "sell only
  on a target cut or an overweight above 2 x the band" is applied as written. Sell count = core sells (the rule acts on core sells; all sells printed). FIFO realized gains over
  one lot pool (core and BID), lot cost including the buy cost and proceeds net of the sell cost. Tracking error = the engine's end-of-day exposure (including an open range-bid
  lot) against the target in force. Pass at all three sizes: the source note's proposed test, which PREREG transcribes (D-D1-13).
- **D-D1-6 D1.4.** H = 36 x the monthly deposit (the continuing plan, rolling, undiscounted); W = the engine's equity at the decision; target x dial rounded to 0.01 only when
  the dial is below 1 (the fixed dials use B4's hook, target x dial rounded to 0.01). The rule is applied per deposit level and stated overall only at all three. Dollar drawdown
  share = max over days of (running peak of the account value - value) / deposits so far (including the 85 USD).
- **D-D1-7 Minimum-order variants (2.6).** The fixed 10 USD minimum (85 USD runs) and the price-dependent minimum (D1.2; D1.3 at 1,000 + 50 USD, added in fix round 1,
  D-D1-11) are reported beside; they decide nothing. For the 2014-start runs of D1.3 the two minima give identical paths at all three sizes (max abs difference of the daily
  value 0 at 1,000 + 50 USD; before 2021 the price-dependent minimum is 10 USD, and after 2021 the account is far above it; D-L18).
- **D-D1-8 Development on real data.** Before the registered run, a development infrastructure key (1d4de6424338caea, registered in out/trials.jsonl) ran the neutral and
  equivalence checks of the D1 engine on real data (switches off vs lib_engine.run, timing); only differences (all 0) and run times were printed; no arm or benchmark value
  was computed for output or inspected. Schedules, metrics and statistics were developed on synthetic paths with lib.temp_register().
- **D-D1-9 Cross-family Holm (2.8 (i)).** At the registered run D11.4 had not run, so each D1.1 cell's cross-family status was given by bounds (Holm over the 13 arms with a
  known p; Bonferroni over 18). Every D1.1 cell has p = 1 after Holm, so the bounds coincide. D11 has since run: the complete Holm over the 18 is in the D1.1 section
  (D-D1-18); the bounds are moot.
- **D-D1-10 D1.3 realization timing (fix round 1, verifier finding 1).** The registered "no tax deferral" rested on the total FIFO realized gain, which equals terminal
  wealth minus deposits in every D1.3 run (no BTC is held on 2025-12-08) and cannot measure deferral; that conclusion is withdrawn. D1.3 was rerun at the registered sizes as a
  counted variant (every registered number reproduced exactly: max abs difference 0, decisions equal) with timing measures from the same FIFO lot pool: realized gains by
  calendar year (by the engine day of the fill), the gains before and in the final liquidation (sells after the last buy), their PV at 2014-01-01 at 5% a year (D2.5's
  generic rate), the PV ratio, the generic taxable base with annual netting and loss carry-forward and its PV, and the cumulative realized and unrealized gain at each year
  end. Descriptive; the D1.3 verdict is unchanged.
- **D-D1-11 1,000 + 50 USD price-dependent minimum (fix round 1, verifier finding 4).** 2.6 asks for the hook result beside the fixed-lot default at 1,000 USD; the registered
  run omitted it for D1.3. It was run in fix round 1 as its own counted variant: same path as the fixed lot, rule conditions YYY, decides nothing.
- **D-D1-12 S3 wording (fix round 1, verifier finding 2).** The registered text said "no S3 day is computed". Correct: no S3 value was read or printed; the three neutral
  equivalence checks run lib_engine.run to the data end (2026-12-09), and the engine set-up captured per start and the input series (daily closes, rolling highs, sigma-hat with
  its HAR walk) span the full store, with every run and every comparison cut at its window end (by 2025-12-08). 2.9 owes a vault_open only for reading S3 outcomes, so none
  was counted. b_D1.py's docstring keeps the registered wording (its hash is part of the keys).
- **D-D1-13 D1.3 reading (fix round 1, verifier finding 3).** "At all three sizes" comes from the source note's proposed test (deposits_custody_tax.md, H3 row), transcribed by
  PREREG; D1.3 is recorded as failed without a review flag; the 250 USD near miss is a descriptive remark (Borderline results).
- **D-D1-14 Whole lots (fix round 1, verifier finding 5).** PREREG D1.1 (a) says "invest each deposit at once at the V7ns target in whole lots". Lot-step rounding is not
  modelled: the engine trades fractional BTC above the minimum order (the price-dependent or fixed minimum of 2.6). This applies symmetrically to the benchmark and every
  policy and entry of D1; nothing was rerun for it.
- **D-D1-15 Empty sr (fix round 1, verifier finding 6).** 2.9 asks for sr (a t or a Sharpe) on the status lines. The rules of D1.2-lump, D1.2-cond, D1.3-absorb and
  D1.4-glide read win shares, percentiles, counts and medians and have no t statistic, so their sr is empty; no t was computed after the fact. The fix-round variants carry
  no t either.
- **D-D1-16 Trial-record filter (fix round 2, verifier finding 1).** b_D1_report.py selected register rows whose name contains "batch D1", which also matches the rows
  of batches D10, D11, D12 and D14 registered later on 2026-12-17 (before fix round 2: {OLDROWS} rows matched, {STRICTROWS} of them D1's). The table committed at the first
  report was correct (written before those batches). The report now selects a row only by the D1 keys (b_D1.py, fix rounds 1 and 2) or the name pattern
  `batch D1(?!\\d)` (which adds the development key of D-D1-8). Formatting only; no number changes.
- **D-D1-17 Labels (fix round 2, verifier finding 2).** Wording only: the D-D1-n numbers of this file are mapped to the docstring's labels, and the remarks written after
  the run are named, in the paragraph that opens this section.
- **D-D1-18 Cross-family Holm complete (fix round 2, verifier finding 3).** Read from out/D11/D11.json (cross_family.primary, the 18 arms); its D1.1 and B7.5 p-values
  equal this batch's, the Holm step-down was recomputed independently and reproduces D11's; no p-value was recomputed from data. Every D1.1 cell: Holm p over the 18 =
  1.0, not met. Nothing changes.
- **D-D1-19 D1.2 post-DCA ratio path (fix round 2, verifier finding 4, informational).** A counted rerun of the D1.2 engine runs (D1.2-lump-fix2, family deterministic,
  `ran`, decides nothing) with the measures fixed in b_D1_fix2.py's docstring before the run: reproduction of every registered D1.2 number, the daily lump/DCA12 ratio's
  largest relative change from S + 12 months - 1 day (and from the last tranche's day) to the terminal day, the post-DCA ledgers, and the keep-lump statistics at S + 12 and
  S + 18 months - 1 day beside the registered S + 24. Results in the D1.2 section. The D1.2 verdicts are the registered ones.
- No S3 value was read or printed and no vault_open was counted (D-D1-12; fix round 2's D1.2 windows end by 2023-11-30); no download was made (well under the 3 GB budget);
  at most one worker process was used.

## Verification log

### Fix round 1

Findings of the adversarial verifier on the first D1 report (6, all rated minor) and what was done in fix round 1 (b_D1_fix1.py, one run, {FXRUN}):

1. **D1.3 "no tax deferral" rests on a metric that cannot measure deferral** (every D1.3 run is in cash on 2025-12-08, so total FIFO realized = TW - deposits). Outcome:
   accepted and fixed (D-D1-10). The conclusion is withdrawn. D1.3 was rerun at the registered sizes as a counted variant (D1.3-absorb-fix1); every registered number was
   reproduced exactly (max abs difference {REPDIFF}, decisions equal). Timing measures were added (realized gains by year, PV at 5% a year, PV ratio, generic taxable base with
   carry-forward and its PV, year-end cumulative realized and unrealized gains, the split at the last buy). Result: the rule defers realized gains only negligibly
   (gain-weighted realization about 3 days later at every size; the PV of realized gains and of the taxable base changes about as much as terminal wealth). The D1.3 verdict
   is unchanged (failed). A note for D2.3, which reuses D1.3, is added under Consequences.
2. **"No S3 day was computed" overstates what was done.** Outcome: accepted (D-D1-12). Reworded in the header, D-D1-1 and the closing deviation bullet: no S3 value was read
   or printed; the three neutral checks, the engine set-up and the input series span the full store, with every comparison cut at the window end. No vault_open is owed
   (2.9: only reading S3 outcomes counts one). b_D1.py's docstring keeps the registered wording (its hash is part of the trial keys).
3. **D1.3 framed as open to "owner or architect review".** Outcome: accepted (D-D1-13). The "at all three sizes" reading is now attributed to the source note's proposed
   test (deposits_custody_tax.md, H3 row), D1.3 is recorded as failed without a review flag, and the 250 USD near miss (157 -> 110 core sells, -29.94%) stays a descriptive
   remark.
4. **D1.3 omitted the 1,000 + 50 USD price-dependent-minimum variant (2.6).** Outcome: fixed (D-D1-11). Run as a counted variant (D1.3-absorb-1000p): the same daily path as
   the fixed lot (max abs difference {SAMEPATH} USD), rule conditions {COND1000P}; it decides nothing. D-D1-7 now states the identity at all three sizes.
5. **Whole-lot rounding of PREREG D1.1 (a) is not modelled and was not listed.** Outcome: accepted (D-D1-14): deviation line added; it applies symmetrically to the benchmark
   and every policy; nothing rerun.
6. **sr is empty on the D1.2-lump, D1.2-cond, D1.3-absorb and D1.4-glide status lines.** Outcome: accepted (D-D1-15): these deterministic rules have no t statistic; noted
   under Trial records; no t is computed after the fact and the register lines are left as written (append-only).

### Fix round 2

Findings of the adversarial verifier on the report after fix round 1 (4, all rated minor; the fourth informational) and what was done (b_D1_fix2.py, one run, {FX2RUN}):

1. **Latent bug in trial_records(): the substring "batch D1" also matches batches D10, D11, D12 and D14.** Outcome: accepted and fixed (D-D1-16). Before fix round 2
   registered anything, the old filter selected {OLDROWS} register rows and the strict filter {STRICTROWS} (lines {STRICTSPAN}, contiguous), the same rows as the table of the
   first report. The report now selects by the D1 keys or the pattern `batch D1(?!\\d)`; the rebuilt table below holds those {STRICTROWS} rows plus fix round 2's
   {FX2ROWS} rows ({STRICTAFTER} in all).
2. **Deviation numbering does not match b_D1.py's docstring labels; the D-D1-3 remark was written after the run.** Outcome: accepted, wording fixed (D-D1-17): the
   paragraph that opens "Deviations and interpretations" maps each D-D1-n to the docstring's label and names the remarks written after the run. No rerun.
3. **Cross-family Holm still reported as bounds although D11 has run.** Outcome: accepted and updated (D-D1-18): the complete Holm over the 18 arms is read from
   out/D11/D11.json, checked against this batch's p-values and recomputed independently (max abs difference {XFDIFF}); every D1.1 cell has Holm p 1.0, not met; the
   bounds are marked moot. Nothing changes.
4. **Informational: the D1.2 lump/DCA12 ratio stops changing once the DCA period ends.** Outcome: checked with a counted rerun (D1.2-lump-fix2, D-D1-19) and stated in the
   D1.2 section and under Consequences. The rerun reproduces every registered D1.2 number (terminal values to {D12REP} USD; statistics and decisions exactly). The claim
   holds for the decision statistics: at S + 12 and S + 18 months - 1 day the wins (35 / 31 of 48), p10 (0.8220) and median (1.2266) equal the registered ones. Per start it
   is exact to 1e-9 in {D12EXACT} of 96 starts; in {D12DEV} starts the ratio still moves, by at most {D12MAXDEV} (no win flips). The keep-lump miss does not depend on the
   reading of the horizon.

Final verdicts after both fix rounds (unchanged): D1.1 all 11 cells failed ((a) stays; cross-family Holm complete: not met); D1.2-lump failed (keep-lump rule not met by
one window); D1.2-cond failed; D1.3-absorb failed; D1.4-glide passed (reported to the owner as an option).

## Trial records (2.9)

out/trials.jsonl lines of this batch: 15 arms in family `deterministic` (11 D1.1 cells, D1.2-lump (the keep-lump rule), D1.2-cond, D1.3-absorb, D1.4-glide), each
registered before the run and updated to `ran` and then `passed` or `failed` (sr = the bootstrap t of the mean log ratio for D1.1 cells; empty for D1.2-lump, D1.2-cond,
D1.3-absorb and D1.4-glide, whose rules have no t, D-D1-15; n = windows, or sizes for D1.3); one counted variant (D1.1-d-g0, value averaging with g = 0, `ran`, decides
nothing); two infrastructure keys (the development checks, and the benchmark runs and inputs). Fix round 1 added two counted variants in family `deterministic`
(D1.3-absorb-fix1, the rerun of D1.3 at the registered sizes with the timing measures, n = 5 size/minimum runs; D1.3-absorb-1000p, the 1,000 + 50 USD price-dependent
minimum, n = 1), both `ran` and deciding nothing, and one infrastructure key (the band-rule benchmark reruns). Fix round 2 added one counted variant in family
`deterministic` (D1.2-lump-fix2, the rerun of D1.2's lump and DCA12 runs for the post-DCA ratio path, n = 96 starts, `ran`, deciding nothing). The B7.5 p-values used above
are read from out/B7/B7.json (family/fdist_holm); the complete cross-family list from out/D11/D11.json. Rows are selected by the D1 keys or the name pattern
`batch D1(?!\\d)` (D-D1-16).

{TRIALS}

## Files

- research_V0.11/b_D1.py (the batch; engine transformation, schedules, metrics, statistics, registration), research_V0.11/b_D1_fix1.py (fix round 1: D1.3 rerun, timing
  measures, the 1,000 + 50 USD price-minimum variant), research_V0.11/b_D1_fix2.py (fix round 2: D1.2 ratio-path rerun, complete cross-family Holm, trial-filter count),
  research_V0.11/b_D1_report.py (this report)
- out/D1/D1.json (every statistic and decision; key fix_round_1 = summary of fix round 1), out/D1/D1_fix1.json (fix round 1: every D1.3 number with the timing measures, the
  reproduction check, keys), out/D1/D1_fix2.json (fix round 2: the D1.2 ratio path per start and minimum, its reproduction check, the complete cross-family Holm, the
  trial-filter counts, keys; D1.json key fix_round_2 = its summary), out/D1/D1_1_windows.csv (per window x cell x minimum), out/D1/D1_2_windows.csv,
  out/D1/D1_4_windows.csv, out/D1/run_log.txt, out/D1/run_log_fix1.txt, out/D1/run_log_fix2.txt
'''

D1_NAME = re.compile(r'batch D1(?!\d)')       # fix round 2 (D-D1-16): 'batch D1' alone also matched batches D10, D11, D12, D14

def trial_records(R, FX, FX2):
    keys = set(R['keys'].values()) | {R['key_infra']} | set(FX['keys'].values()) | set(FX2['keys'].values())
    rows = []
    for ln in open(os.path.join(lib.OUT, 'trials.jsonl')):
        if not ln.strip(): continue
        x = json.loads(ln)
        if x.get('key', '').split('|rerun')[0] in keys or D1_NAME.search(x.get('name', '')):
            rows.append([x['kind'], x['family'], x['name'][:90], x['status'], ('' if x.get('sr') is None else f"{x['sr']:.3f}"), x.get('n', ''), x['key'][:16], (x.get('note') or '')[:120]])
    return table(rows, ['kind', 'family', 'name', 'status', 'sr', 'n', 'key (first 16)', 'note'])

if __name__ == '__main__':
    body, R = main()
    FX = json.load(open(os.path.join(OUTD, 'D1_fix1.json'))); sp = FX['same_path_1000_fixed_vs_price']; dp = FX['sizes']['1000+50|price']['decision']
    FX2 = json.load(open(os.path.join(OUTD, 'D1_fix2.json'))); tf = FX2['trial_filter']; g2 = FX2['d12_paths']['fixed10']; x2 = FX2['cross_family']
    TAIL = (TAIL.replace('{FX2RUN}', FX2['utc']['start'][:10]).replace('{OLDROWS}', str(tf['before']['old_filter_rows'])).replace('{STRICTROWS}', str(tf['before']['strict_rows']))
            .replace('{STRICTSPAN}', f"{tf['before']['strict_first_line']}-{tf['before']['strict_last_line']}").replace('{STRICTAFTER}', str(tf['after']['strict_rows']))
            .replace('{FX2ROWS}', str(tf['after']['strict_rows'] - tf['before']['strict_rows']))
            .replace('{XFDIFF}', f"{max(x2['max_abs_diff_d1_p'], x2['max_abs_diff_b75_p'], x2['max_abs_diff_holm_vs_d11']):g}")
            .replace('{D12REP}', f"{max(g2['reproduction']['tw_lump_max_abs_diff'], g2['reproduction']['tw_dca_max_abs_diff']):.1e}")
            .replace('{D12EXACT}', str(g2['n'] - g2['maxdev_from_dca_end']['n_above_1e9'])).replace('{D12DEV}', str(g2['maxdev_from_dca_end']['n_above_1e9']))
            .replace('{D12MAXDEV}', pct(g2['maxdev_from_dca_end']['max'], 2)))
    txt = body + '\n' + (TAIL.replace('{TRIALS}', trial_records(R, FX, FX2)).replace('{FXRUN}', FX['utc']['start'][:10]).replace('{REPDIFF}', f"{FX['reproduction']['max_abs_diff']:g}")
                          .replace('{SAMEPATH}', f"{max(sp.values()):g}").replace('{COND1000P}', ''.join('Y' if dp[x] else 'n' for x in ('sells_cut_ge_30', 'tw_ge_m05', 'te_le_p2'))))
    open(os.path.join(OUTD, 'RESULTS_D1.md'), 'w').write(txt)
    print('written', len(txt))
