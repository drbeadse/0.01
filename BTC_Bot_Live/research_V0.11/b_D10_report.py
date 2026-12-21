"""writes out/D10/RESULTS_D10.md from out/D10/D10.json and the register (no computation on data)"""
import os, sys, json, hashlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); OUTD = os.path.join(OUT, 'D10')
d = json.load(open(os.path.join(OUTD, 'D10.json')))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
L = []
w = L.append


def f(x, n=3):
    if x is None: return '-'
    if isinstance(x, bool): return 'yes' if x else 'no'
    if isinstance(x, (int,)): return f'{x:,}'
    try: return f'{float(x):.{n}f}'
    except Exception: return str(x)


def pct(x, n=1): return '-' if x is None else f'{100 * float(x):.{n}f}%'


D101, D102, D103, D104, D105, D106 = (d.get(k) for k in ('D101', 'D102', 'D103', 'D104', 'D105', 'D106'))
reg = [json.loads(x) for x in open(os.path.join(OUT, 'trials.jsonl'))]
mine = [r for r in reg if '(batch D10)' in (r.get('name') or '') or r.get('key') == 'vault_open|research_V0.11|D10']

# ------------------------------------------------------------------------------------------------ verdicts
v1 = D101['summary'] if D101 else None
verd = []
if D101:
    s = v1['by_kind']
    verd.append(('D10.1', 'rule_enforcement_reliability-H3', 'decision rule met: the data-quality gate must sit before the daily decision' if v1['rule_met'] else 'decision rule not met (no kind above 1%)',
                 'share of injected days whose confirmed target changes (to 2025-12-08): ' + '; '.join(f"{k} {pct(v.get('share_any_end'))}" for k, v in s.items())))
if D102:
    p = D102['prereg_pool']
    verd.append(('D10.2', 'rule_enforcement_reliability-H4V (+H4)', 'NOT met' if not D102['met'] else 'met',
                 f"pooled false alerts/week: H4V {f(p['h4v']['pooled']['per_week'])} vs frozen g = 2 rule {f(p['frozen']['pooled']['per_week'])} on the same runs (published 0.45); every primary fault no later: {f(D102['catalogue']['all_no_later'])}"))
if D103:
    verd.append(('D10.3', 'patents_formal-H6', 'NOT met' if not D103['met'] else 'met',
                 'faults detected within 1 cycle at 85 USD: ' + ', '.join(f"{k} {pct(v.get('within1_level'), 0)}" for k, v in D103['85.0']['main']['faults'].items()) + f"; false trips/yr {f(D103['85.0']['main']['clean']['per_year_level'], 2)}"))
if D104:
    verd.append(('D10.4', 'patents_formal-H9V (+H1, microstructure_orderflow-H12V)', ('met by arm ' + ', '.join(a for a, v in D104['arms'].items() if v['met'] and v.get('met_per_order'))) if D104['met'] else 'NOT met',
                 '; '.join(f"arm {a}: false alarms {pct(v['false_share'], 3)}, detection of errors >= 1% {pct(v['det_rate'], 2)} per point, {pct(v.get('det_rate_orders'), 2)} per order" for a, v in D104['arms'].items()) + f"; composite reference adopted on the main window (B, C): {D104['composite_adopted']}, not in S3"))
if D105:
    verd.append(('D10.5', 'patents_formal-H13V', 'met' if D105['met'] else 'NOT met',
                 f"canonical false mismatches {D105['canonical_false_mismatch']} of {D105['comparisons']}; raw {D105['raw_false_mismatch']} of {D105['comparisons']}; detection {D105['injections_total'] and sum(v['detected'] for v in D105['injections'].values())} of {D105['injections_total']}"))
if D106:
    verd.append(('D10.6', 'oss_bots_architecture-H4', 'met' if D106['met'] else 'NOT met',
                 'live warm-up = full history (0 days by the full-path check); days with |exposure diff| > 0.01 at 85 USD: ' + ', '.join(f"W{W} {D106[f'W{W}']['runs']['85.0']['exp_gt_001']}" for W in (100, 200, 400, 800)) + f"; smallest invariant W {D106['smallest_invariant_W']}"))

w('# RESULTS_D10: data-integrity and price guards (PREREG section 24)\n')
w('Batch D10 of research_V0.11. All six entries are deterministic (family `deterministic`). Code: `b_D10.py` (driver; every choice PREREG leaves open is fixed in its docstring as D-D10-1..17), `b_D10_core.py` (the V7 target rebuild and the data-quality monitor), `guards_ref_d10.py` (the reference guards) and `b_D10_report.py` (this file).\n')
w('**Runs.**')
w('- First registered run: 2026-12-17 14:56-14:57 UTC. D10.2 completed. The other five arms stopped at their first data read with a code error, before computing anything (D-D10-14).')
w('- Counted rerun of D10.1, D10.3, D10.4, D10.5 and D10.6: from 15:10 UTC. D10.3 raised again at its first line (D-D10-15).')
w('- Counted rerun of D10.3 alone, after that.')
w('- Counted rerun of D10.4 after a bug fix in its error pool (D-D10-16).')
w('- A final counted rerun of D10.4 that adds the per-order detection count (D-D10-17).')
w(f"- PREREG.md SHA-256 before every run and after the last: {d.get('prereg_sha256', '')[:16]}... / {d.get('prereg_sha256_end', '')[:16]}... (unchanged). PREREG.md and lib.py were not edited.\n")
w(f"**What is tested.** V0.11 has not shipped any of these mechanisms. The bot copy taken for this batch (`cache/botcopy/D10`, copied {d['botcopy']['copied_at']}, manifest SHA-256 {d['botcopy']['manifest'][:16]}...) has:")
w('- a static price pause: CEX.IO mid against Bitstamp, `price_check_pct` 2%;')
w('- an "unexplained held USD" warning.')
w('It has no P&L brake, no dual-band collar, no burn-rate alerting, no decision-replay hash and no data-quality gate before the daily decision. So, as PREREG section 14 requires, every guard entry runs on a reference implementation (`guards_ref_d10.py`), and this same test becomes the acceptance test of the V0.11 implementation. D10.1 and D10.6 test the V7ns engine itself (lib_engine, the frozen V7 through batch L\'s transformation).\n')
w('**Global rule 2.12** binds every guard here: no guard blocks or delays an exposure-reducing sell. A "deny" on a sell is an alert, and the sell goes out (the D8 convention).\n')
w('## Verdicts\n')
w('| entry | hypothesis | verdict | key numbers |')
w('|---|---|---|---|')
for a, h, v, k in verd: w(f'| {a} | {h} | {v} | {k} |')
w('')

# ------------------------------------------------------------------------------------------------ D10.1
if D101:
    s = v1['by_kind']; mon = D101['monitor']; cl = mon['clean']
    w('## D10.1 rule_enforcement_reliability-H3: does one bad bar change the daily decision?\n')
    w(f"**Set-up (D-D10-2, D-D10-3).** One corruption per run on a grid of {D101['grid_days']} days, every 14 days from 2014-01-01 + {D101['grid_offset']} days to 2025-12-04, each of six kinds on every grid day ({len(D101['runs'])} runs). The kinds:")
    w('- spike_up and spike_dn: the day\'s closing Bitstamp minute x 1.10 or x 0.90;')
    w('- stale2h: the last 2 hours of the day repeat the bar before them;')
    w('- missing: the day\'s minutes are absent;')
    w('- oc_x10: one Coin Metrics value x 10, the column rotating over the 7 that the features read;')
    w('- oc_stale4: four Coin Metrics rows repeat the row before them.\n')
    w('"Target" is the confirmed core target Ec, the one the engine trades to. It is compared with the clean run on every decision day from the injection to 2025-12-08.\n')
    w(f"The target is rebuilt by a fast path (`b_D10_core.core_E`): quarters whose refit date lies before the first changed row reuse the clean fit. Checks:")
    w(f"- the clean rebuild equals cache/I.pkl's E0 exactly (max |dE| {D101['clean_E0_check_max_abs']});")
    w('- the fast path equals a full rebuild on 6 development days off the grid, one per kind (max |dE| 0).\n')
    w('| kind | runs | changes Ec on any day to 2025-12-08 (primary) | changes Ec on the days that read it directly | within 30 days | changes E0 (unconfirmed) | mean share of decision days changed | most days changed by one run |')
    w('|---|---|---|---|---|---|---|---|')
    for k, v in s.items():
        if not v.get('n'): w(f'| {k} | 0 | - | - | - | - | - | - |'); continue
        w(f"| {k} | {v['n']} | {pct(v['share_any_end'])} | {pct(v['share_imm'])} | {pct(v['share_30'])} | {pct(v['share_E0_any'])} | {pct(v['mean_share_days'], 2)} | {v['max_days']} |")
    nop = {k: v.get('noop') for k, v in s.items() if v.get('noop')}
    if nop: w(f"\nNo-op injections (nothing to corrupt on that day, left out of the shares): {nop}.")
    w(f"\nThe directly-reading days are D and D+1 for the minute kinds, D..D+2 for oc_x10 (the row of D is first read on D+1) and D..D+5 for oc_stale4.\n")
    trig = [k for k, t in v1['triggers'].items() if t]
    w(f"**Decision rule (PREREG): {'met' if v1['rule_met'] else 'not met'}.** Kinds above 1% of injected days on the primary reading: {', '.join(trig) if trig else 'none'}. Under the other readings:")
    w(f"- the directly-reading days: {', '.join(k for k, t in v1['triggers_immediate'].items() if t) or 'none'};")
    w(f"- within 30 days: {', '.join(k for k, t in v1['triggers_30d'].items() if t) or 'none'}.\n")
    w(f"Most of the effect comes after the corrupted day itself. A bad value left in the history changes the quarterly refits of the frozen model and its long rolling windows (up to 400 days, the expanding value percentile). So one corrupted bar changes the confirmed target on a mean of {pct(min(v['mean_share_days'] for v in s.values() if v.get('n')), 1)} to {pct(max(v['mean_share_days'] for v in s.values() if v.get('n')), 1)} of all later decision days, depending on the kind, and on up to {max(v['max_days'] for v in s.values() if v.get('n'))} days for a single run. The decisions that read the corrupted value directly change far less often ({pct(min(v['share_imm'] for v in s.values() if v.get('n')), 1)} to {pct(max(v['share_imm'] for v in s.values() if v.get('n')), 1)}), because of the 5-day confirmation.\n")
    w('**The cross-venue data-quality monitor (D-D10-4).** These are metrics only. PREREG gives the monitor no bar; the note\'s bar is >= 99% detection and <= 12 false alarms a year.\n')
    w('Clean false alarms:\n')
    w('| check | span | alarm episodes | per year |')
    w('|---|---|---|---|')
    w(f"| (a) cross-venue spike (Bitstamp vs Binance, > max(8 sigma, 3%)) | 2017-08-17..2025-12-08 | {cl['xv_spike']['episodes']} | {f(cl['xv_spike']['per_year'], 2)} |")
    w(f"| (b) repeated bar (>= 10 identical minutes with volume) | 2014-01-01..2025-12-08 | {cl['repeat_bar']['episodes']} | {f(cl['repeat_bar']['per_year'], 2)} |")
    w(f"| (c) cross-venue stale (Bitstamp flat 30 min, Binance moved > 0.5%) | 2017-08-17..2025-12-08 | {cl['xv_stale']['episodes']} | {f(cl['xv_stale']['per_year'], 2)} |")
    w(f"| (d) incomplete day (< 95% of minutes) | 2014-01-01..2025-12-08 | {cl['incomplete_day']['days']} days | {f(cl['incomplete_day']['per_year'], 2)} |")
    w(f"| (e) Coin Metrics jump (x5 vs the previous 7 rows' median) | 2014-01-01..2025-12-08 | {cl['cm_jump']['rows']} rows | {f(cl['cm_jump']['per_year'], 2)} |")
    w(f"| (e) Coin Metrics stale (>= 5 of 7 columns equal the previous row) | 2014-01-01..2025-12-08 | {cl['cm_stale']['rows']} rows | {f(cl['cm_stale']['per_year'], 2)} |")
    w(f"| all checks (from 2017-08-17, when all run) | | | {f(cl['all_checks_per_year_2017on'], 2)} |")
    w(f"\nOther clean-data details:")
    w(f"- Coin Metrics jumps by column: {cl['cm_jump']['by_col']}.")
    w(f"- Incomplete days (first 40): {', '.join(cl['incomplete_day']['list']) or 'none (the store has every day of the window)'}.")
    w(f"- Bitstamp minutes after 2017-08-17 with no Binance minute within 5 minutes: {cl['minutes_without_binance_after_2017']:,}.\n")
    w('Detection of the injections, before the first decision that reads them:\n')
    w('| kind | injections | detected | injections from 2017-08-17 (cross-venue reference exists) | detected |')
    w('|---|---|---|---|---|')
    for k, v in v1['monitor_detection'].items(): w(f"| {k} | {v['n']} | {pct(v['rate'])} | {v['n_2017']} | {pct(v['rate_2017'])} |")
    w(f"\nSensitivity of check (a), episodes a year 2017-08-17..2025-12-08 (reported, never selects): " + ', '.join(f"{k} {f(x['per_year'], 1)}" for k, x in cl['xv_grid'].items()) + '.')
    w(f"\nCoin Metrics jump rows by threshold: {cl['cm_jump_grid']}.\n")

# ------------------------------------------------------------------------------------------------ D10.2
if D102:
    w('## D10.2 rule_enforcement_reliability-H4V: SLO alerting (merged: -H4)\n')
    w('**Harness (D-D10-5, D-D10-8).** The gap study saved per-check logs: the raw margin of every invariant at every check. Both alerting policies are evaluated on exactly those runs:')
    w('- the CEX.IO minute replay, a 90 USD core-only account, tree a3240b0;')
    w('- the Hypothesis state machine;')
    w('- the fault catalogue.')
    w('The pickles are read with an unpickler that loads no bot class.\n')
    w('The policies:')
    w('- **Benchmark:** the frozen variant (tol 0.25, g 2, collar 1.003, X 1 h, N 3, o 0).')
    w('- **H4V:** pages for the tracking SLO (O4, 99.5%) and the data-freshness SLO (O1/O5, 99.9%) by the SRE multiwindow multi-burn-rate rule: burn 14.4 over 1 h and 5 min, or 6 over 6 h and 30 min. The integrity checks (I7b, O7, I10) and the daily-decision SLO alert on every event. Every other invariant keeps its frozen rule.\n')
    w('**Acceptance check of the port.**')
    w('- In-sample: the frozen policy gives 2 replay alerts in 62.1 weeks and 12 machine alerts in 35.2 weeks (0.144 a week). This was checked in development and matches the gap study\'s published numbers.')
    pS = D102['gapstudy_heldout_pool_S3']
    w(f"- Held-out pool: on the gap study's own held-out pool (S3 replay + held-out machine seeds), the frozen policy gives {pS['frozen']['pooled']['false']} false alerts in {f(pS['frozen']['pooled']['weeks'], 1)} weeks = {f(pS['frozen']['pooled']['per_week'], 3)} a week. The published figure is 0.45.\n")
    w('False alerts per account-week:\n')
    w('| pool | policy | replay false / weeks | machine false / weeks | pooled false / weeks | pooled per week | false alerts by check |')
    w('|---|---|---|---|---|---|---|')
    for nm, lab in (('prereg_pool', 'pre-registered: replay 2025-07-01..2025-12-08 + held-out machine seeds'), ('fit_pool', 'fit: replay 2024-09-30..2025-06-30 + in-sample machine seeds'), ('gapstudy_heldout_pool_S3', "gap study's held-out: S3 replay (kill-only, descriptive) + held-out machine seeds")):
        P = D102[nm]
        for pol in ('frozen', 'h4v'):
            x = P[pol]; by = dict(x['replay']['by']); [by.__setitem__(k, by.get(k, 0) + v) for k, v in x['machine']['by'].items()]
            w(f"| {lab} | {'frozen g = 2 (benchmark)' if pol == 'frozen' else 'H4V'} | {x['replay']['false']} / {f(x['replay']['weeks'], 1)} | {x['machine']['false']} / {f(x['machine']['weeks'], 1)} | {x['pooled']['false']} / {f(x['pooled']['weeks'], 1)} | {f(x['pooled']['per_week'], 3)} | {by} |")
    pp = D102['prereg_pool']
    w(f"\nH4V burn-rate tickets (3 days / 6 h at burn 1; reported, not counted as alerts): {pp['h4v']['tickets']} in the pre-registered pool.\n")
    w('Detection of the 22 primary faults (catalogue). The delay is the first step at or after the onset with an alert in the fault run that the clean twin does not have at the aligned step. 1 step = 10 s, except where a scenario moves the clock on (E02, E03, E04). "-" means no alert within the run.\n')
    w('| fault | benchmark: steps (s) by | H4V: steps (s) by | L0 breach steps (gap study) |')
    w('|---|---|---|---|')
    for nm, x in D102['catalogue']['per_fault'].items():
        if x is None: w(f'| {nm} | not in the catalogue | | |'); continue
        fz, hv = x['frozen'], x['h4v']
        c = lambda y: '-' if y is None or y['steps'] is None else f"{y['steps']} ({f(y['sec'], 0)} s) {','.join(y['by'])}"
        w(f"| {nm} | {c(fz)} | {c(hv)} | {'-' if x['l0'] is None else x['l0']} |")
    cat = D102['catalogue']
    w(f"\nPer primary fault (E03 a+b and F1 a+b count once): detected within the run by the benchmark {cat['frozen_detected']} of {cat['groups']}, by H4V {cat['h4v_detected']} of {cat['groups']}. H4V is no later than the benchmark for every one: {f(cat['all_no_later'])}. H4V is earlier on E06 (step 0 vs 1, the tracking page) and on F2 (6 steps; the benchmark has no alert within the run).\n")
    dg = D102['decisions']['agg']
    w('Injected missed and late daily decisions on the 161 days of the replay held-out window:\n')
    w('| injection | days | days with a target change > 1 lot at 90 USD | H4V alerts | benchmark alerts |')
    w('|---|---|---|---|---|')
    for k, x in dg.items(): w(f"| {k} | {x['n']} | {x['target_change_days']} | {x['h4v_detected']} (1 minute after the 15-minute deadline) | {x['frozen_detected']} (O4 after 1 h, only on target-change days) |")
    w('\nThese decision rows follow from the two rules\' definitions (D-D10-8). The benchmark layer has no daily-decision check, so a missed decision is invisible to it unless the account ends up off the new target for an hour.\n')
    w(f"**D10.2 verdict: NOT met.**")
    w(f"- On the pre-registered pool H4V raises {f(pp['h4v']['pooled']['per_week'], 2)} false alerts per account-week, against {f(pp['frozen']['pooled']['per_week'], 2)} for the frozen g = 2 rule on the same runs. The published figure is 0.45.")
    w(f"- The excess is the tracking SLO's burn-rate page ({pp['h4v']['machine']['by'].get('SLO_track', 0)} false pages in the held-out machine runs). The burn-rate rule pages on deviations of a few minutes. The frozen O4 rule needs one hour, so it ignores them.")
    w('- The detection condition holds: no primary fault is detected later.')
    w('- The replay alone gives the same 2 false alerts under both rules. The difference comes from the state machine, whose rule mix is adversarial.\n')

# ------------------------------------------------------------------------------------------------ D10.3
if D103:
    w('## D10.3 patents_formal-H6: unexplained-P&L integrity brake\n')
    w('**Set-up (D-D10-9).**')
    w('- The V7ns ledger: lib_engine started on 2017-08-17 with the 2.6 deposit path, at 85, 250 and 1,000 USD.')
    w('- 1 cycle = 1 minute. The mark is the L.12 replay-book mid.')
    w('- The brake: U = venue equity - books equity. It trips when |U| > 0.25 USD on 2 consecutive reads.')
    w('- Every fault is injected alone on every fill of 2017-08-17..2025-12-08. S3 is reported.')
    w('- The account grows with the monthly deposits: 2,500 USD deposited over the window at 85 and 250 USD, 5,000 USD at 1,000 USD. Most fills are therefore much larger than at the starting size, and the size labels name only the starting capital.\n')
    for c in ('85.0', '250.0', '1000.0'):
        x = D103[c]['main']; cl = x['clean']
        w(f"**{c} USD** ({x['n_fills']} fills to 2025-12-08, {x.get('n_fills_s3')} in S3, {x['n_deposits']} deposits). Clean ledger:")
        w(f"- level form: {cl['false_trips_level']} false trips in {f(cl['years'], 1)} years ({f(cl['per_year_level'], 2)} a year);")
        w(f"- literal per-cycle form: {cl['false_trips_cycle']} ({f(cl['per_year_cycle'], 2)} a year).\n")
        w('| fault | injections | detected within 1 cycle (level, primary) | within 1 cycle (per-cycle form) | within 7 days | median latency (min) | median abs U at onset (USD) | faults with equity error > 1% | of those within 1 cycle | balance reconciliation would see it |')
        w('|---|---|---|---|---|---|---|---|---|---|')
        for k, v in x['faults'].items():
            if not v.get('n'): continue
            w(f"| {k} | {v['n']} | {pct(v['within1_level'])} | {pct(v['within1_cycle'])} | {pct(v['within_7d_level'])} | {f(v['median_latency_min'], 0)} | {f(v['median_abs_U0'], 4)} | {v['n_err_gt_1pct']} | {pct(v['within1_err_gt_1pct'])} | {pct(v['recon_detects'])} |")
        w('\nTolerance grid, share detected within 1 cycle (reported, never selects):\n')
        w('| fault | ' + ' | '.join(['0.05 USD', '0.10', '0.25', '0.50', '1.00', '0.1% of equity', '1% of equity']) + ' |')
        w('|---|' + '---|' * 7)
        for k, v in x['faults'].items():
            if v.get('n'): w(f"| {k} | " + ' | '.join(pct(v['grid_within1'][g]) for g in ('t005', 't010', 't025', 't050', 't100', 'e001', 'e010')) + ' |')
        s3 = x.get('faults_s3') or {}
        if s3: w('\nS3 (2025-12-09..2026-12-08, kill-only, descriptive), detected within 1 cycle: ' + ', '.join(f"{k} {pct(v.get('within1_level'))} of {v.get('n')}" for k, v in s3.items() if v.get('n')) + '.\n')
    x85 = D103['85.0']['main']['faults']; x1k = D103['1000.0']['main']['faults']
    lo = min(v['within1_level'] for c in ('85.0', '250.0', '1000.0') for v in D103[c]['main']['faults'].values() if v.get('n'))
    hi = max(v['within1_level'] for c in ('85.0', '250.0', '1000.0') for v in D103[c]['main']['faults'].values() if v.get('n'))
    w(f"**D10.3 verdict: {'met' if D103['met'] else 'NOT met'}.**")
    w(f"- The false-trip bound holds: the clean ledger gives 0 false trips at every size in the level form.")
    w(f"- Detection is far from \"every fault within 1 cycle\": {pct(lo, 0)} to {pct(hi, 0)} of the injections, by fault and size.")
    w(f"- The quantity faults (duplicate, missed, wrong side, x10, unrecorded partial) move BTC and USD in opposite directions at the fill price. The brake sees only their value at the mark: the quantity times the gap between the fill price and the minute's mid (median |U| at the onset {f(x85['missed']['median_abs_U0'], 2)} USD for a missed fill at 85 USD, {f(x1k['missed']['median_abs_U0'], 2)} USD at 1,000 USD). So whether it trips in 1 cycle depends on where the fill sat against the mark, not on the size of the fault.")
    w(f"- The brake catches nearly all quantity faults within 7 days, once the price has moved (median latency {f(x85['missed']['median_latency_min'], 0)} minutes for a missed fill at 85 USD).")
    w(f"- An unexpected 0.25% fee is a real loss, but on small fills it is below the 0.25 USD tolerance: {pct(x85['fee']['within1_level'], 0)} detected at 85 USD, {pct(x1k['fee']['within1_level'], 0)} at 1,000 USD. Nothing ever detects the rest, because the loss never grows.")
    w(f"- A stale balance read hides a fill for 5 reads, then clears; {pct(x85['stale_balance']['within_7d_level'], 0)} are ever detected at 85 USD.")
    w('- Lower tolerances detect more, but none reaches 100% (grid above). The literal per-cycle form detects more and trips twice on every deposit (24 false trips a year).')
    w('- A balance-level reconciliation (books BTC against venue BTC, USD within 0.25) sees every quantity fault and the stale read at once.')
    w('- The equity-level P&L brake is a complement to that reconciliation, not a substitute for it.\n')

# ------------------------------------------------------------------------------------------------ D10.4
if D104:
    m = D104['main']; s3 = D104['s3']
    w('## D10.4 patents_formal-H9V: dual-band dynamic collar (merged: patents_formal-H1 arm A, microstructure_orderflow-H12V)\n')
    w(f"**Set-up (D-D10-10).**")
    w(f"- Decision points: every 5-minute bar end of 2024-09-30..2025-12-08 ({m['decision_points']:,} points; S3 {s3['decision_points']:,}). At each, a clean maker buy at the bid and a clean maker sell at the ask.")
    w('- Arm A: k = 3 x RV1h. Arm B: c = 2 x the prior 24 complete hours\' maximum deviation of the touch from the reference. Arm C: B + band 1 around the CEX.IO touch + a 2%/5-minute velocity hold on buys.')
    w('- Every arm runs on the composite reference (the median of Bitstamp, Binance USD-adjusted and the CEX.IO mid). B and C also run on each single source.\n')
    w('False alarms on clean decision points (share of decision points with a flagged order; S3 beside, descriptive):\n')
    w('| arm | composite | Bitstamp alone | Binance-adjusted alone | S3 composite |')
    w('|---|---|---|---|---|')
    for a in 'ABC':
        w(f"| {a} | {m['false_alarms']['comp'][a]['n']} ({pct(m['false_alarms']['comp'][a]['share'], 3)}) | {m['false_alarms']['bs'][a]['n']} ({pct(m['false_alarms']['bs'][a]['share'], 3)}) | {m['false_alarms']['bn'][a]['n']} ({pct(m['false_alarms']['bn'][a]['share'], 3)}) | {s3['false_alarms']['comp'][a]['n']} ({pct(s3['false_alarms']['comp'][a]['share'], 3)}) |")
    w('\nDetection of injected price errors >= 1%. The pool is the limit errors of +-1, 2, 5 and 10%, the x10 and /10 unit errors, the CEX.IO spikes of +-1, 2 and 5%, and the frozen quotes whose touch is >= 1% from the true one.\n')
    w('| arm | composite | Bitstamp alone | Binance-adjusted alone | S3 composite |')
    w('|---|---|---|---|---|')
    for a in 'ABC':
        q = lambda P, rk: f"{P['pool_ge_1pct'][f'{rk}_{a}']['detected']:,} / {P['pool_ge_1pct'][f'{rk}_{a}']['n']:,} ({pct(P['pool_ge_1pct'][f'{rk}_{a}']['rate'], 2)})"
        w(f"| {a} | {q(m, 'comp')} | {q(m, 'bs')} | {q(m, 'bn')} | {q(s3, 'comp')} |")
    if m.get('pool_ge_1pct_orders'):
        w('\nThe same pool counted per order (D-D10-17). Each faulty order whose own error is >= 1% counts, and it is detected only if that order is flagged:\n')
        w('| arm | composite | Bitstamp alone | Binance-adjusted alone | S3 composite |')
        w('|---|---|---|---|---|')
        for a in 'ABC':
            q = lambda P, rk: f"{P['pool_ge_1pct_orders'][f'{rk}_{a}']['detected']:,} / {P['pool_ge_1pct_orders'][f'{rk}_{a}']['n']:,} ({pct(P['pool_ge_1pct_orders'][f'{rk}_{a}']['rate'], 2)})"
            w(f"| {a} | {q(m, 'comp')} | {q(m, 'bs')} | {q(m, 'bn')} | {q(s3, 'comp')} |")
    w('\nPer injected kind, composite reference, points flagged of 2,000 (each point: one faulty buy and one faulty sell; flagged = either):\n')
    w('| kind | A | B | C | of them errors >= 1% |')
    w('|---|---|---|---|---|')
    for nm, x in m['faults'].items():
        w(f"| {nm} | {x['all']['comp']['A']['flagged']} | {x['all']['comp']['B']['flagged']} | {x['all']['comp']['C']['flagged']} | {x['err_ge_1pct']['comp']['A']['n']} |")
    w('\nFalse blocks of clean orders when only a reference feed is faulty (Bitstamp spike +-1/2/5% or frozen 60 minutes; 14,000 orders):')
    w('- ' + ', '.join(f"{k} {v['false_blocks']}" for k, v in m['ref_fault_false_blocks'].items()) + '.')
    w('- S3: ' + ', '.join(f"{k} {v['false_blocks']}" for k, v in s3['ref_fault_false_blocks'].items()) + '.\n')
    st = m['stress']; st3 = s3['stress']
    w(f"**Reference robustness (microstructure_orderflow-H12V).** Stress minutes are those where Bitstamp's |60-minute return| is above its expanding 99th percentile: {st['minutes']} minutes in the main window, {st3['minutes']} in S3. On them:\n")
    w('| reference | robust SD of log(CEX.IO mid / ref) | false band-2 flags (B = C) | S3 robust SD | S3 false flags |')
    w('|---|---|---|---|---|')
    for rk, lab in (('comp', 'composite median'), ('bs', 'Bitstamp alone'), ('bn', 'Binance-adjusted alone')):
        w(f"| {lab} | {f(st[rk]['robust_sd'] * 1e4, 2)} bp | {st[rk]['false_flags_B']} | {f(st3[rk]['robust_sd'] * 1e4, 2)} bp | {st3[rk]['false_flags_B']} |")
    w(f"\nComposite adopted, i.e. both metrics lower than each single source's: main window {st['composite_adopted']}. In S3 (descriptive, kill-only): {st3['composite_adopted']}. In S3 the composite's false-flag count is {st3['comp']['false_flags_B']}, against Bitstamp's {st3['bs']['false_flags_B']} and Binance's {st3['bn']['false_flags_B']}; its robust SD is {'lower than both' if st3['comp']['robust_sd'] < min(st3['bs']['robust_sd'], st3['bn']['robust_sd']) else 'not lower than both'}.\n")
    w('Sensitivity of false alarms (composite; reported, never selects): ' + ', '.join(f"{k} {pct(v, 3)}" for k, v in m['grid_false'].items()) + '.\n')
    pb = D104.get('pool_note')
    w(f"**D10.4 verdict: {'met' if D104['met'] else 'NOT met'}.** Main window, composite reference:")
    for a, v in D104['arms'].items():
        w(f"- arm {a}: false alarms {pct(v['false_share'], 3)} (bar <= 0.1%), detection {pct(v['det_rate'], 2)} per point and {pct(v.get('det_rate_orders'), 2)} per order (bar >= 99%), {'meets the rule under both counts' if (v['met'] and v.get('met_per_order')) else 'does not meet the rule' + (' per order' if v['met'] else '')}.")
    s3c = s3['pool_ge_1pct_orders']['comp_C']['rate'] if s3.get('pool_ge_1pct_orders') else None
    w(f"- S3 (descriptive, kill-only): arm C false alarms {pct(s3['false_alarms']['comp']['C']['share'], 3)}, detection {pct(s3['pool_ge_1pct']['comp_C']['rate'], 2)} per point and {pct(s3c, 2)} per order; it does not contradict the pass.")
    w(f"- Arm B met the rule before the D-D10-16 fix, when the pool lacked the +1% injections. With the pool as registered it falls short.")
    w('\nStale CEX.IO quotes are caught only when the frozen touch has drifted far from the reference. A staleness check of the quote itself is not part of these arms. The note\'s extra condition "stale quotes >= 30 min" is therefore not met by any arm (see the cexstale rows).\n')

# ------------------------------------------------------------------------------------------------ D10.5
if D105:
    x = D105
    w('## D10.5 patents_formal-H13V: order-insensitive decision-replay hash\n')
    w(f"**Run (D-D10-11).** The bot copy's LiveBot ran on its ReplayVenue for 2025-11-01..2025-11-30 in a separate process (D-D10-14):")
    w(f"- {x['steps']:,} steps of 60 s on the L.12 synthetic replay book, 85 USD, core only, the V7ns daily targets;")
    w(f"- {x['errors']} step errors;")
    w(f"- orders placed {x['placed']}, fills {x['fills']}, cancels {x['cancels']};")
    w(f"- journal rows {x['journal_rows']}, order-life rows {x['life_rows']}, venue API calls logged {x['api_calls']:,}.\n")
    w(f"Each of the {x['days']} day journals was replayed twice. In each replay, records with the same timestamp were shuffled, and so was every list the API returned. That made {x['comparisons']} comparisons, {x['nontrivial_permutations']} of which actually changed the order.\n")
    w('| hash | false mismatches | rate |')
    w('|---|---|---|')
    w(f"| raw (records as journaled) | {x['raw_false_mismatch']} | {pct(x['raw_rate'])} |")
    w(f"| canonical (sorted, normalized) | {x['canonical_false_mismatch']} | {pct(x['canonical_false_mismatch'] / x['comparisons'])} |")
    w('\nSingle-field changes injected into the permuted replays (canonical hash must differ):\n')
    w('| field | injected | detected | days without such a record |')
    w('|---|---|---|---|')
    for k, v in x['injections'].items(): w(f"| {k} | {v['n']} | {v['detected']} | {v['skipped_no_field']} |")
    w(f"\n**D10.5 verdict: {'met' if x['met'] else 'NOT met'}.** The canonical hash had no false mismatches and detected every injected change. The raw hash mismatched on every permuted replay.")
    w(f"The limit of this evidence: V7ns traded only {x['placed']} times in November 2025, so the output journals are thin. The price, quantity and side injections touched journal rows on only 2 days ({x['injections']['price']['n']} injections each). Most records are inputs: book rows and API calls.\n")

# ------------------------------------------------------------------------------------------------ D10.6
if D106:
    w('## D10.6 oss_bots_architecture-H4: warm-up invariance\n')
    w('**Set-up (D-D10-13).**')
    w('- The live process loads its whole minute file (engine.py `load_base` / `stream_base`, cut=None) and appends live minutes. Its warm-up is therefore the full history.')
    w('- Each warm-up W is a history starting W days before 2024-01-01 and expanding from there: the frozen V.build, its Prep and the range-bid trips.')
    w('- V7ns runs from 2024-01-01 to 2026-12-08 (S3 included, by the entry\'s own wording).\n')
    fp = D106['full_path_check']
    w(f"Full history rebuilt by the same path, against lib_engine's cached reference:")
    w(f"- E0 max |diff| {fp['E0_max_abs']};")
    w('- days with |exposure diff| > 0.01: ' + ', '.join(f"{c} USD {fp['runs'][c]['exp_gt_001']}" for c in ('85.0', '250.0', '1000.0')) + '.')
    w('This is the live warm-up.\n')
    w('| warm-up W (days) | days Ec differs | days E0 differs | 85 USD: days |exposure diff| > 0.01 (share) | 250 USD | 1,000 USD | of them in S3 (85 USD) | first day |')
    w('|---|---|---|---|---|---|---|---|')
    for W in (100, 200, 400, 800):
        r = D106[f'W{W}']; c = r['runs']
        w(f"| {W} | {r['Ec_days_differ']} | {r['E0_days_differ']} | {c['85.0']['exp_gt_001']} ({pct(c['85.0']['share'])}) | {c['250.0']['exp_gt_001']} | {c['1000.0']['exp_gt_001']} | {c['85.0']['s3_exp_gt_001']} | {c['85.0']['first']} |")
    w(f"\n**D10.6 verdict: {'met' if D106['met'] else 'NOT met'}** for the warm-up the live process uses (full history: 0 days by construction, confirmed by the full-path check).")
    w(f"- None of the shorter warm-ups is invariant (smallest invariant W: {D106['smallest_invariant_W']}). Even 800 days changes the confirmed target on more than 170 days.")
    w('- The reason: the frozen build retrains its quarterly model on the whole price history, and fills the days before the first minute with Coin Metrics prices. The range bid also chooses its settings from trips replayed from 2013.')
    w('- So no shorter warm-up can be proposed. Any change that shortens the history the live process loads (for example to save memory) would change the core\'s decisions.\n')

# ------------------------------------------------------------------------------------------------ consequences, deviations, trials, code
w('## Consequences (2.12, section 14)\n')
w('These are deterministic guard tests on replayed and simulated data. They carry no evidence about money (L0/L1 at most). Nothing here changes a live parameter. Using any reference guard on real orders needs the owner\'s approval and then the 24-hour wait (2.12).\n')
if D101:
    w(f"- **D10.1:** {'the decision rule is met: the V0.11 design is told that the data-quality gate must sit before the daily decision (and before data enter the history the model is refit on), not only before execution prices. The gate may only block or hold risk-adding changes, never an exposure-reducing sell (D9.1, 2.12).' if v1['rule_met'] else 'the decision rule is not met; the gate may sit before execution prices only.'} The monitor numbers inform the gate's design; PREREG sets no bar for them.")
if D102: w('- **D10.2:** not met. Burn-rate paging of the minute-level tracking SLO raises more false alerts than the frozen 1-hour O4 rule on the same runs. The frozen g = 2 layer stays the default. Per 2.12, no variant is retried in V0.11. The daily-decision check (alert when the day\'s decision is late or missing) is a separate point for the design: the frozen layer has none, and the injected missed decisions show the gap.')
if D103: w('- **D10.3:** ' + ('met.' if D103['met'] else 'not met. The equity-level P&L brake catches a quantity fault within 1 cycle only when the fill price sat far enough from the mark, and misses small unexpected fees for good. Balance-level reconciliation (books BTC and USD against the venue\'s, as the gap study\'s I1/I2) catches every quantity fault and the stale read at once; it should be the primary ledger check, with the P&L brake as a complement for value losses above its tolerance. Per 2.12, no variant of the brake is retried in V0.11.'))
if D104: w('- **D10.4:** ' + ('met by ' + ', '.join(a for a, v in D104['arms'].items() if v['met']) + ' on the composite reference. ' if D104['met'] else 'not met. ') + 'A passing arm may enter V0.11 as a shadow guard (2.12: a collar proposal is the stricter of the live and the new value day by day; the live static 2% price pause stays until the owner approves). Composite reference: ' + (('adopted on the main window' + ('; S3 (descriptive, kill-only) does not support it, so the adoption is flagged for review before any proposal (section 14: a rule that fails in S3 blocks the proposal until reviewed).' if not all(D104['s3']['stress']['composite_adopted'].values()) else '; S3 agrees.')) if all(D104['composite_adopted'].values()) else 'not adopted.'))
if D105: w('- **D10.5:** ' + ('met: the canonical hash is fit to be the R5 daily replay check (shadow first). Its evidence on order fields is thin (2 trading days in the month).' if D105['met'] else 'not met.'))
if D106: w('- **D10.6:** met for the live loader (full history). No shorter warm-up is invariant, so there is nothing to propose. The finding to carry forward: the full history must stay loaded.')
w('')
w('## Deviations and choices (2.14)\n')
w('Every choice PREREG leaves open was fixed in `b_D10.py`\'s docstring before the registered run. Short form:\n')
w('| id | what |')
w('|---|---|')
rows = [('D-D10-1', 'Common: lib_engine V7ns; "target" = the confirmed Ec; 2.12 reading (a deny on a sell is an alert); one vault_open for the batch (S3 slices of D10.2, D10.3, D10.4 and D10.6\'s window).'),
        ('D-D10-2', 'D10.1 corruptions: on a grid every 14 days (seeded offset), each kind on each day. The spike and stale bars sit at the day\'s closing minute, because a bar inside the day cannot reach the daily target (V3 reads only the daily close and Coin Metrics). Binance is the monitor\'s reference only.'),
        ('D-D10-3', 'D10.1 target rebuild by a fast path with clean-fit reuse, checked exactly. Primary reading of "changes the target": any decision day to 2025-12-08. The direct days and 30 days are reported beside.'),
        ('D-D10-4', 'D10.1 monitor checks and thresholds (a)-(e), fixed a priori. PREREG sets no bar, so the numbers are reported only. The note\'s bar is printed beside.'),
        ('D-D10-5', 'D10.2 runs on the gap study\'s saved per-check logs, with both policies on the same runs. The CEX.IO windows of 2.3 apply: the pre-registered pool is the replay held-out window 2025-07-01..2025-12-08 plus the held-out machine seeds. S3 is reported only. The gap study\'s held-out replay was S3, which 2.3 makes kill-only.'),
        ('D-D10-8', 'H4V mapping: tracking SLO = O4, data SLO = O1/O5, burn-rate pages; integrity (I7b, O7, I10) and decision SLO alert on every event; every other invariant keeps the frozen rule. Decision deadline 15 minutes. Detection = the first differential alert.'),
        ('D-D10-9', 'D10.3 ledger, mark, brake (level form, g = 2, 0.25 USD), fault recipes, deposits recorded one read late.'),
        ('D-D10-10', 'D10.4 grid, reference construction, decision points, arm parameters (k 3; c 2, M 24; velocity 2%/5 min), fault recipes, error pool, stress minutes.'),
        ('D-D10-11', 'D10.5 driver, journal content, permutations, canonical form, injections.'),
        ('D-D10-12', 'lib.replay_book is broken under pandas 3.0.5 (found by D9). D10 uses replay_book_d10, a corrected copy with the same rows. lib.py is not edited.'),
        ('D-D10-13', 'D10.6 reading: the live loader keeps the full history, so a warm-up W is a history starting W days before 2024-01-01 that then expands. The exposure metric is days.exposure; full history is rebuilt by the same path as a check.'),
        ('D-D10-14', 'First registered run (14:56 UTC): D10.5 imported the bot copy into the batch process. lib\'s snapshot guard then refused every later store read, so five arms raised before computing anything. Fix: the bot copy runs in a child process. The five arms were rerun and counted. D10.2 had completed and stands.'),
        ('D-D10-15', 'In that rerun D10.3 raised at its first line: a tz-aware end date passed to lib_engine.monthly_deposits. Fixed and rerun, counted.'),
        ('D-D10-16', 'D10.4\'s error pool was coded with a log threshold, which dropped the +1% limit and +1% spike injections. That contradicts D-D10-10. Fixed to the relative error and rerun in full, counted. The earlier result is kept in D10.json as D104_rerun14.'),
        ('D-D10-17', 'D10.4 detection had been counted per decision point (either of its two faulty orders flagged). D-D10-10 does not state the unit, and each faulty order is an injected error, so the per-order count was added; the verdict needs both counts. Counted rerun with the same points; the D-D10-16 result is kept as D104_rerun16.')]
for a, b in rows: w(f'| {a} | {b} |')
if d.get('D104_rerun14'):
    o = d['D104_rerun14']['arms']
    w('\nD-D10-16, the result before the fix (main window, composite; the pool lacked the +1% injections): ' + '; '.join(f"{a}: false {pct(v['false_share'], 3)}, detection {pct(v['det_rate'], 2)}, {'met' if v['met'] else 'not met'}" for a, v in o.items()) + '.')
w('\n**Other notes.**')
w('- The gap study\'s logs were produced on the bot tree of 2026-12-16 (a3240b0). The bot has changed since, so D10.2\'s absolute rates describe that tree. The comparison between the two policies is on the same runs.')
w('- D10.3\'s clean false-trip count models only two noise sources: the deposit read lag and cent rounding. It is a lower bound on a real exchange\'s noise. In the gap study\'s state machine, the 1-check book rule gave 2.0-2.7 false alerts a week.\n')
w('## Trial records (2.9)\n')
w('Every arm was registered in `out/trials.jsonl` (through `trials.Trials`) before it ran: family `deterministic`, one trial per entry. Each key covers the arm\'s config, its data window and the SHA-256 of every code file it uses (`b_D10.py`, `b_D10_core.py`, `guards_ref_d10.py`, `lib.py`, `lib_engine.py`, `lib_stats.py`). Reruns are registered again (kind `variant`, with their reason) and counted. One `vault_open` was counted for the batch.\n')
w('| time | kind | name | status | n | key (first 16) | note |')
w('|---|---|---|---|---|---|---|')
for r in mine:
    w(f"| {r.get('t')} | {r.get('kind')} | {(r.get('name') or '')[:90]} | {r.get('status')} | {r.get('n') if r.get('n') is not None else ''} | {(r.get('key') or '')[:16]} | {(r.get('note') or '')[:160]} |")
cnt = {}
for r in mine:
    if r.get('status') == 'registered' or r.get('kind') == 'vault_open': cnt[r.get('kind')] = cnt.get(r.get('kind'), 0) + 1
w(f"\nBatch D10 adds {cnt.get('test', 0)} deterministic trials, {cnt.get('variant', 0)} counted reruns and {cnt.get('vault_open', 0)} vault_open to the register.\n")
w('## Code and outputs\n')
for fn in ('b_D10.py', 'b_D10_core.py', 'guards_ref_d10.py', 'b_D10_report.py', 'lib.py', 'lib_engine.py', 'lib_stats.py'):
    w(f"- `{fn}` SHA-256 {sha(os.path.join(HERE, fn))[:16]}... (final)")
w('- The code of each run, per arm, is in D10.json (`code`, `code_by_arm`). The files of the reruns are kept: `out/D10/code_rerun14/` (D10.1, D10.5, D10.6 and the first D10.4 rerun), `out/D10/code_rerun15_16/` (D10.3 and the D-D10-16 rerun of D10.4) and `out/D10/code_rerun17/` (the final D10.4). D10.2\'s functions and `guards_ref_d10.py` are unchanged since the first run (guards_ref_d10 d10c92828192cb2f at every start).')
w('- Outputs:')
w('  - `out/D10/D10.json`: every number above, including every D10.1 run and every injection\'s monitor result;')
w('  - `out/D10/run_log.txt`, `out/D10/stdout*.txt`;')
w('  - `out/D10/RESULTS_D10.md`: this file, written by `b_D10_report.py`.')
open(os.path.join(OUTD, 'RESULTS_D10.md'), 'w').write('\n'.join(L) + '\n')
print('written', len(L), 'lines')
