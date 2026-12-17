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

def write(o, extra_dev=None, path=None):
    L = []; A = L.append
    V = o['V']; P = o.get('power', {})
    fdr = json.load(open(os.path.join(HERE, 'out', 'D6', 'program_fdr.json')))
    cd = json.load(open(os.path.join(HERE, 'out', 'D6', 'contamination_discount.json')))
    fdr_txt = f"Program FDR (D6.4, gate as written, Holm primary) {f(fdr['gate_as_written']['FDR'], 3)}, FWER {f(fdr['gate_as_written']['FWER'], 3)} (out/D6/program_fdr.json); D6.4's tighter gate does not apply"
    cd_txt = f"contamination discount (D6.3): an S3 t below {f(cd['best_t_null_q95'])} (NW10 {f(cd['best_t_nw10_null_q95'])}) is consistent with selection noise"
    A('# RESULTS_B4: batch B4, core risk overlays, the sleeve-limit firing audit and the core claim on the V7ns engine (research_V0.11)\n')
    A(f"PREREG.md SHA-256 {o['prereg_sha256']} before the run and {o['prereg_after']} after it (out/prereg.sha256; {'unchanged' if o['prereg_sha256'] == o['prereg_after'] else 'CHANGED'}). "
      f"Run finished {o.get('run_utc')} (UTC), {f(o.get('elapsed_s', 0) / 60, 1)} minutes, one main process (B4.5 (4): 2 worker processes, one thread each). "
      f"Code: b4_core.py (run), b4_report.py (this file); lib.py, lib_stats.py, lib_engine.py of batch L (not edited). Code SHA-256 (first 12 hex): " +
      ', '.join(f'{k} {v[:12]}' for k, v in o.get('code_sha256', {}).items()) + '.\n')
    A(f"Families F-RISK (B4.1, B4.3, with B3.2 from B3's files), F-SLEEVE (B4.2, with B3's arms), F-FALLBACK (B4.4), F-CORECLAIM (B4.5, descriptive). Holm is primary in every family (D6.2), StepM the cross-check; the money families pass an SPA gate first. {fdr_txt}, printed beside every family verdict. B4 makes no crash result, so the crash registry's borderline set (L.1) does not apply here.\n")
    # ---------------- verdict
    A('## Verdict\n')
    A('| arm | hypothesis | label (power table) | power at delta* | own rule met | family | status | key numbers (85 USD, primary configuration) |')
    A('|---|---|---|---|---|---|---|---|')
    R41 = o['R41']; R42 = o['R42']; R43 = o['R43']; R44 = o['R44']; R45 = o['R45']
    hyp = {'B4.1': 'sizing_risk_drawdown-H1', 'B4.2': 'tricks_lore-H7', 'B4.3': 'trend_momentum-H1', 'B4.4': 'books_crypto-H11V', 'B4.5': 'methodology-H6'}
    def key41(a):
        A_ = R41['arms'][a]; ws = ['S2'] if a.endswith('A') else ['S1', 'S2']
        return '; '.join(f"{w}: dCVaR {f(A_[w]['dcvar']['est'] * 100, 3)} pts (t {f(A_[w]['dcvar']['t'])}), CAGR {f(A_[w]['a']['cagr'], 1)} vs {f(A_[w]['b']['cagr'], 1)}, MaxDD {f(A_[w]['a']['maxdd'], 1)} vs {f(A_[w]['b']['maxdd'], 1)}" for w in ws)
    for a in ('B4.1-A', 'B4.1-B', 'B4.1-C'):
        v = V[a]; A(f"| {a} | {hyp['B4.1']} | {v.get('label')} | {f(v.get('power'), 3)} | {'yes' if v.get('own_ok') else 'no'} | {v.get('family')} | **{v['status']}** | {key41(a)} |")
    d85 = R42['decision']['85|f0']
    kb = '; '.join(f"{w}: {f(d85['b'][w]['firings_yr'], 2)} firings/yr, sleeve CAGR cost {f(d85['b'][w]['cagr_cost_pts'], 2)} pts, MaxDD cut {f((d85['b'][w]['maxdd_cut'] or 0) * 100, 1)}%" for w in ('S1', 'S2'))
    A(f"| B4.2-b | {hyp['B4.2']} | {V['B4.2-b'].get('label')} | n/a | - | - | **{V['B4.2-b']['status']}** | {kb} |")
    for a, cm in (('B4.2-e', 'e_vs_none'), ('B4.2-off', 'off_vs_b')):
        v = V[a]; c = R42['cells']['85|f0']
        kn = '; '.join(f"{w}: account dCVaR {f(c[w]['cmp'][cm]['dcvar']['est'] * 100, 3)} pts (t {f(c[w]['cmp'][cm]['dcvar']['t'])}), CAGR {f(c[w]['cmp'][cm]['a']['cagr'], 1)} vs {f(c[w]['cmp'][cm]['b']['cagr'], 1)}" for w in ('S1', 'S2'))
        if a == 'B4.2-e': kn = '; '.join(f"{w}: {f(d85['e'][w]['firings_yr'], 2)} firings/yr, cost {f(d85['e'][w]['cagr_cost_pts'], 2)} pts" for w in ('S1', 'S2')) + '; ' + kn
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
    # ---------------- B4.1
    A('## B4.1 sizing_risk_drawdown-H1: walk-forward shrunk-Kelly cap on the core\n')
    ca = R41['cap_A']
    A(f"Arm A (S1-estimated, frozen from 2022-01-01): V7ns 85 USD cex0, {ca['first']}..2021-12-31 ({ca['n']} daily returns): annualized Sharpe {f(ca['sr_ann'], 3)}, t {f(ca['t'], 2)}; Harvey-Liu (Bonferroni, trials.Trials.haircut) with N = {ca['N']}: p {f(ca['haircut']['p'], 6)} -> adjusted {f(ca['haircut']['p_adj'], 6)}, t_adj {f(ca['haircut']['t_adj'], 3)}; SR_prior {f(ca['sr_prior'], 3)}; sigma {f(ca['sigma_ann'], 3)}; Kelly at the prior {f(ca['kelly_prior'], 3)}; **cap_A = {f(ca['cap'], 3)}**.\n")
    A('Arms B and C (each 1 January, expanding V7ns daily returns from 2014-01-02):\n')
    A('| year | days | mu (daily) | sigma (daily) | f = mu / sigma^2 | daily Sharpe | k* | cap B | cap C |'); A('|---|---|---|---|---|---|---|---|---|')
    for r in R41['caps_BC']: A(f"| {r['year']} | {r['n']} | {f(r['mu'], 5)} | {f(r['sd'], 4)} | {f(r['f'], 3)} | {f(r['S_day'], 4)} | {f(r['kstar'], 3)} | {f(r['cap_B'], 3)} | {f(r['cap_C'], 3)} |")
    A('\nPer window (85 USD, cex0; Delta-CVaR in percentage points of daily CVaR 5%, > 0 = better; t and one-sided p from the paired stationary bootstrap, 5,000 draws). Conditions: maxdd_better, cvar_better, cvar_p, cvar_t (t >= 3.8), cagr_ni (CAGR >= V7ns - 1), calmar_above_line.\n')
    A('| arm | window | CAGR arm / V7ns / v7z / hold | MaxDD arm / V7ns / v7z | CVaR 5% arm / V7ns / v7z | log growth arm / V7ns | time under water % arm / V7ns | dCVaR | t | p | Calmar arm / line | equiv. to removing the range bid | failed conditions |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for a in ('B4.1-A', 'B4.1-B', 'B4.1-C'):
        for w in (['S2', 'S3'] if a.endswith('A') else ['S1', 'S2', 'S3']):
            c = R41['arms'][a][w]; fc = [k for k, x in c['cond'].items() if not x]
            A(f"| {a} | {w}{' (kill-only)' if w == 'S3' else ''} | {f(c['a']['cagr'], 1)} / {f(c['b']['cagr'], 1)} / {f(c['v7z']['cagr'], 1)} / {f(c['hold']['cagr'], 1)} | {f(c['a']['maxdd'], 1)} / {f(c['b']['maxdd'], 1)} / {f(c['v7z']['maxdd'], 1)} | {f(c['a']['cvar5'], 2)} / {f(c['b']['cvar5'], 2)} / {f(c['v7z']['cvar5'], 2)} | {f(c['a']['logg'], 3)} / {f(c['b']['logg'], 3)} | {f(c['a']['uw_share'], 1)} / {f(c['b']['uw_share'], 1)} | {f(c['dcvar']['est'] * 100, 3)} | {f(c['dcvar']['t'])} | {f(c['dcvar']['p'], 4)} | {f(c['a']['calmar'], 3)} / {f(c['calmar_line'], 3)} | {c['equiv_remove_rangebid']} | {', '.join(fc) if w != 'S3' else cd_txt} |")
    A('\nFixed fractions of V7ns (the line): ' + '; '.join(f"{w}: " + ', '.join(f"{k}: CAGR {f(x['cagr'], 1)}, MaxDD {f(x['maxdd'], 1)}, Calmar {f(x['calmar'], 3)}" for k, x in R41['arms']['B4.1-B'][w]['fixed'].items()) for w in ('S1', 'S2')) + '.\n')
    A('The same caps on the v7z engine (share 0; 2.5 literal reading, reported): ' + '; '.join(f"{a} {w}: dCVaR vs v7z {f(R41['arms'][a][w]['on_v7z_engine']['dcvar']['est'] * 100, 3)} pts (t {f(R41['arms'][a][w]['on_v7z_engine']['dcvar']['t'])}), CAGR {f(R41['arms'][a][w]['on_v7z_engine']['a']['cagr'], 1)} vs {f(R41['arms'][a][w]['on_v7z_engine']['b']['cagr'], 1)}" for a in ('B4.1-A', 'B4.1-B', 'B4.1-C') for w in (['S2'] if a.endswith('A') else ['S1', 'S2'])) + '.\n')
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
    A('Decision rule per window (keep a limit if it fires <= 3 times a year and costs <= 1 sleeve CAGR point, or cuts sleeve MaxDD by >= 25%):\n')
    A('| account | fee | policy | window | firings / yr | paused days | sleeve CAGR none / policy | sleeve MaxDD none / policy | sleeve CVaR 5% none / policy | CAGR cost (pts) | MaxDD cut | keep criterion |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for C in ('85', '250', '1000'):
        for fk in ('f0', 'f25'):
            for nm in ('b', 'e', 'b_refresh'):
                for w in ('S1', 'S2'):
                    s = R42['cells'][f'{C}|{fk}'][w]['stats']; dk = R42['decision'][f'{C}|{fk}'][nm][w]
                    A(f"| {C} | {fk} | {nm} | {w} | {f(dk['firings_yr'], 2)} | {s[nm]['paused_days']} | {f(s['none']['sleeve']['cagr'], 1)} / {f(s[nm]['sleeve']['cagr'], 1)} | {f(s['none']['sleeve']['maxdd'], 1)} / {f(s[nm]['sleeve']['maxdd'], 1)} | {f(s['none']['sleeve']['cvar5'], 2)} / {f(s[nm]['sleeve']['cvar5'], 2)} | {f(dk['cagr_cost_pts'], 2)} | {f((dk['maxdd_cut'] or 0) * 100, 1)}% | {'met' if dk['ok'] else 'not met'} |")
    A('\n(b_refresh = (b) with the daily loss limit refreshed daily to 5% of the current account equity, as app/authority.py does: a sensitivity of the same run; the decision uses the PREREG wording, 5% of the equity at switch-on.)\n')
    A('Account level (core + sleeve + released cash; Delta-CVaR in pts, t and p from the paired bootstrap; d_t mean x 1e6 with its fixed-b t):\n')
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
    FF = o['FF']
    A('\nF-FALLBACK: Holm over PL and VWAP on the one-sided bootstrap p of the mean log-return difference (largest over S1, S2): ' + '; '.join(f"{a} p {f(x['p'], 4)}, Holm {f(x['holm'], 4)}, DSR {f(g(x, 'dsr', 'dsr'), 3)}" for a, x in FF['arms'].items()) + f"; DSR N = {FF['dsr_N']['N']}. {fdr_txt}.\n")
    # ---------------- B4.5
    A('## B4.5 methodology-H6: the core claim with dependence-robust tests (descriptive)\n')
    A('**(1) Ledoit-Wolf studentized bootstrap of Delta-Sharpe (core - hold)**, 5,000 draws:\n')
    A('| core | fee | window | Sharpe core / hold | Delta-Sharpe | LW statistic | p one-sided | p two-sided | p <= 0.05 survives |'); A('|---|---|---|---|---|---|---|---|---|')
    for k, x in R45['p1'].items():
        c, ex, w = k.split('|'); A(f"| {c} | {ex} | {'2014-01-01..2025-12-08' if w == 'S12' else 'S3 (reported)'} | {f(x['sharpe_core'], 3)} / {f(x['sharpe_hold'], 3)} | {f(x['diff_ann'], 3)} | {f(x['stat'])} | {f(x['p_one'], 4)} | {f(x['p_two'], 4)} | {x['survives_5pct']} |")
    p2 = R45['p2']
    A(f"\n**(2) Hansen SPA** of {len(p2['members'])} cores against hold (daily log-return difference, cex0, 85 USD, {p2['n']} days): consistent p **{f(p2['spa_p'], 4)}** (lower {f(p2['p_lower'], 4)}, upper {f(p2['p_upper'], 4)}). Members: {', '.join(p2['members'])}.\n")
    p3 = R45['p3']
    A(f"**(3) Model Confidence Set** (90%, T_max, loss -log(1 + r)) over {len(p3['members'])} members: included {', '.join(p3['included'])}. Excludes hold: **{p3['excludes_hold']}**; contains V7ns {p3['contains']['V7ns']}, C9b-Mayer {p3['contains']['C9b']}, the ensemble {p3['contains']['ensemble']}. Merged exact duplicates: " +
      (', '.join(f'{k} = {v}' for k, v in R45['merged_duplicates'].items()) or 'none') + f". vol_core specs reproducible with lib: {len(R45['volcore_reproducible'])}; not reproducible: {', '.join(R45['volcore_not_reproducible'])}.\n")
    p4 = R45['p4']
    A(f"**(4) Masters permutation** ({p4['V7ns']['n']} permutations of the engine days 2014-01-01..2025-12-08; inputs rebuilt and both cores rerun on each; cex0, 85 USD): " +
      '; '.join(f"{c}: real Delta-Sharpe {f(x['real'], 3)} (CAGR {f(x['real_cagr'], 1)}%), null mean {f(x['perm_mean'], 3)} (SD {f(x['perm_sd'], 3)}, 95th pct {f(x['perm_p95'], 3)}; null mean CAGR {f(x['perm_cagr_mean'], 1)}%), **p {f(x['p'], 4)}**" for c, x in p4.items()) +
      '. Identity check (the pipeline on the unpermuted path vs the engine path, max relative difference of daily values): ' + ', '.join(f'{k} {v:.1e}' for k, v in R45['p4_identity_check_max_rel_diff'].items()) + '.\n')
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
    A(f"**F-RISK** (complete: B3.2-M0 from B3's files, B4.1-A, -B, -C, B4.3; B3.2-Mstar was not run) ({fdr_txt}).\n")
    for w in ('S1', 'S2'):
        x = FR['windows'][w]; A(f"- {w}: {len(x['cells'])} cells on {x['days']} days ({x['first']}..{x['last']}); SPA consistent p {f(x['spa']['p'], 4)} (lower {f(x['spa']['p_lower'], 4)}, upper {f(x['spa']['p_upper'], 4)}){' [' + x['spa']['corrected'] + ']' if x['spa'].get('corrected') else ''}; gate p < 0.10: {'yes' if x['spa']['p'] < .10 else 'no'}.")
    A('\n| arm | p (IUT) per window | p (largest) | Holm (5 arms) | SPA gate in its windows | family status | DSR (S2 cells) | DSR >= 0.95 |'); A('|---|---|---|---|---|---|---|---|')
    for a, x in FR['arms'].items(): A(f"| {a} | {', '.join(f'{w} {f(p, 4)}' for w, p in x['p_iut'].items())} | {f(x['p'], 4)} | {f(x['holm'], 4)} | {x['spa_ok']} | {x['status']} | {'; '.join(f'{k.split(chr(124), 1)[1]} {f(v[chr(100) + chr(115) + chr(114)], 3)}' for k, v in x['dsr'].items())} | {x['dsr_ok']} |")
    A(f"\nPBO (CSCV, 16 blocks, S2, money-family d_t): {f(FR['pbo'].get('pbo'), 3)} over {FR['pbo'].get('cells')} cells. DSR N = {FR['dsr_N']['N']} (planned {FR['dsr_N']['planned']}; register + BACKFILL {FR['dsr_N']['register_plus_backfill']}).\n")
    A('StepM (cross-check): ' + ' | '.join(f"{w}: " + '; '.join(f"{n} t {f(s['t'])} p {f(s['p_adj'], 4)}" for n, s in FR['windows'][w]['stepm'].items()) for w in ('S1', 'S2')) + '\n')
    FS = o['FS']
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
    A(f"- **B4.2-b:** {V['B4.2-b']['status']}. " + ('The coded limits stay as they are; the audit numbers go to the owner\'s risk card.' if V['B4.2-b']['keep'] else 'The coded limits do not meet the keep criterion; whether (e) is proposed depends on B4.2-e below.'))
    A(f"- **B4.2-e {V['B4.2-e']['status']}; B4.2-off {V['B4.2-off']['status']}:** " + ('neither criterion met: the coded limits stay and the audit numbers go to the owner\'s risk card.' if V['B4.2-e']['status'] != 'passed' and V['B4.2-off']['status'] != 'passed' else 'a pass of a descriptive-shadow arm creates only a forward shadow record, never a live change or an owner proposal.') + ' The authority freeze (3) is unchanged by any outcome.')
    A(f"- **B4.3 {V['B4.3']['status']}:** " + ('shadow family v7b in the loop (descriptive-shadow).' if V['B4.3']['status'] == 'passed' else 'recorded as an observation record of the core-shape blend family beside C8; adopting a blend stays an owner risk-preference decision.'))
    A(f"- **B4.4:** " + ('the arm is shadowed as the candidate reduced-mode fallback (descriptive-shadow).' if any(V[a]['status'] == 'passed' for a in ('B4.4-PL', 'B4.4-VWAP')) else 'the Mayer fallback stays.'))
    A('- **B4.5 (descriptive):** the numbers go into the owner\'s goal card and the report; no trading change.')
    A('- No result of B4 creates a guard default or an owner proposal.\n')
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
    A(f"\nPlus the infrastructure key {str(o.get('key_infra', ''))[:16]} (family 'infrastructure', not a hypothesis test) and one vault_open (vault_2025). Each trial has a 'registered' line, a 'ran' line and, where it has a verdict, a 'passed' / 'failed' line (or 'archived' for a trial not run), all under its own key (trials.count counts each once).\n")
    A('## Files\n')
    A('- research_V0.11/b4_core.py (run), b4_report.py (this file)')
    A('- out/B4/B4.json (every number above), RESULTS_B4.md, run_log.txt; daily series: b41_daily_returns.csv, b41_multipliers.csv, b42_daily.csv, b43_daily_returns.csv, b43_family_daily_returns.csv, b43_exposures.csv, b44_daily_returns.csv, b45_permutations.csv')
    A('- out/trials.jsonl (appended), out/downloads.jsonl (appended only if a 2.11 cross-asset check ran)')
    txt = '\n'.join(L) + '\n'
    with open(path or os.path.join(OUTD, 'RESULTS_B4.md'), 'w', encoding='utf-8') as fh: fh.write(txt)
    return txt

RUN_DEVIATIONS = [
    "**D-B4-8 lib_stats.spa with an observed statistic of 0 (lib defect, not edited).** Hansen's SPA p-value is P*(T* >= T); lib_stats.spa computes P*(T* > T). When every member is worse than its benchmark, T = 0 and lib's p can be anything between 0 and 1 (in development on synthetic series it returned 0.0 for an all-negative family, which would have read as a passed gate). b4_core.spa_p calls lib's guarded spa and sets the three p-values to 1 when T = 0 (the value of the '>=' definition, since T* >= 0 always); every SPA p in this file came through it, and lib's own p is kept beside it in B4.json ('lib_p'). Found and fixed before the registered run. B3's family gates are not affected in their verdicts (its F-SLEEVE windows had T > 0; its F-RISK S1 window had p 0.537 >= 0.10 either way). Reported for the owner / batch L: lib_stats.spa should use '>='.",
    "**D-B4-9 Development and pre-run checks.** The simulators and statistics were developed on synthetic series with throw-away registers (b4_core.dev, dev_checks). On real data only inputs were computed before the run: the input-build port (b4_core.build_port) reproduced I['E0'] of V7ns and lib's reduced C9b E0 exactly (max |difference| 0), the quarter flags and the day map; the identity permutation reproduced the 5-minute prices to 1.6e-14 and a random permutation preserved the multiset of daily log returns (2.7e-15); the C9a input build ran once (E0 differs from V7ns's on 1,176 of 5,593 days: an input property) and the value-percentile override of lib_engine.reduced_inputs ran once with the PL percentile (E0 differs from C9b's on 683 days). B4.4's outcome-free gate (Spearman rho of each percentile with the MVRV percentile) was computed in that pre-run check (PL 0.775, PL+1y 0.756, VWAP 0.948: all >= 0.7); the PREREG fixes this gate as outcome-free and first, and the registered run recomputed it. No engine run of an arm, no harvest replay on real bars and no Sharpe, CVaR or permutation statistic on real data was computed before the run. A development-only bug (the C9a/C10 input cache tried to pickle the frozen Prep object) was fixed before the run.",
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
