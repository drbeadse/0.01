import json
I=[]
def a(item,sev,what,why,fix): I.append(dict(item=item,severity=sev,what=what,why=why,fix=fix))
S='serious'; M='minor'
# ---------------- lost
a('LOST 2.5 + 4.2 + 4.3 + owner line 7: the size condition blocks true proposals',S,
 'Sec. 2.5 allows a proposal only if "not explained" is smaller than the realised amount of the cause. A missed day without a change of the target has a realised amount of exactly 0, and the core decides only about 14 times a year. So most true missed days cannot pass. bar2.py does not contain this condition. The table of 4.3 and "98 times in 100" are for a different rule than the one in the text. The realised amount is price times gap, so price does enter bar A, against "No price enters either bar" (4.2).',
 'P(7 missed days hold no decision) = (1-14/365)^7 = 76%. Own run (attack_sim/ac.py, 4,000 records of 2 years), proposal in year 1 / within 2 years: 12 missed days a year 72%/95% without the condition, 27%/50% with it; 18 days 98%/100% against 47%/72%; 26 days 100%/100% against 62%/87%. With 0.2 bp a day of "not explained", 18 days give 38%/61%. With "not explained" at 0 the test reads 0 < 0 and fails. F19 (7 missed days give a row) would fail in most cases.',
 'Compare "not explained" with the average cost of the cause (price list), or with a fixed limit in bp. Name the window of the sums (28 or 182 days). Then run bar2.py again with every condition of 4.2 and 2.5 inside and correct 4.3 and owner line 7.')
a('LOST 2.4 + 4.4 + F13: `data_late` never fires for the case that `late_target` repairs',S,
 'The design reads "taken" from the moment st.core.day changes. When the on-chain data is late, the plan still carries the decision day and a stand-in target. `_core` takes both at once (c.update(target, day, pending)) and only marks c["standin"]=True. The day therefore changes on time, the delay is 0, there is no `late` row and no `data_late` reason. The true target arrives later through `_late_target`, without a change of the day.',
 'Read in app/livebot.py `_core` and `_standin`/`_late_target`. Bar A would show 0 bp on exactly the days that the proposal "turn late_target on" is about. F13 fails on the code as it is. A second gap: `late_target` acts only when the late target is lower, but the price list is an average over buys and sells. A third: it is not said which target the paper core uses on such a day.',
 'Record a second clock: the time at which the plan first carried the day\'s own value (no `onchain_hold.held`). Measure the delay on that clock, for sells only. Define that the paper core uses the true value from 00:05 on, set when it is known. If that is too much, take this proposal out of the list.')
a('LOST 1.2 + rule 5: a healthy bot turns the light "the account closes" red',S,
 'The paper core compares its share with the target only at 00:05. The real core does it every hour: a gap inside the band sets recheck_at = now + 1 hour. When the price moves the share more than 2% away during the day, the real core trades and the paper core does not. The gap is then just over the 2% limit of rule 5 and lands in `no_reason`.',
 'Own run of a perfect bot without costs or delays (ac.py, 200 years per cell). At a target of 50% and a yearly volatility of 50%: money in `no_reason` on 4.4% of days, days marked open 2.7%, light red on 17% of days. At a volatility of 80%: 11.1%, 8.2% and 63%. At targets of 25% or 75%: red on 10% to 36%. While the light is red no cause may become a proposal. ident2.py never modelled the band, so it could not see this. At targets of 0% or 100% the effect is absent.',
 'Let the paper core look every hour with the same band, or give this gap a row of its own ("rebalanced inside the day"). Add a test: a perfect bot with a 50% target over 52 weeks keeps the light green.')
a('LOST 2.7 table and E8: two of the made-up cases put money in the wrong row',M,
 '"300 of 500 filled at the bid, then +1%" is shown as waiting 5.00 and fill price -3.04. By the time of the fill it is waiting 2.00 (only 200 were unfilled during the rise) and fill price -0.04. The total of 1.96 is right in both.',
 'The coins at the start of the interval are used for the whole interval, so 3 dollars of price move after the fill are booked as "fill price" and again, with the other sign, as "waiting". E8 would freeze this as the correct answer. In live running the error is small, because a row is written at each step with a fill. After a break it is not.',
 'Cut the interval at the fill, with the middle of the book at that time (not with the fill\'s own price, or the row "fill price" is always 0). Correct the case and E8.')
a('LOST E5 against 2.7: a deposit in the middle of a fall is not 0 in all rows',M,
 'E5 demands exactly 0 for a deposit "at any point of a fall". That holds only if the target is 0%, or if the deposit is counted at the end of the interval, as in the table.',
 'Example: 1,000 with a target of 50%, 400 more at -2.5% of a fall to -5%. The paper core buys 200 at once, the real core has not bought yet: lost = -5.13, a gain, in waiting, gate or minimum. The text under the table says this correctly, the test says the opposite.',
 'Reword E5: 0 at the moment of the deposit. After that the uninvested part goes to the normal rows with the tag "deposit". Add the example above as a test.')
a('LOST 2.3/2.5: a crash, and what one lost fill does',M,
 'The feed lives in memory and is drained every 60 seconds. A crash (not a clean stop, which E11 tests) loses up to a minute, with any fill in it. The coins are right after the restart, the fill row is missing.',
 'A 500 dollar fill in an account of 1,000: a resting fill 4 bp inside leaves 2 bp in `books`, a crossing fill at 0.25% leaves 12.5 bp. The 28-day limit is 10 bp. One crash can so hold the light red for 28 days. Dropped copies of a full queue do the same.',
 'Build fills from the journal or orders_life when the day is closed, not from the feed. Add a hard kill between the fill and the drain to the tests.')
a('LOST 2.2 + decision 9 + E1: the closing test proves nothing',M,
 'In ident2.py `unexpl_books` is calculated as the total minus all other rows. So "rows equal total" is true by construction. Decision 9 says that it is not a remainder.',
 'What is really tested is that `books` is near 0 in clean worlds. That test is there and is good. But the sentence "the causes add up to the cent" says nothing about whether the causes are right: a wrong rung moves money between rows and the sum still closes (the design says so in 2.2).',
 'Calculate `books` a second way: balance change minus the order log, without the ladder. E1 then compares two independent numbers. Say in owner line 2 that the sum always closes and that the split rests on the bot\'s own records.')
a('LOST: gaps in the definitions',M,
 'Not defined: k4 when the share drifts inside the band (old target times money, or the old coins); where the paper core\'s daily targets come from for days on which the PC was off; a hand sale whose price cannot be read from one balance change (several trades); a deposit in bitcoin (`flow_of` returns a dollar value only); in bar B, "minus the list at the configured wait if the order was waiting normally".',
 'With "old target times money" every daily drift of up to 2% is booked as missed or late on a late day.',
 'One sentence and one test for each. Unknown price of a hand sale: mark the interval, do not guess.')
a('LOST owner line 9: "a real fault cannot hide"',M,
 'The design\'s own table says the opposite for faults that hit only orders.',
 '4.3, bar B: with 5% of the decisions missed a proposal comes in 13% of first years, with 10% in 32%. The alarm for a single case is elsewhere (`app/slo.py`).',
 'Write: "a fault that comes back shows up here with its reason; a single one is reported at once by the alarm that exists already".')
# ---------------- gate
a('GATE 3.2 + owner lines 2, 3, 8 + the card: the number does not see whether the harvest works',S,
 'x is what a day\'s fills were worth at the end of the same day. The harvest earns or loses by buying low and selling days or weeks later. That part is a change of the Bitcoin share, and x takes it out by construction. So x measures fees and the move between the fill and the day\'s end. Owner line 3 ("closes when those trades clearly lose money"), line 8 ("a true advantage"), section 9 ("a harvest that breaks is seen") and the card ("looks at the harvest\'s buys and sales in the last year") promise more. Section 14.5 admits it, far away from the owner\'s page.',
 'Own ladder on synthetic prices (attack_sim/ag4.py). Against a constant share of the same average size, the harvest loses 13.8 points a year in a market with two-week trends and 15.7 with two-month trends. x says -1.7 and -1.2, the gate is shut on 15% and 7% of the ready dates. In a market that swings back, where the harvest\'s idea is right, it earns +7.4 points and x says -2.4. In the falls of my runs (-65%, -79%) the ladder lost 49% and 64%, and the sum of x was 0.0.',
 'Keep x, but call it what it is: "were the fills good or bad by the end of the day". Rewrite lines 2, 3 and 8, the card and the sentence in section 9. Print beside it, without a verdict, the ladder against a constant share of the same average size. Do not present a win of U1 as proof that the harvest helps.')
a('GATE 5: an omitted way of opening again, and it loosens',S,
 'Section 5 shows only closures that ended "by the numbers" ("-20: none seen"). The designer\'s own output (gate_sim/t5.txt) has a second column: closures that ended because the record had become thin while the harm went on. World "like": 28%, 35%, 46%, 44% at a harm of -2, -5, -10, -20; world "rise": 11%, 26%, 32%, 20%. It is not in the text.',
 'Then the state goes from "shut" to "not ready", and today\'s price line decides. Above the line that means buying, with no new evidence. Decision 9 ("without a fresh record nothing is loosened") is not true here. Own run (ag2.py, two worlds): at -10 27% and 63% of the closures end this way, at -20 27% and 65%. After a first closure the fourth ladder may buy on 9% to 10% of the days at -10, 5% to 7% at -20 and about 26% at -5 (a line at the start price).',
 'A shut gate stays shut until the record is ready again and m is at least -1. If the record is thin, keep "shut" and say why. Print both columns in section 5. Limit the closure by a click of the owner, not by silence.')
a('GATE 7.1 + 8 + 9: U1 was simulated with 20 lots, the ladders have about 4 to 7',S,
 'gsim.py uses N = 20 for every ladder. Only `ref` has 20 lots. `gated` and `updating` run on the shadow budget (`HV_DEF` shadow_budget 100), where N = value / (minimum x 1.02), and the design itself says that this number is small and moves with the price. All power numbers, the 17 to 32 days that differ, and "5 to 21 months more" are for 20 lots.',
 'Own run (ag3.py, 150 to 300 paths a cell, two worlds, seven years). Days a year that differ: 6 to 23 with 20 lots, 2 to 12 with 7, 1 to 8 with 4. The first reading never comes in 22% to 58%, 38% to 84% and 47% to 94% of the paths. "Ahead" within 48 months at a true +10: 11% to 31%, 3% to 7%, 1% to 2%; at +20: 29% to 50%, 10% to 12%, 4% to 5%. Even with 20 lots my power is lower than the table (33% to 47% at +10).',
 'Either give U1 its own pair of ladders with 20 lots on 10,000 paper dollars (line gate and new gate, beside the untouched trio), or repeat sections 8 and 9 with the real N and rewrite owner lines 7 and 8. With 4 to 7 lots the honest line is "this comparison will most likely never be read".')
a('GATE 4 + 10 + card: the harvest\'s history is quoted from its best side',M,
 'Only HV1\'s daily match, +1.18, is used ("+1.2 points a year", "about 0.3% a year"). The same result file holds the match at every 5-minute bar, -0.3 (-1.1 to +0.5), and at a 0.25% fee -0.5, without 2021 -0.5.',
 'research_V0.12/RESULTS.md l.28-64 and out/HV/HV_estimates.csv. The proposal text would promise a gain on a number whose stricter reading is negative. The bar-level match also has about a third of the scatter (standard error about 0.49 against 1.62), so "proof is out of reach, about 119 years" is true only for the daily match.',
 'Quote all readings in section 4 and in the card. Replace "worth about 0.3% a year" by "no gain is known: the estimates run from -0.5 to +1.2 points". Say why the daily match was chosen although it scatters three times as much.')
a('GATE 6 + owner line 5: the worst fall is left out',M,
 'The table shows 3 of the 4 runs of t4.txt and says "29 to 38 points more". The fourth run (world "like", BTC -87%) has always-buy -66%, today\'s gate -17%, the new gate -65%: 48 points more.',
 'It is the world the design calls "the one to believe" (14.3). Own run agrees in kind: falls of 65% and 79% cost 24 and 30 points more with the new gate.',
 'Add the row, write "29 to 48 points more".')
a('GATE 5: harm of 5 points is found less often, and slowly',M,
 'The owner is told that the gate closes when the trades lose money. For a loss of 5 points a year it is mostly blind.',
 'Design: shut within 12 months in 28% to 51%, within 24 in 44% to 73%. Own run: 18% to 22% and 35% to 38%. At -10 mine agrees (53% to 64% and 66% to 89%), and so do the false closures (0.015 to 0.018 a year at truth 0; the design has 0.02 to 0.03).',
 'Put one line on the owner\'s page: "a loss of 5 points a year is seen within a year in one case out of two to five".')
a('GATE 7.4: U1 is nearly HVG-buy with an error budget and a way to a proposal',M,
 'While it is ready and open, `updating` buys like `buy`. In the runs of the design (t3.txt, t4.txt) the two differ on 13% to 68% of days, and that is close to the share of days on which the gate is not ready. PREREG-2 l.677-682 registers "buy against gated, with exposure taken out" as description, "no alpha, no slot", as a re-test of HV2.',
 'This is the same question with a slightly different ladder, and now with alpha 0.025. The owner session allowed a record, a name and an error budget of its own, so it is not forbidden. But 2.9 asks to say it plainly, and with G1 the owner now has three correlated chances of up to 7.5% together for one wish, "drop the price line".',
 'Say in section 2 and on the card: "this repeats HVG-buy; allowed by the decision of 2026-12-24". Best: read U1 only together with "updating against buy". If that is near 0, a win belongs to the open line and not to the updating gate.')
a('GATE 14.9: the paper comparison is not what the account would do',M,
 'In real money a gate that stays closed for 24 hours moves the harvest\'s free cash to the core, which buys Bitcoin (`_hv_release`). The paper ladders keep it in cash.',
 'So the real alternative to an open gate is the core\'s share, not cash. The table of a long fall ("today\'s gate loses 15% to 30%") is then too kind to today\'s gate. The design says it in 14.9 but not beside the table and not in owner line 5.',
 'One sentence under the table in section 6 and on the card.')
# ---------------- lab
a('LAB 5: the check of the judge can pass without one order at the touch',S,
 'The pass rule is 30 real orders, 10 of them unfilled, too kind in at most 10%. It pools all orders. The harvest\'s orders are mostly far from the price, the core gives about 14 decisions a year. So the 30 will be far orders. They test "did the price come through". Both tests of the lab differ from today\'s rule only in the queue at the best price.',
 'A far order that the price never reached is judged right by any rule. 30 of them give 0 mistakes in 30 and a pass, and then a win may become a proposal, with the words that the judge was checked against real fills. Section 5 says that the page shows the split, but the rule does not use it. Owner line 8 ("a checked answer") has the same gap.',
 'Count only orders within 2 ticks of the best price for a proposal, 30 of them with 10 unfilled. Print the far orders as a separate check that opens nothing. Tell the owner that at about 14 decisions a year this takes years, so a proposal from this lab is unlikely soon.')
a('LAB 2 + 8: the simulated `inside_peg` is not the one in the code',S,
 'livebot._quote_alt never rests above the mean of Binance and Bitstamp less 1 bp. The half-spread is 0.01 bp in the median minute. So whenever CEX.IO is not about 1 bp cheaper than the other two, the order rests below the best bid, about 1 bp away from the reference. The simulation (lab_power*.py) has no cap at all, and its order moves only when the spread is wide. "One tick inside the spread, moving to the middle" describes the rare case.',
 'Own run with the cap (al.py, al4.py): the cap is under the best price at the start in 51% to 65% of all orders and in 57% to 84% at a narrow spread. The scatter of a day is 0.85 to 1.62 bp, not 0.2 to 0.4. The decision drift costs it more than today\'s rule: 0.96 to 1.28 bp against 0.79 to 0.83 on the average path, 2.0 to 2.8 against 1.7 at 53 bp in 4 h. The drift table of section 6 has no line for `inside_peg`. In effect it is a rule "wait until CEX.IO is cheap against the others", the idea of B5.6\'s basis window, which failed and is final. V0.06 test 9 is older and was never run, so it is allowed, but the kinship is not named.',
 'Repeat the simulation with the cap and a gap between the venues. Add the drift line. Rewrite the rule in one true sentence, name B5.6 beside it, and say that the Binance price is in USDT. Print the share of orders under the cap at every look.')
a('LAB 8: the table of months leaves out the lab\'s own second condition',M,
 'A win also needs a plain daily t of -3.75 (section 7, point 3). lab_power3.py counts only the -5.0.',
 'Own fixed-b code (ac2.py), true gain 2 bp, within a year: scatter 8 bp 81% without the condition and 73% with it; scatter 12 bp 46% (the number in the table) against 27%. So "8 bp: 364 days" becomes "not in a year". If days are alike (correlation 0.3), 5 bp needs 252 days and not 168, and 8 bp reaches 55% in a year (al2.py). At 2 to 3 bp, which both simulations give, the table holds: 84 days.',
 'Run the table again with all six conditions and one row with correlated days.')
a('LAB owner line 6: "a difference of 0.02% is then normally seen"',M,
 'True only if the scatter of a day is at most about 3 bp, which is a result of invented markets. And a verdict is not a proposal.',
 'The design\'s own table: 168 days at 5 bp, a year or more at 8 bp. The check of the judge (section 5) comes on top. In my runs both tests ended as "no difference that matters" at 84 days in 36 of 36 records each, which is also what the design expects.',
 'Write: "the first verdict can come after 3 to 4 months if the days are quiet, later if not. Most likely it says: no difference that matters. A proposal needs also 30 real orders at the best price."')
a('LAB 1: "I found no earlier arm on the re-pricing step. Every file has it fixed at 15 minutes"',M,
 'Not true for the bot. app/statemachine.py l.28-30 and config.example.json (state.exec) set 10 minutes in a turbulent market and 5 in a crash or a dislocated one. `_chases` uses them when that part is enforced.',
 'It was never tested, so r5 is still allowed. But "today\'s rule" is then not always 15 minutes, and r5 is what the bot already does in two states.',
 'Correct the sentence. Put the state table and its switch into the record\'s key. Mark the hours in which the live rule would not be 15 minutes.')
a('LAB 2: r5 and the kill switch',M,
 '"At most 8 orders in the first hour, the switch trips above 12" counts one chase alone. `_kill_check` counts every order the bot placed in the hour, the harvest\'s and the modules\' too. Refused post-only orders count as well, and 5 refusals in 30 minutes also trip it.',
 'With r5 only 4 orders an hour are left for everything else. When the switch trips, new buys stop for 30 minutes, on the day of a decision. That risk is not in the measured cost.',
 'The lab counts for each hour how many orders the bot really sent and would send with r5. The card for r5 shows how often it would have passed 12. No proposal if that is not 0.')
a('LAB 6: the average path makes waiting look cheaper than it was',M,
 'The drift part replays the average of 144 decisions on every hour. The real moves are a few very large ones: the median at 24 h is 29 bp, the average 90. The cost of waiting bends upward with the move.',
 'Own run (al3.py): the average path costs `today` 0.83 bp and r5 0.52. The same average made of one move of 272 bp in ten decisions costs 2.13 and 1.20, about 2.5 times as much. The three paths of the design all have the same shape and do not cover this.',
 'Add a fourth path: the same average from few large moves. Say on the card that the drift part is a lower estimate.')
a('LAB 7: "no difference" is read first, but it is not said for which judge and fee',M,
 'Three judges and two fees give six series. A win needs all of them. For "no difference that matters" no judge is named.',
 'If only the main judge at 0.25% is meant, a test closes for good while another judge still shows more than 2 bp. A builder must guess, and guesses after the hash are not allowed.',
 '"No difference" needs all six inside 2 bp. If they disagree, the outcome is "depends on the judge".')
# ---------------- cross
a('ALL: load on the money path, API, disk, orders',M,
 'I found no way in which one of the three sends or changes an order, none has a value "on", and none calls the exchange. Disk is about 60 MB a year before packing, nearly all of it from LOST. But LOST and GATE each allow themselves 1 ms at the 99th percentile in the money step, beside the twins and the trio. Nobody adds them up. All three have `shadow` as default, while LOST 6.3 says that it is measured on the PC "before it is switched to shadow".',
 'With the default on, the first measurement happens in the live money step. The lab\'s replay runs in the same Python process. `checkpoint` helps between hours of replay, not within one.',
 'One common budget for all shadow work in a step, measured with everything on. Default `off` for the first install, or an automatic switch-off after the first 1,000 steps over the budget. A `checkpoint` inside each hour of replay as well.')
a('ALL: false proposals a year, the whole chain',M,
 'Each design gives its own number. No page gives the sum the owner will live with.',
 'Own runs without any effect: LAB 0 false wins for either test in 36 records of a year, and 0.0% to 0.5% per test and year in 1,500 runs a cell. GATE U1: 0 of 1,800 runs without skill (300 paths, two worlds, three numbers of lots), 1 of 1,800 at exactly 0, each up to seven years long. LOST: 0 by construction, since only real faults are counted. So the new items add well under 1% a year. Nearly all false alarms will come from G1, unchanged: 5% by its rule, and 14.8% in a market that rises like V7\'s (P l.356).',
 'One line in the common plan with these four numbers, and the sentence that G1 is the weak one.')
a('ALL: what I recomputed and could not refute',M,
 'These hold: the price line 68,583 and the "rerun" above 88,918; 0 of 30 and 1 of 46 for the 10% limit; 303, 49 and 13 events for 2, 5 and 10 bp; 154 and 200 cases for one cause; 7, 9, 12, 21 and 61 days for bar A; bar A without the extra condition (11%, 72%, 98%, 100%); 84 days at a scatter of 2 to 3 bp; about 6 months until the gate is ready (arithmetic); the rate of false closures; no change of target from the size forecast; no test of "at once", 15 minutes or 1 hour.',
 'Scripts: /tmp/claude-0/s/396923183262/scratchpad/v13/attack_sim (ag*.py gate, al*.py lab, ac*.py lost), synthetic series only, one thread, about 6.5 minutes in all. Not simulated again: bar B, and the 17 and 31 false proposals of the first rule (only read in bar_out.txt). My worlds are invented too: they check the logic and the size of the numbers, not the market. Runs of 150 paths have an error of about 4 points. Disclosure: while I read B5, rows of the sealed year stood in the same tables; no number here uses them.',
 'Nothing to do. Keep these parts.')
R=dict(verdict='needs changes',issues=I)
json.dump(R,open('/tmp/claude-0/s/396923183262/scratchpad/v13/attack.json','w'),ensure_ascii=False,indent=1)
print(len(I),sum(i['severity']=='serious' for i in I))
