# Automatic rule enforcement and reliability engineering for automated trading: money rules, development rules, trading rules as bots, and more (V0.11 design knowledge)

Written 2026-12-16 for the domain research of the charter (`00_charter.md`, section 1 item 3 and section 2 row 1). Scope: what regulators,
industry bodies, reliability engineering and open-source practice know about making rules enforce themselves, and what of it fits a
~85 USD (also 250 and 1,000 USD) CEX.IO spot BTC bot on a 4 GB Windows PC. This note builds on, and does not repeat:
`research_notes/ביקורת מלאה של הבוט והמערכת/web_reliability_architecture.md` (bots' order machines, invariants, kill layers, testing
pyramid, config safety), `research_notes/מחקר תחרותי לפי המטרה/gap_invariant_fault_coverage.md` (the planned invariant layer I1-I12/O1-O8
measured on a 49-scenario fault catalogue), and the sibling note `patents_formal.md` (its H1/H6/H7 collar, P&L-explain and throttle
hypotheses and R1-R10). Where those already cover a point, this note only points to them.

**Access limits of this session (read first).** The web was not reachable for this note: the shared WebSearch budget was already used up
when this researcher started, and every host tried by WebFetch (eur-lex.europa.eu, www.law.cornell.edu, www.sec.gov, fia.org, sre.google,
martinfowler.com) is outside the session's network allowlist. Following the tool's instruction, no further hosts were tried. So:
- **(K)** marks a source cited from the model's own knowledge of it. The URL is the canonical place to verify it; it was **not fetched in
  this session**. Wording is paraphrase unless it is in quotation marks, and quotation marks are used only for short phrases the model is
  confident about. Exact figures and article placements marked "verify" must be checked before they go into the Hebrew report.
- **(F)** marks a finding that an earlier session fetched or saw in a search summary, cited through the earlier note.
- **(C)** marks a fact read in this session from the repository's public code (`BTC_Bot_Live/app`, `tests`, `.github`). No file in
  `state/`, `secrets/` or any export was opened.
- To verify the (K) items, allow eur-lex.europa.eu, www.sec.gov, www.ecfr.gov, www.finra.org, fia.org, www.fca.org.uk, sre.google,
  martinfowler.com, www.usenix.org and github.com in the session network settings.

Evidence grades follow the charter: **[E]** out-of-sample or replicated evidence, **[P]** partial / single source / in-sample / single
case, **[N]** tested and failed, **[?]** claim without evidence. Almost nothing in this domain is a return claim: the evidence is
regulation (what supervisors require after incidents), incident reports (single cases, [P]), and software-engineering studies (some
[E] within their own domain, [P] when transferred to a trading bot). In-sample/out-of-sample, after-cost and post-publication decay
(McLean-Pontiff) do not apply to these claims unless a line says otherwise. **Charter section 3 boundary:** a drawdown brake and price
stops on the core are [N] as *trading rules*. Nothing below proposes a loss-based halt of the core as a way to earn more. The brakes in
this note are **integrity brakes** (they fire on evidence that the system is wrong) and **blast-radius limits** (they bound the damage of
a bug), and they are judged on detection, false alarms and cost against V7ns, not on alpha.

---

## Q1. What regulators and industry bodies require of automated trading controls (SEC 15c3-5, MiFID II RTS 6, FIA, FINRA, UK, MiCA), and what the incidents behind them teach

### Takeaway
The regulatory canon is consistent and maps almost one-to-one onto "money rules inside the running bot". It asks for: **automated pre-trade
controls that reject orders** (credit/capital thresholds, price collars, maximum order value and volume, message limits, duplicate checks);
a **kill functionality** that cancels all unexecuted orders at once; **real-time monitoring** with fast alerts by someone independent of
the strategy; **post-trade reconciliation**; **controlled deployment** of new algorithms under predefined limits; **separate testing
environments**; **recorded, approved changes**; and a **periodic self-assessment**. The incidents (Knight 2012, Citigroup 2022, Mizuho
2005, B2C2 v Quoine 2017, the 2010 Flash Crash) share one lesson: a control that a human can override, ignore or forget does not
protect; a control the system enforces before the order leaves does. For this bot the biggest gap is not a missing check but that most
checks **warn instead of enforce** (default halt mode `warn`; every pause and entry block can be overridden from the page) (C).

### Cited Findings
**SEC Rule 15c3-5 (Market Access Rule, US, adopted 2010)**
- 15c3-5(c)(1): financial risk controls "reasonably designed to systematically limit the financial exposure" of the broker, including
  controls to (i) "prevent the entry of orders that exceed appropriate pre-set credit or capital thresholds", and (ii) "prevent the entry
  of erroneous orders, by rejecting orders that exceed appropriate price or size parameters, on an order-by-order basis or over a short
  period of time, or that indicate duplicative orders." — (K) [17 CFR 240.15c3-5](https://www.law.cornell.edu/cfr/text/17/240.15c3-5)
- 15c3-5(c)(2): regulatory controls, including preventing access by persons not pre-approved and authorised; 15c3-5(d): the controls must
  be under the broker's "direct and exclusive control"; 15c3-5(e): regular review of effectiveness, at least annually, with a CEO
  certification. — (K) [17 CFR 240.15c3-5](https://www.law.cornell.edu/cfr/text/17/240.15c3-5)
- The adopting release says the controls must be automated and applied **before** the order is routed (pre-order-entry), not detected
  after the fact. — (K, verify wording) [SEC Release 34-63241 (2010)](https://www.sec.gov/rules/final/2010/34-63241.pdf)

**MiFID II RTS 6 (Commission Delegated Regulation (EU) 2017/589), organisational requirements for algorithmic trading firms** — all (K)
from [EUR-Lex 2017/589](https://eur-lex.europa.eu/eli/reg_del/2017/589/oj); article numbers believed correct, sub-paragraph placement to verify:
- Art. 5: before deploying or substantially updating an algorithm, a firm must use clearly delineated development and testing methods
  that show the algorithm does not behave in an unintended manner, keeps working in stressed markets, and **can be switched off** in
  those conditions; deployment is signed off by a designated person; records of material changes (who, when, what, who approved).
- Art. 7: testing must be **separated from the production environment**.
- Art. 8 (controlled deployment): before deployment, predefined limits on (a) number of instruments traded, (b) price, value and number
  of orders, (c) strategy positions, (d) number of venues.
- Art. 9 and 10: an **annual self-assessment and validation** (with a validation report), and **stress tests** that include running
  the system at twice the highest message volume and twice the highest trade volume of the previous six months (verify the multiplier).
- Art. 12 (kill functionality): the firm must be able, "as an emergency measure, to immediately cancel any or all of its unexecuted
  orders" at any or all venues, and must be able to identify which algorithm and which trader/desk/client is behind each order.
- Art. 15 (pre-trade controls on order entry): **price collars** that automatically block or cancel orders not meeting set price
  parameters, order by order and over a specified period; **maximum order values**; **maximum order volumes**; **maximum messages
  limits**; plus **repeated automated execution throttles** that disable the strategy after a pre-determined number of repeated
  executions until a designated employee re-enables it; and market/credit risk limits set from the capital base and risk tolerance.
  Overrides of pre-trade controls are allowed only temporarily, in exceptional circumstances, with the risk function's knowledge (verify).
- Art. 16 (real-time monitoring): all algorithmic activity is monitored in real time by the trader in charge **and by an independent
  risk-control function**; real-time alerts must be generated **within five seconds** of the relevant event (verify); remedial action
  includes the kill functionality.
- Art. 17 (post-trade controls): continuous post-trade assessment of market and credit risk, and reconciliation of the firm's own
  trading logs with the information about its orders and risks provided by venues and brokers (drop copies).
- Art. 18: security and access limits (need-to-know access, protection against misuse).

**FIA and FINRA (industry and US self-regulator)**
- FIA (2024 white paper): localized pre-trade risk controls should be "the primary tools for preventing inadvertent market activity";
  maximum order size limits reject a breaching order; earlier FIA PTG guidance asks for price limits "in multiple independent pre-trade
  components", and FIA PTG firms reported using maximum order size screens, data reasonability checks and "repeated automated execution
  throttles". — (F) [FIA 2024 (PDF), via web_reliability_architecture.md](https://fia.org/sites/default/files/2024-07/FIA_WP_AUTOMATED%20TRADING%20RISK%20CONTROLS_FINAL_0.pdf);
  [FIA trading best practices (PDF)](https://www.fia.org/sites/default/files/2020-04/Trading_Best_Pratices%20-%20published.pdf)
- FINRA Regulatory Notice 15-09 groups effective practice for algorithmic strategies into five areas: general risk assessment and
  response; software/code development and implementation; software testing and system validation; trading systems (pre- and post-trade
  controls, kill switches); and compliance. It stresses cross-disciplinary review of code changes and testing before and after
  deployment. — (K) [FINRA RN 15-09](https://www.finra.org/rules-guidance/notices/15-09)
- UK FCA multi-firm review (2018): firms should keep an **inventory of algorithms**, test kill switches, and give compliance a real
  understanding of the algorithms; the PRA's supervisory statement SS5/18 sets similar expectations (governance, approval, testing,
  inventory with an owner per algorithm). — (K, verify) [FCA, Algorithmic trading compliance in wholesale markets (2018)](https://www.fca.org.uk/publications/multi-firm-reviews/algorithmic-trading-compliance-wholesale-markets)
- MiCA (Regulation (EU) 2023/1114), Art. 76: operators of crypto-asset trading platforms must have resilient systems that can **reject
  orders exceeding pre-determined volume and price thresholds or that are clearly erroneous**, with full testing (verify the paragraph).
  This is the venue-side analogue; it does not bind a retail bot but shows the same control set now applies in crypto. —
  (K) [EUR-Lex 2023/1114](https://eur-lex.europa.eu/eli/reg/2023/1114/oj)

**Incidents (each a single case: [P] evidence that the missing control matters; figures (K) unless marked)**
- **Knight Capital, 1 Aug 2012.** New code reached 7 of 8 servers; a repurposed flag woke dead "Power Peg" code on the eighth; about
  4 million executions in roughly 45 minutes; loss over USD 460 million; 97 automated emails before the open went unread; no automated
  capital-threshold control stopped the flow; no written deployment procedure or second-person review; fine USD 12 million under
  15c3-5. — (F) [SEC press release 2013-222](https://www.sec.gov/news/press-release/2013-222); (K) [SEC order 34-70694](https://www.sec.gov/litigation/admin/2013/34-70694.pdf).
  Further (K, verify): an internal account had a position limit that was not linked to any automated control, and during the incident
  technicians removed the new code from the seven good servers, which spread the fault to all eight.
- **Citigroup Global Markets, 2 May 2022.** A trader meant to sell a basket worth about USD 58 million and keyed one worth about
  USD 444 billion; part was blocked by a hard limit, but about USD 1.4 billion executed on European venues before cancellation, and
  Nordic indices fell sharply for minutes. The trader overrode a pop-up of 711 warnings of which only the first lines were visible.
  The FCA fined about GBP 27.8 million and the PRA about GBP 33.9 million (2024) for trading-control failures. — (K, all figures to
  verify) [FCA press release on CGML trading controls (URL from memory)](https://www.fca.org.uk/news/press-releases/fca-fines-cgml-27-million-failures-trading-systems-controls)
- **Mizuho Securities / J-Com, Dec 2005.** An order to sell 610,000 shares at JPY 1 instead of 1 share at JPY 610,000; the cancellation
  failed on the exchange's system; loss of roughly JPY 40 billion. Lesson: price/size reasonability checks before send, and a cancel
  path that is tested. — (K) [Wikipedia: Mizuho Securities J-Com incident (secondary)](https://en.wikipedia.org/wiki/Mizuho_Securities)
- **B2C2 v Quoine, April 2017 (Singapore).** Quoine's platform lost its external price feed (its quoting system broke after a password
  change), its book thinned, and B2C2's algorithm's deep "safety" orders filled at about 250 times the market price of ETH/BTC; Quoine
  reversed the trades and lost in court (2019; appeal 2020). Lesson: **stale data plus no price collar on either side** produces
  absurd fills; a fallback order price is itself an order that can fill. — (K, verify) [B2C2 v Quoine, SICC judgment](https://www.elitigation.sg/gd/s/2019_SGHCI_3)
- **2010 Flash Crash.** A large seller's algorithm sold 75,000 E-mini contracts (about USD 4.1 billion) targeting 9% of the previous
  minute's volume "without regard to price or time". Lesson: an execution rule bounded by volume but not by price or time can run away.
  — (K) [CFTC-SEC joint report (2010)](https://www.sec.gov/news/studies/2010/marketevents-report.pdf)
- **Crypto API-key leaks (3Commas, 2022) and phished keys used to pump thin coins (Binance, 2018).** Keys with trade permission were
  used by others to trade users' accounts. Lesson: trade-only keys, IP allow-lists where the venue has them, a dedicated sub-account,
  and fast key rotation. — (K, details to verify; no URL verified) — see Gaps.
- **Mt. Gox and transaction malleability (2014).** Mt. Gox blamed withdrawals re-sent because it tracked them by a transaction id that
  could be changed by third parties; a measurement study found malleability could explain only a small amount of the losses (about
  386 BTC). Lesson for idempotency, not for the Mt. Gox story: **never deduplicate by an identifier someone else can change; key every
  money action by your own id.** — (K) [Decker and Wattenhofer, ESORICS 2014 (arXiv:1403.6676)](https://arxiv.org/abs/1403.6676)

**This bot today (C)**
- Halt mode default is `warn` ("warning only, trading continues"); `entry` blocks new buys and allows exits; `stop` halts. A source
  comment says every pause and every entry block can be overridden from the page. — `BTC_Bot_Live/app/livebot.py` lines 118 and 830-839.
- The Risk Authority's plan field is read "defensively: a missing or broken field changes nothing" (fail-open). — `app/risk.py` docstring.
- A daily order cap (`max_orders_per_day` = 30) pauses all orders when reached, unless forced (the gap study tagged this E23
  MONEY-STUCK: it can block an exit). — `app/livebot.py` lines 37 and 1832.
- Client order ids are `'bl' + two letters + clock in ms + random digits` (not derived from the decision), so a re-derived intent after
  a crash gets a new id. — `app/livebot.py` lines 3245-3255.
- The guardian is a separate process that cancels the bot's resting BUY orders when the heartbeat or the decision loop stalls for 20
  minutes, never sells and never places orders. — `app/guardian.py` docstring.
- The authority (V0.02) freezes raises at a 20% drawdown or a 5% day loss; lowering continues. — `app/authority.py` docstring.

### Inferences
- **The RTS 6 / 15c3-5 list as the V0.11 money-rule checklist** (status from the code above and the gap study):

| control (source) | what it means for this bot | present today | gap for V0.11 |
|---|---|---|---|
| Kill functionality (RTS 6 Art. 12) | one action: cancel every 'bl' order, block new risk; keep protective sells | guardian cancels buys on stall; halt modes; consent tickets for critical actions | the manual halt cancels protective sells (gap study E35); no measured kill drill |
| Price collar, order and period (Art. 15; 15c3-5 (c)(1)(ii)) | limit price inside a band around an independent reference | `dislocated` state at 1% CEX.IO vs Bitstamp (statemachine.py) shown, not enforced | hard pre-send check, fail-closed for buys (patents_formal-H1) |
| Max order value / volume (Art. 15) | at 85 USD a single minimum lot is about 15-30% of equity, so a % cap is useless; use **plan-bounded size** | `max_order_usd` (can sit below the minimum: E05) | H1 below |
| Message limit / execution throttle (Art. 15) | orders per day and repeats per strategy, owner re-enable | 30/day cap that also blocks exits (E23) | exits exempt; per-strategy throttle (patents_formal-H7) |
| Credit / capital thresholds (15c3-5 (c)(1)(i)) | exposure within the approved envelope per sleeve | authority envelope, Risk Authority | fail-closed when the risk field is missing (H2) |
| Real-time monitoring, independent, alert in seconds (Art. 16) | checker every step in the engine **and** in the guardian | liveness, selfcheck, Telegram | independent re-check outside the executor; alert budget (H4) |
| Post-trade reconciliation (Art. 17) | three-way: venue balances, venue fills, journal | balance halt on book mismatch | P&L explain (patents_formal-H6) |
| Testing separate from production (Art. 5, 7) | mock venue, replay venue, CI on every push | `tests/mock_cex.py`, `app/replayvenue.py`, `.github/workflows/tests.yml` | deterministic simulation with fault schedules (H11) |
| Controlled deployment (Art. 8) | new rule live only under preset limits, time-boxed | loop ladder 25/50/100% | auto-expiry back to shadow (R6) |
| Self-assessment and stress test (Art. 9, 10) | monthly automatic self-assessment report; 2x peak load soak | scorecard, `tests/soak_engine.py` | one signed report (R19) |
| Change records and approval (Art. 5; FINRA 15-09) | approved manifest; 24 h wait for risk-raising changes | 24 h wait, CHANGELOG | running-code hash = approved manifest (patents_formal-R8) |
| Direct and exclusive control (15c3-5 (d)) | money rules belong to the owner, not to the AI or the lab | AI supervisor proposes | no component that proposes may edit the rules (R1) |
| Access and security (Art. 18) | trade-only key, sub-account, no withdrawals | key quarantine on a second copy | IP allow-list if CEX.IO offers it (Gaps) |
| Business continuity (Art. 14) | backups and a rehearsed restore | full backup exists | restore drill (R16) |

- **Warn vs enforce is the core design choice.** Every incident above had detection (Knight's emails, Citi's 711 warnings) without
  enforcement. The V0.11 rule bots should therefore *enforce* the integrity rules (block before send, cancel, demote) and keep "warn" only
  for rules whose cost of a false block is larger than the harm they prevent. Overrides become temporary, expiring, logged and
  owner-only, and integrity rules (collar, plan-bounded size, duplicate, stale data) are not overridable at all. [P: regulatory
  consensus plus single-case incidents]
- **Asymmetric fail policy.** RTS 6's "can be switched off" and the gap study's F1 miss point the same way: a missing or broken safety
  input must block **risk-adding** orders (fail-closed) and must never block **risk-reducing** orders (fail-open for exits). The current
  "missing field changes nothing" rule is the opposite for entries. (Tested as H2.)
- **Account-size fit.** Message limits and per-order value caps are designed for firms whose orders can move markets. At 85 USD the
  danger is not market impact but a bug that repeats, flips side or doubles size; so "plan-bounded" checks (is this order explained by
  target minus current?) carry the protection that value caps carry for big firms. At 1,000 USD a minimum lot is about 2.5% of equity
  and a per-order cap starts to mean something again.
- **Margin, futures or another venue** (charter: everything is open) would add the 15c3-5 credit-threshold family in full: leverage cap,
  liquidation-distance floor, funding-cost cap, and venue-side kill (cancel-on-disconnect, which Kraken offers (F) and CEX.IO was not
  found to offer (F)). Requires: other-venue or instrument.

### Gaps
- None of the regulatory texts could be opened in this session; article sub-paragraphs (RTS 6 Art. 15 override and throttle wording,
  Art. 16 five-second rule, Art. 10 multipliers), the 15c3-5 adopting-release wording, and all Citigroup figures must be verified.
- The FIA PTG paper "Software Development and Change Management Recommendations" (believed 2015) and the CFTC Electronic Trading Risk
  Principles (believed January 2021) are relevant to development rules but no URL could be verified; not used as sources here.
- 3Commas and Binance 2018 key-leak details, and whether CEX.IO offers IP allow-lists on API keys, are unverified.

---

## Q2. How rules enforce themselves at run time: policy-as-code, runtime verification and invariant monitors, guardian and watchdog processes, supervision trees, circuit breakers, dead-man switches, and the Simplex pattern

### Takeaway
Mature practice separates **where a rule is decided** from **where it is enforced** (OPA's policy decision point vs enforcement points),
keeps the rule language small enough to analyse (Cedar), checks properties continuously against the running system (runtime
verification), restarts failed parts from a known state with a restart budget that escalates instead of looping (Erlang/OTP, crash-only
software), isolates failing dependencies (circuit breakers), and assumes the main process can die silently (external dead-man). The
pattern that fits the user's goal best is **Simplex / runtime assurance**: complex, learning components (lab, AI, authority, sleeves) may
propose, but a small, verified safety controller (the V7ns core plus the money rules) has the last word and takes over when the proposal
leaves a verified envelope. For a 4 GB Windows PC, the right implementation is one small pure-Python rule evaluator used at three
enforcement points, not a new daemon.

### Cited Findings
- **OPA (Open Policy Agent).** OPA "decouples policy decision-making from policy enforcement": the service sends a JSON input, OPA
  evaluates Rego policies and data, and returns a decision; the service enforces it. **conftest** applies the same Rego policies to
  configuration files in CI. — (K) [OPA docs](https://www.openpolicyagent.org/docs/latest/); [conftest](https://www.conftest.dev/)
- **Cedar (AWS, open source 2023).** A deliberately small authorization language designed to be fast, safe and **analyzable**: its
  semantics are formalised and proved in Lean/Dafny, and the Rust implementation is differentially tested against the formal model;
  an SMT-based analyzer can answer questions such as "can this policy change ever allow more?". — (K) [Cutler et al., OOPSLA 2024, arXiv:2403.04651](https://arxiv.org/abs/2403.04651); [cedarpolicy.com](https://www.cedarpolicy.com/). [P: design evidence; no trading use]
- **Runtime verification** checks a running system's execution trace against a formal property (often temporal logic) with a monitor,
  without proving all executions; it is lighter than model checking and catches what testing missed. — (K) [Leucker and Schallhart,
  "A brief account of runtime verification", JLAP 2009](https://doi.org/10.1016/j.jlap.2008.08.004). NASA's Copilot generates
  constant-memory monitors for hard real-time systems. — (K) [Copilot](https://copilot-language.github.io/)
- **Simplex architecture.** A high-assurance simple controller, a high-performance complex controller, and a decision module that
  switches to the simple controller when the system nears the edge of the region the simple controller is proven to recover from. —
  (K) [Sha, "Using simplicity to control complexity", IEEE Software 2001](https://doi.org/10.1109/MS.2001.936213). The same idea is
  standardised for aircraft as **runtime assurance** (a monitor and a recovery function bound a complex function's behaviour). —
  (K) ASTM F3269 (see Gaps for URL). [P: proven in control systems; untested in trading]
- **Erlang/OTP supervision trees and "let it crash".** Workers do not defend against every error; they crash, and a supervisor restarts
  them from a known state. Supervisors have strategies (one_for_one, one_for_all, rest_for_one) and a **restart intensity**: more than
  `intensity` restarts within `period` seconds makes the supervisor give up and escalate to its own supervisor (OTP default 1 restart
  in 5 seconds). — (K) [Armstrong, PhD thesis 2003](https://erlang.org/download/armstrong_thesis_2003.pdf);
  [OTP supervisor principles](https://www.erlang.org/doc/design_principles/sup_princ.html). [P: decades of telecom use; no controlled study]
- **Crash-only software.** A program with only one way to stop (crash) and one way to start (recover) is simpler to make correct;
  recovery is exercised on every start, so it is tested. — (K) [Candea and Fox, HotOS 2003](https://www.usenix.org/conference/hotos-ix/crash-only-software)
- **Circuit breaker.** Wrap calls to a dependency; after a failure threshold, "open" and fail fast; after a timeout, "half-open" and
  let a trial call through; close on success. Bulkheads isolate resources so one failing dependency cannot starve the others. —
  (K) [Fowler, CircuitBreaker (2014)](https://martinfowler.com/bliki/CircuitBreaker.html), from Nygard's *Release It!* (book; not read here).
- **Dead-man switches.** Exchange-side: Kraken's `CancelAllOrdersAfter` cancels all orders if the client does not renew within the
  timeout (recommended: call every 15-30 s with a 60 s timeout). External: healthchecks-style Period + Grace alerting when the bot goes
  silent. No cancel-on-disconnect endpoint was found in CEX.IO's docs; CEX.IO supports GTD orders. — (F) [web_reliability_architecture.md Q5](../ביקורת%20מלאה%20של%20הבוט%20והמערכת/web_reliability_architecture.md)
- **Open-source bots' run-time rule engines.** NautilusTrader's RiskEngine checks every order before the venue (precision, max notional
  per order, submit/modify rate) and has trading states ACTIVE / REDUCING / HALTED; Hummingbot's kill switch stops on a return
  threshold; Freqtrade's Protections lock trading after loss patterns. — (F) [patents_formal.md Q2](patents_formal.md);
  [Nautilus architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/architecture.md)
- **AWS and formal methods.** Engineers used TLA+ on about ten large systems (DynamoDB, S3 and others) and found subtle design bugs
  (one needed a 35-step trace) that tests and reviews had missed. — (K) [Newcombe et al., CACM 2015](https://doi.org/10.1145/2699417). [P]
- **This bot (C):** a supervisor keeps several loops alive (`health.py`: "threads are supervised"), the guardian is a separate process,
  `liveness.py` reports stale jobs, and `statemachine.py` names operational states (data_degraded, dislocated, crash, turbulent). The
  gap study found that its L3 kill blocked a V7 exit for 355 minutes when `_guards` raised on every step (F24), and that the planned
  ladder had no rule for "restart storm" (F) [gap_invariant_fault_coverage.md 1.0 and 2](../מחקר%20תחרותי%20לפי%20המטרה/gap_invariant_fault_coverage.md).

### Inferences
- **One policy, three enforcement points.** Write the money rules once, as data plus small pure functions (a policy decision point),
  versioned with the code. Enforce them at: (1) the executor, before every send; (2) the guardian, which re-checks open orders and
  balances from the exchange with its own reader and can cancel and demote; (3) CI, where the policy has its own unit, property and
  mutation tests and where config files are checked against it (the conftest idea, in Python). OPA or Cedar themselves are not needed on
  a 4 GB Windows PC (each is another runtime to install and keep alive), but their two lessons are: decisions are pure functions of a
  JSON input (so they can be replayed and tested), and the rule language stays small enough that "does this change ever allow more
  risk?" can be checked mechanically (e.g., a property test that tightening any threshold never allows an order the old policy denied).
- **Simplex for the learning parts.** The safe controller is V7ns plus the money rules, both small and tested. The complex controllers
  (lab, AI supervisor, authority raises, sleeves) propose a target or an order; a decision module accepts it only inside the envelope
  (exposure, turnover, data freshness, plan completeness), and otherwise falls back to the safe controller's target. Recovery to the
  complex controller needs the owner (the charter's approval rule). This is the architectural form of "learn safely".
- **Supervision with an exit-preserving escalation ladder.** Restart a failing loop up to R times in T (for example 3 in 10 minutes);
  beyond that escalate to REDUCING (exits allowed, no new risk), never to a state that blocks exposure-reducing sells (the F24 lesson).
  On Windows the outermost supervisor is the OS: run the engine and the guardian as services (e.g., NSSM or Task Scheduler "restart on
  failure"), with the external dead-man as the last layer. (H6 below.)
- **Circuit breakers per dependency** (CEX.IO REST, WS, each price feed, Coin Metrics forward feed) are already proposed in
  patents_formal-R7; this note adds that the breaker state should feed the policy input (an open price-feed breaker = stale data =
  risk-adding orders denied).
- **Runtime verification in practice here** means the invariant checker of the gap study run as a monitor on every step, plus a few
  temporal properties that a step check cannot see: "every risk-adding order is followed by a terminal state within T", "after HALTED,
  no new 'bl' buy is ever sent until an owner resume event", "every daily decision is executed within X minutes". Each is a small state
  machine over the event journal.

### Gaps
- ASTM F3269 (runtime assurance) URL not verified. No published use of Simplex or runtime verification in a trading system was found
  (none could be searched for in this session).
- No measured cost (memory, latency) of OPA or Cedar on a 4 GB Windows PC was found; the recommendation to stay in Python is a judgement.

---

## Q3. Order-state integrity: write-ahead logs, event sourcing, reconciliation loops, idempotency keys

### Takeaway
The robust pattern is: **persist the intent before acting** (write-ahead / transactional outbox), **key every money action by an
idempotency key the bot derives from the intent** (so a retry after a crash is a duplicate the venue or the bot can reject),
**rebuild state from an append-only event journal** (event sourcing; LMAX), and **reconcile level-triggered**: on every cycle compare the
desired state with the venue's actual state and act on the difference, so lost or duplicated events heal by themselves (the Kubernetes
controller pattern). The bot already has atomic writes, client order ids and lookups by them (C); the missing pieces are intent-derived
ids, an outbox, and a reconcile loop whose desired state includes every approved sleeve reservation.

### Cited Findings
- **Idempotency keys.** Stripe lets clients send an `Idempotency-Key` so a retried request returns the first result instead of acting
  twice; Brandur Leach's design stores the key with "recovery points" so an interrupted multi-step request resumes rather than repeats.
  The IETF has a draft standard header for this. — (K) [Stripe blog, idempotency](https://stripe.com/blog/idempotency);
  [Leach, Implementing Stripe-like idempotency keys](https://brandur.org/idempotency-keys);
  [IETF draft-ietf-httpapi-idempotency-key-header](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/)
- **CEX.IO semantics.** An identical resend with the same clientOrderId is deduplicated; the same id with different parameters is
  rejected; requests carry a timestamp checked within about 30 s. — (F) [web_reliability_architecture.md Q2/Q6](../ביקורת%20מלאה%20של%20הבוט%20והמערכת/web_reliability_architecture.md)
- **Transactional outbox.** Write the business change and the outgoing message in one local transaction; a relay sends the message
  afterwards and marks it sent; on restart, unsent rows are re-sent (at-least-once, so the receiver must be idempotent). —
  (K) [microservices.io, Transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html)
- **Event sourcing and LMAX.** Store every change as an event; current state is a fold over events, so it can be rebuilt, audited and
  replayed. LMAX keeps business logic in memory in a single thread, journals every input before processing, and recovers by replaying
  the journal from a snapshot; determinism makes replay give the same state. — (K) [Fowler, Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html);
  [Fowler, The LMAX Architecture](https://martinfowler.com/articles/lmax.html). [P: production systems; no controlled comparison]
- **Level-triggered reconciliation.** A Kubernetes controller is "a control loop that watches the shared state ... and makes changes
  attempting to move the current state towards the desired state"; acting on state (level) rather than on each event (edge) makes it
  robust to missed events and restarts. — (K) [Kubernetes docs, Controllers](https://kubernetes.io/docs/concepts/architecture/controller/)
- **Nautilus reconciliation.** Persisted events plus venue reports are enough to rebuild state at start; unresolved client order ids are
  listed at shutdown instead of exiting silently. — (F) [Nautilus reconciliation.md via web_reliability_architecture.md](https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/reconciliation.md)
- **Tamper-evident logs.** Hash-chaining each log entry to the previous one (and periodically publishing the head) makes later edits
  detectable; Crosby and Wallach give efficient tree-based versions. — (K) [Schneier and Kelsey, ACM TISSEC 1999](https://doi.org/10.1145/317087.317089);
  [Crosby and Wallach, USENIX Security 2009](https://www.usenix.org/legacy/event/sec09/tech/full_papers/crosby.pdf)
- **This bot (C):** `atomicio.py` writes files atomically (temp file, fsync, os.replace); orders are looked up by clientOrderId and then
  in the archive (`livebot.py` 292-303); an order with no answer is kept as `unknown` and "resolved later by clientOrderId" (line 1895);
  ids are time plus random (lines 3245-3255). The gap study's E14 (IOC buy filled, process killed before save, restart) is MONEY-LOSING
  (F) [gap_invariant_fault_coverage.md 0.2](../מחקר%20תחרותי%20לפי%20המטרה/gap_invariant_fault_coverage.md).

### Inferences
- **Intent-derived client order ids.** Make the id a short hash of (decision id, sleeve, leg, attempt epoch), with the decision id itself
  derived from (bar time, policy version, target). Then a restart that re-derives the same intent produces the same id, the venue's
  identical-resend dedup or the bot's lookup-before-send catches it, and E14-type duplicates cannot occur. The attempt epoch changes only
  when the previous attempt has a terminal venue state. (H8.) This is the Mt. Gox lesson turned around: dedupe by your own id.
- **Outbox on top of the write-ahead journal** (patents_formal-R3 has the journal): the decision, the intent row and its id commit in
  one write; a single sender thread reads unsent intents, looks the id up at the venue first, then sends. The executor never calls the
  venue directly. Cheap in SQLite (WAL mode) or in an append-only JSONL with fsync.
- **Level-triggered executor.** Each cycle: desired = core target + every approved sleeve reservation (typed reasons, as the gap study
  requires, or the reconcile dismantles a working harvest); actual = venue balances and open orders; act on the difference within
  the policy. Event bookkeeping is kept for P&L and audit, not for deciding what to send. (H7.)
- **Hash-chained journal** for decisions, intents, fills, overrides and rule changes; its daily head can be anchored publicly (R15),
  which makes the forward record verifiable without revealing account data.

### Gaps
- Whether CEX.IO's dedup window for identical resends is unlimited or time-bounded is not documented in what earlier sessions read.
- No trading-specific study compares level-triggered and event-driven executors; the claim rests on the controller pattern and on the
  gap study's fault results.

---

## Q4. Development-rule bots: CI gates, pre-commit hooks, secret scanning, mutation-testing gates, policy checks on every change

### Takeaway
"Development rules" become bots when every rule is a check that runs on every change and can fail the change: pre-commit hooks locally,
the same checks plus heavier ones in CI. The evidence-backed checks are: **error-handling lint** (most catastrophic failures in
production distributed systems came from mishandled, explicitly signalled errors), **mutation testing** scoped to the changed lines
(used at Google; mutants couple with real faults), **architecture fitness functions** (import contracts so research/AI/UI code cannot
reach the exchange client), **feature-flag hygiene** (a registry, defaults off, expiry, no reuse: the Knight lesson), **frozen-file and
manifest checks**, and **secret/privacy scanners with push protection**. The bot already runs a full test suite in CI and a hand-written
mutation list (C); the gaps are the static rules and a mutation gate that finds holes the developer did not think of.

### Cited Findings
- **Error handling causes most catastrophic failures.** In 198 user-reported failures of Cassandra, HBase, HDFS, MapReduce and Redis,
  92% of the catastrophic failures resulted from incorrect handling of non-fatal errors explicitly signalled in software; in about a
  third (35%) the handler was trivially wrong (it ignored the error, aborted on an over-general exception, or held a TODO); 58% could
  have been found by simple testing of the error-handling code. Their static checker (Aspirator) found new bugs in such handlers. —
  (K, figures to verify) [Yuan et al., OSDI 2014](https://www.usenix.org/conference/osdi14/technical-sessions/presentation/yuan).
  [E within distributed systems; P for a trading bot]
- **This bot (C):** `livebot.py` has 127 `except Exception` handlers, 61 of them on lines of the form `except Exception: pass` or
  `except Exception: return ...`; `margin.py` has 21, `cexapi.py` and `guardian.py` 15 each, `risk.py` 12, `execution.py` 10
  (grep counts, this session).
- **Mutation testing.** Mutant detection is significantly correlated with real-fault detection, independent of code coverage. —
  (K) [Just et al., FSE 2014](https://doi.org/10.1145/2635868.2635929) [E within software engineering]. Google runs mutation testing on
  changed lines only and surfaces surviving mutants in code review, which keeps cost low and makes results actionable. —
  (K) [Petrović and Ivanković, "State of mutation testing at Google", ICSE-SEIP 2018](https://research.google/pubs/state-of-mutation-testing-at-google/).
  Python tools: mutmut, Cosmic Ray. — (K) [mutmut](https://github.com/boxed/mutmut)
- **This bot (C):** `tests/mutate.py` (since 9.9.22) holds a hand-written list of mutants (lookahead, missing cost, lock left open, key
  left in an error message, gross cap not enforced) and checks that the matching test fails; results ship in `app/mutation_report.json`.
  CI (`.github/workflows/tests.yml`) runs `app/checkrun.py` on every push with mock servers on 127.0.0.1 and no keys.
- **Architecture fitness functions.** Automated checks that an architectural property still holds (layering, dependency direction,
  performance), run on every build. — (K) [Ford, Parsons and Kua, *Building Evolutionary Architectures* (O'Reilly, 2017)](https://www.oreilly.com/library/view/building-evolutionary-architectures/9781491986356/)
  (book; publisher page). import-linter enforces Python import contracts (layers, forbidden imports, independence). —
  (K) [import-linter docs](https://import-linter.readthedocs.io/). Semgrep runs custom pattern rules (e.g., "no float equality on money",
  "no HTTP call outside the venue adapter"). — (K) [Semgrep docs](https://semgrep.dev/docs/)
- **Feature toggles.** Hodgson classifies toggles (release, experiment, ops/kill-switch, permission), warns that toggles are inventory
  with a carrying cost ("toggle debt"), and recommends expiry dates and limits on their number. — (K) [Hodgson, Feature Toggles (2017)](https://martinfowler.com/articles/feature-toggles.html).
  Knight's loss began with a **repurposed** flag waking dead code. — (F) [SEC 2013-222](https://www.sec.gov/news/press-release/2013-222)
- **Configuration changes are a top incident source; treat config as code.** Facebook's Configerator compiles configs from source,
  runs validators, code review and canary testing on every config change. — (K) [Tang et al., "Holistic configuration management at
  Facebook", SOSP 2015](https://research.facebook.com/publications/holistic-configuration-management-at-facebook/). [P]
- **Secret and privacy scanning.** pre-commit runs hooks before each commit; gitleaks and Yelp's detect-secrets scan for keys
  (detect-secrets with a baseline of known findings); GitHub push protection blocks pushes containing known secret formats. —
  (K) [pre-commit](https://pre-commit.com/); [gitleaks](https://github.com/gitleaks/gitleaks); [detect-secrets](https://github.com/Yelp/detect-secrets)
- **ML-system rubrics.** The ML Test Score lists 28 concrete tests and monitors (features, data, model, infrastructure, monitoring) as a
  production-readiness rubric; "hidden technical debt" names entanglement, undeclared consumers, glue code and configuration debt. —
  (K) [Breck et al., IEEE BigData 2017](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/);
  [Sculley et al., NeurIPS 2015](https://papers.nips.cc/paper/5656-hidden-technical-debt-in-machine-learning-systems)

### Inferences
- **The development-rule bot set for V0.11** (each a pre-commit hook and a CI job; heavy ones only in CI, never on the 4 GB PC):
  1. *Frozen files untouched:* a checksum manifest of `frozen/` (V7, cm_btc, rf_daily) verified on every commit.
  2. *Every change behind a switch:* a static scan finds new config keys and flags in code; each must exist in a flag registry with
     default off, owner, purpose, category (release/ops/experiment), expiry date, and must never reuse a retired name. Expired flags
     fail CI until removed (dead code is deleted, not flagged off).
  3. *Registry complete:* every rule, sleeve, family and research result referenced in code has an entry in `registry.py` and the
     strategy inventory (R5); `registry.check` already fails tests on verdict mismatches (C), extend it to missing entries.
  4. *Import contracts:* research, lab, AI, UI and report modules may not import `cexapi` or the executor; only the executor's sender
     may call the venue.
  5. *Error-handling rules:* in money-path modules, a broad `except` must log a cause code and either re-raise, return a typed failure,
     or demote; no bare `pass`. Apply to changed lines first (ratchet), then burn down the existing 61+ sites by risk. (H9 tests whether
     this would have pointed at the audit's money faults.)
  6. *Diff-scoped mutation gate:* auto-generated mutants on changed money-path lines; surviving mutants block the merge unless marked
     equivalent; the overall score may never go down (ratchet). Keep the hand-written list as a regression set. (H10.)
  7. *Secrets and privacy:* gitleaks/detect-secrets plus custom rules for this repo (CEX.IO key formats, order-id patterns, balance-like
     numbers next to account words, Windows user paths, Telegram tokens), as a pre-commit hook and a CI job, before every push to the
     public repo.
  8. *Policy tests:* the money policy (Q2) has property tests (monotone tightening; exits always allowed; integrity rules not
     overridable) that run in CI.
  9. *Upgrade tests:* state files from the previous release are loaded by the new release in CI (fixtures kept per release).
- These map to FINRA 15-09's "software development and implementation" and RTS 6 Art. 5 change records, but scaled to one owner: the
  "second person" in a one-person shop is the CI bot plus the 24-hour wait.

### Gaps
- No study was found that measures mutation testing or error-handling lint on trading systems specifically.
- Software upgrade-failure studies (believed: Zhang et al., SOSP 2021, finding many upgrade failures come from data-format
  incompatibility between versions) could not be verified; the upgrade-test recommendation does not depend on them.

---

## Q5. Trading rules as bots: per-rule isolation, schedulers, promotion pipelines (paper to shadow to live with approval), audit logs

### Takeaway
Treat each trading rule (core, harvest, swing, lab families, manual) as a separately owned "algorithm" in an **inventory**, with its own
budget sub-ledger, its own state (paper / shadow / live-small / live / retired), its own kill switch and throttle, a schedule, and an
audit trail. Promotion follows the regulatory "controlled deployment" idea (preset limits, time-boxed) and the software "canary" idea
(compare the new thing with the old on the same inputs with an automatic statistical judge), and ends with the owner's approval and the
24-hour wait. Demotion is automatic on integrity breaches or budget burn; promotion to real money is never automatic.

### Cited Findings
- **Controlled deployment** under predefined limits on instruments, order price/value/number, positions and venues (RTS 6 Art. 8), and
  sign-off by a designated person (Art. 5). — (K) [EUR-Lex 2017/589](https://eur-lex.europa.eu/eli/reg_del/2017/589/oj)
- **Algorithm inventory** with an owner per algorithm and tested kill switches (UK expectations). — (K, verify) [FCA 2018 review](https://www.fca.org.uk/publications/multi-firm-reviews/algorithmic-trading-compliance-wholesale-markets)
- **Automated canary analysis.** Kayenta (Google and Netflix) compares metrics of a canary deployment with a baseline using statistical
  tests (Mann-Whitney U per metric) and scores the canary to pass, fail or need a human. — (K) [Google Cloud blog: Introducing Kayenta (2018)](https://cloud.google.com/blog/products/gcp/introducing-kayenta-an-open-automated-canary-analysis-tool-from-google-and-netflix). [P]
- **Same code path in simulation and live.** Nautilus shares one kernel across backtest, sandbox and live; Freqtrade's dry-run uses a
  separate database; Hummingbot warns that paper trading "may overstate the return". — (F) [web_reliability_architecture.md Q6](../ביקורת%20מלאה%20של%20הבוט%20והמערכת/web_reliability_architecture.md)
- **Forward-only evaluation.** Numerai scores models only on rounds that resolve after submission; incubation of 6-12 months before
  capital (Davey); group-sequential forward tests on fixed dates (charter section 6). — (F) [methodology.md Q4](methodology.md)
- **This bot (C):** the loop's ladder raises a family in steps of 25%, 50% and 100% inside the authority's envelope, only for a route
  the user confirmed once (`authority.py`); `consent.py` gives one-time tickets with a preview for critical actions; `trials.py` keeps
  an append-only register of every trial and vault opening; `stamp.py` attaches an evidence grade to every order and recommendation.

### Inferences
- **Per-rule isolation without per-rule processes.** On 4 GB, one process per rule is too heavy. Isolation comes from: a sub-ledger per
  rule (budget, reserved cash/BTC, open orders by id prefix), a per-rule state and kill switch, per-rule throttles, and exception
  isolation (a rule's crash demotes that rule only; supervision as in Q2). The money policy checks every rule's orders the same way.
- **Promotion pipeline with machine gates and a human gate:**
  1. *Idea card and PREREG* (methodology.md) before any data; trial counter increments automatically.
  2. *Paper on history* (walk-forward, CPCV/PBO) as a filter only.
  3. *Shadow forward* in the live engine on live data, intents logged but not sent; fixed evaluation dates.
  4. *Intent-diff canary for code versions:* the new version runs beside the old one on the same recorded inputs; any unexplained
     difference in order intents blocks release (H12).
  5. *Owner approval + 24-hour wait*, then *live-small* under Art. 8-style limits (one lot, N orders/day, M% of equity, 30 days) that
     **expire back to shadow** unless renewed.
  6. *Ramp* 25/50/100% (exists), each step with its own approval.
  7. *Automatic demotion* (to shadow or REDUCING) on integrity breach, SLO budget burn (Q6) or a sequential-test failure; *retirement*
     removes the code path and the flag.
- **Schedulers.** Daily core decision, 5-minute bars, hourly reconcile, nightly simulation, weekly drills and monthly self-assessment
  each run as a scheduled job with a liveness stamp (`liveness.py` exists) and a dead-man check; a missed job is an SLO event.
- **Audit log** = the hash-chained journal (Q3) plus the inventory's change history: who (owner / CI / AI proposal) changed which rule,
  why, under which approval ticket.

### Gaps
- No public source describes a promotion pipeline for retail crypto bots beyond paper/dry-run modes; the pipeline above combines
  regulation, canary practice and the charter's rules.

---

## Q6. And more: data-quality monitors, research-hygiene enforcement, ops bots (heartbeat, backups), privacy scanners, SRE (SLOs, error budgets) and chaos testing

### Takeaway
SRE gives the missing glue: define a few **SLOs** for the bot (decision on time, tracking within one lot, data fresh, zero unexplained
orders), alert on **error-budget burn rate** over two windows (fewer false pages at the same detection speed), and let an **error-budget
policy** freeze risk-raising changes while the budget is spent. Data validation from production ML (schema, ranges, freshness, drift,
cross-source agreement) catches bad inputs before they reach decisions. Chaos and deterministic-simulation testing find the bugs that
unit tests miss. Research hygiene becomes enforceable when the tools refuse to run without a registration, count trials themselves,
and timestamp pre-registrations where nobody can backdate them.

### Cited Findings
- **SLOs and error budgets.** An SLO sets a target level of reliability; the error budget is 1 minus the SLO; while budget remains,
  releases proceed; when it is spent, releases slow or stop. — (K) [Google SRE book, Embracing Risk](https://sre.google/sre-book/embracing-risk/);
  [Service Level Objectives](https://sre.google/sre-book/service-level-objectives/). The SRE Workbook's example error-budget policy halts
  all changes except urgent and security fixes while the service is over budget for the trailing four weeks. — (K) [Error budget policy](https://sre.google/workbook/error-budget-policy/)
- **Multiwindow, multi-burn-rate alerts.** Page when 2% of a 30-day budget burns in 1 hour (burn rate 14.4) or 5% in 6 hours (burn
  rate 6), each confirmed by a short window (5 minutes and 30 minutes); open a ticket for 10% in 3 days. This improves precision and
  reset time over simple thresholds. — (K) [SRE Workbook, Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/). [P: industry practice]
- **Monitoring and alert hygiene.** The four golden signals (latency, traffic, errors, saturation); every page should be actionable and
  urgent; symptoms over causes. — (K) [SRE book, Monitoring distributed systems](https://sre.google/sre-book/monitoring-distributed-systems/).
  Blameless postmortems with tracked action items. — (K) [SRE book, Postmortem culture](https://sre.google/sre-book/postmortem-culture/)
- **Data validation for ML.** Google's TFX data validation checks each batch against a schema (types, ranges, presence), detects drift
  between consecutive batches and skew between training and serving data, and blocks the pipeline on anomalies; it reports these checks
  catching real production problems. — (K) [Breck et al., "Data validation for machine learning", SysML 2019](https://mlsys.org/Conferences/2019/doc/2019/167.pdf).
  Lightweight Python equivalents: pandera (dataframe schemas) and Great Expectations. — (K) [pandera](https://pandera.readthedocs.io/);
  [Great Expectations](https://greatexpectations.io/)
- **Stale data in crypto produced absurd fills** (B2C2 v Quoine, Q1). — (K) [SICC judgment](https://www.elitigation.sg/gd/s/2019_SGHCI_3)
- **Chaos engineering.** Define steady state, hypothesise it holds under real-world events, inject them (ideally in production),
  automate, and minimise blast radius. — (K) [Principles of Chaos Engineering](https://principlesofchaos.org/);
  [Basiri et al., IEEE Software 2016](https://doi.org/10.1109/MS.2016.60). [P]
- **Deterministic simulation testing.** FoundationDB runs the whole database in a single-threaded deterministic simulator with simulated
  network, disks and clocks and injected faults; any failing seed replays exactly; the authors credit it for the system's robustness. —
  (K) [Zhou et al., FoundationDB, SIGMOD 2021](https://www.foundationdb.org/files/fdb-paper.pdf). [P]
- **The gap-study harness already found new bugs this way:** a Hypothesis state machine with a kill between `_place` and save found a
  new bug (N1) and an escalation (N2) in about one hour of machine time. — (F) [gap_invariant_fault_coverage.md section 2, item 6](../מחקר%20תחרותי%20לפי%20המטרה/gap_invariant_fault_coverage.md)
- **N-version / back-to-back checking, and its limit.** Independently written versions can cross-check each other, but an experiment
  with 27 versions found coincident failures far more often than independence predicts, so N versions do not multiply reliability. —
  (K) [Avizienis, IEEE TSE 1985](https://doi.org/10.1109/TSE.1985.231893); [Knight and Leveson, IEEE TSE 1986](https://doi.org/10.1109/TSE.1986.6312924)
- **Pre-registration and timestamping.** Pre-registration separates prediction from postdiction. — (K) [Nosek et al., PNAS 2018](https://doi.org/10.1073/pnas.1708274114).
  OpenTimestamps anchors the hash of any file in the Bitcoin blockchain for free, proving the file existed at that time without
  revealing it. — (K) [opentimestamps.org](https://opentimestamps.org/)
- **Trial counting and disclosure** (automatic trial register, DSR, Holm) — (F) [methodology.md Q1 and Q4](methodology.md); the bot's
  `trials.py` register exists (C).
- **Backups.** Keep 3 copies on 2 kinds of media with 1 off-site, and test restores. — (K) [US-CERT, Data Backup Options (2012)](https://www.cisa.gov/sites/default/files/publications/data_backup_options.pdf)
- **Windows service supervision.** NSSM runs any program as a Windows service and restarts it when it exits. — (K) [nssm.cc](https://nssm.cc/)
- **Earlier measured facts for calibration (F):** CEX.IO spread p99.99 about 15 bp and order latency 0.16-0.73 s; at the gap study's
  frozen tolerances, 0.019 false alerts per account-week on the CEX.IO minute replay and 0.45 pooled; g = 2 consecutive checks was the
  only setting that changed the false-alarm rate. — [gap_invariant_fault_coverage.md 1.0 and section 2, item 4](../מחקר%20תחרותי%20לפי%20המטרה/gap_invariant_fault_coverage.md)

### Inferences
- **SLOs for this bot** (30-day windows; numbers to be set from the forward record, the gap study gives starting points):
  - *Decision SLO:* the daily core decision is computed and published within X minutes of the bar, ≥ 99.5% of days.
  - *Tracking SLO:* core exposure within one lot of the V7ns target in ≥ 99.5% of minutes (the gap study measured 99.5-99.7% on the
    clean replay (F)).
  - *Integrity SLO:* zero orders not explained by a plan; zero unresolved `unknown` orders older than T.
  - *Data SLO:* candles, CEX.IO quotes and on-chain inputs fresh within their limits ≥ 99.9% of decision times.
  - Alerts use burn rate (H4). The **error-budget policy** binds development to reliability: while the integrity or tracking budget is
    spent, risk-raising changes, new rules and ramps are frozen; only fixes ship.
- **Data-quality bot.** At ingestion: schema, ranges, monotone timestamps, gap and stale-repeat detection, spike filter against Binance
  klines and CEX.IO quotes (cross-source agreement), and `pit.py` revision counting (exists). Bad bars are quarantined and the decision
  that would have used them is flagged; whether a bad bar must block the *daily* decision or only execution prices is an empirical
  question (H3).
- **Research-hygiene bot.** The backtester and every research script refuse to run without a PREREG id whose file hash is committed
  (and, cheaply, OpenTimestamped); every run auto-registers (hash of config + data window) in `trials.py`; the vault is opened only
  through one function that counts openings; DSR and Holm are computed by the tool, not by hand; result files are write-once.
- **Ops bots.** Heartbeat and dead-man (exist), restart supervision via the OS (NSSM or Task Scheduler), clock offset check, disk and
  memory headroom (`health.py` exists), Windows sleep disabled while live, nightly backup with a **monthly restore drill** that starts a
  copy from the backup in shadow and checks reconcile shows zero differences.
- **Chaos where it is safe.** Weekly automatic fault drills on the replay venue (patents_formal-R9); a deterministic simulator of the
  whole bot (clock, network, CEX.IO mock) with random fault schedules nightly in CI (H11); and one live drill that touches no risk: a
  monthly kill-switch test with a tiny post-only GTD bid far below market (H13). Never inject faults into the real-money path.
- **Privacy bot.** The scanners of Q4 on every commit and on every export; a logging filter that masks keys in every module (futx.py
  already masks keys in error text (C)), with a test.

### Gaps
- No trading-specific evidence on SLO-based alerting or chaos testing was found; all such claims are [P] transfers.
- The OSDI/SysML figures and the SRE burn-rate numbers are from memory (K) and should be verified before quoting.

---

## Q7. What this means for the V0.11 rule-enforcement bots of this bot (fit at 85 / 250 / 1,000 USD, 4 GB Windows, shadow first)

### Takeaway
The highest-value change is to turn the existing detectors into **enforcers with an asymmetric fail policy**, inside a Simplex-style
envelope around the learning parts, with one policy evaluated at three points (executor, guardian, CI). Next come intent-derived ids
with an outbox, a level-triggered reconcile, an exit-preserving supervision ladder, burn-rate alerting on a few SLOs, and the
development-rule bots (error-handling lint, diff mutation gate, import contracts, flag registry, frozen manifest, secret scanner). None of
this adds return; it protects the V7ns edge (about +0.35 Sharpe over holding (F) charter section 3) from being given back by bugs, and it
is the practical meaning of the user's "mechanisms and bots that execute the rules".

### Cited Findings
- Charter section 3: V7ns beats holding (ΔSharpe +0.35, p = 0.005); a drawdown brake and price stops on the core failed [N]. —
  (F) [00_charter.md](00_charter.md)
- The planned invariant layer catches 19 of 22 primary money faults in one step on a differential test (18 of 22 with an invariant aimed at the fault's own mechanism); its safe actions repair 12 of 22; three safe actions
  do harm on clean runs; the L3 kill blocked a V7 exit for 355 minutes; the checker costs about 0.08 ms per step against about 5 ms per
  executor step. — (F) [gap_invariant_fault_coverage.md 1.0](../מחקר%20תחרותי%20לפי%20המטרה/gap_invariant_fault_coverage.md)
- Halt mode default `warn`; overridable pauses; fail-open risk field; time-plus-random order ids; 30/day cap that can block exits. — (C), Q1.

### Inferences
- **Order of work (cheapest and most protective first):** (1) asymmetric fail policy and non-overridable integrity rules (H1, H2);
  (2) exit-preserving escalation ladder (H6); (3) intent-derived ids + outbox (H8, R14); (4) level-triggered reconcile with typed
  reservations (H7); (5) development-rule bots (H9, H10, R8); (6) SLOs, burn-rate alerts, error-budget policy (H4, R10); (7) deterministic
  simulation and drills (H11, H13, R16); (8) intent-diff release gate (H12); (9) public tamper-evident forward record (R15).
- **Account size.** All of it works at 85 USD; nothing needs a deposit. At 85 USD a single minimum lot is a large share of equity, so
  per-order value caps must be replaced by plan-bounded checks; at 1,000 USD, add a per-order cap (e.g., ≤ 1.5 × the largest
  plan-explained order). Message limits are irrelevant for impact but still catch runaway loops.
- **Resource fit.** Pure-Python checks cost microseconds; scanners, mutation and simulation run in GitHub Actions (CI already runs
  there (C)), not on the 4 GB PC. OPA/Cedar daemons are unnecessary.
- **Governance fit.** Every new rule here starts in shadow (detect-only, logged as "would have blocked") for a fixed period, then needs
  the owner's approval; integrity rules that only *reduce* risk (block a risk-adding order, demote to REDUCING) may be switched to
  enforce after their shadow false-alarm rate meets its bound; rules that would *add* risk never act without approval.

### Gaps
- Calibrated thresholds (collar width, stale limits, restart budget, burn-rate windows) need the pre-registered tests below; none were
  run here (no runs before PREREG, charter section 6).

---

## Candidate hypotheses

All are safety, integrity or process hypotheses: they are judged on detection, false alarms, convergence and cost against V7ns, not on
alpha. History runs are filters only (the reserved year is in-sample, charter section 6); thresholds are fixed in
`BTC_Bot_Live/research_V0.11/PREREG.md` before any run, calibrated on 2014-2021 where history is used, and checked on 2022-2025 and on
the CEX.IO minute replay. Every variant counts in the trial register. "Gap-study harness" = the scenario pairs, Hypothesis state machine
and replay of `gap_invariant_fault_coverage.md` (mock CEX.IO + stored CEX.IO minute bid/ask 2024-09-30..2026-12-09).

| id | idea | source(s) | evidence grade | what it requires | testable now on charter data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| rule_enforcement_reliability-H1 | **Plan-bounded order check** before every send: side must match sign(target − current) of the order's sleeve, size ≤ abs(target − current) + 1 lot (+ rounding), within the sleeve's approved budget, no second live order for the same intent; else deny (not overridable). Replaces % value caps at 85 USD. | 15c3-5 (c)(1)(ii); RTS 6 Art. 15; Knight, Citi, Mizuho incidents; Nautilus RiskEngine | P | none | yes | Data: V7ns daily targets 2014-2025 replayed at 85/250/1,000 USD with the 0.00026 BTC minimum and lot rounding (Bitstamp minutes, cm_btc), plus gap-study scenarios. Inject: 10x size, sign flip, duplicate send, stale target, an old rule re-activated by a flag. Metric: legitimate core orders denied; injected order-level faults denied before send. Benchmark: current Risk Authority + frozen I1-I12 checker. Pass: 0 legitimate core orders denied in 2014-2025 at all three sizes AND ≥ 99% of injected faults denied, with 0 exits blocked. |
| rule_enforcement_reliability-H2 | **Asymmetric fail policy**: a risk-adding order needs a complete, fresh plan (dq, risk, oc age, config hash = approved manifest); if any is missing, stale or broken, deny entries; exits always pass. | RTS 6 Art. 5/15; Simplex; gap study F1/F2 misses; risk.py fail-open (C) | P | none | yes | Data: gap-study harness (F1a/F1b/F2 and the 22 primary faults) + V7ns 2014-2025 with real historical gaps (Bitstamp minute gaps, Coin Metrics publication lags) replayed as staleness. Metric: F1/F2 detection steps; blocked exits; CAGR and MaxDD of V7ns with delayed buys; false entry blocks per month on the CEX.IO replay. Benchmark: V7ns without the gate; current checker. Pass: F1 and F2 caught in 1 step, 0 blocked exits, CAGR cost ≤ 0.3 points, ≤ 1 false entry block per month. |
| rule_enforcement_reliability-H3 | **Does a single bad bar change the daily core decision?** Decides whether the data-quality gate must sit before the daily decision or only before execution prices. Also measures a cross-venue DQ monitor's detection and false alarms. | Breck et al. 2019 data validation; B2C2 v Quoine (stale price); statemachine.py | ? | none | yes | Data: Bitstamp minutes + Binance BTCUSDT klines (data.binance.vision) + cm_btc, 2014-2025. Inject one corruption per run: ±10% spike bar, 2-hour stale repeat, missing day, on-chain value ×10 / stale 4 days. Metric: share of days the V7ns daily target changes; monitor (Bitstamp vs Binance deviation > k × rolling σ, stale-repeat, schema) detection and false alarms per year on clean data. Benchmark: base rate of target changes on clean data. Pass (design rule, fixed now): if any single-bar corruption changes the target on > 1% of days, gate the daily decision; monitor must detect ≥ 99% of injected corruptions with ≤ 12 false alarms per year. |
| rule_enforcement_reliability-H4 | **Multiwindow, multi-burn-rate SLO alerts** (tracking, integrity, data SLOs) instead of "g = 2 consecutive checks". | SRE Workbook, Alerting on SLOs; gap study false-alarm results | P | none | yes | Data: gap-study harness, CEX.IO minute replay (held-out part as in the gap study), fault catalogue. Metric: false alerts per account-week; time from fault onset to alert for the 22 primary faults. Benchmark: frozen g = 2 rule (0.45 pooled false alerts/week; 1-step detection). Pass: pooled false alerts ≤ 0.3/week AND median detection delay ≤ benchmark + 1 step AND no primary fault later than 5 minutes. |
| rule_enforcement_reliability-H5 | **Independent second implementation of the V7ns target** (written from the frozen V7 spec, sharing no code) checked against the engine's target every day; a mismatch blocks risk-adding orders and alerts. | N-version programming (Avizienis 1985) and its limit (Knight and Leveson 1986); back-to-back testing | P | none | yes | Data: daily 2014-2026 (Bitstamp, cm_btc, rf_daily, frozen/reverse_bot_v7.py as reference). Metric: days of disagreement > 1e-9 and their causes; share of seeded mutations of the engine's target code (mutate.py style, ≥ 30 mutants written before the run) caught by the check. Benchmark: frozen V7 code as truth. Pass: 0 unexplained disagreements after documented fixes AND ≥ 95% of seeded mutants caught. |
| rule_enforcement_reliability-H6 | **OTP-style restart budget with an exit-preserving escalation**: a supervised loop restarts ≤ R times in T; beyond that the account goes REDUCING (exits allowed, no new risk), never a full block. | Armstrong 2003; OTP supervisor docs; crash-only software; gap study F24/F42 | P | none | yes | Data: gap-study harness, F24 (`_guards` raises every step), F42 (executor hang), plus persistent exceptions in each supervised loop. Metric: minutes with exposure > target + 1 lot; blocked exposure-reducing sells; restarts per hour. Benchmark: current L3 kill (blocked a V7 exit for 355 minutes). Pass: exposure back within 1 lot within 15 minutes in the exit direction, 0 blocked sells, restarts ≤ R per T. |
| rule_enforcement_reliability-H7 | **Level-triggered reconcile**: each cycle the executor acts on desired (core target + typed sleeve reservations) minus venue truth, not on event bookkeeping. | Kubernetes controller pattern; Nautilus reconciliation; gap study W2 lesson | P | none | yes | Data: Hypothesis state machine on the mock with dropped, duplicated and reordered fills/acks, late fills after cancel, restarts; CEX.IO replay for false alarms. Metric: cycles to converge after a single lost event; max exposure error; duplicate exposure; harvest lots dismantled on clean runs. Benchmark: current executor. Pass: convergence ≤ 2 cycles, 0 duplicate exposure, 0 working harvests dismantled, false alerts ≤ benchmark. |
| rule_enforcement_reliability-H8 | **Intent-derived client order ids** (hash of decision id, sleeve, leg, attempt epoch) plus lookup-before-send, so a crash at any line of the send protocol cannot create a second order. | Stripe idempotency keys; IETF idempotency-key draft; Mt. Gox malleability lesson; CEX.IO identical-resend dedup (F) | P | none | yes | Data: mock CEX.IO with kill points at every line (before persist, after persist before send, after send before ack, after fill before save), 10,000 randomized kill schedules. Metric: duplicate exposures; unresolved unknown orders after restart. Benchmark: current time+random ids (E14 is MONEY-LOSING). Pass: 0 duplicate exposures and 0 unknown orders older than T. |
| rule_enforcement_reliability-H9 | **Error-handling lint** (Aspirator-style): broad exception handlers in money-path modules that ignore, return a default or hold a TODO are where money faults live. | Yuan et al. OSDI 2014; grep counts in this note (C) | P | none | yes | Data: repository code (money-path modules) + the audit's fault catalogue (E01-E41, F*, V-a..V-g) with root-cause sites. Metric: share of primary (money-losing/stuck) faults whose root-cause code site is flagged by a rule fixed before the run; flagged sites in total. Benchmark: share of money-path lines flagged (base rate). Pass: flagged share of primary faults ≥ 2 × the base rate AND ≥ 30% → adopt as a CI rule on changed lines. |
| rule_enforcement_reliability-H10 | **Diff-scoped automated mutation gate** on money-path modules finds test holes the hand-written mutant list misses. | Just et al. FSE 2014; Petrović and Ivanković 2018; tests/mutate.py (C) | P | none | yes | Data: repository code and tests; mutmut (or a small AST mutator) on livebot.py, execution.py, risk.py, guardian.py, cexapi.py, run in CI. Metric: surviving non-equivalent mutants on money-path lines (reviewed blind to which tool made them). Benchmark: hand-written list (all killed by construction). Pass: ≥ 1 surviving mutant that maps to an untested money behaviour → adopt the ratchet gate; 0 → keep the hand list and re-run quarterly. |
| rule_enforcement_reliability-H11 | **Deterministic whole-bot simulation with random fault schedules** (seeded clock, network, CEX.IO mock), nightly in CI, finds money-path bugs at a useful rate. | FoundationDB (SIGMOD 2021); gap study N1/N2 found in about 1 hour (F) | P | none | yes | Data: mock CEX.IO + replay venue; seeds and fault mix fixed before the run. Metric: new primary-class bugs per CPU-hour; reproducibility of each failing seed. Benchmark: the gap-study rate (1 new bug + 1 escalation in about 1 hour). Pass: ≥ 1 new primary-class bug in the first 8 CPU-hours, every failing seed reproduces → adopt nightly; else weekly. |
| rule_enforcement_reliability-H12 | **Intent-diff release gate** (canary on recorded inputs): a new version runs beside the previous one on the same recorded inputs; any unexplained difference in order intents blocks release. | Kayenta automated canary analysis; Facebook config canaries; Knight deployment lesson | P | none | yes | Data: repository versions V0.07-V0.10 (checked out by the test phase) + mock + CEX.IO replay. Metric: known regressions caught (V0.08/V0.09 bugs V-a, V-b, V-c, V-d); unexplained diffs per clean release. Benchmark: release process without the gate (these regressions shipped). Pass: ≥ 3 of 4 regressions caught AND ≤ 2 unexplained diffs per clean release to review. |
| rule_enforcement_reliability-H13 | **Monthly live kill-switch drill** with no market risk: a minimum-size post-only GTD bid far below market (e.g., −20%), then the kill path; measure cancel success and latency. | RTS 6 Art. 12; FCA 2018 (test kill switches); Knight (untested shutdown) | P | spot-cexio, forward-data (owner approval for a real-account action) | no | Data: 12 monthly drills on the real account after approval. Metric: cancel success, time from kill to venue-confirmed cancel, fills (must be 0), protective sells kept. Benchmark: target from RTS 6 spirit (immediate). Pass: 12/12 cancels confirmed within 10 s, 0 fills, 0 protective orders cancelled. |

## Recommendations

| id | idea | area | source |
|---|---|---|---|
| rule_enforcement_reliability-R1 | **One money policy, three enforcement points**: rules as versioned data plus small pure functions (decision point); enforced in the executor before every send, in the guardian with its own exchange reader (cancel and demote), and in CI (policy unit/property/mutation tests; config files checked against it). No component that proposes (lab, AI, authority, sleeves) can edit the policy (15c3-5 "direct and exclusive control"). | architecture / safety | OPA docs; Cedar (OOPSLA 2024); 15c3-5(d); FIA "multiple independent pre-trade components" (F) |
| rule_enforcement_reliability-R2 | **Simplex / runtime-assurance envelope** around every learning component: complex controllers propose; the safe controller (V7ns + money policy) decides; leaving the envelope falls back to V7ns; returning needs the owner. | architecture / learning | Sha 2001; ASTM F3269 |
| rule_enforcement_reliability-R3 | **Enforce, do not warn, for integrity rules**: default halt mode becomes `entry` (block new risk, exits allowed) for integrity breaches; integrity rules (collar, plan-bounded size, duplicate, stale data, config-hash mismatch) are not overridable; other overrides are temporary, expiring, logged, owner-only via consent tickets, and counted on the control page. | safety | RTS 6 Art. 15 (override only temporary; verify); Knight and Citi incidents; livebot.py halt modes (C) |
| rule_enforcement_reliability-R4 | **Exits are never blocked by a safety rule**: the daily order cap, the kill, the halt and every throttle exempt exposure-reducing sells and protective orders (fixes E23, E35, F24 classes). | safety | gap_invariant_fault_coverage.md (F); RTS 6 Art. 5 "can be switched off" in stress |
| rule_enforcement_reliability-R5 | **Strategy inventory**: each rule/sleeve has owner, purpose, state (paper/shadow/live-small/live/retired), limits, approval ticket and date, last self-assessment, kill switch, flag names and expiry; CI fails on missing or stale entries. | process | FCA 2018 / PRA SS5/18 (K); registry.py (C) |
| rule_enforcement_reliability-R6 | **Controlled deployment with auto-expiry**: a newly approved rule goes live-small under preset limits (1 lot, N orders/day, M% of equity, 30 days) and returns to shadow automatically unless the owner renews it. | process / safety | RTS 6 Art. 8 |
| rule_enforcement_reliability-R7 | **Promotion pipeline as a state machine** (idea → PREREG → paper → shadow forward → intent-diff canary → approval + 24 h → live-small → ramp 25/50/100 → retire), with automatic demotion on integrity breach, SLO burn or a failed sequential test; never automatic promotion to real money. | process / learning | Kayenta; RTS 6 Art. 5/8; methodology.md (F); charter section 6 |
| rule_enforcement_reliability-R8 | **Development-rule bots** (pre-commit + CI; heavy jobs in CI only): frozen-file checksum manifest; flag registry (default off, owner, expiry, no reuse of retired names; expired flags fail CI; dead code deleted); registry completeness; import-linter contracts (only the sender calls the venue); Semgrep rules (no float equality on money, no swallowed exceptions in the money path, no HTTP outside the adapter); upgrade tests loading previous releases' state fixtures. | development | Hodgson 2017; Knight (F); Ford et al. 2017; import-linter; Semgrep; Tang et al. SOSP 2015 |
| rule_enforcement_reliability-R9 | **Error-handling burn-down**: a ratchet so new code adds no silent handlers, then fix the existing money-path sites by risk (61 single-line swallow/return handlers in livebot.py alone (C)), each returning a typed failure that the policy understands. | development / safety | Yuan et al. OSDI 2014 |
| rule_enforcement_reliability-R10 | **SLOs and an error-budget policy**: decision, tracking, integrity and data SLOs over 30 days; burn-rate alerts; while a money SLO budget is spent, risk-raising changes, new rules and ramps are frozen and only fixes ship. | ops / process | SRE book; SRE Workbook (error-budget policy, alerting on SLOs) |
| rule_enforcement_reliability-R11 | **Alert hygiene**: every page actionable; money-path pages to Telegram push, everything else to a daily digest; an alert budget per week; any alert that fires without action twice gets fixed or removed (Knight's 97 unread emails). | ops | SRE book, Monitoring; SEC 2013-222 (F) |
| rule_enforcement_reliability-R12 | **Watchdog layers on Windows**: engine and guardian as OS services with restart on failure (NSSM or Task Scheduler), the guardian's stall cancel (exists), an external dead-man (Period + Grace), GTD expiry on resting risk-adding orders as the exchange-side substitute for cancel-on-disconnect, sleep disabled while live, restart budget escalating to REDUCING. | ops / safety | NSSM; Kraken/healthchecks (F); guardian.py (C); Armstrong 2003 |
| rule_enforcement_reliability-R13 | **Venue blast-radius limits**: dedicated sub-account; trade-only key for the engine; read-only key (or none) for UI, AI and research; no withdrawal permission anywhere on the PC; IP allow-list if CEX.IO offers it (verify); key rotation on any leak signal. | security / privacy | CEX.IO key permissions and sub-accounts (F); 3Commas/Binance key incidents (K); RTS 6 Art. 18 |
| rule_enforcement_reliability-R14 | **Transactional outbox on the write-ahead journal**: decision, intent and intent-derived id committed together; one sender thread looks up by id before sending; the executor never calls the venue directly. | architecture | microservices.io outbox; Stripe idempotency; patents_formal-R3 |
| rule_enforcement_reliability-R15 | **Tamper-evident public forward record**: hash-chain the decision journal and each PREREG; publish daily hash commitments (no account data) and anchor them with OpenTimestamps in Bitcoin; reveal later. Makes the multi-year forward proof (charter: 11-46 years to prove superiority) impossible to backdate or edit. | learning / research hygiene | Crosby and Wallach 2009; Schneier and Kelsey 1999; OpenTimestamps; Nosek et al. 2018 |
| rule_enforcement_reliability-R16 | **Drills**: weekly automatic fault drills on the replay venue; nightly deterministic simulation in CI (H11); monthly live kill-switch drill (H13); monthly restore drill (start a copy from backup in shadow, reconcile must show zero differences); 3-2-1 backups. A failed drill blocks the next release. | ops / safety | Principles of Chaos; FoundationDB; US-CERT backups; RTS 6 Art. 9-10 |
| rule_enforcement_reliability-R17 | **Data-quality bot** at ingestion: schema, ranges, monotone time, gaps, stale repeats, cross-venue spike check (Binance klines, CEX.IO quotes), revision counting (pit.py); quarantine bad bars; data SLO; placement before the daily decision decided by H3. | data | Breck et al. 2019; pandera / Great Expectations; B2C2 v Quoine |
| rule_enforcement_reliability-R18 | **Research-hygiene bot**: research scripts refuse to run without a committed (and timestamped) PREREG hash; every run auto-registers in trials.py; one vault-access function that counts openings; DSR/Holm computed by the tool; result files write-once. | research hygiene | methodology.md (F); trials.py (C); Nosek et al. 2018 |
| rule_enforcement_reliability-R19 | **Monthly automatic self-assessment report** (RTS 6 Art. 9 analogue): inventory state, rule breaches and overrides, SLO budgets, drill results, open incidents and postmortem actions, mutation score, scanner findings; each incident becomes a fault-catalogue entry and a regression test pair. | process / learning | RTS 6 Art. 9; SRE postmortem culture; gap study practice (F) |
| rule_enforcement_reliability-R20 | **Temporal runtime monitors** over the journal: every risk-adding order reaches a terminal state within T; no 'bl' buy after HALTED until an owner resume; every daily decision executed within X minutes; each is a small state machine with its own alert. | safety | Leucker and Schallhart 2009; Copilot |
| rule_enforcement_reliability-R21 | **Optional formal model of the order protocol** (send/ack/fill/cancel/restart) in TLA+ or a small explicit-state model in Python, checked for "no duplicate exposure" and "no lost order"; worth it only after R14/H8 are in place. | architecture | Newcombe et al. CACM 2015 |
| rule_enforcement_reliability-R22 | **Privacy bot** for the public repo and exports: gitleaks/detect-secrets plus custom rules (key formats, order-id patterns, balances near account words, Windows user paths, Telegram tokens) in pre-commit and CI; a logging filter that masks secrets in every module, with a test. | privacy | gitleaks; detect-secrets; pre-commit; charter section 6 privacy rule |
| rule_enforcement_reliability-R23 | **If margin, futures or another venue are added** (charter: open): add the credit-threshold family (leverage cap, liquidation-distance floor, funding-cost cap), venue-side cancel-on-disconnect where offered, and per-venue kill; prefer a venue with an exchange-side dead-man (e.g., Kraken). Requires other-venue or instrument. | safety / venue | 15c3-5 (c)(1)(i); Kraken cancelAllOrdersAfter (F) |
| rule_enforcement_reliability-R24 | **Verify this note's (K) sources** before the Hebrew report quotes them: allow eur-lex.europa.eu, www.sec.gov, www.ecfr.gov, www.finra.org, fia.org, www.fca.org.uk, sre.google, martinfowler.com, www.usenix.org and github.com in the session network, then check the RTS 6 sub-paragraphs, the 15c3-5 release wording, the Citigroup figures and the OSDI 2014 figures. | research process | this session's access limits |

---

## Verification addendum (2026-12-16)

Written by a verification pass on 2026-12-16; the text above is unchanged. Method: the primary texts were downloaded and read in this session (PDFs converted to text locally; HTML and Markdown read as text). Notes on access:
- www.sec.gov answered only with a declared generic User-Agent; with it, Release 34-63241 (15c3-5 adopting release with the rule text), the Knight order 34-70694, press release 2013-222 and the CFTC-SEC flash-crash report were read in full.
- eur-lex.europa.eu is still blocked, so the adopted text of Regulation (EU) 2017/589 was **not** opened. RTS 6 was read in ESMA's final draft (Annex I of ESMA/2015/1464, "Draft RTS 6", the text ESMA submitted to the Commission), and the article numbers were cross-checked against ESMA's Q&A on the adopted RTS 6 (ESMA70-872942901-38), which quotes Art. 12, 13 and 17 of the adopted regulation. Rows marked "draft" are confirmed in the draft text only; small wording changes in the adopted text cannot be ruled out.
- fca.org.uk, finra.org, fia.org, usenix.org, martinfowler.com, stripe.com, microservices.io, elitigation.sg, principlesofchaos.org and research.google remain blocked; claims resting only on them are "not found" below. Papers were checked through OpenAlex abstracts and arXiv full texts; where only an abstract was read, the row says so.
- Page numbers below are PDF page numbers of the downloaded files.

| claim (section) | status | what the source actually says (numbers) | source URL |
|---|---|---|---|
| 15c3-5(c)(1)(i)-(ii): reject orders over pre-set credit/capital thresholds; reject erroneous orders over price or size parameters, order by order or over a short period, or duplicative (Q1) | confirmed | Rule text (PDF p. 128): (i) "Prevent the entry of orders that exceed appropriate pre-set credit or capital thresholds in the aggregate for each customer and the broker or dealer and, where appropriate, more finely-tuned by sector, security, or otherwise by rejecting orders if such orders would exceed the applicable credit or capital thresholds"; (ii) "...by rejecting orders that exceed appropriate price or size parameters, on an order-by-order basis or over a short period of time, or that indicate duplicative orders." | https://www.sec.gov/rules/final/2010/34-63241.pdf |
| 15c3-5(c)(2) access only for pre-approved persons (Q1) | confirmed | (c)(2)(iii) "Restrict access to trading systems and technology that provide market access to persons and accounts pre-approved and authorized"; (c)(2)(iv) surveillance staff receive "immediate post-trade execution reports" (PDF p. 128) | https://www.sec.gov/rules/final/2010/34-63241.pdf |
| 15c3-5(d) "direct and exclusive control"; (e) review at least annually with CEO certification (Q1, R1) | confirmed | (d) controls "shall be under the direct and exclusive control of the broker or dealer"; (e)(1) review "no less frequently than annually"; (e)(2) CEO "on an annual basis, certify" (PDF p. 129) | https://www.sec.gov/rules/final/2010/34-63241.pdf |
| Adopting release: controls automated and applied before routing, not after the fact (Q1) | confirmed | "effective controls with respect to financial risk ... must be automated and applied on a pre-trade basis" (PDF p. 38); "must be applied on an automated, pre-trade basis, before orders are routed ... the broker-dealer must assess compliance ... on the basis of exposure from orders entered ... rather than relying on a post-execution, after-the-fact determination" (PDF p. 39) | https://www.sec.gov/rules/final/2010/34-63241.pdf |
| RTS 6 Art. 5: tested not to behave unintendedly, work in stress, "can be switched off"; designated sign-off; change records (Q1, R3/R7) | confirmed (draft) | 5(2) sign-off by "a responsible party designated by senior management"; 5(4)(a) "does not behave in an unintended manner", (d) works "in stressed market conditions, and where necessary ... allows the trading system or algorithm to be switched off"; 5(7) records of when, who made, who approved, nature of each material change; 5(6): paragraphs 2-5 apply only to algorithms with "limited or no human intervention" (PDF p. 208-209) | https://www.esma.europa.eu/sites/default/files/library/2015/11/2015-esma-1464_annex_i_-_draft_rts_and_its_on_mifid_ii_and_mifir.pdf |
| RTS 6 Art. 7: testing separated from production (Q1) | confirmed (draft) | testing under 5(4)(a),(b),(d) "in non-live environments, segregated from their production environments"; production includes market data, risk control and post-trade systems (PDF p. 210) | same as above |
| RTS 6 Art. 8 controlled deployment limits (Q1, Q5, R6) | confirmed (draft) | limits "on the number of financial instruments being traded, on the price, value and numbers of orders, on the strategy positions, and on the number of trading venues" (PDF p. 211) | same as above |
| RTS 6 Art. 9-10: annual self-assessment; stress test at 2x the highest volume of the previous six months (Q1, R19) | confirmed (draft) | Art. 9: annual self-assessment and validation report, created by the risk function, approved by senior management, audited by internal audit where it exists; Art. 10: "at least twice the highest volume of messaging ... over the previous six month period" and "at least twice the highest volume of trading" (PDF p. 211-212). The multiplier the note asked to verify is 2. | same as above |
| RTS 6 Art. 12 kill functionality, quoted as "immediately cancel any or all of its unexecuted orders" (Q1, H13) | confirmed, wording corrected | Draft 12(1): know "which algorithm and which trader, trading desk or ... client is responsible for each order" and cancel per trader/desk/client; 12(2): "immediately cancel all the firm's outstanding orders at all trading venues" (PDF p. 212-213). ESMA Q&A on the adopted RTS 6 (Q16): Art. 12 obliges the firm to "immediately pull any or all outstanding orders from any or all trading venues"; "a single decision of the investment firm should be able to result in an immediate withdrawal of all orders or any subset of them"; one unified piece of software is not required. The note's exact quotation was found in neither text, so treat it as a paraphrase. No numeric kill latency exists in either text. | ESMA Annex I (above); https://www.esma.europa.eu/sites/default/files/library/esma70-872942901-38_qas_markets_structures_issues.pdf |
| RTS 6 Art. 14 business continuity (Q1 table row, R16) | confirmed (draft), more detail | 14(2)(f) "usage policy regarding the firm's kill functionality", (g) shutting down the algorithm, (h) "alternative arrangements ... to manage outstanding orders and positions"; 14(4) review and test the arrangements "on an annual basis" (PDF p. 214-215) | ESMA Annex I (above) |
| RTS 6 Art. 15 pre-trade controls, throttles, temporary overrides (Q1, R3) | confirmed (draft), plus one new paragraph | 15(1)(a) price collars "both on an order-by-order basis and over a specified period of time", (b) maximum order value, (c) maximum order volume, (d) maximum messages limit; 15(2) throttles: "After a configurable number of repeated executions, the system shall be disabled until re-enabled by a designated member of staff"; 15(4) limits calibrated to capital base, strategy, risk tolerance and experience; 15(6) blocked orders may be submitted on authorisation "on a temporary and exceptional basis"; 15(7) "may only be overridden in relation to a specific trade with the full knowledge of relevant staff responsible in the risk management function". **New:** 15(3) "shall immediately include all orders sent to a trading venue into their pre-trade limit calculation system" (PDF p. 215-216) | ESMA Annex I (above) |
| RTS 6 Art. 16: independent real-time monitoring; alerts within five seconds (Q1, H4) | confirmed (draft) | 16(2) monitoring "by the trader in charge of the algorithm and also by an independent risk control function"; 16(5) remedial action "including, as necessary, an orderly withdrawal from the market"; 16(6) "Real-time alerts shall be generated within five seconds of the relevant event" (PDF p. 216-217) | ESMA Annex I (above) |
| RTS 6 Art. 17 post-trade controls and reconciliation (Q1, R19) | confirmed (draft and Q&A) | 17(3) reconcile own electronic trading logs with venue/broker information on "outstanding orders and risk exposures"; "Reconciliation shall be made in real time where the aforementioned market participants provide the information in real-time"; capability to calculate outstanding exposure in real time (PDF p. 217). Q&A Q12: the "continuous" assessment need not run in real time; intraday and/or end-of-day checks are acceptable at entity level. | ESMA Annex I; ESMA Q&A (above) |
| RTS 6 Art. 18 "need-to-know access" (Q1) | corrected | No "need-to-know" wording. Art. 18 requires an IT strategy, physical and electronic security, incident reports to the authority, "penetration tests and vulnerability scans ... at least on a yearly basis", and identifying and restricting the persons with "critical user access rights" (PDF p. 218) | ESMA Annex I (above) |
| MiCA Art. 76: platforms must reject orders over volume/price thresholds or clearly erroneous (Q1) | confirmed | Art. 76(7): trading systems "(b) have sufficient capacity to deal with peak order and message volumes ... (d) are able to reject orders that exceed pre-determined volume and price thresholds or are clearly erroneous; (e) are fully tested" | https://www.esma.europa.eu/publications-and-data/interactive-single-rulebook/mica/article-76-operation-trading-platform-crypto |
| Knight: new code on 7 of 8 servers; repurposed flag woke dead Power Peg code; no second-person review, no written procedure (Q1) | confirmed | ¶13-15: Power Peg unused since 2003, its cumulative-quantity function moved in 2005 and not retested; the new code "repurposed a flag"; a technician "did not copy the new code to one of the eight SMARS computer servers"; no second-technician review; "no written procedures that required such a review" (PDF p. 5-6) | https://www.sec.gov/litigation/admin/2013/34-70694.pdf |
| Knight: about 4 million executions in about 45 minutes; loss over USD 460 million (Q1) | confirmed, more detail | ¶17: 212 parent orders led to "4 million executions in 154 stocks for more than 397 million shares in approximately 45 minutes"; net long about USD 3.5 billion (80 stocks) and net short about USD 3.15 billion (74 stocks); "realized a $460 million loss". The press release says "more than 4 million orders". | https://www.sec.gov/litigation/admin/2013/34-70694.pdf; https://www.sec.gov/newsroom/press-releases/2013-222 |
| Knight: 97 automated emails before the open went unread (Q1, R11) | confirmed | ¶19: from about 8:01 a.m. an internal system sent 97 "BNET rejects" emails ("Power Peg disabled") before the 9:30 open; they were not designed as alerts and staff "generally did not review them" (PDF p. 6-7) | https://www.sec.gov/litigation/admin/2013/34-70694.pdf |
| Knight: no automated capital-threshold control; an account limit not linked to automated controls (Q1) | confirmed, more detail | ¶21: no control "to compare orders leaving SMARS with those that entered it"; no procedure to halt SMARS on its own aberrant activity; a 9.5% limit-price collar existed but did not apply to the 212 pre-open (opening-auction) orders. ¶22: position limits "did not account for the firm's exposure from outstanding orders". ¶23: the "33 Account" had a USD 2 million gross position limit not linked to automated controls. ¶25: the post-execution monitor (PMON) relied "entirely on human monitoring", did not display limits and lagged in high volume. Footnote 7: some strategies did have automatic P&L shutdowns. ¶16: another part of the system knew the parent orders were filled, but "this information was not communicated to SMARS" (PDF p. 6-8) | https://www.sec.gov/litigation/admin/2013/34-70694.pdf |
| Knight: removing the new code from the seven good servers spread the fault (Q1) | confirmed | ¶27: "Knight uninstalled the new RLP code from the seven servers where it had been deployed correctly. This action worsened the problem"; no incident-response procedures (PDF p. 8) | https://www.sec.gov/litigation/admin/2013/34-70694.pdf |
| Knight fine USD 12 million under 15c3-5 (Q1) | confirmed | USD 12,000,000 (order, PDF p. 18); press release: "the SEC's first enforcement action under the market access rule" | https://www.sec.gov/newsroom/press-releases/2013-222 |
| Flash crash: 75,000 E-mini (about USD 4.1 billion) at 9% of the previous minute's volume "without regard to price or time" (Q1) | confirmed | Same figures; the earlier comparable program took "more than 5 hours" for 75,000 contracts, while on 6 May the volume-only algorithm finished "in just 20 minutes" (PDF p. 5) | https://www.sec.gov/news/studies/2010/marketevents-report.pdf |
| Citigroup 2 May 2022 figures (USD 58 m basket, USD 444 bn keyed, USD 1.4 bn executed, 711 warnings, FCA/PRA fines) (Q1) | not found | The FCA site is blocked; no allowed source with these figures was found. Keep all figures as (K) and out of the Hebrew report until checked. | — |
| Mizuho/J-Com 2005 figures (Q1) | not found | No allowed source opened. | — |
| B2C2 v Quoine: fills at about 250 times the market price (Q1, R17) | partly confirmed | Abstract of a Modern Law Review article: a programming error led a buyer's algorithm to accept an offer "at 250 times the current market rate"; decided by the Singapore Court of Appeal. The password-change and feed-loss mechanism and the dates were not opened. | https://doi.org/10.1111/1468-2230.12574 (abstract via OpenAlex) |
| 3Commas 2022 and Binance 2018 key leaks (Q1) | not found | No allowed source opened. | — |
| Mt. Gox malleability explains only about 386 BTC (Q1, H8) | confirmed | Conclusion: Mt. Gox claimed 850,000 BTC lost; only 302,000 BTC were ever involved in malleability attacks, only 1,811 BTC before Mt. Gox stopped withdrawals, and "78.64% of these attacks were ineffective. As such, barely 386 bitcoins could have been stolen" (PDF p. 12) | https://arxiv.org/abs/1403.6676 |
| OPA separates decision from enforcement (Q2, R1) | confirmed (substance) | README: services "integrate with OPA by executing queries when policy decisions are needed"; OPA "evaluates the rules and data ... The policy decision is sent back as the result of the query". The word "decouples" is not in the README; conftest was not checked. | https://github.com/open-policy-agent/opa/blob/main/README.md |
| Cedar: small analyzable language, semantics proved in Lean/Dafny, differential testing (Q2) | confirmed, one correction | Abstract: Cedar is designed to be "ergonomic, fast, safe, and analyzable"; a "sound and complete logical encoding" enables policy analysis (e.g., refactoring does not change permissions); modelled and proved in **Lean** (the abstract does not name Dafny); "performs far better" than OpenFGA and Rego. Companion paper (abstract): proofs found 4 validator bugs; differential random testing and property-based testing found 21 more. | https://arxiv.org/abs/2403.04651; https://doi.org/10.1145/3663529.3663854 (abstract via OpenAlex) |
| Simplex: a verified simple controller takes over when a complex controller nears the safe-region edge (Q2, R2) | confirmed | Sha 2001 abstract: "a forward-recovery approach based on the idea of using simplicity to control complexity". RTA survey: Simplex RTA has a monitor, a verified backup controller and decision logic that switches away from an unverified primary controller (example: the F-16 Automatic Ground Collision Avoidance System) | https://doi.org/10.1109/ms.2001.936213 (abstract via OpenAlex); https://arxiv.org/abs/2110.03506 |
| ASTM F3269 runtime-assurance standard (Q2, R2) | not found | The RTA survey's text contains neither "ASTM" nor "F3269"; no allowed source found. | — |
| Runtime verification definition; Copilot (Q2, R20) | confirmed (definition); Copilot not found | An RV tutorial abstract: RV checks "execution traces against requirements formalized in terms of monitors". Leucker and Schallhart (doi below) exists (OpenAlex) but its text was not opened. The Copilot README fetch returned no content. | https://doi.org/10.3233/978-1-61499-207-3-141 (abstract via OpenAlex); https://doi.org/10.1016/j.jlap.2008.08.004 |
| Erlang/OTP restart intensity, default 1 restart in 5 s (Q2, H6) | confirmed | supervisor.erl doc: if "more than MaxR restarts occur within MaxT seconds, the supervisor terminates all child processes and then itself ... intensity defaults to 1 and period defaults to 5" | https://github.com/erlang/otp/blob/master/lib/stdlib/src/supervisor.erl |
| Crash-only software (Candea and Fox); circuit breaker (Fowler) (Q2) | not found | usenix.org and martinfowler.com are blocked; OpenAlex did not return the HotOS paper. | — |
| Kraken `CancelAllOrdersAfter` dead-man switch, 15-30 s renew with 60 s timeout (Q2, R12, R23) | partly confirmed | CCXT's Kraken client implements `cancel_all_orders_after` ("dead man's switch, cancel all orders after the given timeout"; the timeout must be below 86,400,000 ms). The renew-interval recommendation was not re-opened. | https://github.com/ccxt/ccxt/blob/master/python/ccxt/kraken.py |
| CEX.IO: no cancel-on-disconnect; GTD supported (Q2, R12) | confirmed | GTD orders end at ExpireTime; the only automatic cancel is maintenance ("may cancel all active Client's orders"); the WebSocket needs a client message at least every 10 s. A scan of every line with "cancel" found no disconnect- or timer-based cancel. | https://trade.cex.io/docs/ |
| CEX.IO deduplicates an identical resend with the same clientOrderId (Q3, H8) | corrected | Identical resend: "places only the first order and returns the status of such an order"; same id with other parameters: rejected. But: "if a Client creates more than one order with the same clientOrderId in a significant period of time, an order with the same clientOrderId can be accepted by the system. It's the Client's responsibility to control unique indication of clientOrderIds." The window is not stated. The "timestamp checked within about 30 s" claim was not found in the docs. | https://trade.cex.io/docs/ |
| CEX.IO IP allow-list on API keys (Q1 Gaps, R13) | confirmed | "Client can generate, configure and manage api keys, set permission levels, whitelisted IPs for API key etc."; up to 5 API keys by default | https://trade.cex.io/docs/ |
| Nautilus RiskEngine: per-order checks (precision, max notional, rate) and ACTIVE / REDUCING / HALTED (Q2) | confirmed, gap filled | Checks: precision, positive prices, quantity bounds, GTD not expired, reduce-only, `max_notional_per_order`, cash-account balance impact, submit/modify rate limits, trading state. Default rate limits: 100 submits and 100 modifies per second (`RateLimit::new(100, 1 s)`); `max_notional_per_order` is empty by default (no cap unless set). | https://github.com/nautechsystems/nautilus_trader/blob/develop/docs/concepts/execution/index.md; https://github.com/nautechsystems/nautilus_trader/blob/develop/crates/risk/src/engine/config.rs |
| Hummingbot kill switch stops on a return threshold (Q2) | confirmed, more detail | Checks every 10 s; stops at the loss threshold or a positive (take-profit) threshold; `shutdown()` cancels outstanding limit orders (`KILL_TIMEOUT = 20.0` s) unless told to skip. If the profitability computation raises, the error is logged and the loop continues; the computation returns 0 while any market is not ready. | https://github.com/hummingbot/hummingbot/blob/master/hummingbot/core/utils/kill_switch.py; https://github.com/hummingbot/hummingbot/blob/master/hummingbot/core/trading_core.py |
| Freqtrade protections lock trading after loss patterns (Q2) | confirmed, more detail | Locks are checked only where new trades are created ("Not creating new trades"); open trades keep their exits. So Freqtrade's locks are entry-only by construction. | https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/freqtradebot.py |
| AWS used TLA+ on about ten systems; one bug needed a 35-step trace (Q2, R21) | partly confirmed | Abstract only: "Engineers use TLA+ to prevent serious but subtle bugs from reaching production". The ten-system count and the 35-step trace were not found. | https://doi.org/10.1145/2699417 (abstract via OpenAlex) |
| Yuan et al. OSDI 2014: 198 failures; 92% of catastrophic failures from mishandled signalled errors; 35% trivial handlers; 58% findable by simple tests (Q4, H9) | partly confirmed | Abstract: 198 randomly selected user-reported failures in Cassandra, HBase, HDFS, MapReduce and Redis; "the majority of catastrophic failures could easily have been prevented by performing simple testing on error handling code"; Aspirator static checker; "Over 30% of the catastrophic failures would have been prevented had Aspirator been used". The 92% / 35% / 58% figures were **not found** (full text not reachable). | https://doi.org/10.13140/2.1.2044.2889 (abstract via OpenAlex) |
| Just et al. FSE 2014: mutant detection correlates with real-fault detection, independent of coverage (Q4, H10) | confirmed | 357 real faults in 5 open-source applications (321,000 lines); "statistically significant correlation between mutant detection and real fault detection, independently of code coverage" | https://doi.org/10.1145/2635868.2635929 (abstract via OpenAlex) |
| Google runs mutation testing on changed lines in code review (Q4, H10) | confirmed | Diff-based probabilistic mutation that skips uncovered and "arid" lines; surfaced in code review; used by 6,000 engineers; processes about 30% of diffs that have coverage | https://doi.org/10.1145/3183519.3183521 (abstract via OpenAlex) |
| Facebook Configerator: config compiled, validated, reviewed and canaried (Q4, R8) | partly confirmed | Abstract: thousands of online configuration changes and trillions of configuration checks per day; the validator/canary pipeline is not in the abstract. | https://doi.org/10.1145/2815400.2815401 (abstract via OpenAlex) |
| ML Test Score: 28 tests and monitors; hidden technical debt (Q4) | confirmed | "28 specific tests and monitoring needs"; Sculley et al. list boundary erosion, entanglement, hidden feedback loops, undeclared consumers, data dependencies and configuration issues ("glue code" is not in the abstract) | https://doi.org/10.1109/bigdata.2017.8258038; https://proceedings.neurips.cc/paper_files/paper/2015/file/86df7dcfd896fcaf2674f757a2463eba-Paper.pdf (abstracts via OpenAlex) |
| Software upgrade failures mostly data-format incompatibility (Q4 Gaps) | confirmed (abstract), gap filled | Zhang et al. SOSP 2021: 123 real-world upgrade failures in 8 distributed systems; DUPTester found 20 unknown upgrade failures; DUPChecker found "over 800 cross-version data-format incompatibilities that can lead to upgrade failures". The share of the 123 caused by data formats is not in the abstract. | https://doi.org/10.1145/3477132.3483577 (abstract via OpenAlex) |
| SLO and error budget; releases continue while budget remains (Q6, R10) | confirmed | "as long as there is error budget remaining—new releases can be pushed"; example: a 99.999% SLO gives a failure budget of 0.001% per quarter | https://sre.google/sre-book/embracing-risk/ |
| Error-budget policy: halt changes except urgent and security fixes over a trailing four weeks (Q6, R10) | confirmed, more detail | "If the service has exceeded its error budget for the preceding four-week window, we will halt all changes and releases other than P0 issues or security fixes"; also: a single incident using more than 20% of the four-week budget requires a postmortem with at least one P0 action item | https://sre.google/workbook/error-budget-policy/ |
| Burn-rate alerts: 2% in 1 h (14.4), 5% in 6 h (6), ticket 10% in 3 days; short windows 5 and 30 min (Q6, H4) | confirmed | Table: 1 h / 5 min / 14.4 / 2%; 6 h / 30 min / 6 / 5%; 3 days / 6 h / 1 / 10%; "make the short window 1/12 the duration of the long window" | https://sre.google/workbook/alerting-on-slos/ |
| Burn-rate alerting suits the bot's decision and integrity SLOs (Q6, H4, R10) | contradicted (for low-event SLOs) | Same chapter: the method "can cause problems for systems that receive a low rate of requests": at 10 requests/hour one failure is a 1,000x burn and uses 13.9% of a 99.9% 30-day budget. For extreme targets, a 99.999% budget is exhausted by a full outage "in 26 seconds". The fixes it lists: synthetic traffic, combining services, product changes, a lower SLO or a longer window. The bot's daily decision (1 event/day) and an integrity target of zero are such cases; see H4V. | https://sre.google/workbook/alerting-on-slos/ |
| Four golden signals; every page actionable; symptoms over causes (Q6, R11) | confirmed | "latency, traffic, errors, and saturation"; "Every page should be actionable"; "spend much more effort on catching symptoms than causes" | https://sre.google/sre-book/monitoring-distributed-systems/ |
| Blameless postmortems (Q6, R19) | confirmed | "must focus on identifying the contributing causes of the incident without indicting any individual or team" | https://sre.google/sre-book/postmortem-culture/ |
| TFX data validation (Breck et al. SysML 2019) (Q6, H3, R17) | not found | mlsys.org is blocked; only an ACM Queue summary abstract was read (Google validates "petabytes of production data every day"). | https://doi.org/10.1145/3358955.3365847 (abstract via OpenAlex) |
| FoundationDB deterministic simulation (Q6, H11) | confirmed (abstract) | "integrates a deterministic simulation framework, used to test every new feature of the system under a myriad of possible faults". Exact seed replay was not checked. | https://doi.org/10.1145/3448016.3457559 (abstract via OpenAlex) |
| Chaos engineering principles incl. "minimise blast radius" (Q6) | corrected | Basiri et al. list four principles: steady-state hypothesis, "Vary real-world events", "Run experiments in production", "Automate experiments to run continuously". "Minimise blast radius" is not in this paper (it is on principlesofchaos.org, blocked). | https://arxiv.org/abs/1702.05843 |
| N-version programming does not give independent failures (Q6, H5) | confirmed | 27 versions written independently from one specification, one million tests; tests where more than one version failed were "substantially more than expected" | https://doi.org/10.1109/tse.1986.6312924 (abstract via OpenAlex) |
| Tamper-evident logs (Schneier-Kelsey; Crosby-Wallach) (Q3, R15) | confirmed (abstracts) | Crosby-Wallach: a hash chain may need an 800 MB trace to prove one event among 80 million, their tree returns a 3 KB proof; 1,750 events/s on one core. Schneier-Kelsey: entries made before a compromise cannot be read, changed or destroyed undetectably | https://doi.org/10.1145/317087.317089; https://api.openalex.org/works?search=Efficient%20data%20structures%20for%20tamper-evident%20logging |
| Pre-registration; OpenTimestamps anchors hashes in Bitcoin (Q6, R15, R18) | confirmed | Nosek et al.: preregistration "distinguishes analyses and outcomes that result from predictions from those that result from postdictions". OpenTimestamps client: "using the Bitcoin blockchain as a timestamp notary" (cost was not checked) | https://doi.org/10.1073/pnas.1708274114; https://github.com/opentimestamps/opentimestamps-client/blob/master/README.md |
| Kayenta scores canaries with Mann-Whitney per metric (Q5, H12) | confirmed | Config docs: the only judge is "NetflixACAJudge-v1.0", using the "Mann Whitney Classifier", with effect-size and critical-metric settings | https://github.com/spinnaker/spinnaker/blob/main/kayenta/docs/canary-config.md |
| healthchecks Period + Grace; detect-secrets baseline; gitleaks pre-commit; mutmut (Q2, Q4, R8, R22) | confirmed | healthchecks: "configurable Period and Grace Time"; detect-secrets: `detect-secrets scan > .secrets.baseline`; gitleaks: usable "as a pre-commit hook" or GitHub action; mutmut: "mutation testing system for Python", incremental | https://github.com/healthchecks/healthchecks; https://github.com/Yelp/detect-secrets; https://github.com/gitleaks/gitleaks; https://github.com/boxed/mutmut |
| This bot's code facts (C): halt default `warn`, page overrides, daily cap 30, `'bl'`+ms+random ids, guardian 20 min, fail-open risk field, authority 20%/5%, 127 and 61 broad handlers (Q1, Q4) | confirmed | Re-read in `BTC_Bot_Live/app` (public code): livebot.py line 118 comment and 831 default `'warn'`; line 37 `max_orders_per_day=30` and line 1832 pause; line 3245 `cid = f'{pre}{ms}{random.randint(10, 99)}'`; guardian.py `stall_min=20`; risk.py docstring "read it defensively"; authority.py 20% / 5% freeze; `grep -c` gives 127/21/15/15/12/10 broad handlers and 61 single-line swallow/return handlers in livebot.py | local code (no URL) |

Status count for this table: 63 rows; 46 confirmed (including draft-only and abstract-only confirmations), 5 corrected (3 outright, 2 confirmed with a wording or attribution correction), 1 contradicted, 5 partly confirmed, 6 not found.

### Corrections that change a hypothesis or recommendation

1. **H4 and R10/R11 change.** The SRE Workbook's own caveat (low-traffic services and extreme targets) means burn-rate alerting fits only SLOs with many events (minute-level tracking and data freshness: about 1,440 events a day, 43,200 per 30 days). The daily decision SLO (one event a day) and the "zero unexplained orders" integrity SLO cannot use it: one missed decision is a huge burn, and a zero-error target has no budget. They should alert on every event, with the integrity rule enforced as an invariant (block, then alert), not as a budget. H4 is replaced by H4V; R10's error-budget freeze stays, but only for the high-event SLOs, and integrity breaches freeze risk-raising changes at once.
2. **H8 and R14 change.** CEX.IO's identical-resend dedup holds only inside an unstated window, so H8's safety cannot rest on venue dedup. Intent-derived ids must also be unique for all time (decision date and attempt epoch in the id), and lookup-before-send is mandatory before every resend. This also answers the note's Q3 gap ("unlimited or time-bounded?": time-bounded, length unstated). See H8V.
3. **H1 gains a requirement (H14V), and the Knight order supports H1 directly.** RTS 6 Art. 15(3) ("immediately include all orders sent ... into their pre-trade limit calculation"), the 15c3-5 release (measure exposure from orders entered, not executions) and Knight ¶22 (limits ignored outstanding orders) all say the plan-bounded check must count in-flight and resting orders, not only fills. The SEC's charge that Knight lacked "a control to compare orders leaving the router with those entered" is H1's idea in the regulator's own words; H15V adds the aggregate (over-a-period) version.
4. **R13 upgrades from "if CEX.IO offers it" to "do it":** CEX.IO API keys support IP whitelisting.
5. **R3 is confirmed as written:** RTS 6 Art. 15(6)-(7) allow overrides only "on a temporary and exceptional basis" and "in relation to a specific trade" with the risk function's knowledge.
6. Minor corrections that change no hypothesis: the Art. 12 quotation is a paraphrase; Art. 18 has no "need-to-know" wording; Cedar's proofs are in Lean; "minimise blast radius" is not in Basiri et al.; the Yuan et al. percentages remain unverified (H9's 30% pass threshold matches the abstract's "over 30%" Aspirator figure, so H9 stands).

### Gaps filled

| gap (section) | result | source |
|---|---|---|
| RTS 6 sub-paragraphs: Art. 15 override and throttle wording, Art. 16 five seconds, Art. 10 multiplier (Q1) | Filled from ESMA's final draft: 15(2) throttle re-enabled by a designated member of staff; 15(6)-(7) temporary, trade-specific overrides; 16(6) alerts within five seconds; Art. 10 = 2x the six-month peak for messages and for trades. The adopted text (eur-lex) is still unopened. | ESMA Annex I; ESMA Q&A |
| 15c3-5 adopting-release wording (Q1) | Filled: "automated and applied on a pre-trade basis ... before orders are routed", measured on orders entered. | SEC Release 34-63241 |
| Citigroup figures; FIA PTG change-management paper; CFTC Electronic Trading Risk Principles; 3Commas/Binance key-leak details (Q1) | Not filled (hosts blocked; no allowed copy found). | — |
| Whether CEX.IO offers IP allow-lists on API keys (Q1) | Filled: yes, per key; up to 5 keys. | CEX.IO docs |
| ASTM F3269 URL; published Simplex or RV use in trading (Q2) | Not filled. OpenAlex searches for runtime verification or runtime assurance in trading found no trading study; one 2026 Zenodo position paper names "a trading system on prices" among domains for runtime assurance under degraded observation, and states its hypotheses as "Neither is established". | https://doi.org/10.5281/zenodo.24510317 (abstract via OpenAlex) |
| Cost of OPA/Cedar on a 4 GB PC (Q2) | Not filled; the Cedar paper reports it "performs far better" than Rego and OpenFGA but gives no PC memory figures (abstract). Staying in Python remains a judgement. | arXiv 2403.04651 |
| CEX.IO dedup window (Q3) | Partly filled: time-bounded ("a significant period of time"), length unstated. | CEX.IO docs |
| Trading-specific comparison of level-triggered vs event-driven executors (Q3) | Not found. Adjacent evidence: a 2026 position paper (abstract only, [P]) on crash-safe agent effects reports that across 320 kill-injected runs naive recovery left duplicates in up to 66% of migrations; idempotency keys removed the corruption but needed 14.1 relaunches per migration, while reconciling from a durable intent log needed 3.5, at 2.8 ms of logging per effect. | https://doi.org/10.1145/3843967.3844688 (abstract via OpenAlex) |
| Upgrade-failure study (Q4) | Filled (abstract): Zhang et al. SOSP 2021, 123 failures in 8 systems; 800+ cross-version data-format incompatibilities found by a static checker. Supports the upgrade-test bot (item 9). | doi 10.1145/3477132.3483577 |
| Mutation testing or error-handling lint on trading systems (Q4) | Not found. | — |
| OSDI 2014 and SRE burn-rate figures (Q6) | SRE figures confirmed; OSDI figures only at abstract level (see table). | sre.google; OpenAlex |
| Trading-specific evidence on SLO alerting or chaos testing (Q6) | Not found; the SRE low-traffic caveat is the most relevant fetched evidence and it argues against burn-rate alerts for daily events. | sre.google |

### New or changed hypotheses

| id | idea | source(s) | evidence grade | what it requires | testable now on charter data | proposed test (data, metric, benchmark, pass criterion) |
|---|---|---|---|---|---|---|
| rule_enforcement_reliability-H4V | **Changes H4.** Burn-rate (multiwindow) alerts only for high-event SLOs (minute-level tracking within one lot, data freshness); the daily-decision SLO and the integrity SLO alert on every single event, and integrity breaches act as invariants (block risk-adding orders, then alert), not as budgets. | SRE Workbook, Alerting on SLOs (burn-rate table and the low-traffic and extreme-target caveats); RTS 6 Art. 16(6) | P | none | yes | Data: gap-study harness, CEX.IO minute replay (held-out part as in the gap study), the 22 primary faults, plus injected missed and late daily decisions. Metric: false alerts per account-week (pooled), detection delay per fault, share of decision and integrity events alerted. Benchmark: frozen g = 2 rule (0.45 pooled false alerts per week, 1-step detection). Pass: tracking and data alerts ≤ 0.3 false alerts per week pooled with median delay ≤ benchmark + 1 step and no primary fault later than 5 minutes; 100% of missed/late decisions and integrity events alerted within 1 step; every decision or integrity alert maps to a real injected event. |
| rule_enforcement_reliability-H8V | **Changes H8.** Intent-derived client order ids that are unique for all time (decision date, sleeve, leg, attempt epoch) plus a mandatory lookup-before-send before any resend; correctness must not depend on CEX.IO's dedup, whose window is unstated. | CEX.IO docs (clientOrderId paragraph); Nautilus send-once "safety test"; Mt. Gox malleability lesson (386 BTC); crash-safe effects position paper (abstract) | P | none | yes | Data: mock CEX.IO with kill points at every line of the send protocol, 10,000 randomized kill schedules, restart delays drawn from {seconds, minutes, hours, days}, and the mock's dedup window as a parameter {0, 1 min, 1 h, unlimited}. Metric: duplicate exposures; unknown orders older than T after restart; relaunches to converge. Benchmark: current time+random ids (E14 is MONEY-LOSING). Pass: 0 duplicate exposures and 0 unknown orders older than T for **every** window, including 0. |
| rule_enforcement_reliability-H14V | **In-flight-inclusive exposure** in every pre-trade check: H1's "current" and the balance checks count all orders already sent (acknowledged, unacknowledged and unknown) and any resting stop at full size from the moment of sending, not only fills. | RTS 6 Art. 15(3); SEC Release 34-63241 (exposure from orders entered); Knight order ¶22; Nautilus reserves quantity on approval; CEX.IO stop orders lock no balance | P | none | yes | Data: gap-study harness with concurrent core and sleeve intents, ack delays 0-30 s, unknown outcomes, late fills after cancel, restarts. Metric: maximum of (exposure including fills) − (target + 1 lot); number of orders exceeding plan. Benchmark: the same check on the filled position only. Pass: overshoot 0 in all runs with in-flight counting, with 0 legitimate core orders denied in the 2014-2025 V7ns replay; if the benchmark also never overshoots, record the rule as unneeded on this harness. |
| rule_enforcement_reliability-H15V | **Order-flow conservation monitor** (the control the SEC said Knight lacked): per decision id, total quantity sent ≤ intended quantity + 1 lot and child orders ≤ k; per rolling 10 minutes, notional sent ≤ planned change + 1 lot; on breach, deny further risk-adding orders for that decision and alert. | Knight order ¶16, ¶21 and press release 2013-222; 15c3-5(c)(1)(ii) "over a short period of time"; RTS 6 Art. 15(1)(a) "over a specified period of time" | P | none | yes | Data: gap-study harness with Knight-type faults (fills not fed back so the sender repeats), duplicate fill processing, a stale-ack retry loop; clean V7ns 2014-2025 replay at 85/250/1,000 USD. Metric: cycles from fault onset to block; false blocks on clean runs; exits blocked. Benchmark: per-order H1 check alone. Pass: every injected repeat-send fault blocked within 1 cycle, 0 false blocks of legitimate core orders, 0 exits blocked; k and the window fixed in PREREG before the run. |
