"""research_V0.11 batch B6: writes out/B6/RESULTS_B6.md from out/B6/B6.json and out/trials.jsonl (no computation on outcomes beyond
formatting). Usage: python3 b6_report.py [path/to/B6.json] [out.md]"""
import os, sys, json, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); OUTD = os.path.join(OUT, 'B6')

def f(x, d=2, pct=False, sign=False):
    if x is None: return 'n/a'
    try: x = float(x)
    except Exception: return str(x)
    if x != x: return 'n/a'
    s = f'{x:+.{d}f}' if sign else f'{x:.{d}f}'
    return s + ('%' if pct else '')

def yn(b): return 'yes' if b else ('n/a' if b is None else 'no')

WNAME = {'stress0': '2018-19 stress (i) zero funding', 'stress10': '2018-19 stress (ii) short pays 10%/yr', 'S1': 'S1 2020-21', 'S2': 'S2 2022-25-12-08',
         'S3': 'S3 2025-12-09..2026-12-08 (kill-only)', 'IS': 'IS 2018-01-01..2025-12-08 (gap study window)'}
ARM_LABEL = {'B6.1-HL': 'HL (spot 0.07%, perp 0.045%, HL funding)', 'B6.1-OKX': 'OKX (spot 0.10%, swap 0.05%, Binance-funding proxy)',
             'B6.1-OKX-Earn': 'OKX + Earn (lending x 0.9 on idle cash, hazard 2%/yr x LGD 50%)', 'B6.1-Aplus': 'A+ (CEX.IO 0% core + Margin short, 10%/yr borrow)'}

def docstring_choices():
    src = open(os.path.join(HERE, 'b6_short.py'), encoding='utf-8').read()
    m = re.search(r'"""(.*?)"""', src, re.S); doc = m.group(1)
    i = doc.find('D-B6-1 ENGINE'); return doc[i:].strip() if i >= 0 else ''

def trials_lines():
    rows = []
    for ln in open(os.path.join(OUT, 'trials.jsonl'), encoding='utf-8'):
        ln = ln.strip()
        if not ln: continue
        r = json.loads(ln)
        if 'batch B6' in r.get('name', '') or r.get('name', '').endswith('research_V0.11 B6'): rows.append(r)
    return rows

def report(J, path_md):
    L = []; A = L.append
    A('# RESULTS_B6: batch B6, the short leg at real venues (research_V0.11)\n')
    A(f"PREREG.md SHA-256 {J.get('prereg_sha256')} before the run and {J.get('prereg_after')} after it (out/prereg.sha256; unchanged, never edited). "
      f"Code: b6_short.py (the run; SHA-256 {J.get('code_sha256', {}).get('b6_short.py', 'n/a')[:16]}...), b6_report.py (this file). lib*.py not edited. "
      f"{J.get('n_runs')} engine runs, elapsed {f(J.get('elapsed_s'), 0)} s, at most 2 worker processes. The research scripts ran no git command; while cleaning up after the run the operator issued one read-only `git status` by mistake (output discarded, nothing changed; reported here for completeness).\n")
    V = J['V62']; B63 = J['B63']; B65 = J['B65']; FAM = J['FAM62']
    A('## Verdict\n')
    A('- **B6.1 venue_decision_integrated-H1 (descriptive recomputation, 4 runs in family `descriptive`, no pass bar).** Numbers per arm and window below, beside the gap study; they go to the venue decision table and the owner\'s card. Nothing else changes.')
    for a in ('B6.2-S', 'B6.2-Q'):
        v = V[a]
        A(f"- **{a} volatility_regimes-H4 ({'vol-scaled' if a.endswith('S') else 'squeeze skip'}): {v['status'].upper()}.** "
          f"Own rule met in all four cost x window cells: {yn(v['own_ok'])}; F-SHORT gate: {yn(v['family_ok'])}; DSR >= 0.95: {yn(v['dsr_ok'])}; "
          f"S3: {('kill not applicable (equal to the unscaled short on every S3 day)' if not any(x.get('applicable') for x in v['s3'].values()) else ('not killed' if v['s3_ok'] else 'killed'))}; 2018-19 stresses: {'not reversed' if v['stress_ok'] else 'reversed (Delta CVaR between -5e-6 and 0, i.e. no effect, counted as a reversal by the strict rule)' if a.endswith('S') else 'reversed'}. Label (power table): {v['label']} (power {f(v['power'], 3)}). "
          f"Consequence: {v['consequence']}." + (f" Reasons: {'; '.join(v['notes'])}." if v['notes'] else ''))
    d = B63['decision']; W3 = B63['windows']
    A(f"- **B6.3 short_leg_small_venue-H3 (deterministic): {d['status']}** - {d['decision']}. Share of S1's (2020-21) gain lost with next-open re-entry: "
      f"{f((W3['S1']['next_open'] or {}).get('share_lost'), 3)} (rule: <= 0.25); the reference's S1 short-leg gain is {f(W3['S1']['gain_arith_pts_yr'], sign=True)} pts/yr (arithmetic), so the pre-registered fallback (D-B6-6) applies. "
      f"Descriptive only (no decision): with next-open re-entry the forced close loses {f(W3['stress0']['next_open']['share_lost'], 2)} / {f(W3['stress10']['next_open']['share_lost'], 2)} of the gain in the 2018-19 stresses, "
      f"{f(W3['S2']['next_open']['share_lost'], 2)} in S2 and {f(W3['S3']['next_open']['share_lost'], 2)} in S3 (all above 0.25); with re-entry after 5 minutes {f(W3['S2']['5min']['share_lost'], 3)} (S2); closed at the day's low it gains.")
    B64s = J['B64']
    def small(w):
        o = []
        for v in ('Binance-50', 'Binance-100', 'Bybit-5', 'Bybit-100', 'OKX', 'Kraken', 'Hyperliquid', 'Coinbase-US'):
            sz = next((c for c in ('85', '250', '1000') if (B64s['cells'][f'{v}|{w}|{c}']['kept'] or -9) >= .8), None); o.append(f"{v} {sz + ' USD' if sz else '> 1,000 USD'}")
        return ', '.join(o)
    A('- **B6.4 instruments_venues-H11V (deterministic): output only.** The pre-registered "smallest account with >= 80% of S1\'s gain" is undefined (the divisible short loses in S1 at every size). '
      f"Descriptive, smallest of 85 / 250 / 1,000 USD keeping >= 80%: S2: {small('S2')}; 2018-19 (stress (i)): {small('stress0')}.")
    BE = B65['breakeven']
    A('- **B6.5-split instruments_venues-H12V (deterministic): output only.** Break-even size vs V7ns: S1 > 5,000 USD in every cell (the short itself loses in S1); S2 '
      + ', '.join(f"{k.split('|')[0]} USD/{float(k.split('|')[1]) * 100:.2f}%: {('%.0f USD' % v['vs_v7ns']['size']) if v['vs_v7ns']['size'] else v['vs_v7ns']['note']}" for k, v in BE.items() if k.endswith('|S2'))
      + '. Permanent parking loses 13-15 points a year in S2 and about 60 in S1 against V7ns.')
    dd = B65['delay_decision']; DL = B65['delay']
    A(f"- **B6.5-delay (deterministic): {dd['status']}** - {dd['decision']}. Descriptive only: kept {f(DL['S2|85']['kept'], 3)} / {f(DL['S2|250']['kept'], 3)} of the gain in S2 at 85 / 250 USD "
      f"(worst episode {f(DL['S2|85']['worst_episode'])} vs {f(DL['S2|85']['worst_episode_ref'])}% of equity, more than 2 points worse), {f(DL['stress0|85']['kept'], 3)} / {f(DL['stress0|250']['kept'], 3)} in 2018-19 (stress (i)) and {f(DL['S3|85']['kept'], 3)} / {f(DL['S3|250']['kept'], 3)} in S3.")
    A('- **Note for the owner / architect:** the three deterministic decision rules of B6.3-B6.5 are stated as shares of "S1\'s gain", and B6 shared fixes S1 = 2020-2021, in which V7\'s short lost money (-6 pts/yr arithmetic, -16 CAGR points). None can be decided as written; the S2 and 2018-19 numbers above are reported, not used to decide. Changing the reference span would need an amendment.')
    A('- **Vault:** S3 outcomes were read (kill-only and reported), so one `vault_open` trial was counted (vault_2025).\n')

    A('## Inputs from earlier batches\n')
    A('- Batch L: lib accepted (coordinator decision on A5: the L.1 fail branch applies; the registry stays on the engine close). B6 uses no 2.7 registry event; B6.3 prints its own borderline set (D-B6-12).')
    A('- D13.1 volatility_regimes-H11V: the inverted-asymmetry rationale is recorded **ABSENT** (two-sided 5%; one-sided reading gives present in 2023, point-sign reading in 6 years; D-D13-3). B6.2 is read with this label: its rationale is only "vol scaling trims extreme returns".')
    A('- D6.2: Holm is the primary family test in every family (out/D6/family_test_primary.json); StepM is reported. D6.4: program FDR of the gate as written 0.0 (FWER 0.0, power 0.044); verdicts stand, no descriptive-only label. D6.3 contamination discount (2.11 e): an S3 annualized SR or t below 2.59 is consistent with selection noise (K = 145 openings).')
    A('- B5: no fill haircut and the flat 2 bp cost stay; B6 trades only at the daily decision (engine fills), so neither enters B6 directly.\n')

    eq = J.get('equivalence', {})
    A('## Engine equivalence (D-B6-1)\n')
    A('Largest relative difference of the daily account value (neutral hooks): ' + ', '.join(f'{k} {v:.1e}' if isinstance(v, (int, float)) and not isinstance(v, bool) else f'{k} {v}' for k, v in eq.items()) + '.\n')
    A(f"Inputs: Hyperliquid funding {J['inputs']['hl']}; OKX USDT lending {J['inputs']['okx']}; sigma-hat switch date {J['inputs']['switch_date']}.\n")

    # ------------------------------------------------------------------ B6.1
    A('## B6.1 venue_decision_integrated-H1: single-venue screen (descriptive recomputation)\n')
    A('Benchmark: core-only V7ns at CEX.IO 0% + 2 bp (share 0, no short). Each window is a fresh run from its first day at the stated capital (D-B6-2). Delta Sharpe: paired stationary bootstrap, mean block 20 days, 5,000 draws, one-sided p of H0 Delta <= 0 and two-sided p. S3 is kill-only and reported; its numbers sit beside the contamination discount (t 2.59).\n')
    B61 = J['B61']['arms']
    for cap in ('85', '250', '1000'):
        A(f'**{cap} USD**' + (' (primary)' if cap == '85' else '') + '\n')
        A('| arm | window | CAGR arm | CAGR bench | Delta CAGR | Sharpe arm | Sharpe bench | Delta Sharpe [95% CI] | p one / two | MaxDD arm | MaxDD bench | short split price / funding+borrow / fees / basis / conv (pts/yr) | episodes |')
        A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for a in ('B6.1-HL', 'B6.1-OKX', 'B6.1-OKX-Earn', 'B6.1-Aplus'):
            for w in ('stress0', 'stress10', 'S1', 'S2', 'S3', 'IS'):
                c = B61[a].get(f'{cap}|{w}')
                if not c: continue
                ds = c.get('dsharpe') or {}
                sp = c['split']
                A(f"| {a} | {w} | {f(c['arm']['cagr'])} | {f(c['bench']['cagr'])} | {f(c['dcagr'], sign=True)} | {f(c['arm']['sharpe'])} | {f(c['bench']['sharpe'])} | "
                  f"{f(ds.get('est'), 3, sign=True)} [{f((ds.get('ci95') or [None, None])[0], 3)}, {f((ds.get('ci95') or [None, None])[1], 3)}] | {f(ds.get('p'), 3)} / {f(c.get('p_two'), 3)} | "
                  f"{f(c['arm']['maxdd'])} | {f(c['bench']['maxdd'])} | {f(sp['price'])} / {f(sp['fund_borrow'])} / {f(sp['fees'])} / {f(sp['basis'])} / {f(sp['conversion'])} | {sp['opens']} |")
        A('')
    A('**Beside the gap study (IS 2018-01-01..2025-12-08, Delta CAGR points vs core-only V7ns):**\n')
    A('| arm | gap study 85 / 250 / 1,000 | this run, PREREG settings 85 / 250 / 1,000 | this run, gap-study settings at 85 | benchmark CAGR gap study / PREREG / gap-mode (85) |')
    A('|---|---|---|---|---|')
    for a in ('B6.1-HL', 'B6.1-OKX', 'B6.1-OKX-Earn', 'B6.1-Aplus'):
        g = [B61[a][f'{c}|IS'].get('gap_study') for c in ('85', '250', '1000')]; r = [B61[a][f'{c}|IS']['dcagr'] for c in ('85', '250', '1000')]; gm = B61[a]['85|IS|gapmode']
        A(f"| {a} | {' / '.join(f(x, sign=True) for x in g)} | {' / '.join(f(x, sign=True) for x in r)} | {f(gm['dcagr'], sign=True)} | {f(gm['gap_base'])} / {f(B61[a]['85|IS']['bench']['cagr'])} / {f(gm['bench']['cagr'])} |")
    A('')
    A('Differences from the gap study, by construction: (1) OKX funding is the Binance-funding proxy (the gap study used OKX monthly funding from 2021-09, which lib cannot fetch; its own split shows OKX funding at +0.17 pts/yr against +0.35 for the Binance-type series, so the proxy should add about +0.2 pts/yr to the OKX arms); (2) Earn is paid on idle cash only and carries the 2%/yr x 50% hazard (the gap study paid it on all cash, no hazard); (3) CEX.IO cores (benchmark and A+) use CEX.IO\'s price-dependent minimum at 85 and 250 USD (the gap study: the frozen 10 USD); (4) the PREREG windows are fresh runs per window (the gap study: one 2018-2025 path), and 2018-19 is run only under the two funding stresses. The gap-study-settings column removes (2) and (3) on the gap study\'s own window; what is left against the gap study\'s number is (1) plus any data difference. Result: HL and A+ reproduce the gap study exactly at all three sizes, and the benchmark CAGR (56.36 at 85 USD) as well; OKX is +0.29 to +0.30 points above it in both settings (the Binance-funding proxy, as expected); OKX + Earn under the gap study\'s settings is +0.30 above it (the same proxy), and the PREREG\'s idle-cash Earn with the hazard takes 0.44 points off that. The gap study\'s S1 significance (p = 0.118) is not recomputed here (no pass bar).\n')

    # ------------------------------------------------------------------ B6.2
    A('## B6.2 volatility_regimes-H4: vol-scaled, squeeze-gated short leg (F-SHORT)\n')
    A('Core V7ns (range bid on) at CEX.IO; short at HL lot rules, Binance funding, basis, collateral reserved (D-B6-5). Arm S sizes each new short x min(1, sigma*/sigma-hat); arm Q skips new shorts while sigma-hat is above its expanding 90th percentile. Benchmark: the unscaled short (same account); V7ns beside. 85 USD decides; 1,000 USD reported. Worst k-day loss = minimum rolling k-day sum of the short leg\'s daily P&L over the previous day\'s account value (% of equity).\n')
    S = J['B62']['sigma']
    A('sigma-hat gate activity (share of days): ' + '; '.join(f"{w}: scaled {f(100 * S[w]['share_days_scaled'], 1)}% (mean multiplier {f(S[w]['mean_mult'], 3)}), Q gate on {f(100 * S[w]['share_days_gate'], 1)}%" for w in ('stress0', 'S1', 'S2', 'S3')) + '.\n')
    for a in ('B6.2-S', 'B6.2-Q'):
        A(f'**{a}**\n')
        A('| cap | cost | window | gain arm (CAGR pts) | gain unscaled | kept | worst 3-day arm | worst 3-day unscaled | cut | worst 30-day arm / unscaled | Delta CVaR5 (acct) | t | p | Calmar arm / unscaled / V7ns | own rule |')
        A('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        cells = J['B62']['arms'][a]
        for cap in ('85', '1000'):
            for cl in ('c1', 'c2'):
                for w in ('stress0', 'stress10', 'S1', 'S2', 'S3'):
                    c = cells.get(f'{cap}|{cl}|{w}')
                    if not c: continue
                    dc = c.get('dcvar') or {}
                    A(f"| {cap} | {cl} | {w} | {f(c['gain_arm'], sign=True)} | {f(c['gain_unscaled'], sign=True)} | {f(c['kept'], 3)} | {f(c['worst3_arm'])} | {f(c['worst3_unscaled'])} | {f(c['w3_cut'], 3)} | "
                      f"{f(c['worst30_arm'])} / {f(c['worst30_unscaled'])} | {f(100 * dc['est'] if dc.get('est') is not None else None, 4, sign=True)} | {f(dc.get('t'))} | {f(dc.get('p'), 3)} | "
                      f"{f(c['arm']['calmar'])} / {f(c['unscaled']['calmar'])} / {f(c['v7ns']['calmar'])} | {'met' if c['own_ok'] else 'not met'} ({', '.join(k for k, v in c['cond'].items() if not v) or 'all'}{' failed' if not c['own_ok'] else ''}) |")
        A('')
    A('In S1 the account gains are dominated by path effects on the core (the core is sized on equity that includes the short\'s P&L, and the range bid\'s trips differ by cost level): B6.2-Q has almost the same short-leg P&L at c1 and c2 (-5.57 and -5.61 pts/yr) but gains of -13.82 and -8.48 CAGR points; three S1 cells coincide near -8.48 by this mechanism, not by construction.\n')
    A('cost c1 = core 0% + 2 bp, perp 0.045% + 2 bp; c2 = core 0.10% + 2 bp, perp 0.10% + 2 bp. Delta CVaR in percentage points of daily return (arm - unscaled; > 0 = less tail loss). The own rule needs cut >= 0.30, gain kept (D-B6-5), Delta CVaR > 0 with p < 0.05 and t >= 3.8, in S1 and S2 at both costs (85 USD).\n')
    A('**F-SHORT family gate** (Holm primary after D6.2; SPA gate p < 0.10; StepM reported):\n')
    A('| window | days | SPA p (lower/upper) | StepM adjusted p per cell |')
    A('|---|---|---|---|')
    for w in ('S1', 'S2'):
        r = FAM['windows'][w]; sp = r['spa']
        A(f"| {w} | {r['days']} | {f(sp.get('p'), 4)} ({f(sp.get('p_lower'), 4)}/{f(sp.get('p_upper'), 4)}) | " + ', '.join(f"{k} {f(v['p_adj'], 4)} (t {f(v['t'])})" for k, v in r.get('stepm', {}).items()) + ' |')
    A('')
    A('| arm | IUT p S1 / S2 | Holm S1 / S2 | gate met | DSR c1 / c2 (S2; N = %s) |' % FAM.get('dsr_N'))
    A('|---|---|---|---|---|')
    for a in ('B6.2-S', 'B6.2-Q'):
        o = FAM['arms'][a]
        A(f"| {a} | {f(o['S1']['p_iut'], 4)} / {f(o['S2']['p_iut'], 4)} | {f(o['S1']['holm'], 4)} / {f(o['S2']['holm'], 4)} | {yn(o['met'])} | {f(o['dsr']['c1']['dsr'], 4)} / {f(o['dsr']['c2']['dsr'], 4)} |")
    A('')
    A('Program FDR (D6.4) printed beside this family verdict: 0.0 (gate as written), verdicts stand.\n')
    A('**S3 and stress checks** (kill-only):\n')
    for a in ('B6.2-S', 'B6.2-Q'):
        v = V[a]
        s3 = '; '.join(f"{cl}: " + (f"Delta CVaR {f(100 * x['est'], 4, sign=True)} (SE {f(100 * x['se'], 4)}), {'killed' if x['killed'] else 'same sign'}{', contradicted' if x.get('contradicted') else ''}" if x.get('applicable') else x.get('note', 'n/a')) for cl, x in v['s3'].items())
        st = '; '.join(f"{k}: {f(100 * x['est'], 4, sign=True)}{' (reversed)' if x['reversed'] else ''}" for k, x in v['stress'].items())
        A(f'- {a}: S3 {s3}. Stress Delta CVaR {st}. (S3 t-values sit beside the contamination discount 2.59.)')
    A('')
    d13 = J.get('d13_corr')
    if isinstance(d13, list):
        rows = [r for r in d13 if str(r.get('venue', r.get('src', ''))).lower().startswith('bitstamp') or 'venue' not in r]
        A('**Diagnostic: sign of corr(r_t, dlogRV5_t+1) by year** (from D13.1, out/D13/D13_1_asymmetry_by_year.csv; D13 label: inverted asymmetry ABSENT):\n')
        keys = list(d13[0].keys()) if d13 else []
        ck = next((k for k in keys if 'corr' in k.lower() and 'lo' not in k.lower() and 'hi' not in k.lower() and 'ci' not in k.lower()), None)
        yk = next((k for k in keys if k.lower() in ('year', 'yr')), None); vk = next((k for k in keys if k.lower() in ('venue', 'src', 'source')), None)
        if ck and yk:
            A('| venue | ' + ' | '.join(str(r[yk]) for r in d13 if (vk is None or str(r[vk]).lower().startswith('bitstamp')) and str(r[yk])[:4].isdigit() and int(str(r[yk])[:4]) >= 2018) + ' |')
            A('|---|' + '---|' * sum(1 for r in d13 if (vk is None or str(r[vk]).lower().startswith('bitstamp')) and str(r[yk])[:4].isdigit() and int(str(r[yk])[:4]) >= 2018))
            A('| Bitstamp corr | ' + ' | '.join(f(r[ck], 3, sign=True) for r in d13 if (vk is None or str(r[vk]).lower().startswith('bitstamp')) and str(r[yk])[:4].isdigit() and int(str(r[yk])[:4]) >= 2018) + ' |')
        else: A(f'(columns: {keys})')
        A('')

    # ------------------------------------------------------------------ B6.3
    A('## B6.3 short_leg_small_venue-H3: ADL and forced-close robustness (deterministic)\n')
    A('S1-venue reference (V7ns core + V7\'s 50% short at Hyperliquid, 85 USD; D-B6-6, D-B6-7). ADL - hold is the forced-out path\'s P&L minus the held short\'s (negative = the forced close costs). Share lost = - (draw-mean sum of ADL - hold) / the reference\'s arithmetic short-leg gain in the window.\n')
    A('| window | crash short-days | short-leg gain (arith. %, pts/yr) | 5 min: share lost [5-95%] | 1 h: share lost [5-95%] | next open: share lost [5-95%], pts/yr | worst day mean / worst draw (next open, % eq.) | variant at low, no re-entry 24 h: sum % eq. (share lost), OI-flush days |')
    A('|---|---|---|---|---|---|---|---|')
    for w in ('stress0', 'stress10', 'S1', 'S2', 'S3'):
        x = B63['windows'][w]
        def sh(r): return f"{f(x[r]['share_lost'], 3)} [{f(x[r].get('share_lost_p05'), 3)}, {f(x[r].get('share_lost_p95'), 3)}]"
        A(f"| {w} | {x['crash_days']} | {f(x['gain_arith_pct'])} ({f(x['gain_arith_pts_yr'])}) | {sh('5min')} | {sh('1h')} | {sh('next_open')}, {f(-x['next_open']['loss_pts_yr'], sign=True)} | "
          f"{f(x['next_open']['worst_day_mean'], 2)} / {f(x['next_open']['worst_draw'], 2)} | {f(x['variant_low']['sum_pct'], sign=True)} ({f(x['variant_low']['share_lost'], 3)}), {x['variant_low']['oi_flush_days']} of {x['variant_low']['days']} |")
    A('')
    p = B63['S1+S2']
    A('S1 + S2 pooled (reference): ' + '; '.join(f"{k}: ADL - hold {f(v['adl_minus_hold_pct'], sign=True)}% eq., share lost {f(v['share_lost'], 3)}" for k, v in p.items()) + '.')
    A(f"OI-flush detector (B1.4's, copied): {B63['oi_flush']}.\n")
    A('Crash short-days (open-to-low <= -8%) and the borderline set (short days within +-0.25 points of -8%):\n')
    A('| window | day | open-to-low % | short % of equity | opened that day | closed at next decision | 5 min / 1 h / next open mean (% eq.) | at low, 24 h | OI flush |')
    A('|---|---|---|---|---|---|---|---|---|')
    for w in ('stress0', 'S1', 'S2', 'S3'):
        for r in B63['windows'][w]['days']:
            A(f"| {w} | {r['day']} | {f(r['open_to_low'])} | {f(r['short_pct_equity'], 1)} | {yn(r['opened_today'])} | {yn(r['closed_next'])} | {f(r['5min_mean'], 3)} / {f(r['1h_mean'], 3)} / {f(r['next_open_mean'], 3)} | {f(r['variant_low'], 3)} | {yn(r['oi_flush'])} |")
    A('')
    A('Borderline: ' + '; '.join(f"{w}: " + (', '.join(f"{b['day']} ({f(b['open_to_low'])}%{', crash day' if b['crash_day'] else ''})" for b in B63['windows'][w]['borderline']) or 'none') for w in ('stress0', 'S1', 'S2', 'S3')) + '. The stress windows share their days; stress (ii) differs only in the missed funding.\n')

    # ------------------------------------------------------------------ B6.4
    B64 = J['B64']
    A('## B6.4 instruments_venues-H11V: the 50% short at each venue\'s real lot rules (deterministic)\n')
    A('Reference costs and funding at every venue (D-B6-8); only the lot step and floor differ. Kept = (CAGR(lot) - CAGR(V7ns)) / (CAGR(divisible) - CAGR(V7ns)).\n')
    A('| venue | window | kept 85 / 250 / 1,000 | gain (CAGR pts) 85 / 250 / 1,000 | divisible gain 85 / 250 / 1,000 | MaxDD 85 / 250 / 1,000 | worst episode % eq. 85 / 250 / 1,000 | skipped openings 85 / 250 / 1,000 |')
    A('|---|---|---|---|---|---|---|---|')
    for v in ('Binance-50', 'Binance-100', 'Bybit-5', 'Bybit-100', 'OKX', 'Kraken', 'Hyperliquid', 'Coinbase-US', 'divisible'):
        for w in ('stress0', 'stress10', 'S1', 'S2', 'S3'):
            cs = [B64['cells'].get(f'{v}|{w}|{c}') for c in ('85', '250', '1000')]
            A(f"| {v} | {w} | {' / '.join(f(c['kept'], 3) for c in cs)} | {' / '.join(f(c['gain'], sign=True) for c in cs)} | {' / '.join(f(c['gain_div'], sign=True) for c in cs)} | "
              f"{' / '.join(f(c['maxdd']) for c in cs)} | {' / '.join(f(c['worst_episode']) for c in cs)} | {' / '.join(str(c['skips']) for c in cs)} |")
    A('')
    A('Smallest account with >= 80% of S1\'s gain kept (grid 85, 250, 500, 1,000, 2,000, 5,000, 10,000 USD; the S1 kept share at each size):\n')
    A('| venue | smallest | kept on the grid |')
    A('|---|---|---|')
    for v, x in B64['smallest'].items():
        A(f"| {v} | {('%d USD' % x['smallest_S1']) if x['smallest_S1'] else (x['note'] or 'n/a')} | {', '.join(f'{int(c)}: {f(k, 2)}' for c, k in x['grid'])} |")
    A('')

    # ------------------------------------------------------------------ B6.5
    A('## B6.5 instruments_venues-H12V: split-venue friction at measured costs (deterministic)\n')
    A('Split = CEX.IO V7ns core + the HL short with the signal one day late, F USD per move (2 per episode) and conversion c per move (D-B6-9). Delta CAGR in points.\n')
    A('| F USD | c | window | split vs V7ns 85 / 250 / 1,000 | split vs single venue 85 / 250 / 1,000 | parking vs V7ns 85 / 250 / 1,000 | reference (no delay, no cost) vs V7ns 85 / 250 / 1,000 | single venue vs V7ns 85 / 250 / 1,000 |')
    A('|---|---|---|---|---|---|---|---|')
    for F in ('1.0', '3.6', '7.0'):
        for c in ('0.0', '0.001', '0.0025'):
            for w in ('stress0', 'stress10', 'S1', 'S2', 'S3'):
                sp = [B65['split'].get(f'{F}|{c}|{w}|{s}') for s in ('85', '250', '1000')]; pk = [B65['parking'].get(f'{F}|{c}|{w}|{s}') for s in ('85', '250', '1000')]
                A(f"| {F} | {float(c) * 100:.2f}% | {w} | {' / '.join(f(x['d_vs_v7ns'], sign=True) for x in sp)} | {' / '.join(f(x['d_vs_single'], sign=True) for x in sp)} | "
                  f"{' / '.join(f(x['d_vs_v7ns'], sign=True) for x in pk)} | {' / '.join(f(x['ref_gain'], sign=True) for x in sp)} | {' / '.join(f(x['single_vs_v7ns'], sign=True) for x in sp)} |")
    A('')
    A('At 85 USD and 7 USD per move the transfers alone cost about 126 USD over S2 (18 moves), more than the starting capital; the account shrinks until some shorts fall below the 10 USD floor (9 episodes instead of 12), so the 7 USD rows at 85 USD are path-dependent and not monotonic in c.\n')
    A('**Break-even account size** (smallest size with split Delta CAGR >= 0; grid 85, 250, 500, 1,000, 2,000, 5,000 USD, log-interpolated):\n')
    A('| F USD | c | S1 vs V7ns | S1 vs single venue | S2 vs V7ns | S2 vs single venue |')
    A('|---|---|---|---|---|---|')
    def be(x): return (f"{x['size']:.0f} USD ({x['note']})" if x['size'] else x['note'])
    for F in ('1.0', '3.6', '7.0'):
        for c in ('0.0', '0.001', '0.0025'):
            b1 = B65['breakeven'][f'{F}|{c}|S1']; b2 = B65['breakeven'][f'{F}|{c}|S2']
            A(f"| {F} | {float(c) * 100:.2f}% | {be(b1['vs_v7ns'])} | {be(b1['vs_single'])} | {be(b2['vs_v7ns'])} | {be(b2['vs_single'])} |")
    A('')
    A('**Delay-only arm** (signal one day late, HL funding, no transfer cost):\n')
    A('| window | size | gain delay (CAGR pts) | gain reference | kept | worst episode delay / reference (% eq.) | within 2 points |')
    A('|---|---|---|---|---|---|---|')
    for w in ('stress0', 'stress10', 'S1', 'S2', 'S3'):
        for s in ('85', '250'):
            x = B65['delay'][f'{w}|{s}']
            A(f"| {w} | {s} | {f(x['gain'], sign=True)} | {f(x['gain_ref'], sign=True)} | {f(x['kept'], 3)} | {f(x['worst_episode'])} / {f(x['worst_episode_ref'])} | {yn(x['worst_ok'])} |")
    A('')
    A(f"Decision (S1's gain, B6 shared): {dd['decision']} ({json.dumps(dd['by_size'])}).\n")

    # ------------------------------------------------------------------ deviations, trials, files
    A('## Deviations and choices (2.14)\n')
    A('The choices the PREREG text leaves open were fixed in b6_short.py\'s docstring before the registered run; they are repeated verbatim:\n')
    A('```\n' + docstring_choices() + '\n```\n')
    A('Departures from the letter of the PREREG: (1) lib.dl\'s User-Agent was refused by www.okx.com, so the OKX lending history was fetched with a corrected copy of lib.dl in b6_short.py (D-B6-10; lib.py unchanged); (2) the local Binance funding and premium caches end 2026-11-30, 8 days before the end of S3 (D-B6-11); (3) B6 needs a short-leg engine with hook (ii) and four new hooks, built here by the same counted transformation and checked equal to lib\'s engines with neutral hooks (D-B6-1); (4) B6.2\'s DSR >= 0.95 condition is applied by 2.8 although L.11\'s world did not plant it (D-B6-5). No result was seen before the code was frozen; there was one registered run.\n')
    A('## Trial records (2.9)\n')
    A('out/trials.jsonl, lines written by this batch:\n')
    A('| kind | family | name | status | sr | n | key (first 16) | note |')
    A('|---|---|---|---|---|---|---|---|')
    for r in trials_lines():
        A(f"| {r.get('kind')} | {r.get('family')} | {r.get('name')[:90]} | {r.get('status')} | {r.get('sr', '')} | {r.get('n', '')} | {str(r.get('key'))[:16]} | {str(r.get('note', ''))[:120]} |")
    A('')
    A('## Files\n')
    A('- out/B6/B6.json (every number above), out/B6/RESULTS_B6.md (this file), out/B6/b6_daily_85usd.csv (daily account value and short-leg P&L of the 85 USD B6.1, B6.2 and reference runs), out/B6/run_log.txt.')
    A('- research_V0.11/b6_short.py, research_V0.11/b6_report.py; cache/b6_hl_funding.csv and cache/b6_okx_lending.csv (not committed; raw downloads in the scratch r2data cache, logged in out/downloads.jsonl).')
    open(path_md, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    return path_md

if __name__ == '__main__':
    pj = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUTD, 'B6.json')
    pm = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUTD, 'RESULTS_B6.md')
    print(report(json.load(open(pj)), pm))
