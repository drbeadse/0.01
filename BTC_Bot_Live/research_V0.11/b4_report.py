"""research_V0.11 batch B4: writes out/B4/RESULTS_B4.md from out/B4/B4.json (no computation on data; formatting only)."""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, 'out', 'B4')

def f(x, d=2, pct=False):
    if x is None: return 'n/a'
    try:
        x = float(x)
        if not math.isfinite(x): return 'n/a'
        return f'{x:.{d}f}'
    except Exception: return str(x)

def g(d, *ks, default=None):
    for k in ks:
        if not isinstance(d, dict) or k not in d: return default
        d = d[k]
    return d

def load(path=None):
    return json.load(open(path or os.path.join(OUTD, 'B4.json')))

def doc_deviations():
    """the D-B4-* paragraphs of the module docstring (fixed before the run)"""
    sys.path.insert(0, HERE)
    src = open(os.path.join(HERE, 'b4_core.py'), encoding='utf-8').read()
    doc = src.split('"""', 2)[1]
    return doc

def verification_rows_fix2(A, f2, o, R42reg):
    """rows 3-10 of the Verification log (fix round 2): numbers from out/B4/B4_fix2.json"""
    b = f2['B44_band_audit']; bd = b['bands']; e0 = b['e0']; rt = b['returns']; U = f2['FS_union']; sd = f2['start_day']; LW = f2['LW']
    R44 = o['R44']; FSreg = o['FS']
    val = U['validation']
    A(f"| 3 | minor | B4.4: in S2 the PL percentile (both origins) never enters the 0.10 / 0.90 bands, the only place the frozen rule uses it, so PL's S2 'recovery {f(R44['arms']['B4.4-PL']['S2']['recovery'], 2)}' measures dropping Mayer's value override, not a power-law signal; RESULTS presented it as the power law closing most of the gap | **fixed** (caveat in the B4.4 section, the verdict table and the observation) **and extended** | b4_fix2.py audits the inputs (outcome-free; prices cut at 2025-12-08). S2 days below 0.10 / above 0.90: PL {bd['PL|S2']['below_010']} / {bd['PL|S2']['above_090']} (range {f(bd['PL|S2']['min'], 3)}-{f(bd['PL|S2']['max'], 3)}), PL+1y {bd['PL+1y|S2']['below_010']} / {bd['PL+1y|S2']['above_090']} ({f(bd['PL+1y|S2']['min'], 3)}-{f(bd['PL+1y|S2']['max'], 3)}), **VWAP {bd['VWAP|S2']['below_010']} / {bd['VWAP|S2']['above_090']} ({f(bd['VWAP|S2']['min'], 3)}-{f(bd['VWAP|S2']['max'], 3)})**, Mayer {bd['Mayer|S2']['below_010']} / {bd['Mayer|S2']['above_090']}. The registered daily targets of PL, PL+1y and VWAP are identical on all {e0['PL vs VWAP|S2']['days']} S2 days (max abs difference {f(e0['PL vs VWAP|S2']['max_abs'], 1)}) and differ from C9b-Mayer's on {e0['PL vs Mayer|S2']['days_differ']} S2 days, every one of them a day with Mayer's percentile in a band. So the verifier's 'only VWAP's 0.76 involves its input' does not hold either: VWAP's S2 percentile peaks at {f(bd['VWAP|S2']['max'], 3)}. The S2 gap between PL ({f(R44['arms']['B4.4-PL']['S2']['recovery'], 2)}) and VWAP ({f(R44['arms']['B4.4-VWAP']['S2']['recovery'], 2)}) comes from the engine state carried in from S1 (paths start 2014-01-01): VWAP's S2 daily returns equal Mayer's after {rt['VWAP vs Mayer|S2']['last']}, PL's differ from VWAP's on {rt['PL vs VWAP|S2']['days_differ']} S2 days through {rt['PL vs VWAP|S2']['last']}; PL and PL+1y are identical in S2 (max {rt['PL vs PL+1y|S2']['max_abs']:.0e}). In S1 the two PL origins differ in band status on {b['band_status_differs']['PL vs PL+1y|S1']} days (the verifier's 42) and in target on {e0['PL vs PL+1y|S1']['days_differ']}. The verdict is unaffected (t {f(R44['arms']['B4.4-PL']['S2']['meanlog']['t'], 2)} against 3.8). |")
    A("| 4 | minor | B4.2 fix round 1: the 'primary' sleeve-level measure (own money, released cash at 0 return) is itself distorted, was chosen after the registered outcomes were seen, and the sleeve-level numbers (MaxDD -61.5% vs -19.4%, 'MaxDD cut -216%', sleeve CAGR 15.1 vs 7.0) are artifacts of the measure | **fixed** (labels; no computation) | The account-level table (core + sleeve + parked cash) is named as the source of the owner's risk-card numbers, with the firing counts and paused days (the same under every definition). The sleeve-level CAGR-cost and MaxDD-cut columns are labelled definition-dependent and not for owner communication, in the B4.2 tables, the verdict table and the consequences. Fix round 1's definition is no longer called 'primary': it is the one the decision was read on, chosen after the registered outcomes were seen; the keep decision at 85 USD is the same under all three definitions. Its counted variants and extra vault_open are recorded under fix round 1. |")
    A(f"| 5 | minor | F-SLEEVE: SPA and StepM ran over B4.2's own cells only, not over the union of the family's members that PREREG 2.8 specifies; not listed as a deviation | **fixed** (2.14, D-B4-13) | b4_fix2.py rebuilds B3's 22 member cells for S1 and S2 from out/B3 and B4.2's 3 cells from out/B4/b42_daily.csv. Each part first reproduces its own published gate: B3's cells with B3's seed give B3's SPA p exactly (T within {max(val[w]['B3_cells_vs_B3_fix1']['abs_T'] for w in val):.0e}, StepM t within {max(val[w]['B3_cells_vs_B3_fix1']['max_abs_stepm_t'] for w in val):.0e}, StepM p identical); B4.2's cells give fix round 1's (T within {max(val[w]['B42_cells_vs_B4_fix1']['abs_T'] for w in val):.0e}). On the union (B4's family seed): S1 {len(U['windows']['S1']['cells'])} cells on {U['windows']['S1']['days']} days, SPA p {f(U['windows']['S1']['spa']['p'], 4)}; S2 {len(U['windows']['S2']['cells'])} cells on {U['windows']['S2']['days']} days, SPA p {f(U['windows']['S2']['spa']['p'], 4)} (B4.2-only, as registered: {f(FSreg['windows']['S1']['spa']['p'], 4)} / {f(FSreg['windows']['S2']['spa']['p'], 4)}). The gate now passes in both windows; B4.2-e and B4.2-off stay 'not met' (Holm over the run arms {f(U['arms']['B4.2-e']['holm_final'], 1)} / {f(U['arms']['B4.2-off']['holm_final'], 1)}, and both fail their own rules). B8.2's guard was not run (gated, out/B8/RESULTS_B8.md), so the family's membership is final. Every B3 member was already 'not met' by Holm in B3, so the union gate changes none of them. |")
    A("| 6 | minor | lib_stats.spa returns mean(Tb > T) with T floored at 0: when every member is worse than its benchmark (T = 0) the p-value is arbitrary; B4 corrected it locally to p = 1 | **no B4 change** (already corrected before the registered run, D-B4-8); **forwarded** | lib.py / lib_stats.py are batch L's and were not edited. The coordinator or batch L should recheck every other batch's SPA gate with T = 0 and apply p = 1 ('>=' definition). |")
    A(f"| 7 | minor | Privacy (public repo): the D-B4-3 text cited an allocation fact about the owner's real account | **fixed** (D-B4-14) | The sentence in b4_core.py's module docstring (from which RESULTS prints D-B4-3) now cites only the frozen D mode's hshare 0.5. b4_core.py's SHA-256 changed ({f2['b4_core_registered_sha256'][:12]} -> {f2['b4_core_sha256'][:12]}); its syntax tree with every docstring removed hashes to the registered file's value ({f2['b4_core_ast_registered'][:12]}, Python {f2['python']}), checked by b4_fix2.py, so the code is unchanged. b4_fix1.py's guard names the registered hash; fix round 1 cannot be rerun anyway (it refuses once its trials are registered). |")
    pc = sd['perm_constant_hold']
    A(f"| 8 | minor | Sample-edge artifacts: the engine's zero return on the start day (2014-01-01) is in arm A's S1 sample and in B4.5 (1)'s series (hold +3.1% that day); in B4.5 (4) pct_change drops each path's first window day, so the null's hold Sharpe varies across permutations | **accepted, checked; no rerun** (verdicts and descriptive conclusions unaffected) | cap_A with / without the row: {sd['cap_A_registered']['cap']:.5f} / {sd['cap_A_without_start_row']['cap']:.5f} (t {f(sd['cap_A_registered']['t'], 4)} / {f(sd['cap_A_without_start_row']['t'], 4)}, n {sd['cap_A_registered']['n']} / {sd['cap_A_without_start_row']['n']}; V7ns return on 2014-01-01 {f(sd['v7ns_return_on_start_day'], 1)}, hold {f(sd['hold_return_on_start_day'] * 100, 1)}%). B4.5 (1) without the row: dSharpe V7ns {f(LW['V7ns']['registered rule, start-day row dropped']['diff_ann'], 3)} (p one-sided {f(LW['V7ns']['registered rule, start-day row dropped']['p_one'], 4)}), C9b {f(LW['C9b']['registered rule, start-day row dropped']['diff_ann'], 3)} ({f(LW['C9b']['registered rule, start-day row dropped']['p_one'], 4)}), registered {f(LW['V7ns']['registered rule (floor 5)']['diff_ann'], 3)} ({f(LW['V7ns']['registered rule (floor 5)']['p_one'], 4)}) / {f(LW['C9b']['registered rule (floor 5)']['diff_ann'], 3)} ({f(LW['C9b']['registered rule (floor 5)']['p_one'], 4)}). The permutation null's hold Sharpe ranges {f(sd['perm_hold_sharpe']['min'], 3)}-{f(sd['perm_hold_sharpe']['max'], 3)} over {sd['perm_hold_sharpe']['n']} permutations (identity path {f(sd['identity_hold_sharpe_from_2014_01_02'], 3)}); with the hold Sharpe held at the identity value the exceedances stay {pc['V7ns']['exceed_constant_hold']} and {pc['C9b']['exceed_constant_hold']} (p {f(pc['V7ns']['p_constant_hold'], 4)} / {f(pc['C9b']['p_constant_hold'], 4)}, null 95th percentile {f(pc['V7ns']['null_p95_constant_hold'], 3)} / {f(pc['C9b']['null_p95_constant_hold'], 3)}), so the 3-hour permutation rerun was not done. Future runs should drop the start-day row. |")
    bl = ('registered rule (floor 5)', 'block 10 (2.8 floor)', 'block 20', 'block 40')
    A(f"| 9 | minor | lib's Ledoit-Wolf Sharpe test uses a block floor of 5 (block 5 was used), while 2.8's general bootstrap rule has a 10-day floor | **no B4 change; sensitivity added** (2 counted variant trials, F-CORECLAIM) | B4.5 (1) p one-sided at blocks 5 (registered, reproduced exactly) / 10 (the 2.8 floor) / 20 / 40: V7ns " + ' / '.join(f(LW['V7ns'][k]['p_one'], 4) for k in bl) + '; C9b-Mayer ' + ' / '.join(f(LW['C9b'][k]['p_one'], 4) for k in bl) + " (the verifier's scratch copy, another bootstrap draw, gave 0.0017 / 0.0027 / 0.0010 / 0.0020 for V7ns). Every reading is below 0.005; the descriptive conclusion does not depend on the block. Noted for batch L: lib_stats.ledoit_wolf_sharpe floors the block at 5, not 10. |")
    A("| 10 | minor | Labelling: in the B4.1 per-window table the rows marked 'S1' for arms B and C are 2018-2021 (W41), not the standard S1 of 2014-2021 | **fixed** | Relabelled '2018-21' in the verdict table, the per-window table, the fixed-fraction line and the v7z-engine line; F-RISK's 'S1' window is described as the union of 2018-2021 (B3.2-M0, B4.1-B, -C) and 2014-2021 (B4.3). |")

def write(o, extra_dev=None, path=None):
    L = []; A = L.append
    V = dict(o['V']); P = o.get('power', {})
    fx = json.load(open(os.path.join(OUTD, 'B4_fix1.json'))) if os.path.exists(os.path.join(OUTD, 'B4_fix1.json')) else None
    ph = json.load(open(os.path.join(OUTD, 'B4_posthoc.json'))) if os.path.exists(os.path.join(OUTD, 'B4_posthoc.json')) else None
    f2 = json.load(open(os.path.join(OUTD, 'B4_fix2.json'))) if os.path.exists(os.path.join(OUTD, 'B4_fix2.json')) else None
    def wl(a, w): return '2018-21' if (w == 'S1' and a in ('B4.1-B', 'B4.1-C')) else w      # B4.1-B, -C's first window is 2018-2021 (W41), not S1
    R42reg = o['R42']
    if fx:
        o = dict(o); o['R42'] = fx['R42']; o['FS'] = fx['FS']
        for a, v in fx['V'].items(): V[a] = dict(V[a], **{k: x for k, x in v.items() if k not in ('label', 'power')}, fix_round=True)
    fdr = json.load(open(os.path.join(HERE, 'out', 'D6', 'program_fdr.json')))
    cd = json.load(open(os.path.join(HERE, 'out', 'D6', 'contamination_discount.json')))
    fdr_txt = f"Program FDR (D6.4, gate as written, Holm primary) {f(fdr['gate_as_written']['FDR'], 3)}, FWER {f(fdr['gate_as_written']['FWER'], 3)} (out/D6/program_fdr.json); D6.4's tighter gate does not apply"
    cd_txt = f"contamination discount (D6.3): an S3 t below {f(cd['best_t_null_q95'])} (NW10 {f(cd['best_t_nw10_null_q95'])}) is consistent with selection noise"
    A('# RESULTS_B4: batch B4, core risk overlays, the sleeve-limit firing audit and the core claim on the V7ns engine (research_V0.11)\n')
    A(f"PREREG.md SHA-256 {o['prereg_sha256']} before the run and {o['prereg_after']} after it (out/prereg.sha256; {'unchanged' if o['prereg_sha256'] == o['prereg_after'] else 'CHANGED'}). "
      f"Run finished {o.get('run_utc')} (UTC), {f(o.get('elapsed_s', 0) / 60, 1)} minutes, one main process (B4.5 (4): 2 worker processes, one thread each). "
      f"Code: b4_core.py (run), b4_report.py (this file); lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Code SHA-256 (first 12 hex): " +
      ', '.join(f'{k} {v[:12]}' for k, v in o.get('code_sha256', {}).items()) + '.\n')
    if fx:
        ic = fx['identity_checks']
        A(f"**Fix round 1 (B4.2, found by batch B4 itself after the registered run and before this report; Verification log below).** The sleeve-level CAGR, MaxDD and CVaR of B4.2's decision rule were taken on the time-weighted index (flows out), whose capital base shrinks to the open lots when a pause sweeps the sleeve's cash to the core, so the policies were compared on different capital. b4_fix1.py reran all four B4.2 trials once as counted variants ({fx['run_utc']}, {f(fx['elapsed_s'], 0)} s; b4_core.py unchanged, SHA-256 {fx['b4_core_sha256'][:12]} = the registered file; b4_fix1.py {fx['code_sha256']['b4_fix1.py'][:12]}; PREREG.md SHA-256 before and after {fx['prereg_sha256'][:16]}... / {fx['prereg_after'][:16]}..., unchanged) with the sleeve metrics on the sleeve's own money, and counted one more vault_open. Everything else reproduced: {ic['R42_except_sleeve_metrics']['n_leaves']} B4.2 leaves compared, {ic['R42_except_sleeve_metrics']['n_diff']} differ (the keep-criterion and own-rule flags of (e) in S2 at 250 and 1,000 USD, which depend on the corrected sleeve metric; every account-level number is identical, max |difference| {f(ic['R42_except_sleeve_metrics']['max_abs'], 1)}); the F-SLEEVE family tests are identical except the DSR N (33 -> {o['FS']['dsr_N']['N']}: the 3 F-SLEEVE fix-round variants and B8.2's guard, which batch B8 registered while B4 ran). **No verdict changed.** The B4.2 tables below are the fix-round numbers; the registered sleeve metrics are kept beside them, labelled superseded.\n")
    if f2:
        u = f2['FS_union']['windows']
        A(f"**Fix round 2 (adversarial verification: eight minor findings; Verification log items 3-10).** b4_fix2.py ({f2['run_utc']}, {f(f2['elapsed_s'], 0)} s; SHA-256 {f2['code_sha256']['b4_fix2.py'][:12]}; PREREG.md SHA-256 before and after {f2['prereg_sha256'][:16]}... / {f2['prereg_after'][:16]}..., unchanged) ran no simulation and computed no S3 number (every series cut at 2025-12-08; no vault_open counted). It (i) audits B4.4's inputs: in S2 none of the three price-only percentiles enters the frozen rule's 0.10 / 0.90 bands, so the three arms' S2 targets are identical and carry no value override at all (B4.4); (ii) runs F-SLEEVE's SPA and StepM on the union of the family's members as PREREG 2.8 says (the registered run used B4.2's 3 cells only): the union gate passes in both windows (SPA p {f(u['S1']['spa']['p'], 4)} / {f(u['S2']['spa']['p'], 4)}), which changes no status because Holm over the run arms is 1.0 for both B4.2 arms; (iii) reruns B4.5 (1) at the 2.8 bootstrap floor (block 10) and wider blocks as 2 counted variants; (iv) checks the engine's start-day row. b4_core.py's module docstring lost one sentence that described the live account's allocation (public repo; D-B4-14): its SHA-256 is now {f2['b4_core_sha256'][:12]} (registered {f2['b4_core_registered_sha256'][:12]}); its syntax tree with every docstring removed hashes to the registered file's value ({f2['b4_core_ast_registered'][:12]}), so the code is unchanged. The B4.2 report now names the account-level table as the source of the owner's risk-card numbers, and B4.1-B / -C's first window is labelled 2018-21. **No verdict changed.**\n")
    A(f"Families F-RISK (B4.1, B4.3, with B3.2 from B3's files), F-SLEEVE (B4.2, with B3's arms), F-FALLBACK (B4.4), F-CORECLAIM (B4.5, descriptive). Holm is primary in every family (D6.2), StepM the cross-check; the money families pass an SPA gate first. {fdr_txt}, printed beside every family verdict. B4 makes no crash result, so the crash registry's borderline set (L.1) does not apply here.\n")
    # ---------------- verdict
    A('## Verdict\n')
    A('| arm | hypothesis | label (power table) | power at delta* | own rule met | family | status | key numbers (85 USD, primary configuration) |')
    A('|---|---|---|---|---|---|---|---|')
    R41 = o['R41']; R42 = o['R42']; R43 = o['R43']; R44 = o['R44']; R45 = o['R45']
    hyp = {'B4.1': 'sizing_risk_drawdown-H1', 'B4.2': 'tricks_lore-H7', 'B4.3': 'trend_momentum-H1', 'B4.4': 'books_crypto-H11V', 'B4.5': 'methodology-H6'}
    def key41(a):
        A_ = R41['arms'][a]; ws = ['S2'] if a.endswith('A') else ['S1', 'S2']
        return '; '.join(f"{wl(a, w)}: dCVaR {f(A_[w]['dcvar']['est'] * 100, 3)} pts (t {f(A_[w]['dcvar']['t'])}), CAGR {f(A_[w]['a']['cagr'], 1)} vs {f(A_[w]['b']['cagr'], 1)}, MaxDD {f(A_[w]['a']['maxdd'], 1)} vs {f(A_[w]['b']['maxdd'], 1)}" for w in ws)
    for a in ('B4.1-A', 'B4.1-B', 'B4.1-C'):
        v = V[a]; A(f"| {a} | {hyp['B4.1']} | {v.get('label')} | {f(v.get('power'), 3)} | {'yes' if v.get('own_ok') else 'no'} | {v.get('family')} | **{v['status']}** | {key41(a)} |")
    d85 = R42['decision']['85|f0']
    cb_ = R42['cells']['85|f0']
    kb = '; '.join(f"{w}: {f(d85['b'][w]['firings_yr'], 2)} firings/yr, {cb_[w]['stats']['b']['paused_days']} paused days, account dCVaR (b vs none) {f(cb_[w]['cmp']['b_vs_none']['dcvar']['est'] * 100, 3)} pts (t {f(cb_[w]['cmp']['b_vs_none']['dcvar']['t'])}), account CAGR {f(cb_[w]['cmp']['b_vs_none']['a']['cagr'], 1)} vs {f(cb_[w]['cmp']['b_vs_none']['b']['cagr'], 1)}" for w in ('S1', 'S2'))
    kb += '; sleeve-level CAGR cost / MaxDD cut (definition-dependent, not for the owner\'s card): ' + ', '.join(f"{w} {f(d85['b'][w]['cagr_cost_pts'], 2)} pts / {f((d85['b'][w]['maxdd_cut'] or 0) * 100, 1)}%" for w in ('S1', 'S2'))
    A(f"| B4.2-b | {hyp['B4.2']} | {V['B4.2-b'].get('label')} | n/a | - | - | **{V['B4.2-b']['status']}** | {kb} |")
    for a, cm in (('B4.2-e', 'e_vs_none'), ('B4.2-off', 'off_vs_b')):
        v = V[a]; c = R42['cells']['85|f0']
        kn = '; '.join(f"{w}: account dCVaR {f(c[w]['cmp'][cm]['dcvar']['est'] * 100, 3)} pts (t {f(c[w]['cmp'][cm]['dcvar']['t'])}), CAGR {f(c[w]['cmp'][cm]['a']['cagr'], 1)} vs {f(c[w]['cmp'][cm]['b']['cagr'], 1)}" for w in ('S1', 'S2'))
        if a == 'B4.2-e': kn = '; '.join(f"{w}: {f(d85['e'][w]['firings_yr'], 2)} firings/yr, sleeve-level cost {f(d85['e'][w]['cagr_cost_pts'], 2)} pts (definition-dependent)" for w in ('S1', 'S2')) + '; ' + kn
        A(f"| {a} | {hyp['B4.2']} | {v.get('label')} | {f(v.get('power'), 3)} | {'yes' if v.get('own_ok') else 'no'} | {v.get('family')} | **{v['status']}** | {kn} |")
    A(f"| B4.2-crashbuy-shadow | {hyp['B4.2']} (descriptive) | descriptive | n/a | - | - | **ran** | " + '; '.join(f"{w}: {f(R42['crashbuy_shadow']['85|f0'][w]['firings_yr'], 2)} firings/yr" for w in ('S1', 'S2')) + ' |')
    c3 = R43['cells']['85|cex0']
    k3 = '; '.join(f"{w}: dMaxDD {f(c3[w]['a']['maxdd'] - c3[w]['b']['maxdd'], 1)} pts, dCVaR {f(c3[w]['dcvar']['est'] * 100, 3)} pts (t {f(c3[w]['dcvar']['t'])}), CAGR {f(c3[w]['a']['cagr'], 1)} vs {f(c3[w]['b']['cagr'], 1)}" for w in ('S1', 'S2'))
    k3 += f"; blend-family PBO {f(g(R43, 'family_pbo', 'pbo'), 3)}"
    v = V['B4.3']; A(f"| B4.3 | {hyp['B4.3']} | {v.get('label')} | {f(v.get('power'), 3)} | {'yes' if v.get('own_ok') else 'no'} | {v.get('family')} | **{v['status']}** | {k3} |")
    for n in ('R3', 'R5', 'ZCombo', 'EWMAC'):
        cc = c3['S2']['components'][n]
        A(f"| B4.3-comp-{n} | {hyp['B4.3']} (descriptive component run) | descriptive | n/a | - | - | **ran** | alone vs V7ns S2: CAGR {f(cc['a']['cagr'], 1)} vs {f(cc['b']['cagr'], 1)}, MaxDD {f(cc['a']['maxdd'], 1)} vs {f(cc['b']['maxdd'], 1)} |")
    for nm in ('PL', 'VWAP', 'PL+1y'):
        a = f'B4.4-{nm}'; v = V[a]; c = R44['arms'][a]
        if 'S1' in c: kn = '; '.join(f"{w}: recovery {f(c[w]['recovery'], 2)}, mean log diff {f(c[w]['meanlog']['est'] * 365 * 100, 2)} pts/yr (t {f(c[w]['meanlog']['t'])}), corr {f(c[w]['corr_target_c0'], 3)}" for w in ('S1', 'S2'))
        else: kn = c.get('status', '')
        if f2 and 'S1' in c:
            bd = f2['B44_band_audit']['bands'][f'{nm}|S2']
            kn += f" (S2: percentile never in the 0.10 / 0.90 bands, range {f(bd['min'], 3)}-{f(bd['max'], 3)}: the S2 target is C9b with no value override, see B4.4)"
        A(f"| {a} | {hyp['B4.4']} | {v.get('label')} | {f(v.get('power'), 3)} | {'yes' if v.get('own_ok') else ('-' if v['status'] == 'not run' else 'no')} | {g(o, 'FF', 'arms', a, 'holm', default='-')} | **{v['status']}** | {kn} |")
    for a in [x for x in V if x.startswith('B4.5')]:
        kk = a.split('-'); p = kk[1]; c = kk[2] if len(kk) > 2 else None; kn = ''
        if p == '1': x = R45['p1'][f'{c}|cex0|S12']; kn = f"dSharpe {f(x['diff_ann'], 3)} (LW t {f(x['stat'])}, p one-sided {f(x['p_one'], 4)}, two-sided {f(x['p_two'], 4)})"
        elif p == '2': kn = f"SPA p {f(R45['p2']['spa_p'], 4)} over {len(R45['p2']['members'])} cores"
        elif p == '3': kn = f"MCS 90% excludes hold: {R45['p3']['excludes_hold']}; contains V7ns {R45['p3']['contains']['V7ns']}, C9b-Mayer {R45['p3']['contains']['C9b']}, ensemble {R45['p3']['contains']['ensemble']}"
        elif p == '4': x = R45['p4'][c]; kn = f"permutation p {f(x['p'], 4)} (real dSharpe {f(x['real'], 3)}, null mean {f(x['perm_mean'], 3)}, 95th pct {f(x['perm_p95'], 3)}, {x['n']} permutations)"
        elif p == '5': x = R45['p5'][f'{c}|cex0']; kn = f"timing Sharpe {f(x['real_sharpe'])} at the {f(x['pct'], 1)}th percentile of 10,000 random-timed paths (> 97.5: {x['above_975']})"
        elif p == '6': x = R45['p6'][c]; kn = f"S0 at 0.25%: dSharpe vs hold {f(x['d_vs_hold'], 3)}, vs ensemble {f(x['d_vs_ensemble'], 3)}"
        A(f"| {a} | {hyp['B4.5']} | descriptive (F-CORECLAIM) | n/a | - | - | **ran** | {kn} |")
    A('')
    A(fdr_txt + '.\n')
    for a, v in V.items():
        for n in v.get('notes', []) or []: A(f'- {a}: {n}')
    A('')
    A('Every B4 statistical arm was labelled descriptive-shadow by the power table of L.11 before any B batch ran (B4.1-A a priori), so even a pass could create only a forward shadow family, never a guard default or an owner proposal; none of B4\'s arms is on the cross-family proposal list of 2.8 (i) (out/L/proposal_list.csv), so no cross-family Holm applies.\n')
    if extra_dev: A(extra_dev + '\n')
    if fx:
        ic = fx['identity_checks']
        A('## Verification log\n')
        A('Fix round 1 (items 1-2, found by batch B4 itself) and fix round 2 (items 3-10, the adversarial verifier\'s findings).\n')
        A('| # | severity | finding | outcome | what was done |'); A('|---|---|---|---|---|')
        A(f"| 1 | serious (measurement) | B4.2: the sleeve CAGR, MaxDD and CVaR of the decision rule were computed on the time-weighted index with flows taken out. A pause sends the sleeve's free cash to the core, so the paused sleeve's index tracks its open lots alone while the no-pause index includes idle cash: the registered tables showed the limits raising the sleeve's CAGR by up to 20 points and deepening its MaxDD from -19% to -62% (85 USD, S2), which measures the cash sweep, not the limits | **fixed** (2.14: a bug that changes results; all 4 B4.2 trials rerun as counted variants, one more vault_open) | b4_fix1.py takes run_b42 from the unchanged b4_core.py and replaces only the sleeve-return function: sleeve money S = V + cumulative (released - returned) cash (released cash at 0 return; the core's return on it is the account-level effect, reported separately). The breach trigger keeps the coded time-weighted index. {ic['R42_except_sleeve_metrics']['n_leaves']} B4.2 leaves compared with the registered run: {ic['R42_except_sleeve_metrics']['n_diff']} differ, all (e) keep-criterion / own-rule flags in S2 at 250 and 1,000 USD; account-level numbers identical (max abs difference {f(ic['R42_except_sleeve_metrics']['max_abs'], 1)}); F-SLEEVE identical except the DSR N (33 -> {o['FS']['dsr_N']['N']}: the fix-round variants and B8.2's guard, registered by batch B8 meanwhile). Verdicts unchanged: (b) does not meet the keep criterion at 85 USD, (e) and (off) fail. |")
        A("| 2 | minor (disclosed) | The fix round's own-money measure has a distortion of its own: when a resumed sleeve gets back cash that grew in the core, the measure subtracts that gain, so later losses on lots bought with it look larger (the paused sleeves' MaxDD stays deeper than the no-pause sleeve's) | **disclosed, post-hoc sensitivity added (decides nothing)** | b4_posthoc.py recomputes the keep criterion with the parked cash and its core return counted as the sleeve's money, from the registered daily series (no simulation). The decision at 85 USD is the same under all three definitions (table in B4.2). |")
        if f2: verification_rows_fix2(A, f2, o, R42reg)
        A('')
    # ---------------- B4.1
    A('## B4.1 sizing_risk_drawdown-H1: walk-forward shrunk-Kelly cap on the core\n')
    ca = R41['cap_A']
    A(f"Arm A (S1-estimated, frozen from 2022-01-01): V7ns 85 USD cex0, {ca['first']}..2021-12-31 ({ca['n']} daily returns): annualized Sharpe {f(ca['sr_ann'], 3)}, t {f(ca['t'], 2)}; Harvey-Liu (Bonferroni, trials.Trials.haircut) with N = {ca['N']}: p {f(ca['haircut']['p'], 6)} -> adjusted {f(ca['haircut']['p_adj'], 6)}, t_adj {f(ca['haircut']['t_adj'], 3)}; SR_prior {f(ca['sr_prior'], 3)}; sigma {f(ca['sigma_ann'], 3)}; Kelly at the prior {f(ca['kelly_prior'], 3)}; **cap_A = {f(ca['cap'], 3)}**." + (f" The sample's first row is the engine's start day (2014-01-01, return 0); without it (fix round 2, item 8): n {f2['start_day']['cap_A_without_start_row']['n']}, t {f(f2['start_day']['cap_A_without_start_row']['t'], 4)}, cap {f(f2['start_day']['cap_A_without_start_row']['cap'], 4)} (registered {f(ca['cap'], 4)})." if f2 else '') + "\n")
    A('Arms B and C (each 1 January, expanding V7ns daily returns from 2014-01-02):\n')
    A('| year | days | mu (daily) | sigma (daily) | f = mu / sigma^2 | daily Sharpe | k* | cap B | cap C |'); A('|---|---|---|---|---|---|---|---|---|')
    for r in R41['caps_BC']: A(f"| {r['year']} | {r['n']} | {f(r['mu'], 5)} | {f(r['sd'], 4)} | {f(r['f'], 3)} | {f(r['S_day'], 4)} | {f(r['kstar'], 3)} | {f(r['cap_B'], 3)} | {f(r['cap_C'], 3)} |")
    A('\nPer window (85 USD, cex0; arms B and C are scored on 2018-01-01..2021-12-31 (2018-21) and S2, arm A on S2 only; Delta-CVaR in percentage points of daily CVaR 5%, > 0 = better; t and one-sided p from the paired stationary bootstrap, 5,000 draws). Conditions: maxdd_better, cvar_better, cvar_p, cvar_t (t >= 3.8), cagr_ni (CAGR >= V7ns - 1), calmar_above_line.\n')
    A('| arm | window | CAGR arm / V7ns / v7z / hold | MaxDD arm / V7ns / v7z | CVaR 5% arm / V7ns / v7z | log growth arm / V7ns | time under water % arm / V7ns | dCVaR | t | p | Calmar arm / line | equiv. to removing the range bid | failed conditions |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for a in ('B4.1-A', 'B4.1-B', 'B4.1-C'):
        for w in (['S2', 'S3'] if a.endswith('A') else ['S1', 'S2', 'S3']):
            c = R41['arms'][a][w]; fc = [k for k, x in c['cond'].items() if not x]
            A(f"| {a} | {wl(a, w)}{' (kill-only)' if w == 'S3' else ''} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} / {f(c['v7z']['cagr'], 1)} / {f(c['hold']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} / {f(c['v7z']['maxdd'], 1)} | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} / {f(c['v7z']['cvar5'], 2)} | {f(c['a']['logg'], 3)} / {f(c['b']['logg'], 3)} | {f(c['a']['uw_share'], 1)} / {f(c['b']['uw_share'], 1)} | {f(c['dcvar']['est'] * 100, 3)} | {f(c['dcvar']['t'])} | {f(c['dcvar']['p'], 4)} | {f(c['a']['calmar'], 3)} / {f(c['calmar_line'], 3)} | {c['equiv_remove_rangebid']} | {', '.join(fc) if w != 'S3' else cd_txt} |")
    A('\nFixed fractions of V7ns (the line; the windows of arms B and C): ' + '; '.join(f"{wl('B4.1-B', w)}: " + ', '.join(f"{k}: CAGR {f(x['cagr'], 1)}, MaxDD {f(x['maxdd'], 1)}, Calmar {f(x['calmar'], 3)}" for k, x in R41['arms']['B4.1-B'][w]['fixed'].items()) for w in ('S1', 'S2')) + '.\n')
    A('The same caps on the v7z engine (share 0; 2.5 literal reading, reported): ' + '; '.join(f"{a} {wl(a, w)}: dCVaR vs v7z {f(R41['arms'][a][w]['on_v7z_engine']['dcvar']['est'] * 100, 3)} pts (t {f(R41['arms'][a][w]['on_v7z_engine']['dcvar']['t'])}), CAGR {f(R41['arms'][a][w]['on_v7z_engine']['a']['cagr'], 1)} vs {f(R41['arms'][a][w]['on_v7z_engine']['b']['cagr'], 1)}" for a in ('B4.1-A', 'B4.1-B', 'B4.1-C') for w in (['S2'] if a.endswith('A') else ['S1', 'S2'])) + '.\n')
    A('Ledger rows a year (cex0, whole path): ' + '; '.join(f"{a} {f(R41['arms'][a]['orders']['arm_yr'], 1)} vs V7ns {f(R41['arms'][a]['orders']['v7ns_yr'], 1)}" for a in ('B4.1-A', 'B4.1-B', 'B4.1-C')) + '.\n')
    dg = R41['diagnostic']
    A(f"**Kelly diagnostic** ({dg['label']}; books_systematic-H1V, sizing_risk_drawdown-H9V). V7ns backtest Sharpe {f(dg['sr_backtest'], 3)}, sigma {f(dg['sigma_ann'], 3)}. g(f) = 365 x mean log(1 + f r) with stationary-bootstrap 90% CI (block {f(dg['block'], 1)}): " +
      '; '.join(f"f {k}: {f(x['g'], 3)} [{f(x['lo90'], 3)}, {f(x['hi90'], 3)}]" for k, x in dg['g'].items()) + '. f* = SR / sigma and half-f* per prior: ' +
      '; '.join(f"{k}: SR {f(x['sr'], 3)}, f* {f(x['f_star'], 3)}, half {f(x['half'], 3)}" for k, x in dg['priors'].items()) + '. The owner\'s card shows this range of f across priors.\n')
    A('| year | f lognormal (mu / sigma^2) | f empirical (argmax mean log) | ratio | lognormal after 25% SR haircut | empirical after 25% SR haircut |'); A('|---|---|---|---|---|---|')
    for r in dg['h9v']: A(f"| {r['year']} | {f(r['f_lognormal'], 3)} | {f(r['f_emp'], 2)} | {f(r['ratio'], 3)} | {f(r['f_lognormal_hc25'], 3)} | {f(r['f_emp_hc25'], 2)} |")
    A(f"\nShare of years with f_emp < 0.8 f_lognormal: {f(dg['h9v_share_emp_below_0_8'], 2)} (H9V's descriptive rule: R1's governor would use f_emp if this holds in most years).\n")
    # ---------------- B4.2
    A('## B4.2 tricks_lore-H7: firing audit of the coded V0.10 sleeve limits\n')
    A(f"Strike-day rule (2): {R42['strike_rule']}. Harvest k, m, widen re-chosen each January by the frozen harvest_walk at the sleeve's fee (cash 500, cap 0.1): f0 " +
      ', '.join(f"{int(x[0])}: k {x[1]:g} m {x[2]:g} widen {x[4]:g}" for x in R42['walk_choices']['f0'] if x[0] >= 2016) + '; f25 ' +
      ', '.join(f"{int(x[0])}: k {x[1]:g} m {x[2]:g} widen {x[4]:g}" for x in R42['walk_choices']['f25'] if x[0] >= 2016) + '. Share of days with the frozen meta_gate open: ' +
      ', '.join(f"{y} {f(v * 100, 0)}%" for y, v in R42['gate_share'].items()) + '.\n')
    A('Decision rule per window (keep a limit if it fires <= 3 times a year and costs <= 1 sleeve CAGR point, or cuts sleeve MaxDD by >= 25%). Sleeve metrics on the sleeve\'s own money (fix round 1: lots + its cash, released cash at 0 return, the core\'s return on it left out; the definition the decision was read on, chosen after the registered outcomes were seen); firings and paused days come from the coded rule\'s own time-weighted index and are the same in every definition. **The sleeve-level CAGR, MaxDD, CVaR, cost and MaxDD-cut columns are definition-dependent (next table) and are not for owner communication; the owner\'s risk card takes the account-level table below (core + sleeve + parked cash) and the firing counts and paused days** (fix round 2, item 4):\n')
    A('| account | fee | policy | window | firings / yr | paused days | sleeve CAGR none / policy | sleeve MaxDD none / policy | sleeve CVaR 5% none / policy | CAGR cost (pts) | MaxDD cut | keep criterion |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for C in ('85', '250', '1000'):
        for fk in ('f0', 'f25'):
            for nm in ('b', 'e', 'b_refresh'):
                for w in ('S1', 'S2'):
                    s_ = R42['cells'][f'{C}|{fk}'][w]['stats']; dk = R42['decision'][f'{C}|{fk}'][nm][w]
                    A(f"| {C} | {fk} | {nm} | {w} | {f(dk['firings_yr'], 2)} | {s_[nm]['paused_days']} | {f(s_['none']['sleeve']['cagr'], 1)} / {f(s_[nm]['sleeve']['cagr'], 1)} | {f(s_['none']['sleeve']['maxdd'], 1)} / {f(s_[nm]['sleeve']['maxdd'], 1)} | {f(s_['none']['sleeve']['cvar5'], 2)} / {f(s_[nm]['sleeve']['cvar5'], 2)} | {f(dk['cagr_cost_pts'], 2)} | {f((dk['maxdd_cut'] or 0) * 100, 1)}% | {'met' if dk['ok'] else 'not met'} |")
    A('\n(b_refresh = (b) with the daily loss limit refreshed daily to 5% of the current account equity, as app/authority.py does: a sensitivity of the same run; the decision uses the PREREG wording, 5% of the equity at switch-on.)\n')
    A('**The keep criterion under the three definitions of the sleeve** (registered: the time-weighted index, superseded; fix round 1: the sleeve\'s own money, the definition the decision was read on, chosen after the registered outcomes were seen; post hoc: the sleeve\'s money with the core\'s return on its parked cash, out/B4/B4_posthoc.json, descriptive, decides nothing). The cost of a limit at sleeve level is not uniquely defined when the limit moves cash to the core and back: the time-weighted index compares a fully invested paused book with a no-pause book that carries idle cash; the own-money measure subtracts the core\'s gain that the resumed sleeve later invests, which levers its drawdowns; the parked-cash measure credits the sleeve with the core\'s return. The account-level table below has none of these problems. Every sleeve-level number in this section is definition-dependent and is not for owner communication.\n')
    A('| account | fee | policy | window | cost / cut / keep: registered | fix round 1 (decision) | post hoc (V + parked cash) |'); A('|---|---|---|---|---|---|---|')
    for C in ('85', '250', '1000'):
        for fk in ('f0', 'f25'):
            for nm in ('b', 'e'):
                for w in ('S1', 'S2'):
                    dr = R42reg['decision'][f'{C}|{fk}'][nm][w]; dk = R42['decision'][f'{C}|{fk}'][nm][w]; pp = (ph or {}).get('cells', {}).get(f'{C}|{fk}|{nm}|{w}', {})
                    kp = (pp.get('maxdd_cut') is not None and pp['maxdd_cut'] >= .25) or (dk['firings_yr'] <= 3 and pp.get('cagr_cost_pts') is not None and pp['cagr_cost_pts'] <= 1.)
                    A(f"| {C} | {fk} | {nm} | {w} | {f(dr['cagr_cost_pts'], 2)} / {f((dr['maxdd_cut'] or 0) * 100, 1)}% / {'met' if dr['ok'] else 'not met'} | {f(dk['cagr_cost_pts'], 2)} / {f((dk['maxdd_cut'] or 0) * 100, 1)}% / {'met' if dk['ok'] else 'not met'} | {f(pp.get('cagr_cost_pts'), 2)} / {f((pp.get('maxdd_cut') or 0) * 100, 1)}% / {'met' if kp else 'not met'} |")
    d0 = R42['decision']['85|f0']
    A(f"\nAt 85 USD and 0% (the decision cell) the coded limits (b) do not meet the keep criterion in S1 or S2 under any of the three definitions: they fire {f(d0['b']['S1']['firings_yr'], 1)} and {f(d0['b']['S2']['firings_yr'], 1)} times a year, and no definition shows a MaxDD cut (the pause stops new lots and moves cash; it never sells an open lot, and the ladder\'s drawdown is its open lots). (e) fails the criterion in S1 under every definition.\n")
    A('**Account level (core + sleeve + released cash): the source of the owner\'s risk-card numbers for B4.2** (it does not depend on how the sleeve is defined; identical in the registered run and fix round 1). Delta-CVaR in pts, t and p from the paired bootstrap; d_t mean x 1e6 with its fixed-b t:\n')
    A('| account | fee | comparison | window | CAGR a / b | MaxDD a / b | CVaR 5% a / b | dCVaR | t | p | d_t mean x1e6 (fixed-b t) | failed conditions |'); A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for C in ('85', '250', '1000'):
        for fk in ('f0', 'f25'):
            for cm in ('b_vs_none', 'e_vs_none', 'off_vs_b'):
                for w in ('S1', 'S2', 'S3'):
                    c = R42['cells'][f'{C}|{fk}'][w]['cmp'][cm]; fc = [k for k, x in (c.get('cond') or {}).items() if x is False]
                    A(f"| {C} | {fk} | {cm} | {w}{' (kill-only)' if w == 'S3' else ''} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} | {f(c['dcvar']['est'] * 100, 3)} | {f(c['dcvar']['t'])} | {f(c['dcvar']['p'], 4)} | {f(c['d_mean'] * 1e6, 2)} ({f(c['d_t'])}) | {', '.join(fc) if w != 'S3' else cd_txt} |")
    A('\nAccount-level P&L forgone over the pause episodes (sleeve P&L forgone minus the core\'s return on the released cash; USD): ' + '; '.join(
        f"{C} USD {fk} {w}: (b) {R42['cells'][f'{C}|{fk}'][w]['forgone']['b']['episodes']} episodes, {f(R42['cells'][f'{C}|{fk}'][w]['forgone']['b']['account_pnl_forgone_usd'], 2)}; (e) {R42['cells'][f'{C}|{fk}'][w]['forgone']['e']['episodes']}, {f(R42['cells'][f'{C}|{fk}'][w]['forgone']['e']['account_pnl_forgone_usd'], 2)}"
        for C in ('85', '1000') for fk in ('f0',) for w in ('S1', 'S2')) + '.\n')
    A('Crash-buy shadow (descriptive, the coded limits (1) on a C/2 crash-buy sleeve; pause = no new entry):\n')
    A('| account | fee | window | firings / yr | paused days | trades limits / none | sleeve CAGR limits / none | sleeve MaxDD limits / none |'); A('|---|---|---|---|---|---|---|---|')
    for k, o_ in R42['crashbuy_shadow'].items():
        C, fk = k.split('|')
        for w in ('S1', 'S2', 'S3'):
            x = o_[w]; A(f"| {C} | {fk} | {w} | {f(x['firings_yr'], 2)} | {x['paused_days']} | {x['trades_b']} / {x['trades_none']} | {f(x['sleeve_b']['cagr'], 1)} / {f(x['sleeve_none']['cagr'], 1)} | {f(x['sleeve_b']['maxdd'], 1)} / {f(x['sleeve_none']['maxdd'], 1)} |")
    A('')
    # ---------------- B4.3
    A('## B4.3 trend_momentum-H1: fixed 50/50 blend of V7ns with a literature trend ensemble\n')
    fid = R43['fidelity']
    A(f"**Fidelity gate (computed before any blend result).** Zarattini Combo (b), close to close, gross, 2015-01-01..2025-03-19 on the engine close: Sharpe {f(fid['sharpe'], 3)} (paper 1.58 +- 0.10), MaxDD {f(fid['maxdd'], 1)}% (paper -19 +- 3), CAGR {f(fid['cagr'], 1)}%, mean exposure {f(fid['mean_exposure'], 3)}: **{'met' if fid['ok'] else 'not met'}**. Ensemble members: {', '.join(R43['ensemble_members'])}.\n")
    A('Mean exposure per window: ' + '; '.join(f"{n} " + ', '.join(f"{w} {f(x, 3)}" for w, x in e.items()) for n, e in R43['exposure'].items()) + '.\n')
    A('Blend vs V7ns (Delta-MaxDD in points, > 0 = shallower; its 90% CI from the paired bootstrap; monthly CVaR 5% beside the daily one):\n')
    A('| account | fee | window | CAGR blend / V7ns / v7z / hold | MaxDD blend / V7ns | dMaxDD [90% CI] | CVaR 5% daily blend / V7ns / v7z | monthly CVaR 5% blend / V7ns | Sharpe blend / V7ns | dCVaR | t | p | failed conditions |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for C in ('85', '250', '1000'):
        for ex in ('cex0', 'cex25'):
            for w in ('S1', 'S2', 'S3'):
                c = R43['cells'][f'{C}|{ex}'][w]; fc = [k for k, x in c['cond'].items() if not x]; dm = c.get('dmaxdd', {})
                A(f"| {C} | {ex} | {w}{' (kill-only)' if w == 'S3' else ''} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} / {f(c['v7z']['cagr'], 1)} / {f(c['hold']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} | {f(c['a']['maxdd'] - c['b']['maxdd'], 1)} [{f(g(dm, 'ci90', default=[None, None])[0] * 100 if g(dm, 'ci90') else None, 1)}, {f(g(dm, 'ci90', default=[None, None])[1] * 100 if g(dm, 'ci90') else None, 1)}] | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} / {f(c['v7z']['cvar5'], 2)} | {f(c['a_mcvar'], 1)} / {f(c['b_mcvar'], 1)} | {f(c['a']['sharpe'])} / {f(c['b']['sharpe'])} | {f(c['dcvar']['est'] * 100, 3)} | {f(c['dcvar']['t'])} | {f(c['dcvar']['p'], 4)} | {', '.join(fc) if w != 'S3' else cd_txt} |")
    A('\nEach component alone (engine, the component as the whole target, range bid off) vs V7ns, 85 USD (4 counted descriptive runs):\n')
    A('| component | fee | window | CAGR comp / V7ns | MaxDD comp / V7ns | CVaR 5% comp / V7ns | Sharpe comp / V7ns |'); A('|---|---|---|---|---|---|---|')
    for n in ('R3', 'R5', 'ZCombo', 'EWMAC'):
        for ex in ('cex0', 'cex25'):
            for w in ('S1', 'S2'):
                c = R43['cells'][f'85|{ex}'][w]['components'][n]
                A(f"| {n} | {ex} | {w} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} | {f(c['a']['sharpe'])} / {f(c['b']['sharpe'])} |")
    fp = R43.get('family_pbo', {})
    A(f"\n**Blend-family PBO** (CSCV, 16 contiguous blocks, Calmar, cex0, 85 USD, {fp.get('first')}..{fp.get('last')}, {fp.get('n_comb')} splits) over {', '.join(fp.get('names', []))}: **{f(fp.get('pbo'), 3)}** (bar < 0.25; the core-shape gate's C0-C8 family had 0.66-0.78). Family members as rebuilt by lib (whole path 2014-01-02..2025-12-08):\n")
    A('| member | CAGR | MaxDD | CVaR 5% | Calmar | Sharpe |'); A('|---|---|---|---|---|---|')
    for nm, m in R43.get('family_metrics', {}).items(): A(f"| {nm} | {f(m['cagr'], 1)} | {f(m['maxdd'], 1)} | {f(m['cvar5'], 2)} | {f(m['calmar'], 3)} | {f(m['sharpe'])} |")
    A('\nBlend on the v7z engine (2.5 literal reading, reported): ' + '; '.join(f"{ex} {w}: dCVaR vs v7z {f(R43['cells'][f'85|{ex}'][w]['on_v7z_engine']['dcvar']['est'] * 100, 3)} pts (t {f(R43['cells'][f'85|{ex}'][w]['on_v7z_engine']['dcvar']['t'])})" for ex in ('cex0', 'cex25') for w in ('S1', 'S2')) + '.\n')
    A('Ledger rows a year: ' + '; '.join(f"{k}: blend {f(c['orders']['blend_yr'], 1)} vs V7ns {f(c['orders']['v7ns_yr'], 1)}" for k, c in R43['cells'].items()) + '.\n')
    # ---------------- B4.4
    A('## B4.4 books_crypto-H11V: a price-only value input for V7ns\'s reduced mode\n')
    G44 = R44['gate']
    A('**Outcome-free gate (first).** Spearman rho of each arm\'s percentile with the MVRV percentile, 2014-01-01..2026-05-23: ' + '; '.join(f"{k} {f(v['spearman_rho'], 3)} ({v['n']} days) -> {'runs' if v['gate_ok'] else 'not run'}" for k, v in G44.items()) + '.\n')
    A('Quarterly power-law exponent path (origin 2009-01-03), 2014-2026: ' + ', '.join(f"{r['quarter'][:7]} {f(r['exponent'], 3)}" for r in G44['PL']['path']) + '.\n')
    A('Origin 2010-01-03 (PL+1y): ' + ', '.join(f"{r['quarter'][:7]} {f(r['exponent'], 3)}" for r in G44['PL+1y']['path'][::4]) + ' (every fourth quarter).\n')
    A('C9b-Mayer (the live reduced mode) against full V7ns (C0), 85 USD cex0:\n')
    A('| window | CAGR C0 / Mayer | gap (pts) | Sharpe C0 / Mayer | MaxDD C0 / Mayer | corr(target Mayer, C0) |'); A('|---|---|---|---|---|---|')
    for w, x in R44['gaps'].items(): A(f"| {w} | {f(x['C0']['cagr'], 1)} / {f(x['Mayer']['cagr'], 1)} | {f(x['gap_cagr'], 2)} | {f(x['C0']['sharpe'])} / {f(x['Mayer']['sharpe'])} | {f(x['C0']['maxdd'], 1)} / {f(x['Mayer']['maxdd'], 1)} | {f(x['corr_target_mayer'], 3)} |")
    A(f"\nNo gap to recover (gap < 1 point in both S1 and S2): {R44['no_gap']}.\n")
    A('| arm | window | CAGR | MaxDD | Sharpe | gap to C0 CAGR / Sharpe / MaxDD | recovery of Mayer\'s gap | corr(target, C0) | mean daily log diff vs Mayer (pts/yr) | t | p | failed conditions |'); A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for nm in ('PL', 'VWAP', 'PL+1y'):
        a = f'B4.4-{nm}'; c = R44['arms'][a]
        if 'S1' not in c: A(f"| {a} | - | {c.get('status')} | | | | | | | | | |"); continue
        for w in ('S1', 'S2', 'S3'):
            x = c[w]; fc = [k for k, y in x['cond'].items() if not y]
            A(f"| {a} | {w}{' (kill-only)' if w == 'S3' else ''} | {f(x['arm']['cagr'], 1)} | {f(x['arm']['maxdd'], 1)} | {f(x['arm']['sharpe'])} | {f(x['gap_to_c0']['cagr'], 2)} / {f(x['gap_to_c0']['sharpe'], 3)} / {f(x['gap_to_c0']['maxdd'], 1)} | {f(x['recovery'], 2)} | {f(x['corr_target_c0'], 3)} | {f(x['meanlog']['est'] * 365 * 100, 2)} | {f(x['meanlog']['t'])} | {f(x['meanlog']['p'], 4)} | {', '.join(fc) if w != 'S3' else cd_txt} |")
    if f2:
        b = f2['B44_band_audit']; bd = b['bands']; e0 = b['e0']; rt = b['returns']
        A('\n**Input audit (fix round 2, outcome-free; percentiles recomputed on prices cut at 2025-12-08, targets from the registered runs\' cached inputs).** The frozen rule uses the value percentile only through its bands: below 0.10 the target is raised to at least 0.75, above 0.90 it is cut to at most 0.5. Days in the bands:\n')
        A('| percentile | S1 days < 0.10 / > 0.90 | S1 range | S2 days < 0.10 / > 0.90 | S2 range |'); A('|---|---|---|---|---|')
        for nm in ('PL', 'PL+1y', 'VWAP', 'Mayer'):
            x1, x2 = bd[f'{nm}|S1'], bd[f'{nm}|S2']
            A(f"| {nm}{' (C9b-Mayer, the live reduced mode)' if nm == 'Mayer' else ''} | {x1['below_010']} / {x1['above_090']} of {x1['days']} | {f(x1['min'], 3)}-{f(x1['max'], 3)} | {x2['below_010']} / {x2['above_090']} of {x2['days']} | {f(x2['min'], 3)}-{f(x2['max'], 3)} |")
        A(f"\n**In S2 no price-only percentile enters a band, so none of the three arms uses its input in S2.** Their daily targets are identical on all {e0['PL vs VWAP|S2']['days']} S2 days (max abs difference {f(e0['PL vs VWAP|S2']['max_abs'], 1)}) and equal C9b with no value override; they differ from C9b-Mayer's target on {e0['PL vs Mayer|S2']['days_differ']} S2 days, every one a day with Mayer's percentile below 0.10 (2022). Each arm's S2 'recovery' (PL {f(R44['arms']['B4.4-PL']['S2']['recovery'], 2)}, VWAP {f(R44['arms']['B4.4-VWAP']['S2']['recovery'], 2)}, PL+1y {f(R44['arms']['B4.4-PL+1y']['S2']['recovery'], 2)}) therefore measures dropping Mayer's value override in the 2022 bear market, not a power-law or VWAP signal. The arms' S2 numbers still differ because the engine state carried in from S1 differs (the paths start 2014-01-01): VWAP's S2 daily returns equal Mayer's after {rt['VWAP vs Mayer|S2']['last']}, while PL's differ from VWAP's on {rt['PL vs VWAP|S2']['days_differ']} S2 days through {rt['PL vs VWAP|S2']['last']}; PL's and PL+1y's are identical in S2. In S1 the inputs do act: PL's target differs from Mayer's on {e0['PL vs Mayer|S1']['days_differ']} days, VWAP's on {e0['VWAP vs Mayer|S1']['days_differ']}, and the two PL origins differ in band status on {b['band_status_differs']['PL vs PL+1y|S1']} days (in target on {e0['PL vs PL+1y|S1']['days_differ']}). The verdicts do not change: every arm fails t >= 3.8 in both windows.\n")
    FF = o['FF']
    A('\nF-FALLBACK: Holm over PL and VWAP on the one-sided bootstrap p of the mean log-return difference (largest over S1, S2): ' + '; '.join(f"{a} p {f(x['p'], 4)}, Holm {f(x['holm'], 4)}, DSR {f(g(x, 'dsr', 'dsr'), 3)}" for a, x in FF['arms'].items()) + f"; DSR N = {FF['dsr_N']['N']}. {fdr_txt}.\n")
    # ---------------- B4.5
    A('## B4.5 methodology-H6: the core claim with dependence-robust tests (descriptive)\n')
    A('**(1) Ledoit-Wolf studentized bootstrap of Delta-Sharpe (core - hold)**, 5,000 draws:\n')
    A('| core | fee | window | Sharpe core / hold | Delta-Sharpe | LW statistic | p one-sided | p two-sided | p <= 0.05 survives |'); A('|---|---|---|---|---|---|---|---|---|')
    for k, x in R45['p1'].items():
        c, ex, w = k.split('|'); A(f"| {c} | {ex} | {'2014-01-01..2025-12-08' if w == 'S12' else 'S3 (reported)'} | {f(x['sharpe_core'], 3)} / {f(x['sharpe_hold'], 3)} | {f(x['diff_ann'], 3)} | {f(x['stat'])} | {f(x['p_one'], 4)} | {f(x['p_two'], 4)} | {x['survives_5pct']} |")
    if f2:
        LW = f2['LW']; bl = ('registered rule (floor 5)', 'block 10 (2.8 floor)', 'block 20', 'block 40')
        A('\nBlock sensitivity (fix round 2, item 9; 2 counted variant trials): lib\'s Ledoit-Wolf test floors the block at 5 (Politis-White gave a shorter block, so 5 was used), while 2.8\'s bootstrap rule floors it at 10. p one-sided (cex0, 2014-01-01..2025-12-08) at blocks 5 (registered, reproduced exactly) / 10 / 20 / 40: ' +
          '; '.join(f"{c} " + ' / '.join(f(LW[c][k]['p_one'], 4) for k in bl) + f" (LW statistic at block 10 {f(LW[c]['block 10 (2.8 floor)']['stat'], 2)})" for c in ('V7ns', 'C9b')) +
          f". Without the engine's start-day row (2014-01-01: core 0, hold {f(LW['V7ns']['start_row']['hold'] * 100, 1)}%): dSharpe V7ns {f(LW['V7ns']['registered rule, start-day row dropped']['diff_ann'], 3)} (p {f(LW['V7ns']['registered rule, start-day row dropped']['p_one'], 4)}; block 10: {f(LW['V7ns']['block 10, start-day row dropped']['p_one'], 4)}), C9b-Mayer {f(LW['C9b']['registered rule, start-day row dropped']['diff_ann'], 3)} (p {f(LW['C9b']['registered rule, start-day row dropped']['p_one'], 4)}; block 10: {f(LW['C9b']['block 10, start-day row dropped']['p_one'], 4)}). The conclusion does not depend on either choice.")
    p2 = R45['p2']
    A(f"\n**(2) Hansen SPA** of {len(p2['members'])} cores against hold (daily log-return difference, cex0, 85 USD, {p2['n']} days): consistent p **{f(p2['spa_p'], 4)}** (lower {f(p2['p_lower'], 4)}, upper {f(p2['p_upper'], 4)}). Members: {', '.join(p2['members'])}.\n")
    p3 = R45['p3']
    A(f"**(3) Model Confidence Set** (90%, T_max, loss -log(1 + r)) over {len(p3['members'])} members: included {', '.join(p3['included'])}. Excludes hold: **{p3['excludes_hold']}**; contains V7ns {p3['contains']['V7ns']}, C9b-Mayer {p3['contains']['C9b']}, the ensemble {p3['contains']['ensemble']}. Merged exact duplicates: " +
      (', '.join(f'{k} = {v}' for k, v in R45['merged_duplicates'].items()) or 'none') + f". vol_core specs reproducible with lib: {len(R45['volcore_reproducible'])}; not reproducible: {', '.join(R45['volcore_not_reproducible'])}.\n")
    p4 = R45['p4']
    A(f"**(4) Masters permutation** ({p4['V7ns']['n']} permutations of the engine days 2014-01-01..2025-12-08; inputs rebuilt and both cores rerun on each; cex0, 85 USD): " +
      '; '.join(f"{c}: real Delta-Sharpe {f(x['real'], 3)} (CAGR {f(x['real_cagr'], 1)}%), null mean {f(x['perm_mean'], 3)} (SD {f(x['perm_sd'], 3)}, 95th pct {f(x['perm_p95'], 3)}; null mean CAGR {f(x['perm_cagr_mean'], 1)}%), **p {f(x['p'], 4)}**" for c, x in p4.items()) +
      '. Identity check (the pipeline on the unpermuted path vs the engine path, max relative difference of daily values): ' + ', '.join(f'{k} {v:.1e}' for k, v in R45['p4_identity_check_max_rel_diff'].items()) + '.\n')
    if f2:
        sd = f2['start_day']; pc = sd['perm_constant_hold']
        A(f"Start-day artifact (fix round 2, item 8): the pipeline's pct_change drops each path's first window day, so the null's hold Sharpe varies across permutations ({f(sd['perm_hold_sharpe']['min'], 3)}-{f(sd['perm_hold_sharpe']['max'], 3)}, SD {f(sd['perm_hold_sharpe']['sd'], 4)}; identity path {f(sd['identity_hold_sharpe_from_2014_01_02'], 3)}) instead of being constant. With the hold Sharpe held at the identity value the exceedances are unchanged ({pc['V7ns']['exceed_constant_hold']} and {pc['C9b']['exceed_constant_hold']} of {sd['perm_hold_sharpe']['n']}; p {f(pc['V7ns']['p_constant_hold'], 4)} / {f(pc['C9b']['p_constant_hold'], 4)}; null 95th percentile {f(pc['V7ns']['null_p95_constant_hold'], 3)} / {f(pc['C9b']['null_p95_constant_hold'], 3)}).\n")
    A('**(5) Random timing** (10,000 paths permuting the runs of constant core target; position = the target in force, applied to the engine-close returns):\n')
    A('| core | fee | timing Sharpe (own target path) | percentile | > 97.5 | random mean / 97.5th pct | runs | mean exposure | engine Sharpe |'); A('|---|---|---|---|---|---|---|---|---|')
    for k, x in R45['p5'].items():
        c, ex = k.split('|'); A(f"| {c} | {ex} | {f(x['real_sharpe'], 3)} | {f(x['pct'], 1)} | {x['above_975']} | {f(x['sims_mean'], 3)} / {f(x['sims_p975'], 3)} | {x['runs']} | {f(x['mean_exposure'], 3)} | {f(x['engine_sharpe'], 3)} |")
    A('\n**(6) Backcast S0** (cex25, engine from 2011-08-19; the ML part of the target is active from 2011-10-01, A2b):\n')
    A('| core | days | Sharpe core / hold / ensemble | Delta vs hold (sign) | Delta vs ensemble (sign) |'); A('|---|---|---|---|---|')
    for c, x in R45['p6'].items(): A(f"| {c} | {x['n']} ({x['first']}..{x['last']}) | {f(x['sharpe_core'], 3)} / {f(x['sharpe_hold'], 3)} / {f(x['sharpe_ensemble'], 3)} | {f(x['d_vs_hold'], 3)} ({'+' if x['d_vs_hold'] > 0 else '-'}) | {f(x['d_vs_ensemble'], 3)} ({'+' if x['d_vs_ensemble'] > 0 else '-'}) |")
    A('\nS3 (reported, kill-only reading, ' + cd_txt + '): ' + '; '.join(f"{c}: Sharpe {f(x['sharpe_core'], 3)} vs hold {f(x['sharpe_hold'], 3)}" for c, x in R45['s3'].items()) + '.\n')
    for c in ('V7ns', 'C9b'):
        p1x = R45['p1'][f'{c}|cex0|S12']; p4x = R45['p4'][c]
        ok = p1x['p_one'] <= .05 and p4x['p'] <= .05
        A(f"- **{c} ({'V7ns' if c == 'V7ns' else 'C9b-Mayer, the live reduced mode'}):** " + ("'this core beats hold' survives the dependence-robust tests at 5% ((1) and (4) both p <= 0.05)." if ok else f"'this core beats hold' is **not established at 5%** with dependence-robust tests ((1) p one-sided {f(p1x['p_one'], 4)}, (4) p {f(p4x['p'], 4)})."))
    A('')
    # ---------------- family tests
    A('## Family tests\n')
    FR = o['FR']
    A(f"**F-RISK** (complete: B3.2-M0 from B3's files, B4.1-A, -B, -C, B4.3; B3.2-Mstar was not run) ({fdr_txt}). Its first window, labelled S1 below, is the union of each member's first window (2.8): 2018-01-01..2021-12-31 for B3.2-M0, B4.1-B and -C, 2014-01-01..2021-12-31 for B4.3; arm A has none.\n")
    for w in ('S1', 'S2'):
        x = FR['windows'][w]; A(f"- {w}: {len(x['cells'])} cells on {x['days']} days ({x['first']}..{x['last']}); SPA consistent p {f(x['spa']['p'], 4)} (lower {f(x['spa']['p_lower'], 4)}, upper {f(x['spa']['p_upper'], 4)}){' [' + x['spa']['corrected'] + ']' if x['spa'].get('corrected') else ''}; gate p < 0.10: {'yes' if x['spa']['p'] < .10 else 'no'}.")
    A('\n| arm | p (IUT) per window | p (largest) | Holm (5 arms) | SPA gate in its windows | family status | DSR (S2 cells) | DSR >= 0.95 |'); A('|---|---|---|---|---|---|---|---|')
    for a, x in FR['arms'].items(): A(f"| {a} | {', '.join(f'{w} {f(p, 4)}' for w, p in x['p_iut'].items())} | {f(x['p'], 4)} | {f(x['holm'], 4)} | {x['spa_ok']} | {x['status']} | {'; '.join(f'{k.split(chr(124), 1)[1]} {f(v[chr(100) + chr(115) + chr(114)], 3)}' for k, v in x['dsr'].items())} | {x['dsr_ok']} |")
    A(f"\nPBO (CSCV, 16 blocks, S2, money-family d_t): {f(FR['pbo'].get('pbo'), 3)} over {FR['pbo'].get('cells')} cells. DSR N = {FR['dsr_N']['N']} (planned {FR['dsr_N']['planned']}; register + BACKFILL {FR['dsr_N']['register_plus_backfill']}).\n")
    A('StepM (cross-check): ' + ' | '.join(f"{w}: " + '; '.join(f"{n} t {f(s['t'])} p {f(s['p_adj'], 4)}" for n, s in FR['windows'][w]['stepm'].items()) for w in ('S1', 'S2')) + '\n')
    FS = o['FS']
    if f2:
        U = f2['FS_union']; val = U['validation']
        A(f"**F-SLEEVE** (complete: B8.2's guard was not run (gated; out/B8/RESULTS_B8.md), so the run members are final: B3's 11 arms and B4.2's (e) and (off); Holm among them is the final Holm) ({fdr_txt}).\n")
        A(f"Gate per PREREG 2.8, on the union of the members' days (fix round 2, D-B4-13; B3's 22 cells rebuilt from out/B3, B4.2's 3 from out/B4/b42_daily.csv; each part reproduces its own published gate exactly in p, T within {max(max(v['B3_cells_vs_B3_fix1']['abs_T'], v['B42_cells_vs_B4_fix1']['abs_T']) for v in val.values()):.0e}; B4's family seed):")
        for w in ('S1', 'S2'):
            x = U['windows'][w]; A(f"- {w}: {len(x['cells'])} cells on {x['days']} days ({x['first']}..{x['last']}); SPA consistent p **{f(x['spa']['p'], 4)}** (lower {f(x['spa']['p_lower'], 4)}, upper {f(x['spa']['p_upper'], 4)}; T {f(x['spa']['T'], 2)}){' [' + x['spa']['corrected'] + ']' if x['spa'].get('corrected') else ''}; gate p < 0.10: {'yes' if x['spa']['p'] < .10 else 'no'}.")
        A("\nAs registered (superseded: B4.2's 3 cells only, not the union): " + '; '.join(f"{w}: SPA p {f(FS['windows'][w]['spa']['p'], 4)}{' [' + FS['windows'][w]['spa']['corrected'] + ']' if FS['windows'][w]['spa'].get('corrected') else ''}" for w in ('S1', 'S2')) + '.\n')
        A('| arm | p (IUT) S1 / S2 | Holm among the run arms (final) | Bonferroni over 16 planned (registered upper bound) | SPA gate: union (fix round 2) / B4.2 only (registered) | family status | DSR (S2 cells) | DSR >= 0.95 |'); A('|---|---|---|---|---|---|---|---|')
        for a, x in FS['arms'].items(): A(f"| {a} | {f(x['p_iut']['S1'], 4)} / {f(x['p_iut']['S2'], 4)} | {f(x['holm_lower'], 4)} | {f(x['bonf_upper'], 4)} | {U['arms'][a]['spa_ok_union']} / {x['spa_ok']} | {U['arms'][a]['status']} | {'; '.join(f'{k.split(chr(124), 1)[1]} {f(v[chr(100) + chr(115) + chr(114)], 3)}' for k, v in x['dsr'].items())} | {x['dsr_ok']} |")
        A(f"\nPBO (CSCV, 16 blocks, S2) over {g(FS, 'pbo', 'cells')} F-SLEEVE cells (B3's 22 rebuilt from out/B3 and B4.2's): {f(g(FS, 'pbo', 'pbo'), 3)}. DSR N = {FS['dsr_N']['N']}. StepM on the union (cross-check; t, adjusted p): " +
          ' | '.join(f"{w}: " + '; '.join(f"{n} {f(s_['t'])} / {f(s_['p_adj'], 4)}" for n, s_ in U['windows'][w]['stepm'].items()) for w in ('S1', 'S2')) + '. Every B3 member was already \'not met\' by Holm in B3 (out/B3/B3_fix1.json), so the union gate changes no status in the family.\n')
    else:
        A(f"**F-SLEEVE** (partial: B8.2's guard has not run; {FS['note']}) ({fdr_txt}).\n")
        for w in ('S1', 'S2'):
            x = FS['windows'][w]; A(f"- {w}: B4.2's {len(x['cells'])} cells on {x['days']} days; SPA consistent p {f(x['spa']['p'], 4)}{' [' + x['spa']['corrected'] + ']' if x['spa'].get('corrected') else ''}; gate p < 0.10: {'yes' if x['spa']['p'] < .10 else 'no'}.")
        A('\n| arm | p (IUT) S1 / S2 | Holm among the run arms (lower bound) | Bonferroni over 16 planned (upper bound) | SPA gate | family status | DSR (S2 cells) | DSR >= 0.95 |'); A('|---|---|---|---|---|---|---|---|')
        for a, x in FS['arms'].items(): A(f"| {a} | {f(x['p_iut']['S1'], 4)} / {f(x['p_iut']['S2'], 4)} | {f(x['holm_lower'], 4)} | {f(x['bonf_upper'], 4)} | {x['spa_ok']} | {x['status']} | {'; '.join(f'{k.split(chr(124), 1)[1]} {f(v[chr(100) + chr(115) + chr(114)], 3)}' for k, v in x['dsr'].items())} | {x['dsr_ok']} |")
        A(f"\nPBO (CSCV, 16 blocks, S2) over {g(FS, 'pbo', 'cells')} F-SLEEVE cells (B3's 22 rebuilt from out/B3 and B4.2's): {f(g(FS, 'pbo', 'pbo'), 3)}. DSR N = {FS['dsr_N']['N']}. StepM (cross-check): " +
          ' | '.join(f"{w}: " + '; '.join(f"{n} t {f(s['t'])} p {f(s['p_adj'], 4)}" for n, s in FS['windows'][w]['stepm'].items()) for w in ('S1', 'S2')) + '\n')
    A(f"**F-FALLBACK**: see B4.4. **F-CORECLAIM**: descriptive (no alpha, no family gate).\n")
    # ---------------- S3, consequences
    A('## S3 (kill-only) and contamination\n')
    A(f"S3 = 2025-12-09..2026-12-08 (B4.4: 2025-12-09..2026-05-23) is in-sample for every question (opened more than 10 times); B4 read it and counted one vault_open. Every S3 number above is kill-only and printed beside the {cd_txt}. The S3 kill applies only to arms whose S1 and S2 rules were met.\n")
    A('## Consequences (2.12)\n')
    for a in ('B4.1-A', 'B4.1-B', 'B4.1-C'):
        A(f"- **{a} {V[a]['status']}:** " + ('the shadow family v7k is created (descriptive-shadow: forward vault only).' if V[a]['status'] == 'passed' else '"how much to bet" has no tested rule; the owner\'s card shows the f range across priors (B4.1 diagnostic).'))
    A(f"- **B4.2-b:** {V['B4.2-b']['status']}. " + ('The coded limits stay as they are; the account-level audit numbers go to the owner\'s risk card.' if V['B4.2-b']['keep'] else 'Whether (e) is proposed depends on B4.2-e below.'))
    A(f"- **B4.2-e {V['B4.2-e']['status']}; B4.2-off {V['B4.2-off']['status']}:** " + ('neither criterion met: the coded limits stay and the audit numbers go to the owner\'s risk card (the account-level table, core + sleeve + parked cash, with the firing counts and paused days; the sleeve-level cost and MaxDD-cut columns are definition-dependent and are not for the card).' if V['B4.2-e']['status'] != 'passed' and V['B4.2-off']['status'] != 'passed' else 'a pass of a descriptive-shadow arm creates only a forward shadow record, never a live change or an owner proposal.') + ' The authority freeze (3) is unchanged by any outcome.')
    A(f"- **B4.3 {V['B4.3']['status']}:** " + ('shadow family v7b in the loop (descriptive-shadow).' if V['B4.3']['status'] == 'passed' else 'recorded as an observation record of the core-shape blend family beside C8; adopting a blend stays an owner risk-preference decision.'))
    A(f"- **B4.4:** " + ('the arm is shadowed as the candidate reduced-mode fallback (descriptive-shadow).' if any(V[a]['status'] == 'passed' for a in ('B4.4-PL', 'B4.4-VWAP')) else 'the Mayer fallback stays.'))
    A('- **B4.5 (descriptive):** the numbers go into the owner\'s goal card and the report; no trading change.')
    A('- No result of B4 creates a guard default or an owner proposal.\n')
    A('## Observations (descriptive; they decide nothing)\n')
    c41 = R41['arms']['B4.1-A']['S2']
    A(f"- **B4.1.** V7ns's own Kelly fraction is large (mu / sigma^2 between {f(min(r['f'] for r in R41['caps_BC']), 2)} and {f(max(r['f'] for r in R41['caps_BC']), 2)} on the expanding windows), so the walk-forward half-Kelly cap B binds only in 2017 ({f(R41['caps_BC'][0]['cap_B'], 3)}) and 2019-2020 (about 0.9) and the full-Kelly cap C only in 2017; from 2021 both are 1 and B and C equal V7ns in S2. Arm A's Harvey-Liu cap ({f(R41['cap_A']['cap'], 3)}) is almost the fixed 0.75 x V7ns: it cuts S2's daily CVaR 5% by {f(c41['dcvar']['est'] * 100, 2)} points (t {f(c41['dcvar']['t'], 2)}) but costs {f(c41['b']['cagr'] - c41['a']['cagr'], 1)} CAGR points, against the 1-point margin, and its Calmar equals the fixed-fraction line's. A risk cut bought by scaling exposure costs return roughly in proportion; the Kelly diagnostic puts half-Kelly at about 0.9 under the Harvey-Liu and haircut priors and 0.23 under Carver's planning SR.")
    d0 = R42['decision']['85|f0']
    A(f"- **B4.2.** At 85 USD the coded day limit (5% of the 85 USD equity at switch-on, 4.25 USD) becomes tight as the sleeve grows, so (b) fires {f(d0['b']['S1']['firings_yr'], 1)} / {f(d0['b']['S2']['firings_yr'], 1)} times a year in S1 / S2 and the route is paused on {R42['cells']['85|f0']['S2']['stats']['b']['paused_days']} of S2's 1,438 days; refreshed daily with the current equity (as the code does) it fires {f(d0['b_refresh']['S1']['firings_yr'], 1)} / {f(d0['b_refresh']['S2']['firings_yr'], 1)} times a year. The limits do not cut the ladder's drawdown under any definition, because a pause never sells an open lot. Turning the sleeve off (off) raises the account's CAGR in S1 ({f(R42['cells']['85|f0']['S1']['cmp']['off_vs_b']['a']['cagr'], 1)} vs {f(R42['cells']['85|f0']['S1']['cmp']['off_vs_b']['b']['cagr'], 1)}) but worsens its CVaR 5% (t {f(R42['cells']['85|f0']['S1']['cmp']['off_vs_b']['dcvar']['t'], 2)}): the half of the account in the sleeve holds idle cash much of the time. The crash-buy shadow under the same limits stops for good once its drawdown passes 20%: a paused sleeve cannot trade, so its index cannot recover (0 trades in S2).")
    c3s2 = R43['cells']['85|cex0']['S2']
    A(f"- **B4.3.** The Zarattini Combo reimplementation matches the paper (Sharpe {f(R43['fidelity']['sharpe'], 2)} vs 1.58, MaxDD {f(R43['fidelity']['maxdd'], 1)}% vs -19%). The blend lowers daily CVaR in both windows (t {f(R43['cells']['85|cex0']['S1']['dcvar']['t'], 2)} and {f(c3s2['dcvar']['t'], 2)}, below 3.8) but its MaxDD gain is {f(R43['cells']['85|cex0']['S1']['a']['maxdd'] - R43['cells']['85|cex0']['S1']['b']['maxdd'], 1)} points in S1 and {f(c3s2['a']['maxdd'] - c3s2['b']['maxdd'], 1)} in S2 (bar 8), it gives up {f(c3s2['b']['cagr'] - c3s2['a']['cagr'], 1)} CAGR points in S2, and it trades about 2.7 times as often. The rebuilt blend family's PBO ({f(g(R43, 'family_pbo', 'pbo'), 3)}) repeats the core-shape gate's 0.66-0.78: which shape looks best in-sample does not carry over.")
    gp = R44['gaps']
    A(f"- **B4.4.** The live reduced mode (C9b-Mayer) beat full V7ns in S1 (CAGR {f(gp['S1']['Mayer']['cagr'], 1)} vs {f(gp['S1']['C0']['cagr'], 1)}) and trailed it by {f(gp['S2']['gap_cagr'], 1)} points in S2 and {f(gp['S3']['gap_cagr'], 1)} in S3 (kill-only). PL and VWAP appear to close most of S2's gap (recovery {f(R44['arms']['B4.4-PL']['S2']['recovery'], 2)} and {f(R44['arms']['B4.4-VWAP']['S2']['recovery'], 2)}) but trail Mayer in S1 and S3, and their mean daily log-return gains are far from the money-claim bar (t {f(R44['arms']['B4.4-PL']['S2']['meanlog']['t'], 2)} and {f(R44['arms']['B4.4-VWAP']['S2']['meanlog']['t'], 2)} in S2, bar 3.8). The power law's exponent drifted from about 6.5 (2014) to 5.6 (2026) and depends on the origin (about 4.1-4.5 from 2010-01-03), as Baquero-Menezes warn." + (" **Caveat (fix round 2):** in S2 neither price-only percentile ever reaches the 0.10 / 0.90 bands (PL at most " + f(f2['B44_band_audit']['bands']['PL|S2']['max'], 3) + ", VWAP at most " + f(f2['B44_band_audit']['bands']['VWAP|S2']['max'], 3) + "), so in S2 every arm is C9b with no value override: the S2 'recovery' measures dropping Mayer's override in the 2022 bear market (Mayer's percentile was below 0.10 on " + str(f2['B44_band_audit']['bands']['Mayer|S2']['below_010']) + " S2 days), not a power-law or VWAP signal, and PL's and VWAP's S2 numbers differ only through the engine state carried in from S1." if f2 else ''))
    A(f"- **B4.5.** Both cores beat hold on Sharpe under the dependence-robust tests (Ledoit-Wolf p one-sided {f(R45['p1']['V7ns|cex0|S12']['p_one'], 4)} / {f(R45['p1']['C9b|cex0|S12']['p_one'], 4)}, permutation p {f(R45['p4']['V7ns']['p'], 4)} / {f(R45['p4']['C9b']['p'], 4)}; their timing beats every or almost every random-timed path), so 'the core beats hold' on risk-adjusted terms survives. On mean log growth it does not: the SPA of every core against hold has p {f(R45['p2']['spa_p'], 3)} and the 90% MCS keeps hold. The core's edge over hold is in Sharpe (lower risk at similar growth), not in statistically separable growth. In S0 at 0.25% both cores beat hold; V7ns trailed the trend ensemble there and C9b-Mayer did not.")
    A('')
    A('## Deviations and interpretations (2.14)\n')
    A('The choices below were fixed in b4_core.py\'s docstring before the registered run (the full text is there); each is a reading where the PREREG is silent or a departure from its letter:\n')
    doc = doc_deviations()
    for tag in ('INPUTS FROM EARLIER BATCHES', 'GENERAL (D-B4-1)', 'B4.1 (D-B4-2)', 'B4.2 (D-B4-3)', 'B4.3 (D-B4-4)', 'B4.4 (D-B4-5)', 'B4.5 (D-B4-6)', 'FAMILY TESTS (D-B4-7)'):
        i = doc.find(tag)
        if i < 0: continue
        j = min([doc.find(t, i + 5) for t in ('\nB4.', '\nFAMILY', '\nGENERAL', '\nINPUTS') if doc.find(t, i + 5) > 0] + [len(doc)])
        A('- **' + tag + '.** ' + ' '.join(doc[i + len(tag):j].replace('\n', ' ').split()).lstrip('. '))
    for d in (o.get('deviations_run', []) or []) + RUN_DEVIATIONS: A('- ' + d)
    A('')
    A('## Trial records (2.9)\n')
    ts = o.get('trial_status', {})
    A('| trial | family | status | sr (t) | n | key (first 16) |'); A('|---|---|---|---|---|---|')
    fam = {}
    for a, x in ts.items(): A(f"| {a} | {next((t[3] for t in TRIALS if t[0] == a), '')} | {x['status']} | {f(x.get('sr'))} | {x.get('n', '')} | {str(x.get('key', ''))[:16]} |")
    if fx:
        for a, x in fx['trial_status'].items(): A(f"| {a} (fix round 1 rerun, variant) | {next((t[3] for t in TRIALS if t[0] == a), '')} | {x['status']} | {f(x.get('sr'))} | {x.get('n', '')} | {str(x.get('key', ''))[:16]} |")
    if f2:
        for a, x in f2['trial_status'].items(): A(f"| {a} (fix round 2 sensitivity: Ledoit-Wolf at blocks 10, 20, 40 and without the start-day row; variant) | {next((t[3] for t in TRIALS if t[0] == a), '')} | {x['status']} (descriptive) | {f(x.get('sr'))} | {x.get('n', '')} | {str(x.get('key', ''))[:16]} |")
    A(f"\nPlus the infrastructure key {str(o.get('key_infra', ''))[:16]} (family 'infrastructure', not a hypothesis test) and two vault_open lines (vault_2025: the registered run and fix round 1; fix round 2 computed nothing after 2025-12-08 and counted none). Each trial has a 'registered' line, a 'ran' line and, where it has a verdict, a 'passed' / 'failed' line (or 'archived' for a trial not run), all under its own key (trials.count counts each once).\n")
    A('## Files\n')
    A('- research_V0.11/b4_core.py (the registered run; one docstring sentence reworded in fix round 2, code unchanged), b4_fix1.py (fix round 1), b4_fix2.py (fix round 2), b4_posthoc.py (post-hoc descriptive sensitivity), b4_report.py (this file)')
    A('- out/B4/B4_fix2.json (fix round 2: B4.4 input audit, the F-SLEEVE union gate with its reproduction checks, the start-day checks, the Ledoit-Wolf block sensitivity)')
    A('- out/B4/B4_fix1.json, b42_daily_fix1.csv (fix round 1: B4.2 with the sleeve-money metrics, the leaf comparison with the registered run); out/B4/B4_posthoc.json')
    A('- out/B4/B4.json (every number above), RESULTS_B4.md, run_log.txt; daily series: b41_daily_returns.csv, b41_multipliers.csv, b42_daily.csv, b43_daily_returns.csv, b43_family_daily_returns.csv, b43_exposures.csv, b44_daily_returns.csv, b45_permutations.csv')
    A('- out/trials.jsonl (appended), out/downloads.jsonl (appended only if a 2.11 cross-asset check ran)')
    txt = '\n'.join(L) + '\n'
    with open(path or os.path.join(OUTD, 'RESULTS_B4.md'), 'w', encoding='utf-8') as fh: fh.write(txt)
    return txt

RUN_DEVIATIONS = [
    "**D-B4-8 lib_stats.spa with an observed statistic of 0 (lib defect, not edited).** Hansen's SPA p-value is P*(T* >= T); lib_stats.spa computes P*(T* > T). When every member is worse than its benchmark, T = 0 and lib's p can be anything between 0 and 1 (in development on synthetic series it returned 0.0 for an all-negative family, which would have read as a passed gate). b4_core.spa_p calls lib's guarded spa and sets the three p-values to 1 when T = 0 (the value of the '>=' definition, since T* >= 0 always); every SPA p in this file came through it, and lib's own p is kept beside it in B4.json ('lib_p'). Found and fixed before the registered run. B3's family gates are not affected in their verdicts (its F-SLEEVE windows had T > 0; its F-RISK S1 window had p 0.537 >= 0.10 either way). Reported for the owner / batch L: lib_stats.spa should use '>='. The adversarial verifier confirmed the defect (fix round 2, item 6); the coordinator or batch L should recheck every other batch's SPA gate with T = 0.",
    "**D-B4-9 Development and pre-run checks.** The simulators and statistics were developed on synthetic series with throw-away registers (b4_core.dev, dev_checks). On real data only inputs were computed before the run: the input-build port (b4_core.build_port) reproduced I['E0'] of V7ns and lib's reduced C9b E0 exactly (max |difference| 0), the quarter flags and the day map; the identity permutation reproduced the 5-minute prices to 1.6e-14 and a random permutation preserved the multiset of daily log returns (2.7e-15); the C9a input build ran once (E0 differs from V7ns's on 1,176 of 5,593 days: an input property) and the value-percentile override of lib_engine.reduced_inputs ran once with the PL percentile (E0 differs from C9b's on 683 days). B4.4's outcome-free gate (Spearman rho of each percentile with the MVRV percentile) was computed in that pre-run check (PL 0.775, PL+1y 0.756, VWAP 0.948: all >= 0.7); the PREREG fixes this gate as outcome-free and first, and the registered run recomputed it. No engine run of an arm, no harvest replay on real bars and no Sharpe, CVaR or permutation statistic on real data was computed before the run. A development-only bug (the C9a/C10 input cache tried to pickle the frozen Prep object) was fixed before the run.",
    "**D-B4-11 Fix round 1 (B4.2 sleeve metrics; a bug that changes results, 2.14).** The registered run measured the sleeve's CAGR, MaxDD and CVaR on the coded rule's time-weighted index (flows out), which compares a paused, fully invested book with a no-pause book carrying idle cash. b4_fix1.py reran all four B4.2 trials as counted variants (registered before anything was computed) with the sleeve's own money (released cash at 0 return); the breach trigger, every account-level number and the family tests are unchanged (leaf comparison in the Verification log). The registered numbers are kept in the B4.2 section, labelled superseded. A post-hoc third definition (parked cash with the core's return) is printed beside them as a descriptive sensitivity (b4_posthoc.py, no simulation, not a trial); the decision is the same under all three. The B4.2 keep-criterion flags of (e) in S2 at 250 and 1,000 USD change with the definition; (e)'s verdict, decided at 85 USD, does not.",
    "**D-B4-12 B4.4 with a negative gap in S1.** C9b-Mayer's CAGR was above C0's in S1, so 'recovers >= 50% of C9b-Mayer's CAGR gap' has no gap to recover there; the S1 recovery condition is recorded as not met (the run's rule: a recovery needs a positive gap). The arms fail on t >= 3.8 in both windows in any reading, so the verdict does not depend on it. 'No gap to recover' (both windows below 1 point) does not apply, because S2's gap is 16.5 points.",
    "**D-B4-13 F-SLEEVE's SPA and StepM on the union of the family (fix round 2; a departure from 2.8 corrected).** PREREG 2.8 runs a family's SPA and StepM per window on the union of its members' days. The registered run and fix round 1 ran F-SLEEVE's over B4.2's 3 cells only (stated in the D-B4-3 docstring but not listed as a departure from 2.8); B3's member cells entered only the PBO and DSR. Fix round 2 runs both on the union of B3's 22 cells and B4.2's 3 in S1 and S2 (each part first reproduces its own published gate). The union gate passes in both windows; no status changes, because Holm over the run arms is 1.0 for B4.2-e and B4.2-off and every B3 member was already 'not met' by Holm. B8.2's guard was not run (gated), so the membership is final. Not a new trial (a family test of registered arms).",
    "**D-B4-14 Privacy wording in b4_core.py (fix round 2).** One sentence of b4_core.py's module docstring (printed in D-B4-3) described the live account's allocation; it now cites only the frozen D mode's hshare 0.5. The file's SHA-256 changed; its syntax tree without docstrings is identical to the registered file's (checked by b4_fix2.py), so no code changed. The registered run's code hash in the header is the registered file's.",
    "**D-B4-15 Ledoit-Wolf block floor (fix round 2).** lib_stats.ledoit_wolf_sharpe (batch L) floors its block at 5 days; 2.8's bootstrap rule floors the mean block at 10. B4.5 (1) used lib's rule (block 5). Fix round 2 reports the same test at blocks 10, 20 and 40 as 2 counted variant trials (F-CORECLAIM, descriptive): every one-sided p stays below 0.005. Not edited in lib (batch L's).",
    "**D-B4-16 Engine start-day row (fix round 2, not rerun).** Engine paths that start on 2014-01-01 have a zero return on that day; it is in arm A's S1 sample (n 2922) and in B4.5 (1)'s series (hold +3.1% that day), and B4.5 (4)'s pct_change drops each permuted path's first window day. Checked without rerunning: cap_A is unchanged to 6 decimals, B4.5 (1)'s p one-sided moves by under 0.001, and the permutation exceedance counts are unchanged with the hold Sharpe held constant. Future runs should drop the start-day row.",
    "**D-B4-10 Concurrent register.** Other batches appended lines to out/trials.jsonl while B4 was prepared (873 lines at B4's start against 849 a few hours earlier); every DSR N and arm A's Harvey-Liu N were read from the register at run time as max(the planned count, the register's count + BACKFILL).",
]

TRIALS = []
if __name__ == '__main__':
    sys.path.insert(0, HERE)
    import b4_core as B4
    TRIALS = B4.ARMS
    o = load(sys.argv[1] if len(sys.argv) > 1 else None)
    write(o, path=sys.argv[2] if len(sys.argv) > 2 else None)
    print('written')
