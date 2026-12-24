# Amendment FW (F): which rule promotes a forward record?

**The recommendation has changed: from rule 3c to rule 3i.** An independent check confirmed eight faults in the first version. Three of them change the rule:

- **Skewed days.** 3c breaks 5% when the daily differences are skewed to the left (6.9%). Its test now corrects for skew.
- **Records made at different dates.** The old text let the null levels add up to 6.94%, not 4.5%. A promoted record's share now passes only to a set of records that is closed before the first possible promotion.
- **TWF** held a share that it can hardly ever use. It now holds none, and the other sources get more.

While I repaired the first fault I found a related one: losses that raise the volatility of the following days. 3i covers that too, and it costs power (see *Price*).

**Question.** PREREG 2.10 asks a promotion to pass its group-sequential boundary and also e-LOND on the harm e-process. The second condition costs much power. Which rule keeps the program's false promotions at 5% or below, for a reason that is not only a simulation, at the smallest loss of power? This study uses synthetic worlds only and registers nothing.

**Method.** Constants were chosen on one set of worlds and judged on another: 840 settings (14 world types; five records with correlation 0 to 0.9, some of opposite sign; none, some or all real), 8,000 worlds each, and 40,000 where no record is real and the records are independent. L2.F's figures for rules 0 and 4 were reproduced first. After the check I added null worlds outside the 14 types, 20,000 worlds each.

## The rules

| Rule | What it guarantees, and when | What PREREG needs | Clear in two sentences |
|---|---|---|---|
| **0** registered (c = 100) | FDR 5% under any dependence, if days are normal, not autocorrelated, and other records do not foretell them | nothing | no |
| **1a** 0 with c tuned (50) | as 0 | new c | no |
| **1c** 0 with a one-sided e-value | as 0 | new e-value | no |
| **1d** that e-LOND alone | as 0 | new e-value | no |
| **2a** e-LOND, e = 1/share at a crossing (plain split of 5%) | as 3c | shares, boundaries | yes |
| **2b** e-LOND on a calibrated p-value | FDR 5% under any dependence, if each test holds its level | calibrator | no |
| **3a** LOND on p-values | FDR 5% only if records are independent or positively dependent | shares, formula | barely |
| **3c** split of 5% with recycling, plain t | any false promotion 5% under any dependence, if each test holds its level and the set of records is fixed | shares, boundaries | yes |
| **3e** 3c with a closed set, TWF without a share, t corrected for the skew of single days | as 3c; the tests also hold their level on skewed days | shares, statistic, boundaries | yes |
| **3i** 3e, t corrected for the skew between days too | **as 3e; also when losses raise the following volatility** | text below | **yes** |
| **4** no program rule | any false promotion 10% | strike e-LOND | yes |
| **6b** 3c, a fifth of each level to an e-value | as 3c, for two tests | a second test | no |

All numbers are in %. *Any false*, *FDR*: the highest of all settings (SE). The next four columns: any false promotion when no record is real, in worlds outside the 14 types, without the futility and harm stops (SE 0.5 or less). *Power*: HV1-M real alone / one source real alone, first at the registered planned-IR threshold, then at 1.5 times it; SE 0.3 or less. *Day*: mean day of promotion in dense worlds at the threshold.

| Rule | Any false | FDR | Skewed days | Losses raise volatility | AR 0.4 | 30-day episodes | Power, 4 dense types | Power, 10 deciding types | Day |
|---|---|---|---|---|---|---|---|---|---|
| **0** | 3.5 (0.2) | 2.1 (0.2) | 1.4 | 0.3 | 6.2 | 8.4 | 37/46, 81/91 | 11/11, 38/37 | 496/530 |
| **1a** | 3.5 (0.2) | 2.3 (0.2) | 1.6 | 0.3 | 6.3 | 9.0 | 38/47, 81/92 | 11/12, 39/38 | 484/521 |
| **1c** | 5.1 (0.2) | 3.2 (0.1) | 2.4 | 0.8 | 7.6 | 12.0 | 46/53, 86/94 | 16/14, 47/42 | 476/517 |
| **1d** | 8.5 (0.3) | 5.7 (0.1) | 3.4 | 1.0 | 21.0 | 17.0 | 48/55, 86/94 | 17/18, 50/52 | 438/454 |
| **2a** | 5.1 (0.1) | 5.1 (0.1) | 7.4 | 7.5 | 5.2 | 13.5 | 59/60, 90/94 | 30/18, 56/37 | 508/540 |
| **2b** | 0.9 (0.1) | 0.3 (0.0) | 0.5 | 0.5 | 0.3 | 1.6 | 18/19, 55/66 | 2/1, 8/6 | 602/614 |
| **3a** | 11.9 (0.4) | 5.1 (0.1) | 7.4 | 7.5 | 5.2 | 13.5 | 59/60, 90/94 | 30/18, 56/37 | 508/539 |
| **3c** | 4.9 (0.2) | 4.6 (0.1) | 6.9 | 7.0 | 4.7 | 12.8 | 57/59, 89/94 | 29/17, 54/35 | 512/542 |
| **3e** | 4.5 (0.2) | 4.3 (0.1) | 4.0 | 6.5 | 4.5 | 11.6 | 56/61, 89/94 | 28/20, 53/39 | 515/535 |
| **3i** | **at most 4.5** | **at most 4.5** | **3.4** | **4.5** | **3.7** | **9.9** | 52/56, 85/90 | 25/18, 49/37 | 532/551 |
| **4** | 10.7 (0.2) | 10.7 (0.2) | 14.6 | 14.6 | 10.9 | 22.8 | 71/72, 95/97 | 51/32, 77/54 | 460/506 |
| **6b** | 4.2 (0.2) | 4.1 (0.1) | 5.8 | 5.8 | 8.5 | 12.3 | 56/58, 89/94 | 26/16, 52/39 | 511/529 |

- *Skewed days*: one minus a lognormal with log-SD 0.6 (skew −2.3), the shape of a QLIKE difference. *Losses raise volatility*: ln(variance) with SD 1 and persistence 0.9, whose shock has correlation −0.3 with the shock of the day before. *Episodes*: a mean of ±0.15 SD a day that changes its sign after 30 days on average.
- **3i was run on the 210 settings with independent records** (highest 3.8%). For the others its bound follows from 3e: its statistic is never higher and its boundaries are never lower, so it promotes nothing that 3e does not. In a direct comparison none of its 730,975 promotions was new.
- 2a, 2b and 3a use uncalibrated boundaries.
- **Tuning c does not help.** c = 100 is already near the best value. The one-sided e-value gains power, but it depends on days without autocorrelation.
- **L2.F's 3.80% for rule 4 does not carry over.** Its pools used only worlds in which the test is very cautious. In dense worlds rule 4 reaches 10.7%.
- **Dropping e-LOND does cost protection.** On skewed days the registered rule stays at 1.4%, 3c reaches 6.9% and 3i 3.4%. On autocorrelated days it is the other way round: 6.2% against 3.7%.

## Recommendation: rule 3i

*For the owner: the program may make a false promotion with a chance of 5% in all, and each record gets a fixed part of it. When a record is promoted, its part passes to the records still open that were made before 27 June 2027.*

**Why it holds.** Before the first false promotion, only records with a real effect were promoted. So the falsely promoted record had at most the level that it gets when all real records of the closed set are promoted. Over the records without an effect these levels sum to at most 4.5%, and 0.5% is kept for later files. This is Holm's argument in group-sequential form (Maurer-Bretz 2013). It needs no assumption about the dependence between records or the number of looks. It needs four things:

1. Each test holds its level.
2. A smaller level never has a lower boundary (checked).
3. The shares are fixed before any forward day.
4. The set of records that can receive a share is closed before the first possible promotion, and whether or when a record is made does not depend on forward days.

It is not enough to pass a share only to "records made before that promotion", the repair that the check proposed first. The date of the promotion is random, and at the worst date for each record the levels again sum to 6.94% (simulated 6.5%).

**Where point 1 fails.** No test of a mean holds its level on every kind of day (Bahadur-Savage 1956). For 3i without the stops, any false promotion reaches:

| Days | 3i | 3c | 0 |
|---|---|---|---|
| A loss on 2% of the days, 49 times the usual gain | 5.3 | 26.9 | 22.4 |
| Losses raise volatility strongly and for long (correlation −0.7, persistence 0.97) | 7.3 | 14.1 | 0.5 |
| Episodes of 10 days with one sign | 4.0 | 5.3 | 1.5 |
| Episodes of 30 days | 9.9 | 12.8 | 8.4 |

At 90 days all these rules fail (3e 35%, 3c 39%, rule 0 31%). The lag-1 autocorrelation does not reveal such episodes: it is only about 0.02.

**Price.**
- *Against rule 4*, at the threshold: 20/16 points of power in dense worlds, 27/14 in deciding ones, and 72/45 days more to a promotion in dense worlds.
- *Against the registered rule* it gains 15/10 and 14/6 points at the threshold. At 1.5 times the threshold HV1-M gains 5 and 11, and a source loses 2 and 1.
- *The skew between days* costs 4/6 and 3/2 points against 3e.
- *A record needs a higher planned IR to be promotable*: 2.23 instead of 1.84 (HV1-M), 2.58 instead of 2.35 (a source). As in-sample effects this is an IR of about 4.5 instead of 3.68 for HV1 (t about 12.6 instead of 10.4), a QLIKE gain of about 8.4% instead of 7.6% for TFR, and about 16.5% instead of 15% for CMQ and TFB.

**Two further gains with the same guarantee, each its own decision.**
- Futility becomes a label and no longer stops a record: +6 points in dense worlds, +2 to +3 in deciding ones. Records without an effect then run to the end of their box.
- The 5% is shared over the records that exist on one date before the first hash. For HV1-M alone: 52 to 64% (dense), 25 to 41% (deciding). This changes the sentence that the slot count is fixed now.

**What would change my mind.**
- The owner accepts about 6.5% in worlds where losses raise volatility: 3e, with 2 to 6 points more power.
- The owner accepts 5% per pool, so 10% for the program: rule 4.
- The in-sample differences show episodes of one sign longer than about 10 days: repair the variance estimate first.

## Text for section 16

> **FW (F), [date], before batch FW and before the first v012 record is hashed; no forward day is scored.** Written after the results of L2.N and L2.F, and because of them. Replaces in 2.10 the two pools with their slot α, the recycling inside a pool, the t against the boundary, the planned-IR thresholds and the required e-LOND rejection, and in 2.8 the line "Across families at L3". The slot α, boundaries, thresholds and e-LOND bars in `out/L2F.json` no longer decide a promotion.
> 1. *Shares.* HV1-M 2.25%; TFR, CMQ and TFB 0.75% each; 0.5% is kept for records of later files. The share of a record that is never made stays unspent. TWF has no share: it is forward-descriptive, scored and harm-monitored, and cannot be promoted by this file.
> 2. *Statistic.* Differences are signed so that a positive one favours the change. For the n scored days up to a look, with mean m, x_i the difference minus m, K = 0.1 n and w_l = 1 − l/K for the lags 1 ≤ l < K: V = [Σ x_i² + 2 Σ_l w_l Σ_i x_i x_(i−l)] / n and t = m / √(V/n), which is the t of 2.10. g = (Σ x_i³ / n) / (Σ x_i² / n)^1.5. h = [Σ x_i³ + 3 Σ_l w_l Σ_i x_i x_(i−l) (x_i + x_(i−l))] / n / V^1.5. c = (2t² + 1) / (6√n). The statistic is L = min(t, t + g c, t + h c). It is never above t.
> 3. *Promotion.* A record with a share whose label allows it is promoted at the first look that 2.10 allows (day 196, calendar floor, volatility day) at which L is at or above the boundary of its current level. e-LOND is not required.
> 4. *Recycling.* The set of records closes at the end of 2027-06-26, the day before the calendar floor. From the look of a promotion on, the level of an open record of the set is its share × (sum of the shares of the set) / (sum of the shares of the records of the set not yet promoted). A record that is stopped or forward-descriptive counts as not promoted and keeps its share. A record made later has its own share only: it receives nothing and passes nothing on. Whether and when a record is made does not depend on any forward day.
> 5. *Boundaries.* For every level that point 4 can produce: `l2_c3_null.nominal_at` × the smallest factor, at least 1, at which L passes in at most that share of 200,000 null worlds of each type. L passes a world if it is at or above the boundary at any look from day 196 on, without stops and without the volatility-day condition. A smaller level never has a lower boundary at any look. The types are L2.N's fourteen and five more: one minus a lognormal of mean 1 with log-SD 0.6 (15) and 0.8 (16); one minus an exponential of mean 1 (17); normal shocks with ln(variance) an AR(1) of SD 1 and persistence 0.9 (18) or 0.97 (19), whose shock has correlation −0.3 with the shock of the day before, after 200 days of warm-up. Seeds: 2.8's table, batch FW, a = 0, plus 100 × the type's number. A record's look days are its own (`l2_c3_plan.record_boundaries`). If the record's own in-sample daily differences, centred and drawn in blocks of 10 days on average (20,000 paths), need a higher factor, that factor applies to it. Everything is written and hashed before the first record is hashed.
> 6. *Labels.* The planned-IR thresholds are recomputed by power.md 5.2's method with these boundaries at 2.25% and 0.75%, and are at least 2.23 and 2.58. Look 3 uses the same thresholds. Futility reads L and the boundary of the current level.
> 7. *Unchanged.* The harm e-process (c = 100, stop at e ≥ 20), the return harm bound, the calendar, the output discipline. e-values and e-BH are printed and decide nothing.
> 8. *Reason, limits and departure.* If each test holds its level, the chance of any false promotion among the daily records is at most 5% under any dependence between records. A test can exceed its level when large losses are rare, when losses raise volatility strongly and for long, and when the mean keeps one sign for more than about 10 days at a time. This is stricter than the FDR of 5% that e-LOND gives, but it leans on the test where e-LOND leaned on normal days without autocorrelation. It departs from the words of P 2.10, which ask for e-LOND.
> 9. *Places that this entry overrides.* The lines on forward pools, slots, slot α, thresholds, e-LOND and TWF's slot: 38, 70, 88, 108, 183, 184, 186, 187, 275, 294, 349, 353, 455, 684, 689, 696, 703; and the slot numbers in lines 332, 333, 590, 628, 641. The review log keeps its wording.

If TWF should keep a share, it is 0.5625% for each of the four sources (rule 3k). One source then has 51% instead of 56% (dense) and 14% instead of 18% (deciding), and the bound does not cover TWF: with a fill rate of 0.9 the plain t passed 4.5 times too often.

## What stays unknown

- **Real forward days.** Their skew, episodes and link between losses and volatility are not known here. The in-sample differences would show them; this study was not allowed to read market data.
- **3e and 3i were designed after the judged results.** 3e answers the check. 3i answers a failure of 3e that I found myself. The five added null types are my choice, and the next check may find another.
- **Not simulated for 3i**: correlated records (bounded through 3e) and first looks that are not 28 days after the start (measured with 3e's statistic: at most 1.03 times the level).
- **The registered recycling has the same gap** for records made at different dates: by hand, about 6.0% instead of 5% in the sources pool.
- HV1-M's return harm bound is not simulated. "Program" means this file and later ones; V0.11's vault records keep their own α. Papers are cited from memory.

Files: `study.py` (first study, evaluation), `repair.py` (everything after the check), `results.json`, `results.csv`, `repair.json`.
