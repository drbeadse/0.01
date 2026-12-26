"""research_V0.11 batch D4: renders out/D4/RESULTS_D4.md from out/D4/D4.json (formatting only; computes nothing new).
usage: python3 b_D4_report.py [path/to/D4.json] [out.md]"""
import os, sys, json, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')

def f(x, nd=2, sign=False):
    if x is None: return 'n/a'
    try: x = float(x)
    except Exception: return str(x)
    if x != x: return 'n/a'
    return (f'{x:+.{nd}f}' if sign else f'{x:.{nd}f}')

def choices(fn='b_D4.py', tag=r'D-D4-\d+ '):
    src = open(os.path.join(HERE, fn), encoding='utf-8').read()
    doc = src.split('"""', 2)[1]
    items = re.split(r'\n(?=' + tag + ')', doc)
    return [x.strip() for x in items if re.match(tag, x.strip())]

def downloads_during(J):
    a, b = (J.get('run_utc') or {}).get('start'), (J.get('run_utc') or {}).get('end')
    if not a or not b: return 'n/a'
    n = 0
    for ln in open(os.path.join(OUT, 'downloads.jsonl')):
        try: u = json.loads(ln).get('utc', '')
        except Exception: continue
        if a <= u <= b: n += 1
    return f'{n} (other batches run on this machine at the same time; D4 itself needed none: every input was cached)' if n else '0'

def trial_rows():
    rows = []
    for ln in open(os.path.join(OUT, 'trials.jsonl')):
        try: r = json.loads(ln)
        except Exception: continue
        if 'batch D4' in r.get('name', '') or r.get('key', '') == 'vault_open|research_V0.11|D4': rows.append(r)
    return rows

def main(jp=None, mp=None):
    jp = jp or os.path.join(OUT, 'D4', 'D4.json'); mp = mp or os.path.join(OUT, 'D4', 'RESULTS_D4.md')
    J = json.load(open(jp)); L = []; w = L.append
    D41, D42, D43a, D43b, D44, D45 = J['D41'], J['D42'], J['D43a'], J['D43b'], J['D44'], J['D45']
    ts = J.get('trial_status', {}); ck = J.get('checks', {}); inp = J.get('inputs', {})
    xp = os.path.join(os.path.dirname(jp), 'D4_fix1.json'); X = json.load(open(xp)) if os.path.exists(xp) else None      # fix round 1 (b_D4_fix1.py)
    w('# RESULTS_D4: batch D4, short-leg cost screens and venue data (research_V0.11)\n')
    w(f"PREREG.md SHA-256 before the run {J.get('prereg_before', '2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab')} and after it {J.get('prereg_after')} "
      f"(out/prereg.sha256; unchanged, never edited). Code (SHA-256, first 12): {', '.join(f'{k} {v}' for k, v in (J.get('code_sha') or {}).items())}. lib*.py not edited; "
      f"b6_short.py imported unchanged (its engine patterns, X20, helpers). {J.get('n_runs')} engine runs, at most 2 worker processes, run {J.get('run_utc', {}).get('start')} to "
      f"{J.get('run_utc', {}).get('end')} UTC. No git command; downloads during the run: {downloads_during(J)} (out/downloads.jsonl lines stamped inside the run interval). "
      "Results written once from one registered run; this file is rendered from out/D4/D4.json by b_D4_report.py.\n")
    if X:
        w(f"**Fix round 1** ({X['run_utc']['start']} to {X['run_utc']['end']} UTC; adversarial verifier: 1 serious and 5 minor findings, see the Verification log at the end): b_D4_fix1.py "
          f"(SHA-256 first 12 {X['code_sha'].get('b_D4_fix1.py')}) imported b_D4.py unchanged (hash {X['b_D4_sha256'][:12]}, as registered), registered 4 variant trials and one infrastructure key "
          f"before any run, and made {X['n_runs']} engine runs (at most 2 worker processes); PREREG.md hash unchanged before and after ({X['prereg_after'][:16]}). Its numbers are in out/D4/D4_fix1.json; "
          "every registered number it recomputed was reproduced (D4.3 arm (a) under the registered reading, all of arm (b), the D4.1 tracking table; maximum absolute difference "
          f"{max(X['reproduction']['arm_a_temporary_vs_registered'], X['reproduction']['arm_b_vs_registered'], X['reproduction']['tracking_registered_vs_recut']):.3g}). "
          f"The verdict of **D4.3-a changes from {D43a['decision']['status'].upper()} to {X['D43a']['realized']['decision']['status'].upper()}** under the reading of the 2023-03-11 mark adopted in "
          "this fix round (D-D4-R1; the coordinator / architect may overrule it, below); every other verdict is unchanged; some labels were corrected (D-D4-R5). "
          f"Downloads during the fix round: {downloads_during(X)}; no git command. This file was re-rendered by b_D4_report.py (edited in fix round 1 to add the fix-round text).\n")

    # ------------------------------------------------------------------ verdict
    w('## Verdict\n')
    c1 = D41['cells']; s1g = c1.get('0.0|S1|85', {}).get('gain_ref')
    w(f"- **D4.1 instruments_venues-H13V, the inverse-ETF short leg (deterministic): output only (no decision rule); status `{ts.get('D4.1', {}).get('status')}`.** "
      
      + (f"The share of the S1 short's gain kept is **not decidable on S1**: the S1-venue reference short loses in 2020-21 (gain {f(s1g, sign=True)} CAGR points at 85 USD; "
         if (s1g is not None and s1g <= 0) else f"S1 reference gain {f(s1g, sign=True)} CAGR points at 85 USD (positive: shares are defined; ")
      + f"{f(c1.get('0.0|S1|250', {}).get('gain_ref'), sign=True)} at 250, {f(c1.get('0.0|S1|1000', {}).get('gain_ref'), sign=True)} at 1,000). "
      "Per roll cell at 85 USD, the ETF short's gain vs V7ns (CAGR points; S1 / S2 / 2018-19 / IS) and the share of the reference gain kept where that gain is positive: "
      + '; '.join(f"c {int(float(c) * 100):+d}%/yr: {f(c1[f'{c}|S1|85']['gain'], sign=True)} / {f(c1[f'{c}|S2|85']['gain'], sign=True)} (kept {f(c1[f'{c}|S2|85']['kept'])}) / "
                  f"{f(c1[f'{c}|stress0|85']['gain'], sign=True)} (kept {f(c1[f'{c}|stress0|85']['kept'])} vs stress (i), {f(c1[f'{c}|stress10|85']['kept'])} vs (ii)) / "
                  f"{f(c1[f'{c}|IS|85']['gain'], sign=True)} (kept {f(c1[f'{c}|IS|85']['kept'])})" for c in ('-0.05', '0.0', '0.05', '0.1'))
      + f". Worst ETF episode at 85 USD (c 0, S1 / S2): {f(c1['0.0|S1|85']['worst_episode'])}% / {f(c1['0.0|S2|85']['worst_episode'])}% of equity. "
      "Requirement flagged: a broker with US ETF access and fractional shares (whether the owner has one is not assumed).\n")
    for spec, nm in (('atm', 'ATM'), ('otm', '10% OTM')):
        d = D42['decision'][spec]
        if d['status'] == 'not decidable':
            txt = (f"**not decidable on S1** (S1 reference gain {f(d['S1']['gain_ref'], sign=True)} CAGR points at 1,000 USD; the put arm's S1 gain {f(d['S1']['gain'], sign=True)}); "
                   f"nothing listed. Readings that decide nothing: ratio of the two S1 gains {f(d['S1']['readings']['ratio'])}; B6.2's convention (gain_arm >= gain_ref - 0.5 |gain_ref|) "
                   f"{'met' if d['S1']['readings']['b62_convention'] else 'not met'}; S2 share kept {f(d['S2_kept'])}; S12 share {f(d['S12_kept'])}; 2018-19 shares {f(d['stress_kept'][0])} / {f(d['stress_kept'][1])}; S3 share {f(d['S3_kept'])}")
        else:
            txt = (f"**{d['status']}** (S1 share kept {f(d.get('kept'))}, bar 0.50; stress kill {d.get('stress_killed')}, S3 kill {d.get('s3_killed')}); listed: {d['listed']}")
        w(f"- **D4.2-HAR instruments_venues-H5, {nm} puts (decision cell 1,000 USD, 0.01 BTC lots, VRP 25%):** {txt}.")
    w(f"  D4.2-HAR register status `{ts.get('D4.2-HAR', {}).get('status')}` ({ts.get('D4.2-HAR', {}).get('note')}).")
    if X:
        da2, do2 = D42['decision']['atm'], D42['decision']['otm']; half = .5 * da2['S1']['gain_ref']
        w(f"  Under the alternative conventions (D-D4-R6) the outcome is the same, nothing listed: read literally (gain_arm >= 0.5 x gain_ref = {f(half, sign=True)}) both put types fail "
          f"(ATM {f(da2['S1']['gain'], sign=True)}, OTM {f(do2['S1']['gain'], sign=True)}), which would make the register status `failed` instead of `ran`; under B6.2's convention the OTM put meets the "
          f"S1 bar, but S1 and S2 are both pass windows (B6 shared) and its S2 share is {f(do2['S2_kept'])} (S2 reference gain positive), and its S3 estimate is 0 (no put is bought at S3 prices: "
          "a zero S3 estimate kills, 2.3).")
    w('')
    c2 = D42['cells']
    w(f"- **D4.2-DVOL (descriptive arm, IV = DVOL, from 2021-03-24): ran.** Gain vs V7ns at 1,000 USD with lots (S1d / S2 / S12d): ATM {f(c2['atm|dvol|lot|S1d|1000']['gain'], sign=True)} / "
      f"{f(c2['atm|dvol|lot|S2|1000']['gain'], sign=True)} / {f(c2['atm|dvol|lot|S12d|1000']['gain'], sign=True)}, OTM {f(c2['otm|dvol|lot|S1d|1000']['gain'], sign=True)} / "
      f"{f(c2['otm|dvol|lot|S2|1000']['gain'], sign=True)} / {f(c2['otm|dvol|lot|S12d|1000']['gain'], sign=True)} CAGR points; reference gains {f(c2['atm|dvol|lot|S1d|1000']['gain_ref'], sign=True)} / "
      f"{f(c2['atm|dvol|lot|S2|1000']['gain_ref'], sign=True)} / {f(c2['atm|dvol|lot|S12d|1000']['gain_ref'], sign=True)}.\n")
    da = D43a['decision']
    if X:
        XR = X['D43a']['realized']; xr = XR['cells']; dr = XR['decision']; SS = X['D43a']['sensitivity']
        sn = lambda cap, ex, F, c, rd, h='0.02': SS[f'{cap}|{ex}|{F}|{c}|{rd}']['net'][h]
        w(f"- **D4.3-a short_leg_small_venue-H5, OKX lending on idle cash: {dr['status'].upper()} (fix round 1; the registered run recorded {da['status'].upper()}).** The verdict turns on how PREREG D4.3's "
          "\"plus a -12% one-day mark on cash on 2023-03-11\" is read (verifier finding 1). **Read as a realized loss** (12% of the cash held at the end of 2023-03-11 is lost and stays lost; the reading "
          "this fix round adopts, D-D4-R1): net Delta CAGR at hazard 2% (2022-01..2025-12-08) "
          + '; '.join(f"{k} USD {f(v['net_h2'], sign=True)} points (bar +0.5)" for k, v in dr['by_size'].items())
          + f" (1,000 USD {f(xr['1000']['net']['0.02'], sign=True)}); gross {f(xr['85']['gross'], sign=True)} / {f(xr['250']['gross'], sign=True)} / {f(xr['1000']['gross'], sign=True)}; the mark costs "
          f"{f(xr['85']['mark_pct_of_account'], 1)}% of the account at 85 and 250 USD (cash share {f(xr['85']['cash_share_mark_day'])} that day). **Read as a valuation that recovers the next day** (the registered "
          "D-D4-8): " + '; '.join(f"{k} USD {f(v['net_h2'], sign=True)}" for k, v in da['by_size'].items())
          + f", a pass only \"conditional on the 2023-03-11 mark being temporary\". S3 has no mark day: {f(da['by_size']['85']['s3_net_h2'], sign=True)} / {f(da['by_size']['250']['s3_net_h2'], sign=True)} under both readings. "
          "Which reading the text binds is the coordinator's / architect's decision under 2.14; the batch adopts the realized one because the PREREG lists the mark as a term of net Delta CAGR, the "
          "entry's only output, the merged hypothesis asks for a yield \"net of ... a depeg stress\", and arm (b) of the same entry uses the same phrase as a realized loss that enters its decision cell. "
          f"Under either reading the yield does not cover the single-venue design's own costs, which the registered arm does not charge (D-D4-R2): with the core at a 0.10% spot fee the net is "
          f"{f(sn(85, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} (85) / {f(sn(250, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} (250 USD) even with the temporary mark, and a one-time move of the account at "
          f"3.6 USD + 0.10% alone gives {f(sn(85, 'cex0', 3.6, 0.001, 'temporary'), sign=True)} (85) / {f(sn(250, 'cex0', 3.6, 0.001, 'temporary'), sign=True)} (250 USD). "
          + ("No row in the venue decision table under the adopted reading; if the coordinator / architect keeps the temporary reading, the row is the conditional one drafted under the owner notes. "
             if dr['status'] == 'failed' else "A row in the venue decision table. ")
          + "Printed beside the V0.05 cash-and-carry result (`trials.BACKFILL` carry: 'cash and carry (V0.05)', status failed, note '3-5% in 2025-26, as the interest'); the bot earns no interest on idle cash (`no_rf`), so the yield is compared with 0.\n")
    else:
      w(f"- **D4.3-a short_leg_small_venue-H5, OKX lending on idle cash: {da['status'].upper()}.** Net Delta CAGR at hazard 2% (2022-01..2025-12-08): "
      + '; '.join(f"{k} USD {f(v['net_h2'], sign=True)} points (bar +0.5; S3 {f(v['s3_net_h2'], sign=True)})" for k, v in da['by_size'].items())
      + f"; sizes meeting the rule: {da['sizes'] or 'none'}. " + ("A row in the venue decision table (moving cash to another venue is the owner's decision)." if da['status'] == 'passed' else 'No row.')
      + " Printed beside the V0.05 cash-and-carry result (`trials.BACKFILL` carry: 'cash and carry (V0.05)', status failed, note '3-5% in 2025-26, as the interest'); the bot earns no interest on idle cash (`no_rf`), so the yield is compared with 0.\n")
    db = D43b['decision']
    w(f"- **D4.3-b Hyperliquid carry on idle cash: {db['status'].upper()}.** Net Delta CAGR in the decision cell (hazard 2%, peg mark -5% at peg hazard 2%, 3.6 USD transfer, 0.10% conversion; "
      "2023-05-12..2025-12-08): " + '; '.join(f"{k} USD {f(v['net'], sign=True)} points (peg hazard 1%: {f(v['net_peg_h1'], sign=True)}; S3 {f(v['s3_net'], sign=True)})" for k, v in db['by_size'].items())
      + f"; sizes meeting the rule: {db['sizes'] or 'none'}. " + ('A row in the venue decision table.' if db['status'] == 'passed' else 'No row.') + " Compared with 0 (no_rf), beside the same BACKFILL carry line.\n")
    v4 = dict(D44['verdict']); sH = D44['series']['HL|WHL']; pH = D44['pnl']['HL|WHL|85']; sK = D44['series']['KR|KR3']; pK = D44['pnl']['KR|KR3|85']
    if X:      # D-D4-R5: HL3 has the same sign as WHL, so it is not "contradicted in S3" (2.3); the registered label is corrected here
        sH3 = D44['series']['HL|HL3']
        v4['HL_S3'] = (f"{X['labels']['D44_HL_S3']}: mean difference {f(sH3['mean_diff'], sign=True)} points a year against {f(sH['mean_diff'], sign=True)} on WHL "
                       f"(label corrected in fix round 1; the registered text said '{D44['verdict']['HL_S3']}')")
    w(f"- **D4.4 forward_data_plan-H7, Binance funding as the proxy: {v4['status'].upper()}.** Hyperliquid (2023-05-12..2025-12-08): mean difference {f(sH['mean_diff'], sign=True)} points a year "
      f"(bar |.| <= 2), daily correlation {f(sH['corr_daily'], 3)}, funding P&L difference {f(pH['diff'], 3, True)} points a year against a short-leg gain of {f(pH['short_gain_arith'])} "
      f"(ratio {f(pH['ratio'], 3)}, bar 0.10) -> {v4['HL']}; its S3 part: {v4['HL_S3']}. Kraken PF (S3 only, {sK['first']}..{sK['last']}): mean difference {f(sK['mean_diff'], sign=True)}, "
      f"P&L difference {f(pK['diff'], 3, True)} vs gain {f(pK['short_gain_arith'])} -> {v4['KR']}." + (
          " The verdict is the same if the short's gain is taken as a CAGR gain instead of the arithmetic short-leg P&L (D-D4-R6): Hyperliquid fails the mean-difference condition on its own "
          f"({f(sH['mean_diff'], sign=True)} > 2), so no gain convention can make it pass." if X else '') + "\n")
    for v, nm in (('V7short_HL', 'V7short_HL'), ('V7short_KRapp', 'V7short_KRapp')):
        d = D45['decision'][v]
        if X:      # D-D4-R5: labels compare with the observed S1 / S2 effects
            sx = D45['sources']; r_ = lambda wn, k: sx[wn]['res'][v][k]
            lab = (f"stress improvements (cliff / MaxDD) {f(r_('stress0', 'd_cliff_pts'), 1, True)} / {f(r_('stress0', 'd_mdd10_pts'), 1, True)} under stress (i) and "
                   f"{f(r_('stress10', 'd_cliff_pts'), 1, True)} / {f(r_('stress10', 'd_mdd10_pts'), 1, True)} under (ii): a stress improvement is negative ({d['stress_reversed']}), i.e. mostly the same sign "
                   f"as the negative S1 and S2 effects, not a reversal of them; S3 improvements {f(r_('S3', 'd_cliff_pts'), 1, True)} / {f(r_('S3', 'd_mdd10_pts'), 1, True)}: both positive "
                   f"({d['s3_same_sign']}), i.e. opposite in sign to the S1 and S2 effects. Both kill rules apply only to a variant that passed S1 and S2 (B6 shared, 2.3), so they are moot here "
                   "(labels corrected in fix round 1; the registered text said 'reversed under a 2018-19 stress: True; S3 of the same sign: True'). TWR drawdown instead of the account drawdown (D-D4-R6): "
                   f"S1 {f(r_('S1', 'd_mdd10_tw_pts'), 1, True)}, S2 {f(r_('S2', 'd_mdd10_tw_pts'), 1, True)} (bar 2): fails too, and the cliff condition fails in both windows; same verdict")
        else:
            lab = f"reversed under a 2018-19 stress: {d['stress_reversed']}; S3 of the same sign: {d['s3_same_sign']}"
        w(f"- **D4.5 goal_feasibility-H5, {nm}: {'PASSED' if d['passed'] else 'FAILED'}.** Improvement in P(cliff at 52 USD within 3 years) / in the worst-10% 3-year MaxDD, points, bars 3 / 2: "
          f"S1 source {f(d['S1']['d_cliff'], 1, True)} / {f(d['S1']['d_mdd10'], 1, True)}, S2 source {f(d['S2']['d_cliff'], 1, True)} / {f(d['S2']['d_mdd10'], 1, True)}; both windows met: {d['main_met']}; "
          f"{lab}. Pooled S12 source (decides nothing): {f(d['pooled_S12']['d_cliff'], 1, True)} / "
          f"{f(d['pooled_S12']['d_mdd10'], 1, True)}.")
    w(f"  D4.5 register status `{ts.get('D4.5', {}).get('status')}`; " + ('the risk value is stated in the owner\'s goal card for the passing variant(s).' if D45['status'] == 'passed' else 'no risk value is stated in the goal card.') + '\n')
    w(f"- **Vault:** {J.get('vault_open')}; one `vault_open` trial (vault_2025). S3 numbers below are kill-only and sit beside the contamination discount of D6.3 (an S3 annualized SR or t below 2.59 is consistent with selection noise).\n")
    w("- **Borderline (coordinator decision on A5):** D4 uses no 2.7 crash-registry event and no crash-day definition, so there is no borderline set to print.\n")
    w("- **Consequences (2.12):** nothing in D4 changes a live parameter. D4.2 can only list a forward item, D4.3 only adds a row to the venue decision table (moving cash is the owner's decision), "
      "D4.4 only fixes which funding series later backtests use, D4.5 only states a risk value in the owner's goal card."
      + (" After fix round 1 no D4 entry adds anything: D4.3-a's row exists only if the coordinator / architect keeps the temporary reading of the 2023-03-11 mark, and then only as the "
         "conditional row drafted under the owner notes." if X and X['D43a']['realized']['decision']['status'] == 'failed' else '') + "\n")

    # ------------------------------------------------------------------ notes for the owner / architect
    w('## Notes for the owner / architect\n')
    x3 = D43a['cells']; xb = D43b['cells']; s5 = D45['sources']
    w(f"- **The S1 definition (same root cause as B6's finding 6).** B6 shared fixes \"S1's gain\" to 2020-21, when V7's short lost money (reference gain {f(s1g, sign=True)} CAGR points at 85 USD). "
      "D4.1's share and D4.2's decision rule therefore cannot be read on S1; the S2, 2018-19 and IS shares are printed. A dated amendment would be needed to decide these rules on another span.")
    w(f"- **D4.1:** in S2 the inverse ETF keeps {f(c1['-0.05|S2|85']['kept'])}-{f(c1['0.1|S2|85']['kept'])} of the perp short's gain across the roll cells (85 USD), {f(c1['-0.05|stress0|85']['kept'])}-{f(c1['0.1|stress10|85']['kept'])} in 2018-19 and "
      f"{f(c1['-0.05|IS|85']['kept'])}-{f(c1['0.1|IS|85']['kept'])} over IS, with a shallower worst episode in S2 ({f(c1['0.0|S2|85']['worst_episode'])}% vs {f(c1['0.0|S2|85']['ref_worst_episode'])}%). "
      "No broker transfer cost or delay is charged (as the PREREG states); B6.5 shows that such costs dominate at these sizes.")
    w(f"- **D4.2:** puts lose where the perp short earns (S2 share {f(c2['atm|0.25|lot|S2|1000']['kept'])} ATM, {f(c2['otm|0.25|lot|S2|1000']['kept'])} OTM at 1,000 USD) and lose more than the perp where it loses (S1); "
      f"the premium bill at VRP 25% is {f(c2['atm|0.25|lot|S1|1000']['premium_pct_yr'], 1)}% (ATM) / {f(c2['otm|0.25|lot|S1|1000']['premium_pct_yr'], 1)}% (OTM) of the mean account a year in S1. "
      "With 0.01 BTC lots nothing is bought at 85 or 250 USD, nor at 1,000 USD in S3 (V7's short notional is below one lot at S3 prices).")
    if X:
        xr = X['D43a']['realized']['cells']; SS = X['D43a']['sensitivity']; sn = lambda cap, ex, F, c, rd: SS[f'{cap}|{ex}|{F}|{c}|{rd}']['net']['0.02']
        w(f"- **D4.3-a** (fix round 1) rests on how the 2023-03-11 mark is read. As a temporary valuation (registered) it meets its bar at 85 and 250 USD ({f(x3['S2|85']['net']['0.02'], sign=True)} points net "
          f"at hazard 2%, gross {f(x3['S2|85']['gross'], sign=True)}, mean cash share {f(x3['S2|85']['cash_share'], 2)}); as a realized loss (adopted, D-D4-R1) the same cash loses "
          f"{f(xr['85']['mark_usd'])} USD at 85 USD ({f(xr['85']['mark_pct_of_account'], 1)}% of the account; the marked day returns {f(xr['85']['mark_day_return'], sign=True)}%), which costs about "
          f"{f(x3['S2|85']['gross'] - xr['85']['gross'])} CAGR points a year over the 3.9-year window, more than the yield earns: net {f(xr['85']['net']['0.02'], sign=True)}. S3 is smaller ({f(x3['S3|85']['net']['0.02'], sign=True)}) "
          "and turns negative at hazard 5%. The arm presumes the cash sits at OKX (the note's design B, the whole bot at one venue) while the core keeps CEX.IO's 0% fee and pays no transfer, "
          f"as the PREREG text has it; with the core at a 0.10% spot fee the net is {f(sn(85, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} / {f(sn(250, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} / "
          f"{f(sn(1000, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} (85 / 250 / 1,000 USD, temporary mark), so the yield is smaller than the fee a single-venue design would pay (D-D4-R2).")
        w("- **Venue decision table row for D4.3-a (only if the coordinator / architect keeps the temporary reading; draft):** \"OKX USDT lending x 0.9 on the idle cash, design B (the whole bot "
          f"at OKX), 2022-01..2025-12-08: net {f(x3['S2|85']['net']['0.02'], sign=True)} (85 USD) / {f(x3['S2|250']['net']['0.02'], sign=True)} (250 USD) points a year at hazard 2%, **conditional on the "
          f"2023-03-11 mark being temporary** (realized: {f(xr['85']['net']['0.02'], sign=True)} / {f(xr['250']['net']['0.02'], sign=True)}). Not charged in that number: OKX's spot fee for the core "
          f"(at 0.10%: {f(sn(85, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} / {f(sn(250, 'cex10', 0.0, 0.0, 'temporary'), sign=True)}) and the move of the account (one-time 1 USD + 0% / 3.6 USD + 0.10% / "
          f"7 USD + 0.25%: {f(sn(85, 'cex0', 1.0, 0.0, 'temporary'), sign=True)} / {f(sn(85, 'cex0', 3.6, 0.001, 'temporary'), sign=True)} / {f(sn(85, 'cex0', 7.0, 0.0025, 'temporary'), sign=True)} at 85 USD, "
          f"{f(sn(250, 'cex0', 1.0, 0.0, 'temporary'), sign=True)} / {f(sn(250, 'cex0', 3.6, 0.001, 'temporary'), sign=True)} / {f(sn(250, 'cex0', 7.0, 0.0025, 'temporary'), sign=True)} at 250 USD); "
          f"fee and a 3.6 USD + 0.10% move together: {f(sn(85, 'cex10', 3.6, 0.001, 'temporary'), sign=True)} / {f(sn(250, 'cex10', 3.6, 0.001, 'temporary'), sign=True)}. Moving cash is the owner's decision.\"")
    else:
      w(f"- **D4.3-a** meets its bar at 85 and 250 USD (+{f(x3['S2|85']['net']['0.02'])} points net at hazard 2%, gross {f(x3['S2|85']['gross'], sign=True)}, mean cash share {f(x3['S2|85']['cash_share'], 2)}); "
        f"S3 is smaller ({f(x3['S3|85']['net']['0.02'], sign=True)}) and turns negative at hazard 5%. It presumes the cash sits at OKX (the note's design B, the whole bot at one venue); "
        "B6.1's OKX arms carry that design's spot fees. The -12% mark on 2023-03-11 moved neither MaxDD nor the worst day.")
    w(f"- **D4.3-b** fails at every transfer cell: even at 1 USD and 0% conversion the net is {f(xb['1.0|0.0|WHL|85']['net']['0.02|0.02|-0.05'], sign=True)} (85 USD) / "
      f"{f(xb['1.0|0.0|WHL|250']['net']['0.02|0.02|-0.05'], sign=True)} (250 USD) points a year. The carry earns about {f(xb['3.6|0.001|WHL|85']['funding_pts'], sign=True)} points a year "
      f"(about 10% of the account short), while about {f(xb['3.6|0.001|WHL|85']['moves_yr'], 1)} moves a year (month starts plus {f(xb['3.6|0.001|WHL|85']['calls_yr'], 1)} cash calls) cost "
      f"{f(xb['3.6|0.001|WHL|85']['transfer_usd_yr'], 1)} USD a year at 3.6 USD; the range bid also loses its cash.")
    w(f"- **D4.4:** Hyperliquid's funding averaged about twice Binance's over 2023-05-12..2025-12-08 ({f(sH['mean_venue'], 1)} vs {f(sH['mean_binance'], 1)} points a year; the short-leg note's "
      "independent table gives 14.1 vs 7.2 on 2023-06-08..2026-11-30), so the proxy understates the carry a Hyperliquid short receives. V7's short is on mostly when funding is low, so its "
      f"modelled funding P&L moves little ({f(pH['diff'], 3, True)} points a year); the P&L part cannot pass because the short lost in that window ({f(pH['short_gain_arith'], sign=True)}). "
      "Later backtests use Hyperliquid's own funding from 2023-05-12 (B6 already did for its Hyperliquid arms). Kraken's year agrees with Binance (mean difference "
      f"{f(sK['mean_diff'], 2, True)}), which is S3-only evidence and cannot support the proxy (2.3).")
    w(f"- **D4.5:** with the S1, S2 and pooled sources the short raises the cliff probability and deepens the worst-10% drawdown at 85 USD. Likely drivers (an inference; no decomposition was "
      f"computed): the PREREG's 2 x 1 USD per episode (about {f(s5['S2']['res']['V7short_HL']['episodes_per_yr_src'], 1)} episodes a year, roughly 4-7% of an 85-140 USD account a year) and the larger "
      "timing haircut on the short variants (their in-sample excess over a constant-exposure twin is larger). Without drag and costs (the TWR column) the short's worst-10% drawdown improvement is small and positive except in S1 "
      f"({f(s5['S2']['res']['V7short_HL']['d_mdd10_tw_pts'], 1, True)} in S2, {f(s5['IS']['res']['V7short_HL']['d_mdd10_tw_pts'], 1, True)} over IS). The goal card states no risk value.\n")

    # ------------------------------------------------------------------ inputs and checks
    w('## Inputs from earlier batches\n')
    w("- Batch L: lib accepted (coordinator decision on A5: the L.1 fail branch applies; the crash registry stays on the engine close). D4 reads no registry event.")
    w("- B6 (out/B6): the S1-venue reference design (D-B6-6) and its engine (b6_short.ENG_B6_PATTERNS, imported); its registered S1 short-leg gain was negative at every size, "
      "which is why D-D4-3 fixes the non-positive-gain convention of B6's fix round (D-B6-15) before this run; Hyperliquid funding and OKX lending caches.")
    w("- D6.3 contamination discount (2.11 e) is printed beside S3 numbers; D6.4: verdicts stand, no descriptive-only label. B5: no fill haircut, flat 2 bp; D4 trades only at engine bars.\n")
    w(f"Input spans: {json.dumps(inp, default=str)}\n")
    w('## Engine checks (D-D4-1; differences and residuals only, run before the arms)\n')
    w('| check | value |\n|---|---|')
    for k, v in ck.items(): w(f'| {k} | {v} |')
    w('')

    # ------------------------------------------------------------------ D4.1
    w('## D4.1 instruments_venues-H13V: inverse-ETF short leg (deterministic, output only)\n')
    w("Gain = CAGR(V7ns + ETF short) - CAGR(V7ns), same window and size; reference = the S1-venue perp short (D-D4-3); kept = gain / reference gain when that is positive. "
      "Windows are fresh runs (D-D4-2); stress0 / stress10 = 2018-19 with the reference under funding stress (i) / (ii) (the ETF has no perp funding). "
      "Leg = the ETF leg's arithmetic P&L in points a year; worst episode in % of the account before it.\n")
    for cap in ('85', '250', '1000'):
        w(f'**{cap} USD**\n')
        w('| roll c | window | CAGR ETF arm | CAGR V7ns | CAGR ref | gain arm | gain ref | kept | ratio | B6.2 conv. (0.7) | ETF leg pts/yr | ref leg pts/yr | worst ETF episode % | worst ref episode % | episodes | MaxDD arm / V7ns / ref |')
        w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for c in ('-0.05', '0.0', '0.05', '0.1'):
            for wn in ('stress0', 'stress10', 'S1', 'S2', 'S3', 'S12', 'IS'):
                x = c1.get(f'{c}|{wn}|{cap}')
                if not x: continue
                w(f"| {f(float(c) * 100, 0, True)}% | {wn} | {f(x['cagr'])} | {f(x['cagr_v7ns'])} | {f(x['cagr_ref'])} | {f(x['gain'], sign=True)} | {f(x['gain_ref'], sign=True)} | {f(x['kept'])} | "
                  f"{f(x['readings']['ratio'])} | {x['readings']['b62_convention']} | {f(x['leg_pts'], sign=True)} | {f(x.get('ref_leg_pts'), sign=True)} | {f(x['worst_episode'])} | {f(x['ref_worst_episode'])} | "
                  f"{x['episodes']} | {f(x['maxdd'])} / {f(x['maxdd_v7ns'])} / {f(x['maxdd_ref'])} |")
        w('')
    if X and X.get('D41_tracking'):
        TRx = X['D41_tracking']
        w("**Tracking gap vs a constant -1x**, per ETF episode, ETF return minus -1 x the index return, % points (daily reset, fee, rf and roll included). Fix round 1 (D-D4-R4): the registered "
          "table was labelled IS 2018-01-01..2025-12-08 but its episodes ran on the NYSE closes to 2026-12-10, so it held S3's episodes too; it is re-cut here from the same NAV arrays. IS = episodes "
          "opened from 2018-01-01 and closed by 2025-12-08 (one episode still open on 2025-12-08 is left out); S3 (kill-only, descriptive) = a fresh start on 2025-12-09, episodes closed by "
          "2026-12-08 (one still open then is left out); the third row is the registered table, relabelled. Descriptive: no verdict reads it.\n")
        w('| roll c | span | episodes | mean | median | 5th pct | 95th pct | left out (open at the span end) |\n|---|---|---|---|---|---|---|---|')
        for c, rows in TRx.items():
            for lab, x in rows.items():
                nm = {'IS': 'IS 2018-01-01..2025-12-08', 'S3': 'S3 2025-12-09..2026-12-08', 'IS+S3 (registered table)': 'registered: 2018-01-01..2026-12-10 (IS + S3)'}[lab]
                w(f"| {f(float(c) * 100, 0, True)}% | {nm} | {x['episodes']} | {f(x['mean'], 2, True)} | {f(x['median'], 2, True)} | {f(x['p05'], 2, True)} | {f(x['p95'], 2, True)} | {x['open_at_end'] if lab != 'IS+S3 (registered table)' else 0} |")
        w('')
    elif D41.get('tracking'):
        w("**Tracking gap vs a constant -1x** (per ETF episode over IS 2018-01-01..2025-12-08, ETF return minus -1 x the index return, % points; daily reset, fee, rf and roll included):\n")
        w('| roll c | episodes | mean | median | 5th pct | 95th pct |\n|---|---|---|---|---|---|')
        for c, x in D41['tracking'].items(): w(f"| {f(float(c) * 100, 0, True)}% | {x['episodes']} | {f(x['mean'], 2, True)} | {f(x['median'], 2, True)} | {f(x['p05'], 2, True)} | {f(x['p95'], 2, True)} |")
        w('')

    # ------------------------------------------------------------------ D4.2
    w('## D4.2 instruments_venues-H5: long puts as the short leg (deterministic, synthetic Black-Scholes screen)\n')
    w("Gain and kept as in D4.1. Premium = USD a year paid for puts (and % of the mean account value); received = sale and settlement proceeds a year; fees a year. "
      "Lots: 0.01 BTC (85 and 250 USD buy nothing: a lot exceeds V7's short notional), div: no rounding. The decision cell is marked **bold**.\n")
    def put_table(keys):
        w('| put | IV | lots | window | size | gain arm | gain ref | kept | ratio | B6.2 conv. (0.5) | premium USD/yr | premium %/yr | received USD/yr | fees USD/yr | leg pts/yr | worst episode % | episodes | skipped (lot) | MaxDD arm / V7ns |')
        w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for k in keys:
            x = c2.get(k)
            if not x: continue
            spec, iv, lot, wn, cap = k.split('|'); b = '**' if (iv == '0.25' and lot == 'lot' and wn == 'S1' and cap == '1000') else ''
            w(f"| {b}{spec}{b} | {('VRP ' + f(float(iv) * 100, 0) + '%') if iv != 'dvol' else 'DVOL'} | {lot} | {wn} | {cap} | {b}{f(x['gain'], sign=True)}{b} | {f(x['gain_ref'], sign=True)} | {b}{f(x['kept'])}{b} | "
              f"{f(x['readings']['ratio'])} | {x['readings']['b62_convention']} | {f(x['premium_usd_yr'])} | {f(x['premium_pct_yr'])} | {f(x['received_usd_yr'])} | {f(x['fees_usd_yr'])} | "
              f"{f(x['leg_pts'], sign=True)} | {f(x['worst_episode'])} | {x['episodes']} | {x['skipped_lot']} | {f(x['maxdd'])} / {f(x['maxdd_v7ns'])} |")
        w('')
    w('**1,000 USD, 0.01 BTC lots (the decision size)**\n')
    put_table([f'{s}|{v}|lot|{wn}|1000' for s in ('atm', 'otm') for v in ('0.1', '0.25', '0.4') for wn in ('stress0', 'stress10', 'S1', 'S2', 'S3', 'S12', 'IS')])
    w('**Divisible (no lot), 85 and 1,000 USD**\n')
    put_table([f'{s}|{v}|div|{wn}|{cap}' for cap in ('85', '1000') for s in ('atm', 'otm') for v in ('0.1', '0.25', '0.4') for wn in ('stress0', 'stress10', 'S1', 'S2', 'S3', 'S12', 'IS')])
    w('**Lots at 85 and 250 USD (VRP 25%)**\n')
    put_table([f'{s}|0.25|lot|{wn}|{cap}' for cap in ('85', '250') for s in ('atm', 'otm') for wn in ('stress0', 'S1', 'S2', 'S3', 'IS')])
    w('**DVOL arm (descriptive)**\n')
    put_table([f'{s}|dvol|{lot}|{wn}|{cap}' for lot, caps in (('lot', ('85', '250', '1000')), ('div', ('85', '1000'))) for cap in caps for s in ('atm', 'otm') for wn in ('S1d', 'S2', 'S3', 'S12d')])

    # ------------------------------------------------------------------ D4.3
    w('## D4.3 short_leg_small_venue-H5: yield on idle quote cash (deterministic)\n')
    w('**Arm (a), OKX USDT lending x 0.9 on V7ns cash** (gross = CAGR with yield - CAGR without; net = gross - h x 50% x mean cash share; the -12% mark on 2023-03-11 lowers that day\'s value by 12% of its cash)\n')
    w('| window | size | CAGR arm | CAGR V7ns | gross | mean cash share | net h 1% | net h 2% | net h 5% | interest USD | MaxDD | MaxDD with mark | worst day % | worst day with mark % | MaxDD V7ns |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for k, x in D43a['cells'].items():
        wn, cap = k.split('|')
        w(f"| {wn} | {cap} | {f(x['cagr'])} | {f(x['cagr_v7ns'])} | {f(x['gross'], sign=True)} | {f(x['cash_share'], 3)} | {f(x['net']['0.01'], sign=True)} | {f(x['net']['0.02'], sign=True)} | "
          f"{f(x['net']['0.05'], sign=True)} | {f(x['interest_usd'])} | {f(x['maxdd'])} | {f(x['maxdd_marked'])} | {f(x['worst_day'])} | {f(x['worst_day_marked'])} | {f(x['maxdd_v7ns'])} |")
    w('')
    if X:
        XA = X['D43a']; xr = XA['realized']['cells']; dT = XA['temporary']['decision']; dR = XA['realized']['decision']
        w("**Arm (a) under the two readings of the 2023-03-11 mark (fix round 1, D-D4-R1).** PREREG D4.3: \"... minus hazard {1, 2, 5}% a year x LGD 50% x the mean cash share, plus a -12% one-day mark on "
          "cash on 2023-03-11. ... Output: net Delta CAGR\". The registered run (D-D4-8) read the mark as a valuation that recovers the next day: it then cannot move net Delta CAGR, the output and "
          "decision metric (the table above). Read as a realized loss, 12% of the cash held at the end of 2023-03-11 UTC is lost and stays lost (applied at the day's last engine bar, the 5-minute "
          f"bar labelled {X['identity_checks'].get('mark_bar_utc')} by its end; that day's value equals the registered marked value, relative difference "
          f"{max(X['reproduction'][f'{c}_mark_day_value_vs_registered_marked'] for c in ('85', '250', '1000')):.2g}, and every earlier day is unchanged, {max(X['reproduction'][f'{c}_pre_mark_max_rel_diff'] for c in ('85', '250', '1000')):.2g}). "
          "The PREREG attaches no hazard to this mark (unlike arm (b)'s peg mark), so it is applied with certainty. Fresh engine runs (registered as D4.3-a-fix1), S2 2022-01-01..2025-12-08:\n")
        w('| size | reading | CAGR arm | CAGR V7ns | gross | mean cash share | net h 1% | net h 2% | net h 5% | cash share on 2023-03-11 | mark USD | mark % of account | marked day return % | MaxDD | worst day % |')
        w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
        for cap in ('85', '250', '1000'):
            t_ = D43a['cells'][f'S2|{cap}']; r_ = xr[cap]
            w(f"| {cap} | temporary (registered) | {f(t_['cagr'])} | {f(t_['cagr_v7ns'])} | {f(t_['gross'], sign=True)} | {f(t_['cash_share'], 3)} | {f(t_['net']['0.01'], sign=True)} | **{f(t_['net']['0.02'], sign=True)}** | "
              f"{f(t_['net']['0.05'], sign=True)} | {f(r_['cash_share_mark_day'], 3)} | {f(r_['mark_usd'])} (recovered next day) | {f(r_['mark_pct_of_account'])} | {f(r_['mark_day_return'], sign=True)} | {f(t_['maxdd_marked'])} | {f(t_['worst_day_marked'])} |")
            w(f"| {cap} | realized (adopted) | {f(r_['cagr'])} | {f(r_['cagr_v7ns'])} | {f(r_['gross'], sign=True)} | {f(r_['cash_share'], 3)} | {f(r_['net']['0.01'], sign=True)} | **{f(r_['net']['0.02'], sign=True)}** | "
              f"{f(r_['net']['0.05'], sign=True)} | {f(r_['cash_share_mark_day'], 3)} | {f(r_['mark_usd'])} (lost) | {f(r_['mark_pct_of_account'])} | {f(r_['mark_day_return'], sign=True)} | {f(r_['maxdd'])} | {f(r_['worst_day'])} |")
        w('')
        w('| decision (h 2%, bar +0.5; S3 kill-only, no mark day in S3) | 85 USD | 250 USD | S3 85 / 250 | status | venue-table row |\n|---|---|---|---|---|---|')
        for lab, d_ in (('temporary mark (registered D-D4-8)', dT), ('realized mark (adopted, D-D4-R1)', dR)):
            w(f"| {lab} | {f(d_['by_size']['85']['net_h2'], sign=True)} | {f(d_['by_size']['250']['net_h2'], sign=True)} | {f(d_['by_size']['85']['s3_net_h2'], sign=True)} / {f(d_['by_size']['250']['s3_net_h2'], sign=True)} | "
              f"{d_['status']} | {('conditional on the 2023-03-11 mark being temporary' if d_ is dT else 'none') if d_['status'] == 'passed' else 'none'} |")
        w('')
        w("**Why arm (a) and arm (b) read \"one-day mark\" differently in the registered run.** D-D4-8 and D-D4-9 were written separately before the run. Arm (b)'s mark comes with a hazard "
          "(\"a one-day mark of {0, -5, -20}% on the UBTC leg at hazard {1, 2}% a year\") and sits in the decision cell (\"at a -5% peg mark\"), so D-D4-9 read it as an expected realized loss "
          "(an unwind at the mark when the peg breaks). Arm (a)'s mark has a fixed date and no hazard, and D-D4-8 read it as a replay of the 2023 USDC price path, which recovered within days; "
          "that reading was not checked against D-D4-9 or against the entry's output before the run. The same phrase in one entry should have one meaning, and only the realized meaning lets "
          "the term do what the text says it does (enter net Delta CAGR). The fix round therefore reads both arms' marks as realized losses (arm (a) with certainty on its date, arm (b) at its hazard), "
          "records the change as a deviation (2.14) and prints both readings. This is a reading decision, not a new estimate: the binding reading is for the coordinator / architect to confirm.\n")
        SS = XA['sensitivity']
        w("**Arm (a) sensitivity: venue fee and transfer (fix round 1, D-D4-R2; reported, decides nothing; registered as D4.3-a-sens-fix1).** The registered arm earns OKX lending while the core "
          "keeps CEX.IO's 0% fee (cex0) and nothing is paid to move the account to OKX, as the PREREG text states. Here: the core at a 0.10% spot fee (the engine's cex10, the single-venue "
          "design at OKX; the source note lists OKX spot at 0.08/0.10%, unverified) and a one-time move of the whole account to OKX on the window's first day at B6.5's costs (the run starts "
          "with capital x (1 - c) - F and that loss is charged once). Gross and net Delta CAGR (hazard 2%) against V7ns at cex0 without yield, S2, points a year:\n")
        w('| size | core fee | transfer F + c | gross (temporary) | net h 2% (temporary) | gross (realized) | net h 2% (realized) | mean cash share | MaxDD |\n|---|---|---|---|---|---|---|---|---|')
        for cap in ('85', '250', '1000'):
            for ex in ('cex0', 'cex10'):
                for F, c in (('0.0', '0.0'), ('1.0', '0.0'), ('3.6', '0.001'), ('7.0', '0.0025')):
                    a_ = SS[f'{cap}|{ex}|{F}|{c}|temporary']; b_ = SS[f'{cap}|{ex}|{F}|{c}|realized']
                    tr = 'none' if F == '0.0' else f"{F} USD + {f(float(c) * 100)}%"
                    w(f"| {cap} | {'0%' if ex == 'cex0' else '0.10%'} | {tr} | {f(a_['gross'], sign=True)} | {f(a_['net']['0.02'], sign=True)} | {f(b_['gross'], sign=True)} | {f(b_['net']['0.02'], sign=True)} | "
                      f"{f(a_['cash_share'], 3)} | {f(a_['maxdd'])} |")
        w('')
    w('**Arm (b), Hyperliquid carry: every transfer cell at the decision hazard and peg (h 2%, peg -5% at peg hazard 2%)** (gross = CAGR with carry - CAGR of V7ns; shares = mean share of the account; costs and funding in USD a year)\n')
    w('| window | size | F USD | conv. | CAGR arm | CAGR V7ns | gross | net (decision h/peg) | HL share | UBTC share | transit share | moves/yr | cash calls/yr | transfer USD/yr | conversion USD/yr | HL fees USD/yr | funding USD/yr | funding pts | costs pts | MaxDD arm / V7ns |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for k, x in D43b['cells'].items():
        F, c, wn, cap = k.split('|'); b = '**' if (F == '3.6' and c == '0.001') else ''
        w(f"| {wn} | {cap} | {b}{F}{b} | {b}{f(float(c) * 100)}%{b} | {f(x['cagr'])} | {f(x['cagr_v7ns'])} | {f(x['gross'], sign=True)} | {b}{f(x['net']['0.02|0.02|-0.05'], sign=True)}{b} | {f(x['hl_share'], 3)} | "
          f"{f(x['ubtc_share'], 3)} | {f(x['transit_share'], 4)} | {f(x['moves_yr'], 1)} | {f(x['calls_yr'], 1)} | {f(x['transfer_usd_yr'])} | {f(x['conversion_usd_yr'])} | {f(x['hl_fees_usd_yr'])} | "
          f"{f(x['funding_usd_yr'])} | {f(x['funding_pts'], sign=True)} | {f(x['cost_pts'], sign=True)} | {f(x['maxdd'])} / {f(x['maxdd_v7ns'])} |")
    w('')
    if X: w(f"Fix round 1 (D-D4-R3): arm (b) was rerun with b_D4's unchanged engine and analysis (registered as D4.3-b-fix1, {X['n_runs_by_trial'].get('D4.3-b-fix1')} engine runs); every number in the two arm (b) tables "
            f"is reproduced (maximum absolute difference {X['reproduction']['arm_b_vs_registered']:.3g}); its verdict is unchanged ({X['D43b']['decision']['status']}).\n")
    w('**Arm (b): hazard and peg grid in the decision transfer cell (3.6 USD, 0.10%)**, net Delta CAGR in points a year\n')
    hdr = [f'h {int(float(h) * 100)}% / peg {int(float(hp) * 100)}% x {int(float(m) * 100)}%' for h in ('0.01', '0.02', '0.05') for hp in ('0.01', '0.02') for m in ('0.0', '-0.05', '-0.2')]
    w('| window | size | ' + ' | '.join(hdr) + ' |'); w('|---|---|' + '---|' * len(hdr))
    for wn in ('WHL', 'S3'):
        for cap in ('85', '250'):
            x = D43b['cells'][f'3.6|0.001|{wn}|{cap}']
            w(f'| {wn} | {cap} | ' + ' | '.join(f(x['net'][f'{h}|{hp}|{m}'], sign=True) for h in ('0.01', '0.02', '0.05') for hp in ('0.01', '0.02') for m in ('0.0', '-0.05', '-0.2')) + ' |')
    w('')

    # ------------------------------------------------------------------ D4.4
    w('## D4.4 forward_data_plan-H7: Binance funding as the proxy for the fine-lot venues (deterministic)\n')
    w('Annualized carry in points a year (positive = longs pay shorts, which a short receives). Difference = venue - Binance.\n')
    w('| venue / window | days | first | last | mean venue | mean Binance | mean diff | SD diff | 95th pct abs diff (daily) | 2.5 / 97.5 pct diff | 8h buckets | mean diff 8h | 95th pct abs diff 8h | corr daily | Spearman daily | corr 8h |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for k, x in D44['series'].items():
        w(f"| {k} | {x['days']} | {x['first']} | {x['last']} | {f(x['mean_venue'], sign=True)} | {f(x['mean_binance'], sign=True)} | {f(x['mean_diff'], sign=True)} | {f(x['sd_diff'])} | {f(x['p95_abs_daily'])} | "
          f"{f(x['p025_daily'], sign=True)} / {f(x['p975_daily'], sign=True)} | {x['buckets8']} | {f(x['mean_diff_8h'], sign=True)} | {f(x['p95_abs_8h'])} | {f(x['corr_daily'], 3)} | {f(x['spearman_daily'], 3)} | {f(x['corr_8h'], 3)} |")
    w('')
    w('Short-leg funding P&L (reference design, D-D4-3, fresh runs per window), points a year of equity; the short\'s gain = the Binance run\'s arithmetic short-leg P&L:\n')
    w('| venue / window / size | funding Binance run | funding venue run | difference | short gain (Binance run) | difference / gain (bar 0.10) |\n|---|---|---|---|---|---|')
    for k, x in D44['pnl'].items(): w(f"| {k} | {f(x['fund_pts_binance'], 3, True)} | {f(x['fund_pts_venue'], 3, True)} | {f(x['diff'], 3, True)} | {f(x['short_gain_arith'], sign=True)} | {f(x['ratio'], 3, True)} |")
    w('')
    w('| decision | mean ok | P&L ok | gain positive | met |\n|---|---|---|---|---|')
    for k, x in D44['decision'].items(): w(f"| {k} | {x['mean_ok']} | {x['pnl_ok']} | {x['gain_positive']} | {x['met']} |")
    w(f"\nVerdict: Hyperliquid: {v4['HL']}; Hyperliquid S3: {v4['HL_S3']}; Kraken: {v4['KR']}.\n")

    # ------------------------------------------------------------------ D4.5
    w('## D4.5 goal_feasibility-H5: the short leg\'s risk value (deterministic Monte Carlo)\n')
    w("Central scenario (BTC forward median 15%/yr by drift shift, 50% timing haircut), stationary bootstrap L = 60, 10,000 paths, 1,096 days, seed 7, 85 USD, no deposits, cliff drag, "
      "1 USD per short opening or closing. Each row's source = that window's own days (fresh 85 USD runs). Improvements: P(cliff) lower = positive; worst-10% MaxDD shallower = positive.\n")
    w('| source | days | BTC src CAGR | drift shift bp/day | timing pts/yr V7ns / HL / KR | P(cliff) BTC / V7ns / HL / KR | worst-10% MaxDD V7ns / HL / KR | improvement HL cliff / MaxDD | improvement KR cliff / MaxDD | TWR worst-10% improvement HL / KR | median end USD V7ns / HL / KR | episodes/yr HL / KR |')
    w('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for wn, S in D45['sources'].items():
        i = S['info']; r = S['res']; tm = i['timing_ann_pts']
        w(f"| {wn} | {i['n_src']} | {f(i['src_btc_cagr'], 1)} | {f(i['drift_shift_bp_day'], 2, True)} | {f(tm['V7ns'], 1, True)} / {f(tm['V7short_HL'], 1, True)} / {f(tm['V7short_KRapp'], 1, True)} | "
          f"{f(r['BTC']['p_cliff'] * 100, 1)} / {f(r['V7ns']['p_cliff'] * 100, 1)} / {f(r['V7short_HL']['p_cliff'] * 100, 1)} / {f(r['V7short_KRapp']['p_cliff'] * 100, 1)} | "
          f"{f(r['V7ns']['mdd_p10'], 1)} / {f(r['V7short_HL']['mdd_p10'], 1)} / {f(r['V7short_KRapp']['mdd_p10'], 1)} | {f(r['V7short_HL']['d_cliff_pts'], 1, True)} / {f(r['V7short_HL']['d_mdd10_pts'], 1, True)} | "
          f"{f(r['V7short_KRapp']['d_cliff_pts'], 1, True)} / {f(r['V7short_KRapp']['d_mdd10_pts'], 1, True)} | {f(r['V7short_HL']['d_mdd10_tw_pts'], 1, True)} / {f(r['V7short_KRapp']['d_mdd10_tw_pts'], 1, True)} | "
          f"{f(r['V7ns']['end_p50'], 0)} / {f(r['V7short_HL']['end_p50'], 0)} / {f(r['V7short_KRapp']['end_p50'], 0)} | {f(r['V7short_HL']['episodes_per_yr_src'], 1)} / {f(r['V7short_KRapp']['episodes_per_yr_src'], 1)} |")
    w('')
    if X:
        w("Reading the stress and S3 rows (fix round 1, D-D4-R5): the S1 and S2 improvements are negative for both variants (the short adds cliff risk and deepens the worst-10% drawdown), so "
          "neither variant passes S1 and S2, and the 2018-19 stress and S3 kill rules (which apply to a variant that passed) are moot. The stress improvements are mostly negative too (the same sign "
          "as S1 and S2) and the S3 improvements are positive (the opposite sign); the registered labels 'reversed under a 2018-19 stress: True' and 'S3 of the same sign: True' compared with 0 and "
          "are corrected in the verdict lines. With the TWR drawdown (the column 'TWR worst-10% improvement') the verdict is the same: S1 negative, S2 below the 2-point bar.\n")

    # ------------------------------------------------------------------ deviations, trials, files
    w('## Deviations and choices (2.14)\n')
    w('Choices fixed in b_D4.py before the registered run (the PREREG text leaves them open), verbatim:\n')
    for x in choices(): w('- ' + x.replace('\n', ' ').replace('  ', ' '))
    w('\nDepartures from the PREREG text and their reasons (2.14):\n')
    for x in [
        "Aborted attempt 1 (D-D4-15): crashed in the put-array construction before any analysis; its 8 keys archived; the batch rerun once under new keys (counted in the register).",
        "\"lib-built\" short-leg series (D4.5) and every D4 engine run use the B6 engine (lib_engine.SHORT_PATTERNS plus b6_short's hooks), not lib_engine.run_short directly: run_short has no "
        "price-dependent core minimum, which 2.6 makes the default at 85 and 250 USD. With neutral hooks the two are identical (D-B6-1, and this batch's neutral check).",
        "D4.4's Kraken series exists only inside S3 (Kraken keeps about one year of history), so its comparison is kill-only and cannot support the proxy; Hyperliquid is decided on 2023-05-12..2025-12-08.",
        "D4.5 resamples each window's own days (B6 shared: the windows for any pass are S1 and S2) instead of goal_feasibility's 2014-2026 history; its note's H1x reading (excluding the HO year) is replaced "
        "by the PREREG's central scenario and the S3 kill-only rule.",
        "Sizes: the PREREG names none for D4.1, D4.2 and D4.3 (a); 2.6's 85 USD is primary, 250 and 1,000 USD are reported; D4.2 is decided at 1,000 USD because 0.01 BTC lots buy nothing below it (D-D4-7); "
        "D4.3 is judged at 85 and at 250 USD and the venue-table row states the sizes that meet it.",
    ]: w('- ' + x)
    for x in J.get('deviations', []): w('- ' + x)
    w('')
    if X:
        w('Choices and departures of fix round 1 (logged after the registered run, 2.14; verbatim from b_D4_fix1.py):\n')
        for x in choices('b_D4_fix1.py', r'D-D4-R\d+ '): w('- ' + re.sub(r'\s+', ' ', x))
        w('')
        w("Departure from the registered run's own choice (2.14): D-D4-R1 replaces D-D4-8's reading of the arm (a) mark after the run was seen. It goes in the stricter direction (the registered "
          "pass becomes a fail), it is motivated by the PREREG text and by arm (b)'s reading of the same phrase (verifier finding 1), not by the outcome, and both readings are printed. "
          "The coordinator / architect may confirm it or keep the registered reading; under the registered reading the pass is labelled \"conditional on the 2023-03-11 mark being temporary\".\n")
    if X:
        XR = X['D43a']['realized']; xr = XR['cells']; dT = X['D43a']['temporary']['decision']; SS = X['D43a']['sensitivity']; TRx = X['D41_tracking']['0.0']; rp = X['reproduction']
        sn = lambda cap, ex, F, c, rd: SS[f'{cap}|{ex}|{F}|{c}|{rd}']['net']['0.02']
        ratio = lambda cap: ((1 + xr[cap]['cagr'] / 100) / (1 + D43a['cells'][f'S2|{cap}']['cagr'] / 100)) ** (1437 / 365.)
        w('## Verification log\n')
        w(f"Fix round 1 ({X['run_utc']['start'][:10]}; b_D4_fix1.py, {X['n_runs']} counted engine runs). Findings of the adversarial verifier on the first D4 report and their outcomes.\n")
        w('| # | severity | finding | outcome |\n|---|---|---|---|')
        rows = [
            ('1', 'serious', "D4.3-a, the batch's only PASS, holds only because PREREG D4.3's \"-12% one-day mark on cash on 2023-03-11\" was read as a valuation that recovers the next day (D-D4-8), "
             "under which the term cannot change net Delta CAGR, the entry's only output; arm (b) reads the same phrase as a realized loss (D-D4-9); RESULTS did not say the pass depends on this.",
             f"**Fixed; verdict changed to {XR['decision']['status'].upper()} (D-D4-R1).** Both readings computed with fresh registered engine runs rather than by rescaling (D4.3-a-fix1): temporary "
             f"{f(dT['by_size']['85']['net_h2'], sign=True)} / {f(dT['by_size']['250']['net_h2'], sign=True)} (85 / 250 USD, registered numbers reproduced, max abs difference {rp['arm_a_temporary_vs_registered']:.3g}); "
             f"realized {f(XR['decision']['by_size']['85']['net_h2'], sign=True)} / {f(XR['decision']['by_size']['250']['net_h2'], sign=True)} (1,000 USD {f(xr['1000']['net']['0.02'], sign=True)}, gross "
             f"{f(xr['1000']['gross'], sign=True)}). The verifier's estimates (1,000 USD gross -0.75, net -1.13; 85 USD about -1.24) match a pure rescale of the registered path after the mark; the engine path is not a pure rescale (end value "
             f"{ratio('85'):.4f} of the temporary run's at 85 USD against {1 - xr['85']['mark_pct_of_account'] / 100:.4f} for a rescale; {ratio('1000'):.4f} against {1 - xr['1000']['mark_pct_of_account'] / 100:.4f} at 1,000 USD; "
             "likely because the loss raises the BTC share until V7ns's next rebalance and BTC rose after 2023-03-11, an inference not decomposed), so the exact figures are a little less negative; "
             "the cash share that day and the marked day's return match the verifier's (0.497 and -5.06% at 1,000 USD). Every reading fails the +0.5 bar except the temporary one. The batch adopts the "
             "realized reading (the mark is a term of net Delta CAGR; the merged hypothesis asks for a yield net of a depeg stress; arm (b) uses the same phrase as a realized loss in its decision "
             "cell) and records it as a 2.14 departure from D-D4-8; the coordinator / architect may confirm it or keep the registered reading, in which case the pass is labelled \"conditional on the "
             "2023-03-11 mark being temporary\" and the venue-table row (drafted in the owner notes) carries that label and the fee and transfer sensitivity. Why the two arms read the phrase "
             "differently is explained in the D4.3 section. Register: D4.3-a-fix1 `failed`; one `failed` line appended to the original D4.3-a key."),
            ('2', 'minor', "The D4.1 tracking-gap table was labelled IS 2018-01-01..2025-12-08 but held the S3 episodes too (closes to 2026-12-10).",
             f"**Fixed (D-D4-R4).** Re-cut from the same NAV arrays (D4.1-track-fix1, no engine run): IS (c 0) {TRx['IS']['episodes']} episodes, mean {f(TRx['IS']['mean'], 2, True)}, median "
             f"{f(TRx['IS']['median'], 2, True)}, 5th / 95th pct {f(TRx['IS']['p05'], 2, True)} / {f(TRx['IS']['p95'], 2, True)} (the verifier's own 21, +1.18, -0.07, -3.84, +6.79); S3 printed separately "
             f"({TRx['S3']['episodes']} closed episodes); the registered table is kept, relabelled 2018-01-01..2026-12-10 (IS + S3), and reproduced (max abs difference {rp['tracking_registered_vs_recut']:.3g}). Descriptive; no verdict changes."),
            ('3', 'minor', "Two D4.5 labels said the opposite of the numbers: 'reversed under a 2018-19 stress: True' and 'S3 of the same sign: True' compared the stress and S3 improvements with 0, not "
             "with the observed (negative) S1 and S2 effects.",
             "**Fixed (D-D4-R5), wording only.** The verdict lines now print the stress and S3 improvements and say that the stress improvements are mostly of the same sign as the negative S1 and S2 "
             "effects (not a reversal) and that the S3 improvements are positive (opposite in sign), and that both kill rules apply only to a variant that passed S1 and S2, so they are moot. "
             "The registered D4.json keeps its field names (stress_reversed = any stress improvement < 0; s3_same_sign = both S3 improvements > 0). Verdict unchanged (FAILED for both variants)."),
            ('4', 'minor', "D4.4 labelled Hyperliquid's S3 part 'contradicted in S3' although its S3 gap has the same sign as the decision window's (2.3 keeps the label for an opposite-sign S3 effect more than 1 SE from zero).",
             f"**Fixed (D-D4-R5), wording only.** Relabelled \"{X['labels']['D44_HL_S3']}\" (HL3 mean difference {f(D44['series']['HL|HL3']['mean_diff'], sign=True)} against {f(D44['series']['HL|WHL']['mean_diff'], sign=True)} on WHL). "
             "The register note never carried the label. Verdict unchanged (FAILED: Hyperliquid's own funding is used where it exists)."),
            ('5', 'minor', "The D4.3-a venue-table row lacked the scale of the caveat that the arm earns OKX lending while the core keeps CEX.IO's 0% fee and pays no transfer.",
             f"**Fixed (D-D4-R2).** A sensitivity table (D4.3-a-sens-fix1, {X['n_runs_by_trial'].get('D4.3-a-sens-fix1')} engine runs; decides nothing): core at a 0.10% spot fee, net at hazard 2% "
             f"{f(sn(85, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} / {f(sn(250, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} / {f(sn(1000, 'cex10', 0.0, 0.0, 'temporary'), sign=True)} (85 / 250 / 1,000 USD, temporary mark; the "
             f"verifier's 1,000 USD -1.63 reproduced); a one-time 3.6 USD + 0.10% move alone {f(sn(85, 'cex0', 3.6, 0.001, 'temporary'), sign=True)} / {f(sn(250, 'cex0', 3.6, 0.001, 'temporary'), sign=True)} / "
             f"{f(sn(1000, 'cex0', 3.6, 0.001, 'temporary'), sign=True)}; both readings and all four transfer cells printed. The draft venue-table row carries these numbers next to the +1.10."),
            ('6', 'minor', "Conventions disclosed but affecting readability: D4.2-HAR registered `ran` although the literal share rule fails for both put types; D4.5's worst-10% MaxDD is the account "
             "drawdown (with drag and costs) while goal_feasibility's is a TWR drawdown; D4.4's short gain is arithmetic while D4.1 and D4.2 use CAGR gains.",
             "**Fixed (D-D4-R6), one sentence each, no rerun.** D4.2-HAR: under the literal rule both types fail (status would be `failed`, not `ran`); under B6.2's convention OTM meets S1 but its S2 "
             "share is negative and its S3 estimate 0; nothing is listed under any reading. D4.5: the TWR improvement fails too (S1 negative, S2 below 2), and the cliff condition fails in both windows. "
             "D4.4: Hyperliquid fails the mean-difference condition on its own (+8.17 > 2), so no gain convention changes it. The register status of D4.2-HAR stays `ran` (B6's D-B6-15 precedent)."),
        ]
        for r_ in rows: w('| ' + ' | '.join(r_) + ' |')
        w('')
        w(f"Fix round 1 checks (differences only): mark engine with no mark vs b_D4's engine, max relative difference of the daily value {max(v for k, v in X['identity_checks'].items() if k.startswith('mark_engine_off')):.3g} "
          f"(85 and 1,000 USD at cex0, 85 USD at cex10); days before 2023-03-11 identical in the realized runs ({max(rp[f'{c}_pre_mark_max_rel_diff'] for c in ('85', '250', '1000')):.3g}); arm (b) and the "
          "registered arm (a) cells reproduced as above.\n")
    w('## Trial records (2.9)\n')
    w("out/trials.jsonl lines of this batch: 7 trials in family `deterministic` (D4.1, D4.2-HAR, D4.2-DVOL, D4.3-a, D4.3-b, D4.4, D4.5), each registered before the run and updated to `ran` and, "
      "where a decision rule exists and is decidable, to `passed` or `failed` (sr empty: no t; n = engine runs of the arm); one infrastructure key; one `vault_open` (vault_2025). "
      "Before them, the 7 arm keys and the infrastructure key of aborted attempt 1 (D-D4-15), each `registered` then `archived` with the abort note."
      + (f" Fix round 1 (D-D4-R7) added 4 variant trials in family `deterministic` (D4.3-a-fix1 {X['n_runs_by_trial'].get('D4.3-a-fix1')} engine runs, D4.3-a-sens-fix1 "
         f"{X['n_runs_by_trial'].get('D4.3-a-sens-fix1')}, D4.3-b-fix1 {X['n_runs_by_trial'].get('D4.3-b-fix1')}, D4.1-track-fix1 none) and one infrastructure key "
         f"({X['n_runs_by_trial'].get('infra')} V7ns benchmark runs plus 6 identity-check runs), each registered before any run; the original D4.3-a key got one more status line, `failed`, "
         "pointing to D4.3-a-fix1 (append-only; a key is counted once). No second `vault_open` (one per batch that reads S3, 2.9)." if X else '') + "\n")
    w('| t | kind | family | name | status | n | key (first 16) | note |\n|---|---|---|---|---|---|---|---|')
    for r in trial_rows():
        w(f"| {r.get('t')} | {r.get('kind')} | {r.get('family')} | {r.get('name', '')[:90]} | {r.get('status')} | {r.get('n', '')} | {str(r.get('key', ''))[:16]} | {str(r.get('note', '') or '')[:160]} |")
    w('')
    w('## Files\n')
    w('- out/D4/D4.json (every number above), out/D4/RESULTS_D4.md (this file), out/D4/d4_daily_85usd.csv (daily account values of the main 85 USD runs), out/D4/run_log.txt.')
    w('- research_V0.11/b_D4.py (the run: engine hooks, inputs, arms, checks), research_V0.11/b_D4_report.py (this file\'s renderer). Inputs read: cache/b6_hl_funding.csv, cache/b6_okx_lending.csv, '
      'the r2data scratch cache (Kraken funding, Deribit DVOL), frozen/rf_daily.csv, the lib caches.')
    if X:
        w('- Fix round 1: research_V0.11/b_D4_fix1.py (the fix run: the mark engine, the reruns, the D4.1 re-cut, the register updates), out/D4/D4_fix1.json (its numbers), out/D4/run_log_fix1.txt; '
          'b_D4_report.py edited to render the fix-round text. b_D4.py, lib*.py and b6_short.py unchanged.')
    open(mp, 'w').write('\n'.join(L) + '\n')
    return mp

if __name__ == '__main__':
    a = sys.argv[1:]; print(main(a[0] if a else None, a[1] if len(a) > 1 else None))
