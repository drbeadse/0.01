# Venue counterparty risk: CEX.IO's health, exchange failure base rates, early-warning alarms and a contingency plan

Scope and method (2026-12-16). This is the added direction `venue_counterparty_risk` (charter §9, item 4). It asks how likely a CEX.IO failure, freeze or degradation is for this account and how bad it would be, and which alarms and contingency steps the bot and the owner can put in place. It builds on `microstructure_orderflow.md` (CEX.IO as a follower, the frozen pegged LP, the arbitrageurs leaving in November 2026), `instruments_venues.md` §3 and §5 (closure studies, proof of reserves, live CEX.IO fees), `deposits_custody_tax.md` Q3 (venue cap, sweep rule, key scopes), `books_crypto.md` (45% of early exchanges closed) and `research_notes/קידום הבוט למטרה העיקרית/risk_sizing_growth.md` Q4 and `venue_execution.md` §1 (earlier CEX.IO regulatory findings). It does not repeat them. It only quotes them where a new fact changes them.

- **Sources this session.** WebSearch was not used (the shared budget is exhausted). Read directly:
  - CEX.IO's own pages: `/about`, `/legal/privacy`, `/legal/terms` and `/fee-schedule`.
  - CEX.IO's public Spot API: `get_processing_info`, `get_pairs_info`, `get_ticker` and `get_order_book`, called 2026-12-16 between 11:22 and 11:32 UTC.
  - ESMA's interim MiCA register CSVs.
  - OpenAlex metadata and abstracts, and two full MDPI papers.
  - BIS Bulletin 69 (PDF), Kraken's support and API docs, and Bitstamp's public pairs endpoint.

  Could not be opened: Glassnode (it redirects to research.glassnode.com, which is blocked); Semantic Scholar (rate-limited); sec.gov (not tried, because it asks automated clients for contact details and I did not invent any); full texts of the Elsevier, ACM and IEEE papers (only their abstracts were read).
- **Local computation** (read-only). CEX.IO best-bid and best-ask minute candles (`alt_day` `cex_bid`/`cex_ask`, 2024-09-30 to 2026-12-09, 801 days, 1,152,000 minutes), against Bitstamp minutes and Binance BTCUSDT minutes. Binance is converted to USD with a trailing 24-hour median of the Bitstamp/Binance ratio. Scripts are in `/tmp/claude-0/s/396923183262/scratchpad/extra/venue_counterparty_risk/code/` (`a1_load.py`, `a2_alarms.py`, `a3_episodes.py`, `a4_tiers.py`); outputs are in `.../out/alarms.json` and `.../out/tiers.json`. **No CEX.IO failure happened in the sample, so every alarm episode counted below is a false alarm with respect to failure.** Some of them are real execution degradations.
- **Grades.** [E] out-of-sample or repeated evidence, or a primary document read directly; [P] partial, in-sample or a single source; [N] tested and failed; [?] no evidence or lore; [bg] background knowledge not verified this session.
- **Jurisdiction.** The owner's jurisdiction is unknown and is not assumed. Regulatory content below is general. It describes which CEX.IO entity serves which region, as CEX.IO itself states.

---

## Q1. CEX.IO: ownership, licences and regulatory status by region, incidents, outages, withdrawal problems, proof of reserves, recent changes

### Takeaway
CEX.IO is a 13-year-old, privately held group, founded in 2013. It is not one legal counterparty: the entity holding a customer's assets depends on residence.
- **US:** CEX.IO Corp, a licensed money transmitter that publishes a segregation statement.
- **UK:** CEX.IO Markets UK, which has an FCA anti-money-laundering registration only.
- **EU/EEA:** CEX.IO Europe S.L. is **withdrawal-only** for existing users under MiCA, and CEX.IO is **absent from ESMA's MiCA register** (file updated 2026-12-10).
- **Canada:** Axira Solutions, a FINTRAC money services business.
- **Everyone else:** **CEX OVRS LLC in St. Kitts and Nevis**. Its terms (last updated 29 June 2026) name no financial licence and contain no customer-asset segregation statement that a keyword search could find.

No hack was found. No proof of reserves was found. The venue's real-world degradations are operational: its pegged liquidity provider freezes or offsets for minutes to hours.

### Cited Findings
**Ownership and size (company claims)**
- CEX.IO says it was "Founded" in 2013, has "15M+ Registered users", serves "30+ U.S. states", holds "30+ Licenses and registrations around the world", and has taken "$7.5B Customer deposits since 2019". It names its founder as Oleksandr "Alex" Lutskevych. Its timeline lists GHash.IO (2013-2015), a US office with "30+ MTL licenses" (2019), a Lithuanian entity with an MLRO (2023), and the rebrand of Exchange Plus to "CEX.IO Spot Trading" (2024). These are self-reported marketing figures. [?] — [CEX.IO About](https://cex.io/about)
- No audited financial statements, ownership register or capital figures were found on CEX.IO's public pages. [?] (gap)

**Entities by region.** CEX.IO's own legal pages state that "The CEX.IO entity responsible for your Account and Services depends on your country of residence". [E as a primary document] — [CEX.IO Privacy Policy](https://cex.io/legal/privacy); [CEX.IO Terms of Use](https://cex.io/legal/terms)

| Entity (as named by CEX.IO) | Registered | Regulatory status stated on CEX.IO's pages | Custody wording found |
|---|---|---|---|
| CEX.IO Corp (US) | 100 SE 2nd St, Suite 3852, Miami, Florida | "licensed non-bank financial institution and Money Services Business"; money transmitter licences "in many states"; surety bonds | "Users' funds in segregated accounts, separate from corporate funds ... held strictly for the benefit of the users"; fiat in licensed US banks, part possibly in "regulated fully reserved stablecoins"; crypto mostly cold storage, partly with US-licensed custodians; "Users' funds are not covered by FDIC insurance" |
| CEX OVRS LLC (St. Kitts and Nevis), company no. L 22275 | Charlestown, Nevis | No financial-services licence named in its privacy policy or found by keyword search of its Terms (Terms "Last update: 29 June 2026") | No segregation or "for the benefit of" statement found by keyword search, except that deactivated accounts' balances move to "a segregated account". "No insurance or loss protection." |
| CEX.IO Europe S.L. (ES), NIF B72550395 | Madrid | "In accordance with Regulation (EU) 2023/1114 (MiCA) ... does not currently onboard new Users resident in the EU/EEA. Existing Accounts ... remain accessible strictly for withdrawal-only and account-management purposes" | — |
| CEX.IO Markets UK LTD, company no. 15140258 | London | FCA registration "as a cryptoasset business under the Money Laundering ... Regulations 2017, firm reference number 1007192". This is an AML registration, not an investment licence (consistent with earlier notes). A promotion was approved by this entity on 3 August 2026. | — |
| Axira Solutions Inc. ("a member of the CEX.IO group") | Toronto | FINTRAC money services business; Bank of Canada payment service provider | — |

- Sources for the table: [CEX.IO Terms (US safeguarding disclosure; OVRS terms)](https://cex.io/legal/terms); [CEX.IO Privacy Policy (entity sections)](https://cex.io/legal/privacy); [CEX.IO About (UK promotion approval)](https://cex.io/about). [E for what the documents say; P for "not found", since a keyword search can miss differently worded clauses]
- The OVRS Terms exclude customers from a list of countries that includes the United States, the United Kingdom and Canada. Those regions are served by the entities above. [E] — [CEX.IO Terms](https://cex.io/legal/terms)
- The OVRS privacy policy notes that St. Kitts and Nevis's Data Protection Act 2018 "has not been brought into force". It also says "CEX OVRS LLC no longer onboards new Users resident in the EU/EEA", with a "transition, migration, withdrawal-only or orderly-exit period" for those already onboarded. [E] — [CEX.IO Privacy Policy](https://cex.io/legal/privacy)
- **MiCA register check.** ESMA's interim MiCA CASP register (`CASPS.csv`, 430 entities, latest `ac_lastupdate` 2026-12-10, 19 Spanish CASPs) contains **no** entry matching "CEX.IO", "CEXIO", "CEX OVRS" or "Lutskevych". The non-compliant-entities list (`NCASP.csv`, 221 rows) has none either. [E as of the file date] — [ESMA MiCA page](https://www.esma.europa.eu/esmas-activities/digital-finance-and-innovation/markets-crypto-assets-regulation-mica); [ESMA CASPS.csv](https://www.esma.europa.eu/sites/default/files/2024-12/CASPS.csv); [ESMA NCASP.csv](https://www.esma.europa.eu/sites/default/files/2024-12/NCASP.csv). This confirms the earlier unverified claim in `risk_sizing_growth.md` Q4 and `venue_execution.md` §1.

**Terms that can matter for this bot (from one of the venue's five entity documents, dated 29 June 2026; which document applies to an account is the owner's private check, R6)**
- Zero-fee pricing is revocable: "Any promotional, preferential, discounted, rebated, reduced-fee, zero-fee or other special pricing ... shall be temporary, conditional and revocable unless expressly stated otherwise ... and may be withdrawn ... at any time" (cl. 14.1.6). [E] This bears directly on the measured 0% fee in the charter.
- CEX.IO "may, at any time and without liability ... add, amend, modify, restrict, suspend, discontinue, delist ... any Service, ... Trading Pair, wallet functionality, transfer route ..." (cl. 2.5, 10.2). [E]
- Withdrawals must go to a destination "held in the User's own name ... previously verified or whitelisted, or otherwise expressly approved by CEX.IO" (cl. 6.2, 19.10). CEX.IO "may require ... withdrawal whitelisting ... holding periods" (cl. 6.6). [E]
- Custodial staking can make assets "temporarily unavailable for withdrawal" (cl. 12.6). [E]
- Source for all four points: [CEX.IO Terms](https://cex.io/legal/terms)
- New customers (under 3 months since identity verification) have a maximum daily limit of 1,000 USD and a monthly limit of 3,000 USD. [E] — [CEX.IO Limits and Commissions](https://cex.io/fee-schedule)

**Withdrawal mechanics (live public API, 2026-12-16)**
- `get_processing_info` lists 451 currencies. BTC on the `bitcoin` chain shows `deposit: enabled`, `withdrawal: enabled`, `withdrawalFee 0.000075` BTC, `minWithdrawal 0.00015`, 2 confirmations.
- USDT and USDC have 1 USD withdrawal fees on Solana (and other cheap chains) and 3 USD on Ethereum and Tron, with a 10-unit minimum.
- Of 526 currency-chain entries, 305 are enabled for both deposit and withdrawal. 221 are disabled for both; these are mostly legacy or delisted tokens (EURS, BUSD, MATIC on Ethereum, USDC on Tron, and so on).
- **The endpoint is public, needs no key, and gives a per-chain withdrawal status the bot can poll.**
- [E] — [get_processing_info](https://trade.cex.io/api/spot/rest-public/get_processing_info). This re-confirms the live fee in `instruments_venues.md`. It **contradicts** the 0.0005 BTC documentation example used in `deposits_custody_tax.md` Q3, which was not a live value.
- `get_pairs_info` lists 734 pairs, including BTC-USD (minimum 0.00026 BTC / 10 USD), BTC-USDT, BTC-USDC, USDT-USD and USDC-USD (minimum 15). So an exit route exists from USD into a stablecoin that can be withdrawn for about 1 USD. [E] — [get_pairs_info](https://trade.cex.io/api/spot/rest-public/get_pairs_info)
- The Spot API cannot withdraw externally ("Currently, external withdrawals are not supported via CEX.IO Spot Trading API"). All withdrawals are manual, by the owner. [E in earlier notes] — `instruments_venues.md` §5; `deposits_custody_tax.md` Q3

**Venue activity snapshot (2026-12-16 11:31 UTC, public API)**
- BTC-USD 24 h volume was 4.16 BTC (186,207 USD), and BTC-USDT 3.39 BTC (149,039 USD).
- Ticker best bid/ask was 43,947.0 / 43,979.6, a spread of 7.4 bp (computed).
- The order book returned 20 levels per side, all within 0.1% of mid, totalling 47,995 USD of bids and 54,868 USD of asks. The best bid holds 500 USD, the best ask 7,172 USD.
- [E, single snapshot] — [get_ticker](https://trade.cex.io/api/spot/rest-public/get_ticker); [get_order_book](https://trade.cex.io/api/spot/rest-public/get_order_book). This agrees with the roughly 3 BTC a day measured after 2026-11-21 in `microstructure_orderflow.md`.

**Incidents (from earlier notes, not re-verified this session)**
- In 2023 the FDIC told CEX.IO that its FDIC-insurance statements "appeared to be false and misleading". The current US Terms say funds are not FDIC-insured. [E for the letter, per earlier note] — `risk_sizing_growth.md` Q4 ([FDIC letter](https://www.fdic.gov/resources/regulations/laws/section-18a4-of-fdi-act/letters/2023-02-15-lutskeyvch-et-al.pdf))
- UK services paused in 2023 and resumed after the FCA registration. The dates in the sources conflict. [P] — `risk_sizing_growth.md` Q4
- No major exchange breach was recorded; one aggregator lists 0 hacks. A card partner's licence was reportedly revoked in Poland; this is unverified. [P/?] — `venue_execution.md` §1; `risk_sizing_growth.md` Q4
- No verifiable proof of reserves was found. `cex.io/proof-of-reserves` returned 404 in an earlier session. [P] — `deposits_custody_tax.md` Q3; `instruments_venues.md` §5

**Operational degradations measured in the bot's own data** (details in Q3): the pegged liquidity provider freezes or offsets for minutes to hours.
- 2026-10-29 21:52 to 2026-10-30 10:30: CEX.IO quoted a near-constant **+103.0 bp** above Bitstamp for about 3.5 hours and was frozen at round prices for long stretches.
- 2026-10-19: frozen for 322 minutes at 82,299.9 / 82,300.0 while Bitstamp rose up to 60 bp.
- 2026-05-16: frozen about 2 h at 78,375.0 / 78,379.6 with a gap up to +78 bp.
- 2025-10-10 crash: CEX.IO lagged Bitstamp by up to −175 bp for about 1.5 h.
- 2026-04-08/09: spread about 13 bp for about 34 h.
- 2026-11-21 and 2026-12-05: spread about 25-28 bp for several hours.
- [P, own data] — `a3_episodes.py`

### Inferences
- **The counterparty is the entity, not the brand.** A customer outside the US, UK, EU/EEA and Canada holds a claim on a St. Kitts and Nevis LLC. Its terms show no financial licence and no client-asset segregation clause. That makes the claim probably unsecured in an insolvency, so a recovery depends on the group's goodwill and on Nevis insolvency law. CEX.IO Corp (US) is the only entity whose terms promise segregation for the benefit of users, plus surety bonds. The owner should check, privately, which entity holds the account (R7).
- **The most likely adverse event for this account is a regulatory exit, not insolvency.** CEX.IO has already put one region (EU/EEA, 2026-07) into "withdrawal-only" mode and paused another (UK, 2023). Its terms let it restrict any service at any time. A forced exit gives notice and keeps withdrawals open, so it is survivable if the bot has a migration plan. A sudden insolvency is rarer and worse.
- **The 0% fee is contractually revocable.** Any plan that relies on CEX.IO's 0% fee, worth about 5 CAGR points per the charter, needs a re-measurement alarm (fee drift) and a fallback cost model.
- **The venue is thin**: about 4 BTC a day, 20 visible levels, and a single pegged liquidity provider. Liquidity can vanish faster than at a big venue, but at 13-100 USD per order the bot's own exit is not limited by depth. The risk is price quality (freezes and offsets), not size.

### Gaps
- No audited financials, capital or reserve figures, and no ownership structure beyond the founder's name.
- Whether CEX OVRS LLC holds any licence in St. Kitts and Nevis (for example with the Nevis financial regulator) was not checked: that host is not allowed. Keyword search of the Terms is not proof of absence.
- Whether CEX.IO offers an address-book lock or withdrawal time-lock in its UI was not confirmed. The Terms only mention "withdrawal whitelisting".
- CEX.IO's historical withdrawal-status changes: there is no archive, so they must be logged going forward (H4).
- No independent outage history (no status-page archive was reachable).

---

## Q2. Base rates of exchange failure, insolvency and hacks per year, by size tier; leading indicators seen before past failures

### Takeaway
Across all exchanges, crude closure rates are high: about 35-48% over a few years, or roughly 13% a year in 2018-2021. They fall steeply for old, fiat-trading exchanges with a public team: **about 2% a year in the best cell of the one study that splits them** (5 of 73, 2018Q1-2021Q1). CEX.IO sits in that cell on age, public founder, fiat pairs and coin count. It sits worse on volume (thin BTC-USD), offshore entity, no proof of reserves and the MiCA exit. A planning hazard of **1-5% a year for "closure or long freeze"**, with a loss given default of **50-100% plus years of delay**, is defensible but not precise [?]. Before past failures, the visible leading indicators were venue-specific, not market-wide:
- a run on the native token (FTX);
- a persistent price premium when USD could not be redeemed (Bitfinex);
- security breaches (13 times the odds of closing that quarter);
- withdrawal delays and halts.

A breach does not move the BTC price, so the market price will not warn the bot.

### Cited Findings
**Closure base rates**
- Moore, Christin and Szurdi (ACM TOIT 2018) studied 80 BTC exchanges founded 2010-2015:
  - 38 closed; 25 were breached, and 15 of those closed;
  - a breach meant 13 times the odds of closing in the same quarter;
  - each doubling of volume meant 12% lower odds of closing;
  - exchanges serving less popular fiat currencies were less likely to close.

  [E for the period] — [OpenAlex abstract, doi 10.1145/3155808](https://doi.org/10.1145/3155808). Customer outcomes for the 38 closures, as quoted in a later paper: 5 fully refunded, 5 partly refunded, 6 refunded nothing, 22 unknown. [P] — [Fantazzini and Calabrese, JRFM 2021 (MDPI full text)](https://www.mdpi.com/1911-8074/14/11/516)
- "Cryptocurrency Exchange Closure Revisited (Again)" (APWG eCrime 2022), 822 exchanges 2010-2022:
  - 40% shut down;
  - breaches were "associated with closure", but "the strongest effects are connected to how the exchange operates";
  - crypto-only exchanges face "approximately 60% greater odds of shutting down" than those that also trade fiat;
  - more coins means lower failure;
  - exchanges that permit US customers shut down faster.

  [E for the period, abstract only] — [doi 10.1109/ecrime57793.2022.10142141](https://doi.org/10.1109/ecrime57793.2022.10142141)
- Fantazzini and Calabrese (JRFM 2021) studied 144 exchanges active 2018Q1-2021Q1. **51 closed (about 35%); 93 stayed open.** Their tree splits:
  - public team and age over 2.5 years: 73 exchanges, 5 closed (7%);
  - public team and age under 2.5 years: 16 exchanges, 9 closed (56%);
  - no public team and more than 35 assets: 16 exchanges, 5 closed (31%);
  - no public team and fewer than 35 assets: 39 exchanges, 32 closed (82%).

  Cybersecurity grade, a public developer team, age and number of coins were the significant covariates. Out-of-sample AUCs were about 85-90%. [E, out-of-sample within the study] — [MDPI full text](https://www.mdpi.com/1911-8074/14/11/516)
  - **Annualised here** as 1 − (1 − closed/total)^(1/3.25): all exchanges **12.6%/yr**; public team and age over 2.5 years **2.2%/yr**; public team and age under 2.5 years 22.5%/yr; no public team and few assets 41%/yr. (My arithmetic; it assumes a constant hazard over the window, and survivors that started before 2018 bias it.) — `a4_tiers.py`
- Magomedov and Fantazzini (JRFM 2025) hand-collected **228 exchanges operating April 2011 to May 2024; "exactly one-third" closed.** Trading volume, exchange lifespan and cybersecurity scores were the strongest predictors (leave-one-out out-of-sample forecasts). [E for the period] — [MDPI full text](https://www.mdpi.com/1911-8074/18/2/48)
- A 2024 JIFMIM study of 845 exchanges found more defaults among exchanges that are centralised, located in countries with high transparency indices, offer fewer coins, charge high withdrawal fees and do not restrict US clients. [P, abstract only] — [doi 10.1016/j.intfin.2024.102093](https://doi.org/10.1016/j.intfin.2024.102093)
- A 2023 study (Blockchain Research and Applications) found volume, public staff information, lifetime and cybersecurity features to be the key predictors. It warns that the models "do not account for all sources of risk, e.g. potential fraud and mismanagement of client funds committed by the exchanges themselves". [P, abstract] — [doi 10.1016/j.bcra.2023.100131](https://doi.org/10.1016/j.bcra.2023.100131)
- The early-exchange base rate (Moore and Christin 2013: 18 of 40 closed, median life 381 days) is in earlier notes. [S] — `books_crypto.md`; `instruments_venues.md` §3

**By size tier**
- No source gives an annual failure rate for top-tier exchanges after 2020 (this gap is also in `instruments_venues.md`). The volume effect (−12% odds per doubling) is the only quantified size gradient. [E for 2010-2015] — [doi 10.1145/3155808](https://doi.org/10.1145/3155808)
- FTX, then a large exchange, failed in November 2022 "following a run sparked by concerns about its liquidity and solvency". Size did not protect it. [E, documented event] — [BIS Bulletin 69](https://www.bis.org/publications/bulletin-69-crypto-shocks-and-retail-losses.pdf)

**Hacks.** 2025 hacks exceeded 3.4 billion USD stolen, and Bybit was about 44% of that. Bybit survived its 1.4-1.5 billion USD hack through loans. [P, earlier notes] — `books_crypto.md`; `instruments_venues.md` §5

**Loss given default** (earlier notes)
- Mt. Gox: about 41.5% of BTC redistributed after about 11 years.
- FTX: 119% of petition-date USD claims, which is far less in BTC terms.
- Celsius: about 60-93%.
- Voyager: initial recovery 35.72%.

[P] — `instruments_venues.md` §3; `books_crypto.md`

**Leading indicators before past failures**
- **FTX.** On-chain analysis shows FTX "heavily relied on leveraging and misusing its native token, FTT". The Terra-Luna collapse was "the pivotal event that triggered a significant decrease in the exchange's liquidity". The crash was "actively accelerated" by Binance tweets. [P, abstract] — [Physica A 2023, doi 10.1016/j.physa.2023.129044](https://doi.org/10.1016/j.physa.2023.129044)
  - The FTT price "fell rapidly" during the run. [E] — [BIS Bulletin 69](https://www.bis.org/publications/bulletin-69-crypto-shocks-and-retail-losses.pdf)
  - Contagion spread across exchanges while "nearly all withdrawals were prohibited" at FTX, and assets showed a "flight to safety from less to more authoritative" ones. [P, abstract] — [FRL 2024, doi 10.1016/j.frl.2024.105747](https://doi.org/10.1016/j.frl.2024.105747)
- **Bitfinex (fiat redemption risk).** Using tick data from Bitfinex, Bitstamp, Coinbase and Kraken (2017-2021), about 80% of hours with measurable price dispersion involved Bitfinex. The authors "interpret the Bitfinex premium as a form of fiat redemption risk: when on-exchange USD balances cannot be redeemed with the same certainty as off-exchange dollars, BTC/USD quotes across venues no longer represent identical claims". [P, abstract] — [QFE 2026, doi 10.3934/qfe.2026024](https://doi.org/10.3934/qfe.2026024)
- **Breaches.** A breach meant 13 times the odds of closing that same quarter. [E] — [doi 10.1145/3155808](https://doi.org/10.1145/3155808). An event study finds breaches briefly break Tether's peg but have "no effect on the price of Bitcoin", and the effects weaken over time. [P, abstract] — [J. Financial Research 2026, doi 10.1111/jfir.70069](https://doi.org/10.1111/jfir.70069)
- **Mt. Gox.** After DDoS attacks, large trades on Mt. Gox "fell sharply" (2011-2013). [P] — [J. Cybersecurity 2017, doi 10.1093/cybsec/tyx012](https://doi.org/10.1093/cybsec/tyx012). The February 2014 withdrawal halt and the discount on Mt. Gox's BTC price that followed are [bg, unverified this session]: no numbers are given here.
- **QuadrigaCX.** A 2019 SSRN paper frames it as a "key man problem". Only the title was available. [?] — [doi 10.2139/ssrn.3329573](https://doi.org/10.2139/ssrn.3329573). Months of withdrawal delays before the 2019 shutdown are [bg, unverified].
- **Lenders (Celsius, Voyager).** The failures reveal "complex legal problems, particularly concerning the determination and allocation of customer rights in deposited crypto-assets". MiCAR requires safekeeping and segregation, but not for "lent" assets. [P] — [Capital Markets Law Journal 2023, doi 10.1093/cmlj/kmad019](https://doi.org/10.1093/cmlj/kmad019). Pure crypto custodians fall outside the main EU bank-resolution regimes. [P] — [International Insolvency Review 2023, doi 10.1002/iir.1521](https://doi.org/10.1002/iir.1521)
- **Normal cross-exchange discounts** (across exchange and currency pairs, including capital-control markets) have a half-life of about 1 day and a standard deviation of 3.9%. Exchanges without KYC deviate more from representative prices. [P] — [JIMF 2023, doi 10.1016/j.jimonfin.2023.102963](https://doi.org/10.1016/j.jimonfin.2023.102963); [Dallas Fed WP 293 (2016)](https://doi.org/10.24149/gwp293)
- **Proof of assets.** A 2025 study of proof-of-assets disclosures in 2022 estimates that exchanges "should maintain extra reserves of 6% to 14%" to withstand stress. [P, abstract] — [JIFMIM 2025, doi 10.1016/j.intfin.2025.102183](https://doi.org/10.1016/j.intfin.2025.102183). Proof of reserves shows assets, not solvency (earlier note). — `instruments_venues.md` §5

### Inferences
- **CEX.IO in the base-rate cells.**
  - Favourable: age 13 years (over 2.5), a named founder, fiat pairs (USD, EUR, GBP) and 734 pairs. This places it in the "public team, old" cell (about 2%/yr in 2018-2021) and on the favourable side of the fiat and coin-count effects (eCrime 2022).
  - Unfavourable: thin BTC-USD volume (the volume effect), an offshore serving entity with no segregation clause found, no proof of reserves, absence from the MiCA register and a regulatory exit from the EU/EEA.
  - The models explicitly miss fraud and misuse of client funds (BCRA 2023). FTX shows that misuse can sink a large, old-looking venue.
  - **My planning range is 1-5% a year for closure or a long freeze (over a month), central 2%, with LGD 50-100%.** That is an expected loss of about 0.4-4.3 USD a year on 85 USD and 5-50 USD on 1,000 USD (table in Q4). [?, a judgement built on [E] cells]
- **The two-legged signature.** When fiat cannot leave, the venue's BTC/USD trades at a premium; holders buy BTC to get out (Bitfinex, QFE 2026). When crypto cannot leave, the same logic predicts a discount. So the sign of a persistent gap tells which leg is stuck: premium for fiat, discount for crypto. [inference from QFE 2026's mechanism; the discount case rests on [bg]]
- **Lead time is short and venue-specific.** FTX went from public doubts to prohibited withdrawals within days [bg]. The broad BTC price does not react to breaches (JFR 2026). An alarm on the venue's own price gap, withdrawal status and notices is therefore the only useful early warning. It has to trigger an owner withdrawal within hours, not days.
- **Failure ≠ closure.** For a small account the realistic failure modes, in rough order of likelihood, are:
  1. a forced regional exit with a withdrawal-only period;
  2. an account-level hold (KYC review, a change of serving entity);
  3. an operational outage of hours;
  4. a hack absorbed by the venue;
  5. insolvency with partial recovery after years.

  Only 5 is a total loss. 1-3 need a migration path; 5 needs the money to be gone before it happens.

### Gaps
- No annual failure rate by volume tier after 2020. The 2.2%/yr figure is a single cell of a single study (73 exchanges, 5 events), so its confidence interval is wide. My rough Poisson 95% CI for 5 events gives about 0.7-5.1%/yr.
- No sourced timeline numbers for the Mt. Gox, QuadrigaCX or Celsius withdrawal halts this session (their primary hosts are not allowed).
- The JIFMIM 2024 paper's "high transparency countries default more" result runs against intuition. Only the abstract was read, so the mechanism is unknown.

---

## Q3. Market-data warning signs the bot can compute: gap to Bitstamp and Binance, spread widening, collapsing depth, stale quotes, withdrawal status

### Takeaway
In 801 days of CEX.IO bid/ask minutes there was **never** a persistent (24 h or more) premium or discount:
- the largest absolute 24-hour rolling median gap was 6.9 bp;
- the largest absolute daily median gap was 5.4 bp;
- the largest absolute 7-day median gap was 3.1 bp.

So a slow "solvency-signature" alarm at ±20-30 bp has **zero** historical false alarms and a margin of 4-5 times. Fast degradations are common. They are execution hazards, not solvency signals:
- stale quote for 15 minutes or more with a gap of 40 bp or more: about 5.5 a year;
- hourly median gap over 50 bp against both references: about 2.3 a year;
- hourly median spread over 25 bp for 3 hours or more: about 0.9 a year.

CEX.IO's candle feed had no internal holes, so missing candles cannot detect outages. API errors and the public withdrawal-status endpoint must be logged going forward.

### Cited Findings
All figures come from the bot's own public-market data (CEX.IO best bid/ask minute OHLC vs Bitstamp close, 2024-09-30 to 2026-12-09; 2.193 years) unless marked. [P: in-sample, one venue, no failure in sample] — `a2_alarms.py`, `a4_tiers.py`

**Normal state**

| Measure | p50 | p90 / p95 | p99 | p99.9 | max |
|---|---|---|---|---|---|
| Gap of CEX.IO mid to Bitstamp (bp, signed) | −0.02 | p95 +6.4, p5 −5.1 | +9.5 / p1 −9.4 | +20.4 | +168.9 / min −194.0 |
| Absolute gap to Bitstamp (bp) | 1.85 | 5.8 | 11.8 | 37.2 | 194.0 (p99.99 = 103.2) |
| Gap to Binance (USD-adjusted, bp) | −0.07 | p95 +7.2 | +11.0 | +22.0 | +616 (one Binance print outlier) |
| Binance vs Bitstamp (the references themselves, abs bp) | 1.23 | 3.9 | 9.4 | 16.4 | 563.5 |
| CEX.IO spread (bp) | 0.02 (one tick) | 7.2 | 9.2 | 14.7 | 39.8 |
| Daily-close gap (bp) | −0.08 | p95 +5.5, p5 −4.7 | +8.5 | — | +94.1 (2026-10-29 23:59) / min −25.9 |
| Daily median gap (bp) | −0.08 | — | +3.0 / p1 −1.9 | — | +5.4 / min −3.8 |
| 7-day median of daily medians (bp) | — | — | — | — | +3.07 / min −1.5 |

- Crossed minutes (ask < bid): 8. Locked minutes: 0.
- "Stale" minutes (bid and ask unchanged inside the minute and versus the prior close): 13.0% overall, rising from 0.1-1% in late 2024 to 22% (Q3 2025) and 32% (Q3 2026). In a one-tick book a quiet minute can look stale, so stale time alone is not an alarm.
- Stale runs: 7,085 of 5 minutes or more; 774 of 15 or more; 148 of 30 or more; 14 of 60 or more; 1 of 180 or more (322 minutes, 2026-10-19).
- Missing CEX.IO minutes: 1,440, all at the two edges of the download window (the first 285 minutes and the last 1,155). **No missing runs inside the sample.** The candle endpoint apparently fills minutes even when the book is frozen, so outages show up as staleness, not as holes. [P]

**Quarterly health trend (91-day blocks)**
- Median spread: 6.0 bp (Q4 2024) → 0.01 bp (H1 2025, one tick) → 0.3-4.0 bp (H2 2025) → 0.02-1.7 bp (2026).
- p99 of the absolute gap: 6-19 bp.
- Stale share: 0.1% → 32%.

**Alarm candidates and their false-alarm rates** (episodes are merged when less than 6 h apart, 24 h for the rolling-median alarms)

| Alarm (bot-computable) | Episodes in 2.19 y | False alarms per year | Notes |
|---|---|---|---|
| Hourly median abs(gap to Bitstamp) > 25 bp | 9 | 4.1 | |
| Same, against both Bitstamp and Binance with the same sign, > 25 / 50 / 100 bp | 7 / 5 / 0 | 3.2 / 2.3 / 0 | requiring both references removes single-reference glitches |
| Both references > 25 bp for ≥ 3 / 6 / 24 consecutive hours | 2 / 1 / 0 | 0.9 / 0.46 / 0 | the 6 h case is the 2026-10-30 +103 bp offset |
| Both references > 50 bp for ≥ 3 / 6 consecutive hours | 1 / 0 | 0.46 / 0 | |
| Hourly median spread > 10 bp (≥ 3 h) | 15 (5) | 6.8 (2.3) | longest: 34 h on 2026-04-08 |
| Hourly median spread > 25 bp (≥ 3 h) | 4 (2) | 1.8 (0.9) | both ≥ 3 h cases are after the arbitrageurs left (2026-11-21, 2026-12-05) |
| Hourly median spread > 50 bp | 0 | 0 | |
| 24 h rolling median gap > +10 bp or < −10 bp, and any wider threshold | 0 | 0 | max abs value 6.9 bp |
| Daily median abs(gap) > 10 / 20 / 30 bp | 0 days | 0 | max abs value 5.4 bp; 1 day exceeded 5 bp |
| 7-day median abs(gap) > 5 bp | 0 | 0 | max abs value 3.07 bp |
| Stale run ≥ 10 min with abs(gap) ≥ 25 bp inside the run | 48 runs | 21.9 | too noisy |
| Stale ≥ 15 min and abs(gap) ≥ 25 bp | 27 | 12.3 | all 27 before 2026-11-21, 0 after (only 18 days after) |
| **Stale ≥ 15 min and abs(gap) ≥ 40 bp** | **12** | **5.5** | 2025-11-10, 2026-02-06, 02-11, 05-04, 05-16, 10-19, and 6 runs on 10-29/30 |
| Stale ≥ 30 min and abs(gap) ≥ 50 bp | 8 | 3.7 | |
| ≥ 30 of 60 minutes missing in an hour | 2 (edges only) | ≈0 | cannot detect outages in this feed |
| ≥ 30 stale minutes in an hour | 244 | 111 | useless alone |

**Episode anatomy** (minute data, `a3_episodes.py`)
- 2026-10-30 00:00-03:30: CEX.IO mid sat at +98 to +105 bp over Bitstamp (exactly +103.0 bp at 5 of the 8 half-hour samples) while moving with it. This is a mis-set peg offset, not a freeze. From 08:00 to 10:00 it froze at 78,225.0 / 78,225.1 while Bitstamp fell (gap +29 to +94 bp), then snapped back at 10:30 with a 5.3 bp spread.
- 2026-10-19 03:00-08:00: frozen at 82,299.9 / 82,300.0, gap −16 to −60 bp, released at 08:30.
- 2025-10-10 21:20-22:50: during the crash CEX.IO was 37-175 bp **below** Bitstamp. The Binance USDT price was below Bitstamp too at 21:20 (104,384 vs 109,976). The references disagreed, so a "both references, same sign" rule correctly stays quiet part of the time.
- 2026-11-21 07:00-11:30: the spread widened to 25-29 bp; the mid tracked Bitstamp within about 15 bp.

**Withdrawal status** is public and per chain (Q1). Only one snapshot exists, so its false-alarm rate is unknown. [E for the existence of the data; ? for its behaviour]

**Other public status sources**
- Kraken's `SystemStatus` returns `online`, `maintenance`, `cancel_only` or `post_only`, plus `upcoming_maintenance` within 72 h and emergency advisories. [E] — [Kraken API docs](https://docs.kraken.com/api/docs/rest-api/get-system-status)
- Bitstamp's `trading-pairs-info` returns `trading: Enabled` per pair. [E] — [Bitstamp API](https://www.bitstamp.net/api/v2/trading-pairs-info/)
- No CEX.IO status endpoint was found apart from per-chain processing info. [P]

### Inferences
- **Two alarm families, two purposes.**
  - (a) *Execution degradation* (fast, frequent): stale quotes plus a gap, an offset peg, a wide spread. These must block trading **against** CEX.IO's quote and block marking from it. They must not trigger withdrawals. Expect about 5-7 alarms a year combined, each lasting minutes to hours.
  - (b) *Solvency or redemption signature* (slow, rare): a persistent premium or discount (daily or 7-day median), changes in withdrawal status, official notices. Zero historical false alarms means even modest thresholds (±20 bp on the daily median) are safe to run.
- **Why the slow alarm may fire late.** CEX.IO's price is anchored by a pegged liquidity provider that copies Bitstamp/Binance. If that provider is affiliated with the venue, it may keep quoting the peg after withdrawals stop, so the gap opens only when it pulls out. That is why withdrawal status and notices must be in the same ladder. [inference; the provider's ownership is unknown]
- **The daily close is not safe from degradation.** On 2026-10-29 the 23:59 CEX.IO mid was +94 bp above Bitstamp. A daily core that executes or marks at 00:00 UTC from CEX.IO's quote would have paid or mis-marked about 1%. This supports the stale-quote and collar rules (`microstructure_orderflow-R4/R5`). H2 here calibrates them.
- **The two-reference rule matters.** Binance itself diverged from Bitstamp by up to 563 bp (one print) and by 72 bp at the p99.99 of the absolute gap. Requiring both references with the same sign cut the 25 bp hourly alarm from 9 to 7 episodes and the 50 bp alarm from 7 to 5.
- **Depth collapse cannot be backtested here.** The local data has no depth. The live snapshot (20 levels, about 48-55 kUSD within 0.1%) is the baseline. Forward logging of `get_order_book` totals is needed. A "depth within 0.5% < 5 kUSD for ≥ 6 h" rule is a candidate with an unknown false-alarm rate.

### Gaps
- No order-book depth history and no CEX.IO API error or latency history were available here (the bot's own logs are in `state/`, which this research does not open).
- No failed-venue price data (Mt. Gox 2014, FTX 2022, Bitfinex 2017-2018) on the allowed hosts, so the slow alarm's **detection** power cannot be measured, only its false-alarm rate.
- Whether the post-2026-11-21 regime (0 stale-plus-gap runs in 18 days) lasts is unknown.

---

## Q4. Contingency: backup venue for a small account, migration steps, whitelisted withdrawal addresses, maximum balance on one venue

### Takeaway
Because the Spot API cannot withdraw, every exit is a manual action by the owner, so the plan is mostly preparation.
- **Before any incident:** pre-verify one backup venue (warm standby), whitelist the owner's own wallet and the backup venue's deposit address, and rehearse one small withdrawal a year.
- **Cheapest exit paths:** BTC at 0.000075 BTC (about 3.3-3.6 USD); USD → USDC/USDT (minimum 15) → Solana or Polygon at 1 USD.
- **Venue cap:** with the live fee, sweeping excess off-venue pays above about **140-710 USD of excess** (hazard 1-5%, LGD 50-100%). At 85 USD nothing should be swept. From about 1,000 USD a second venue running a copy of the core is the better form of diversification, because the core needs its capital on the venue.

### Cited Findings
**Backup-venue facts checked this session** (eligibility depends on the owner's jurisdiction, which is unknown)
- **Kraken:** BTC deposit minimum 0.0001 BTC and trade minimum 0.00006 BTC (support page "Last updated: December 15, 2026"). [E] — [Kraken deposit and trade minimums](https://support.kraken.com/hc/en-us/articles/205893708-Minimum-order-size-volume-for-trading). Kraken publishes a proof of reserves (BTC 103.2% at the 2026-09-30 snapshot, earlier note) and a public `SystemStatus` API. [E] — `deposits_custody_tax.md` Q3; [Kraken API docs](https://docs.kraken.com/api/docs/rest-api/get-system-status)
- **Bitstamp:** BTC/USD, BTC/EUR and BTC/USDC minimum order is 10 units of the quote currency, with trading and market orders enabled. [E] — [Bitstamp trading-pairs-info](https://www.bitstamp.net/api/v2/trading-pairs-info/)
- Kraken and Coinbase are regulated alternatives with higher taker fees than CEX.IO's published 0.25% (earlier note, third-party fee figures). [P] — `venue_execution.md` §2
- Perp venues for a short leg (Kraken Futures, Hyperliquid, OKX, Deribit) are covered in `short_leg_small_venue.md` and `instruments_venues.md`. Not repeated here.

**Exit routes on CEX.IO (live, 2026-12-16)**
- BTC withdrawal fee 0.000075 BTC, minimum 0.00015 BTC.
- USDT/USDC withdrawal 1 USD on Solana, Polygon, Avalanche and others; 3 USD on Ethereum; minimum 10.
- USDT-USD and USDC-USD pairs exist, minimum 15.

  [E] — [get_processing_info](https://trade.cex.io/api/spot/rest-public/get_processing_info); [get_pairs_info](https://trade.cex.io/api/spot/rest-public/get_pairs_info)
- Bank withdrawal: 0.3% + 25 USD (earlier note, third-party, unverified). [P] — `venue_execution.md`
- New customers are limited to 1,000 USD a day and 3,000 USD a month for their first 3 months. [E] — [CEX.IO fee schedule](https://cex.io/fee-schedule)
- The Terms require withdrawals to the user's own, "previously verified or whitelisted" destinations, and allow "holding periods". [E] — [CEX.IO Terms](https://cex.io/legal/terms)

**Expected loss and sweep break-even** (arithmetic, `a4_tiers.py`). Fee = 0.000075 BTC × 47,437.64 = **3.56 USD** (at the 2026-12-16 ticker price of about 43,980 it is 3.30 USD). Sweeping an excess E for a year pays when p × LGD × E > fee.

| Annual hazard p | LGD | EL at 85 USD | EL at 250 USD | EL at 1,000 USD | Sweep pays above an excess of |
|---|---|---|---|---|---|
| 1% | 50% | 0.42 | 1.25 | 5.0 | 712 USD |
| 1% | 100% | 0.85 | 2.50 | 10.0 | 356 USD |
| 2% | 50% | 0.85 | 2.50 | 10.0 | 356 USD |
| 2% | 100% | 1.70 | 5.00 | 20.0 | 178 USD |
| 5% | 50% | 2.12 | 6.25 | 25.0 | 142 USD |
| 5% | 100% | 4.25 | 12.5 | 50.0 | 71 USD |
| 10% | 100% | 8.50 | 25.0 | 100.0 | 36 USD |

This **replaces** the break-even range in `deposits_custody_tax.md` Q3 (237-4,739 USD), which used a 0.0005 BTC documentation-example fee (23.7 USD). With the live fee the break-even falls by a factor of about 6.7.

### Inferences
- **A contingency plan for this bot** (owner actions are marked, because the API cannot withdraw):
  1. **Warm standby (once).** The owner opens and verifies one backup account where eligible; Kraken and Bitstamp are the checked candidates. Turn on 2FA. Create Read-only and Trade-only keys and store them like the CEX.IO keys. Record the backup venue's BTC and USDC (Solana) deposit addresses. Add them, plus the owner's self-custody address, to CEX.IO's withdrawal whitelist if the UI offers one. Note the new-customer limits and the length of KYC, so verification never has to start during a crisis.
  2. **Annual fire drill (owner, about 4-8 USD).** Withdraw the minimum BTC (0.00015) or 10 USDC from CEX.IO to the backup venue, and log the time to arrive and any travel-rule or KYC friction. This proves the path works and measures exit latency. The bot reminds the owner and records the result.
  3. **Bot side.** Keep the core code venue-agnostic: an exchange adapter, minimum-lot handling (0.00006 BTC at Kraken vs 0.00026 BTC at CEX.IO), and fee parameters. Then "migrate" means: point the adapter at the backup, run paper or shadow mode for a set number of days, then go live under the 24 h governance rule.
  4. **On an L2 alarm (Q5).** The bot freezes new deposits and new buys, alerts the owner in Hebrew, and shows the exit checklist with current fees. If the core is in USD, it may propose (not execute without approval) converting USD to USDC for a cheap withdrawal.
  5. **On L3.** The owner withdraws everything to the pre-whitelisted destinations: BTC as BTC, USD via USDC/USDT. The bot stops trading CEX.IO and waits for migration.
- **Maximum balance on one venue.**
  - The core needs its whole capital on the venue (spot exposure up to 100%), so "sweeping" conflicts with the strategy. The practical rule is a **per-venue cap equal to the amount the owner accepts losing** (as in `deposits_custody_tax-R6`), plus an L2/L3 exit.
  - With the live fee, sweeping or splitting is not worth it at 85 USD: the expected loss is 0.4-4 USD a year, and one round trip costs about 7 USD.
  - At 250 USD it is marginal.
  - From about 1,000 USD, the expected loss is 5-50 USD a year, against 3.6 USD for one withdrawal. A **second venue running the same core with half the capital** halves the venue loss and costs one-off verification plus somewhat higher fees. With 0.00026 BTC lots (about 11-12 USD), 500 USD per venue still allows about 2% granularity. H3 makes this a pre-registrable Monte Carlo.
- **Keep the claim simple.** On CEX.IO, do not hold balances in Earn, custodial staking or Margin collateral beyond what the strategy needs. They add lock-up clauses (cl. 12.6) and extra counterparty layers. This is consistent with `instruments_venues-R6`.

### Gaps
- The owner's eligibility for Kraken, Bitstamp or any other venue is unknown and must stay out of the public repository.
- Whether CEX.IO's UI supports a locked address book, and how long a newly whitelisted address is held, was not confirmed.
- Real deposit fees and times at the backup venue (bank, card, crypto) were not checked.
- Lightning withdrawals: no Lightning chain is listed in `get_processing_info` (consistent with `instruments_venues.md`).

---

## Q5. Concrete alarms with thresholds the bot can implement, and their expected false-alarm rate from the recorded CEX.IO data

### Takeaway
A three-level ladder, built from public data the bot already has or can poll without keys. Its in-sample false-alarm rates are low:
- **L1 (execution guard):** about 5-7 a year, minutes to hours each.
- **L2 (venue stress):** about 0 a year from market data. Rates for withdrawal status and notices are unknown and need forward logging.
- **L3 (suspected failure):** 0.

None of these can be validated for detection, because CEX.IO never failed in the sample. They are insurance rules whose cost is the false-alarm rate. That cost is measurable, and it is small.

### Cited Findings
False-alarm rates come from Q3 (`a2_alarms.py`, `a4_tiers.py`, 2024-09-30 to 2026-12-09). [P: in-sample, regime-dependent] Proposed ladder (the thresholds are pre-set here; they were not tuned on outcomes, because there are none):

| Level | Rule (all gaps against a composite of Bitstamp and USD-adjusted Binance, same sign on both) | Action | In-sample false alarms |
|---|---|---|---|
| L1a stale-gap | CEX.IO bid and ask unchanged for ≥ 15 min **and** abs(gap) ≥ 40 bp | No trading against the CEX.IO quote, no new resting orders, no marking or P&L or risk triggers from the CEX.IO mid; a decided core trade waits for the guard to clear or uses a limit IOC at the reference ± normal basis | 12 runs = **5.5/yr** |
| L1b offset | Hourly median abs(gap) > 50 bp | Same as L1a | 5 episodes = **2.3/yr** (they overlap L1a) |
| L1c spread | Hourly median spread > 25 bp for ≥ 3 h | Taker trades only within the collar; log a venue-quality incident | 2 = **0.9/yr** |
| L2a persistent gap | **Daily median gap > +20 bp or < −20 bp** (premium means fiat stuck, discount means crypto stuck), or abs(gap) > 50 bp for ≥ 6 consecutive hours | Freeze new deposits and new buys; Hebrew alert to the owner with the exit checklist; begin daily owner check-ins | **0** (max abs daily median 5.4 bp; the 6 h rule never fired; the 25 bp/6 h variant fired once, on 2026-10-30) |
| L2b withdrawal status | `get_processing_info`: BTC/`bitcoin`, or USDC and USDT on the cheap chains, switches from `enabled` to `disabled` for > 6 h without an announced maintenance | Same as L2a | unknown: start logging now (H4) |
| L2c notice | A change in the Terms or Privacy "Last update" line, a change of serving entity, a regulatory exit or a "withdrawal-only" notice | Owner reads it; if the account is affected, the bot enters L2 | unknown; for scale, one of the entity documents changed 2026-06-29 and a Privacy Policy section 2026-09-24 |
| L2d fee drift | Measured fee rises above 0% (the Terms of at least one of the venue's entities make zero-fee pricing revocable) | Re-run the cost model; alert | — |
| L3 suspected failure | L2a **and** L2b for ≥ 24 h, or an official suspension or wind-down notice, or BTC-USD delisted from `get_pairs_info` | Stop trading CEX.IO; the owner withdraws everything to whitelisted destinations; migration procedure | **0** |

- The two-reference requirement and the stale definition are those in Q3. The L1 rules generalise `microstructure_orderflow-R5` and `patents_formal-H1` with calibrated thresholds. [P]
- Kraken's `SystemStatus` and Bitstamp's `trading-pairs-info` give the backup venue's status for the same dashboard. [E] — [Kraken API](https://docs.kraken.com/api/docs/rest-api/get-system-status); [Bitstamp API](https://www.bitstamp.net/api/v2/trading-pairs-info/)

### Inferences
- **The cost of the ladder is small and measurable.**
  - L1 blocks trading for a few hours about 5-7 times a year. For a daily core, the cost is a delay on the rare decision days that coincide with an alarm; H2 measures it.
  - L2 never fired on market data in 2.2 years. An L2 false alarm costs a paused deposit and an owner check, not money.
  - The benefit only shows up on a failure day: up to 100% of the venue balance.
- **Sensitivity is unknown and probably late.** A solvency event that keeps the peg intact would show only in withdrawal status and notices (L2b/L2c). That is why L2 is an OR of several channels and L3 an AND.
- **"Must not be done":**
  - Do not trigger a market sale on L2. Selling BTC for USD on a distressed venue converts one claim into another and adds price risk.
  - Do not let L1 alarms escalate to L2 just by repeating.

### Gaps
- Forward data is needed for false-alarm rates on withdrawal status, depth, API errors and latency. 90 days gives a first estimate.
- No historical failure exists to measure true-positive lead time; analogue data from failed venues is not on the allowed hosts.

---

## Candidate hypotheses

| id | idea | sources | evidence | what it requires | testable now (yes/no) | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| venue_counterparty_risk-H1 | **Slow solvency-signature alarm** (L2a): a daily median CEX.IO-vs-composite gap beyond ±20 bp, or abs(gap) > 50 bp for ≥ 6 consecutive hours, has a false-alarm rate ≤ 0.5/yr. A premium flags a fiat-leg problem, a discount a crypto-leg problem. | QFE 2026 (Bitfinex premium = fiat redemption risk); Moore et al. 2018; own data (max abs daily median 5.4 bp) | P (0 false alarms in 801 days, in-sample) | none (public data); forward logging on the owner's PC | yes (false alarms); no (detection) | **Data:** (a) the 801 days here (descriptive, already done: 0 alarms); (b) forward from 2026-12-16, CEX.IO bid/ask + Bitstamp + Binance minutes. **Metric:** false alarms per year; time-to-alarm on any future CEX.IO incident. **Benchmark:** no alarm (the status quo). **Pass:** ≤ 0.5 false alarms/yr over the first 180 forward days with thresholds frozen now; any true incident is logged with lead time against the first public notice. Thresholds may not be changed after a look. |
| venue_counterparty_risk-H2 | **Calibrated stale-gap execution guard** (L1a/L1b) reduces V7ns execution cost against the Bitstamp reference on decision days. Delaying a core trade while CEX.IO is stale-and-off (≥ 15 min, abs(gap) ≥ 40 bp) or offset (hourly abs(gap) > 50 bp) beats immediate execution. | microstructure_orderflow-R5/H4; own episodes (2026-10-29 close at +94 bp) | P | none | yes | **Data:** V7ns daily target changes 2024-10-01 to 2026-12-09, from the frozen engine on Bitstamp; CEX.IO bid/ask minutes. **Metric:** execution price vs the Bitstamp close at the decision minute (bp, signed by side), with the guard (wait until clear, cap 6 h, then limit IOC at reference ± 10 bp) vs without. **Benchmark:** immediate execution at the CEX.IO quote. **Pass:** mean cost improvement ≥ 1 bp per trade with a day-block bootstrap CI excluding 0 and no single month worse by > 5 bp; report the value in CAGR points (expected < 0.2). One counted trial. |
| venue_counterparty_risk-H3 | **Venue diversification at size:** with an annual venue hazard p ∈ {1, 2, 5}% and LGD ∈ {50, 100}%, splitting the core across two venues (half each; the second venue at 0.10-0.26% taker and 0.00006 BTC lots) improves the 5% CVaR of 10-year terminal wealth at 1,000 USD by ≥ 10% at a cost of ≤ 0.5 CAGR points, while at 85 USD it does not pay. | JRFM 2021 (2.2%/yr cell); MCS 2018 refund outcomes; LGD figures (instruments_venues §3); live fees here | P (inputs), ? (outcome) | none to simulate; owner eligibility for a second venue to act | yes (simulation) | **Data:** V7ns daily returns 2014-2025 (block bootstrap), Poisson venue failures with the (p, LGD) grid, independent across venues, fees and lot rounding per venue. **Metric:** median and 5%-CVaR terminal wealth, P(loss > 50% of the account), CAGR. **Benchmark:** single venue (CEX.IO, 0% fee). **Pass:** the split improves CVaR5 by ≥ 10% with ΔCAGR ≥ −0.5 pt at 1,000 USD in ≥ 4 of 6 (p, LGD) cells; the result is reported for 85/250/1,000 USD. A pass licenses a recommendation, not live trading. |
| venue_counterparty_risk-H4 | **Withdrawal-status telemetry is quiet enough to alarm on:** BTC/`bitcoin` and USDC/USDT cheap-chain entries in `get_processing_info` are `disabled` for > 6 h less than once per 90 days outside announced maintenance. | CEX.IO public API (snapshot: all enabled); Terms cl. 2.5/10.2 | ? | forward data (hourly poll, no keys) | no | **Data:** an hourly poll for 90 days, logging every chain's deposit and withdrawal status and fee. **Metric:** count and duration of disabled spells for the watched chains; fee changes. **Benchmark:** none (a base-rate measurement). **Pass (alarm usable):** ≤ 1 unannounced spell > 6 h in 90 days; otherwise raise the duration threshold, chosen once on the 90 days and frozen before the next 90. |
| venue_counterparty_risk-H5 | **Venue-decline index:** a monthly composite of CEX.IO 24 h volume, median spread, stale share with ref-move, and depth within 0.5% flags structural decline (the 2026-11-21 regime). A ≥ 2σ deterioration for 2 months precedes further deterioration more often than chance. | MCS 2018 (volume predicts closure); JRFM 2025 (volume, lifespan); own quarterly trend (stale share 0.1% → 32%) | ? | forward data (volume, depth); bid/ask history exists | partly (spread and staleness from 2024-09) | **Data:** bid/ask minutes 2024-09→ (spread, stale, gap), plus forward `get_ticker` volume and `get_order_book` depth. **Metric:** month-on-month persistence of index deteriorations (transition probability). **Benchmark:** a random-walk index (shuffled months). **Pass:** P(deterioration continues | ≥ 2σ deterioration) ≥ 0.7 against ≤ 0.5 under shuffling, over ≥ 12 forward months. Used for owner information and the venue cap only, never for trading signals. |

## Recommendations

| id | idea | area | what it needs from the owner |
|---|---|---|---|
| venue_counterparty_risk-R1 | **A three-level venue-alarm ladder** (Q5) as a rule-bot: L1 execution guard (stale ≥ 15 min and abs(gap) ≥ 40 bp; hourly abs(gap) > 50 bp; spread > 25 bp for ≥ 3 h; about 5-7/yr); L2 venue stress (daily median gap beyond ±20 bp or > 50 bp for ≥ 6 h; withdrawal status disabled > 6 h; Terms, entity or exit notice; fee drift; 0/yr on market data); L3 suspected failure (L2 market AND withdrawal disabled ≥ 24 h, or an official suspension). L1 blocks trading against the CEX.IO quote; L2 freezes deposits and new buys and alerts in Hebrew; L3 stops trading and asks for withdrawal. Never sell on L2/L3 just because of the alarm. | safety / monitoring / rule enforcement | Approve the ladder and its frozen thresholds; agree to act on L3 within hours. |
| venue_counterparty_risk-R2 | **Keyless public venue monitor** on the PC: hourly `get_processing_info` (watched chains' status and fees), daily `get_pairs_info` (BTC-USD present, minimums), `get_ticker` (24 h volume), `get_order_book` (depth totals), a weekly hash of the "Last update" lines of cex.io/legal/terms and /legal/privacy; Kraken `SystemStatus` and Bitstamp `trading-pairs-info` for the backup venue. Log everything (feeds H1, H4, H5). | data / monitoring | None (public endpoints). |
| venue_counterparty_risk-R3 | **Warm-standby backup venue:** pre-verify one backup account (checked candidates: Kraken, trade minimum 0.00006 BTC, PoR published; Bitstamp, minimum 10 USD), 2FA, Read-only and Trade-only keys, deposit addresses recorded privately; make the bot's exchange adapter venue-agnostic (lot sizes, fees) so migration is configuration plus shadow days. | contingency / architecture | Choose the backup venue according to their own eligibility (kept private); complete KYC; create the keys. |
| venue_counterparty_risk-R4 | **Withdrawal policy and annual fire drill:** whitelist the owner's self-custody address and the backup venue's addresses on CEX.IO (if the UI offers it); cheapest exits are BTC (0.000075 BTC) and USD→USDC/USDT (minimum 15) → Solana/Polygon (1 USD); avoid the bank route (reported 0.3% + 25 USD). Once a year withdraw the minimum (0.00015 BTC or 10 USDC) to the backup venue and log the time and friction. | contingency / custody | Set up the whitelist; do the yearly drill (about 4-8 USD in fees). |
| venue_counterparty_risk-R5 | **Venue cap with live fees:** per-venue cap = the amount the owner accepts losing. Planning hazard 1-5%/yr, LGD 50-100%. With the live 0.000075 BTC fee the sweep or split break-even is about 140-710 USD of excess (replacing the 237-4,739 USD table in deposits_custody_tax). At 85 USD: no sweep. From about 1,000 USD: prefer a second venue running the same core (H3) over sweeping, since the core needs its capital on the venue. Freeze new deposits on L2. | money rules / custody | Set the cap; decide on a second venue at about 1,000 USD. |
| venue_counterparty_risk-R6 | **Know your counterparty (private record):** the owner checks in the account which CEX.IO entity serves them (Corp-US with segregation and surety bonds; OVRS-St. Kitts with no segregation clause found; Europe S.L. withdrawal-only; Markets UK with an AML registration; Axira-Canada) and records it privately. Re-check quarterly. Treat any entity-change email as L2c. | safety / compliance | Read the account's legal entity; keep it out of the public repository. |
| venue_counterparty_risk-R7 | **Fee-drift guard:** the Terms of at least one of the venue's entities make zero-fee pricing "temporary, conditional and revocable". Keep the measured-fee check per fill; if it rises above 0%, alert and re-run the cost model (charter: 0% is worth about 5 CAGR points versus 0.25%). | money rules / measurement | None. |
| venue_counterparty_risk-R8 | **Venue-incident log and health scorecard:** record the degradations found here (2025-10-10 −175 bp lag; 2026-04-08 34 h wide spread; 2026-05-16 and 2026-10-19 freezes; 2026-10-29/30 +103 bp offset and +94 bp daily close; 2026-11-21 and 2026-12-05 spread regime) and every future L1/L2 event, with the 91-day trend (spread, abs-gap p99, stale share). Report it monthly in the bot's goal scorecard as the "venue reliability" item. | learning / reporting | None. |
| venue_counterparty_risk-R9 | **No extra products on CEX.IO:** no Earn, custodial staking or margin collateral beyond what an approved strategy needs. They add lock-up clauses (Terms cl. 12.6) and counterparty layers for negligible yield. | safety / custody | Agree not to park idle funds in CEX.IO products. |
