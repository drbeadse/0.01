# Calendar, intraday, weekday, weekend, session and event seasonality in bitcoin

Scope and method (2026-12-16). This is one domain of the "learn the whole field" sweep (charter: `00_charter.md`). It builds on `research_notes/נתונים ומקורות לבוט ביטקוין/macro_sentiment_calendar_evidence.md` and does not repeat it. The new material here is post-2022 academic work, the ETF-era structure, expiry and funding-time studies, halving event studies, and intraday micro-periodicity.

**Access limit.** WebFetch could not resolve arxiv.org, link.springer.com, pmc.ncbi.nlm.nih.gov, quantpedia.com, paperswithbacktest.com or ledgerjournal.org from this session. All external figures therefore come from search-engine abstracts and summaries, not from the paper tables. Treat every number as abstract-level unless it says otherwise. For any hypothesis that moves to PREREG, the exact coefficients should be checked against the full texts on the user's PC.

**What the bot already knows (local files, read-only).** This is so the report writer does not count it as new:
- `app/events.py` holds the event-volatility clock R23 (mean absolute hourly move from 2022, against all other hours):
  - weekend ×0.60 (t −40)
  - US cash open, 13:00-15:00 UTC on weekdays, ×1.77 (t 20.6)
  - Fed decision hours ×2.79 (t 5.5, 78 hours)
  - the hour after a funding time, the monthly expiry day and month edges show no effect (×0.97 to ×1.02)
- `research_V0.06/RESULTS.md` Test 6: "tomorrow is a weekend day" and "tomorrow is Monday" passed as HAR additions (t 10.36/4.37 and 5.74/3.62, before the vault and in it). They are now `mag_1d_cal`, weight 0.
- `app/macro.py` has typed FOMC dates for 2016-2027 and CPI release dates from 2016. NFP dates are not there.
- `event_guard` exists with default `on: false`.
- `research_V0.05/RESULTS.md`: "smart entry" for V7 (a limit below the decision price, on 137 target changes) cost 6-66 bp more than a limit at the decision price, because V7 buys into strength.

Grades follow charter §6: **[E]** out-of-sample or replicated; **[P]** partial, in-sample or a single source; **[N]** tested and failed; **[?]** lore with no evidence. IS = in-sample, OOS = out-of-sample.

---

## Q1. Intraday and weekday return/volatility patterns: which survive out of sample and after 2020?

### Takeaway
**Volatility, volume and liquidity periodicity** (hour of day, day of week, within the hour) is robust. It is replicated across venues, pairs and years, it has strengthened in the ETF era, and it is now organised around US cash hours [E]. **Return seasonality** (a best hour, Monday, sessions) is weak and unstable across samples, and it flips sign across periods. No hour-of-day or day-of-week *return* rule was found with independent post-publication OOS evidence after costs. Two micro-effects claim in-paper OOS support: turn-of-the-candle, and intraday time-series momentum on five exchanges including CEX.IO. Both are worth a few basis points at most.

### Cited Findings
**Return seasonality, hour of day**
- Baur, Cahill, Godfrey & Liu (FRL 2019; more than 15M observations, 7 exchanges): time-of-day, day-of-week and month-of-year effects in returns and volume are time-varying, with "no consistent or persistent patterns". **[N] for persistent return effects.** — [IDEAS](https://ideas.repec.org/a/eee/finlet/v31y2019icp78-92.html)
- Padysak & Vojtko, "Seasonality, Trend-following, and Mean Reversion in Bitcoin" (SSRN 4081000; Gemini hourly, Oct 2015 to Feb 2022):
  - The strongest returns fall between 21:00 and 23:00 UTC.
  - The weakest hours are 03:00 and 04:00 UTC, and no hour is significantly negative.
  - The proposed rule is to buy at 21:00 and sell at 23:00 UTC.
  - IS, one venue. **[P]**
  - Sources: [ResearchGate](https://www.researchgate.net/publication/367721906_Seasonality_Trend-following_and_Mean_reversion_in_Bitcoin); [Quantpedia](https://quantpedia.com/are-there-seasonal-intraday-or-overnight-anomalies-in-bitcoin/)
- A follow-up by the same group, Vojtko & Javorská ("The Seasonality of Bitcoin", IJCCR 3(2) 2023, pp. 26-35), again finds the most sizeable and significant returns between 21:00 and 23:00 UTC. This is a same-author extension, not an independent replication. **[P]** — [Svedberg Open PDF](https://www.svedbergopen.com/files/1706875198_(2)_IJCCR202314071414SK_(p_26-35).pdf); [Quantpedia](https://quantpedia.com/the-seasonality-of-bitcoin/)
- A third-party TradingView script of the 21-23 UTC rule claims 33% annualized return, 20.93% volatility and a −22.45% maximum drawdown. It is the script author's backtest, with unknown costs and sample, and the paper's own Sharpe was not found. **[?]** — [TradingView](https://www.tradingview.com/script/IzFZxayj/); [search summary of paper listings](https://blog.paperswithbacktest.com/p/bitcoin-never-sleeps-exploiting-seasonality)
- Eross, McGroarty, Urquhart & Wolfe (RIBAF 2019, Bitstamp 5-minute data): intraday returns fall from about 16:00 to midnight. IS. **[P]**. Note the conflict with the 21-23 UTC "best window" above. — [Southampton eprint](https://eprints.soton.ac.uk/429352/)
- Brauneis, Mestel & Theissen, "The crypto world trades at tea time" (Review of Quantitative Finance and Accounting 64(1), 2025, pp. 275-304; 1,940 pairs on 38 exchanges):
  - Returns are lowest in the early UTC morning and highest in the early afternoon and evening.
  - Volatility, volume, transaction counts and illiquidity share similar intraday patterns across venues, time zones and pairs.
  - A snippet suggests return patterns are *less* similar across reliable venues than the activity measures.
  - **[E] for activity patterns; [P] for returns.**
  - Sources: [Springer](https://link.springer.com/article/10.1007/s11156-024-01304-1); [SSRN](https://dx.doi.org/10.2139/ssrn.4347853); [Mannheim PDF](https://madoc.bib.uni-mannheim.de/72942/1/s11156-024-01304-1.pdf)
- A December 2026 arXiv preprint reports that BTC's 24-hour-ahead direction has no usable intraday seasonality. It is a prediction-model paper, seen at abstract level only. **[P]** — [arXiv 2612.18797](https://arxiv.org/html/2612.18797v1)

**Sessions (Asia, Europe, US) in the ETF era**
- An Aalto University thesis ("Crypto never sleeps, but humans do"; BTC/USDT, 2017-2026):
  - There is a significant Asian-session overnight premium over the full sample, and none for Europe or the US.
  - After the US spot ETFs launched, the Asian premium lost significance and the US overnight premium rose.
  - A simulated Asia-session strategy **underperformed buy-and-hold after standard retail fees**.
  - Student thesis. **[P]**
  - Source: [Aaltodoc](https://aaltodoc.aalto.fi/items/e4962f5a-045a-4131-b329-cc27926f6c4f)
- Kaiko research, relayed second-hand, finds US-session returns beat APAC and London from Jan 2023 to Dec 2025. The original Kaiko note was not reached. **[P]** — [Printhereum](https://printhereum.com/only-the-us-market-is-buying-bitcoin-while-the-foreign-smart-money-keeps-taking-profit/); [Techbuddies](https://www.techbuddies.io/2026/03/04/why-u-s-buyers-are-propping-up-bitcoin-while-international-smart-money-takes-profit/)
- Two counter-anecdotes:
  - In late 2025, US hours drove the steepest losses while Asia logged most of the gains. — [CryptoRank](https://cryptorank.io/news/feed/41513-bitcoin-selling-hits-us-hours-as-capitulation-spikes-to-record)
  - In a ~31% rally in 2026, Velo's 8-hour split gave APAC ~13%, the US ~11.5% and Europe ~6.5%. — [CoinTurk](https://en.coin-turk.com/bitcoin-gains-31-percent-mainly-during-apac-and-us-hours/)
  - So session return leadership flips. **[?]**

**Day of week (returns)**
- Caporale & Plastun (FRL 31, 2019, pp. 258-269): Monday returns are significantly higher for BTC only (not LTC, XRP or DASH), but the trading simulation found **no profitable strategy**. IS. **[P] for the effect, [N] for trading.** — [DIW discussion paper](https://www.diw.de/documents/publikationen/73/diw_01.c.567277.de/dp1694.pdf); [ResearchGate](https://www.researchgate.net/publication/329050986_The_day_of_the_week_effect_in_the_cryptocurrency_market)
- Aharon & Qadan (FRL 2019): Mondays have higher returns and higher volatility, and the day-of-week effect "evolved over time". Seen only through summaries. **[P]** — [ResearchGate](https://www.researchgate.net/publication/329516639_Bitcoin_and_the_Day-of-the-Week_Effect)
- Xu (2025; daily BTC-USD, Sep 2014 to Jan 2024, with subperiods 2016-19, 2020-23 and early 2024): no weekend-weekday gap in mean returns, and day of week is not significant for returns. Weekend volatility and activity are lower. This is the later sample, and it does **not** confirm the Monday return effect. **[N] for Monday/weekend returns after 2019.** — [BBW Publisher](https://bbwpublisher.com/journal/PBES/8/5/10.26689/pbes.v8i5.11691); [ResearchGate](https://www.researchgate.net/publication/396418897_Bitcoin's_Weekend_Effect_Returns_Volatility_and_Volume_2014-2024)
- Long, Zaremba, Demir, Szczygielski & Vasenin (FRL 35, 2020; 151 coins, 2016-2019): in the *cross-section*, past same-weekday returns predict future returns, so coins that did well on past Mondays do better on Mondays. This needs several coins. IS. **[P]** — [IDEAS](https://ideas.repec.org/a/eee/finlet/v35y2020ics154461232030235x.html)
- Kaiser (FRL 2019; 10 coins), as summarised in the same search, found no consistent calendar effects in returns but robust patterns in trading activity. **[P]** — [IDEAS](https://ideas.repec.org/a/eee/finlet/v31y2019ics1544612318304513.html)

**Volatility, volume and liquidity periodicity**
- Hansen, Kim & Kimbrough, "Periodicity in Cryptocurrency Volatility and Liquidity" (Journal of Financial Econometrics 22, 2024, pp. 224-251; BTC and ETH on Coinbase Pro, Binance and Uniswap V2):
  - There are systematic day-of-week, hour-of-day and *within-hour* patterns in volatility and volume.
  - Weekends are quieter, especially Saturday.
  - Uniswap liquidity is flat over the day, while the CEXs are not.
  - **[E]**
  - Sources: [IDEAS](https://ideas.repec.org/a/oup/jfinec/v22y2024i1p224-251..html); [Quantpedia summary](https://quantpedia.com/periodicity-in-cryptocurrencies-recurrent-patterns-in-volatility-and-volume/)
- Aldhahi, "Bitcoin on Wall Street Time" (JRFM 19(9):707, 2026; Kraken hourly from 2016):
  - On weekday NYSE holidays the US-hours share of realized variance falls by **13.9 pp** against matched weekdays, to nearly the 0.375 even-spread level. The effect is absent before 2019.
  - Under the daylight-saving natural experiment, the peak-volatility hour moved from **14:00 to 15:00 UTC in 2022-2025**, with no response in 2016-2018.
  - The weekend/weekday volatility ratio fell from ~0.96 (2016) to ~0.60 (2024-25), and the volume ratio from ~0.78 to ~0.45.
  - Natural-experiment design. **[E] for structure.**
  - Sources: [MDPI](https://www.mdpi.com/1911-8074/19/9/707); [IDEAS](https://ideas.repec.org/a/gam/jjrfmx/v19y2026i9p707-d2035752.html)
- The bot's own R23 (from 2022) measured weekend ×0.60 and US open ×1.77, which agrees with Aldhahi. — local `BTC_Bot_Live/app/events.py`

**Within-hour micro-periodicity (returns)**
- Shanaev, Vasenin & Stepanov, "Turn-of-the-candle effect in bitcoin returns" (Heliyon 9(3), 2023):
  - Positive returns of **0.58 bp per minute** are concentrated at minutes 0, 15, 30 and 45, and average returns in other minutes are negative.
  - The effect appears from mid-to-late 2020, and it is 0.82-0.97 bp per minute in 2021 across exchanges.
  - It persists OOS on Bitfinex from January to August 2022.
  - The authors claim an HFT strategy is net-outperforming from $5,000.
  - **[P]** (one paper, one OOS window; status after 2022 unknown).
  - Sources: [ResearchGate](https://www.researchgate.net/publication/368965208_Turn-of-the-candle_effect_in_bitcoin_returns); [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4090044); [Northumbria](https://researchportal.northumbria.ac.uk/en/publications/turn-of-the-candle-effect-in-bitcoin-returns/)
- "The Quarter-Hour Effect" (arXiv 2607.09426, July 2026; crypto futures, replicated on Bybit):
  - Algorithmic activity bursts at the 1-, 5- and 15-minute marks and at the top of the hour, and the bursts grow monotonically with boundary salience.
  - The quarter-hour opening order imbalance forecasts **4-12 hour** returns.
  - A trading rule averaged **0.51 bp gross per trade** (as reported by CryptoSlate).
  - Preprint. **[P]**
  - Sources: [IDEAS/arXiv](https://ideas.repec.org/p/arx/papers/2607.09426.html); [CryptoSlate](https://cryptoslate.com/the-invisible-opening-bell-inside-cryptos-endless-trading-day/)
- Shen, Urquhart & Wang, "Bitcoin intraday time-series momentum" (Financial Review 57(2), 2022):
  - The first half-hour return predicts the last half-hour return.
  - The data cover five exchanges, **including CEX.IO** (with Bitfinex, Bitstamp, Coinbase and Kraken).
  - The effect holds IS and OOS. It is strongest on high-volume or high-volatility days, it is driven by liquidity provision, and it uses volume as the market clock.
  - **[E] (in-paper OOS; no independent replication after 2021 found).**
  - Sources: [Reading CentAUR](https://centaur.reading.ac.uk/100181); [Birmingham](https://research.birmingham.ac.uk/en/publications/bitcoin-intraday-time-series-momentum/)

### Inferences
- Any time-of-day return rule faces three problems: (a) it flips with the regime (Asia before the ETFs, the US after); (b) it is the classic data-mining trap, with 24 hours × 7 days × many windows; and (c) the prior project's price-only intraday family already failed (V0.03: 324 cells, 0 alive at CEX.IO cost; the charter lists 292 minute rules failed). A clock rule is calendar-based rather than price-based, so it is not strictly a repeat. But its prior should be low.
- The *robust* part is the volatility clock. The bot already uses it for size and levels (R23, `mag_1d_cal`). What is left is refinement: DST-aware US hours, NYSE holidays, CPI hours, and keeping the multipliers updated as the structure shifts.
- The intraday return evidence is more useful as *execution timing* for trades the core makes anyway (zero extra turnover) than as a sleeve. See Q6.

### Gaps
- The exact effect sizes for the 21-23 UTC window (bp per day, t-stat, Sharpe) were not retrievable because the full texts were blocked.
- No independent post-2022 replication of turn-of-the-candle or of intraday time-series momentum was found.
- No primary K33 or Kaiko session-return study was reached. Only second-hand relays were found.

---

## Q2. Weekend effect and CME gap behaviour: evidence?

### Takeaway
**Weekend volatility and volume are lower, and increasingly so**: volatility ×0.60, volume ×0.45, and the weekend share of volume at 16%. This is [E] and already in the bot. **Weekend or Monday return anomalies did not survive later samples** [N]. A pre-specified 2025-26 test of a Friday flow signal found nothing. The **CME gap "always fills"** claim has no peer-reviewed support [?], and it is now largely moot: CME reportedly moved crypto futures to 24/7 trading in May 2026, so new gaps should no longer form.

### Cited Findings
- Weekend share of BTC volume was ~16% in H1 2024 against 28% in 2019 (Kaiko). Weekend spreads were ~11% wider and $100K-order depth ~9% lower (Kaiko, cited by OKX; date of the comparison not given). **[P]** — [CryptoSlate](https://cryptoslate.com/how-institutions-made-bitcoin-a-weekday-market-so-retail-takes-on-all-the-weekend-risk/); [OKX Orbit](https://www.okx.com/en-us/orbit/insight/94050810170112)
- Weekend/weekday volatility ratio ~0.60 and volume ratio ~0.45 in 2024-25. **[E]** — [MDPI (Aldhahi 2026)](https://www.mdpi.com/1911-8074/19/9/707)
- "Quiet weekends in a market that never closes" (Zenodo) finds no change in the weekend gap at the ETF launches. Most of the shift to quieter weekends happened in 2022-2023, *before* the ETFs. **[P]** — [Zenodo](https://zenodo.org/records/24443865)
- "Weekend Crypto Volatility and Monday Market Risk" (arXiv 2610.35702; 2017-2026):
  - Weekend crypto variance predicts Monday variance in the S&P 500, gold and Treasuries.
  - It dates a structural break to late 2023.
  - ETF flows do not explain the link.
  - **[P]**
  - Source: [arXiv](https://arxiv.org/html/2610.35702v1)
- Volmex (industry): post-ETF realized volatility is markedly lower at weekends, but the weekend drop in implied volatility is not meaningful. **[P]** — [Volmex PDF](https://volmex.finance/papers/The%20Impact%20of%20Spot%20Bitcoin%20ETFs.pdf)
- Zhang, "Options Flow in Spot Crypto ETFs Does Not Predict the Weekend" (arXiv 2612.02319; 60 weekends, Jul 2025 to Sep 2026):
  - The pre-specified grid was 12 Friday signals × 7 weekend targets.
  - The minimum p was 0.011 against a Bonferroni bar of 0.0006, and the direction was right 50% of the time at 48 h.
  - The null rules out a large effect only.
  - This is a good model of how the bot's own PREREG should look. **[N]**
  - Source: [arXiv](https://arxiv.org/pdf/2612.02319)
- Monday and weekend returns are not different from other days in 2014-2024 (Xu). **[N]** — [BBW Publisher](https://bbwpublisher.com/journal/PBES/8/5/10.26689/pbes.v8i5.11691)
- Quantpedia (earlier notes): a weekend return effect persisted after an Oct-2021 IS/OOS split, which the authors themselves call arbitrary. **[P]**, contradicted by Xu. — [Quantpedia](https://quantpedia.com/how-to-profitably-trade-bitcoins-overnight-sessions/)
- CoinGecko (May 2013 to May 2026): BTC's strongest single-day returns came on US federal holidays, with New Year's Day the largest next-day gain. But the spread across weekdays is "negligible relative to Bitcoin's volatility". Descriptive and IS. **[P]** — [BeInCrypto](https://beincrypto.com/best-days-to-buy-bitcoin-coingecko-study/)
- **CME gap:**
  - No peer-reviewed study was found.
  - The fill-rate claims are "more than 98% eventually fill" (Cointelegraph) and "~77%" (a TradingView post). Neither shows its method or sample. **[?]** — [Cointelegraph via TradingView](https://ru.tradingview.com/news/cointelegraph:9d1ce1efd094b:0-what-bitcoin-cme-gaps-are-and-how-they-influence-price-movements); [TradingView idea](https://in.tradingview.com/chart/BTC1%21/jmTPfAwK-Bitcoin-CME-Futures-The-Price-Gaps-that-are-Meaningful-to-Fill)
  - CryptoSlate: gaps have no required schedule and can stay open in trends (the 2026 $60k flush). — [CryptoSlate](https://cryptoslate.com/do-cme-gaps-always-have-to-fill-bitcoins-60k-flush-says-no/)
  - Blockworks (2023): the significance of the gap is debated. — [Blockworks](https://blockworks.co/news/bitcoin-futures-march-2023-gap)
- **The CME gap regime ended.** Reports say CME moved BTC and ETH futures to continuous 24/7 trading on 2026-05-29. One source's metadata conflicts with its date, and CME's own notice was not reached. **[P]** — [Yahoo Finance](https://finance.yahoo.com/markets/crypto/articles/goodbye-cme-gap-bitcoin-futures-115510659.html); [CryptoSlate](https://cryptoslate.com/cme-to-start-trading-crypto-futures-24-7-what-changes-for-bitcoin/)
- CME futures led price discovery for most of the sample, across 20 spot and 26 futures markets (high-frequency lead-lag). This is relevant to why weekend spot moves were later "corrected", but it is not a gap study. **[P]** — [ScienceDirect (J. Int. Money & Finance 2025)](https://www.sciencedirect.com/science/article/abs/pii/S0261560625001500)

### Inferences
- "Gaps eventually fill" is close to a tautology for a random walk with no time limit. Without a stated horizon and a base rate, a fill rate says nothing. Inference.
- For this bot, the weekend matters for **risk and execution** (lower volatility, thinner books, and possibly a different CEX.IO fee schedule; see Q6), not for direction. The weekend volatility effect is already in `mag_1d_cal` and R23.

### Gaps
- There is no rigorous study of whether CME gaps carried information beyond the CME/spot basis before May 2026, and none of what changed after 24/7 CME trading started.
- No CEX.IO-specific weekend spread or depth data was found. The bot's own book recordings are the only route.

---

## Q3. Event days (FOMC, CPI, NFP), options expiry (Deribit Friday 08:00 UTC) and quarterly futures expiry: effects on return and volatility

### Takeaway
Scheduled macro events are **volatility events with no reliable sign** [E for volatility]. FOMC statements roughly double BTC's hourly move in the first hour (FRL 2026, 41 statements, 2021-2026), which matches the bot's own ×2.79. The older pre-FOMC drift (+0.96% on the day before, −1% on the day) did not replicate in later studies [P→N]. **CPI** volatility rises in a ±6 h window [P]. **NFP** has no BTC-specific rigorous study. **Deribit expiry**: one 2026 FRL paper finds a pre-08:00 dip and a 2-hour reversal, but only when ATM open interest is in the top decile and gamma is negative [P]. Max pain is lore [?]. **Futures expiry** effects are small, mixed and early-sample [P]. The bot's own clock found no volatility effect on monthly expiry days.

### Cited Findings
**FOMC**
- "Scheduled FOMC statements and intraday macro event risk in cryptocurrency markets" (FRL 2026; 41 statements, Jan 2021 to Jan 2026): BTC's mean absolute hourly return rises from **0.66% to 1.25%** in the first hour after the statement. This is a volatility result, not drift. **[E]** (agrees with the bot's ×2.79, t 5.5) — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1544612326006021)
- Pyo & Lee (FRL 2020): BTC rose ~0.96% on the day before FOMC announcements and fell ~1% on the announcement day, with an insignificant post-announcement change. The sample is pre-2020. **[P]** — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S154461231930159X); [ResearchGate](https://www.researchgate.net/publication/344638917_Do_FOMC_and_macroeconomic_announcements_affect_Bitcoin_prices)
- "Monetary policy shocks and Bitcoin prices" (RIBAF 2022): a large drift after FOMC, several times the immediate effect. **[P]** — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S027553192200099X)
- Later null results:
  - KSE thesis (2026): volatility rises before the event, but there is no consistent return drift and no significant abnormal FOMC-day returns. — [KSE PDF](https://kse.ua/wp-content/uploads/2026/05/illia-nazaruk_268722_assignsubmission_file_nazaruk_final_thesis.pdf)
  - Lund thesis: no effect of easing announcements from 10 minutes before to 45 minutes after. — [Lund](https://lup.lub.lu.se/luur/download?func=downloadFile&recordOId=9066201&fileOId=9066207)
  - Lisbon dissertation: no FOMC announcement significantly moved BTC over 3 days. — [ULisboa](https://repositorio.ulisboa.pt/server/api/core/bitstreams/e3b92035-a3fe-4d6d-a371-155c4cef62db/content)
  - These make the pre-FOMC drift **[P→N] after 2020**.
- NY Fed SR 1052 (Benigno & Rosa): "Bitcoin is orthogonal to monetary and macroeconomic news" (intraday event study). — [NY Fed](https://www.newyorkfed.org/research/staff_reports/sr1052)

**CPI and NFP**
- Kaiko (2023): BTC intraday volatility is historically higher in the 6 hours before and after US CPI. Descriptive. **[P]** — [CoinDesk/Kaiko](https://hotfix.coindesk.com/markets/2023/05/10/bitcoin-tends-to-become-more-volatile-around-monthly-us-inflation-readings-kaiko)
- Volmex (industry): CPI and Fed decisions have the largest effect on BTC implied volatility among CPI, FOMC and NFP. **[P]** — [Volmex PDF](https://volmex.finance/Macroeconomic%20Announcements%20Fuel%20Volatility%20An%20In-Depth%20Analysis.pdf)
- Kitco (2024): "all eight of the last CPI and FOMC events" raised intraday or intra-week volatility. Small n, no method. **[P]** — [Kitco](https://www.kitco.com/news/article/2024-06-12/crypto-volatility-spikes-mixed-signals-positive-cpi-overshadowed-hawkish)
- NFP: no BTC-specific peer-reviewed study was found (see Gaps).

**Options expiry (Deribit, 08:00 UTC; dailies, Friday weeklies, last-Friday monthlies and quarterlies)**
- "Bitcoin option expiration, gamma exposure, and intraday price reversals" (FRL 107, art. 110340, 2026; DOI 10.1016/j.frl.2026.110340; 1,059 Deribit expiry days, Jan 2021 to Dec 2023, 5-minute returns):
  - BTC tends to **fall in the hour before expiry and reverse over the next two hours**, when ATM open interest is in the top decile.
  - The effect is strongest when a reconstructed cumulative gamma proxy is negative.
  - Linked to gamma hedging by option market makers.
  - IS, one paper. Citation month conflicts between sources (June vs September 2026). **[P]**
  - Sources: [ResearchGate](https://www.researchgate.net/publication/407095140_Bitcoin_option_expiration_gamma_exposure_and_intraday_price_reversals); [Cryptonews](https://cryptonews.net/news/bitcoin/33430359/); [Securities.io](https://www.securities.io/bitcoin-options-expiration-spot-price-reversals/); [Stablecoin News](https://stablecoin-news.net/latest-news/deribit-2-24b-bitcoin-options-expiry-btc-76k/)
- One expiry (11 September) was checked by CryptoSlate: a rebound after settlement faded within 2 hours, and public data could not confirm the study's high-OI and negative-gamma conditions. n=1. — [CryptoSlate](https://cryptoslate.com/?p=561776)
- Max pain:
  - A CryptoQuant analyst log finds 34 of 46 Deribit expiries settled within 2% of max pain, and the last four missed by 6-9% (all below). The 2% threshold has no base rate: BTC often moves less than 2% in a few days anyway. — [CryptoQuant](https://cryptoquant.com/insights/quicktake/6afbb1c6cd57dd300eaac44e-Max-Pain-Held-on-34-of-46-Bitcoin-Expiries-the-Last-Four-Missed-by-6-to-9)
  - Deribit's CEO calls it a "gravitational pull", which is an executive's view. — [Benzinga](https://www.benzinga.com/markets/cryptocurrency/24/12/42655154/84000-is-bitcoins-worst-case-options-trading-firm-ceo-says)
  - A June 2025 expiry with max pain near $102k barely moved BTC. — [Decrypt](https://decrypt.co/376752)
  - **[?]**. The prior project already advised against max-pain models (`reports/נתונים ומקורות לבוט ביטקוין.md`).

**Futures expiry**
- "Is there an expiration effect in the bitcoin market?" (IREF 85, 2023, pp. 647-663): CME expirations show the most noticeable effect of the venues studied (a significant positive effect), and CBOE a weaker one. Price-discovery shares do not differ on CME expiry dates, but volume does. **[P]** — [UNavarra PDF](https://academica-e.unavarra.es/server/api/core/bitstreams/e9f8c1f1-4231-4b1a-b7c0-c8866ffb98aa/content); [ResearchGate](https://www.researchgate.net/publication/368672043_Is_there_an_expiration_effect_in_the_bitcoin_market)
- Interdax (industry, early CME era):
  - Volatility spikes 4 h and 20 h before expiration.
  - Weekly volatility is *lower* on CME expiry days.
  - The post-expiration move averages more than 0.80%.
  - **[P]**
  - Source: [Medium/Interdax](https://medium.com/interdax/are-expiration-day-effects-present-in-bitcoin-a19dbfa29f76)
- Early research found BTC price not correlated with futures expiration dates. **[P]** — [Yahoo/CCN](https://finance.yahoo.com/news/bitcoin-price-not-correlated-futures-231007715.html)
- A Quantpedia summary covers a short sample. — [Quantpedia](https://quantpedia.com/cryptocurrency-market-dynamics-around-bitcoin-futures-expiration-events/)
- Bot's R23: the monthly expiry day moves ×1.01 (no volatility effect). — local `app/events.py`

**Perpetual funding times (00/08/16 UTC on Binance and Bybit; BitMEX at 04/12/20)**
- Alexander, Heck & Kaeck ("The Role of Binance in Bitcoin Volatility Transmission", Applied Mathematical Finance 2022) relate unusual intraday volatility spikes to the funding payments. **[E]** for the existence of spikes. — [arXiv](https://arxiv.org/pdf/2107.00298); [T&F](https://www.tandfonline.com/doi/pdf/10.1080/1350486X.2022.2125885)
- An independent event study (1,080 settlements, with a placebo anchor 3 h later) finds turnover and high-low range rise after settlement, but the absolute-return proxy is not significant, and 00:00 is confounded with the day boundary. **[P]** — [GitHub research log](https://github.com/jienotas/funding-rate-event-study)
- Conflict: the bot's R23 found no effect in the *hour after* a funding time (×1.02). The likely reason is that the spike lasts minutes and is diluted in hourly bars. Inference, testable (H12).

### Inferences
- Event days are best used as **inputs for risk, size and execution** (bands, guards, "do not take liquidity in the event hour"), never as direction. That agrees with the earlier notes and the bot's design.
- The expiry reversal paper is conditional on OI and gamma, which the bot does not have historically (Deribit data is forward-only on the user's PC). Only an *unconditional* version can be screened now, and it is likely weaker.

### Gaps
- No BTC-specific NFP study was found.
- The FRL expiry paper's effect sizes in bp and its OOS status were not visible.
- No study was found of the post-24/7-CME expiry regime, or of Deribit's daily expiries after 2023.

---

## Q4. Month turn, month-of-year and holidays

### Takeaway
Turn-of-month (TOM) evidence for BTC comes from single samples ending in 2021 [P]. No 2022-2026 replication was found, and the bot's clock found no volatility effect at month edges. Month-of-year folklore ("September slump", "Uptober", January) has no robust support [?/N]. One holiday-effect paper (Chinese holidays, 2017-2022) finds higher crypto returns [P]. NYSE holidays measurably cut US-hours volatility [E].

### Cited Findings
- Kumar (Managerial Finance 2022; BTC, ETH and LTC, Aug 2015 to Aug 2021): a positive, significant TOM effect for BTC only, not explained by day-of-week or January effects. IS. **[P]** — [Emerald](https://emerald.com/insight/content/doi/10.1108/MF-02-2022-0084/full/html); [ResearchGate](https://www.researchgate.net/publication/359327404_Turn-of-the-month_effect_in_cryptocurrencies)
- Vasileiou (earlier notes): the most profitable 4-day windows straddle month-end. Single sample. **[P]** — [RGU repository](https://rgu-repository.worktribe.com/OutputFile/2249393)
- Month-of-year, 2013-2019 GARCH: no Halloween effect, a *reverse* January effect, and lower risk in September. **[P]** — [Applied Finance Letters](https://ojs.aut.ac.nz/applied-finance-letters/article/download/266/85)
- Coinbase: the "September slump" is not guaranteed. **[?]** — [Futu/Coinbase](https://news.futunn.com/en/post/62035011/coinbase-the-september-slump-effect-is-not-guaranteed-and-the)
- Financial Innovation (2024; top 100 coins, Jan 2017 to Jul 2022, fixed effects): crypto returns rise significantly during Chinese holiday periods, the effect weakens when sentiment is positive, and BTC-only robustness is consistent. IS. **[P]** — [SpringerOpen PDF](https://jfin-swufe.springeropen.com/counter/pdf/10.1186/s40854-024-00639-x.pdf); [IDEAS](https://ideas.repec.org/a/spr/fininn/v10y2024i1d10.1186_s40854-024-00639-x.html)
- Christmas to New Year: one review finds BTC declined in 6 of 10 holidays from 2013 to 2022, and another claims 8 of the last 10 Christmases were positive. The two conflict and both are media pieces. **[?]** — [Techopedia](https://www.techopedia.com/?p=142255); [Yahoo Finance](https://finance.yahoo.com/news/holiday-market-magic-decoding-cryptos-080215046.html)
- NYSE holidays: the US-hours share of realized variance falls by 13.9 pp. **[E]** (volatility) — [MDPI](https://www.mdpi.com/1911-8074/19/9/707)
- Bot's R23: first and last day of the month move ×0.97 (no volatility effect). — local `app/events.py`

### Inferences
- TOM can be screened cheaply on the bot's daily data with a real OOS (Sep 2021 onward is after Kumar's sample). It should be used only as an execution tilt for core trades, never as a sleeve.
- Holiday effects in *volatility* (NYSE holidays) are the defensible part. They belong in the volatility clock.

### Gaps
- No 2022-2026 academic test of BTC TOM or month-of-year effects was found.
- The claim that "calendar months offer virtually no out-of-sample predictive power" was seen only in a search summary, without a traceable primary source, so it is not cited.

---

## Q5. Halving cycle and four-year cycle claims: what does rigorous evidence say?

### Takeaway
With n = 3-4 cycles, rigorous evidence cannot establish a tradable halving effect. The event-study results conflict:
- abnormal returns shrinking ("maturing");
- a negative cycle-4 CAR (−41.5%, t −1.86);
- a synthetic-control +24.55% for 2024 but nothing for 2020;
- a halving-clock fit to three tops (525, 546 and 534 days after the halving), identified after the fact.

2025 was the first negative post-halving year. Grade overall: **[P] at best, mostly [?]**. Because V7ns already uses on-chain valuation (MVRV), much of any cycle information is probably already in the core (inference).

### Cited Findings
- "Is Bitcoin's Market Maturing? Cumulative Abnormal Returns and Volatility in the 2024 Halving and Past Cycles" (JRFM 18(5):242, 2025): CARs from an OLS market model with a 365-day reference window. Earlier notes report more abnormal returns around 2020 and 2024. **[P]** — [MDPI](https://www.mdpi.com/1911-8074/18/5/242); [ResearchGate](https://www.researchgate.net/publication/391390262_Is_Bitcoin's_Market_Maturing_Cumulative_Abnormal_Returns_and_Volatility_in_the_2024_Halving_and_Past_Cycles)
- Lim, "Issuance Shocks in Mature Crypto Markets" (SSRN 6589402): the cycle-4 [−30, +90] CAR is **−41.5% (t = −1.86)**, against +172.2% for cycle 3, attributed to equity co-movement and financialisation. **[P]** — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6589402)
- Virtonen, "Estimating the Impact of the Bitcoin Halving on Its Price Using Synthetic Control" (arXiv 2511.05512; student project):
  - The 2024 halving had a positive effect about 3 months later, about **+24.55%** against the counterfactual (one fifth of the total move over April 2023 to July 2024).
  - The 2020 halving shows no significant effect.
  - Spillover into the donor pool biases the estimate.
  - **[P]**
  - Source: [arXiv abstract](https://arxiv.org/abs/2511.05512v1)
- Molnar, "Bitcoin Runs on a Clock" (arXiv 2607.26188, July 2026):
  - Tops came **525 days (2017), 546 (2021) and 534 (2024 cycle)** after the halving.
  - None of 2,000 random four-year clocks matched the 21-day spread, and the block-height version holds the null at 0 of 10,000.
  - The bottom-timing regularity is reproduced by 31-43% of null paths, so the evidence sits in the tops.
  - MVRV < 1 and Puell < 0.5 marked the 2015, 2018 and 2022 bottoms within 4 weeks.
  - The paper was posted after the 2025 top, so the third top is not a forward prediction. Quantpedia notes the n=3 retrospective problem.
  - **[P]**
  - Sources: [IDEAS](https://ideas.repec.org/p/arx/papers/2607.26188.html); [Quantpedia](https://quantpedia.com/bitcoin-runs-on-a-clock-why-every-price-indicator-dies-and-the-halving-clock-doesnt/)
- Cycle returns shrank (the third cycle ~620%, the fourth ~100%), and three halvings are "far too small a sample". — [Blockworks](https://blockworks.co/news/bitcoin-halving-cycle-returns)
- 2025 closed negative, the first post-halving year in the red. — [CCN](https://www.ccn.com/news/crypto/bitcoin-yearly-return-post-halving-negative-first-time-4-year-cycle/)
- A practitioner critique (earlier notes) finds no outperformance 6 months before or after halvings. — [CryptoSlate](https://cryptoslate.com/the-myth-of-cryptocurrency-halving-events-a-deeper-analysis/)

### Inferences
- A halving clock cannot be validated on history. The only honest use is a **forward, pre-registered prediction** with weight 0. For example: "the cycle top falls 500-570 days after the 2028 halving", graded on a fixed date against a base rate. This is a learning and forecast-science item, not a trading rule.
- If tested at all historically, the right question is incremental: does days-since-halving add anything to MVRV in V7ns? With 3-4 cycles and overlapping windows, any such test has very low power and a high PBO.

### Gaps
- The JRFM 2025 headline numbers were not visible.
- The "10 of 13 windows" halving-strategy claim from the earlier notes is still untraced.

---

## Q6. Could execution timing (time of day for core rebalances) reduce cost or improve fills on a small venue?

### Takeaway
At 85-1,000 USD, market impact is nil: an order of 0.00026 BTC up to a few hundred dollars is far below top-of-book depth. With measured 0% fees, timing can only help through three channels:
1. **Drift** between the decision and the fill. This is the main channel, and the bot's "smart entry" result says delay is costly for a trend follower.
2. **Spread and maker fill probability**, which are better in US weekday hours (15:00 UTC busiest).
3. **Avoiding volatility spikes**: event hours, the US open, funding minutes, quarter-hour marks.

Secondary factors: CEX.IO has a separate **weekend fee schedule** (`perWeekend`), and small venues may deviate more from fair price off-hours. The expected gain is a few bp per core trade, so it is worth doing only because it adds no turnover and no new risk.

### Cited Findings
- Busiest weekday hour 15:00 UTC, second 20:00-21:00 UTC (Kaiko, Q1 2024). US-hour volume is nearly triple other hours after the ETFs. **[P]** — [CryptoSlate/Kaiko](https://cryptoslate.com/how-institutions-made-bitcoin-a-weekday-market-so-retail-takes-on-all-the-weekend-risk/); [Coinbase Institutional](https://www.coinbase.com/institutional/research-insights/research/market-intelligence/trading-activity-from-a-us-lens)
- Illiquidity follows the same intraday pattern across 38 exchanges, worst in the early UTC morning. **[E]** — [Springer (Brauneis et al. 2025)](https://link.springer.com/article/10.1007/s11156-024-01304-1)
- The peak-volatility hour follows the US session through DST (14:00 → 15:00 UTC) in 2022-2025. **[E]** — [MDPI](https://www.mdpi.com/1911-8074/19/9/707)
- Dyhrberg, Foley & Svec (Economics Letters 171, 2018, pp. 140-143; three US exchanges): BTC quoted and effective spreads are lower than on major equity exchanges at retail sizes, with intraday patterns consistent with retail participation. **[P]** — [IDEAS](https://ideas.repec.org/a/eee/ecolet/v171y2018icp140-143.html)
- FAJ (2020): cross-exchange arbitrageurs would benefit from trading mostly *outside* US working hours, so cross-venue price deviations are larger off-hours. **[P]** — [CFA Institute](https://rpc.cfainstitute.org/research/financial-analysts-journal/2020/ip-decentralized-efficiency)
- Within-hour bursts at :00, :05 and :15 (Hansen et al.; Quarter-Hour preprint) and turn-of-candle returns (0.58 bp per minute) mean the minute *within* the hour matters at the bp level. **[P]** — [IDEAS (Hansen et al.)](https://ideas.repec.org/a/oup/jfinec/v22y2024i1p224-251..html); [IDEAS (Quarter-Hour)](https://ideas.repec.org/p/arx/papers/2607.09426.html); [ResearchGate (Shanaev et al.)](https://www.researchgate.net/publication/368965208_Turn-of-the-candle_effect_in_bitcoin_returns)
- Funding minutes on Binance carry volatility and turnover spikes. **[E]/[P]** — [arXiv (Alexander et al.)](https://arxiv.org/pdf/2107.00298)
- The CEX.IO API exposes a `perWeekend` fee object, "fees, which apply only on weekends (Saturday and Sunday)". **[E]** (documentation; cited in the earlier project note `research_notes/קידום הבוט למטרה העיקרית/venue_execution.md`) — [CEX.IO API docs](https://trade.cex.io/docs/)
- Local: V7 "smart entry" (a limit below the decision price) was worse by 6-66 bp on 137 target changes, because V7 buys into strength and the dip does not come. — local `BTC_Bot_Live/research_V0.05/RESULTS.md`

### Inferences
- Rough size (assumptions stated, not from a source): V7ns made ~137 target changes in ~10 years, about 13-14 a year. Assume each trade is ~50% of equity and timing saves 5-10 bp per trade. The gain is then ~0.3-0.7% of equity a year. That is small but free, and comparable to the ~5 CAGR points the charter credits to cheap execution overall. Any delay longer than a few hours risks giving back more than this through drift (the smart-entry lesson).
- For a small venue like CEX.IO, quotes may lag fair price more in thin hours. The bot already prices maker limits from the Binance/Bitstamp mid. Executing core maker orders in deep hours, US weekdays, should reduce the chance of being picked off. This must be measured on the bot's own fills and markouts (H13).
- If CEX.IO's weekend fee differs from weekday 0%, non-urgent core rebalances on Saturday and Sunday should wait for Monday 00:00 UTC. This is a pure cost rule, not an alpha rule.

### Gaps
- No public hourly spread or depth data for CEX.IO was found. The bot's own recordings are the only source.
- The current CEX.IO weekend fee values were not verified in this session.

---

## Q7. Fit to this bot, and what to test

### Takeaway
Nothing in calendar seasonality gives the core a new *direction* edge. The usable value comes from three places, each zero or low turnover:
1. **Volatility-clock refinements** for sizing, sleeve bands and guards: CPI hour, FOMC day, NYSE holidays, DST-aware US session. Testable now on local data, including `app/macro.py` dates.
2. **Execution timing** of trades the core makes anyway: clock windows, avoiding spike minutes, the CEX.IO weekend fee. Partly testable now, partly forward.
3. **Research and learning hygiene**: retiring lore (CME gap, max pain, halving-year bullishness, the Monday effect), and forward-only pre-registered cycle predictions.

At 85 USD, any calendar sleeve is limited to one minimum lot (~13-25 USD), which makes its money negligible. At 1,000 USD the same bp gains are still small, so the order of priority is risk, then execution, then sleeves.

### Cited Findings
- Volatility is predictable and calendar effects add to HAR (bot V0.06: weekend and Monday passed). — local `BTC_Bot_Live/research_V0.06/RESULTS.md`
- FOMC hour ×2 in hourly |r| (2021-2026). — [ScienceDirect FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326006021)
- Return calendar effects are not persistent. — [IDEAS (Baur et al.)](https://ideas.repec.org/a/eee/finlet/v31y2019icp78-92.html); [BBW (Xu)](https://bbwpublisher.com/journal/PBES/8/5/10.26689/pbes.v8i5.11691)
- Pre-specified, Bonferroni-corrected calendar tests return nulls. — [arXiv 2612.02319](https://arxiv.org/pdf/2612.02319)

### Inferences
- Priority order for PREREG: H4 (CPI/FOMC in HAR and guard) > H8 (NYSE-holiday and DST session in the volatility clock) > H1 (clock-aware core execution) > H13 (CEX.IO fill and markout by hour, forward) > H6 (expiry hour) > H12 (funding minutes) > H3 (turn-of-candle micro-timing) > H9 (TOM tilt) > H10 (intraday momentum) > H5 (pre-FOMC drift) > H7 (futures expiry) > H2 (21-23 UTC sleeve) > H11 (halving clock, forward).
- H2, H5 and H7 are expected to fail. They are listed so that the family count is honest and so the lore is formally retired, not because they are promising.

### Gaps
- See the per-question gaps. The main one is that the full texts could not be read in this session, so the effect sizes need checking before PREREG thresholds are set.

### Candidate hypotheses

| id | idea | source(s) | evidence grade | what it requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| seasonality_calendar-H1 | **Clock-aware core execution.** When V7ns changes target, run buys in the early-UTC weak-return window (02:00-05:00 UTC) and sells in 21:00-23:00 UTC, but only if that window starts within ≤6 h of the decision; otherwise execute as today. No extra trades. | Padysak & Vojtko 2022; Vojtko & Javorská 2023; Brauneis et al. 2025; Eross et al. 2019 | [P] | none | yes | Bitstamp minutes and frozen V7 decisions (2016-2026; ≈137+ target changes). **Metric:** implementation shortfall in bp against the decision price, and ΔCAGR. **Benchmark:** V7ns with the current maker-first execution. **Placebo:** 1,000 random hour shifts with the same delay distribution. **Pass:** mean shortfall improvement >0 with bootstrap p<0.05 in **both** 2016-2021 and 2022-2026; beats ≥95% of placebos; ΔCAGR ≥0; max drawdown not worse. Holm across the H1/H3/H6/H9/H10 execution family. Windows are fixed from the literature, with no scan. |
| seasonality_calendar-H2 | **21:00-23:00 UTC clock sleeve.** Hold one minimum lot only from 21:00 to 23:00 UTC daily. Expected to fail; tested to retire it. | Padysak & Vojtko 2022; TradingView script (lore) | [P] (returns), with a low prior given V0.03's 0/324 | none (2 maker trades a day; 1 lot at 85 USD) | yes, but first confirm it is not already inside the failed 292-minute-rule family | Bitstamp and Binance minutes. **OOS:** Mar 2022 to Dec 2026 (after the paper's sample), rule frozen as published. **Metric:** mean 2-hour return and sleeve Sharpe with a maker-miss model and 2.6 bp per side slippage. **Benchmark:** the base rate of all 24 two-hour windows, and hold scaled by time in market. **Pass:** OOS HAC t>2; the 21:00 window ranks in the top 3 of 24 in both 2022-2023 and 2024-2026; positive after slippage. |
| seasonality_calendar-H3 | **Turn-of-candle micro-timing** for core and sleeve maker orders: post buys before :00/:15/:30/:45 and avoid buying in the first minute of a quarter-hour. | Shanaev et al. 2023; Quarter-Hour preprint 2026 | [P] | none | yes | Bitstamp and Binance 1-minute data, 2020-2026. **Metric:** mean 1-minute return at minutes 0/15/30/45 against other minutes, by year. **Base rate:** other minutes. **Pass:** positive with HAC t>2 in 2023-2026 (after publication) on **both** venues. If it passes, adopt it as a scheduling rule (≈1 bp per trade; no money effect expected beyond that). |
| seasonality_calendar-H4 | **CPI release hour and FOMC day in the volatility model and the event guard.** Add HAR dummies (CPI day; CPI hour 12:30/13:30 UTC by DST; FOMC day and the day after). Then test `event_guard`: no new sleeve entries and harvest bands paused from −2 h to +4 h around CPI and FOMC. | FRL 2026 FOMC study; Kaiko CPI; Volmex; bot R23 ×2.79 | [E] (volatility) | none (dates are in `app/macro.py` from 2016) | yes | Bitstamp 5-minute RV, 2016-2026. HAR refit every 90 days walking forward. **Loss:** QLIKE. **Test:** Diebold-Mariano, HAC lag 5. **Benchmark:** `mag_1d_cal`. **Pass:** p < 0.05/k with the same sign before the vault and in it. **Guard:** replay of the range-harvest sleeve with and without the guard. **Pass for the guard:** sleeve CVaR5% and max drawdown lower, with P&L lost ≤10%. |
| seasonality_calendar-H5 | **Pre-FOMC drift** (+0.96% on the day before, −1% on the day). Used only as a core-execution tilt. Expected to fail. | Pyo & Lee 2020; later null theses (KSE, Lund, Lisbon) | [P→N] | none | yes | Bitstamp daily, with FOMC dates from `macro.py`. **OOS:** 2020-2026 (after the paper's sample; ~55 meetings). **Metric:** mean close-to-close return on day −1 and day 0. **Base rate:** all days. **Pass:** both signs replicate with t>2. If it fails, mark the drift [N] in the bot's lore list. |
| seasonality_calendar-H6 | **Deribit 08:00 UTC expiry hour:** a dip from 07:00 to 08:00 and a reversal from 08:00 to 10:00, strongest on last-Friday monthly and quarterly expiries. Use: on Fridays, core sells avoid 07:00-08:00 and buys prefer 07:30-08:00. | FRL 2026 (1,059 expiry days) | [P] | unconditional: none; OI/gamma-conditional: Deribit OI history (forward on the user's PC) | yes (unconditional only) | Bitstamp and Binance 5-minute data, 2021-2026. **Metric:** returns from 07:00 to 08:00 and from 08:00 to 10:00 UTC on (a) last Fridays, (b) other Fridays, (c) other days. **Base rate:** the same hours on non-expiry weekdays. **Pass:** (a) pre-hour <0 and post-2h >0, each with HAC t>2, the difference against the base rate significant, and the same sign in 2024-2026. The conditional version goes forward-only, with weight 0, once OI is collected. |
| seasonality_calendar-H7 | **Monthly and quarterly futures expiry** (last Friday) return window. Expected weak. | IREF 2023; Interdax; bot R23 (no volatility effect) | [P] | none | yes | Bitstamp daily, 2018-2026. **Metric:** CAR over [−1, +2] days around the last Friday of each month. **Benchmark:** other Fridays. **Pass:** HAC t>2 in 2023-2026 and the same sign in 2018-2022. |
| seasonality_calendar-H8 | **NYSE-holiday and DST-aware US-session terms in the volatility clock** (R23/HAR), and day-type bands for the range-harvest sleeve. | Aldhahi 2026 (−13.9 pp US-hours variance share on NYSE holidays; DST shift); Hansen et al. 2024 | [E] (volatility) | none (the NYSE holiday list can be generated by rule and checked against the NYSE published list) | yes | Bitstamp 5-minute data, 2016-2026. **Metric:** hourly \|r\| ratios and the HAR QLIKE improvement from an NYSE-holiday dummy and a DST-shifted US-open dummy (against the fixed 13-15 UTC window now in `events.py`). DM HAC test. **Pass:** p < 0.05/k, with the same sign in 2016-2021 and 2022-2026 (the DST effect is expected only after 2021). Then a harvest replay with day-type bands against the current R25b. |
| seasonality_calendar-H9 | **Turn-of-month tilt** for core execution: if the core will buy within 2 days before the TOM window (last day plus first 3 days), buy now; if it will sell inside the window, sell at its end. | Kumar 2022; Vasileiou | [P] | none | yes | Bitstamp daily. **OOS:** Sep 2021 to Dec 2026 (after Kumar's sample). **Metric:** mean daily return inside the TOM window minus outside it. **Pass:** HAC t>2 and the same sign as in 2015-2021. Only if it passes, a V7ns replay with the tilt, where ΔCAGR >0 must beat a placebo (random 4-day windows). |
| seasonality_calendar-H10 | **Intraday time-series momentum**: the first half-hour after 00:00 UTC (or the first volume decile) predicts the last half-hour. Use: a tilt for core trades executed near day end. | Shen, Urquhart & Wang 2022 (includes CEX.IO) | [E] (in-paper OOS) | none | yes | Bitstamp minutes, 2021-2026 (after the paper). **Metric:** slope of the last-half-hour return on the first-half-hour return, in clock time and in volume time. HAC. **Base rate:** slope 0. **Pass:** slope >0 with t>2 in 2021-2026 and in 2024-2026. |
| seasonality_calendar-H11 | **Halving clock as a forward forecast** with weight 0. Pre-register: the cycle top (max daily close of 2028-2030) falls 500-570 days after the 2028 halving. Also test that days-since-halving adds nothing to MVRV inside V7ns. | Molnar 2026; Lim (SSRN); Virtonen 2025; JRFM 2025 | [P]/[?] (n=3) | forward-data (next halving ~2028) | no (n=3; the historical test has no power) | Forward: log the prediction now, with a fixed grading date (2031-01-01). **Base rate:** chance that a random 70-day window contains the top of a ~3-year span (≈6-7%). Count as one experiment. Optional history: Coin Metrics `cm_btc.csv`; regress the 90-day forward return on MVRV with and without halving-phase dummies, PBO reported, no money use. |
| seasonality_calendar-H12 | **Funding-minute spikes** (00/08/16 UTC): do not post or refresh maker quotes from −2 to +3 minutes around funding times. | Alexander, Heck & Kaeck 2022; GitHub event study; bot R23 (hourly null) | [E]/[P] | none (Binance klines available) | yes | Binance 1-minute data, 2020-2026. **Metric:** \|r\| and range in the minutes around funding against a placebo anchor 3 h later. **Pass:** ratio ≥1.2 with t>3 in 2023-2026. If it passes, it becomes an execution-scheduler rule. Separately, check the effect on the Bitstamp and CEX.IO price. |
| seasonality_calendar-H13 | **CEX.IO maker fill rate and markout by clock bucket** (Asia, Europe, US, weekend, event window). Schedule core maker orders in the best bucket. | Kaiko (US-hours volume); Brauneis et al.; FAJ 2020 (off-hours deviations); bot fills 6/158 | [?] for CEX.IO, [P] in general | forward-data (the bot's own order and markout logs, tagged by clock bucket) | no | After ≥8 weeks of tagged logs: a logistic regression of fill-within-4h on the bucket, and the mean markout at 1 h. **Benchmark:** the current all-hours fill rate. **Pass:** a bucket with fill rate ≥1.5× and markout not worse (bootstrap p<0.05). Then shadow-schedule core maker orders into that bucket. |

### Recommendations

| id | idea | area | source |
|---|---|---|---|
| seasonality_calendar-R1 | Make one **calendar and clock service** the single source of truth for all of these, each tagged with its measured multiplier and evidence grade, and extend `app/events.py` and `app/macro.py` to provide it. The items are: UTC everywhere; a DST-aware US session; NYSE holidays; FOMC, CPI and NFP exact release times; Deribit daily, weekly, monthly and quarterly 08:00 UTC expiries; CME expiry; funding times per venue; the halving block-height estimate. | data / architecture | Aldhahi 2026 (DST, holidays); FRL 2026 (FOMC); bot R23 |
| seasonality_calendar-R2 | Turn `event_guard` into a **rule-enforcing bot** (V0.11 item 1). It blocks new sleeve entries and taker orders in high-multiplier windows (Fed hour, CPI hour, the first minutes of the US open) and logs every block with the counterfactual. It starts in shadow and is judged forward on drawdown and CVaR. | safety / rule enforcement | FRL 2026 FOMC; Kaiko CPI; R23 |
| seasonality_calendar-R3 | **Calendar-anomaly research hygiene**: windows come from the literature only, with no scan of the 24×7×12 grid. Every cell counts in the experiment counter, under Holm or Bonferroni. A post-publication OOS is required (McLean-Pontiff). Use Zhang (2026) as the PREREG template: a pre-specified grid, Bonferroni, a frozen forward test. | research process | Baur et al. 2019; Zhang arXiv 2612.02319; Shanaev et al. (an effect that appears in 2020 shows time variation) |
| seasonality_calendar-R4 | **Retire calendar lore** in the bot's glossary and AI-brain context, so that the AI supervisor never gives these as reasons: CME gap fill (moot since CME 24/7, 2026-05); max pain; "Uptober" and the September slump; halving-year bullishness; the Monday or weekend return effect. Mark each [?] or [N] with its source. | learning / AI hygiene | CryptoSlate (CME gap); Yahoo/CryptoSlate (CME 24/7); CryptoQuant (max pain); CCN (negative post-halving 2025); Xu 2025 |
| seasonality_calendar-R5 | **Tag every order, fill and markout row** with hour of day, day type (weekday, weekend, NYSE holiday), the active event window, and the minute within the quarter-hour. This is cheap, and it is the only way to answer H13 and to check H3 and H12 on the bot's real venue. | execution / data | Brauneis et al. 2025; Hansen et al. 2024; Quarter-Hour preprint |
| seasonality_calendar-R6 | **CEX.IO weekend fee check**: before any Saturday or Sunday core execution, read `/get_fee_strategy` (`perWeekend`). If the weekend maker or taker fee is above the weekday fee, defer non-urgent rebalances to Monday 00:00 UTC and log the deferral. This is a cost rule, not an alpha rule. | execution / safety | CEX.IO API docs (via `venue_execution.md`) |
| seasonality_calendar-R7 | **Forward cycle-forecast record**: log the halving-clock and four-year-cycle predictions (weight 0) with fixed grading dates, alongside other forecasts, to learn calibration. Never let them size the core. | forecasting science / learning | Molnar 2026; Quantpedia critique; Lim (SSRN) |
| seasonality_calendar-R8 | For any future leveraged or derivatives sleeve (margin short, futures), set **weekend and off-hours rules**: no market stops at weekends, wider limit-based exits, and less size into thin weekend books. Price discovery then runs off ETF and CME hours, with weekend spreads +11% and depth −9%. | risk | Kaiko via OKX; CryptoSlate weekend liquidity; arXiv 2610.35702 |
| seasonality_calendar-R9 | **Re-estimate the volatility-clock multipliers automatically** (rolling 52 weeks, with shrinkage toward the long-run value), and alert when one drifts outside its band. The structure shifts: the DST response appeared only after 2021, the NYSE-holiday effect only after 2019, and weekends got quieter in 2022-2023. | continuous learning / self-calibration | Aldhahi 2026; Zenodo "Quiet weekends"; Baur et al. 2019 |

---

## Verification addendum (2026-12-16)

Method. Each claim was re-checked against the primary source where this round's allowed hosts reached it: arXiv abstracts and PDFs, PMC full text, IDEAS/RePEc abstracts, OpenAlex and Semantic Scholar abstract records (for journal papers whose publisher pages are not reachable), Quantpedia (the authors' own write-ups) and the CEX.IO API documentation. MDPI full text returned HTTP 403 to this client, Springer full text redirects to a login host that is blocked, and SSRN returned 403, so for those papers only the abstract was checked and anything not in the abstract is marked "not found". No number below is from memory. Downloaded files were read as data only.

| claim | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| Baur, Cahill, Godfrey & Liu 2019: >15M observations, 7 exchanges, no persistent return patterns | confirmed | "time-specific anomalies in returns but no persistent effects across time"; persistent activity differences, lower in local evening hours and at weekends | https://ideas.repec.org/a/eee/finlet/v31y2019icp78-92.html |
| Padysak & Vojtko: best hours 22:00 and 23:00 UTC (rule: buy 21:00, sell 23:00), worst 03:00 and 04:00, no significantly negative hour; Gemini hourly Oct 2015 to Feb 2022 | confirmed | Gemini hourly 9.10.2015 to 3.2.2022; "several positive returns are statistically significant on the 5% level"; 22:00 and 23:00 dominate | https://quantpedia.com/are-there-seasonal-intraday-or-overnight-anomalies-in-bitcoin/ |
| "33% annualized, 20.93% volatility, −22.45% max drawdown" belong to a third-party TradingView script; the paper's own figures were not found | corrected | These are the authors' own figures for the 21:00→23:00 rule in their Quantpedia write-up (same sample; no fees or slippage stated). Return/volatility ≈ 1.58 is my arithmetic, not a stated Sharpe | https://quantpedia.com/are-there-seasonal-intraday-or-overnight-anomalies-in-bitcoin/ |
| Vojtko & Javorská 2023 re-finds 21:00-23:00 UTC (same authors) | confirmed | Sample extended to 30.6.2023: 22:00 and 23:00 still significant; 40.64% annualized, max drawdown −22.7%, Calmar 1.79; "the strategy had a rough period in 2022 and 2023"; Friday strongest; stronger on uptrend days and high-volatility days (37.26%, MDD −18.87%). The Feb 2022 to Jun 2023 part is the only post-publication data, and it comes from the same authors | https://quantpedia.com/the-seasonality-of-bitcoin/ |
| Brauneis, Mestel & Theissen 2025: 1,940 pairs on 38 exchanges; activity, volatility and illiquidity patterns similar across venues | confirmed | "trading activity, volatility and illiquidity all peak between 16:00 and 17:00 UTC", similar across exchanges, time zones and pairs | https://doi.org/10.1007/s11156-024-01304-1 (abstract via OpenAlex) |
| Brauneis et al.: returns lowest in the early UTC morning; Q6 "illiquidity ... worst in the early UTC morning" | corrected (illiquidity); not found (returns) | The abstract puts the illiquidity **peak at 16:00-17:00 UTC**, with activity and volatility, not in the early morning. The return pattern is not in the abstract. The only early-morning illiquidity evidence found is Hansen et al. for **Binance only** (relative Amihud illiquidity "largest during night time in East-Asia", about 30% higher); Coinbase Pro peaks at 10:00 UTC; and Hansen et al. warn that CEX relative illiquidity is volume-driven and "does not imply" a larger price impact | https://doi.org/10.1007/s11156-024-01304-1 ; https://arxiv.org/pdf/2109.12142 |
| arXiv 2612.18797: "BTC's 24-hour-ahead direction has no usable intraday seasonality" | corrected | It is a machine-learning **next-24h direction** paper, not a seasonality paper. 25 causal price, volatility and order-flow features from Binance spot; 20 learners; purged quarterly walk-forward 2019-2022, frozen run once on 2023-2026. Pooled out-of-sample AUC 0.49-0.54, accuracy ≤52%, no model beats a constant forecast in log loss; best development model AUC 0.539 → 0.503 out of sample. 1-hour and 4-hour direction AUC 0.54-0.56, above 0.5 in every quarter. Funding, ETH and open-interest data add nothing | https://arxiv.org/abs/2612.18797 |
| Caporale & Plastun 2019: BTC Monday effect; trading simulation found "no profitable strategy" | corrected (nuance) | "the trading simulation analysis shows that there exist exploitable profit opportunities; however, most of these results are not significantly different from the random ones". [N] for trading still holds | https://doi.org/10.1016/j.frl.2018.11.012 (abstract via OpenAlex) |
| Xu 2025: no weekend-weekday return gap 2014-2024; lower weekend volatility and activity | confirmed | Daily BTC-USD 19 Sep 2014 to 21 Jan 2024; Welch tests and HAC OLS with month fixed effects (bandwidths 5, 7, 14); no gap in the full sample or in 2016-19, 2020-23 or early 2024 | https://doi.org/10.26689/pbes.v8i5.11691 |
| Long et al. 2020: cross-sectional same-weekday effect, 151 coins, 2016-2019 | confirmed | Past same-weekday returns predict the cross-section; not subsumed by momentum, size, beta, idiosyncratic risk or liquidity | https://ideas.repec.org/a/eee/finlet/v35y2020ics154461232030235x.html |
| Kaiser 2019: no consistent calendar effects in returns; robust activity patterns | confirmed | 10 coins; volume, volatility and a spread estimator are lower in January, at weekends and in summer; the January-2018 sell-off distorts monthly results | https://ideas.repec.org/a/eee/finlet/v31y2019ics1544612318304513.html |
| Hansen, Kim & Kimbrough: day, hour and within-hour periodicity; Saturday quietest; Uniswap liquidity flat | confirmed | Main sample 1 Oct 2020 to 31 May 2021 (about 35 weeks), extended Jan 2019 to May 2021; volume and volatility spikes at 0h and 16h (smaller at 8h) = funding times; first minute of the hour most volatile, peaks every 15 minutes; Uniswap V2 liquidity "never deviates more than 5 percent from the average"; patterns grew stronger over time | https://arxiv.org/pdf/2109.12142 |
| Aldhahi 2026: NYSE holidays cut the US-hours variance share by 13.9 pp, close to 0.375; absent before 2019; DST shift only in the institutionalized period | confirmed | Kraken XBT/USD hourly 2016-2025, 87,672 observations | https://doi.org/10.3390/jrfm19090707 (abstract via OpenAlex) |
| Aldhahi 2026: peak hour 14:00 → 15:00 UTC in 2022-2025; weekend/weekday volatility ratio 0.96 → 0.60 and volume ratio 0.78 → 0.45 | not found | Not in the abstract; the MDPI full text returned 403 to this client | https://www.mdpi.com/1911-8074/19/9/707 |
| (same abstract, not in the note) structural timing and a placebo warning | confirmed (new detail) | Intraday-concentration index up >40% over the decade with a **structural break in November 2021**, and **no local break** at the 2017 futures launch or the 2024 spot-ETF approval. "Naive whole-sample event contrasts on this trending series are significant for 100% of random pseudo-event dates" | https://doi.org/10.3390/jrfm19090707 |
| Shanaev et al. 2023: 0.58 bp per minute at minutes 0/15/30/45; 0.82-0.97 bp in 2021; out-of-sample on Bitfinex Jan-Aug 2022; net-profitable from $5,000 | confirmed (with detail) | 7 exchanges to 31 Dec 2021; 2021 t-statistics above 9 on all; the effect starts Apr 2020 (Bittrex), Jul 2020 (Gemini, **Bitstamp**), Oct 2020 (**Binance**, Kucoin), Dec 2020 (Bitfinex, FTX). Out-of-sample OLS coefficient **0.29 bp per minute**, about a third of 2021. The $5,000 result relies on reaching Bitfinex's zero-fee 30-day volume tier (lowest threshold 7.5M USD): 74.18% net vs 60.27% buy-and-hold in 2021 with spreads | https://pmc.ncbi.nlm.nih.gov/articles/PMC10015199/ |
| "The Quarter-Hour Effect": bursts at 1-, 5- and 15-minute marks; opening order imbalance predicts 4-12 h returns; replicated on Bybit; 0.51 bp gross per trade | confirmed | Kim & Hansen; six Binance USDT-margined perpetuals, 1 Jan 2021 to 31 Oct 2024; Bybit BTC and ETH in appendix figures A.1-A.6; opening returns predictable out of sample; gross predictable component "about 0.5 bp per boundary, about one tenth of a single standard-tier taker fee"; the authors call it "an input to execution and liquidity provision rather than a standalone trading strategy" | https://arxiv.org/abs/2607.09426 |
| Shen, Urquhart & Wang 2022: first half-hour predicts last half-hour; volume as the market clock; liquidity provision | confirmed | Abstract: as stated; strongest on highest-volume or highest-volatility first sessions; gains largest in downturns | https://doi.org/10.1111/fire.12290 (abstract via OpenAlex) |
| Shen et al. 2022: data include CEX.IO; holds in-sample and out-of-sample | not found | Not in the abstract; the Reading repository host is blocked | https://doi.org/10.1111/fire.12290 |
| arXiv 2610.35702: weekend crypto variance predicts Monday variance in S&P 500, gold, Treasuries; break late 2023; ETF flows do not explain it | confirmed | 2017-2026; weak before 2024, significant after; +1 SD of the weekend factor → 27-54% higher fitted Monday variance; out-of-sample QLIKE lower by 11-22% | https://arxiv.org/abs/2610.35702 |
| Zhang, arXiv 2612.02319: 12 × 7 grid, min p 0.011 vs Bonferroni 0.0006, 50% direction hit at 48 h | confirmed | 84 cells, 60 weekends Jul 2025 to Sep 2026; 60 weekends can only detect a rank correlation above about 0.43; a second, post-hoc contrarian cell was frozen on OSF and will be judged after 25 non-overlapping calls (about two years) | https://arxiv.org/abs/2612.02319 |
| FRL 2026 FOMC study: 41 statements, mean absolute hourly return 0.66% → 1.25% | not found | No abstract in OpenAlex or Semantic Scholar; SSRN 403. Correct record: DOI 10.1016/j.frl.2026.110073, Yang & Wang, SSRN 6299551 | https://doi.org/10.1016/j.frl.2026.110073 |
| Pyo & Lee: +0.96% on the day before FOMC, −1% on the day | not found | The abstract states no numbers | https://doi.org/10.1016/j.frl.2019.101386 |
| Bitcoin option expiration and gamma (FRL 2026): dip before 08:00 and two-hour reversal on top-decile ATM-OI days, strongest with negative gamma | confirmed in part | Reversal around Deribit expiry, concentrated on days with elevated ATM open interest, strongest when cumulative gamma is negative; trading rises on the spot exchanges in the settlement index; about USD 50 million a year transferred between writers and holders. The abstract frames it as **daily** option expirations. The exact 1-hour/2-hour windows and the 1,059-day count are not in the abstract | https://doi.org/10.1016/j.frl.2026.110340 |
| IREF 2023: expiration effect in BTC; CME most noticeable | confirmed (generic); not found (CME ranking) | Significant changes in volume, volatility and returns near monthly futures maturity, strongest just before or after; heterogeneous across exchanges and contracts | https://doi.org/10.1016/j.iref.2023.02.013 |
| Alexander, Heck & Kaeck: intraday volatility spikes tied to perpetual funding payments | confirmed | Spikes "very pronounced on the first five minutes of every eighth hour (i.e. from 00:00 to 00:05, 08:00 to 08:05 and 16:00 to 16:05 UTC)", attributed to funding payments | https://arxiv.org/pdf/2107.00298 |
| Kumar 2022: TOM effect for BTC, Aug 2015 to Aug 2021, not driven by day-of-week or January | confirmed | Plus: a TOM strategy beat buy-and-hold by 21.77% a year for BTC (in-sample) | https://doi.org/10.1108/mf-02-2022-0084 |
| Financial Innovation 2024: crypto returns rise in Chinese holidays; weaker when sentiment is positive; BTC robustness | confirmed | Top 100 coins, 1 Jan 2017 to 1 Jul 2022, fixed effects | https://doi.org/10.1186/s40854-024-00639-x |
| JRFM 2025 "Is Bitcoin's Market Maturing?": more abnormal returns in 2020 and 2024 | confirmed (abstract) | 2012, 2016, 2020 and 2024 halvings; returns and volatility around halvings are decreasing | https://doi.org/10.3390/jrfm18050242 |
| Virtonen: +24.55% 2024 halving effect (one fifth of the move); 2020 not significant | confirmed | Study window 2 Apr 2023 to 21 Jul 2024; "roughly a 24.55% higher return compared to a counterfactual"; spillover to donors noted | https://arxiv.org/abs/2511.05512 |
| Molnar 2026: tops 525/546/534 days after halvings; none of 2,000 random four-year clocks matches; 0 of 10,000 bootstrap paths; bottoms reproduced by 31-43%; MVRV < 1 and Puell < 0.5 marked 2015, 2018, 2022 bottoms within four weeks | confirmed | Plus: turns are identified retrospectively; **HAC inference over-rejects here (size 0.33 at nominal 0.05)**; at the October 2025 top every top-caller (MVRV > 3.7, Mayer > 2.4, Pi Cycle) was silent; current-cycle trough minimum MVRV 1.15 so far; pre-registered windows: a **2026 bottom between 5 Oct and 16 Nov 2026** and a next top 525-546 days after the next halving | https://arxiv.org/abs/2607.26188 |
| Lim, "Issuance Shocks in Mature Crypto Markets": cycle-4 CAR −41.5% (t −1.86) | not found | The record exists (DOI 10.2139/ssrn.6589402) but has no abstract in OpenAlex; SSRN 403 | https://doi.org/10.2139/ssrn.6589402 |
| Dyhrberg, Foley & Svec 2018: spreads below equity exchanges at retail size; intraday pattern | confirmed | Highest activity, highest volatility and **lowest spreads coincide with US market trading hours** | https://ideas.repec.org/a/eee/ecolet/v171y2018icp140-143.html |
| CEX.IO `perWeekend` fee object | confirmed | "fees, which apply only on weekends (Saturday and Sunday according to UTC time) and have higher priority than 'default' and 'perTier' fees"; the field can be missing. Also `POST /get_my_current_fee` (added 2023-10-04) returns the fee in force "with consideration of Client's up-to-date 30d volume and day of week" | https://trade.cex.io/docs/ |

Tally: 34 rows; 25 confirmed (some with added detail), 4 corrected, 5 not found, 0 contradicted.

**Corrections that change a hypothesis or recommendation (explicit):**
1. **Q6 rationale and H1.** The claim "illiquidity is worst in the early UTC morning across 38 exchanges" is wrong as attributed: Brauneis et al. put the illiquidity peak at 16:00-17:00 UTC. The Binance-only evidence (Hansen et al.) points the other way for H1: H1's buy window (02:00-05:00 UTC) is East-Asia night, when Binance relative illiquidity is about 30% higher. H1 is not invalidated (its metric is shortfall against the decision price), but it must also report spread paid and 1-hour markout per window. H13 and R5 stand; their support should cite Dyhrberg et al. (lowest spreads in US hours) and Hansen et al., not Brauneis et al.
2. **arXiv 2612.18797** no longer supports "no intraday seasonality". It supports the charter's "24-hour direction is not predictable" (AUC about 0.5 out of sample in 2023-2026), and adds a faint 1-4 h signal. That is new hypothesis H17V (execution gate only).
3. **H2.** The 33%/20.93%/−22.45% figures are the authors' own in-sample results, and their own extension already shows a 2022-2023 drawdown. H2 stays as written (out-of-sample from Mar 2022, rule frozen). The Friday, uptrend and high-volatility slices in the 2023 write-up are post-hoc and must **not** be added to H2.
4. **H3.** The turn-of-candle effect decayed to 0.29 bp per minute out of sample, appeared on Bitstamp only from July 2020 and on Binance from October 2020, and the independent quarter-hour study puts the predictable part near 0.5 bp gross per boundary. H3 stays a scheduling rule only, with an expected value well under 1 bp per order. Its pass rule should require the post-2023 sign on **both** venues, as written.
5. **H6 → H14V.** The expiry paper studies daily 08:00 UTC expiries. Restricting the primary test to last Fridays (H6 stratum a) tests a subset the paper did not single out.
6. **H12 → H15V.** The funding spike is in minutes 0-4 after 00/08/16 UTC, not −2 to +3.
7. **H8 → H16V and R9.** On a trending intraday-concentration series, naive whole-sample event contrasts are "significant" for every random date, and the break is November 2021, not the ETF launch. H8 needs matched-date contrasts, a pseudo-event placebo and a post-Nov-2021 split.
8. **H11 (optional history test) and any long-horizon regression.** Molnar shows HAC t-tests over-reject badly here (size 0.33 at 5%). Use a placebo or rotation null, or Hjalmarsson's t/√h correction (Fed IFDP 853, checked in `flows_macro_liquidity.md`).
9. **R6.** Read `get_my_current_fee` (the fee actually in force now) rather than inferring the weekend fee from `get_fee_strategy`.
10. **H4.** The FOMC 0.66% → 1.25% figure could not be checked. Lyócsa et al. 2020 (checked in `sentiment_attention_news.md`) found that BTC volatility did **not** respond to most scheduled US macro releases, including monetary policy, in an earlier sample. The FOMC and CPI volatility effect is therefore era-dependent: H4 must pass in the post-2021 sample, and a pass that comes only from the pre-2021 sample does not count.

**Cross-domain flag (for `onchain_valuation.md`, not changed here).** Molnar documents that fixed MVRV, Mayer and Puell thresholds stopped firing at the 2025 top, and that bottom thresholds are unreached in the current cycle (minimum MVRV 1.15). V7ns reads MVRV, so the on-chain verifier should check whether V7ns uses fixed thresholds or relative transforms.

### Gaps filled

- **21-23 UTC effect size:** filled at the level the authors publish: 33% annualized, 20.93% volatility and −22.45% MDD (2015-2022); 40.64% annualized and −22.7% MDD through June 2023. No t-statistic, per-day bp or cost assumption is given in either write-up.
- **Independent post-2022 replication of turn-of-candle:** partly filled. Kim & Hansen (independent authors, Binance perpetuals, 2021 to Oct 2024) find quarter-hour opening returns predictable out of sample, but the predictable component is about 0.5 bp gross. Shanaev et al.'s own out-of-sample run shows decay to 0.29 bp per minute.
- **Independent replication of intraday time-series momentum after 2021:** not found.
- **NFP:** still no BTC-specific study. Related: "Tuning into the news" (JBEF 2026, top 100 coins, high-frequency) finds crypto returns and trading "respond sharply and immediately" to US macro announcements, varying by category and conditioned by crypto sentiment (https://doi.org/10.1016/j.jbef.2026.101183). Lyócsa et al. 2020 found the opposite for an earlier sample. Era matters.
- **Expiry paper effect sizes:** still not visible. The abstract adds the daily-expiry framing and the USD 50 million a year figure.
- **JRFM 2025 halving numbers:** abstract only (the direction of change is "decreasing").
- **K33/Kaiko session-return studies, Zenodo "Quiet weekends", Volmex, CoinGecko and CME 24/7 notice:** hosts not on this round's list; still unverified.
- **"10 of 13 windows" halving claim:** still untraced.
- **CEX.IO weekend fee values:** the semantics are verified. The values are account-specific: the docs' "0.22" is an example, not the user's fee.

### New or changed hypotheses

| id | idea | source(s) | evidence grade | what it requires | testable now on the charter's data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| seasonality_calendar-H14V | **(replaces H6's design) Daily 08:00 UTC Deribit expiry reversal, unconditional.** The source frames the effect on daily expiries with high ATM OI and negative gamma. With no OI history, test all days, and use last-Friday monthly/quarterly expiries as the only historical "large expiry" proxy. Use: on any day, core sells avoid 07:00-08:00 UTC and buys prefer 07:30-08:00 UTC. | FRL 2026, DOI 10.1016/j.frl.2026.110340 | [P] | none | yes | Bitstamp and Binance 5-minute data, 2021-2026. Returns 07:00-08:00 and 08:00-10:00 UTC in four strata: all days, last-Friday monthly/quarterly, other Fridays, other days. **Base rate:** the same clock hours shifted ±3 h. **Pass:** pre < 0 and post > 0, each with HAC t > 2, on last-Fridays, and the same signs on all days, in both 2021-2023 and 2024-2026. Counts as one trial, replacing H6 (not added to it). |
| seasonality_calendar-H15V | **(revises H12's window)** No maker posts or refreshes from minute 0 to minute +5 after 00/08/16 UTC funding. Test 00h and 16h separately from 08h (smaller in Hansen et al.). | Alexander, Heck & Kaeck (first five minutes); Hansen et al. 2024 | [E] existence; [P] current size | none | yes | Binance 1-minute data, 2020-2026. \|r\| and high-low range in minutes 0-4 after each funding time vs a placebo anchor 3 h later. **Pass:** ratio ≥ 1.2 with t > 3 in 2023-2026. The same check on Bitstamp minutes shows whether the spike reaches the venues the bot prices from. |
| seasonality_calendar-H16V | **(revises H8's test design)** NYSE-holiday and DST-shifted US-open terms in the volatility clock, tested with **matched-date contrasts and pseudo-event placebos**, split at the November 2021 break. | Aldhahi 2026 (placebo: naive contrasts significant for 100% of random dates; break Nov 2021) | [E] (structure) | none | yes | As H8 (Bitstamp 5-minute, HAR QLIKE, DM HAC), plus: 1,000 pseudo-holiday dates drawn from same-month matched weekdays. **Pass:** the real effect exceeds the 95th percentile of the placebo distribution, and the DM test passes p < 0.05/k in the post-Nov-2021 sample. |
| seasonality_calendar-H17V | **1-4 h direction gate for core execution only.** When V7ns changes target, a frozen ridge logit on causal price and volume features (or 1-hour momentum alone, pre-chosen) may delay a buy by up to 4 h if P(up over the next 4 h) < 0.45, and a sell if > 0.55. It never adds or cancels a trade. Low prior: smart entry already lost 6-66 bp, and the price-only minute rules failed (0/324); the difference is that this is a bounded delay, not a new trade. | arXiv 2612.18797 (1-4 h AUC 0.54-0.56 out of sample 2023-2026; 24 h about 0.50); against: V0.05 smart entry, V0.03 | [P] (one preprint; low prior) | none | yes | Bitstamp and Binance minutes; frozen V7 decisions 2016-2026. Features and model frozen before the run; walk-forward fit only. **Metric:** implementation shortfall vs immediate maker-first execution, plus ΔCAGR. **Placebo:** a random gate with the same delay distribution. **Pass:** shortfall gain > 0 with bootstrap p < 0.05 in both 2016-2021 and 2022-2026, beating 95% of placebos, with ΔCAGR ≥ 0. Inside the H1/H3/H9/H10/H14V execution family under Holm. |
| seasonality_calendar-H18V | **Grade Molnar's pre-registered 2026 bottom window (5 Oct to 16 Nov 2026)** as one calibration datum for the forward cycle-forecast record (R7). Log his next-top window (525-546 days after the next halving). No trading use. | Molnar 2026 (arXiv 2607.26188) | [?] (forward forecast by a third party) | none for the 2026 window (local Bitstamp daily to 2026-12-09); forward for later windows | yes (one-shot; provisional) | Rule fixed before looking: "did the lowest daily close after the Oct-2025 top, up to the latest available date, fall inside 5 Oct-16 Nov 2026?" Report it as provisional, because the low may not be final. **Base rate:** 43 days ÷ the number of days in the span searched. Counts as one experiment. It uses the reserved year, which is already in-sample, only for grading a third-party forecast, never for selecting a rule. |

Unchanged but re-graded by this verification: H2 keeps its [P] (the source figures are the authors' own in-sample results); H3's expected effect is now ≈ 0.3-0.5 bp; H5's numbers could not be checked (still [P→N]); H10's CEX.IO coverage could not be checked; H11 is unchanged except for the inference warning above.
