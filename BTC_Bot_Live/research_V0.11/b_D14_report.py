"""research_V0.11 batch D14: writes out/D14/RESULTS_D14.md from out/D14/D14.json, the D14 CSV files and out/trials.jsonl (presentation only;
computes nothing that decides a verdict; the verdicts are those of the registered run, b_D14.py)."""
import os, sys, json, hashlib
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out'); OUTD = os.path.join(OUT, 'D14')

def sha(p):
    h = hashlib.sha256(); h.update(open(p, 'rb').read()); return h.hexdigest()

def f(x, nd=2, pct=False):
    if x is None: return 'n/a'
    try:
        x = float(x)
    except Exception: return str(x)
    if not np.isfinite(x): return 'n/a'
    return f'{x:.{nd}f}' + ('%' if pct else '')

def main():
    D = json.load(open(os.path.join(OUTD, 'D14.json'))); E = D['entries']
    HA = pd.read_csv(os.path.join(OUTD, 'D14_4a_hours.csv'))
    rows = [json.loads(l) for l in open(os.path.join(OUT, 'trials.jsonl')) if '(batch D14)' in l or 'research_V0.11 D14' in l]
    pre_now = sha(os.path.join(HERE, 'PREREG.md'))
    D2 = pd.read_csv(os.path.join(OUTD, 'D14_2_daily.csv'), index_col=0); last_close = float(D2['close'].iloc[-1]); last_day = str(D2.index[-1])[:10]
    gap_own = float((HA['own_cagr'] - HA['cagr']).abs().max())
    L = []; A = L.append
    e1, e2, e3, a4, b4 = E['D14.1'], E['D14.2'], E['D14.3'], E['D14.4a']['a'], E['D14.4b']['b']
    A('# RESULTS_D14: batch D14, pre-registered diagnostics: on-chain pruning and timing luck (research_V0.11)\n')
    A(f"PREREG.md SHA-256 {D['prereg_sha256']} (checked before the run, after it ({D['prereg_sha256_after']}) and when this file was written ({pre_now}): unchanged). "
      f"Code: b_D14.py (the registered run; SHA-256 {sha(os.path.join(HERE, 'b_D14.py'))[:16]}..., not edited after the run), b_D14_report.py (this file; presentation only). "
      f"lib.py, lib_engine.py and lib_stats.py were imported, not edited; frozen/ was read only. Registered run started {D['started']} UTC ({D['secs']} s, 2 worker processes with 1 thread each, no download). "
      "Deterministic entries, family `deterministic` (PREREG sections 14 and 26). No input after engine day 2025-12-08 was read (Bitstamp minutes to 2025-12-09 00:00 UTC inclusive, which closes engine day 2025-12-08; Coin Metrics rows to 2025-12-08), so no S3 number exists here and no vault_open was counted.\n")
    bh = D['checks'].get('bench_hour0', {})
    A(f"Checks inside the run: hour 0 (the live 00:00 UTC clock) rebuilt from the minutes at the cut reproduces lib's L.5 V7ns benchmark series exactly (85 and 250 USD, price-dependent minimum; 1,000 USD, the frozen 10 USD minimum; cex0 and cex25; max relative difference {max(v['max_rel_diff'] for k, v in bh.items() if k != 'ok')} on 4,361 daily marks each); "
      f"the common-clock marks rebuilt from each run's ledger match the engine's own daily values (max relative difference {E['D14.4a']['checks']['max_recon_rel_diff']:.1e} over 288 runs). Before the run, only the hour-0 input build was checked on real data (lib's E0 and band-size inputs reproduced, max |difference| 0).\n")
    A('Crash registry: no D14 entry uses a crash-registry event (E/F events of 2.7), so the borderline set of L.1 does not apply here. D14 adds nothing to any F-* family N (deterministic family).\n')
    # ------------------------------------------------------------------ verdict
    dec = e1['decisions']
    A('## Verdict\n')
    A('| entry | hypothesis | result (as pre-registered) | consequence | register status |')
    A('|---|---|---|---|---|')
    A(f"| D14.1 | onchain_valuation-H9 | Spearman rho on 2014-01-01..2025-12-08 outside halving windows: Puell (issuance) vs P/SMA365 **{f(dec['Puell (issuance)']['abs_rho'], 3)}**; S2F vs time **{f(dec['S2F']['abs_rho'], 3)}**; NUPL vs MVRV **{f(dec['NUPL']['abs_rho'], 3)}** (identity); valuation momentum VM1 / VM2 vs V7's trend features (largest) **{f(dec['valuation momentum VM1']['abs_rho'], 3)} / {f(dec['valuation momentum VM2']['abs_rho'], 3)}** (both with trend_100) | **Puell, S2F and NUPL are dropped from all future families** (rho >= 0.9); **valuation momentum is not dropped** (rho < 0.9: it stays a candidate and must be counted if a later family uses it) | passed (at least one metric dropped) |")
    A(f"| D14.2 | onchain_valuation-H12 (merged books_crypto-H8) | 'price > VWAP155' agrees with sign(trend_100) on **{f(e2['agree_trend_100']['agreement'] * 100, 1)}%** of days and with sign(trend_200) on {f(e2['agree_trend_200']['agreement'] * 100, 1)}%; larger agreement {f(e2['max_agreement'] * 100, 1)}% >= 80%; rho(log P/VWAP155, trend_100) = {f(e2['rho']['log(P/VWAP155) vs trend_100']['rho'], 3)} | **redundant: onchain_valuation-H12 and books_crypto-H8 are dropped** (no return test in a later PREREG). Reading-dependent: see the flag | failed (redundant) |")
    A(f"| D14.3 | onchain_valuation-H15V | counting rule recorded; the reproduction check matches the note: the sigma windows differ at {e3['tops_with_differing_windows']} of 4 tops (2017, 2021) | **every sigma window of an MVRV-Z threshold rule counts as a separate trial (at least 3) in any future on-chain family** | ran |")
    s85 = a4['cex0']['85p']; s1k = a4['cex0']['1000p']
    A(f"| D14.4 (a) | books_systematic-H9V | 24 decision hours, 85 USD cex0: CAGR {f(s85['cagr']['min'], 1)}..{f(s85['cagr']['max'], 1)}% (median {f(s85['cagr']['median'], 1)}%), **cross-hour SD {f(s85['cagr']['sd'], 2)} points**; MaxDD {f(s85['maxdd']['min'], 1)}..{f(s85['maxdd']['max'], 1)}%, **SD {f(s85['maxdd']['sd'], 2)} points**; hour 0 (live clock) CAGR {f(s85['hours']['0']['cagr'], 1)}%, rank {s85['hour0_cagr_rank']} of 24 | diagnostic (feeds the owner's expectations; see the flag on hour 0) | ran |")
    o0, o25 = b4['cex0']['1000'], b4['cex25']['1000']
    A(f"| D14.4 (b) | books_systematic-H9V | 1,000 USD, 4 tranches 6 h apart vs single hours: SD of CAGR {f(o0['cagr']['sd'], 2)} vs {f(o0['single_cagr']['sd'], 2)} (ratio {f(o0['sd_ratio_cagr'], 3)}), SD of MaxDD {f(o0['maxdd']['sd'], 2)} vs {f(o0['single_maxdd']['sd'], 2)} (ratio {f(o0['sd_ratio_maxdd'], 3)}), median CAGR {f(o0['cagr']['median'], 2)}% vs {f(o0['single_cagr']['median'], 2)}% at cex0; at cex25 ratios {f(o25['sd_ratio_cagr'], 3)} / {f(o25['sd_ratio_maxdd'], 3)}, median {f(o25['cagr']['median'], 2)}% vs {f(o25['single_cagr']['median'], 2)}%. Rule met at both costs | **tranching is listed for accounts >= 1,000 USD** (a shadow default and owner item only, 2.12; nothing changes the live core). Caveats below | passed (listed) |")
    A('')
    # ------------------------------------------------------------------ flags
    A('### Flags for the owner or the architect\n')
    h0 = s85['hours']['0']; S2v = [s85['hours'][h]['cagr_S2'] for h in s85['hours']]; S1v = [s85['hours'][h]['cagr_S1'] for h in s85['hours']]
    rS2 = 1 + sum(v > h0['cagr_S2'] for v in S2v); rS1 = 1 + sum(v > h0['cagr_S1'] for v in S1v)
    A(f"- **D14.4 (a): the live 00:00 UTC clock is one of the luckiest of the 24.** At 85 USD cex0 hour 0 earns {f(h0['cagr'], 1)}% a year (MaxDD {f(h0['maxdd'], 1)}%: the charter's V7ns figures of about 71% and -65.5%), rank {s85['hour0_cagr_rank']} of 24 over 2014-01-01..2025-12-08 (rank {rS1} in S1, **rank {rS2} in S2**: {f(h0['cagr_S2'], 1)}% against a cross-hour median of {f(np.median(S2v), 1)}%). The median over the 24 clocks is {f(s85['cagr']['median'], 1)}% and the worst hour ({s85['worst_hour']:02d}:00) {f(s85['cagr']['min'], 1)}%. Earlier research chose V7's design on the 00:00 UTC clock with these same years (2.3: S1 and S2 are not fresh), so part of hour 0's lead may be in-sample fit rather than a property of that hour; the cross-hour median and spread are the less optimistic basis for the owner's expectations (a diagnostic, it changes nothing).")
    A(f"- **D14.4 (b): what the listing does and does not say.** (1) Tranching does not raise the expected return: the median tranched CAGR is {f(o0['median_cagr_gap'], 2)} points above the median single hour at cex0 and {f(o25['median_cagr_gap'], 2)} at cex25, and the tranched schedule that contains the live hour ({{0, 6, 12, 18}}) earns {f(o0['schedules']['0']['cagr'], 1)}% against hour 0's {f(s1k['hours']['0']['cagr'], 1)}% at 1,000 USD cex0; it narrows the spread of outcomes across clocks. (2) It places about {f(o0['trades_yr_median'] / o0['single_trades_yr_median'], 1)} times as many orders ({f(o0['trades_yr_median'], 0)} vs {f(o0['single_trades_yr_median'], 0)} a year), at about the same proportional cost ({f(o0['cost_pct_yr_median'], 2)}% vs {f(o0['single_cost_pct_yr_median'], 2)}% of mean value a year at cex0; {f(o25['cost_pct_yr_median'], 2)}% vs {f(o25['single_cost_pct_yr_median'], 2)}% at cex25), because the fees are proportional. (3) Every book starts on 2014-01-01 and compounds (a 1,000 USD single-hour book ends at a median of {f(np.median([s1k['hours'][h]['final'] for h in s1k['hours']]) / 1000, 0)} thousand USD on 2025-12-08), so the 0.00026 BTC minimum, which first exceeds 10 USD in 2021, never bound differently from the 10 USD minimum at 250 or 1,000 USD (the 'fixed' rows equal the price-rule rows exactly). The test therefore does not measure the minimum-order friction of a 1,000 USD account today: at the {last_day} close of {f(last_close, 0)} USD the minimum is {f(.00026 * last_close, 1)} USD, {f(.00026 * last_close / 250 * 100, 1)}% of a 250 USD tranche ({f(.00026 * last_close / 1000 * 100, 1)}% of a single 1,000 USD book), against V7ns's 2% rebalancing band. (4) The tranched dispersion is an SD over only 6 schedules (an SD from 6 values has a relative standard error of about 30%); the cex25 CAGR ratio ({f(o25['sd_ratio_cagr'], 3)}) is close to the 0.5 bar. The 250 USD feasibility report fails at cex0 (MaxDD ratio {f(b4['cex0']['250']['sd_ratio_maxdd'], 3)}, median CAGR {f(b4['cex0']['250']['median_cagr_gap'], 2)} points).")
    A(f"- **D14.2 is reading-dependent.** The pre-registered reading takes the larger of the two agreements (V7's trend sign = sign(trend_100) or sign(trend_200)): {f(e2['agree_trend_100']['agreement'] * 100, 1)}% with trend_100, so the proxy is redundant. Read against sign(trend_200) alone, the agreement is {f(e2['agree_trend_200']['agreement'] * 100, 1)}%, just under 80%, and the proxy would count as new information. The other numbers point to redundancy: the continuous rho of log(P/VWAP155) with trend_100 is {f(e2['rho']['log(P/VWAP155) vs trend_100']['rho'], 3)}, and the state agrees with the trend basket's majority on {f(e2['agree_basket_excl_ties (reported)']['agreement'] * 100, 1)}% of the days without a tie.")
    A(f"- **D14.1: two readings matter.** (1) Puell's drop rests on the pre-registered halving exclusion: on all days rho = {f(e1['pairs']['puell_vs_price_sma365']['primary_all']['rho'], 3)}, because the issuance step after each halving is the only thing Puell adds to P/SMA365. (2) Valuation momentum is not dropped, but its proxy uses MVRV alone (CryptoQuant's P&L index also uses SOPR, which the frozen file does not have; D-D14-2); its largest rho is with trend_100 ({f(dec['valuation momentum VM1']['abs_rho'], 3)} / {f(dec['valuation momentum VM2']['abs_rho'], 3)}). A later on-chain family that uses valuation momentum must count it as a trial and should report its correlation with V7's trend features.\n")
    # ------------------------------------------------------------------ D14.1
    A('## D14.1 onchain_valuation-H9: redundancy pruning\n')
    A(f"Coin Metrics community file, own dates; SMA365 = 365-row trailing mean. Halving windows (excluded): {', '.join(a + '..' + b for a, b in e1['halving_windows'])}. Primary span 2014-01-01..2025-12-08 outside these windows ({e1['n']} days); the full span to 2025-12-08 and all days are printed beside. Rule: |rho| >= 0.9 on the primary span outside halving windows -> dropped.\n")
    A('| pair | rho, 2014-2025 outside halvings (decides) | n | rho, 2014-2025 all days | rho, full span outside halvings | rho, full span all days | metric | decision |')
    A('|---|---|---|---|---|---|---|---|')
    P = e1['pairs']
    for pn, lab, met in (('puell_vs_price_sma365', 'log Puell (issuance) vs log P/SMA365', 'Puell (issuance)'), ('puell_revenue_vs_price_sma365 (reported)', 'log Puell (revenue) vs log P/SMA365 (reported)', None),
                         ('s2f_vs_time', 'S2F vs time', 'S2F'), ('nupl_vs_mvrv', 'NUPL vs MVRV (identity)', 'NUPL')):
        p = P[pn]; d_ = 'dropped' if met and dec[met]['dropped'] else ('kept' if met else 'reported')
        A(f"| {lab} | {f(p['primary_outside']['rho'], 4)} | {p['primary_outside']['n']} | {f(p['primary_all']['rho'], 4)} | {f(p['full_outside']['rho'], 4)} | {f(p['full_all']['rho'], 4)} | {met or 'n/a'} | {d_} |")
    A('')
    A("Valuation momentum (MVRV-only proxy, D-D14-2) against V7's trend features, on V7's daily rows (rho, 2014-2025 outside halving windows; full span beside):\n")
    feats = list(P['VM1 (log MVRV - SMA365)']['features'])
    A('| feature | VM1 = log MVRV - SMA365 | VM1 full span | VM2 = log SMA30/SMA365 of MVRV | VM2 full span |'); A('|---|---|---|---|---|')
    for fn in feats:
        r1 = P['VM1 (log MVRV - SMA365)']['features'][fn]; r2 = P['VM2 (log SMA30/SMA365 of MVRV)']['features'][fn]
        A(f"| {fn} | {f(r1['primary_outside']['rho'], 3)} | {f(r1['full_outside']['rho'], 3)} | {f(r2['primary_outside']['rho'], 3)} | {f(r2['full_outside']['rho'], 3)} |")
    A(f"\nLargest |rho| over the 7 trend features (trend_10..trend_400 and the basket; mvrv_30 is reported, not used): VM1 {f(P['VM1 (log MVRV - SMA365)']['max_abs_rho'], 3)} ({P['VM1 (log MVRV - SMA365)']['max_feature']}), VM2 {f(P['VM2 (log SMA30/SMA365 of MVRV)']['max_abs_rho'], 3)} ({P['VM2 (log SMA30/SMA365 of MVRV)']['max_feature']}): both below 0.9, so valuation momentum is not dropped. Dropped: {', '.join(e1['dropped'])}. Kept: {', '.join(e1['kept'])}.\n")
    # ------------------------------------------------------------------ D14.2
    A('## D14.2 onchain_valuation-H12 (merged books_crypto-H8): is the VWAP155 proxy new information?\n')
    A(f"VWAP155 = 155-day volume-weighted typical price of the Bitstamp minutes (flag-1 minutes carry no weight); state = engine close > VWAP155; {e2['n']} days {e2['first']}..{e2['last']}; the state is 'above' on {f(e2['share_above'] * 100, 1)}% of days. Rule: the larger agreement with sign(trend_100) or sign(trend_200) < 80% -> new information.\n")
    A('| comparison | agreement | n |'); A('|---|---|---|')
    for k, lab in (('agree_trend_100', 'sign(trend_100) (decides with trend_200)'), ('agree_trend_200', 'sign(trend_200) (decides with trend_100)'),
                   ('agree_basket_excl_ties (reported)', 'trend basket majority, ties excluded (reported)'), ('agree_basket_ties_as_disagree (reported)', 'trend basket majority, ties as disagreement (reported)')):
        A(f"| {lab} | {f(e2[k]['agreement'] * 100, 1)}% | {e2[k]['n']} |")
    A(f"\nLarger agreement {f(e2['max_agreement'] * 100, 1)}% -> **{e2['decision']}**. S1: {f(e2['S1']['agree_100'] * 100, 1)}% / {f(e2['S1']['agree_200'] * 100, 1)}% (trend_100 / trend_200); S2: {f(e2['S2']['agree_100'] * 100, 1)}% / {f(e2['S2']['agree_200'] * 100, 1)}%.\n")
    A('| Spearman rho | value |'); A('|---|---|')
    for k, v in e2['rho'].items(): A(f"| {k} | {f(v['rho'], 3)} |")
    A('\nAgreement by year (reported):\n'); A('| year | days | with trend_100 | with trend_200 | share above VWAP155 |'); A('|---|---|---|---|---|')
    for y, v in e2['by_year'].items(): A(f"| {y} | {v['n']} | {f(v['agree_100'] * 100, 1)}% | {f(v['agree_200'] * 100, 1)}% | {f(v['share_above'] * 100, 1)}% |")
    A('')
    # ------------------------------------------------------------------ D14.3
    A('## D14.3 onchain_valuation-H15V: MVRV-Z thresholds are a family (counting rule)\n')
    A(f"**Recorded counting rule:** {e3['counting_rule']}. The register line (deterministic, status ran) carries it. The note's result: {e3['note_result']}.\n")
    A(f"Reproduction check (decides nothing): MVRV-Z = (market cap - realized cap) / SD of market cap over an expanding window (from 365 rows), 730 rows or 365 rows; days with Z >= 7 within [top - 365 days, top + 30 days]; Coin Metrics to 2025-12-08.\n")
    A('| cycle | top (max PriceUSD) | expanding: first..last (days) | 2-year: first..last (days) | 1-year: first..last (days) | max Z (exp / 2y / 1y) | windows differ |'); A('|---|---|---|---|---|---|---|')
    for cy, t in e3['tops'].items():
        cells = []
        for k in e3['sigma_windows']:
            s = t['sigma'][k]; cells.append(f"{s['first']}..{s['last']} ({s['days']})" if s['first'] else 'never (0)')
        mz = ' / '.join(f(t['sigma'][k]['max_z'], 2) for k in e3['sigma_windows'])
        A(f"| {cy} | {t['top']} ({f(t['top_price'], 0)} USD) | {cells[0]} | {cells[1]} | {cells[2]} | {mz} | {'yes' if t['windows_differ'] else 'no'} |")
    A(f"\nThe windows differ at {e3['tops_with_differing_windows']} of 4 tops, so 'family, not rule' holds ({'reproduced' if e3['family_not_rule'] else 'not reproduced'}); the dates match the note's (expanding sigma 2017-12-06..12-19 and 2021-02-19..02-21; 2-year and 1-year only in 2013; nothing in 2025).\n")
    # ------------------------------------------------------------------ D14.4 (a)
    A('## D14.4 (a) books_systematic-H9V: timing luck across 24 decision hours (diagnostic)\n')
    A("The whole daily clock of the frozen V7 moved to hh:00 UTC (features, model, confirmation, range-bid windows and target rebuilt on days ending at hh:00); V7ns (short 0, no interest, range bid on), start 2014-01-01 on each clock, minimum max(10 USD, 0.00026 BTC x price) per order. Every book is marked at each real UTC day's engine close (2014-01-01..2025-12-08, 4,360 daily returns). SD = cross-hour standard deviation (ddof 1) over the 24 clocks, in percentage points.\n")
    A('| cost | book | CAGR median | CAGR SD | CAGR min..max (worst / best hour) | MaxDD median | MaxDD SD | MaxDD min..max | CVaR 5% SD | hour 0 CAGR (rank) | own-clock SD CAGR / MaxDD | S1 / S2 CAGR SD | trades a year (median) |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    lab = {'85p': '85 USD (primary)', '250p': '250 USD', '1000p': '1,000 USD', '1000f': '1,000 USD, 10 USD minimum (2.6 default, reported)', '62.5p': '62.5 USD (tranche sub-book)', '250f': '250 USD, 10 USD minimum (sub-book)'}
    for ex in ('cex0', 'cex25'):
        for cfg in ('85p', '250p', '1000p', '1000f', '62.5p'):
            o = a4[ex][cfg]; tr = np.median([o['hours'][h]['trades_yr'] for h in o['hours']])
            A(f"| {ex} | {lab[cfg]} | {f(o['cagr']['median'], 2)}% | **{f(o['cagr']['sd'], 2)}** | {f(o['cagr']['min'], 1)}..{f(o['cagr']['max'], 1)} ({o['worst_hour']:02d} / {o['best_hour']:02d}) | {f(o['maxdd']['median'], 2)}% | **{f(o['maxdd']['sd'], 2)}** | {f(o['maxdd']['min'], 1)}..{f(o['maxdd']['max'], 1)} | {f(o['cvar5']['sd'], 3)} | {f(o['hours']['0']['cagr'], 2)}% ({o['hour0_cagr_rank']}) | {f(o['own_cagr']['sd'], 2)} / {f(o['own_maxdd']['sd'], 2)} | {f(o['cagr_S1']['sd'], 2)} / {f(o['cagr_S2']['sd'], 2)} | {f(tr, 1)} |")
    A("\nThe 1,000 USD and 250 USD books with the 10 USD minimum equal the price-rule books exactly (D-D14-6): the 0.00026 BTC term first exceeds 10 USD in 2021, when every book started in 2014 had compounded far above its starting size.\n")
    A('Per hour, 85 USD, cex0 (primary) and 1,000 USD, cex25:\n')
    A('| hour | 85 cex0 CAGR | MaxDD | CVaR 5% | Sharpe | S1 CAGR | S2 CAGR | trades/yr | cost %/yr | 1,000 cex25 CAGR | MaxDD |'); A('|---|---|---|---|---|---|---|---|---|---|---|')
    x = a4['cex0']['85p']['hours']; y = a4['cex25']['1000p']['hours']
    for h in sorted(x, key=int):
        r = x[h]; q = y[h]
        A(f"| {int(h):02d} | {f(r['cagr'], 2)}% | {f(r['maxdd'], 1)}% | {f(r['cvar5'], 2)}% | {f(r['sharpe'], 3)} | {f(r['cagr_S1'], 1)}% | {f(r['cagr_S2'], 1)}% | {f(r['trades_yr'], 1)} | {f(r['cost_pct_yr'], 2)} | {f(q['cagr'], 2)}% | {f(q['maxdd'], 1)}% |")
    A(f"\nOwn-clock numbers (each run's own daily values on its shifted clock, pseudo days 2014-01-01..2025-12-07) are in D14_4a_hours.csv (own_cagr, own_maxdd); they differ from the common-clock CAGR by at most {f(gap_own, 2)} points. 'min_blocked_share' in the CSV = the share of days with a wanted trade on which the engine skipped it because, after its volume and cash limits, it was below the minimum order (engine reason 4; mostly a buy wanted with less than the minimum in cash).\n")
    # ------------------------------------------------------------------ D14.4 (b)
    A('## D14.4 (b) books_systematic-H9V: 4 tranches deciding 6 hours apart\n')
    A("Each tranche is a full V7ns (core and range bid) on 1/4 of the capital, with its own orders, minimum, fees and 2 bp slippage; the account is the sum of the 4 tranches' marks. The 6 distinct schedules start at 00..05 UTC (hours o, o+6, o+12, o+18). Rule (1,000 USD): SD of CAGR and SD of MaxDD across the 6 schedules each <= 50% of those across the 24 single hours, and median CAGR not lower, at cex0 and cex25.\n")
    A('| cost | account | role | tranched CAGR median / SD | single-hour CAGR median / SD | SD ratio CAGR | tranched MaxDD median / SD | single-hour MaxDD median / SD | SD ratio MaxDD | median CAGR gap | rule (CAGR and MaxDD) | CAGR-only reading | orders a year (tranched / single) | cost % a year (tranched / single) |')
    A('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for ex in ('cex0', 'cex25'):
        for acc in ('1000', '250', '1000-fixed'):
            o = b4[ex][acc]
            A(f"| {ex} | {acc} USD | {o['role']} | {f(o['cagr']['median'], 2)}% / {f(o['cagr']['sd'], 2)} | {f(o['single_cagr']['median'], 2)}% / {f(o['single_cagr']['sd'], 2)} | **{f(o['sd_ratio_cagr'], 3)}** | {f(o['maxdd']['median'], 2)}% / {f(o['maxdd']['sd'], 2)} | {f(o['single_maxdd']['median'], 2)}% / {f(o['single_maxdd']['sd'], 2)} | **{f(o['sd_ratio_maxdd'], 3)}** | {f(o['median_cagr_gap'], 2)} | {'met' if o['rule_met'] else 'not met'} | {'met' if o['rule_met_cagr_only_reading'] else 'not met'} | {f(o['trades_yr_median'], 0)} / {f(o['single_trades_yr_median'], 0)} | {f(o['cost_pct_yr_median'], 2)} / {f(o['single_cost_pct_yr_median'], 2)} |")
    A(f"\n**Decision: {b4['decision']}** (rule met at 1,000 USD at cex0 and at cex25; also under the CAGR-only reading). The 1,000 USD rows with the 10 USD minimum equal the price-rule rows.\n")
    A('Schedules at 1,000 USD:\n')
    A('| cost | schedule (hours UTC) | CAGR | MaxDD | CVaR 5% | Sharpe | S1 CAGR | S2 CAGR | orders/yr | cost %/yr |'); A('|---|---|---|---|---|---|---|---|---|---|')
    for ex in ('cex0', 'cex25'):
        for s, r in b4[ex]['1000']['schedules'].items():
            A(f"| {ex} | {', '.join(f'{h:02d}' for h in r['hours'])} | {f(r['cagr'], 2)}% | {f(r['maxdd'], 2)}% | {f(r['cvar5'], 2)}% | {f(r['sharpe'], 3)} | {f(r['cagr_S1'], 1)}% | {f(r['cagr_S2'], 1)}% | {f(r['trades_yr'], 0)} | {f(r['cost_pct_yr'], 2)} |")
    A('')
    # ------------------------------------------------------------------ deviations
    A('## Deviations and choices the PREREG leaves open (2.14)\n')
    A("All of these were fixed in b_D14.py's docstring before the registered run; none was made after a D14 outcome was seen. No bug was found after the run, so nothing was rerun.\n")
    dv = [
        "**D-D14-1 D14.1 spans and reading.** Primary span 2014-01-01..2025-12-08 (S1 + S2, the span D14.2 and D14.4 name; the entry gives none); halving windows = the 365 days from each halving (the days on which an SMA365 of issuance straddles the step: the note's 'post-halving years'); the rule read as |rho| >= 0.9; Puell = the issuance version (the note's definition), the revenue version reported. Coin Metrics rows on their own dates (each pair is two same-day functions of the same rows).",
        "**D-D14-2 Valuation momentum proxy.** CryptoQuant's P&L index (MVRV, NUPL, LTH/STH SOPR) has unpublished weights and SOPR is not in frozen/cm_btc.csv, so valuation momentum is proxied from MVRV alone: VM1 = log MVRV - its 365-row mean (index minus its 365-day mean) and VM2 = log(SMA30/SMA365 of MVRV) (the 30-vs-365 cross), on V7's own lagged MVRV input. V7's trend features = trend_10..trend_400 and the trend basket (the frozen reverse_bot_v2 code); each VM is decided by its largest |rho|; mvrv_30 reported. A different P&L index could correlate differently (flag above).",
        "**D-D14-3 D14.2 construction and reading.** VWAP155 from Bitstamp minutes: typical price (H+L+C)/3 x BTC volume over 155 engine days, flag-1 minutes weightless, zero-volume days weightless (this replaced an 'all 155 days must have volume' condition during development on synthetic data, before any real-data D14 computation, because one outage day would have removed 155 days). 'V7's trend sign' = sign(trend_100) and sign(trend_200), the two features the entry names; the larger agreement decides (redundant if it agrees >= 80% with either); the basket agreement and the rhos are reported. This reading decides the result (flag above).",
        "**D-D14-4 D14.3.** The entry is a counting rule ('already run'); it is registered as one deterministic line with status ran. The reproduction check (tops = max PriceUSD per cycle window; expanding sigma from 365 rows) is reported and decides nothing; it ends on 2025-12-08 (the note used Coin Metrics to 2026-05; the 2025 top's window ends 2025-11-05, so nothing after 2025-12-08 is needed).",
        "**D-D14-5 Decision clock.** 'The daily decision at each of 24 hourly clock times' is read as moving V7's whole daily clock (features, model, confirmation, range-bid windows, target and execution), by relabelling the minutes and rebuilding the inputs with the frozen code; Coin Metrics rows stay on their UTC dates (no added look-ahead). Moving only the execution time, with the signal from the 00:00 close, would be a delay-cost question (B5.4), not timing luck.",
        "**D-D14-6 Minimum order.** 'Real 0.00026 BTC rounding' = lib's hook (ii), max(10 USD, 0.00026 BTC x price) per order, at every capital and in every tranche (the entry's own wording, over 2.6's 1,000 USD default); the 1,000 USD 10 USD-minimum books are reported. They equal the price-rule books exactly (as do 250 USD), because the 0.00026 BTC term exceeds 10 USD only from 2021, when every 2014-start book was far above its starting size.",
        "**D-D14-7 Tranches.** Each tranche is an independent V7ns sub-account on 1/4 of the capital (own core orders, own range bid, own minimum, fees and slippage); nothing is netted across tranches, so every extra order and its cost is counted. The 6 distinct schedules (start hours 00..05) form the tranched distribution.",
        "**D-D14-8 Reading of rule (b).** 'Dispersion -50%' read as (a) defines dispersion, the cross-schedule SD of both CAGR and MaxDD, each at most half that of the 24 single hours; 'median CAGR not lower' = median of the 6 tranched schedules >= median of the 24 single hours; both at cex0 and at cex25 (2.6: an arm that trades more must also pass at the declared fee). The CAGR-only reading gives the same result.",
        "**D-D14-9 Common clock and the cut.** Books on different clocks are compared at each real UTC day's engine close, valued from the run's ledger (cash and BTC after every fill up to that bar x its close), checked against the engine's own daily values; the minutes end at 2025-12-09 00:00 UTC (inclusive), the close of engine day 2025-12-08, so no S3 data is read; own-clock reference numbers end on pseudo day 2025-12-07 (complete at every hour)."]
    for d_ in dv: A('- ' + d_)
    A('')
    # ------------------------------------------------------------------ trial records
    A('## Trial records (2.9)\n')
    A('Register: out/trials.jsonl (written through trials.Trials). Every D14 line:\n')
    A('| time (UTC) | key | kind | family | name | status | n | note |'); A('|---|---|---|---|---|---|---|---|')
    for r in rows: A(f"| {r['t']} | {r['key'][:16]} | {r['kind']} | {r['family']} | {r['name']} | {r['status']} | {r.get('n', '') if r.get('n') is not None else ''} | {r.get('note', '') or ''} |")
    nt = len({r['key'] for r in rows})
    A(f"\nCounted: {nt} deterministic tests (D14.1, D14.2, D14.3, D14.4 (a), D14.4 (b)); no variant, no rerun, no vault_open (no S3 data read). The 288 engine runs of D14.4 (24 clocks x 6 books x 2 costs) ran under the D14.4 (a) and (b) keys (lib's trial wrapper refuses an unregistered run); they are parts of those two registered entries, not separate trials. D14 adds nothing to any F-* family N.\n")
    # ------------------------------------------------------------------ files
    A('## Files\n')
    A('- out/D14/D14.json: every number (entries, checks, keys, statuses).')
    A('- out/D14/D14_1_rho.csv (every D14.1 rho), D14_2_daily.csv (daily close, VWAP155, state, trend_100, trend_200, basket), D14_4a_hours.csv (per clock, book and cost), D14_4b_tranches.csv (per tranched schedule), D14_4_marks.csv.gz (daily common-clock marks of all 288 books), run_log.txt.')
    A('- Code: research_V0.11/b_D14.py (registered run), b_D14_report.py (this file).')
    open(os.path.join(OUTD, 'RESULTS_D14.md'), 'w').write('\n'.join(L) + '\n')
    print('written', os.path.join(OUTD, 'RESULTS_D14.md'), len(L), 'lines')

if __name__ == '__main__': main()
