"""research_V0.11 batch D13: writes out/D13/RESULTS_D13.md and the CSV tables from out/D13/D13.json (no computation on data; the numbers
are the registered run's). Run after b_D13.py."""
import os, sys, json
sys.dont_write_bytecode = True
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'out'); OUTD = os.path.join(OUT, 'D13')

def f(x, d=3, pct=False):
    if x is None: return '-'
    try:
        if isinstance(x, bool): return 'yes' if x else 'no'
        v = float(x)
        if v != v: return '-'
        return f'{v * 100:.{d}f}%' if pct else f'{v:.{d}f}'
    except Exception: return str(x)

def main():
    R = json.load(open(os.path.join(OUTD, 'D13.json'))); E = R['entries']; L = []; w = L.append
    prereg = open(os.path.join(OUT, 'prereg.sha256')).read().split()[0]
    w('# RESULTS_D13: batch D13, diagnostics of data integrity and gates (research_V0.11)\n')
    w(f'PREREG.md SHA-256 {prereg} (unchanged; checked before the run). Code: b_D13.py (the run), b_D13_report.py (this file). Run started {R.get("started")} UTC; '
      f'D13.2 and D13.3 were rerun after a crash fix (deviation D-D13-1), D13.3 again after D-D13-9, and D13.1 in the verification round after the EGARCH optimizer fix (D-D13-11; '
      f'rerun {next((x["t"] for x in R.get("reruns", []) if x["entry"] == "D13.1"), "-")} UTC). Deterministic entries, family `deterministic` (PREREG section 14 and 26).\n')
    # ------------------------------------------------------------------ verdict
    w('## Verdict\n')
    a = E.get('D13.1'); b = E.get('D13.2'); c = E.get('D13.3'); d = E.get('D13.4')
    if a:
        w(f'- **D13.1 volatility_regimes-H11V: the inverted-asymmetry rationale is recorded as {a["rationale"].upper()}.** '
          + (f'Years after 2014 that show the inverted asymmetry (at least 2 of 3 estimators significantly inverted on Bitstamp, Binance of the same sign): {a["shown_years"]}. ' if a['shown_years'] else
             'No year 2015-2025 shows the inverted asymmetry in at least 2 of the 3 estimators (two-sided 5%, Bitstamp, with the Binance same-sign check). ')
          + 'Consequence (PREREG D13.1): B6.2 is read with this label; books_systematic-H3 stays closed. 2026 (S3) is reported only. '
          + (lambda rr: f'The label depends on the two-sided reading (D-D13-3): with one-sided 5% tests the same rule gives {rr["one_sided_5pct"]["rationale"]} '
             f'(years {rr["one_sided_5pct"]["shown_years"] or "none"}), and with point signs only {rr["point_sign"]["rationale"]} (years {rr["point_sign"]["shown_years"] or "none"}); '
             'only the label B6.2 prints depends on it (books_systematic-H3 stays closed either way).')(a['reference_readings']))
    if b:
        s = b['sentinel']
        w(f'- **D13.2 volatility_regimes-H12V: jump calibration produced.** R4 sentinel threshold (shadow default for the V0.11 design, 2.12): '
          + (f'z > {s["theta_star"]:.2f}' if s['theta_star'] is not None else 'no value on the grid 3-50 meets the single-venue rule')
          + (f'; at it single-venue alarm days are {f(s["at_theta_star"]["single_bitstamp"], 2, True)} (Bitstamp), {f(s["at_theta_star"]["single_binance"], 2, True)} (Binance), {f(s["at_theta_star"]["single_cex"], 2, True)} (CEX.IO), '
             f'two-venue alarm days {f(s["at_theta_star"]["two_venue_day_rate"], 2, True)} against a measured joint-jump-day rate of {f(s["at_theta_star"]["joint_jump_day_rate_5m"], 2, True)} (Lee-Mykland with FDR, 5-minute, Bitstamp and Binance within 5 minutes).' if s['theta_star'] is not None else '.'))
    if c:
        faults = [k for k, v in c['verdict'].items() if v['data_fault']]; leaks = [k for k, v in c['verdict'].items() if not v['no_leak']]
        w(f'- **D13.3 ml_forecasting-H14V: ' + ('no leak in any source that was recomputed' if c['no_leak_all_run'] else f'the rule fails for {", ".join(leaks)}') + '.** '
          + (''.join(f'{k}: hit rate {f(c["sources"][k]["current"]["hit"], 2, True)} under the current join, {f(c["sources"][k]["strict"]["hit"], 2, True)} under the strict one (d {f(c["sources"][k]["delta_hit_pts"], 2)} points); '
                     for k in leaks))
          + (f'logged as a data fault and re-graded on the strict record ({", ".join(faults)}). ' if faults else '')
          + f'{len(c["verdict"])} source rows recomputed under current and strict alignment; every other one is within the tolerance. The other board sources are classified in the inventory (not run, with reasons, or out of scope because they join no daily or on-chain input). '
          'Two timing violations were found in code that could not be scored here, both in the arena: it reads Coin Metrics rows from 00:00 of the next day, before they are published, '
          'and it reads the Binance daily metrics (oi, taker, top) with a 1-day lag while the collector holds only the file of two days earlier, the D-1 against D-2 join that failed the rule for top_vs_crowd (see D13.3; the second was added in the verification round).')
    if d:
        w(f'- **D13.4 onchain_valuation-H14V: flagged ' + (', '.join(d['flagged']) if d['flagged'] else 'none') + '.** Rule: KS p < 0.01 on 30-day changes (and the 7-day net-flow feature). '
          'Consequence: B8.1 and any V7ns ex_flow analysis report the 2021-03+ subsample beside the full one (B8.1 already requires it in its pass rule).')
    w('- **Vault:** D13.1 reports 2026 and D13.4 reads Coin Metrics rows of its S3 (2025-12-09..2026-05-23), so one vault_open trial is counted (vault_2025).\n')
    # ------------------------------------------------------------------ D13.1
    if a:
        w('## D13.1 volatility_regimes-H11V: return-volatility asymmetry by year\n')
        w('Estimators per calendar year (daily returns and RV5 on the UTC-day 5-minute grid): EGARCH(1,1) asymmetry term g (Gaussian QMLE on the invertible region, 204 starts, a '
          'L-BFGS-B polish and Newton steps on the exact score, used only at a regular maximum, sandwich SE; D-D13-11); SHAR (Patton-Sheppard, levels) '
          'contrast b+ - b- (RS+ vs RS-), fixed-b HAC t (Bartlett, b = 0.1; two-sided 5% critical value 2.26) with Newey-West (lag 10) p beside it; corr(r_t, dlogRV5_t+1) with a '
          'stationary-bootstrap 95% CI. Inverted = g > 0, b+ > b-, corr > 0. "sig" = inverted with a two-sided 5% test. Leverage-sign significance is listed too. '
          '"(n/e)" = EGARCH not estimable that year (the best invertible point is not a regular maximum; its g and z are shown but not used, and the estimator counts as not significant). '
          'D13.1 is from the verification-round rerun (the EGARCH column changed; the SHAR and correlation columns reproduce the first run exactly).\n')
        rows = []
        for v in ('bitstamp', 'binance'):
            w(f'**{v.capitalize()}**\n')
            w('| year | days | EGARCH g | z | SHAR b+ - b- | t fixed-b | NW p | corr | 95% CI | inverted sig (E/S/C) | n sig | leverage sig (E/S/C) | shows |')
            w('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
            for r in a['venues'][v]:
                eg = r['egarch']; sh = r['shar']; co = r['corr']; iv = r['inverted_sig']; lv = r['leverage_sig']
                lab = str(r['year']) + (' (S3)' if r['year'] == 2026 else '') + (' (from 08-18)' if v == 'binance' and r['year'] == 2017 else '')
                ne = '' if eg.get('ok') else ' (n/e)'
                w(f'| {lab} | {r["n_days"]} | {f(eg.get("gamma"))}{ne} | {f(eg.get("z"), 2)}{ne} | {f(sh["est"], 3)} | {f(sh["t_fb"], 2)} | {f(sh["p_nw"], 3)} | {f(co["est"])} | [{f(co["lo"])}, {f(co["hi"])}] | '
                  f'{"".join("Y" if iv[k] else "." for k in ("egarch", "shar", "corr"))} | {r["n_inverted_sig"]} | {"".join("Y" if lv[k] else "." for k in ("egarch", "shar", "corr"))} | {f(r["shows"])} |')
                o1 = r.get('inverted_sig_one_sided_ref', {})
                rows.append(dict(venue=v, year=r['year'], days=r['n_days'], egarch_gamma=eg.get('gamma'), egarch_z=eg.get('z'), egarch_p=eg.get('p'), egarch_alpha=eg.get('alpha'), egarch_beta=eg.get('beta'),
                                 egarch_ll=eg.get('ll'), egarch_lyapunov=eg.get('lyapunov'), egarch_n_reach_best=eg.get('n_reach_best'), egarch_n_admissible=eg.get('n_admissible'),
                                 egarch_converged=eg.get('converged'), egarch_at_bound=eg.get('at_bound'), egarch_equals_start=eg.get('equals_start'), shar_diff=sh['est'], shar_t_fixedb=sh['t_fb'], shar_t_nw=sh['t_nw'], shar_p_nw=sh['p_nw'],
                                 corr=co['est'], corr_lo=co['lo'], corr_hi=co['hi'], corr_lo_one_sided=co.get('lo_one'), corr_block=co['block'], inv_sig_egarch=iv['egarch'], inv_sig_shar=iv['shar'], inv_sig_corr=iv['corr'],
                                 lev_sig_egarch=lv['egarch'], lev_sig_shar=lv['shar'], lev_sig_corr=lv['corr'], n_inverted_sig=r['n_inverted_sig'], n_inverted_sign=r['n_inverted_sign'], shows=r['shows'],
                                 inv_sig_one_sided_ref_egarch=o1.get('egarch'), inv_sig_one_sided_ref_shar=o1.get('shar'), inv_sig_one_sided_ref_corr=o1.get('corr')))
            w('')
        pd.DataFrame(rows).to_csv(os.path.join(OUTD, 'D13_1_asymmetry_by_year.csv'), index=False)
        # EGARCH fit diagnostics and the first run's fits
        sup = next((v_ for k_, v_ in R.get('superseded', {}).items() if k_.startswith('D13.1|')), None)
        w('**EGARCH fit diagnostics** (D-D13-11). ll = the Gaussian log-likelihood at the estimate (returns in percent, initial log variance = log of the sample variance); '
          'Lyapunov = the volatility filter\'s empirical Lyapunov exponent at the estimate (< 0: invertible); reach = starts (of 204) whose L-BFGS-B end lies within 0.01 of the estimate\'s ll, '
          'of the admissible ends; non-admissible above = the highest-ll L-BFGS-B end outside the invertible region or touching the +-50 guard, shown only when its ll exceeds the estimate\'s (reference only). '
          'First run = the superseded 4-start fit. Every fit below is a regular maximum (Newton step to the stationary point well under 0.01 standard errors, Hessian negative definite).\n')
        w('| venue | year | ll | alpha | beta | g | z | Lyapunov | reach / admissible | unmoved starts | max abs score | non-admissible above (ll; g, beta, Lyapunov) | first run ll | first run g (z) | changed |')
        w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        changed = []
        for v in ('bitstamp', 'binance'):
            old = {r['year']: r for r in (sup['venues'][v] if sup else [])}
            for r in a['venues'][v]:
                eg = r['egarch']; o = old.get(r['year'], {}).get('egarch', {})
                ch = bool(o) and (abs((eg.get('ll') or 0) - (o.get('ll') or 0)) > .005)
                if ch: changed.append((v, r['year'], o.get('ll'), eg.get('ll'), o.get('gamma'), eg.get('gamma'), o.get('z'), eg.get('z')))
                above = eg.get('nonadmissible_best_ll') is not None and eg.get('ll') is not None and eg['nonadmissible_best_ll'] > eg['ll']
                nb = 'none above' if not above else f'{f(eg.get("nonadmissible_best_ll"))} ({f(eg.get("nonadmissible_best_gamma"))}, {f(eg.get("nonadmissible_best_beta"))}, {f(eg.get("nonadmissible_best_lyapunov"))})'
                w(f'| {v} | {r["year"]} | {f(eg.get("ll"))} | {f(eg.get("alpha"))} | {f(eg.get("beta"))} | {f(eg.get("gamma"))} | {f(eg.get("z"), 2)} | {f(eg.get("lyapunov"))} | '
                  f'{eg.get("n_reach_best")} / {eg.get("n_admissible")} | {eg.get("n_unmoved")} | {format(eg["score_max"], ".1e") if eg.get("score_max") is not None else "-"} | {nb} | '
                  f'{f(o.get("ll"))} | {f(o.get("gamma"))} ({f(o.get("z"), 2)}) | {"yes" if ch else "no"} |')
        w('')
        if changed:
            w('Fits that changed against the first run (ll more than 0.005 apart): ' + '; '.join(
                f'{v} {Y}: ll {f(lo_)} -> {f(ln_)}, g {f(go_)} (z {f(zo_, 2)}) -> {f(gn_)} (z {f(zn_, 2)})' for v, Y, lo_, ln_, go_, gn_, zo_, zn_ in changed) + '.\n')
        w('Rule reading per year (2015-2025), with two reference readings that are not the rule (D-D13-3): one-sided 5% tests in the inverted direction (EGARCH one-sided p, SHAR fixed-b t '
          'against the one-sided Kiefer-Vogelsang value 1.87, the bootstrap 5th percentile of the correlation), and point signs only; each with the same Binance check.\n')
        w('| year | Bitstamp sig estimators | Bitstamp shows | Binance same point sign | shows | Binance alone shows | ref.: Bitstamp one-sided sig | ref.: one-sided shows | ref.: point-sign shows |')
        w('|---|---|---|---|---|---|---|---|---|')
        bsr = {r['year']: r for r in a['venues']['bitstamp']}; rr = a.get('reference_readings', {})
        for Y, x in sorted(a['years'].items(), key=lambda t: int(t[0])):
            o1 = [k for k, s_ in bsr[int(Y)].get('inverted_sig_one_sided_ref', {}).items() if s_]
            w(f'| {Y} | {", ".join(x["bitstamp_sig"]) or "-"} | {f(x["bitstamp_shows"])} | {f(x["binance_same_sign"]) if x["binance_same_sign"] is not None else "n/a"} | {f(x["shows"])} | '
              f'{f(x["binance_shows_alone"]) if x["binance_shows_alone"] is not None else "n/a"} | {", ".join(o1) or "-"} | {"yes" if int(Y) in rr.get("one_sided_5pct", {}).get("shown_years", []) else "no"} | '
              f'{"yes" if int(Y) in rr.get("point_sign", {}).get("shown_years", []) else "no"} |')
        w('')
        lev = {v: [r['year'] for r in a['venues'][v] if r['year'] <= 2025 and sum(r['leverage_sig'].values()) >= 2] for v in ('bitstamp', 'binance')}
        s3 = {v: next(sum(r['leverage_sig'].values()) for r in a['venues'][v] if r['year'] == 2026) for v in ('bitstamp', 'binance')}
        inv1 = [(v, r['year'], k) for v in ('bitstamp', 'binance') for r in a['venues'][v] if r['year'] <= 2025 for k, s_ in r['inverted_sig'].items() if s_]
        lone = all(r['n_inverted_sig'] <= 1 for v in ('bitstamp', 'binance') for r in a['venues'][v] if r['year'] <= 2025)
        w(f'Observation (descriptive, no rule attached): years 2014-2025 in which at least 2 of 3 estimators show the equity-type leverage sign (negative shocks raise volatility) with a two-sided 5% test: '
          f'Bitstamp {lev["bitstamp"] or "none"}, Binance {lev["binance"] or "none"} (2014 lies outside the rule\'s years and is reported only); 2026 (S3) shows it in {s3["bitstamp"]} of 3 on Bitstamp and {s3["binance"]} of 3 on Binance. '
          'Over 2014-2026 the significant signs in these data point to the leverage effect more often than to the inverted one; the significant inverted signs ('
          + '; '.join(f'{k} {Y} {v.capitalize()}' for v, Y, k in inv1) + ')' + (' are isolated single estimators in their year.\n' if lone else '.\n'))
        n_sign = {v: sum(1 for r in a['venues'][v] if 2015 <= r['year'] <= 2025 and r['n_inverted_sign'] >= 2) for v in ('bitstamp', 'binance')}
        w(f'Reference (not the rule): years 2015-2025 with at least 2 of 3 point estimates of the inverted sign, regardless of significance: Bitstamp {n_sign["bitstamp"]}, Binance {n_sign["binance"]} (of the years each covers). '
          f'2026 (S3, reported only): Bitstamp {a["s3_2026"]["bitstamp"]["n_inverted_sig"]} significantly inverted estimators, Binance {a["s3_2026"]["binance"]["n_inverted_sig"]}. '
          f'Check: the RV5 built here equals lib.rv5_daily on {a["checks"].get("rv5_vs_lib_days")} days (max relative difference {a["checks"].get("rv5_vs_lib_max_rel")}).\n')
        if sup:
            same = all(abs(r['shar']['t_fb'] - o['shar']['t_fb']) < 1e-6 and abs(r['corr']['lo'] - o['corr']['lo']) < 1e-6 and abs(r['corr']['hi'] - o['corr']['hi']) < 1e-6
                       for v in ('bitstamp', 'binance') for r, o in zip(a['venues'][v], sup['venues'][v]))
            w(f'Rerun check: the SHAR t values and the bootstrap CIs of every year and venue equal the first run\'s: {"yes" if same else "NO"}; the first run\'s verdict was {sup["rationale"]}.\n')
    # ------------------------------------------------------------------ D13.2
    if b:
        w('## D13.2 volatility_regimes-H12V: jump frequency and sign on the bot\'s venues\n')
        p = b['params']
        w(f'Lee-Mykland (2008) on 1- and 5-minute log returns (closes carried over empty minutes), local bipower window K = {p["K1"]} (1 minute) and {p["K5"]} (5 minutes), two-sided normal p-values, '
          f'Benjamini-Hochberg at q = {p["q"]} over every tested return of a venue and frequency. Window {p["window"][0]}..{p["window"][1]}; CEX.IO mid quotes {p["cex_window"][0]}..{p["cex_window"][1]} (its first day is the local window\'s warm-up, so tests start 2024-10-01). '
          f'No intraday-periodicity filter (the test as named). Bitstamp zero-volume minutes in the window: {f(b["data_quality"].get("bitstamp_zero_volume_minute_share"), 2, True)} (prices kept, 2.1).\n')
        w('| venue, sampling | tested returns | detections | BH p threshold | days | jump days | share of days | negative by count | negative by size | skew of signed jumps |')
        w('|---|---|---|---|---|---|---|---|---|---|')
        rows = []
        for k, x in b['jumps'].items():
            t = x['total']
            w(f'| {k} | {x["tested"]:,} | {x["detections"]:,} | {f(x["bh_threshold_p"], 2) if x["bh_threshold_p"] is None else format(x["bh_threshold_p"], ".2e")} | {t["days"]} | {t["jump_days"]} | {f(t["share_days"], 1, True)} | {f(t["neg_share_count"], 1, True)} | {f(t["neg_share_size"], 1, True)} | {f(t["skew_signed"], 2)} |')
            for Y, y in x['by_year'].items():
                rows.append(dict(series=k, year=Y, **y, zero_return_share=x['zero_return_share_by_year'].get(str(Y), x['zero_return_share_by_year'].get(Y)), empty_bin_share=x['empty_bin_share_by_year'].get(str(Y), x['empty_bin_share_by_year'].get(Y))))
        w('')
        df = pd.DataFrame(rows); df.to_csv(os.path.join(OUTD, 'D13_2_jumps_by_year.csv'), index=False)
        w('Share of days with at least one jump, by year (and in brackets the share of zero returns among tested returns, which deflates the local bipower window):\n')
        series = list(b['jumps'])
        w('| year | ' + ' | '.join(series) + ' |'); w('|---|' + '---|' * len(series))
        for Y in sorted(df.year.unique(), key=int):
            cells = []
            for s in series:
                q = df[(df.series == s) & (df.year == Y)]
                cells.append('-' if not len(q) else f'{f(q.share_days.iloc[0], 1, True)} ({f(q.zero_return_share.iloc[0], 1, True)})')
            w(f'| {Y} | ' + ' | '.join(cells) + ' |')
        w('')
        w('Sign split by year (negative share by count / by size), 5-minute:\n')
        s5 = [s for s in series if s.endswith('5m')]
        w('| year | ' + ' | '.join(s5) + ' |'); w('|---|' + '---|' * len(s5))
        for Y in sorted(df.year.unique(), key=int):
            cells = []
            for s in s5:
                q = df[(df.series == s) & (df.year == Y)]
                cells.append('-' if not len(q) else f'{f(q.neg_share_count.iloc[0], 0, True)} / {f(q.neg_share_size.iloc[0], 0, True)} (n {int(q.jumps.iloc[0])})')
            w(f'| {Y} | ' + ' | '.join(cells) + ' |')
        w('')
        w('Two-venue coincidence (a detection on the other venue within 5 minutes):\n')
        w('| pair, sampling | window | jumps A | jumps B | share of A seen on B | share of B seen on A | days with both venues | joint-jump days | joint-jump-day rate |')
        w('|---|---|---|---|---|---|---|---|---|')
        for k, x in b['coincidence'].items():
            w(f'| {k} | {x["window"][0]}..{x["window"][1]} | {x["jumps_a"]} | {x["jumps_b"]} | {f(x["share_a_seen_on_b"], 1, True)} | {f(x["share_b_seen_on_a"], 1, True)} | {x["days_both"]} | {x["joint_jump_days"]} | {f(x["joint_jump_day_rate"], 2, True)} |')
        w('')
        s = b['sentinel']
        w(f'**R4 sentinel threshold.** z = |r_5min| / (HAR sigma-hat of the day x sqrt(share of the 5-minute slot in the daily variance)), {s["sigma_source"]}. Rule: {s["rule"]}. '
          f'Result: theta* = {s["theta_star"]}; best match of the two-venue alarm-day rate to the joint-jump-day rate at theta = {s["theta_match_joint_rate"]["theta"] if s["theta_match_joint_rate"] else "-"} '
          f'(two-venue rate {f(s["theta_match_joint_rate"]["two_venue_day_rate"], 2, True) if s["theta_match_joint_rate"] else "-"}; reference only). Days: {s["days_bitstamp_binance"]} (Bitstamp-Binance), {s["days_cex"]} (CEX.IO).\n')
        w('| theta | single-venue days Bitstamp | Binance | CEX.IO | two-venue days Bitstamp-Binance | two-venue days CEX.IO |'); w('|---|---|---|---|---|---|')
        for r in s['table']:
            w(f'| {r["theta"]:.2f} | {f(r["single_bitstamp"], 2, True)} | {f(r["single_binance"], 2, True)} | {f(r["single_cex"], 2, True)} | {f(r["two_venue_bitstamp_binance"], 2, True)} | {f(r["two_venue_cex"], 2, True)} |')
        w('')
        if s['theta_star'] is not None:
            nd = s['days_bitstamp_binance']; at = s['at_theta_star']; k_b = int(round(at['single_bitstamp'] * nd)); k_n = int(round(at['single_binance'] * nd))
            tb = [(r['theta'], r['single_bitstamp']) for r in s['table']]
            nonmono = [f'{f(r0[1], 2, True)} at {r0[0]:.2f} then {f(r1[1], 2, True)} at {r1[0]:.2f}' for r0, r1 in zip(tb[:-1], tb[1:]) if r1[1] > r0[1] + 1e-9 and r1[0] <= 12]
            prev = max((r for r in tb if r[0] < s['theta_star']), key=lambda t: t[0], default=None)
            w(f'**Margin of theta* (verification round).** theta* sits on a knife-edge: at {s["theta_star"]:.2f} Bitstamp has {k_b} single-venue alarm days of {nd} ({f(at["single_bitstamp"], 2, True)}) '
              f'against a bar of 1% ({nd / 100:.2f} days), so one more alarm day would fail it; Binance has {k_n} ({f(at["single_binance"], 2, True)}). '
              + (f'The nearest table row below is {f(prev[1], 2, True)} at {prev[0]:.2f}, and the verifier\'s independent rebuild gives 1.21% / 0.97% / 0.92% (Bitstamp / Binance / CEX.IO) at 11.25. ' if prev else '')
              + 'The single-venue rate is not monotone in theta (' + ('; '.join(nonmono) if nonmono else 'no rise in the printed rows') + '): raising theta can turn a two-venue alarm into a '
              'single-venue one when the other venue\'s move stops crossing, and, per the verifier\'s rebuild, the step to below 1% happens only between 11.25 and 11.50. A slightly different sigma-hat or slot-share construction could therefore move theta* by several '
              'grid steps; read the shadow default as "about 11-12", not as a precise value. The verifier reproduced theta* = 11.50 and the rates exactly with its own RV5, HAR walk and slot shares.\n')
        w('Consequence (2.12): the threshold is a shadow default for the V0.11 R4 sentinel; the live bot has no such alarm yet, so there is no live value to compare; it changes nothing live without the owner\'s approval and the 24-hour wait.\n')
        w('**How to read the jump counts.** With the test as fixed (no intraday-periodicity filter, Gaussian local null, BH over millions of returns), detections fall on about 100% of days at 1 minute and about 85-93% at 5 minutes, '
          'with signs split close to 50/50 and near-zero skew. That is far above Scaillet et al.\'s one jump day a week (Mt. Gox, 2011-2013) and above Saef et al.\'s 66% of days. BH adapts its threshold to the number of rejections '
          '(here p below about 6e-4, |z| above about 3.4), so heavy-tailed diffusive moves and the intraday volatility pattern are counted as jumps; the counts describe how often the local-Gaussian null fails, not how often '
          'discrete jumps occur. Consequences: (i) the joint-jump-day rate (85% at 5 minutes) cannot serve as the target for two-venue "real jump" alarms: the best match sits at the floor of the threshold grid (3.0) and is '
          'reported for reference only; (ii) the operative output for R4 is the single-venue threshold, which does not depend on the jump test; (iii) about a third of CEX.IO\'s 1- and 5-minute detections have no detection '
          'on Bitstamp within 5 minutes (and likewise on Binance), against about 12-21% for Bitstamp and Binance with each other: venue-specific quote noise of the kind the R4 fault branch is meant to catch. A periodicity-filtered test '
          '(for example Boudt-Croux-Laurent weights) would be the natural follow-up; it is not run here because it was not pre-registered.\n')
    # ------------------------------------------------------------------ D13.3
    if c:
        w('## D13.3 ml_forecasting-H14V: look-ahead audit of feature alignment\n')
        cp = c['cm_publication']
        w(f'**Publication times used by the strict joins.** Coin Metrics rows of 2021-03..2026-05 complete a median {cp["median_lag_days"]} days after their date (99th percentile {cp["q99_lag_days"]}, max {cp["max_lag_days"]}); '
          f'{cp["n_backfilled"]} earlier rows carry a completion time in the February-2021 backfill, so their first publication is unknown and the strict join gives them date + the 99th-percentile lag. '
          f'Rows completed more than 2 days after their date: {", ".join(cp["late_rows"])}.\n')
        w('**Inventory of board and magnitude sources** (engine.consensus_sources and board.py; app/ read as text, never imported):\n')
        w('| source | where | kind | cross-timeframe inputs | current join (code) | strict assessment | status |'); w('|---|---|---|---|---|---|---|')
        for x in c['inventory']:
            st_ = x['strict']
            if x['source'] == 'arena_meta' and 'metrics_daily' not in st_: st_ = st_ + ARENA_AMEND
            w(f'| {x["source"]} | {x["where"]} | {x["kind"]} | {x["inputs"]} | {x["current_join"]} | {st_} | {x["status"]} |')
        w('')
        w('**Recomputed sources, current vs strict alignment** (2016-01-01..2025-12-08; origins end H before the window\'s end; each source scored on its own target; hit = the call\'s hit rate, base = the base rate of the same rows):\n')
        w('| source | n (current / strict) | hit current | hit strict | base | skill current (pts) | d hit (pts) | QLIKE current | QLIKE strict | d QLIKE | no leak | data fault |')
        w('|---|---|---|---|---|---|---|---|---|---|---|---|')
        for k, x in c['sources'].items():
            cu = x.get('current', {}); st = x.get('strict', {}); v = c['verdict'][k]
            n_ = f'{cu.get("n", cu.get("leans", "-"))} / {st.get("n", st.get("leans", "-"))}'
            hit_c = cu.get('hit'); hit_s = st.get('hit'); base = cu.get('base')
            sk = cu.get('skill_pts') if cu.get('skill_pts') is not None else (cu.get('skill') * 100 if cu.get('skill') is not None else None)
            qc = cu.get('qlike_har_level', cu.get('qlike')); qs = st.get('qlike_har_level', st.get('qlike'))
            w(f'| {k} | {n_} | {f(hit_c, 2, True)} | {f(hit_s, 2, True)} | {f(base, 2, True)} | {f(sk, 2)} | {f(x.get("delta_hit_pts"), 3)} | {f(qc, 4)} | {f(qs, 4)} | {f(x.get("delta_qlike_pct"), 3)}% | {f(v["no_leak"])} | {f(v["data_fault"])} |')
        w('')
        mi = c.get('magnitude_inputs', {})
        w(f'Notes. Magnitude: minutes excluded by the strict cut {mi.get("minutes_excluded_by_strict_cut")}, so the strict inputs are the current ones (a second summation differs from the bot\'s cache by float rounding only, max relative {mi.get("max_rel_diff_rv_float")}). '
          f'Core (v7): decision days whose Coin Metrics rows were not published by D+1 00:05: {", ".join(c.get("v7_affected_days", [])) or "none"}; the neutral rebuild reproduces the cached target (max abs diff {c.get("v7_neutral_build_max_abs_diff")}); '
          f'days on which the confirmed target differs: {c["sources"]["v7 (core target)"].get("days_target_differs")}. Board grading of v7: exposure lean (>= 0.5 up, 0 down) over 30 days with the board\'s needed move (0.5% or a quarter of the usual 30-day move). ')
        p9 = c['sources'].get('p9_dir0e (4-hour engine, rich model)', {})
        w(f'p9: hours whose on-chain row was not yet published {p9.get("hours_with_unpublished_row")}, hours with differing features {p9.get("hours_differing_features")}, fits {p9.get("fits")}; protocol: {p9.get("protocol")}. ')
        g = c['sources'].get('gbm28', {}); w(f'gbm28 / analog2: features {g.get("features")}; funding dropped by the model\'s own >50%-coverage rule: {g.get("funding_dropped")}; rows with an unpublished input {g.get("rows_with_unpublished_input")}. ')
        sw = [v for k, v in c['sources'].items() if k.startswith('swing')]
        if sw: w(f'swing: rows whose core input differs under strict alignment {sw[0].get("rows_core_differs")} of {sw[0].get("rows_scored")} scored; {sw[0].get("protocol")}. ')
        w('Crowd: current = the history\'s join (row D-1 on day D), strict = the collector\'s publication rule (row D-2); graded as the board does (lean for 7 days, needed move).\n')
        for k, b_ in enumerate(c.get('v7_builds', [])):
            w(f'- v7 strict build {k + 1}: unpublished rows {b_["unpublished_rows"]}, decision days {b_["decision_days"]}, E0 current {b_["e0_current"]}, strict {b_["e0_strict"]}')
        w('')
    # ------------------------------------------------------------------ D13.4
    if d:
        w('## D13.4 onchain_valuation-H14V: the Coin Metrics backfill (outcome-free stage)\n')
        sm = d['samples']
        w(f'Samples (split with AssetCompletionTime): backfilled {sm["backfilled"]["rows"]} rows {sm["backfilled"]["first"]}..{sm["backfilled"]["last"]} (completed in {", ".join(d["completion"]["backfilled_completion_months"])}); '
          f'near-first-published {sm["first"]["rows"]} rows {sm["first"]["first"]}..{sm["first"]["last"]} (completion lag median {d["completion"]["first_lag_days_median"]} days, max {d["completion"]["first_lag_days_max"]}). '
          'Changes need both ends in the same sample. No return outcome is used.\n')
        w('| column / feature | kind | n backfilled | n first | KS D | KS p | flagged (p < 0.01 on changes) | p with n_eff (ref.) | share beyond 1st/99th pct (ref.) | median backfilled | median first |')
        w('|---|---|---|---|---|---|---|---|---|---|---|')
        for t in d['tests']:
            fl = t['kind'] != 'level' and t['p'] is not None and t['p'] < .01
            w(f'| {t["name"]} | {t["kind"]} | {t["n_backfilled"]} | {t["n_first"]} | {f(t["ks"])} | {format(t["p"], ".2e") if t["p"] is not None else "-"} | {"FLAGGED" if fl else ("-" if t["kind"] == "level" else "no")} | '
              f'{format(t["p_eff_ref"], ".2e") if t.get("p_eff_ref") is not None else "-"} | {f(t.get("share_beyond_1_99_ref"), 1, True)} | {f(t.get("median_backfilled"), 4)} | {f(t.get("median_first"), 4)} |')
        w('')
        w('Levels differ by construction (hash rate, supply and activity grow), so the rule reads only changes. Plain KS assumes independent draws; 30-day changes overlap, '
          'which makes the plain p far too small; the effective-sample p (n/30, n/7) is printed for reference and does not change the rule.\n')
        neff = [t['name'] for t in d['tests'] if t['kind'] != 'level' and t.get('p_eff_ref') is not None and t['p_eff_ref'] < .01]
        w(f'**How to read the flags.** The two samples are also two eras, so a KS difference cannot be laid on the backfill alone: supply growth halves at each halving (2020-05, 2024-04), which shifts SplyCur\'s 30-day change '
          f'whatever the publication status, and hash-rate and activity growth differ between 2018-2021 and 2021-2026. With the effective sample size only {", ".join(neff) if neff else "none"} remain below 0.01. '
          'The flags trigger the pre-registered consequence (report the 2021-03+ subsample beside the full one), which B8.1 already requires; stage 2 of the hypothesis (refit the core without a flagged column) is not part of this PREREG.\n')
    # ------------------------------------------------------------------ deviations
    w('## Deviations and interpretations (2.14)\n')
    dyn = dyn_deviations(R)
    for line in DEVIATIONS:
        w(f'- {line}')
        if line.startswith('**D-D13-3'): w(f'  {dyn["D3"]}')
    for line in dyn['new']: w(f'- {line}')
    w('')
    w('## Verification log\n')
    w('Findings of the adversarial verifier on the first D13 report (all rated minor) and what was done:\n')
    for k, (what, outcome) in enumerate(VERIFICATION, 1): w(f'{k}. **{what}** Outcome: {outcome}')
    w('')
    # ------------------------------------------------------------------ trials
    w('## Trial records (2.9)\n')
    rows = [json.loads(l) for l in open(os.path.join(OUT, 'trials.jsonl')) if 'D13' in l]
    w('| kind | family | name | status | n | key (first 16) | note |'); w('|---|---|---|---|---|---|---|')
    for r in rows: w(f'| {r.get("kind")} | {r.get("family")} | {r.get("name")} | {r.get("status")} | {r.get("n", "-")} | {str(r.get("key"))[:16]} | {r.get("note") or ""} |')
    w('\nn (2.9): the D13 status lines written before the verification round carry no n (finding 5); the register is append-only, so they are not amended (n enters no count; '
      'trials.count counts a key once). From the D13.1 rerun on, every status line carries n: D13.1 the Bitstamp days 2015-2025 scored, D13.2 the Bitstamp-Binance sentinel days, '
      'D13.3 the leans or calls scored over the recomputed sources, D13.4 the near-first-published rows; sr is left empty (deterministic entries have no single t or Sharpe).')
    w('\nStatus semantics: D13.1 passed = an inverted asymmetry is shown in some year 2015-2025, failed = the rationale is absent; D13.3 passed = no leak in any source run; '
      'D13.2 and D13.4 have no pass bar (output and flag entries) and end at ran.\n')
    w('## Files\n')
    w('- research_V0.11/b_D13.py (the run), research_V0.11/b_D13_report.py (this report), research_V0.11/b_D13_egarch_synth.py (the synthetic check of the EGARCH fit, D-D13-11)')
    w('- out/D13/D13.json (every number; the first run\'s D13.1 result is kept under "superseded"), RESULTS_D13.md, D13_1_asymmetry_by_year.csv, D13_2_jumps_by_year.csv, D13_1_egarch_synthetic.json')
    w('- out/trials.jsonl (D13 lines appended); no download was made (out/downloads.jsonl unchanged)')
    open(os.path.join(OUTD, 'RESULTS_D13.md'), 'w').write('\n'.join(L) + '\n')
    print('written', os.path.join(OUTD, 'RESULTS_D13.md'))

def dyn_deviations(R):
    """the deviation texts that quote numbers of the verification-round rerun (read from D13.json, not typed)"""
    a = R['entries']['D13.1']; sup = next((v for k, v in R.get('superseded', {}).items() if k.startswith('D13.1|')), None)
    bs = {r['year']: r for r in a['venues']['bitstamp']}; bn = {r['year']: r for r in a['venues']['binance']}; rr = a['reference_readings']
    from math import erf, sqrt
    p1 = lambda z: 0.5 * (1 - erf(z / sqrt(2)))
    y1 = rr['one_sided_5pct']['shown_years']
    d3 = ('*Verification round:* the label depends on this reading. With one-sided 5% tests in the inverted direction the same rule gives '
          f'**{rr["one_sided_5pct"]["rationale"]}** (years {y1 or "none"}' + (
          f'; {y1[0]}: Bitstamp EGARCH z {bs[y1[0]]["egarch"]["z"]:.2f} (one-sided p {p1(bs[y1[0]]["egarch"]["z"]):.3f}) and SHAR fixed-b t {bs[y1[0]]["shar"]["t_fb"]:.2f} against the one-sided '
          f'Kiefer-Vogelsang value {bs[y1[0]]["shar"]["cv_fb_one"]:.2f}, the same point signs on Binance (z {bn[y1[0]]["egarch"]["z"]:.2f}, t {bn[y1[0]]["shar"]["t_fb"]:.2f})' if y1 else '') +
          f'), and the literal point-sign reading gives **{rr["point_sign"]["rationale"]}** ({len(rr["point_sign"]["shown_years"])} Bitstamp years: {rr["point_sign"]["shown_years"]}). '
          'The two-sided choice was fixed in the module docstring before the first run and is the conventional one, so the recorded label stays "absent"; the consequence is only the '
          'label B6.2 prints, and books_systematic-H3 stays closed under every reading. Both reference readings are printed beside the rule in the D13.1 table.')
    chg = []
    if sup:
        for v in ('bitstamp', 'binance'):
            old = {r['year']: r['egarch'] for r in sup['venues'][v]}
            for r in a['venues'][v]:
                e = r['egarch']; o = old.get(r['year'], {})
                if o and abs(e['ll'] - o['ll']) > .005:
                    chg.append(f'{v.capitalize()} {r["year"]}: ll {o["ll"]:.3f} -> {e["ll"]:.3f}, g {o["gamma"]:+.3f} (z {o["z"]:+.2f}) -> {e["gamma"]:+.3f} (z {e["z"]:+.2f}), beta {e["beta"]:.3f}, '
                               f'Lyapunov {e["lyapunov"]:.3f}, reached by {e["n_reach_best"]} of {e["n_starts"]} starts')
    zch = []
    if sup:
        for v in ('bitstamp', 'binance'):
            old = {r['year']: r['egarch'] for r in sup['venues'][v]}
            for r in a['venues'][v]:
                e = r['egarch']; o = old.get(r['year'], {})
                if o and abs(e['ll'] - o['ll']) <= .005: zch.append((abs(e['z'] - o['z']), v, r['year'], o['z'], e['z'], e['ll'] - o['ll']))
    zm = max(zch) if zch else None
    zmsg = ('' if zm is None else f'Every other year reproduces the first run\'s ll to 3 decimals; z moves by at most {zm[0]:.3f} ({zm[1].capitalize()} {zm[2]}: {zm[3]:.3f} -> {zm[4]:.3f}, '
            f'with the ll {zm[5]:+.4f}), through the SE method and the tighter optimum. ')
    allfits = [r['egarch'] for v in ('bitstamp', 'binance') for r in a['venues'][v]]
    n_reg = sum(1 for e in allfits if e.get('ok')); n_ne = len(allfits) - n_reg
    S = json.load(open(os.path.join(OUTD, 'D13_1_egarch_synthetic.json')))['summary'] if os.path.exists(os.path.join(OUTD, 'D13_1_egarch_synthetic.json')) else None
    rerun = next((x for x in R.get('reruns', []) if x['entry'] == 'D13.1'), {})
    synth = ('' if not S else
             f'On {S["fits"]} synthetic EGARCH years (b_D13_egarch_synth.py; 365 days, Student-t innovations) the unconstrained global maximum of this likelihood was non-invertible in '
             f'{S["brute_global_max_not_invertible"]} (spurious maxima, mostly with beta near -1 or 1), and in {S["not_estimable"]} the best invertible point was a knife-edge, non-regular point near the '
             f'invertibility edge whose z would have been {sorted(S["not_estimable_z_abs"], reverse=True)[:6]} in absolute value (true g between -0.15 and 0.1); where the brute-force maximum was invertible '
             f'({S["brute_global_max_invertible"]} years) the new fit matched or beat it in {S["fit_matches_or_beats_brute_where_brute_invertible"]}. ')
    d11 = ('**D-D13-11 EGARCH optimizer fix and counted rerun of D13.1 (verification round).** The verifier found that in 3 of 13 Bitstamp years the first run\'s EGARCH fit was not the '
           'maximum of the likelihood although it was flagged converged and not at a bound (4 L-BFGS-B starts with finite-difference gradients, the lowest res.fun kept; in 2015 the "fit" was the '
           'unmoved second start, alpha 0.2, gamma 0.05, beta 0.9; 2014 a local optimum; 2018 slightly off). Fix (b_D13.egarch_fit, fixed on synthetic data before the rerun): the exact score by '
           'recursion as the gradient (checked against finite differences); 204 starts (an 80-point grid with omega = (1 - beta) times the sample log variance, the 4 old starts, 120 seeded random '
           'ones); an end equal to its start is rejected; an end is admissible only if the volatility filter is invertible along the fitted path (empirical Lyapunov exponent < 0; Straumann-Mikosch '
           '2006, Wintenberger 2013) and never touches the +-50 guard; the 5 best distinct admissible ends are polished (tight L-BFGS-B, then safeguarded Newton steps); the best is used only if it '
           'is a regular maximum (Hessian negative definite, Newton step to the stationary point at most 0.01 standard errors), otherwise the year\'s EGARCH is "not estimable" and counts as not '
           'significant. The sandwich SE now uses the exact per-day scores and a Hessian from differences of the exact score. The two admissibility conditions go beyond the verifier\'s suggestion; '
           'they were added because o' + synth[1:] +
           f'On the real data all {len(allfits)} fits (Bitstamp 2014-2026, Binance 2017-2026) are invertible regular maxima ({n_ne} not estimable). Rerun registered as kind variant '
           f'(key {rerun.get("key", "-")[:16]}, {rerun.get("t", "-")} UTC; no second vault_open: 2.9 counts one per batch). Fits that changed: ' + ('; '.join(chg) if chg else 'none') + '. '
           'These optima equal the verifier\'s independent multi-start search to 3 decimals in ll. Bitstamp 2018\'s z of -2.92 differs from the verifier\'s -2.99 through the SE method only: at the '
           'same estimate the first run\'s finite-difference Hessian and scores give z -2.99 and the exact-score ones -2.92 (the fit sits close to the invertibility edge, where the two differ; checked '
           'after the rerun, D-D13-11 changes neither). ' + zmsg +
           'The SHAR and correlation columns are unchanged (same code and draws). The verdict is unchanged (absent). The descriptive leverage observation now includes Bitstamp 2014 '
           '(EGARCH and SHAR; 2014 lies outside the rule\'s years). Caveats: Bitstamp 2014 and 2018 sit near the invertibility edge with beta near 1 and are reached by only 1 and 2 of 204 starts; and '
           + ('' if not S else f'the synthetic check shows the EGARCH z is oversized at 365 days with heavy tails: a true g = 0 was rejected at two-sided 5% in {S["null_gamma0_rejected_two_sided_5pct"]} '
              f'of {S["null_gamma0_regular"]} regular fits, and |g - g_true| / SE averaged {S["mean_abs_standardized_error_regular"]} (0.80 expected), so ') +
           'a single EGARCH significance, in either direction, is weak evidence. Record note: the registered config string of the rerun says "Nelder-Mead polish"; the code that ran polishes with '
           'L-BFGS-B and Newton steps (a Nelder-Mead polish was tried on synthetic data during the fix and dropped because it climbed onto knife-edge points; the string was not updated before '
           'registration). The key binds b_D13.py by its hash and reproduces from the file as it stands, so the record is unambiguous.')
    d12 = ('**D-D13-12 n in the trial records (verification round).** Section 2.9 asks for n (and sr) on the status line after a run; the first D13 status lines had neither. From the D13.1 rerun on, '
           'b_D13.main writes n on every ran / passed / failed line (n_obs: D13.1 the Bitstamp days 2015-2025 scored; D13.2 the Bitstamp-Binance sentinel days; D13.3 the leans or calls scored; D13.4 the '
           'near-first-published rows). sr stays empty: these deterministic entries have no single t or Sharpe. The earlier lines are not amended (the register is append-only; n enters no count).')
    d13 = ('**D-D13-13 Arena inventory row (verification round).** The D13.3 inventory row of the arena named only the Coin Metrics timing; it also reads metrics_daily.csv (oi, taker, top) with the '
           'default 1-day lag while the collector holds only the file of two days earlier, the join that failed for top_vs_crowd. The row (b_D13.INVENTORY) and the verdict line now say so. The arena '
           'is not run, so no number changes and D13.3 is not rerun; the stored D13.3 output keeps the run\'s text and this report appends the amendment, marked.')
    return dict(D3=d3, new=[d11, d12, d13])

VERIFICATION = [
    ('D13.1 EGARCH optimizer bug (3 of 13 Bitstamp years not at the maximum; 2015 an unmoved start).',
     'fixed (D-D13-11): exact-score multi-start fit with unmoved ends rejected, the invertible region, a polish and a regular-maximum gate, checked on 48 synthetic years; D13.1 rerun in full as a '
     'counted variant; the tables, the leverage observation (Bitstamp 2014 added) and the CSV are corrected; the first run\'s D13.1 result is kept in D13.json under "superseded". The three '
     'optima now equal the verifier\'s. The verdict (absent) is unchanged.'),
    ('The "absent" verdict depends on the two-sided reading, and this was not disclosed.',
     'accepted: the verdict line and D-D13-3 now state that a one-sided 5% reading gives "present" (2023, EGARCH and SHAR on Bitstamp, same signs on Binance) and that the point-sign reading also '
     'gives "present"; both readings are computed in the rerun and printed beside the rule. The recorded label stays "absent" (the two-sided rule was fixed before the first run).'),
    ('The R4 sentinel threshold theta* = 11.50 sits on a knife-edge.',
     'accepted: the margin (28 single-venue alarm days of 2899 on Bitstamp against a bar of 28.99) and the non-monotonicity are stated next to theta*, with the advice to read the shadow default as '
     'about 11-12. No number changes, so D13.2 is not rerun.'),
    ('The arena inventory row omits the metrics_daily D-1 against D-2 timing.',
     'accepted (D-D13-13): the row and the D13.3 verdict line are amended. The arena is not run, so no number changes and D13.3 is not rerun.'),
    ('The D13 trial records omit n.',
     'accepted (D-D13-12): from the D13.1 rerun every status line carries n; the earlier lines are left as written (append-only register, n enters no count).'),
]

ARENA_AMEND = ('; the Binance daily metrics (oi, taker, top from metrics_daily.csv) take the default 1-day lag (LAG.get(name, 1)) while the collector (j_vision) fetches '
               'a day\'s file only two days later, so the history reads row D-1 on day D where the live bot has row D-2, the join that failed the rule for top_vs_crowd '
               '[added in the verification round; b_D13.INVENTORY now carries it too]')

DEVIATIONS = [
    '**D-D13-1 Crash fix and counted rerun.** The registered run crashed in D13.2 (a pandas accessor in the jump summary: `.year` on a Series) and in D13.3 '
    '(a tz-naive against tz-aware comparison in a check inside the gbm28 part); neither entry had produced a result. Both were fixed and the two entries were rerun '
    'in full under new keys registered as kind variant with a note (2.9); D13.4 is from the first run and uses none of the changed lines (D13.1 was also from the first run until the verification round, D-D13-11). Before the rerun '
    'the remaining code paths of D13.2 and D13.3 were exercised end to end on synthetic inputs (2.13). No result of any D13 entry had been read when the fixes were made.',
    '**D-D13-2 Daily close in D13.1.** The three estimators use the close at the end of the RV5 day (the 00:00 UTC close, 2.2\'s robustness variant), not the engine close: '
    'the engine close is one minute later and would make r_t overlap the next day\'s RV by one minute, a small look-ahead inside corr(r_t, dlogRV_t+1).',
    '**D-D13-3 "Shows the inverted asymmetry" (D13.1).** PREREG says "shows"; the hypothesis\'s own note says "a significant inverted sign". Read as: at least 2 of 3 '
    'estimators inverted with a two-sided 5% test on Bitstamp, and, for 2018-2025, the same point sign on Binance (B7.1\'s same-sign venue check). The point-sign-only count '
    'is printed for reference. Fixed in the module before the run.',
    '**D-D13-4 Choices PREREG leaves open in D13.2.** Lee-Mykland window K = ceil(sqrt(252 x returns a day)) (the paper\'s rule: 270 at 5 minutes, 603 at 1 minute), no '
    'intraday-periodicity filter, BH at q = 5% over all tested returns of a venue and frequency, coincidence within 5 minutes; the sentinel statistic as written in '
    'volatility_regimes-R4 with Bitstamp\'s trailing-365-day slot shares; threshold grid 3.00..50.00 by 0.25 and the single-venue rule of the note (<= 1% of days, every venue). '
    'Zero returns (stale prices or quotes) lower the local bipower estimate and can inflate detections; their share is printed per venue and year.',
    '**D-D13-5 Scope of D13.3.** "Every board and magnitude feature that mixes timeframes" was read as every source of engine.consensus_sources and of the decision board. '
    'Sources were recomputed where a daily or on-chain input enters a decision and the source can be rebuilt from btc.sqlite, cm_btc.csv and research_cache with code '
    'ported from app/ (read as text; modules outside the batch-L snapshot are never imported, 2.1). Not run, with reasons: the combined direction forecast (its learning '
    'layer needs owner-PC files outside the snapshot), the AI brains (no reproducible history), the arena (needs the fear-and-greed index, not reachable, and a '
    'state-dependent population). gbm28 and analog2 are run without the fear-and-greed series (the bot\'s own configuration when it lacks the file); their funding column '
    'is dropped by the models\' own >50%-coverage rule over 2011-2025. Walk-forward protocols the bot leaves to live state were fixed here: p9 refits quarterly from '
    '2016-01-01 on rows to 72 hours before the refit; swing uses its own yearly walk-forward for the selected setup. Strict = the current join with inputs delayed to their '
    'publication (never newer), so a difference can only come from information used before it was published.',
    '**D-D13-6 Coin Metrics publication times.** Rows of the February-2021 backfill have no first-publication time; the strict joins give them their date + the 99th '
    'percentile of the measured 2021-03..2026-05 completion lag. D13.3 therefore cannot audit pre-2021 point-in-time status; D13.4 is the stage that addresses the backfill.',
    '**D-D13-7 D13.4 details.** 30-day changes are log changes (as the core\'s features), both ends in the same sample; the effective-sample KS p and the tail shares are '
    'reference columns from the hypothesis\'s note, not part of the PREREG rule.',
    '**D-D13-8 Download location (as D-L1).** No download was needed for D13 (all inputs on disk).',
    '**D-D13-9 Second fix and rerun of D13.3.** Reading the first rerun\'s D13.3 output showed two implementation errors against the module\'s own pre-run specification: '
    '(a) the p9 strict on-chain join built its index with DatetimeIndex(values), which dropped the time zone, so every strict on-chain feature was NaN (all 104,640 hours '
    'differed, and the "strict" rich model was in fact a model without on-chain inputs; it scored d hit +0.22 points); (b) the publication-time rule counted rows dated '
    '2021-02-16..2021-02-25, which were completed in the backfill batch of 2021-02-26, as late first publications, whereas the docstring gives backfill rows the imputed '
    'time (in the first rerun this added 8 v7 decision days, with E0 changed on one day, 2021-02-24, and the confirmed target on none). Both were fixed (the strict join '
    'now also checks that features differ only on hours whose row was unpublished), verified on synthetic data with a planted late batch, and D13.3 was rerun in full as a '
    'second counted variant. Results that do not use these lines (magnitude, HAR, gbm28, analog2, crowd, swing) are reproduced exactly; the first rerun\'s D13.3 status line '
    '(failed, on top_vs_crowd) stays in the register and is superseded by the second; its output is not kept (its numbers that differ are quoted here).',
    '**D-D13-10 Tolerance rule, not a test.** D13.3\'s rule is a fixed tolerance (|d hit| < 0.5 point), not a significance test. For the crowd sources, about 700 leans of '
    '7 days (about 100 independent weeks) carry a sampling SE of several points, so a difference of about 1 point is within noise; the rule is applied as written regardless.',
]

if __name__ == '__main__':
    main()
