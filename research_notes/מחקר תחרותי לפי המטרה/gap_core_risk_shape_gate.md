# A pre-registered history gate (stage B) for spot-core risk-shape candidates, and the value of the on-chain feed

Study notes. Scripts and data: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/core_risk_shape/`.
No repository code was changed. The frozen V7 code (`frozen/reverse_bot_v7.py` and the V2-V6 modules it loads) is read with importlib, as the
engine does. User exports and u13 were not opened.

Status: section 0 (PRE-REGISTRATION) was written 2026-12-15 23:40 UTC, before any candidate below was simulated. Results are appended after it.
Nothing in section 0 is edited after results; later additions are marked "post-hoc".

---

## 0. PRE-REGISTRATION (written 2026-12-15 23:40 UTC, before any candidate run)

### 0.1 Question
Which spot-core changes lower the drawdown and the daily tail loss of the bot's incumbent V7ns, without giving up more than a small,
fixed amount of return, on the bot's own history, at 0% fees and if the fee returns? Each candidate that passes gets a frozen forward
card (self_improving_loop.md 4.3/4.4/4.5) before forward data arrive. Separately: what is the on-chain (Coin Metrics) input worth to
V7ns, and what does losing the feed cost?

### 0.2 What was already seen (disclosure)
- In-sample (IS) results for C0 (V7ns), C1 (v7z), C2 (v7q), C3 (R3) and C4 (R5) were published at the paper account setting by sibling
  studies (vol_targeted_core.md section 4, competitive_landscape.md A.9). The IS window is therefore NOT virgin for those five. It is
  fresh for C5-C8, for the real-85 account setting, and for C9-C10.
- The held-out year 2025-12-09 .. 2026-12-08 (HO) was already opened for C0-C4 (vol_core HO_OPENED, competitive HO_OPENED) and at
  least 9 times in total (self_improving_loop.md 4.4). It is labelled NON-VIRGIN. It is fresh only for C5-C8 and the real-85 setting.
- The GitHub mirror of the Coin Metrics community data (github.com/coinmetrics/data, csv/btc.csv) was fetched before this section
  was written, to look for on-chain data after 2026-05-24. Its last commit is "Update CSV 2026-05-24" (2026-05-24 13:37 UTC), and its
  btc.csv is byte-for-byte equal in every used column to the repo's `frozen/cm_btc.csv` (same 6,351 rows). So no on-chain data after
  2026-05-24 are reachable from here; the HO of every V7-family candidate runs in the engine's reduced mode after 2026-05-24, like
  every sibling study. (Coin Metrics API, blockchain.info, bitcoin-data.com, mempool.space and coingecko are blocked here, checked once.)
- Web (search summaries only; abarbon.com, tradingstrategy.ai and concretumgroup.com are blocked): the Zarattini-Pagani-Barbon
  "Catching Crypto Trends" BTC model is an equal-weight ensemble of Donchian channels on nine lookbacks (5 to 360 days) with
  volatility-target sizing at 25% annualised vol from a ~3-month window, reported from January 2015 with Sharpe 1.56 and MaxDD 19%;
  one replication describes the allocation as capped at 200% (that is, leveraged).
  Sources: https://concretumgroup.substack.com/p/catching-crypto-trends ,
  https://www.quantifiedstrategies.com/crypto-trend-trading-strategy-for-bitcoin/ , https://ideas.repec.org/p/chf/rpseri/rp2580.html ,
  https://summitward.com/learn/crypto-trend-following (a sceptical replication that credits most of the risk reduction to the vol scaling).

### 0.3 Data, engine, account
- Minutes: `data/hist/btc.sqlite` (Bitstamp BTC/USD 1-minute, 2011-08-18 .. 2026-12-09), via the sibling's saved inputs
  `vol_core/I.pkl` (V3 build, frozen cm_btc.csv), `F.pkl` (V4 range forecast), `trips.pkl` (range-buy replays at 0%/0.10%/0.25%).
- V7-family runs (C0, C1, C2, C6, C7, C8, C9, C10): the frozen V7 `simulate`/`engine`, source-transformed with a target hook (as
  `vol_core/lib.py`, which reproduces V7/V7ns exactly; `check_neutral.py` is re-run first). New here: the minimum order may vary by bar.
  If the transformed code with neutral settings does not reproduce V7ns exactly, the study stops.
- Rule-only runs (C3, C4, C5): the sibling's daily simulator logic (`competitive/scripts/bench.py`): signal at the close of day d, trade at
  the 00:05 UTC 1-minute close of day d+1, equity at each day's close; `competitive/out/daily_px.pkl`.
- All spot: long 0-100% BTC, no short, no interest (V7ns convention).
- Account settings:
  - **real-85 (primary):** an account that stays near 85 USD: every order (core, range buy, rule trade) must be at least
    0.00026 BTC at that bar's price, i.e. a share of equity mf_t = 0.00026 x P_t / 85 (0.3% at 1,000 USD/BTC, 14% at 47,000, 31% at
    100,000). A sell that would be below the minimum is not possible (dust stays). Price tick 0.1 USD: at daily resolution it is
    at most 0.2 bp, inside the 2 bp half-spread, and is not modelled separately.
  - paper (secondary, for continuity with sibling notes): 1,000 USD start, V7's 10 USD minimum; rules use their 13% band only.
- Costs (every trade taker, as the siblings): Z = 0% fee + 2 bp half-spread (primary); S10 = 0.10% + 2 bp; S25 = 0.25% + 2 bp, per
  side. The V7 range buy keeps its 5 bp trade-through rule and re-tunes on net trips at each cost (sibling convention).

### 0.4 Candidates (closed list; C0 is the control)
- C0 V7ns: frozen V7, no short, no interest.
- C1 v7z: V7ns with no range buy (share 0). C2 v7q: range buy at a quarter size (share 0.25).
- C3 R3 TSMOM ensemble: mean over L in {7,14,28,56,112,224} of 1[C_d > C_{d-L}]; 13% band (competitive A.3).
- C4 R5 Donchian ensemble: mean of six Donchian(N, N/2) state machines, N in {10,20,40,80,160,320}; 13% band (A.3).
- C5a / C5b R5 vol-sized: position = R5 x min(1, sigma*/sigma_hat), sigma_hat = std of the last 30 daily log returns x sqrt(365),
  sigma* = 0.25 (C5a) and 0.40 (C5b); 13% band.
- C6 = 50/50 V7ns + R5; C7 = 50/50 v7z + R5; C8 = 50/50 v7z + R3. Implemented as ONE account (the real account is one account):
  core target = 0.5 x V7's confirmed target + 0.5 x the rule's position (known at the close of day d, used from day d+1, as V7's own
  target), executed by the frozen V7 engine with its 2% band and the account's minimum; the range buy as in the V7 member (C6: full,
  C7/C8: none). The range buy's quarterly tuning keeps V7's own replays (an overlay on V7's target, as the bot would run it).
- Fragility checks (never adoptable; they measure the Coin Metrics dependency):
  - C9a "no on-chain ever": every on-chain column of the CM file blanked for the whole history (PriceUSD kept: it only extends the
    price history before Bitstamp's start). The quarterly models then never see on-chain columns, and the value percentile falls back
    to the 200-day (Mayer) ratio, as the frozen code does when MVRV is missing.
  - C9b "permanent reduced mode": the models are trained on full on-chain history, but every prediction is made with the on-chain
    features missing, and the value percentile uses the Mayer fallback. This is the engine's own reduced mode (what the live bot runs
    when the feed is stale), applied to every day.
  - C10a / C10b: on-chain lagged 3 and 7 extra days (value of day D first used at the close of D+1+k).
  - The V7-family's range-buy replays are recomputed for C9/C10 (their core targets change).
- Reference (descriptive, not a candidate): the "de-risk frontier" k x C0 daily returns (k = 0.5 .. 1, the rest in cash, daily
  rebalanced, costless), to read whether a candidate buys drawdown cheaper than simply holding less V7ns.
- Descriptive, to address the published vol-sized result (not candidates, never adoptable): P1 = paper-like ensemble: nine
  Donchian(N, N/2) with N in {5,10,20,30,60,90,150,250,360}, sized by min(cap, 0.25 / sigma_90d), from 2015-01-01, cap 1.0 (spot) and
  P2 = the same with cap 2.0 (leveraged, impossible on CEX.IO spot; only to see whether leverage explains the published numbers).

### 0.5 Periods
- IS: 2014-01-01 .. 2025-12-08. Sub-periods for the sign condition: 2018-01-01 .. 2021-12-31 and 2022-01-01 .. 2025-12-08.
- HO: 2025-12-09 .. 2026-12-08, opened ONCE in one script after every IS result is written (flag file), non-virgin.
- No parameter is fitted in this study (V7's internal models refit quarterly walk-forward inside the frozen code; the rules have
  textbook parameters; C5's two sigma* values are both tested, not selected). A separate walk-forward selection is therefore not needed.

### 0.6 Metrics
Daily account values. Primary: MaxDD (%) and daily CVaR 5% (mean of the worst 5% of daily returns, %). Non-inferiority: CAGR and
Sharpe (mean/sd of daily simple returns x sqrt(365)). Secondary: Calmar (CAGR/|MaxDD|), Ulcer index (root mean square of the daily
drawdown, %), longest time under water (days). Also trades per year and number of core target changes per year.
Improvement statistics vs C0 (positive = candidate better): dMaxDD = MaxDD_c - MaxDD_0 (MaxDD negative), dCVaR = CVaR_c - CVaR_0
(CVaR as a negative return), dCAGR = CAGR_c - CAGR_0, dSharpe = Sharpe_c - Sharpe_0.

### 0.7 The gate (run separately at Z, S10 and S25; primary account setting real-85)
- G1 (risk improvement, significance): paired stationary block bootstrap of IS daily returns (mean block 20 days, 5,000 draws, same
  resampled days for all strategies). One-sided centred p for dMaxDD > 0 and for dCVaR > 0 (p = share of draws with
  (d_b - d_hat) >= d_hat). Intersection-union: p_i = max(p_MaxDD, p_CVaR). Holm-Bonferroni over the 9 candidate tests
  (C1, C2, C3, C4, C5a, C5b, C6, C7, C8) at family-wise 0.05.
- G2 (non-inferiority, point estimates on IS; with 12 years a powered NI test is impossible, competitive A.11): dCAGR >= -3.0
  points/yr AND dSharpe >= -0.05. The bootstrap NI p-values (H0: dCAGR <= -3; H0: dSharpe <= -0.05) are reported, not gated.
- G3 (stability): dMaxDD > 0 AND dCVaR > 0 (point estimates) in 2018-2021 AND in 2022-2025 separately.
- G4 (family overfitting): PBO by CSCV with 16 contiguous blocks of the IS daily returns across the 10 series C0, C1, C2, C3, C4, C5a,
  C5b, C6, C7, C8, selection metric Calmar (primary; Sharpe reported). PBO < 0.25 required; if not, no candidate passes at that cost.
- G5 (deflation): Deflated Sharpe (Bailey and Lopez de Prado) of the candidate's IS daily Sharpe >= 0.95, with N = the effective
  number of trials: complete-linkage clustering of the IS daily returns (Z, paper setting) of every trial run on this core (this study's
  candidates and fragility checks, vol_core's 35, competitive's 9) at correlation > 0.9 (distance 1 - corr, cut at 0.1); var[SR] = the
  cross-sectional variance of the clusters' mean-series Sharpes; skew and kurtosis of the candidate's own returns.
- Stage-B PASS at a cost level = G1 and G2 and G3 and G4 and G5.
- Admission to a forward card: PASS at Z, AND at S10 and at S25 the point conditions G2 and G3 still hold (the candidate does not
  collapse if the 0% fee ends), AND the HO confirmation below does not veto.
- HO confirmation (one opening, non-virgin; can only veto): veto if the candidate's HO MaxDD is worse than C0's by more than 2 points,
  or its HO CVaR 5% is worse than C0's (point estimates, Z, real-85). HO returns are reported, not gated (one bear year).
- The paper setting is reported for every candidate with the same statistics; it does not gate.

### 0.8 Independent-asset check (C3, C4, C5a, C5b on ETH; informational, does not gate)
Bitstamp ETH/USD daily OHLC (www.bitstamp.net/api/v2/ohlc/ethusd/, step 86400) from its first day. Signal at the daily close of d, trade
at the open of d+1 + the same costs; paper setting (13% band). Window: from the first day all four rules are defined (R5 needs 320
days) to 2025-12-08 (IS) and the HO year (opened in the same single HO script). Statistics against ETH buy-and-hold: dMaxDD, dCVaR,
dSharpe, dCAGR with the same bootstrap (one-sided p for the two risk statistics). And C5a/C5b against C4 (does vol sizing add Sharpe on
a second asset?). A rule "generalises" if on ETH it has a lower MaxDD and CVaR than holding and a Sharpe not lower by more than 0.05.

### 0.9 On-chain value and dependency (C9, C10, plus an outage simulation)
- Value: dSharpe, dCAGR, dMaxDD, dCVaR of C9a, C9b, C10a, C10b against C0 (IS, Z, both account settings; bootstrap intervals), and
  the number of confirmed-target changes per year of each.
- Agreement: share of IS days on which each one's confirmed core target equals C0's, and the mean |difference|.
- Outage simulation (descriptive): for every IS day D (2014-2025) and outage lengths k in {1, 3, 5, 7, 14, 30, 180} days, the confirmed
  target at the end of the outage when the core runs (i) in the engine's reduced mode from D (C0's raw targets before D, C9b's raw targets
  from D, the frozen 5-day confirmation), (ii) with the fallback "use C9a's raw targets during the outage", (iii) "hold the last
  full-data confirmed target". Reported: share of outages that end with a target different from C0's, mean |difference|, and the
  extra target changes they cause; also with the engine's 3-day hold (oc_hold) in front of (i).
- Verdict rule, fixed now: DROP the on-chain inputs (replace V7's core by C9a as a new card) only if C9a is within the G2 margins of C0
  (dCAGR >= -3, dSharpe >= -0.05) AND its MaxDD is not worse by more than 2 points, at Z on IS. Otherwise KEEP them, with a named backup
  source and an outage rule chosen from (ii)/(iii) by the smaller share of wrong targets in the outage simulation.

### 0.10 Variant count (fixed now)
9 candidates (C1, C2, C3, C4, C5a, C5b, C6, C7, C8) + 4 fragility (C9a, C9b, C10a, C10b) + 1 frontier reference + 2 paper-like
descriptive (P1, P2) + 4 ETH rule runs + 1 outage simulation = 21. Baselines (C0, BH) are not counted. Cost levels and the two account
settings are reporting dimensions, not selections. Prior trials on this core: 35 (vol_core) + 9 (competitive) = 44.

### 0.11 Expectations written before running
- C3, C4, C5, C6, C7, C8 cut MaxDD and CVaR clearly (their exposure is lower) but lose more than 3 points of CAGR: G2 fails. Prior that
  any of them passes: about 10%.
- C1/C2 (less range buy) keep CAGR within about 3 points and cut MaxDD by 5-16 points, but the bootstrap MaxDD test is weak: prior of a
  G1 pass about 25%.
- Vol sizing (C5) cuts CAGR further than R5 and does not add Sharpe on BTC (the sibling's finding); the published 1.56 / -19% is expected
  to need a 2015 start and either leverage or a very low exposure.
- On-chain: C9a within 0.1 Sharpe of C0 (the trend basket is half of the target); C9b (reduced mode) clearly worse and with many more
  target changes, because the models meet missing features they were not trained on.

---
