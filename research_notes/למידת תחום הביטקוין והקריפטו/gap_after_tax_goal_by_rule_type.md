# Gap study: after tax, by general rule type, does V7ns still beat hold in the central scenario?

Written 2026-12-16 (UTC). This gap study adds lot accounting to `goal_feasibility.md`'s bootstrap. It builds on `deposits_custody_tax.md` (Q4, S6-S7, H4-H5, R8-R10), `out_of_box.md` §6 (H6) and `gap_verify_added_direction_notes.md` (Q1 and Q6, which supersede the earlier HIFO and timing figures). It repeats none of them.

**Jurisdiction.** The owner's jurisdiction is unknown, and this note does not guess it. Every rate below is a round illustrative number for a general rule *type*. None is any country's rule. Following charter §9, no jurisdiction is named, including in the survey counts. The tables are for the owner and an accountant to read privately, to find the row that applies. Nothing here is tax, legal or investment advice.

**Method and access (read first).**
- **Sources.**
  - WebSearch was not used (budget exhausted).
  - Papers were found through the OpenAlex API. Abstracts were read from OpenAlex metadata.
  - Full texts were read from MDPI (two reviews) and arXiv (one handbook).
  - The Semantic Scholar search API answered "429 Too Many Requests" to every search. A single DOI lookup worked but returned no abstract.
  - www.oecd.org is blocked by the proxy, so the OECD 2020 survey was read only as an abstract.
  - Downloads are in `/tmp/claude-0/s/396923183262/scratchpad/synth/after_tax_goal_by_rule_type/dl/` and were parsed with `python3 -I` (and `pdftotext`).
- **Code:** `/tmp/claude-0/s/396923183262/scratchpad/synth/after_tax_goal_by_rule_type/code/`
  - `prep.py`: frozen-engine ledger and trade-day flags;
  - `taxkern.py`: numba lot kernel;
  - `mc_tax.py`, `run_all.py`: the pre-registered runs;
  - `calib.py`: calibration;
  - `show*.py`: printing;
  - post-PREREG extras: `disposals.py`, `gross.py`, `nooffset.py`, `sens_L.py`.
- **Outputs:** `.../out/` (`run_all.json`, `breakeven.json`, `variants_summary.json`, `calib.json`, `disposals_single.json`, `gross.json`, `nooffset.json`, `sens_L.json`).
- **Engine.** `BTC_Bot_Live/frozen/reverse_bot_v7.py` was imported through the verify note's loader (`eng.py`) and never edited. The bot's `app/` was only read (`allocator.py`, to list the sleeves).
- **PREREG.**
  - The specs were written to `.../after_tax_goal_by_rule_type/PREREG_after_tax.md` at 12:44:40 UTC, before any code ran (sha256 `5da9ce9e…7c188f`, in `out/prereg_sha256.txt`). The first run (`prep.py`) finished at about 12:46.
  - `BTC_Bot_Live/research_V0.11/PREREG.md` does not exist yet. The block must be copied there and committed before any counted re-run (no git commands here).
  - Additions made after the PREREG are labelled "post-PREREG" wherever they appear.
- **Bootstrap.**
  - Same index stream as goal_feasibility mc2: stationary bootstrap, mean block 60 days, 10,000 paths, seed 11; horizons 365 / 1,096 / 1,826 days.
  - Rows:
    - **history** H0: no shift, no haircut;
    - **central** H1: BTC mean-log 15%/yr, 50% timing haircut;
    - **pessimistic** H3: BTC 0%, 100% haircut.
  - Start 85 USD; 0 or 25 USD a month; cliff drag 3.5 pts/yr below 52 USD.
  - Pre-tax, the kernel reproduces goal_feasibility exactly. Central P(V7ns beats hold) is 57.6 / 66.8 / 72.8% (note: 57.6 / 66.8 / 72.8). V7ns median CAGR is 20.0 / 24.1 / 25.3% (note: 20.1 / 24.2 / 25.4). BTC is 12.4 / 13.2 / 14.4%. [E, replication]
- **Lot reconstruction (PREREG).**
  - The synthetic BTC close comes from the resampled returns. The V7ns sleeve value follows its resampled return, and its units change only on certain days:
    - historical trade days (any CORE or BID fill), set to that day's end-of-day BTC share;
    - deposit, block-junction and tax days, set to the previous historical day's share before the day's return, so the units stay consistent with that day's return (an implementation detail of the PREREG rule).
  - The daily residual W_t − W_{t−1} − q_{t−1}(P_t − P_{t−1}) is booked as a realized short-held gain. It comes from intraday BID round trips, execution and the haircut.
  - Tax for each 365-day path year is paid at the start of the next one. Both portfolios are liquidated on paper at each horizon.
- **Calibration (pre-set bar: within 10% on after-tax wealth, within 5 points on the long-held share).** The reconstruction was run in historical order and compared with the exact frozen-engine ledger (85 USD, 342 sells, the verify note's `taxlib` method). After-tax wealth is −1.0% (FIFO 20%), −1.7% (HIFO 20%), −1.3% (FIFO 40%) and −1.9% (HIFO 40%) off the exact value. The long-held share is 0.0% vs 0.0% under FIFO and 9.75% vs 9.3% under HIFO. **Pass.** [E, calibration] — `out/calib.json`
- **Junction artefact.** Block junctions add rebalances: 23 reconstructed sell events a year at L = 60, 30 at L = 20 and 21 at L = 365, against 20 in historical order. Post-PREREG, the central after-tax 3-5-year rows move by at most about 1 point of gap and 2 points of P(beat) between L = 20, 60 and 365 (`out/sens_L.json`). The artefact does not drive the results.
- **Grades** (charter §6):
  - **[E]**: out-of-sample or replicated;
  - **[P]**: partial, in-sample or a single source;
  - **[N]**: tested and failed;
  - **[?]**: no evidence.
  
  Every simulated number here is **[P]**: resampled in-sample history, not a forecast.
- **Trials (family `after_tax_rule_type`, all descriptive):**
  - 250 strategy runs in `run_all.py`, plus the hold runs;
  - 9 calibration runs;
  - 27 block-length runs;
  - 40 single-path runs;
  - 8 exact no-offset runs.
  
  None selects a trading rule for real money.

**Rule types simulated** (labels used in every table):

| Label | Rule type (generic) | V7ns | Hold |
|---|---|---|---|
| T0 | no tax | — | — |
| F20 / F40 | flat annual tax on net realized gains, unlimited loss carry-forward | 20% / 40% | same |
| X20 / X40 | full exemption after 365 days; short-held net gains taxed; long-held losses not deductible | 20% / 40% short | same (hold is exempt once a lot is 365 days old) |
| RR | reduced rate after 365 days | 40% short, 20% long | same |
| B45\|F20 | **reclassification**: the bot's activity taxed as trading or business income; hold stays an investment | 45% on net realized | F20 |
| B45\|X20 | reclassification; hold under the exemption rule | 45% | X20 |
| M45\|F20 | mark-to-market election for the bot (realized plus unrealized P&L each year) | 45% | F20 |
| MS20 | both marked to market | 20% | 20% |
| WL15 | deemed-return or wealth-type levy on value, no gains tax | 1.5% of value a year | same |
| NO20 / NO40 (post-PREREG; exact history only) | no loss offset: each disposal's gain is taxed and losses are wasted | 20% / 40% | same (one disposal) |

---

## Q1. Which general rule types for taxing crypto disposals are documented, and which facts trigger reclassification?

### Takeaway
Five families are documented in reviews and surveys:
1. a tax on realized gains (flat or progressive), sometimes with **no loss offset**;
2. a **zero or reduced rate after a holding period** (thresholds of 6 months to 2 years appear);
3. **reclassification** as trading, business or other income, decided on facts such as frequency, volume, scale, organisation, holding period and intent;
4. an **elective mark-to-market** regime open only to those in the trade or business of trading;
5. **deemed-return or wealth-type** taxes on value, which are rare.

No source gives a numeric frequency threshold for reclassification. The tests are facts-and-circumstances.

### Cited Findings
- **Survey scope.** An OECD report prepared with "over 50 jurisdictions" is "the first comprehensive analysis of the approaches and policy gaps across the main tax types (income, consumption and property taxes)". [P; abstract only, full text blocked] — [OECD 2020, Taxing Virtual Currencies](https://doi.org/10.1787/e29bb804-en)
- **Design axes, from a bibliometric review of WoS and Scopus papers** (182 papers, per `deposits_custody_tax.md`).
  - Some systems use "a simpler, uniform tax rate". Others implement "systems that adjust the tax based on profit, transaction volume, frequency, or holding period".
  - In one regime, traders can elect mark-to-market treatment "to convert unrealised losses into ordinary deductions".
  
  [P, review; full text read] — [IJFS 2025, Cryptocurrency Taxation: A Bibliometric Analysis](https://www.mdpi.com/2227-7072/13/1/37)
- **Counts by rule type** in that review's Table 3 (crypto taxation of natural persons, 27 EU member states, 2024). My reading of the rows (countries deliberately not named):
  - 13 flat-rate taxes on gains or income;
  - 4 with a zero or reduced rate after a holding period (thresholds of 6 months, 1 year and 2 years), plus 1 with 0% "for long-term investors";
  - 1 "based on profit and frequency";
  - 1 "presumed return on total value";
  - 2 general exemptions;
  - the remaining 5 progressive income-tax schedules. One of these is the jurisdiction the next review describes as "tax-free after one year", so the table under-counts holding-period rules.
  
  The table's own sources are industry aggregators (Protos, Binance, Koinly), not tax authorities. [P, secondary] — same source
- **A systematic review of 2020-2025 empirical work** reports these features across the jurisdictions it covers:
  - gains "tax-free after one year" in one;
  - profits taxed "as business income" in another;
  - "high flat taxes and bans loss offsets" in a third.
  
  [P, PRISMA review; full text read] — [JRFM 2025, Systematic Review of Cryptocurrency Taxation and Fiscal Policy](https://doi.org/10.3390/jrfm18120720)
- **Reclassification facts.** Disposal gains are "classified as business income or capital gains" according to "the nature and scale of activity". Commercial scale, or a taxpayer who "frequently engage[s] in trading … instead of holding and accumulating", leads to "business income/commercial profits, after deducting allowable expenses". The handbook states this for mining rewards; it is the same general test. It also notes that lot-method choice changes tax liabilities and that wash-sale rules may apply only to securities in some places. [P, handbook; full text read] — [Tax Policy Handbook for Crypto Assets, arXiv 2403.15074](https://arxiv.org/abs/2403.15074)
- One legal analysis lays out "a series of tests" (trade or business income vs "all other income" vs capital gains). It also asks whether frequent trading might be presumed to be gambling. [P, abstract, via sibling note] — [Bulletin for International Taxation 2021](https://doi.org/10.59403/4nh2z9)
- **Taxpayer intent and use** decides treatment in at least one regime. An elective mark-to-market regime "allows them to convert unrealized losses into ordinary deductions". [P, abstract] — [ATA Journal of Legal Tax Research 2017](https://doi.org/10.2308/jltr-52053)
- **The mark-to-market election, as one regime implements it:**
  - it is available only "to taxpayers who were engaged in the trade or business of trading", tested separately from investing;
  - it "must be made early in a taxpayer's taxable year";
  - it is "not easily revoked", and losses become ordinary.
  
  [P, abstracts] — [Loyola of Los Angeles Law Review 2009, "Taxing Investors on a Mark-to-Market Basis" (OpenAlex landing page)](https://digitalcommons.lmu.edu/cgi/viewcontent.cgi?article=2686&context=llr); Journal of Accountancy 2014, "The Lure of a … Mark-to-Market Election" (abstract from the OpenAlex record; its landing host was not opened)
- A law review asks in its title how many trades a trader must make to be in the trading business. That points to a frequency test without a bright line. [? beyond the title; full text not read] — ["How Many Trades Must a Trader Make to Be in the Trading Business", 22 Va. Tax Rev. 395 (2003), repository record](https://repository.jmls.edu/facpubs/131)
- **Wealth-type taxes are rare.** "While a dozen OECD countries levied wealth taxes in the recent past, now only three retain them." [P, abstract] — [Scheuer and Slemrod, JEP 2021](https://doi.org/10.1257/jep.35.1.207)
- **Implementation and design review.** Pseudonymity obstructs third-party reporting. The capital gains tax revenue at stake worldwide "may be in the tens of billions of dollars". [P, abstract] — [Baer, de Mooij, Hebous and Keen, Oxford Review of Economic Policy 2023](https://doi.org/10.1093/oxrep/grad035)
- **Lot matching** ("same day" and "bed and breakfast" rules, then pooled average cost) exists as one regime's rule type. It neutralises sell-and-rebuy loss harvesting. [E as tool documentation] — [BittyTax README](https://github.com/BittyTax/BittyTax) (via `deposits_custody_tax.md` Q4)

### Inferences
- For a frequent-trading bot the documented reclassification facts point the same way:
  - **frequency and volume** (26-34 disposals a year here; Q5);
  - **short holding periods** (median FIFO holding of disposed units 1-3 days);
  - **organisation and scale** (an automated system running continuously);
  - **intent** (trading rather than "holding and accumulating").
  
  Hold has none of these. The asymmetric rows (B45|F20, B45|X20, M45|F20) are therefore the realistic downside, not an exotic one. [P]
- **No-loss-offset** is a documented rule type that the PREREG missed. It is the most damaging one for V7ns, because V7ns makes many losing disposals (Q2). [P]
- Deemed-return and wealth-type levies are neutral to the V7ns-vs-hold choice. Both pay the same share of value, so the ratio of terminal values does not change without deposits. They matter only through thresholds, which an 85 USD account is below in any system I saw (no figures quoted, by design). [P, arithmetic; confirmed numerically in Q2]

### Gaps
- The OECD survey's country tables, the IMF working paper's full text and the Bulletin article's text were not reachable. The counts above rest on one review table compiled from industry aggregators.
- No source gave a numeric frequency, volume or holding-period threshold for reclassification. This must be the accountant's question (R3).
- Average-cost pooling, wash-sale and 30-day matching rules, social charges, crypto-to-crypto disposals and FX conversion of USD results were not modelled.

---

## Q2. After-tax P(V7ns beats hold) and median CAGR gap by rule type (history, central, pessimistic; 85 USD; with and without deposits)

### Takeaway
**In the central row, V7ns stays ahead after tax under the flat rules (F20, F40), the 20% exemption rule (X20), symmetric mark-to-market (MS20) and the levy (WL15).** At 5 years, the median gap is +5 to +10 points and P(beat) is 62-73%.

**The lead almost disappears in four rows:**
- the reduced-rate rule RR (+2.6 points; P 56%);
- reclassification with hold at flat 20% (B45|F20: +1.4; P 53%);
- mark-to-market for the bot only (M45|F20: +1.1; P 52%);
- the 40% exemption rule (X40: +0.7; P 51%).

**It is lost in two:** B45|X20 (−0.6; P 49%) and, from exact history, any no-loss-offset rule at 40%.

With 25 USD/month, P(beat) falls below 50% in X40, RR, B45 and M45, because dollars weight the later years. In the pessimistic row V7ns trails hold after tax under every realization-based rule (−1 to −5 points a year).

### Cited Findings
**Central (H1: BTC about 13-15%/yr, timing haircut 50%).** Each cell is no deposits / 25 USD a month. Gap = median of the paired after-tax CAGR difference, in points. Both portfolios are liquidated at the horizon. [P, computed, `run_all.json`]

| Rule | P(beat) 1 y | P(beat) 3 y | P(beat) 5 y | Gap 1 y | Gap 3 y | Gap 5 y |
|---|---|---|---|---|---|---|
| T0 (pre-tax) | 57.6 / 55.0 | 66.8 / 62.0 | 72.8 / 66.8 | 6.7 / 6.9 | 9.8 / 10.2 | 10.4 / 10.9 |
| F20 | 57.6 / 55.0 | 64.1 / 59.6 | 68.5 / 62.3 | 6.0 / 6.5 | 7.5 / 7.9 | 7.8 / 8.1 |
| F40 | 57.6 / 55.0 | 60.9 / 56.0 | 63.4 / 57.4 | 5.2 / 6.2 | 5.1 / 5.5 | 5.0 / 5.1 |
| X20 | 51.4 / 52.6 | 57.7 / 53.1 | 62.1 / 55.4 | 1.5 / 5.3 | 4.7 / 5.9 | 5.6 / 6.3 |
| X40 | 46.9 / 49.7 | 49.6 / 45.4 | **51.3 / 44.6** | −3.5 / 3.6 | −0.2 / 1.4 | **0.7 / 1.5** |
| RR | 50.2 / 51.6 | 53.6 / 48.9 | 55.8 / 49.5 | 0.3 / 4.9 | 1.9 / 3.3 | 2.6 / 3.0 |
| B45\|F20 | 48.7 / 46.0 | 51.1 / 45.4 | **52.9 / 45.8** | −1.3 / 1.2 | 0.7 / 1.7 | **1.4 / 1.8** |
| B45\|X20 | 46.0 / 44.9 | 47.3 / 42.3 | **48.8 / 41.9** | −4.6 / 0.1 | −1.5 / −0.1 | **−0.6 / 0.2** |
| M45\|F20 | 48.7 / 46.0 | 51.1 / 45.3 | 52.4 / 45.5 | −1.3 / 1.2 | 0.5 / 1.3 | 1.1 / 1.3 |
| MS20 | 57.6 / 55.0 | 67.1 / 62.3 | 73.2 / 66.8 | 6.0 / 6.5 | 8.9 / 9.7 | 9.3 / 10.2 |
| WL15 | 57.6 / 55.0 | 66.7 / 62.0 | 72.8 / 66.7 | 6.6 / 6.8 | 9.6 / 10.0 | 10.2 / 10.7 |

- **Medians behind the 5-year central cells** (no deposits):

| Rule | V7ns median CAGR | Hold median CAGR |
|---|---|---|
| T0 | 25.3% | 14.4% |
| F20 | 20.5% | 12.1% |
| F40 | 15.4% | 9.5% |
| X20 | 20.5% | 14.4% (exempt) |
| X40 | 15.4% | 14.4% (exempt) |
| RR | 15.4% | 12.1% |
| B45 | 14.1% | 12.1% |
| M45 | 13.9% | 12.1% |

  Median end values from 85 USD: T0 262 vs 167 USD; F20 216 vs 150; X40 174 vs 167; B45\|F20 165 vs 150.
- **Against a hold that is never sold** (no liquidation tax for hold), central, no deposits, 1/3/5 y:
  - F20: 51.4 / 57.7 / 62.1%;
  - F40 or X40: 46.9 / 49.6 / 51.3%;
  - B45: 46.0 / 47.3 / 48.8%.
- **Tax drag in the central row**, 5 y, no deposits. V7ns loses 4.8 (F20), 9.9 (F40, X40, RR), 11.2 (B45) and 11.4 (M45) points of median CAGR. Hold loses 2.3 (F20), 4.9 (F40) or 0 (X). The tax paid is 20.7-46.3% of V7ns's gross gain.
- **Drawdown after tax** (the TWR counts tax payments as losses), central, 5 y, median / worst 10%:
  - V7ns: −63.1 / −80.8% (T0), −64.8 / −81.8% (F20), −67.4 / −83.0% (F40, X40), −68.2 / −83.4% (B45).
  - Hold: −81.0 / −94.3% under every rule.
  - The drawdown advantage survives every rule, shrinking from 18 to 13 points at the median.

**History (H0: resampled 2014-2026, no haircut).** Same layout. [P, computed]

| Rule | P(beat) 1 y | P(beat) 3 y | P(beat) 5 y | Gap 1 y | Gap 3 y | Gap 5 y |
|---|---|---|---|---|---|---|
| T0 | 66.9 / 64.1 | 81.0 / 77.1 | 88.6 / 85.2 | 17.6 / 17.8 | 22.4 / 22.7 | 23.8 / 24.0 |
| F20 | 66.9 / 64.1 | 76.5 / 73.2 | 81.3 / 77.8 | 15.7 / 16.5 | 17.4 / 17.7 | 17.5 / 17.9 |
| F40 | 66.9 / 64.1 | 71.7 / 68.7 | 73.1 / 69.5 | 13.2 / 14.9 | 12.1 / 12.5 | 11.4 / 11.7 |
| X20 | 57.1 / 60.1 | 67.0 / 62.6 | 73.2 / 67.2 | 8.3 / 14.0 | 12.4 / 14.1 | 13.7 / 14.7 |
| X40 | 48.5 / 54.6 | 51.9 / 47.9 | 54.3 / 48.1 | −1.8 / 10.3 | 1.6 / 5.1 | 2.8 / 4.8 |
| RR | 54.7 / 58.6 | 59.9 / 55.9 | 62.0 / 57.2 | 4.7 / 12.3 | 6.5 / 8.6 | 6.8 / 7.9 |
| B45\|F20 | 51.8 / 49.1 | 55.7 / 50.2 | 56.9 / 51.0 | 2.0 / 6.3 | 3.8 / 5.8 | 4.0 / 5.2 |
| B45\|X20 | 46.7 / 46.8 | 48.6 / 43.5 | 50.1 / 43.4 | −4.4 / 4.4 | −1.3 / 2.5 | 0.1 / 2.2 |
| M45\|F20 | 51.8 / 49.1 | 55.4 / 50.0 | 56.1 / 50.2 | 2.0 / 6.3 | 3.6 / 5.2 | 3.6 / 4.6 |
| MS20 | 66.9 / 64.1 | 80.9 / 77.0 | 88.3 / 84.9 | 15.7 / 16.5 | 19.2 / 20.3 | 20.3 / 21.2 |
| WL15 | 66.9 / 64.1 | 81.0 / 77.0 | 88.6 / 85.1 | 17.4 / 17.6 | 22.0 / 22.2 | 23.3 / 23.5 |

**Pessimistic (H3: BTC 0%, no timing edge).** [P, computed]

| Rule | P(beat) 1 y | P(beat) 3 y | P(beat) 5 y | Gap 1 y | Gap 3 y | Gap 5 y |
|---|---|---|---|---|---|---|
| T0 | 47.0 / 44.7 | 48.9 / 44.3 | 49.4 / 45.0 | −2.1 / −2.0 | −0.6 / 0.2 | −0.2 / 0.8 |
| F20 | 47.0 / 44.7 | 47.0 / 42.5 | 46.9 / 42.3 | −1.9 / −1.7 | −1.3 / −0.7 | −1.1 / −0.4 |
| F40 | 47.0 / 44.7 | 45.0 / 40.8 | 43.9 / 39.5 | −1.7 / −1.4 | −2.1 / −1.5 | −2.1 / −1.6 |
| X20 | 44.0 / 43.5 | 44.4 / 40.7 | 44.4 / 40.0 | −4.8 / −2.6 | −2.7 / −1.7 | −2.3 / −1.4 |
| X40 | 41.9 / 42.4 | 40.5 / 37.6 | 40.2 / 35.9 | −7.1 / −3.0 | −4.9 / −3.7 | −4.3 / −3.5 |
| RR | 43.5 / 43.0 | 42.2 / 38.4 | 41.6 / 36.9 | −4.9 / −2.4 | −3.7 / −2.8 | −3.4 / −2.7 |
| B45\|F20 | 42.8 / 40.1 | 41.1 / 36.6 | 40.4 / 35.4 | −5.6 / −4.6 | −4.4 / −3.7 | −4.0 / −3.3 |
| B45\|X20 | 41.4 / 39.9 | 39.7 / 35.8 | 39.0 / 34.7 | −7.5 / −5.0 | −5.6 / −4.5 | −4.8 / −4.2 |
| M45\|F20 | 42.8 / 40.1 | 40.8 / 36.5 | 40.0 / 35.0 | −5.6 / −4.6 | −4.5 / −3.9 | −4.1 / −3.7 |
| MS20 | 47.0 / 44.7 | 49.4 / 45.1 | 50.2 / 45.8 | −1.9 / −1.7 | −0.3 / 0.6 | 0.1 / 1.2 |
| WL15 | 47.0 / 44.7 | 48.8 / 44.3 | 49.4 / 44.9 | −2.1 / −1.9 | −0.6 / 0.2 | −0.2 / 0.8 |

- **In-sample single path** (the reconstruction in historical order, 2014-01-01..2026-12-08, 85 USD, FIFO). After-tax CAGR, V7ns vs hold:

| Rule | V7ns | Hold |
|---|---|---|
| T0 | 63.3% | 37.7% |
| F20 | 55.5% | 35.4% |
| F40 | 46.5% | 32.5% |
| X20 | 55.5% | 37.7% |
| X40 | 46.5% | 37.7% |
| RR | 46.5% | 35.4% |
| B45 | 44.0% | hold F20 35.4%, hold X20 37.7% |
| M45 | 40.0% | hold F20 35.4% |
| MS20 | 53.4% | 32.0% |
| WL15 | 60.8% | 35.6% |

  With 25 USD/month the gaps are almost identical. The one real path stays ahead in every row, because history's lead (+25.6 points) is larger than the bootstrap median (+23.8). [P] — `out/disposals_single.json`
- **No loss offset (post-PREREG; exact frozen-engine ledger; in-sample).**
  - The 85 USD ledger has gross realized gains of 142,429 USD and gross losses of −92,461 USD per disposal, for 49,968 USD net. Gross gains are **2.85× net** under FIFO and 2.46× under HIFO.
  - 36.5% of disposals realize a loss: 43.7% of BID sells and 27.6% of core sells.
  - After tax with each disposal's gain taxed and losses wasted:

| Rate, lot method | V7ns, no offset | V7ns, offset and carry-forward | Hold, liquidated |
|---|---|---|---|
| 20%, FIFO | 8,332 USD (42.5%/yr) | 25,947 USD (55.6%) | about 35.4% |
| 20%, HIFO | 46.1%/yr | — | about 35.4% |
| 40%, FIFO | **826 USD (19.2%/yr)** | 12,033 USD (46.6%) | **32.5%** |
| 40%, HIFO | 25.3%/yr | — | 32.5% |

  - With 25 USD/month at 40%, FIFO: 13,562 USD for V7ns vs 79,246 USD for hold.
  
  [P, deterministic on an in-sample ledger] — `out/gross.json`, `out/nooffset.json`

### Inferences
- **Not robust to the rule type.** The pre-tax central lead (+10.4 points, P 73% at 5 y) shrinks under every realization rule:
  - to +5-8 points under flat rates;
  - to about 0 to +3 points where a holding-period rule gives hold its exemption or reduced rate at a 40% short-held rate;
  - to about 0 to +3 points where the bot's activity is reclassified.
  
  So a central-case "V7ns beats hold" claim is only honest with the rule type attached. Under X40, RR, B45 and M45 it becomes a coin flip at best, and with deposits P(beat) is below 50%.
- **No-loss-offset rules are the clear loser for V7ns.** Even in-sample at 40%, V7ns falls behind hold (19-25% vs 32.5%/yr). At 20% it keeps only 7-11 points of its 25-point in-sample lead. In the central row, where the pre-tax lead is about 10 points, a no-offset rule would most likely erase it at 20% and certainly at 40%. [P inference; not bootstrapped, because the daily residual cannot be split into per-disposal gains without bias]
- **Rules that do not defer tax treat both alike.** Symmetric mark-to-market and value levies leave P(beat) unchanged (73% at 5 y) and cut the gap by at most 1 point. If an accountant says one of these applies, the pre-tax planning row stands. [P]
- **The drawdown benefit is the robust part.** Tax deepens V7ns's median 5-year MaxDD by 2-5 points but never closes the gap to hold's −81%. This matches goal_feasibility's conclusion that shape is more robust than return.

### Gaps
- The sleeves (harvest, lab, swing, experiment) are not in the frozen engine. Their real disposal counts and P&L are private and unmeasured. They add realized short-held P&L and disposals, which matter most for reclassification and no-offset rules (Q5).
- The no-offset result comes from one historical path. A window study or a per-disposal bootstrap is proposed (H2).
- Several things are fixed or simplified:
  - rates are fixed for the whole horizon, with no allowances, brackets or social charges;
  - tax is paid once a year, with no periodic or withholding payments;
  - liquidation at the horizon is on paper.
- Deposit timing follows goal_feasibility. Deposits are assumed regular and independent of returns.

---

## Q3. What pre-tax edge over hold must V7ns have to stay ahead after tax, compared with the about 13 pts/yr of timing left after the central haircut?

### Takeaway
Even before tax, V7ns needs about **4.5-5 pts/yr of timing** just to match hold. With mean exposure 0.66, it gives up a third of BTC's drift.

After tax, the requirement rises with the rule type:

| Rule | Timing needed (pts/yr) |
|---|---|
| F20 | about 6 |
| F40 | 7.5 |
| X20 | 8-8.5 |
| RR | 10-11 |
| B45\|F20 | 11.5-12.5 |
| M45\|F20 | 12-12.5 |
| X40 | 12.5-13.5 |
| B45\|X20 | 14-15 |

The central row keeps **13.2 pts/yr** (26.47 × 50%). The margin is therefore wide under flat and 20%-exemption rules, and about 1 point or less under reclassification, bot-only mark-to-market or the 40% exemption. Under B45|X20 the central case already falls short.

### Cited Findings
**Break-even haircut grid** (central BTC drift, no deposits, haircut h ∈ {0, .25, .5, .75, 1}, linear interpolation, as pre-registered). Columns:
- h*: the haircut at which the median paired after-tax gap is 0;
- required pre-tax gap: the pre-tax median gap at h*;
- timing needed: (1 − h*) × 26.47 pts/yr;
- margin: 13.2 minus timing needed.

The h* at which P(beat) = 50% is within 0.01 of these. [P, computed, `breakeven.json`]

| Rule | After-tax gap at h = 0 / .25 / .5 / .75 / 1 (5 y) | h* (3 y / 5 y) | Required pre-tax gap (3 y / 5 y) | Timing needed (3 y / 5 y) | Margin at the central 13.2 |
|---|---|---|---|---|---|
| T0 | 27.7 / 18.9 / 10.4 / 2.4 / −5.0 | 0.82 / 0.83 | 0 / 0 | 4.9 / 4.5 | +8.3 / +8.7 |
| MS20 | 24.6 / 16.7 / 9.3 / 2.4 / −4.3 | 0.82 / 0.84 | ≈0 | 4.6 / 4.3 | +8.6 / +8.9 |
| WL15 | 27.2 / 18.5 / 10.2 / 2.3 / −5.0 | 0.82 / 0.83 | 0 | 4.9 / 4.5 | +8.3 / +8.7 |
| F20 | 22.8 / 15.0 / 7.8 / 0.8 / −5.9 | 0.77 / 0.78 | 1.3 / 1.5 | 6.0 / 5.8 | +7.2 / +7.4 |
| F40 | 17.4 / 11.1 / 5.0 / −0.8 / −6.7 | 0.72 / 0.71 | 2.9 / 3.6 | 7.5 / 7.6 | +5.7 / +5.6 |
| X20 | 20.7 / 13.0 / 5.6 / −1.3 / −8.1 | 0.68 / 0.70 | 4.2 / 4.0 | 8.6 / 7.9 | +4.6 / +5.3 |
| RR | 14.9 / 8.7 / 2.6 / −3.3 / −9.0 | 0.58 / 0.61 | 7.1 / 6.9 | 11.0 / 10.3 | +2.2 / +2.9 |
| B45\|F20 | 12.8 / 7.0 / 1.4 / −4.2 / −9.8 | 0.53 / 0.56 | 8.8 / 8.5 | 12.4 / 11.6 | +0.8 / +1.6 |
| M45\|F20 | 12.6 / 6.8 / 1.1 / −4.4 / −9.9 | 0.52 / 0.55 | 9.0 / 8.8 | 12.6 / 11.9 | +0.6 / +1.3 |
| X40 | 12.9 / 6.6 / 0.7 / −5.2 / −11.0 | 0.49 / 0.53 | 10.1 / 9.5 | 13.5 / 12.5 | **−0.3 / +0.7** |
| B45\|X20 | 10.8 / 5.1 / −0.6 / −6.2 / −11.7 | 0.43 / 0.47 | 12.0 / 11.3 | 15.0 / 14.0 | **−1.8 / −0.8** |

- **Composition of the timing being haircut.** Of the in-sample 26.3 pts/yr, 18.2 is exposure-return covariance, 5.6 falls on BID (range-harvest) trade days and 2.5 on core trade days. [P] — [gap_verify_added_direction_notes.md Q1](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/gap_verify_added_direction_notes.md>)
- **Decay anchors for the haircut:** −26% out of sample and −58% after publication for 97 equity predictors. [E, equities] — [McLean and Pontiff, JF 2016](https://doi.org/10.1111/jofi.12365) (verified in methodology's addendum)

### Inferences
- **The central row's 50% haircut is near the break-even for four rule types** (B45|F20, M45|F20, X40, B45|X20). Under those, the case for V7ns over hold rests on keeping *more* than half of the in-sample timing. That is not established: proving the edge needs 11-46 years of live record (charter §3).
- **Under flat rules the margin is comfortable.** V7ns can lose about 71-78% of its in-sample timing before hold wins on median CAGR.
- **The forward test of the haircut** (goal_feasibility-H2, re-specified as gap_verify-H1) should be read against the rule-specific "timing needed" column, not against 0 (H7 here). If the owner's rule type is in the bottom four rows, a forward timing estimate whose lower bound sits under 12-15 pts/yr means hold, or a tax-aware design, is the better after-tax choice.

### Gaps
- Linear interpolation on a 5-point grid. The h* values are ±0.02 or so between grid points.
- Only the central drift was used for break-even. Under the history row the break-even is far away (all rules but B45|X20 stay positive at h = 0).
- Break-even for no-offset rules was not computed (see Q2).

---

## Q4. Can a tax-aware variant keep most of V7ns's drawdown benefit while deferring gains?

### Takeaway
- **Yes, but only through lot selection.** HIFO, or the specific-lot "TAXMIN" order, keeps 100% of the trades and the drawdown benefit and adds after-tax CAGR:
  - +0.3 points under F20;
  - +0.7 points under F40;
  - +1.0 points under X20;
  - +1.3 points under RR;
  - +2.0 points under X40;
  - +0.7 points under B45.
  
  That is central, 5 y, no deposits. P(beat) rises 1-4 points.
- **Delaying non-urgent sells of lots close to the 1-year threshold adds nothing measurable beyond TAXMIN** (0 to +0.1 points). V7ns's disposals are mostly target cuts or sales of very young lots.
- **A fixed hold sleeve trades away drawdown benefit for deferral:**
  - 30% keeps only about 75% of the benefit;
  - 50% keeps about 56%;
  - both lower after-tax CAGR, except under X40, where the 30% sleeve just passes the pre-set bar (+0.3 points) but is dominated by HIFO.

### Cited Findings
**Specs** (fixed in `PREREG_after_tax.md` before any run):
- V-HIFO: highest basis first.
- V-TAXMIN: loss lots first, then lots aged ≥ 365 days, then highest basis.
- V-DEFER: TAXMIN, plus gain lots aged 275-364 days are protected on non-target-cut sell days; the shortfall moves to a passive deferred sleeve, released at 365 days or on the next target cut.
- V-HS30 / V-HS50: a never-sold hold sleeve of 30% / 50% of capital and deposits, with V7ns-FIFO on the rest.

**Pre-set pass:** in the central row at 3 y and 5 y with no deposits, the variant keeps ≥ 2/3 of the median MaxDD benefit **and** has a median after-tax CAGR ≥ V-FIFO's.

**Central, no deposits, 5 years.** Each cell is median after-tax CAGR / P(beat) / median MaxDD / CVaR5 (mean of the worst 5% of path CAGRs), in %. "Kept" = share of V7ns-FIFO's median MaxDD benefit over hold (hold −81.0%). [P, computed, `variants_summary.json`]

| Rule | V-FIFO | V-HIFO | V-TAXMIN | V-DEFER | V-HS30 (kept) | V-HS50 (kept) |
|---|---|---|---|---|---|---|
| T0 | 25.3 / 72.8 / −63.1 / −25.1 | same | same | 25.2 / 72.7 / −63.2 / −25.1 | 23.2 / 72.8 / −67.7 / −28.2 (0.74) | 21.5 / 72.8 / −71.0 / −30.9 (0.56) |
| F20 | 20.5 / 68.5 / −64.8 / −25.3 | 20.8 / 69.6 / −64.7 / −25.2 | 20.8 / 69.5 | 20.8 / 69.4 | 19.0 / 69.4 / −69.0 / −28.4 (0.74) | 17.8 / 69.7 / −72.1 / −31.0 (0.55) |
| F40 | 15.4 / 63.4 / −67.4 / −25.6 | 16.1 / 65.5 / −66.9 / −25.4 | 16.1 / 65.4 | 16.0 / 65.4 | 14.8 / 65.4 / −70.7 / −28.6 (0.75) | 13.9 / 66.2 / −73.3 / −31.2 (0.57) |
| X20 | 20.5 / 62.1 / −64.8 / −25.3 | 21.5 / 64.6 / −64.5 / −25.2 | 21.5 / 64.5 | 21.5 / 64.5 | 19.5 / 62.1 / −69.0 / −28.4 (0.74) | 18.5 / 61.9 / −72.1 / −31.0 (0.55) |
| X40 | 15.4 / 51.3 / −67.4 / −25.6 | 17.4 / 55.2 / −66.3 / −25.4 | 17.4 / 55.2 | 17.4 / 55.3 | 15.7 / 51.2 / −70.7 / −28.6 (0.75) **pass** | 15.5 / 51.2 / −73.3 / −31.2 (0.57) |
| RR | 15.4 / 55.8 / −67.4 / −25.6 | 16.7 / 59.1 / −66.5 / −25.4 | 16.7 / 58.9 | 16.7 / 58.9 | 15.3 / 56.3 / −70.7 / −28.6 (0.75) | 14.8 / 56.7 / −73.3 / −31.2 (0.57) |
| B45\|F20 | 14.1 / 52.9 / −68.2 / −25.7 | 14.8 / 54.8 / −67.7 / −25.5 | 14.8 / 54.7 | 14.7 / 54.7 | 13.7 / 51.7 / −71.2 / −28.7 (0.77) | 12.9 / 49.5 / −73.6 / −31.3 (0.58) |

- **Pass/fail at 3 y and 5 y (central, no deposits):**
  - V-HIFO, V-TAXMIN and V-DEFER pass under every rule. They keep 1.01-1.09 of the benefit, more than V-FIFO, because less tax is paid along the way.
  - V-HS30 passes only under X40 (3 y: 14.4 vs 14.1%; 5 y: 15.7 vs 15.4%).
  - V-HS50 fails everywhere (kept 0.55-0.60).
  - The same ordering holds with 25 USD/month and in the history row: under X40 with deposits, HIFO 18.3% vs FIFO 16.0% vs HS30 16.4% at 5 y; history 3 y, X40 HIFO 40.0% vs FIFO 37.5%.
- **Long-held share of V7ns's realized gains** (central, 5 y): FIFO 0.0%, HIFO 19.5%, TAXMIN 19.3-19.6%, DEFER 20.5-21.1%.
- **Lot-method uplift** on the exact full-engine ledger: about +7% to +16% of after-tax terminal wealth (20-40% flat, 2014-2026). [P] — [gap_verify_added_direction_notes.md Q6](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/gap_verify_added_direction_notes.md>)
- **Why the threshold delay has no bite** (exact 85 USD ledger):
  - 89 of 152 core sells (59%) fall on target-cut days, which are urgent by design;
  - the units-weighted median FIFO holding of disposed units is **3 days**, with p90 48 days;
  - 0% of disposed units had been held 365 days or more (85 + 25: median 1 day, p90 47).
  
  Lots that are 275-364 days old and would be sold on a non-urgent day are rare. [P] — `out/disposals_single.json`

### Inferences
- **Lot selection is the only tax-aware change that is free:** same trades, same drawdown, +0.3 to +2.0 points a year after tax in the central row. It is deterministic and provable. Whether it is permitted, and how a choice must be recorded at the time of sale, is the accountant's question (sibling H4/R8; R2 here).
- **Retire threshold deferral** for the V7ns core. It is screened here as [N] in-sample: ≤ 0.1 points beyond TAXMIN in every row.
- **Holding-period exemptions are out of reach for V7ns.** It would need lots that survive a year, and it sells young lots and exits on target cuts. A hold sleeve is the only way to reach them, and it pays in drawdown (−3 to −8 points of median MaxDD, −3 to −6 points of CVaR5) for at most +0.3 points of CAGR. That is worth considering only if an accountant confirms an X40-type rule *and* the owner values tax deferral over the drawdown benefit.

### Gaps
- TAXMIN is one specific-lot order. A dynamic optimiser that harvests losses and avoids short-held gains was not tested. Under no-offset or wash-sale-type rules the best order differs.
- Variants were not run on the pessimistic row (not pre-registered).
- The hold sleeve was never rebalanced. A rebalanced sleeve would realize gains and was not tested.

---

## Q5. Disposals a year (core, BID track, sleeves); the turnover cut each rule type would reward; ledger fields each rule type needs

### Takeaway
On the frozen engine at 85 USD, V7ns makes **26 disposals a year** (core 12, BID 14; range 7-52). With 25 USD/month it makes **34** (core 13, BID 21; up to 81). The units-weighted median holding of what it sells is 1-3 days. The sleeves add an unmeasured number on top.

Only two rule types reward a turnover cut:
- **Reclassification tests.** In the central row, avoiding the business row is worth about **6.4 points a year** (5 y gap +7.8 under F20 vs +1.4 under B45|F20). No source gives the frequency at which classification changes.
- **No-loss-offset rules.** Every gaining disposal is taxed; gross gains are 2.5-2.9× net.

Flat, holding-period, mark-to-market and levy rules do not reward fewer trades as such. They reward deferral, which only lot selection or a hold sleeve delivers.

### Cited Findings
**Exact frozen-engine ledgers** (2014-2026; sells per calendar year, 2014-2025 mean). [P, computed, `disposals_single.json`]

| Case | Sells / yr (mean) | Core | BID | Min-max / yr | Core sells on target-cut days | Trade days / yr | FIFO holding of sold units, median / p90 | Held ≥ 365 days |
|---|---|---|---|---|---|---|---|---|
| 85 USD, no deposits | 26.2 | 11.9 | 14.3 | 7-52 | 89 of 152 | 44 | 3 / 48 days | 0% |
| 85 + 25 USD/month | 33.8 | 12.8 | 21.1 | 10-81 | 90 of 162 | 58 | 1 / 47 days | 0% |
| 1,000 USD, no deposits | 28.1 | 13.8 | 14.3 | 16-56 | 90 of 174 | 47 | 3 / 48 days | 0% |

- **In the bootstrap**, the ledger-equivalent intensity is 26.4 disposals a year at every horizon. The reconstruction makes 23 sell events a year.
- **The sleeves.** The bot's allocator lists six sleeves: core, experiment, harvest (range harvest), lab, swing and bid. The bid sleeve is the frozen engine's BID track. The others are not in the frozen engine, and their live trade counts are private. [P] — `BTC_Bot_Live/app/allocator.py` (read only)
- **Earlier screening.** Drift trims are 54-58% of core sell events but 3.8% of sell notional and 6.4% of FIFO realized gains, so deposit-funded drift absorption could remove about half of core sells. [P] — [deposits_custody_tax.md Q1 S3](</home/user/0.01/research_notes/למידת תחום הביטקוין והקריפטו/deposits_custody_tax.md>)
- **The BID track's share of the timing contribution:** 5.6 of 26.3 pts/yr in-sample, before any haircut. [P] — gap_verify Q1
- **Reclassification criteria in the literature are qualitative:** "nature and scale", "frequently engage in trading … instead of holding and accumulating", "profit, transaction volume, frequency, or holding period". [P] — arXiv 2403.15074; IJFS 2025 (Q1)

**Turnover cut by rule type** (inference from the tables above; [P] for the numbers, [?] for the legal thresholds):

| Rule type | Does a turnover cut pay? | What would | Size here |
|---|---|---|---|
| Flat on net realized (F) | Only through deferral | Lot selection (Q4) | +0.3 to +0.7 pts/yr; cutting trades realizes almost the same gains (V7ns realizes 99.8%) |
| Holding-period exemption or reduced rate (X, RR) | Not by trade count; only lots that survive the threshold | A hold sleeve or lot selection | HIFO +1.0 to +2.0 pts/yr; threshold delay 0; hold sleeve +0.3 at best, at a drawdown cost |
| Reclassification (B) | **Yes, if it keeps the activity an investment** | Removing BID (−14 to −21 sells/yr) and drift trims (−5 to −6.5/yr) leaves about 7 core target-cut sells a year | Avoiding B45 is worth about +6.4 pts/yr (central, 5 y). BID's own pre-tax share is about 5.6 pts/yr in-sample, about 2.8 at the central haircut, so the trade-off is about +4 pts/yr net if (and only if) the cut changes the classification |
| Mark-to-market election (M) | No, once elected; qualifying needs trader status | — | Bot-only marking loses about 6.7 pts/yr vs F20 (central, 5 y) |
| Deemed return or wealth levy (WL) | No | — | Neutral to the choice (Q2) |
| No loss offset (NO) | **Yes, strongly** | Fewer losing disposals: 44% of BID sells realize a loss (FIFO, lots pooled with the core) | In-sample at 40%, V7ns drops from 46.6% to 19.2%/yr, below hold |

**Ledger fields each rule type needs** (on top of the sibling's base list: every fill with UTC time, side, quantity, price, fee, venue; deposits and withdrawals with own-wallet documentation; daily USD valuation and a reporting-currency column from a documented FX source; deposits_custody_tax R8):

| Rule type | Extra fields |
|---|---|
| Flat on net realized | lot consumed per disposal and the lot method in force; realized gain per disposal; yearly net; loss carry-forward balance by year of origin |
| Holding-period exemption or reduced rate | acquisition timestamp per lot; holding-period bucket per disposal (< and ≥ the threshold); for specific identification, the lot chosen, recorded at the time of sale; days-to-threshold of open lots |
| Reclassification tests | disposals per year and per month; turnover (notional sold / average equity); holding-period distribution; share of decisions made by software vs the owner; hours of owner involvement; financing (none); business-type expenses (fees, data, hardware) if deductible |
| Mark-to-market | year-end fair value of every open position, with a price source and timestamp; the election record and date; ordinary loss tracking |
| Deemed return or wealth | account value at each reference date (e.g. year start or end) with a price source; holdings at that date; FX at that date |
| No loss offset / wash-sale-type matching | gross gain or loss per disposal (not netted); same-day and 30-day re-acquisitions linked to each disposal |

### Inferences
- **The reclassification risk is the decisive tax question for the core choice.** At 26-34 disposals a year, holding periods of days and continuous automation, the bot carries every documented "trader" fact. The difference between investment and business treatment (+7.8 vs +1.4 points central) is larger than any lever in Q4. Whether cutting the BID track (and the sleeves) changes the classification can only be answered by an accountant. The research can supply the counts and the trade-off (H3).
- **Each sleeve's after-tax value** is (1 − short-held rate) × its pre-tax P&L, minus its contribution to the classification and no-offset risks. A sleeve that adds disposals without a clear after-tax profit should not run with real money until the owner's rule type is known (sibling R10, strengthened here).

### Gaps
- No numeric threshold for any frequency test was found (Q1).
- The BID-off variant was not run on the engine (not pre-registered). Its pre-tax cost here is inferred from the in-sample attribution, not measured (H3).
- The sleeves' live disposal counts are unknown and private.

---

## Candidate hypotheses

All are pre-registrable in `BTC_Bot_Live/research_V0.11/PREREG.md` before any counted run. Every run is a trial in family `after_tax_rule_type`. None changes the money rules without the owner's approval, the accountant's answer, a shadow period and the 24-hour wait.

| id | idea | sources | evidence | what it requires | testable now | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| gap_after_tax_goal_by_rule_type-H1 | **Specific-lot order (TAXMIN) as the default lot method where permitted.** Same trades; after-tax CAGR up by +0.3 to +2.0 pts/yr in the central row. Merges with deposits_custody_tax-H4 (HIFO) and extends it to holding-period rules. | Q4 here; gap_verify Q6 (+7-16% terminal, exact ledger); arXiv 2403.15074 (lot method changes liabilities) | [P] (bootstrap + exact ledger, in-sample) | the accountant's confirmation of permitted lot methods and how a choice is recorded at sale (private) | yes (deterministic) | **Data:** exact frozen-engine ledgers (85, 85 + 25, 1,000 USD), plus the bot's private ledger later. **Metric:** after-tax terminal wealth under F20, F40, X20, X40 and RR. **Benchmark:** FIFO. **Pass:** ≥ +2% terminal under each permitted rule. Then set the default lot tag only with the accountant's OK. |
| gap_after_tax_goal_by_rule_type-H2 | **No-loss-offset and pooled-cost rules on many windows.** V7ns's after-tax lead over hold under no-offset (20%, 40%) and average-cost pooling, across rolling windows rather than one path. | Q2 here (gross gains 2.85× net; in-sample 40% V7ns 19.2% vs hold 32.5%); JRFM 2025 ("bans loss offsets") | [P] (one path) | none | yes | **Data:** frozen engine, 5-year windows from each month start 2014-01..2021-12, 85 USD, with and without 25 USD/month; per-disposal gains. **Metric:** P(V7ns after-tax > hold after-tax) and the median CAGR gap per rule. **Benchmark:** hold liquidated. **Pass (informational):** report. Flag to the owner if P < 50% under any rule with offset ≤ 20%. |
| gap_after_tax_goal_by_rule_type-H3 | **BID-off / low-turnover core as a classification hedge.** Measure the pre-tax and after-tax cost of running V7ns without the BID track (and with deposit-funded drift absorption), so the owner can weigh fewer disposals against the business-income row. | Q5 here; gap_verify Q1 (BID days 5.6 of 26.3 pts/yr); deposits_custody_tax-H3 | [?] effect; counts [P] (−14 to −21 sells/yr from BID) | a research copy of the engine with the BID track disabled (the frozen file is never edited); the legal question is the accountant's | yes (screening) | **Data:** Bitstamp 2014-2026, frozen engine with and without BID, 85 and 85 + 25 USD; the goal_feasibility bootstrap with lot accounting (this note's kernel). **Metrics:** disposals/yr, pre-tax CAGR and MaxDD, central after-tax gap under F20 (BID off) vs B45\|F20 (BID on). **Benchmark:** V7ns with BID. **Pass (informational):** BID-off under F20 beats BID-on under B45 by ≥ 2 pts/yr at 5 y in the central row. The result is a number for the owner and accountant, not a rule change. |
| gap_after_tax_goal_by_rule_type-H4 | **Retire the holding-period delay of non-urgent sells** for the core (screened [N]: ≤ 0.1 pt beyond TAXMIN). | Q4 here; exact-ledger holding periods (median 1-3 days, 0% ≥ 365 days) | [N] (in-sample screening) | none | done (screening) | Record as screened-out in the trial log. Re-open only if the core's design changes so that lots routinely live ≥ 9 months. |
| gap_after_tax_goal_by_rule_type-H5 | **Conditional hold sleeve.** Only if the owner's rule type is an X40-type exemption (high short-held rate, exemption after a year): a 30% never-sold hold sleeve plus V7ns on the rest. | Q4 here (passes the pre-set bar only under X40, +0.3 pt, kept 0.75; dominated by HIFO) | [P] (marginal) | the accountant's confirmation of the rule type (private); the owner's acceptance of −3 pts of median MaxDD | yes (simulation) | **Data:** this note's kernel, central and history rows, 0/25 USD. **Metric:** median after-tax CAGR, P(beat), MaxDD, CVaR5. **Benchmark:** V-TAXMIN (not V-FIFO). **Pass:** after-tax CAGR ≥ V-TAXMIN + 0.5 pt at 3 y and 5 y with MaxDD no worse than V-TAXMIN − 3 pts. Expected: fail. |
| gap_after_tax_goal_by_rule_type-H6 | **Sleeve after-tax gate.** A sleeve may trade real money only if its shadow after-tax P&L (at the owner's short-held rate, privately set) is positive over its pre-set evaluation window, and its disposals keep the account under the owner's disposal budget. | Q5 here; deposits_custody_tax-R10; out_of_box §6 | [?] | the owner's private rate and disposal budget | no (needs shadow records) | **Data:** each sleeve's shadow ledger (private). **Metric:** after-tax P&L; disposals/yr. **Benchmark:** 0 and the budget. **Pass:** both met over the window. A fail keeps the sleeve in shadow. |
| gap_after_tax_goal_by_rule_type-H7 | **Rule-specific break-even monitor.** Compare the forward timing estimate (gap_verify-H1 component (a) plus the BID share) with the timing needed for the owner's rule type (Q3 table), not with 0. | Q3 here; goal_feasibility-H2; gap_verify-H1 | [P] (in-sample break-evens) | the owner's rule type (private); forward twin data from 2026-12-13 | no (forward) | **Data:** forward twin returns and exposure. **Metric:** annualised timing with a stationary-bootstrap 90% CI. **Benchmark:** the "timing needed" for the owner's row (about 6 to 15 pts/yr). **Pass:** after 36 months the lower CI is above that row's figure. Otherwise a tax-aware design review is triggered (never an automatic switch). |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| gap_after_tax_goal_by_rule_type-R1 | **Make "better than hold" rule-specific.** The objective page should show the after-tax central row for the owner's rule type (Q2 table), kept privately. The public repo keeps only the generic table. Under X40, RR, B45 and M45-type rules the central lead is about 0-3 points with P(beat) about 49-56%. With deposits it is below 50%. Under no-offset rules V7ns most likely loses. | objective / reporting | Identify the applicable row with an accountant; keep the answer private. |
| gap_after_tax_goal_by_rule_type-R2 | **Lot selection first.** Adopt TAXMIN (or HIFO) as the bot's lot tag where permitted, and record the choice at each sale. It costs nothing in trades or drawdown and adds +0.3 to +2.0 pts/yr after tax (central). | tax records / compliance | The accountant's confirmation of permitted methods and recording (private). |
| gap_after_tax_goal_by_rule_type-R3 | **Three questions for the accountant, ahead of the sibling's list of 10:** (1) Is there a loss offset and carry-forward, or is each disposal taxed alone? (2) Given about 26-34 disposals a year, median holdings of days and full automation, is the activity investment or business income, and would removing the BID track and drift trims (to about 7 sells a year) change that? (3) Is there a holding-period exemption or reduced rate, and at what threshold? These three decide the row. | compliance | An accountant meeting; answers kept private. |
| gap_after_tax_goal_by_rule_type-R4 | **Do not adopt a hold sleeve or threshold-delay rule for tax reasons.** The delay is screened out (≤ 0.1 pt). The hold sleeve gives up about 25-45% of the drawdown benefit and helps only under an X40-type rule (+0.3 pt), where lot selection does better (+2.0). | strategy / risk | None. |
| gap_after_tax_goal_by_rule_type-R5 | **Count and budget disposals by source** (core, BID, each sleeve) in the tax ledger, with a yearly report. Weigh every sleeve and the BID track by its after-tax P&L and its disposal count before it trades real money (H6). Strengthens deposits_custody_tax-R10 with today's counts: core about 12-14, BID about 14-21 a year. | governance / compliance | A disposal budget after the accountant's answer (private). |
| gap_after_tax_goal_by_rule_type-R6 | **Extend the tax-ledger spec (deposits_custody_tax-R8)** with the per-rule-type fields of Q5: holding-period bucket, lot chosen at sale, gross per-disposal gains (for no-offset systems), year-end valuations (mark-to-market and deemed-return systems), the election record, and frequency statistics. | records | None (bot design); the reporting currency and FX source agreed with the accountant (private). |
| gap_after_tax_goal_by_rule_type-R7 | **Copy `PREREG_after_tax.md` into `BTC_Bot_Live/research_V0.11/PREREG.md` and commit it** before any counted re-run of this family. Keep the post-PREREG extras (no-offset, block length, single path) labelled as such. | research hygiene | None. |
