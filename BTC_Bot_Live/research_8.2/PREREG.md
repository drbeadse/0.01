# Pre-registration, 8.2 research round (written 2026-11-14 23:10 Israel time, before any result was computed)
Costs: spot 0.25% fee per side + 0.05% slippage per side (the user's CEX.IO spot account). Margin (CEX.IO, public figures, not checked
against the user's tier): 0.1% to open, 0.1% to close, rollover 0.005% per hour (0.12% per day) on the short notional, leverage 1x.
Judged period: 2022-01-01 .. last available day. Secondary (reported, and a gate only where written): 2016-01-01 .. 2021-12-31.
Baseline for R7 and R9 is "V7 core in spot" (what the real account runs): V7's daily long target, no short, same costs.
No parameter is tuned on 2022+. Every variant is reported, including the ones that fail.

R6 (14ו, re-run with the margin costs) "V7's short window through margin":
    V7 core in spot + a 1x margin short whose size is V7's own short fraction (paper short USD / paper value), changed at the
    next open like the core. Pass = ALL of: (a) final value from 2022 higher than V7 core in spot; (b) max drawdown not worse by more
    than 2 points; (c) robustness: with the single most profitable short trip removed (its days replaced by "no short"), final value
    still >= V7 core in spot. Reported: years, trips, worst adverse move inside a trip (liquidation distance at 1x).

R7 "account-level drawdown control" (keep gains, do not wait for the loss):
    When equity falls X below its running peak, BTC is cut to f x V7's target (f = 0.5 or 0), from the next open. It returns to the
    full target when a daily close is above the highest close of the previous 20 days (then the peak resets to current equity).
    X = 10% or 20%. 4 variants. Pass = ALL of: (a) max drawdown from 2022 better by >= 5 points; (b) final value >= 95% of the
    baseline; (c) on 2016-2021 max drawdown also better and final >= 90% of the baseline.

R8 "profit lock on harvest lots":
    The 8.1 harvest sleeve (frozen D rules, k1 m2 widen1, 20 lots max), plus: once the 5-minute high since a lot's entry reaches
    entry x (1 + a x (target/entry - 1)), the lot gets a floor at entry x (1 + 2 x fee + 0.2%); a 5-minute low at or below the floor
    sells the lot at the floor minus slippage. a = 0.5 or 0.75. 2 variants. Pass = ALL of: (a) sleeve final value from 2022 higher than
    the harvest without the lock; (b) better in >= 3 of the 5 years 2022..2026; (c) mean net per closed lot > 0 with t >= 2.4.

R9 "partial take-profit at the top of the range":
    When a 5-minute high touches the day's upper level with touch probability p (p = 20%, i.e. the top of the 80% range, or 10%;
    level = open x exp(k x sigma30), k calibrated on 2016-2021 so the touch rate holds there), a fraction q of the core BTC is sold at
    the level (q = 25% or 50%); the next open's normal rebalance buys back to target. 4 variants.
    Pass = annual gain vs baseline > 0 AND t >= 2.4 on daily return differences AND better in >= 3 of 5 years.

R10 "AI forecasting" (can a learned model predict direction?):
    Walk-forward gradient boosting (sklearn HistGradientBoosting, fixed settings), refit every 1 January on all earlier days from 2012,
    ~40 features known at the daily close (returns 1..90 days, volatility 7..90, range position, distance from 20/50/200-day means,
    volume ratios, weekday, on-chain from cm_btc.csv: active addresses, hash rate, MVRV-like ratio where present).
    Targets: sign of the next 1-day return, sign of the next 7-day return (judged on non-overlapping weekly samples).
    Baseline = always predict the majority class of the training years. Pass (per target) = ALL of: (a) hit rate from 2022 above the
    baseline by >= 2 points; (b) one-sided binomial p < 0.01 against the baseline rate; (c) Brier score below the climatology Brier.
    A pass only allows the model into shadow, never into money directly.
