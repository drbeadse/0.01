# Pre-registration, 8.1 research round (written 2026-11-14, before any result was computed)
Costs everywhere: 0.25% fee per side (the user's CEX.IO account) + 0.05% slippage per side, no interest on idle cash (the real spot account earns none).
Judged period: 2022-01-01 .. last available day (minute data to 2026-11-08; the bot's own V7 daily history to 2026-11-14).
Secondary (reported, not a gate): 2016-01-01 .. 2021-12-31.

R1  "V7 in spot, net"  (14ט): during V7's short window (core target <= 25%) the spot account holds 0% BTC instead of the core target;
    otherwise identical to V7's core. Baseline: V7 core only in spot (same costs). Pass = ALL of:
    (a) higher final value from 2022; (b) max drawdown not worse by more than 2 points; (c) better in >= 3 of the 5 calendar years 2022..2026.
    Same test for the V8 candidate's core (volatility-scaled target, 40% vol target) as a second, separate verdict.

R2  "exit when the price moves against the position" (14י): core BTC is sold when the 5-minute close falls below the day's lower level
    whose touch probability is p (p = 20% or 10%, level from trailing 30-day volatility, multiplier calibrated on 2016-2021 so the
    declared touch rate holds there); re-entry either (i) at the next 00:05 decision or (ii) when a 5-minute close is back above the level.
    4 variants. Baseline: V7 core only (spot). Pass = annual gain > 0 AND t >= 2.4 on daily return differences AND better in >= 3 of 5 years.
    A variant that costs more than 1%/year fails outright.

R3  "Range harvesting in real money": D's HARVEST lots (frozen code, unchanged rules) at 0.25% fee, run alone from 2022.
    Pass = mean net per closed lot > 0 with t >= 2.4, AND the sleeve (lots + idle cash) ends above cash, AND >= 3 of 5 years positive.
    Open lots at the end are marked to market.

R4  "target points from similar situations" (14ז): every hour from 2022, find the 200 most similar hours in 2016..(t-30 days)
    by 7 known-before features (7d vol, 1d vol, close vs 7d mean, close vs 30d mean, position in the 7d range, hour, weekday).
    Plan from the analogs: buy limit at the analogs' 25th-percentile low of the next 4h, target at the analogs' median high, exit at 4h.
    Trade only if the analogs' own expected net (after 0.6% round trip) is > 0. Pass = mean net per trade > 0 with t >= 2.4 and >= 3 of 5 years positive.

R5  exploration budget (14ח): simulation, no gate. With 1$/week of expected loss, how many 10$ cautious entries per week, and how many
    weeks until a method that truly earns +0.2% per round trip is told apart (t >= 2) from one that loses -0.6%.

No parameter is tuned on 2022+. Anything that fails stays in shadow in 8.1; nothing that fails goes to real money by default.
