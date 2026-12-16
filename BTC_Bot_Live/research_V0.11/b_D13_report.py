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
      f'D13.2 and D13.3 were rerun after a crash fix (deviation D-D13-1). Deterministic entries, family `deterministic` (PREREG section 14 and 26).\n')
    # ------------------------------------------------------------------ verdict
    w('## Verdict\n')
    a = E.get('D13.1'); b = E.get('D13.2'); c = E.get('D13.3'); d = E.get('D13.4')
    if a:
        w(f'- **D13.1 volatility_regimes-H11V: the inverted-asymmetry rationale is recorded as {a["rationale"].upper()}.** '
          + (f'Years after 2014 that show the inverted asymmetry (at least 2 of 3 estimators significantly inverted on Bitstamp, Binance of the same sign): {a["shown_years"]}. ' if a['shown_years'] else
             'No year 2015-2025 shows the inverted asymmetry in at least 2 of the 3 estimators (two-sided 5%, Bitstamp, with the Binance same-sign check). ')
          + 'Consequence (PREREG D13.1): B6.2 is read with this label; books_systematic-H3 stays closed. 2026 (S3) is reported only.')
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
          'One timing violation was found in code that could not be scored here: the arena reads Coin Metrics rows from 00:00 of the next day, before they are published (see D13.3).')
    if d:
        w(f'- **D13.4 onchain_valuation-H14V: flagged ' + (', '.join(d['flagged']) if d['flagged'] else 'none') + '.** Rule: KS p < 0.01 on 30-day changes (and the 7-day net-flow feature). '
          'Consequence: B8.1 and any V7ns ex_flow analysis report the 2021-03+ subsample beside the full one (B8.1 already requires it in its pass rule).')
    w('- **Vault:** D13.1 reports 2026 and D13.4 reads Coin Metrics rows of its S3 (2025-12-09..2026-05-23), so one vault_open trial is counted (vault_2025).\n')
    # ------------------------------------------------------------------ D13.1
    if a:
        w('## D13.1 volatility_regimes-H11V: return-volatility asymmetry by year\n')
        w('Estimators per calendar year (daily returns and RV5 on the UTC-day 5-minute grid): EGARCH(1,1) asymmetry term g (Gaussian QMLE, sandwich SE); SHAR (Patton-Sheppard, levels) '
          'contrast b+ - b- (RS+ vs RS-), fixed-b HAC t (Bartlett, b = 0.1; two-sided 5% critical value 2.26) with Newey-West (lag 10) p beside it; corr(r_t, dlogRV5_t+1) with a '
          'stationary-bootstrap 95% CI. Inverted = g > 0, b+ > b-, corr > 0. "sig" = inverted with a two-sided 5% test. Leverage-sign significance is listed too.\n')
        rows = []
        for v in ('bitstamp', 'binance'):
            w(f'**{v.capitalize()}**\n')
            w('| year | days | EGARCH g | z | SHAR b+ - b- | t fixed-b | NW p | corr | 95% CI | inverted sig (E/S/C) | n sig | leverage sig (E/S/C) | shows |')
            w('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
            for r in a['venues'][v]:
                eg = r['egarch']; sh = r['shar']; co = r['corr']; iv = r['inverted_sig']; lv = r['leverage_sig']
                lab = str(r['year']) + (' (S3)' if r['year'] == 2026 else '') + (' (from 08-18)' if v == 'binance' and r['year'] == 2017 else '')
                w(f'| {lab} | {r["n_days"]} | {f(eg.get("gamma"))} | {f(eg.get("z"), 2)} | {f(sh["est"], 3)} | {f(sh["t_fb"], 2)} | {f(sh["p_nw"], 3)} | {f(co["est"])} | [{f(co["lo"])}, {f(co["hi"])}] | '
                  f'{"".join("Y" if iv[k] else "." for k in ("egarch", "shar", "corr"))} | {r["n_inverted_sig"]} | {"".join("Y" if lv[k] else "." for k in ("egarch", "shar", "corr"))} | {f(r["shows"])} |')
                rows.append(dict(venue=v, year=r['year'], days=r['n_days'], egarch_gamma=eg.get('gamma'), egarch_z=eg.get('z'), egarch_p=eg.get('p'), egarch_alpha=eg.get('alpha'), egarch_beta=eg.get('beta'),
                                 egarch_converged=eg.get('converged'), egarch_at_bound=eg.get('at_bound'), shar_diff=sh['est'], shar_t_fixedb=sh['t_fb'], shar_t_nw=sh['t_nw'], shar_p_nw=sh['p_nw'],
                                 corr=co['est'], corr_lo=co['lo'], corr_hi=co['hi'], corr_block=co['block'], inv_sig_egarch=iv['egarch'], inv_sig_shar=iv['shar'], inv_sig_corr=iv['corr'],
                                 lev_sig_egarch=lv['egarch'], lev_sig_shar=lv['shar'], lev_sig_corr=lv['corr'], n_inverted_sig=r['n_inverted_sig'], n_inverted_sign=r['n_inverted_sign'], shows=r['shows']))
            w('')
        pd.DataFrame(rows).to_csv(os.path.join(OUTD, 'D13_1_asymmetry_by_year.csv'), index=False)
        w('Rule reading per year (2015-2025):\n')
        w('| year | Bitstamp sig estimators | Bitstamp shows | Binance same point sign | shows | Binance alone shows |')
        w('|---|---|---|---|---|---|')
        for Y, x in sorted(a['years'].items(), key=lambda t: int(t[0])):
            w(f'| {Y} | {", ".join(x["bitstamp_sig"]) or "-"} | {f(x["bitstamp_shows"])} | {f(x["binance_same_sign"]) if x["binance_same_sign"] is not None else "n/a"} | {f(x["shows"])} | {f(x["binance_shows_alone"]) if x["binance_shows_alone"] is not None else "n/a"} |')
        w('')
        lev = {v: [r['year'] for r in a['venues'][v] if r['year'] <= 2025 and sum(r['leverage_sig'].values()) >= 2] for v in ('bitstamp', 'binance')}
        w(f'Observation (descriptive, no rule attached): years in which at least 2 of 3 estimators show the equity-type leverage sign (negative shocks raise volatility) with a two-sided 5% test: '
          f'Bitstamp {lev["bitstamp"] or "none"}, Binance {lev["binance"] or "none"}; 2026 (S3) shows it in 3 of 3 on Bitstamp. Over 2014-2026 the significant signs in these data point to the leverage effect more often than to the inverted one; '
          'the significant inverted signs (the SHAR contrast in 2023 on both venues, the correlation in 2017 on Bitstamp and in 2019 on Binance) are isolated single estimators.\n')
        n_sign = {v: sum(1 for r in a['venues'][v] if 2015 <= r['year'] <= 2025 and r['n_inverted_sign'] >= 2) for v in ('bitstamp', 'binance')}
        w(f'Reference (not the rule): years 2015-2025 with at least 2 of 3 point estimates of the inverted sign, regardless of significance: Bitstamp {n_sign["bitstamp"]}, Binance {n_sign["binance"]} (of the years each covers). '
          f'2026 (S3, reported only): Bitstamp {a["s3_2026"]["bitstamp"]["n_inverted_sig"]} significantly inverted estimators, Binance {a["s3_2026"]["binance"]["n_inverted_sig"]}. '
          f'Check: the RV5 built here equals lib.rv5_daily on {a["checks"].get("rv5_vs_lib_days")} days (max relative difference {a["checks"].get("rv5_vs_lib_max_rel")}).\n')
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
            w(f'| {x["source"]} | {x["where"]} | {x["kind"]} | {x["inputs"]} | {x["current_join"]} | {x["strict"]} | {x["status"]} |')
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
    for line in DEVIATIONS: w(f'- {line}')
    w('')
    # ------------------------------------------------------------------ trials
    w('## Trial records (2.9)\n')
    rows = [json.loads(l) for l in open(os.path.join(OUT, 'trials.jsonl')) if 'D13' in l]
    w('| kind | family | name | status | key (first 16) | note |'); w('|---|---|---|---|---|---|')
    for r in rows: w(f'| {r.get("kind")} | {r.get("family")} | {r.get("name")} | {r.get("status")} | {str(r.get("key"))[:16]} | {r.get("note") or ""} |')
    w('\nStatus semantics: D13.1 passed = an inverted asymmetry is shown in some year 2015-2025, failed = the rationale is absent; D13.3 passed = no leak in any source run; '
      'D13.2 and D13.4 have no pass bar (output and flag entries) and end at ran.\n')
    w('## Files\n')
    w('- research_V0.11/b_D13.py (the run), research_V0.11/b_D13_report.py (this report)')
    w('- out/D13/D13.json (every number), RESULTS_D13.md, D13_1_asymmetry_by_year.csv, D13_2_jumps_by_year.csv')
    w('- out/trials.jsonl (D13 lines appended); no download was made (out/downloads.jsonl unchanged)')
    open(os.path.join(OUTD, 'RESULTS_D13.md'), 'w').write('\n'.join(L) + '\n')
    print('written', os.path.join(OUTD, 'RESULTS_D13.md'))

DEVIATIONS = [
    '**D-D13-1 Crash fix and counted rerun.** The registered run crashed in D13.2 (a pandas accessor in the jump summary: `.year` on a Series) and in D13.3 '
    '(a tz-naive against tz-aware comparison in a check inside the gbm28 part); neither entry had produced a result. Both were fixed and the two entries were rerun '
    'in full under new keys registered as kind variant with a note (2.9); D13.1 and D13.4 are from the first run and use none of the changed lines. Before the rerun '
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
