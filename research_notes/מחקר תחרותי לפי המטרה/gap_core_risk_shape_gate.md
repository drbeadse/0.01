# A pre-registered history gate (stage B) for spot-core risk-shape candidates, and the value of the on-chain feed

Study notes. Scripts and data: `/tmp/claude-0/s/396923183262/scratchpad/goal_research/core_risk_shape/`.
No repository code was changed. The frozen V7 code (`frozen/reverse_bot_v7.py` and the V2-V6 modules it loads) is read with importlib, as the
engine does. User exports and u13 were not opened.

Status: section 0 (PRE-REGISTRATION) was written 2026-12-15 23:40 UTC, before any candidate below was simulated. Results are appended after it.
Nothing in section 0 is edited after results; later additions are marked "post-hoc".

> **SUMMARY (written 2026-12-15 ~23:58 UTC, after all results; section 0 below is unchanged)**
>
> **תקציר בעברית**
> - **שער ההיסטוריה (שלב B), כפי שנרשם מראש: אף מועמד לא עבר, באף רמת עמלה** (0%, 0.10%, 0.25%), בחשבון 85$ ובחשבון הנייר.
>   - הכשל המכריע הוא PBO של המשפחה: 0.66-0.78, והנדרש מתחת ל-0.25. בחירה בין צורות הליבה האלה לפי ההיסטוריה לא מחזיקה: צורות עם חשיפה נמוכה מנצחות בחצאים של שוק דובי, וצורות עם חשיפה מלאה בחצאים של שוק שורי.
>   - v7z ו-v7q שומרות על התשואה ומקטינות את CVaR, אבל שיפור הירידה המרבית לא מובהק (p=0.28), וב-2022-2025 הירידה שלהן עמוקה ב-2.6-3.7 נקודות מזו של V7ns.
>   - ההרכבים וגודל לפי תנודתיות חותכים את הירידה, אבל מאבדים 4-44 נקודות CAGR.
> - **C8 (חצי v7z וחצי אנסמבל TSMOM R3) הוא כמעט-מעבר יחיד.**
>   - הוא עובר כל תנאי פרטני בשלוש העמלות בחשבון 85$: ירידה מרבית 49.3%- מול 65.5%- (p=0.001), CAGR 2.0- נקודות, Sharpe 0.13+, Calmar 1.40 מול 1.08, ואותו סימן ב-2018-2021 וב-2022-2025.
>   - בבדיקה בדיעבד הוא מנצח את V7ns ב-92% מחלוקות חצי-מדגם.
>   - הוא נכשל רק ב-PBO של המשפחה, ובחשבון הנייר הוא על הגבול (CAGR 3.7-).
>   - בשנה השמורה: ירידה 18%- מול 30%-, ותשואה נמוכה ב-3.7 נקודות.
> - **לכן אין כרטיס קדימה עם מסלול לכסף.** נרשמו 4 הצללים שכבר הוצעו (קניית קריסה, סולם רחב, לוג פער מול Binance, מצטט MM בלי הון), כל אחד עם alpha 0.0125 מתוך 0.10, ובנוסף רשומת תצפית של C8 בלי מסלול לכסף.
> - **ממצא חשוב על הלולאה:** בשינוי ליבה, מבחן ה"נזק" הקדימה עיוור, ותקציב ההפסד של 2% הוא רעש.
>   - מבחן הנזק תופס נזק אמיתי של 20 נקודות בשנה רק ב-1% מהמקרים תוך שנתיים.
>   - תקציב ההפסד נפגע מרעש בלבד ב-49%-80% מהמקרים תוך שנה.
>   - צעדי 10%/25% של הרמפה לא ניתנים לביצוע ב-85$.
>   - לכן ההחלטה על C8 או v7z היא החלטה של המשתמש לגבי תיאבון סיכון, לא קידום סטטיסטי.
> - **התוצאה המפורסמת (Sharpe 1.56, ירידה 19%) שוחזרה:** Sharpe 1.51, ירידה 20.7%-, מ-2015.
>   - הסיבה היא חשיפה נמוכה: תנודתיות 17% מול 54%. גודל לפי תנודתיות מוסיף לכל היותר 0.10 Sharpe ב-BTC ו-0.05 ב-ETH, בשניהם לא מובהק.
>   - Calmar זהה לזה של V7ns. אין סתירה עם המחקר הקודם.
> - **On-chain: להשאיר.**
>   - בלעדיו: 6.9- נקודות CAGR ו-0.085- Sharpe, והירידה ב-2022-2025 עמוקה ב-21 נקודות. אף אחד מההפרשים לא מובהק.
>   - MVRV נושא את רוב הערך.
>   - הנתונים הופכים את המסלול לרגיש: איחור של 3 ימים מזיז שנה בודדת ב-15-30 נקודות.
>   - כשהזנה חסרה שבוע או יותר, בערך פעם אחת מתוך 5 היעד שגוי, ובערך פעם אחת מתוך 10 הפער הוא 50 נקודות או יותר. זה מסביר את שתי הקפיצות 50%→0%, ושתיהן היו הפעלה מחדש מול קובץ ישן ב-180 יום.
>   - הגיבוי:
>     - נתיב שני לאותו API של Coin Metrics.
>     - MVRV חינמי (bitcoin-data.com או blockchain.com), רק אחרי בדיקת ההתאמה.
>     - לא המראה ב-GitHub: הוא נעצר ב-2026-05-24.
>   - כלל התקלה: המצב המופחת הקיים (טוב כמו מודל בלי on-chain), אף פעם לא החזקה ארוכה של היעד האחרון. בנוסף, השחזור צריך להחזיר את זנב ה-cm_live.
>
> **English summary**
> - **Stage B, as pre-registered: no candidate passes at any cost level** (Z, S10, S25), real-85 and paper alike. The binding failure is
>   the family PBO (0.66-0.78 vs < 0.25 required).
>   - v7z/v7q keep CAGR and cut CVaR, but their MaxDD gain is not significant (p 0.28) and is reversed in 2022-25 (-2.6 to -3.7 points).
>   - Trend blends and vol sizing cut drawdowns but cost 4-44 points of CAGR.
> - **C8 = 50% v7z + 50% R3 is the only near-miss.** It passes every per-candidate condition at all three costs at 85 USD and beats
>   V7ns on Calmar in 92% of half-splits (post hoc).
>   - IS: MaxDD -49.3 vs -65.5 (p 0.001), CAGR -2.0, Sharpe +0.13, Calmar 1.40 vs 1.08, same sign in both sub-periods.
>   - It fails only the family PBO, and it is marginal at the paper setting.
>   - HO: MaxDD -18% vs -30%, return 3.7 points lower.
> - **Register:** no risk-shape card with a route to money. The 4 shadows are frozen with alpha 0.0125 each (0.05 of 0.10 spent), plus a
>   C8 observation record.
> - **Loop finding:**
>   - For core risk-shape changes the harm e-process is blind: 1.1% kill within 730 days at a true -20 pts/yr.
>   - The 2% loss budget fires on pure noise in 49-80% of years.
>   - The 10/25% ramp steps cannot be executed at 85 USD.
>   - So adopting C8 or v7z is a user risk-preference decision.
> - **The published vol-sized trend result is reproduced:** P1 from 2015 gives Sharpe 1.51 and MaxDD -20.7%. It comes from low
>   exposure, not from a Sharpe gain from vol sizing (+0.10 BTC, +0.05 ETH, never significant). Calmar equals V7ns's.
> - **On-chain feed: KEEP.**
>   - Value: +6.9 points CAGR and +0.085 Sharpe; MVRV carries most of it; nothing is significant.
>   - It adds path sensitivity: a 3-day lag moves single years by 15-30 points.
>   - Outages of a week or more end on a wrong target 1 time in 5, 50+ points wrong 1 time in 10.
>   - Backup: a second CM fetch path, then a free MVRV source behind the consistency check. The GitHub mirror stopped 2026-05-24.
>   - Outage rule: reduced mode, as now, never a long hold. The restore must carry the cm_live tail.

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
## 1. Checks before any candidate (2026-12-15 23:38-23:44 UTC)
- `vol_core/check_neutral.py` re-run: the sibling transform reproduces V7 and V7ns exactly (max |diff| 0.0, identical ledgers, 0% and
  the original CEX.IO fees).
- This study's transform (`scripts/lib2.py`, per-bar minimum order) with neutral settings reproduces frozen V7ns and v7z exactly at all
  three cost levels (max |diff| 0.0, identical ledgers; `scripts/check.py`).
- C9b patch: the patched quarterly model (fit on F, predict on a copy of F) with an identity copy reproduces V7's raw core target exactly
  (max |diff| 0.0). C9a/C10 builds change only the core target; every other input is identical to the base build.
- Paper-setting C0, C1, C3, C4 reproduce the sibling numbers (C0 IS CAGR 71.42 / Sharpe 1.28 / MaxDD -65.51; v7z 68.60 / 1.36 / -60.43;
  R3 64.96 / 1.35 / -59.91; R5 52.57 / 1.28 / -48.80).
- Size of the real-85 minimum (median share of equity per year): 0.1-0.2% in 2014-2016, 2-3% in 2018-2020, 14.7% in 2021, 7-9% in
  2022-2023, 19.6% in 2024, 31.7% in 2025, 22.3% in 2026. At 2024-2026 prices a 25-point V7 step on an 85 USD account is often below
  the minimum.

## 2. In-sample results (2014-01-01 .. 2025-12-08), written before the HO was opened
Scripts: `scripts/build_eq.py` (all series), `scripts/gate_is.py` (log `out/gate_is.log`).

### 2.1 What each candidate did (real-85, cost Z)

| | CAGR % | Sharpe | MaxDD % | CVaR 5% (daily, %) | Calmar | Ulcer | Longest under water (d) | Vol % | core trades/yr | range buys/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| C0 V7ns | 71.0 | 1.27 | -65.5 | -6.59 | 1.08 | 24.4 | 698 | 53.5 | 23 | 32 |
| C1 v7z | 68.1 | 1.35 | -60.4 | -5.57 | 1.13 | 22.6 | 873 | 46.3 | 26 | 0 |
| C2 v7q | 69.8 | 1.35 | -61.1 | -5.75 | 1.14 | 22.7 | 702 | 47.6 | 26 | 24 |
| C3 R3 | 65.7 | 1.36 | -59.9 | -5.37 | 1.10 | 27.0 | 771 | 44.3 | 112 | - |
| C4 R5 | 51.7 | 1.27 | -51.2 | -4.77 | 1.01 | 28.1 | 1,050 | 38.7 | 41 | - |
| C5a R5 vol 25% | 26.5 | 1.37 | -26.8 | -2.11 | 0.99 | 12.5 | 1,048 | 18.4 | 17 | - |
| C5b R5 vol 40% | 38.4 | 1.39 | -32.5 | -3.07 | 1.18 | 15.4 | 965 | 25.8 | 27 | - |
| C6 V7ns+R5 | 67.2 | 1.28 | -61.2 | -6.23 | 1.10 | 23.1 | 659 | 50.3 | 49 | 38 |
| C7 v7z+R5 | 62.2 | 1.38 | -46.7 | -5.00 | 1.33 | 23.0 | 940 | 41.2 | 51 | 0 |
| **C8 v7z+R3** | **69.0** | **1.40** | **-49.3** | -5.33 | **1.40** | 23.3 | 714 | 44.3 | 103 | 0 |

De-risk frontier for comparison (k x C0, daily rebalanced, costless): k = 0.9: CAGR 64.2 / MaxDD -60.7; k = 0.8: 57.2 / -55.6;
k = 0.7: 50.1 / -50.1; k = 0.6: 42.9 / -44.2; k = 0.5: 35.6 / -37.8 (Sharpe 1.27 throughout, Calmar falls from 1.08 to 0.94).
At the same IS drawdown (about -50%), C8 keeps 69.0% CAGR and C7 62.2%, against 50.1% for simply holding 70% of V7ns. In sample, the
trend blends buy drawdown much more cheaply than de-leveraging does.

### 2.2 The gate, real-85 (primary)
G1: p = max(p_MaxDD, p_CVaR), Holm over 9 at 0.05. G2: dCAGR >= -3 and dSharpe >= -0.05 (point). G3: dMaxDD > 0 and dCVaR > 0 in
2018-21 AND 2022-25. G4: family PBO (Calmar) < 0.25. G5: DSR >= 0.95.

**Cost Z (0% + 2 bp).** PBO across C0-C8 = **0.696** (Calmar), 0.738 (Sharpe), 12,870 CSCV splits: **G4 fails for the family.**

| | dMaxDD [90%] p | dCVaR p | G1 | dCAGR [90%] | dSharpe [90%] | G2 | dMaxDD / dCVaR 2018-21 | 2022-25 | G3 | G5 (DSR) | stage B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | +5.0 [-2.7, +17.5] 0.28 | +1.02 0.000 | fail | -2.9 [-15.5, +8.5] | +0.08 [-0.06, +0.22] | pass | +17.1 / +1.53 | **-3.7** / +0.51 | fail | 1.00 | **FAIL** |
| C2 | +4.4 [-1.7, +14.8] 0.28 | +0.83 0.000 | fail | -1.1 | +0.08 | pass | +12.5 / +1.26 | **-2.6** / +0.48 | fail | 1.00 | **FAIL** |
| C3 | +5.6 [-7.1, +22.9] 0.33 | +1.22 0.000 | fail | **-5.3** | +0.09 | fail | +11.9 / +1.67 | **-3.3** / +0.77 | fail | 1.00 | **FAIL** |
| C4 | +14.2 [-3.1, +27.8] 0.042 | +1.82 0.000 | fail (0.042 > 0.010) | **-19.3** | -0.00 | fail | +28.4 / +2.42 | **-2.8** / +1.24 | fail | 1.00 | **FAIL** |
| C5a | +38.7 [+21.0, +49.2] 0.000 | +4.47 0.000 | pass | **-44.4** | +0.10 | fail | +48.4 / +5.56 | +10.8 / +2.45 | pass | 1.00 | **FAIL** |
| C5b | +33.0 [+11.0, +41.2] 0.000 | +3.51 0.000 | pass | **-32.6** | +0.11 | fail | +46.3 / +4.58 | +5.6 / +1.70 | pass | 1.00 | **FAIL** |
| C6 | +4.3 [-1.7, +9.1] 0.065 | +0.36 0.000 | fail | **-3.8** | +0.00 | fail | +4.3 / +0.29 | **-0.5** / +0.35 | fail | 1.00 | **FAIL** |
| C7 | +18.8 [+0.6, +24.8] 0.000 | +1.58 0.000 | pass | **-8.8** | +0.11 | fail | +26.7 / +2.14 | +1.7 / +1.01 | pass | 1.00 | **FAIL** |
| C8 | +16.2 [-2.0, +22.3] 0.001 | +1.26 0.000 | pass | -2.0 [-17.2, +10.9] | +0.13 [-0.05, +0.30] | pass | +21.3 / +1.73 | +0.3 / +0.73 | pass | 1.00 | **FAIL (G4 only)** |

**Cost S10 (0.10%).** PBO 0.660 (Sharpe 0.739): G4 fails. Per candidate: C1 and C2 pass G2 (dCAGR +0.7 / +1.9, dSharpe +0.11 /
+0.10) but fail G1 (p 0.28) and G3 (2022-25 MaxDD -2.2 / -1.1); C3, C4 fail G1-G3; C5a, C5b, C7 pass G1 and G3, fail G2 (CAGR -40, -29,
-5.2); C6 fails G1 (p 0.079) and G2 (-3.9); **C8 passes G1 (p 0.002), G2 (+0.7, +0.15), G3, G5: fails only G4.** Stage B: no pass.

**Cost S25 (0.25%).** PBO 0.728 (Sharpe 0.855): G4 fails. C1, C2: G2 pass (-0.5 / +0.5), G1 fail (p 0.42 / 0.50), G3 fail (2022-25
-1.0 / -1.0); C3, C4 fail; C5a, C5b, C7 pass G1, G3, fail G2; C6 passes G2 (-2.99, +0.02) but fails G1 (0.245) and G3 (2018-21 MaxDD
-1.3); **C8 passes G1 (p 0.008 against a Holm level of 0.0083), G2 (-1.9, +0.10), G3, G5; fails only G4.** Stage B: no pass.

### 2.3 Paper setting (secondary, does not gate)
Same picture, PBO 0.73 / 0.72 / 0.78 (Calmar; Z / S10 / S25). At Z, C8 FAILS G2 (dCAGR -3.72, outside the 3-point margin) and G3
(2022-25 dMaxDD -0.08); it passes G1-G3 at S10 (dCAGR -1.56) and fails G2 at S25 (-4.82). So C8's per-candidate pass is at the margin
and depends on the account setting. C1 and C2 fail exactly as in real-85.

### 2.4 Deflation and the effective number of trials
59 series (vol_core's 32 registered + 1 post-hoc available as a series, competitive's 9, this study's 17 including C0, P1, P2 and the
frontier) cluster into **N_eff = 10** groups at correlation > 0.9 (complete linkage). The clusters are informative in themselves: every
vol-target, band and lag variant of V7 is one cluster with C0, C9 and C10; the range-buy-off family (v7z, v7q, C7, C8) is a second;
R3/R5/C3/C4 a third; C5a/C5b/P1/P2 a fourth; V8-spot, the strong vol targets, the drawdown brakes and C6 a fifth. var(SR_day) across
clusters 9.3e-5. DSR >= 0.995 for every candidate and fragility check at every cost: deflation does not separate them (12 years of daily
data, Sharpe 1.2-1.4, only 10 effective trials). G5 is passed by all and decides nothing.

### 2.5 Why the family PBO fails (POST-HOC diagnostic, no new strategy; `scripts/diag_posthoc.py`)
- CSCV picks the best-Calmar member in one half of the blocks and checks its rank in the complementary half. The halves are complements,
  so a half rich in bear years is paired with one rich in bull years. Low-exposure members (C4, C5a, C5b) win the bear halves and come
  last in the bull halves; full-exposure members do the opposite. The IS winner lands in the bottom half OOS in 70% of splits.
- Restricting the family post hoc to the near-full-exposure members (C0, C1, C2, C3, C6, C7, C8) still gives PBO 0.635 (Calmar) / 0.566
  (Sharpe) at Z: choosing AMONG similar shapes is not reliable either.
- Pairwise against C0 (12,870 half-splits, Calmar, real-85, Z): C8 beats C0 in 91.9% of halves, and when it beats C0 in one half it
  beats it in the complementary half 91.1% of the time; C7 84.4% / 81.5%; C2 82.7% / 79.1%; C1 77.1% / 70.4%; C3 58.9% / 37.6%;
  C6 49.3% / 22.7%; C4 44.0% / 13.6%; C5a 48.9% / 13.6%. At S25: C8 86.8% / 84.8%.
- Reading: the registered gate fails because selecting among these shapes overfits; it does NOT show that C8 is worse than C0. The
  pairwise evidence for C8 (and to a lesser degree C7, C2) is consistent. But this was looked at after the gate failed and cannot
  change the verdict.

### 2.6 Rule-only candidates at 85 USD
The fractional rules lose a lot to the minimum order: C4 at real-85 vs paper: IS MaxDD -51.2 vs -48.8; C5a -26.8 vs -21.8; and in the HO
year (section 3) C4 -15.0% vs -5.4%, C5b -14.8% vs -5.1%. At 2024-2026 prices the minimum (20-32% of an 85 USD account) blocks most of the
ensembles' 1/6 and 1/12 steps, so the account follows the signal late and in lumps. A free-ensemble core is a worse fit for an 85 USD
account than V7's 25-point steps.

## 3. Held-out year 2025-12-09 .. 2026-12-08 (opened once, 2026-12-15 23:52 UTC, `scripts/holdout.py`, flag `out/HO_OPENED`; NON-VIRGIN)
BTC fell about 48%. On-chain data end 2026-05-24 for every V7-family run (reduced mode after that, section 0.2).

| real-85 | Z: return % | MaxDD % | CVaR % | S10: return / MaxDD | S25: return / MaxDD | HO veto |
|---|---|---|---|---|---|---|
| C0 V7ns | -3.3 | -29.9 | -4.25 | +1.3 / -30.7 | -4.2 / -31.9 | - |
| C1 v7z | **+3.0** | -17.3 | -2.19 | +2.5 / -17.4 | +1.6 / -17.5 | no |
| C2 v7q | +2.5 | -20.2 | -2.41 | +2.5 / -20.4 | +0.8 / -20.7 | no |
| C3 R3 | -1.9 | -13.5 | -2.01 | -3.0 / -13.5 | -4.7 / -13.7 | no |
| C4 R5 | -15.0 | -17.6 | -1.57 | -15.4 / -18.0 | -16.0 / -18.5 | no |
| C5a | -1.9 | -7.6 | -0.91 | -2.1 / -7.7 | -2.4 / -7.9 | no |
| C5b | -14.8 | -17.3 | -1.52 | -15.2 / -17.7 | -15.7 / -18.2 | no |
| C6 | -9.3 | -27.4 | -4.02 | -5.1 / -28.2 | -10.1 / -29.6 | no |
| C7 | -3.1 | -14.1 | -1.77 | -3.5 / -14.2 | -4.2 / -14.3 | no |
| C8 | -7.0 | -18.0 | -2.24 | -7.5 / -18.1 | -8.2 / -18.2 | no |
| 0.75 x C0 | -1.3 | -23.1 | -3.19 | | | (reference) |

Paper setting, Z: C0 -4.8 / -30.8; C1 +1.4 / -18.4; C2 +1.0 / -21.2; C3 -5.2 / -15.0; C4 -5.4 / -9.1; C5a -3.9 / -6.5; C5b -5.1 / -8.7;
C6 -7.8 / -26.3; C7 -1.8 / -13.0; C8 -1.9 / -16.7; P1/P2 -1.6 / -4.5.
- No candidate is vetoed (every one has a shallower HO drawdown and a better HO CVaR than C0). It does not matter: none passed stage B.
- In the bear year the range-buy-off cores (C1, C2) did best on return AND cut the drawdown from -30% to -17/-20%. C8 cut the drawdown to
  -18% but returned 3.7 points less than C0 at real-85 (2.9 points more at paper). One year, already seen for C0-C4: descriptive only.

## 4. Independent asset: ETH (Bitstamp ETH/USD daily, 2018-07-02 .. 2025-12-08 IS; `scripts/eth.py`, log `out/eth_is.log`)

| ETH, Z | CAGR % | Sharpe | MaxDD % | CVaR % | vs ETH hold: dMaxDD (p) | dSharpe [90%] |
|---|---|---|---|---|---|---|
| ETH hold | 28.7 | 0.73 | -83.4 | -10.13 | - | - |
| R3 (C3) | 53.4 | 1.07 | -46.4 | -6.34 | +36.9 (0.000) | +0.34 [+0.01, +0.67] |
| R5 (C4) | 38.8 | 0.96 | -42.4 | -5.47 | +41.0 (0.000) | +0.23 [-0.18, +0.62] |
| C5a | 15.9 | 1.00 | -19.8 | -1.97 | +63.5 (0.000) | +0.27 [-0.22, +0.73] |
| C5b | 24.2 | 1.02 | -28.9 | -2.96 | +54.5 (0.000) | +0.29 [-0.17, +0.72] |

- All four rules "generalise" by the registered definition (lower MaxDD and CVaR than holding, Sharpe not lower) at Z, S10 and S25.
- Vol sizing on ETH (C5a/C5b vs R5): dSharpe +0.036 [-0.21, +0.28] and +0.053 [-0.15, +0.28], CAGR -23 and -15 points: the same as on
  BTC (C5a/C5b vs C4 +0.10/+0.11, not significant). Vol sizing trades return for drawdown about one-for-one; it adds no reliable Sharpe.
- HO (ETH -54.3%): R3 -9.0%, R5 -9.4%, C5a -2.8%, C5b -4.7% (MaxDD -19.3 / -15.9 / -7.4 / -11.7 vs -60.4).
- Disclosure: while checking the ETH download (before the ETH HO opening) four December-2026 ETH closes were printed. No rule result
  was seen.

## 5. The published vol-sized trend result, reconciled (P1/P2, descriptive)
- P1 (nine Donchian lookbacks 5-360 days, 0.25 / 90-day vol, cap 1, daily rebalancing, paper, Z), from 2015-01-01: **Sharpe 1.51,
  MaxDD -20.7%, CAGR 26.8%, vol 16.7%.** C5a from 2015: Sharpe 1.58, MaxDD -21.8%, CAGR 32.2%. The published "Sharpe about 1.56,
  MaxDD 19%" is reproduced on this bot's data.
- P2 (cap 2, leverage) is identical to P1: BTC's 90-day vol is almost never below 25%, so the cap never binds. Leverage is not the
  explanation.
- What explains it: (a) the start year. From 2014 (BTC -58% in 2014) the same rules give Sharpe 1.40 (P1) and 1.43 (C5a, paper).
  (b) Exposure. A 25% vol target keeps the position near a third of the account (vol 17-19% against 39% for R5 and 54% for V7ns). That
  is where the shallow drawdown comes from, at half or less of the CAGR. Calmar from 2015: P1 1.29, C0 V7ns 1.31.
- So there is no contradiction with the sibling finding. Vol sizing adds +0.10 Sharpe at most on BTC and +0.04-0.06 on ETH, never
  significant. The high published Sharpe is a property of the trend ensemble in 2015-2025 (R5 1.42, V7ns 1.41 from 2015), scaled
  down. A volatility-sized trend bot is a low-exposure version of what V7ns already earns. At 85 USD it is also hard to execute:
  P1 trades about 350 times a year.

## 6. The on-chain (Coin Metrics) inputs: value and dependency

### 6.1 Value (IS, real-85, Z; bootstrap 90% intervals)
| | CAGR | Sharpe | MaxDD | dCAGR | dSharpe [90%] | dMaxDD | dCVaR | 2022-25 dMaxDD | confirmed target = C0 | target changes/yr |
|---|---|---|---|---|---|---|---|---|---|---|
| C0 (with on-chain) | 71.0 | 1.27 | -65.5 | | | | | | 100% | 13.9 |
| C9a no on-chain ever | 64.1 | 1.19 | -65.0 | **-6.9** | **-0.085** [-0.22, +0.03] | +0.5 | -0.14 | **-21.4** | 78.2% | 14.5 |
| C9b permanent reduced mode | 68.2 | 1.21 | -62.6 | -2.7 | -0.068 [-0.22, +0.07] | +2.9 | -0.28 | -17.6 | 79.8% | 14.0 |
| C10a on-chain 3 days late | 69.5 | 1.23 | -64.9 | -1.5 | -0.040 [-0.15, +0.07] | +0.5 | -0.17 | -6.6 | 88.5% | 13.6 |
| C10b on-chain 7 days late | 66.8 | 1.22 | -67.1 | -4.2 | -0.055 [-0.14, +0.02] | -1.6 | -0.08 | -4.7 | 86.5% | 13.6 |
| C9c (post-hoc) no MVRV in the value percentile | 70.3 | 1.25 | -64.7 | -0.7 | -0.023 | +0.8 | -0.14 | | 87.5% | |
| C9d (post-hoc) MVRV only | 69.2 | 1.26 | -62.0 | -1.8 | -0.012 [-0.09, +0.06] | +3.5 | -0.01 | | 89.9% | |

At S25 the loss from dropping on-chain is larger (C9a: dCAGR -9.1, dSharpe -0.13). HO year (reduced mode for C0 after 2026-05-24):
C0 -3.3%, C9a -18.8%, C9b -26.4%, C9c -16.7%, C9d -32.7%, C10a -30.3%, C10b -31.5%.
- The on-chain inputs are worth about +7 points of CAGR a year and +0.085 Sharpe in sample, and most of their protection came in
  2022 (dropping them: -50 points in 2022, MaxDD 2022-25 21 points deeper). MVRV carries most of it (C9d within 0.012 Sharpe of C0).
  None of these differences is significant on its own (intervals include 0).
- They also make the core's yearly path sensitive. Yearly return of a perturbation minus C0 (post-hoc, real-85, Z): C10a (data 3 days
  late) -27.9 points in 2022, +15.4 in 2019, -16.6 in 2020; C9a +35.6 in 2024 and -49.8 in 2022; 2017 differences reach +/-100-370
  points. A 3-day delay of the same information moves single-year results by 15-30 points. The HO-year gaps above (-15 to -30 points)
  are of the usual size. Read the on-chain "value" as a weak average gain bought with real path sensitivity.
- They do NOT cause extra target changes: C0 changes its confirmed target 13.9 times a year, the no-on-chain core 14.5.

### 6.2 Outage simulation (descriptive; every IS day as an outage start; `scripts/outage.py`)
Share of outages whose last day ends on a different confirmed target than the full-data core (and the share where the gap is >= 50 points):

| outage length | engine's reduced mode (now) | reduced + 3-day hold (oc_hold, now) | fallback to C9a | hold the last full-data target |
|---|---|---|---|---|
| 1 day | 0.7% (0.3%) | 0.7% | 0.8% | 3.8% (2.2%) |
| 3 days | 2.5% (1.4%) | 2.5% | 3.1% | 11.4% (6.7%) |
| 5 days | 11.5% (6.8%) | 10.1% (5.9%) | 12.5% | 19.1% (11.2%) |
| 7 days | 14.1% (8.0%) | 14.1% | 15.2% | 25.7% (15.6%) |
| 14 days | 18.6% (9.8%) | 18.6% | 20.3% | 41.9% (27.4%) |
| 30 days | 19.9% (10.1%) | 19.9% | 21.6% | 56.1% (39.1%) |
| 180 days | 19.6% (10.4%) | 19.6% | 21.0% (11.2%) | 71.1% (49.3%) |

- Outages of 1-3 days barely matter: the 5-day confirmation absorbs them. From a week on, about 1 outage in 5 ends on a wrong target and
  about 1 in 10 is 50+ points wrong. That is the size of the two real incidents (50% -> 0% on 2026-11-25 and 2026-12-01). Both were
  180-day "outages": a fresh folder without cm_live fell back to the frozen file, which ends 2026-05-24.
- The engine's reduced mode is as good a fallback as a model that never used on-chain (14-20% wrong vs 15-21%), so the reduced mode is
  not a broken state. Holding the last full-data target is the worst rule at every length beyond one day. The 3-day hold neither helps
  nor hurts (one point better at 5 days).
- Expected extra target changes per outage: +0.06 (7 days) to +0.18 (180 days), plus the trade back when the data return. At 0% fees a
  wrong round trip costs about 4 bp of the traded amount; the real cost is the exposure error while it lasts.

### 6.3 Verdict on the on-chain feed (deliverable 3)
**KEEP the on-chain inputs** (pre-registered rule 0.9: dropping them costs 6.9 points of CAGR and 0.085 Sharpe at Z, both outside the
margins, and 9.1 / 0.13 at 0.25%). The evidence is weak (no single test is significant) and the dependency adds path noise. But nothing
here shows that dropping them would help, and dropping them would change the frozen strategy.
- **Backup sources, in order:**
  1. The same Coin Metrics community API through a second network path (the user's PC and a second host or relay). Same metrics, same
     definitions, no new consistency risk.
  2. For MVRV only (the input that carries most of the value, C9d), BGeometrics' free endpoint (bitcoin-data.com/api/v1/mvrv: daily
     JSON, no key, last 4 years, 8 requests an hour) or blockchain.com's MVRV chart (JSON download). Use either only after it passes the
     engine's existing consistency check (>= 99% identical confirmed targets over the overlap). A different vendor's realized cap is
     not Coin Metrics'. A partial frame (MVRV present, the rest missing) is a state the models were never tested in.
  3. NOT the GitHub mirror (github.com/coinmetrics/data): its last commit is 2026-05-24, and the bot's frozen file is that commit's
     btc.csv, byte-for-byte in every used column.
  Hosts checked from here and blocked: community-api.coinmetrics.io, api.blockchain.info, bitcoin-data.com, mempool.space,
  api.coingecko.com. Sources: https://bgeometrics.com/api/ , https://portal.bgeometrics.com/bguser/free-features.html ,
  https://www.blockchain.com/explorer/charts/mvrv (search summaries only).
- **Outage rule:**
  - (a) Up to 3 days stale: do nothing new (the 5-day confirmation absorbs it; the current 3-day hold may stay).
  - (b) After that, run the engine's reduced mode, which is what happens today (pre-registered pick between (ii) and (iii): the C9a
    fallback, 15-21% wrong, beats holding, 26-71% wrong; the existing reduced mode is equal or one point better and needs no code).
    Never hold the last target longer.
  - (c) The two real incidents were restarts, not outages. The restore must bring back the last cm_live rows and the consistency-check
    result, so that a new folder never starts 180 days stale. The 9.9.10 two-hour wait is a stopgap.
  - (d) Alert at 2 days (exists). After 14 days, tell the user that about 1 in 5 decisions in this state differs from the full-data core.

## 7. The forward register (deliverable 2), frozen 2026-12-15 23:54 UTC (`out/forward_cards.json`, `scripts/cards.py`)
**No candidate passed stage B, so no risk-shape card with a route to money is issued.** The register holds the four already-proposed
shadows, plus one observation record for C8 (post-hoc recommendation, labelled as such).
Common fields: vault fwd_2026_12; forward window from 2026-12-16 00:00 UTC (the freeze date; vault days 2026-12-13..15 are not used);
evaluation dates 2027-01-10 and every 28 days; bench = the bot's v7ns ledger; costs measured / 0.10% / 0.25%; harm e-process: mSPRT
(seqtest.py form, r = 0.1) on y = -(d + 0.274 bp/day), variance floored at the card's own tracking error, >= 20 nonzero days and
28 days, kill when e >= 20 with mean(y) > 0; ramp 0 -> 10 -> 25 -> 50 -> 100% of the deviation with the 4.5 conditions;
alpha wealth 0.10 for the year, no earn-back.

| card | kind | change (short) | benefit test, alpha_i | time box | route to money | sha256 (first 16) |
|---|---|---|---|---|---|---|
| OBS-C8-v7z+R3 | risk-shape, OBSERVATION ONLY (failed stage B on G4) | 0.5 x v7z target + 0.5 x R3, frozen V7 engine | none (alpha 0); harm only, floor 112.3 bp/day | 730 d | none from this card | 23cd817fcb91ad30 |
| SH-crashbuy-MR4-60 | return shadow, zero capital | idle USD: buy after -4% in 60 min, sell at +1% or after 4 h | T5 e-process, e >= 80, alpha 0.0125 | 730 d | 1-lot live test via the ramp | f3b0378bbd0bd2a9 |
| SH-ladder-EMA1440-g2-K5 | return shadow, zero capital | 5 lots on idle USD at EMA-1440 x (1 - 0.02 i), sell at +2%, no stop | T5, e >= 80, alpha 0.0125 | 730 d | as above (needs 62-117 USD idle) | 54c9056b5db53b6d |
| SH-leadlag-gap10 | return shadow, zero capital | log the CEX.IO-Binance gap; hypothetical taker when \|gap\| >= 10 bp, scored 1.5 s and 5 min later | e >= 80 AND >= 600 trades AND > 0 with the 2 bp model; alpha 0.0125 | 180 d | execution-timing use first | 94b9db8251775c79 |
| SH-mm-quoter-touch | return shadow, no key, no orders | hypothetical touch / one-tick-inside quotes, conservative queue fills | e >= 80 on excess over 50% hold, + realizable 5-min markout > 0, + > 0 at 0.10%; alpha 0.0125 | 90 d | 1-lot live test with a daily stop, new card | 4ac538c44aa0e913 |

Alpha spent 0.05 of 0.10; 0.05 kept for G2/LLM cards during the year (loop 4.9 allows at most 4 money-relevant shadows at once; the C8
record has no test and is not counted). Each shadow keeps its original fixed-sample rule as a necessary condition. The fee watchdog (W9)
switches every shadow off at the first fill with a fee above 0.

### 7.1 What the loop's forward machinery can and cannot do for a CORE risk-shape change (post-hoc, IS data; `scripts/cards.py`, `scripts/lossbudget.py`)
- **The harm e-process is blind at core scale.** C8 - V7ns has a daily tracking error of 112 bp (21.5%/yr). Simulated from the IS excess
  (block bootstrap, 2,000 paths): the e >= 20 kill fires within 730 days in 0.0% of paths at a true harm of 5 or 10 points a year, and
  in 1.1% at 20 points a year (median 510 days when it fires). A forward harm test cannot protect against plausible harm from a core
  blend in two years.
- **The 2%-of-account loss budget is a coin flip on noise.** With zero true difference, the cumulative excess of the C8 deviation
  touches -2% within 365 days in 15.6% of paths at s = 0.10, 49% at s = 0.25, 67% at s = 0.50 and 80% at s = 1.0; within 28 days, 30% at
  s = 1.0 (C1: 10 / 44 / 63 / 74%; C7: 18 / 53 / 71 / 83%). A risk-shape ramp under 4.5 would be rolled back by noise, not by harm.
- **The 10% and 25% steps cannot be executed at 85 USD.** A 10% step of C8's deviation (at most 50 points) is 5 points of exposure,
  far below a minimum order of 14-31% of equity.
- Consequence: for core risk-shape changes, the loop's stages C and D measure noise. The decision has to rest on stage B (history) plus
  an explicit risk preference of the user. Forward monitoring should check mechanism invariants: the core follows its intended target
  within one lot, and the exposure and drawdown stay inside the candidate's IS distribution. Return-excess e-processes do not do this.
  The loop spec (4.4/4.5) should say so. The loss budget should scale with the card's tracking error (for example 3 sd x sqrt(days)),
  or not apply to risk-shape cards at all.

## 8. Conclusions for the goal
1. **Stage B, as pre-registered: no candidate passes at any cost level.** The binding failure is the family PBO (0.66-0.78, required
   < 0.25). Selecting among these core shapes on history does not hold up: low-exposure shapes win bear halves, full-exposure shapes win
   bull halves. Failures per candidate:
   - **C1 v7z and C2 v7q** keep the return (dCAGR -2.9 / -1.1) and lower the CVaR significantly. But the MaxDD gain is not
     significant (p 0.28), and in 2022-25 their drawdown is 2.6-3.7 points WORSE than V7ns. That breaks the stability condition at all
     three costs.
   - **C3 R3 and C4 R5** cost 5-19 points of CAGR.
   - **C5a/C5b vol-sized R5** cut MaxDD from -65% to -27/-33% and cost 33-44 points of CAGR.
   - **C6 (V7ns + R5)** cuts almost nothing: its range buy adds the risk back.
   - **C7 v7z + R5** costs 8.8 points of CAGR.
   - **C8 (50% v7z + 50% R3)** is the one near-miss. It passes every per-candidate condition at all three costs on the 85 USD account:
     MaxDD -49.3% vs -65.5% (p 0.001), CVaR -5.33 vs -6.59, CAGR -2.0 points, Sharpe +0.13, Calmar 1.40 vs 1.08, the same sign in
     2018-21 and 2022-25. Post hoc, it beats V7ns on Calmar in 92% of half-sample splits. But it fails the family PBO. At the paper
     setting it misses the CAGR margin (-3.7) and the 2022-25 sign (-0.1). In the bear HO year it cut the drawdown (-18% vs -30%) and
     returned 3.7 points less.
2. **What this means for "profit at controlled risk".** The history says the cheapest way to cut V7ns's drawdown is to replace the
   range buy (and half the core) by a free trend ensemble. In sample this keeps about 69% CAGR at a -49% drawdown, where de-leveraging
   V7ns would keep only 50%. The history cannot certify it (PBO), and the forward machinery cannot test it either (section 7.1). This is
   therefore a **user decision about risk appetite**, not a statistical promotion. If the user wants a lower drawdown now:
   - C8, implemented as a target overlay;
   - or simply v7z/v7q, already shadowed in the bot: about the same CAGR, a lower CVaR, and a better bear year, but no reliable MaxDD gain.
   If not, V7ns stays. Either way, nothing here justifies an automatic promotion.
3. **The vol-sized trend result is reproduced and explained:** Sharpe 1.51 / MaxDD -20.7% from 2015 (P1). The cause is low exposure,
   not a Sharpe gain from vol sizing (+0.10 BTC, +0.05 ETH, never significant). Calmar equals V7ns's. At 85 USD the rule-only
   ensembles execute poorly (HO C4 -15% vs -5% at paper).
4. **On-chain feed: keep it**, with a second CM fetch path as the backup, an MVRV-only free source behind the consistency check as the
   last resort, reduced mode as the outage rule, and a restore that carries the live CM tail. Losing the feed for a week or more gives a
   wrong core target about 1 time in 5. It explains both real 50% -> 0% flips, which were restarts into a 180-day-stale file.
5. **For the loop spec:** risk-shape cards for the core need a different stage C/D. The harm e-process is blind, the 2% loss budget is
   noise, and the 10%/25% ramp steps cannot be executed at 85 USD.

## 9. Variant count, failures and honesty notes
- Pre-registered: 9 candidates + 4 fragility + 1 frontier + 2 paper-like (P1, P2) + 4 ETH rule runs + 1 outage simulation = 21.
  Post-hoc: 2 on-chain ablations (C9c, C9d) = **23 variants**. Post-hoc diagnostics with no new strategy: PBO sub-family, pairwise
  half-split persistence, yearly differences, harm-test calibration, loss-budget simulation (5). Cumulative on this core: 35 (vol_core)
  + 9 (competitive) + 23 = 67 (N_eff 10 among the 59 BTC series clustered).
- The HO year was opened once by this study (flag `out/HO_OPENED`, 2026-12-15 23:52 UTC). It is non-virgin for C0-C4 and now opened
  for C5-C10, P1, P2 and the ETH rules too.
- My expectations in 0.11 that were wrong: (a) C9b (reduced mode) is NOT clearly worse than C9a and makes no extra target changes;
  (b) C8 came much closer than the 10% prior; (c) the family PBO, not G1/G2, became the binding constraint.
- A known weakness of G1: the stationary-bootstrap MaxDD test resamples 20-day blocks, so it cannot reproduce multi-month drawdown
  paths. MaxDD p-values are therefore rough. CVaR is the better-estimated statistic.
- Limits:
  - On-chain data after 2026-05-24 are unreachable from here (cm_live is in the user's exports, not opened), so the live core's HO is
    not reproducible.
  - The real-85 account is a constant-size abstraction (the minimum is set against 85 USD at every date).
  - Fills are at the 00:05 UTC 5-minute close + 2 bp; partial fills and queue are not modelled.
  - ETH execution is at the next daily open.
  - Web numbers for the Zarattini paper come from search summaries (abarbon.com, tradingstrategy.ai and concretumgroup.com are blocked).

Files (all under `/tmp/claude-0/s/396923183262/scratchpad/goal_research/core_risk_shape/`):
- Scripts: `scripts/lib2.py`, `check.py`, `onchain_build.py`, `rules.py`, `build_eq.py`, `stats2.py`, `gate_is.py`, `outage.py`,
  `eth.py`, `onchain_ablation.py`, `holdout.py`, `diag_posthoc.py`, `cards.py`, `lossbudget.py`.
- Logs: `out/gate_is.log`, `out/outage.log`, `out/eth_is.log`, `out/onchain_ablation.log`, `out/holdout.log`, `out/diag_posthoc.log`,
  `out/cards.log`, `out/lossbudget.log`.
- Data: `out/eq_all.pkl`, `out/onchain_inputs.pkl`, `out/onchain_ablation.pkl`, `out/gate_is.pkl`, `out/ho_results.pkl`,
  `out/eth_eq.pkl`, `out/forward_cards.json`, `out/HO_OPENED`.
- Downloads: `dl_cm/cmdata/csv/btc.csv` (GitHub mirror), `dl_eth/*.json` (Bitstamp ETH/USD).
