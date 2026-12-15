# A real self-improvement loop for BTC_Bot_Live: spec, evidence, and how many tests a month it can run honestly

Study notes. Status: PRE-REGISTRATION written 2026-12-13 23:00 UTC, before any simulation or historical test below was run.
Results are appended further down, after the pre-registration, exactly as they came out.
Scripts and raw outputs: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/self_loop/` (scripts/, out/).
No repository code was changed.

---

## 0. PRE-REGISTRATION (frozen 2026-12-13 23:00 UTC; nothing in this section is edited after results are seen)

### 0.1 Questions
- Q1. Is the loop's existing anytime-valid test (`app/seqtest.py`, normal-mixture SPRT with plug-in variance, alpha 0.05, r = 0.1,
  min_n = 28, as used by rules L4 in `app/loop.py:_l4`) actually valid (false pass rate <= 5% over a year) on the kind of daily
  excess-return series the loop judges (fat tails, volatility clustering, autocorrelation, episodic differences)? What does a fix cost in power?
- Q2. Does a "generate many candidates, select the best on history, promote" loop fool itself on this bot's real data, and which gate
  stack (deflated Sharpe with an honest trial count, PBO/CSCV, forward shadow with an e-value) keeps false promotions near zero while
  keeping some power? How does the answer change with the number of candidates proposed per month (K)?
- Q3. Which metrics can the loop learn from quickly (days or weeks) and which only over years? (Power of return-based vs
  execution/operations metrics.)
- Q4. From Q1-Q3: how many tests per month can the loop run without fooling itself?

### 0.2 Data and periods
- Daily BTC closes: Bitstamp BTC/USD, from the bot's minute store (`data/hist/btc.sqlite`, read-only) as already resampled by the sibling
  study (`goal_research/competitive/out/daily_px.pkl`, 00:00 UTC closes).
- Incumbent series: V7ns (spot V7: no short, no interest), daily equity computed by the frozen V7 code in the sibling study
  `goal_research/vol_core/eq_all_v2.pkl` (`ALL[cex0|cex10|cex25]['V7ns']`, 0% fee, 0.10% and 0.25% per side, plus 2 bp half-spread).
  Other columns of that file (V7, V8_spot, BH, the A_/B_/CL_ variants) are used only as realistic shapes of "family minus benchmark"
  daily excess series for Q1 (demeaned, so they carry no edge).
- In-sample for everything: 2014-01-01 to 2025-12-08. HELD-OUT: 2025-12-09 to 2026-12-08 (the last 365 days), opened ONCE, only for
  the final run of Q2 with the configuration frozen beforehand. This year is the bot's "old vault" and has already been opened by
  other studies (at least 4 counted in `trials.BACKFILL`, plus this workflow's sibling studies); this opening is counted as one more.
- Q3 uses Bitstamp minutes and the CEX.IO best bid/ask minutes in the store (`alt_day`), in-sample dates only.

### 0.3 Q1 design (simulation, 20,000 runs per cell)
- Null data-generating processes (true mean excess = 0): N1 iid normal; N2 iid Student t(3); N3 AR(1) phi = 0.2 normal; N4 GARCH(1,1)
  (alpha 0.10, beta 0.85) normal; N5 episodic (85% of days exactly 0, 15% t(3)); N6 stationary block bootstrap (mean block 10 days) of
  each real excess series listed in 0.2, demeaned on the in-sample period.
- Readings: (a) every day from day 28 to day 365; (b) only on the 13 fixed L4 evaluation dates (every 28 days).
- Tests compared (4 variants): T1 = seqtest.judge as shipped (daily observations); T2 = naive iid t >= 2.5 read daily (the L3 bar);
  T3 = the same mSPRT on non-overlapping 7-day sums (min_n 4 weeks, r scaled so that tau is the same in daily-mean units);
  T4 = the mSPRT with the variance replaced by a Newey-West long-run variance (Bartlett kernel, lag 10 days).
- Validity criterion: false pass rate within 365 days <= 5% (with 20,000 runs the 95% Monte Carlo band at 5% is 4.7%-5.3%).
- Power: the same processes with a planted drift giving an annual information ratio of 1, 2 and 3; report P(pass within 365 days) and
  median days to pass.

### 0.4 Q2 design (walk-forward meta-backtest of the loop itself)
- Hypothesis space (143 candidates, fixed now): a challenger = 75% V7ns + 25% of a long-only daily rule on BTC closes (a 25-point step,
  the bot's own step size), rule position decided at close t-1, applied to day t's return, cost charged on every change of the rule's
  position. Templates and grids:
  - SMA filter: n in {10,20,30,50,75,100,150,200,250,300} (10)
  - TSMOM (sign of n-day return): n in {5,10,20,30,60,90,120,180,250,365} (10)
  - dual SMA: fast in {5,10,20,30,50} x slow in {50,100,150,200,300}, fast < slow (24)
  - Donchian: entry n_e in {10,20,40,55,100}, exit n_x in {5,10,20,40}, n_x < n_e (14)
  - vol target: pos = min(1, tgt / realized vol(n)), tgt in {0.3,0.5,0.7,0.9}, n in {10,20,40,60} (16)
  - dip buy: buy when close <= (1-d) x max(close over last k days), hold h days: d in {5,10,15,20,30}%, k in {5,10,20}, h in {5,10,20,40} (60)
  - trend x vol: SMA(n) filter times min(1, tgt / vol20), n in {50,100,200}, tgt in {0.5,0.7,0.9} (9)
- Costs: Z = 0% fee + 2 bp per side on the rule's turnover (primary); S10 = 0.10% + 2 bp; S25 = 0.25% + 2 bp (the incumbent V7ns at the
  matching cost from the sibling file).
- The loop: monthly from 2017-01 to 2025-11. Each month the generator proposes K new candidates (K in {2, 8, 32}); generator G-rand draws
  untried candidates uniformly; generator G-greedy draws half of them as grid neighbours of the best in-sample candidate tried so far
  (the hill-climbing an LLM or evolutionary agent does) and half at random. Every proposal is one trial in the register (N grows).
- Gates (6 stacks; a candidate is promoted once and then counted as a promotion event):
  - S0 naive: promote the month's best if its trailing-3-year excess Sharpe vs V7ns is > 0.
  - S1: trailing-3-year excess t >= 2.0 (no correction).
  - S2: deflated Sharpe ratio >= 0.95 with N = all trials so far and the variance of Sharpe across the trials tried (Bailey and Lopez de Prado).
  - S3: S2 and PBO (CSCV, 10 blocks, on the trailing 3 years of all candidates tried so far) < 0.25.
  - S4: S3, then forward shadow: promoted only on a 28-day evaluation date when the weekly mSPRT e-value of its forward excess
    is >= m / 0.05, m = number of candidates in shadow at that date (e-value Bonferroni); dropped after 730 days or when the upper
    confidence bound falls below 0.
  - S5: forward shadow only (every proposal goes straight to shadow, no history gates), same e-value rule.
- Worlds: W-real (the data as they are), W-null (each candidate's excess over V7ns demeaned by its own in-sample mean, so no candidate
  has an edge; every promotion is false), W-plant (W-null plus a constant daily excess on a random 10% of candidates, sized to an
  annual information ratio of the excess of 0.5 and 1.0). W-null and W-plant: 20 generator seeds each.
- Hypotheses and thresholds:
  - H-A: in W-null, S0 and S1 make >= 1 false promotion per year at K >= 8, and S4 makes <= 0.05 per year at every K.
  - H-B: in W-real (in-sample walk-forward), promotions by S0 and S1 have a mean forward 365-day excess over V7ns <= 0 (no improvement).
  - H-C: in W-plant at IR 1.0, S4 promotes < 30% of the planted candidates within 24 months of their proposal.
  - These are the only three hypotheses; everything else is descriptive.
- Frozen choice for the held-out run: the loop configuration recommended for the bot is S4 with G-rand at K = 8 (written now). The
  held-out year is then run once for all six stacks at that K and generator, at Z, S10 and S25, and reported as it comes out.

### 0.5 Q3 design (power of fast metrics; descriptive, in-sample only)
- From in-sample minutes: the standard deviation of the price move over the wait of a maker-first order (5 min, 30 min, 4 h) in bp,
  and of the CEX.IO half-spread; then the number of paired trades needed to detect a 1, 2 and 5 bp difference in cost between two
  execution policies at 80% power, alpha 0.05 two-sided. Compare with the number of core trades V7 makes per year.

### 0.6 Multiple testing and counting
- Every variant run is counted in section 7 (variant count). The three hypotheses H-A, H-B, H-C are judged at their stated thresholds
  without further correction (they are about the loop's own behaviour, not market edges). Any market-edge claim found in W-real is
  descriptive only and would need its own pre-registration.

### 0.7 Known limitations (stated before running)
- W-null is the real history with the edge removed, not an independent history: all 143 candidates share one price path, so false
  promotions come in clusters; 20 seeds vary only the order of proposals.
- The hypothesis space is a fixed grid of textbook rules, not what an LLM would write; an LLM's space is larger and more correlated
  with the history it has read (look-ahead through memorization), so these results are a lower bound on how much an LLM loop overfits.
- V7ns from the sibling study uses on-chain inputs that end in 2026-05 (after that the frozen core runs without them), as the engine does.

---
