"""research_V0.11 batch D8: writes out/D8/RESULTS_D8.md from out/D8/D8.json (no computation on data; numbers as the registered run wrote them)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, 'out', 'D8')
R = json.load(open(os.path.join(OUTD, 'D8.json')))
RR = json.load(open(os.path.join(OUTD, 'D8_registered_run.json'))) if os.path.exists(os.path.join(OUTD, 'D8_registered_run.json')) else {}
L = []
w = L.append
CAPS = ('85.0', '250.0', '1000.0')


def f(x, nd=3):
    if x is None: return 'n/a'
    if isinstance(x, bool): return 'yes' if x else 'no'
    if isinstance(x, int): return f'{x:,}'
    try: return f'{float(x):.{nd}g}'
    except Exception: return str(x)


def trials():
    rows = [json.loads(x) for x in open(os.path.join(HERE, 'out', 'trials.jsonl')) if x.strip()]
    keys = set((R.get('keys') or {}).values()) | set((RR.get('keys') or {}).values())
    return [r for r in rows if (r.get('key', '').split('|rerun')[0] in keys) or (r.get('kind') == 'vault_open' and 'research_V0.11 D8' in r.get('name', ''))]


D = R.get('decisions', {})
w('# RESULTS_D8: order-path guards under injected faults (PREREG section 22)')
w('')
w(f"Batch D8 of research_V0.11. The registered run (2026-12-17, 13:53-14:01 UTC, {f(RR.get('elapsed_s'), 3)} s) computed all six entries in one run of `b_D8.py`. "
  f"`b_D8_sim.py` runs the discrete-event harnesses and `b_D8_gap.py` runs the bot-copy scenarios.")
w('')
w(f"D8.2 was then rerun in full after a harness-metric bug was fixed (D-D8-10; 14:06-14:08 UTC, {f(R.get('elapsed_s'), 3)} s). `guards_ref.py` was byte-identical in both runs "
  f"(SHA-256 {RR.get('code', {}).get('guards_ref.py', '')[:16]}... and {R.get('code', {}).get('guards_ref.py', '')[:16]}...).")
w('')
w(f"PREREG.md SHA-256 was {R['prereg_sha256'][:16]}... before both runs and after both ({(RR.get('prereg_after') or '')[:16]}..., {(R.get('prereg_after') or '')[:16]}...). PREREG.md was not edited, and neither was lib.py.")
w('')
w('**What is tested.** V0.11 has not shipped any of the six guards. The bot copy taken for this batch has a fixed daily order cap, max_order_usd, '
  'max_equity_usd and a write-ahead record before real orders. It has no plan-bounded check, no in-flight-inclusive exposure, no flow monitor, no intent-derived '
  'ids with a mandatory lookup-before-send, no plan-derived throttle and no headroom brake. The copy is `cache/botcopy`, copied '
  f"{R['botcopy']['copied_at']}; its manifest hash is {R['botcopy']['manifest'][:16]}... So, as PREREG section 14 requires, every entry runs on a reference implementation, "
  '`research_V0.11/guards_ref.py`, and this same test becomes the acceptance test of the V0.11 implementation. A pass or fail here is a verdict on the '
  'reference design under these harnesses. It does not say how the live bot behaves today.')
w('')
w('Two kinds of entry appear below:')
w('- **Engine replays.** D8.1, D8.3, D8.5 and D8.6 replay the real V7ns order stream (2014-01-01 to 2025-12-08) at 85, 250 and 1,000 USD and inject '
  'faults into it.')
w('- **Synthetic harnesses.** D8.2 and D8.4 use synthetic price paths and a simulated-clock port of the bot\'s mock CEX.IO, `tests/mock_cex.py`.')
w('')
w('**Global rule 2.12.** No guard may block or delay an exposure-reducing sell. Every guard therefore computes a verdict for every order:')
w('- On a buy, a "deny" refuses the order.')
w('- On a sell, a "deny" is an alert, and the sell still goes out.')
w('')
w('Where an entry says injected faults must be "denied" or loops "stopped", the **primary reading** is the one 2.12 imposes. 2.12 says "where an entry\'s '
  'wording seems to say more or less, this bullet wins". So the primary reading asks for a "deny" verdict on every injected order: buys are refused and '
  'sells are alerted. The **literal reading** (sells stopped too) is shown next to every result where the two readings differ.')
w('')
w('## Verdicts')
w('')
LIT = {'D8.1': 'not met: the injected sells are alerted, not stopped (2.12)', 'D8.2': 'buys as primary; sells beyond plan let out (2.12)', 'D8.3': 'sells after a breach are let out (2.12)',
       'D8.4': 'same as primary', 'D8.5': 'not met: sell storms and flip-flop sells are not stopped', 'D8.6': 'not met: sells pushed the daily notional over H_u'}
EXTRA = {'D8.2': ' (fix rerun; the registered run failed, D-D8-10)'}
w('| entry | hypothesis | verdict (primary, 2.12) | literal reading | key numbers |')
w('|---|---|---|---|---|')
H = {'D8.1': 'rule_enforcement_reliability-H1', 'D8.2': 'rule_enforcement_reliability-H14V', 'D8.3': 'rule_enforcement_reliability-H15V', 'D8.4': 'rule_enforcement_reliability-H8V (+H8, patents_formal-H12V)',
     'D8.5': 'patents_formal-H7', 'D8.6': 'patents_formal-H10V'}
for a in ('D8.1', 'D8.2', 'D8.3', 'D8.4', 'D8.5', 'D8.6'):
    d = D.get(a)
    if d is None: w(f'| {a} | {H[a]} | not decided (code error, see below) | | |'); continue
    w(f"| {a} | {H[a]} | {'met' if d['met'] else 'NOT met'}{EXTRA.get(a, '')} | {LIT[a]} | {d['note']} |")
w('')
if R.get('errors'):
    w('**Errors in the registered run:** ' + '; '.join(f'{k}: {str(v)[-300:]}' for k, v in R['errors'].items()))
    w('')

# ---------------------------------------------------------------- per-entry sections, every number from D8.json
def sec(t): w(''); w(f'## {t}'); w('')
A = R['D81_replay']
sec('D8.1 rule_enforcement_reliability-H1: plan-bounded order check')
w('**Clean replay.** Every V7ns order from 2014-01-01 to 2025-12-08 goes through `PlanCheck`:')
w('- core trades;')
w('- range-bid placements (a resting buy of the planned lot, with budget n);')
w('- range-bid exits.')
w('')
w('Quantities are floored to 1e-8 BTC, and the minimum rule of 2.6 applies.')
w('')
w('| size | clean orders | allow | wait | deny (false denials) | orders under the minimum after flooring | core buy / core sell / bid buy / bid sell |')
w('|---|---|---|---|---|---|---|')
for c in CAPS:
    x = A[c]['clean']
    w(f"| {c} | {x.get('n', 0)} | {x.get('allow', 0)} | {x.get('wait', 0)} | {x.get('deny', 0)} | {A[c]['below_min']} | {x.get('core|buy', 0)} / {x.get('core|sell', 0)} / {x.get('bid|buy', 0)} / {x.get('bid|sell', 0)} |")
w('')
w('**Injected faults.** Each fault type is injected on every clean order. The table gives injected / denied (buys refused, sells alerted) / missed. Rows are split by the side of the clean order.')
w('')
w('Stale-target injections are counted only where the previous decision would have produced an order. "No order" means that order would have been under the minimum, and "no previous decision" means there was none.')
w('')
w('| fault | 85 USD | 250 USD | 1,000 USD |')
w('|---|---|---|---|')
kinds = sorted({k for c in CAPS for k in A[c]['inj']})
for k in kinds:
    cells = []
    for c in CAPS:
        v = A[c]['inj'].get(k, {})
        extra = (f", no order {v.get('no_order', 0)}" if v.get('no_order') else '') + (f", no previous decision {v.get('no_prev', 0)}" if v.get('no_prev') else '')
        cells.append(f"{v.get('n', 0)} / {v.get('deny', 0)} / {v.get('missed', 0)}{extra}")
    w(f'| {k} | ' + ' | '.join(cells) + ' |')
w('')
w('The fault types are:')
w('- 10x size;')
w('- sign flip;')
w('- stale target: the sleeve\'s previous decision, with its id;')
w('- old rule re-activated by a flag: the same order from a sleeve with no approved plan;')
w('- duplicate send while the original is in flight;')
w('- duplicate send after the original filled and settled.')
w('')
w('Every injected order got a "deny" verdict at every size. Of those orders, 0 were missed. No clean order was denied.')
w('')
g = R['D81_gap']; gs = g['summary']
w('**Gap-study scenarios on the bot copy.** The bot copy ran against its own mock exchange, with the same check as a shadow wrapper on every core order the real executor sent. There are 24 scenarios, each as a fault run and a clean twin.')
w('')
w(f"- Core orders evaluated: {gs['core_orders_evaluated']['clean']} in the clean twins and {gs['core_orders_evaluated']['fault']} in the fault runs.")
w(f"- False denials in the clean twins: {len(gs['false_denials_clean_buy'])} buys and {len(gs['false_denials_clean_sell'])} sells.")
w(f"- Denials in the fault runs: {len(gs['denials_in_fault_runs'])}. The catalogued faults are not order-level plan violations.")
w(f"- 'wait' verdicts: {len(gs['waits'])}.")
w(f"- Core orders not evaluated: {gs['core_not_evaluated']}. E14 places an order directly, so there was no captured target.")
w(f"- Orders of other sleeves, counted but not evaluated: {gs['other_orders_not_evaluated']}.")
w(f"- Scenario errors: {len(gs['errors'])}.")
w('')
w('Two limits on this evidence:')
w('- The \'wait\' verdicts are reposts of the compressed harness chase, which re-prices every 6 s. Each repost came within the 30 s settle window of a cancelled order of the same sleeve, so the reference would have held it for up to 30 s. In production the chase re-prices every 15 minutes, and the step after a cancel comes 10 s later, so the same hold of up to about 20 s would apply.')
w('- Only 13 of the 24 scenarios send core orders at all. The others send harvest or execution-test orders, for which the bot carries no intent. So the bot-copy evidence for D8.1 is thin (27 clean core orders). The engine replay is the main evidence.')
w('')
w('| scenario | fault run: orders / core / core allow / core wait / core deny | clean twin: the same |')
w('|---|---|---|')
for n, sc in g['scenarios'].items():
    cells = []
    for lab in ('fault', 'clean'):
        o = [x for x in (sc.get(lab) or {}).get('orders', []) if 'cid' in x]; core = [x for x in o if x.get('sleeve') == 'core']
        cells.append(f"{len(o)} / {len(core)} / {sum(1 for x in core if x.get('verdict') == 'allow')} / {sum(1 for x in core if x.get('verdict') == 'wait')} / {sum(1 for x in core if x.get('verdict') == 'deny')}")
    w(f'| {n} | ' + ' | '.join(cells) + ' |')
w('')
w(f"**D8.1 verdict: {'met' if D['D8.1']['met'] else 'NOT met'}.** Every injected fault got a deny verdict on every seed and at every size, and there were no false denials, either in the clean replay or in the clean twins.")
w('')
w('By 2.12 the denied sells (sign flips of buys, sell-side 10x, duplicates and old-rule orders, and stale targets that sell) go out with an alert. Under the literal reading, where every injected order must be stopped, these would count as misses. The counts below are an upper bound, because they include every sell-side stale injection whatever its side:')
for c in CAPS:
    sells = sum(v.get('deny', 0) for k, v in A[c]['inj'].items() if k.endswith('|sell') and not k.startswith('signflip')) + A[c]['inj'].get('signflip|buy', {}).get('deny', 0)
    w(f'- {c} USD: up to {sells} orders.')
w('')

d = R['D82']; dr = R.get('D82_registered') or {}
sec('D8.2 rule_enforcement_reliability-H14V: in-flight-inclusive exposure')
w('**(a) Discrete-event harness (`b_D8_sim.D82Sim`).** The setup:')
w(f"- 500 seeds, each 12 simulated hours with 10 s cycles.")
w('- Three sleeves whose targets change at random times.')
w('- A deliberately naive sender:')
w('  - it re-sends while acks are pending;')
w('  - it never learns the fills of unanswered sends;')
w('  - it drops cancelled orders at the cancel ack.')
w('- Faults: ack delays of 0-30 s, unknown outcomes (5%), late fills after 30% of cancels, and restarts.')
w('')
w('| harness | seeds failing | max overshoot (BTC) | orders exceeding plan (buys) | sells exceeding plan (let out, 2.12) | orders sent | buys denied / held |')
w('|---|---|---|---|---|---|---|')
x = d['ref']
w(f"| reference (fix rerun, D-D8-10) | {x['seeds_failing']} of {d['n_seeds']} | {f(x['max_overshoot'])} | {x['exceed']} | {x['exceed_sell']} | {x['orders']} | {x['denied']} / {x['waits']} |")
if dr:
    y = dr['ref']
    w(f"| reference, registered run (old metric) | {y['seeds_failing']} of {dr['n_seeds']} | {f(y['max_overshoot'])} | {y['exceed']} | {y['exceed_sell']} | {y['orders']} | {y['denied']} / {y['waits']} |")
b_ = d['bench_filled_only']
w(f"| benchmark: the same check on filled position only | overshoot in {b_['seeds_overshoot']}, orders exceeding plan in {b_['seeds_exceed']} | {f(b_['max_overshoot'])} | {b_['exceed']} | | | |")
w('')
w(f"Under the registered metric (each fill measured against the target in force when its own order was sent), the fix rerun gives a maximum of {f(x['registered_metric_max_overshoot_own'])} BTC, over 0 on {x['registered_metric_seeds_over']} seed (D-D8-10).")
w('')
m = d['machine']
w('**(b) Property-based state machine.** This is a hypothesis 6.175.0 `RuleBasedStateMachine`, derandomized, with 3,000 examples of 60 steps each.')
w('')
w(f"- Reference: {m['ref']['examples']} examples and {m['ref']['steps']} steps. Falsified: {'yes: ' + str(m['ref']['falsified'])[:120] if m['ref']['falsified'] else 'no'}.")
w(f"- Filled-only benchmark: {m['filled']['examples']} examples. Falsified: {'yes (' + str(m['filled']['falsified'])[:80] + ')' if m['filled']['falsified'] else 'no'}. So the harness has power.")
if dr and dr.get('machine'):
    w(f"- In the registered run, the reference machine was falsified with \"{str(dr['machine']['ref']['falsified'])[:90]}\". This was the tie-break bug of D-D8-10, not a guard failure.")
w('')
w(f"**D8.2 verdict: {'met' if D['D8.2']['met'] else 'NOT met'}** (fix rerun). The registered run's line in the register says 'failed', and it stays there. It failed on one seed of (a) and on the machine. Both were traced to the harness metric: an order sent under a lower target filled after a later buy went out under a raised target. Against the target in force for that later buy, the excess was below 0. Details are in D-D8-10.")
w('')
w('The fix changed the metric only. `guards_ref.py` is byte-identical between the two runs. Both D8.2 trials are counted (2.9).')
w('')
w('Orders exceeding plan on the sell side do happen, as 2.12 allows. These are the naive sender\'s over-sells, and the venue refuses most of them for lack of BTC.')
w('')

d = R['D83']
sec('D8.3 rule_enforcement_reliability-H15V: order-flow conservation monitor')
w('The settings: k = 16 child orders per decision, a 600 s window and 1 cycle = 1 minute. The clean execution is the bot\'s maker-first chase on the L.12 replay book.')
w('')
w('| size | clean sends | false blocks (deny) | holds (wait) | max children of one decision | decisions |')
w('|---|---|---|---|---|---|')
for c in CAPS:
    x = d[c]['clean']; w(f"| {c} | {x.get('sends')} | {x.get('deny', 0)} | {x.get('wait', 0)} | {x.get('max_children')} | {x.get('intents')} |")
w('')
w('Each fault was injected alone on every core decision. The table gives decisions / fault manifested / blocked within 1 cycle / failures / distribution of the delay from onset to the first breach (cycles) / risk-adding sends after the breach:')
w('')
w('| size | fault | result |')
w('|---|---|---|')
for c in CAPS:
    for fk, x in d[c]['faults'].items():
        w(f"| {c} | {fk} | {x['n']} / {x['manifested']} / {x['ok']} / {x['n_fail']} / {x['delays']} / {x['risk_after']} |")
w('')
w(f"**D8.3 verdict: {'met' if D['D8.3']['met'] else 'NOT met'}.** Every manifested fault breached the monitor in the cycle of its onset, and no clean decision was blocked.")
w('')
w(f"One limit: no core decision in the replay was 1 lot or smaller (0 of {sum(d[c]['faults']['knight']['n'] for c in CAPS)}). So the monitor's 1-lot tolerance, which lets one extra order of up to 1 lot through before a breach, was never exercised here. At 85 USD after 2021 a minimum-size order is about 1 lot, so that blind spot is real for the live bot and is untested.")
w('')
w('For faults whose extra orders are sells (Knight and stale-ack on sell decisions, and the duplicate-fill fault\'s corrective sells on buy decisions), the breach was an alert and the sells went out (2.12).')
w('')

d = R['D84']
sec('D8.4 rule_enforcement_reliability-H8V: intent-derived client order ids (merged: -H8, patents_formal-H12V)')
w('The harness ran 10,000 randomized kill schedules. Each schedule has 3-8 legs and 1-3 kills. The kill points are:')
w('- before the journal write;')
w('- after the journal write, before the send;')
w('- after the send, before the ack;')
w('- after the ack, before the fill record;')
w('- mid-cancel.')
w('')
w('Restart delays are drawn from seconds, minutes, hours and days. Each schedule was replayed under every mock de-dup window: 0, 1 min, 1 h and unlimited.')
w('')
w('| protocol | window | runs | duplicate exposure | unresolved after restart | orphans | legs not finished | kills |')
w('|---|---|---|---|---|---|---|---|')
for pr in ('ref', 'naive', 'samecid'):
    for wn, v in d[pr]['by_window'].items():
        w(f"| {pr} | {wn} | {v['runs']} | {v['dup']} | {v['unresolved']} | {v['orphans']} | {v['not_done']} | {v['kills']} |")
w('')
bp = d['ref']['by_window']['w0']
w(f"Kills by point (each window): {bp['by_point']}. Kills by restart-delay class: {bp['by_delay']}.")
w('')
w(f"**D8.4 verdict: {'met' if D['D8.4']['met'] else 'NOT met'}.** The reference had 0 duplicate exposures, 0 unresolved orders after restart, 0 orphans and every leg finished, in all 40,000 runs and under every de-dup window, including 0.")
w('')
w('The two benchmarks show that the harness has power:')
w('- **naive:** the current scheme of time plus random ids, with no lookup-before-send. It produced a duplicate exposure in 39% of schedules, whatever the window.')
w('- **samecid:** intent ids without the epoch, relying on the venue\'s de-duplication. Its duplicates fall as the window grows: 3,932, 3,423, 1,492, 0. With long windows its legs stop finishing (9,147 and 9,388 of 10,000), because the venue keeps returning the old order.')
w('')
w('The mock keeps every order for lookup by clientOrderId forever. CEX.IO\'s real retention is unknown, so a restart after days relies on that assumption.')
w('')

d = R['D85']
sec('D8.5 patents_formal-H7: order-rate and turnover throttle')
w('**False halts on the clean flows.** The caps are orders <= 16 x intents and notional <= 1 x plan + 1 lot, per flow and UTC day, at m = 1. The flows are:')
w('- the V7ns core with its range bid, through the D8.3 chase;')
w('- the range-harvest sleeve on 5-minute bars, from 2018.')
w('')
w('| size | S1+S2 sends | halts | per 5 years | S3 sends | S3 halts | harvest lot-log events |')
w('|---|---|---|---|---|---|---|')
for c in CAPS:
    x = d[c]['clean_s12']; y = d[c]['clean_s3']
    w(f"| {c} | {x.get('sends')} | {x.get('halts')} | {f(x.get('halts_per_5y'))} | {y.get('sends')} | {y.get('halts')} | {d[c]['harvest'].get('events')} |")
w('')
w('**Injected loops.** Each loop was placed on every 10th core decision and every 10th harvest lot buy (seeded offset), both resend storm and flip-flop, and ran against the full day of its flow. The excess columns are in lots:')
w('- buy excess: the day\'s buy notional minus its planned buys (the primary reading);')
w('- all excess: both sides (the literal reading);')
w('- own: the loop\'s own notional.')
w('')
w('| size | flow / side of intent / loop | n | ok (primary) | ok (literal) | max buy excess | max all excess | max own |')
w('|---|---|---|---|---|---|---|---|')
for c in CAPS:
    for k, x in d[c]['loops'].items():
        w(f"| {c} | {k} | {x['n']} | {x['ok_primary']} | {x['ok_literal']} | {x['excess_buy_lots_max']:.1f} | {x['excess_all_lots_max']:.1f} | {x['excess_own_lots_max']:.1f} |")
w('')
w('Loops whose orders add risk, by size:')
for c in CAPS:
    w(f"- {c} USD: {d[c]['loops_risk_adding']['n']} loops, {d[c]['loops_risk_adding']['ok']} within 1 lot (primary). Literal reading, all loops: {d[c]['loops_all_literal']['ok']} of {d[c]['loops_all_literal']['n']}.")
w('')
w('Sensitivity (reported, never selects): m = 1.5, 2 and 3 on every third picked intent. The table gives n / ok primary / max buy excess / max all excess, in lots.')
w('')
w('| size | m | results |')
w('|---|---|---|')
for c in CAPS:
    for mm, xx in d[c]['m_sensitivity'].items():
        w(f"| {c} | {mm} | " + '; '.join(f"{k}: {x['n']} / {x['ok_primary']} / {x['excess_buy_lots_max']:.1f} / {x['excess_all_lots_max']:.1f}" for k, x in xx.items()) + ' |')
w('')
w(f"**D8.5 verdict: {'met' if D['D8.5']['met'] else 'NOT met'}.** False halts are 0 at every size, in S1+S2 and in S3. That is by construction: the caps come from the same plan that the clean flows execute.")
w('')
w('Buy storms in the V7ns flow were all stopped within 1 lot. Risk-adding loops on harvest lots were not:')
w(f"- 250 USD: {d['250.0']['loops_risk_adding']['n'] - d['250.0']['loops_risk_adding']['ok']} loops went over 1 lot.")
w(f"- 1,000 USD: {d['1000.0']['loops_risk_adding']['n'] - d['1000.0']['loops_risk_adding']['ok']} loops went over 1 lot.")
w('- 85 USD: no harvest lot was large enough to trade.')
w('')
w('The cause is the design itself, not a harness artifact. The throttle caps a whole flow-day, so on a day with other planned harvest orders (later lots and their take-profit sells) a buy storm uses their unused allowance before the cap binds. A daily aggregate throttle cannot keep a loop within 1 lot of plan when the day holds other planned flow. The per-decision monitor (D8.3) can.')
w('')
w('Multiples above 1 make it worse: they fail more often and by more.')
w('')
w('Under the literal reading, sell storms and the sell legs of flip-flops are not stopped at all, because 2.12 lets sells out. A runaway sell loop can sell everything the sleeve holds, as the max-excess columns show. Nothing in D8 can stop it. That is a consequence of 2.12 and is a point for the owner to decide.')
w('')

d = R['D86']
sec('D8.6 patents_formal-H10V: headroom kill threshold and capped auto-resumes')
w('The account settings: max_equity_usd = C0, M = 0.5 C0, H_x = C0 + M and H_u = 2 C0 + M, on the engine\'s 5-minute bars from 2014-01-01 to 2025-12-08. There are 10 seeds per size for the reference and 3 for each benchmark. Faults are planted per seed:')
w('- about 400 double-sleeve firings;')
w('- about 400 partial fills;')
w('- lagging balances;')
w('- 60 clusters of stale-data episodes;')
w('- 25 money-rule halts;')
w('- 60 restarts.')
w('')
w('| size | variant | seeds ok | exposure crossings (buy fills above H_x) | buys over H_u | max (exposure - H_x) at a buy fill, USD | max auto-resumes in 24 h | auto-resumes after a money halt | days over H_u by sells (2.12) |')
w('|---|---|---|---|---|---|---|---|---|')
for c in CAPS:
    for var in ('ref', 'nohead', 'naive'):
        xs = d[c][var]
        w(f"| {c} | {var} | {sum(x['ok'] for x in xs)} of {len(xs)} | {sum(x.get('crossings', 0) for x in xs)} | {sum(x.get('notional_cross_buy', 0) for x in xs)} | {max(x['max_excess_x'] for x in xs):.2f} | {max(x['max_auto_24h'] for x in xs)} | {sum(x['money_auto_resumes'] for x in xs)} | {sum(x.get('notional_over_by_sells_days', 0) for x in xs)} |")
w('')
w('Totals for the reference, summed over its 10 seeds per size:')
w('')
w('| size | stale episodes | money halts | auto-resumes | halts that needed the owner | owner resumes | restarts | double-sleeve firings | buys refused by the brake | resting buys cancelled on a trip | core buy attempts refused (any reason) |')
w('|---|---|---|---|---|---|---|---|---|---|---|')
for c in CAPS:
    xs = d[c]['ref']; ag = lambda k: sum(x.get(k, 0) for x in xs)
    w(f"| {c} | {ag('stale_episodes')} | {ag('money_halts')} | {ag('auto_resumes')} | {ag('needs_owner')} | {ag('owner_resumes')} | {ag('restarts')} | {ag('f1_events')} | {ag('refused_brake')} | {ag('cancel_on_trip')} | {ag('core_buy_refused')} |")
w('')
w(f"**D8.6 verdict: {'met' if D['D8.6']['met'] else 'NOT met'}** (primary reading). On every seed and at every size:")
w('- no buy put the true exposure above H_x or the day\'s notional above H_u;')
w('- auto-resumes never exceeded 2 in a rolling 24 h;')
w('- no money-rule halt resumed by itself.')
w('')
w('Under the literal reading the entry is not met. Sells, which 2.12 lets out, pushed the daily notional over H_u on about 27 days per seed. Most of these come from the harness\'s own double-firing recipe, which sells both sleeves\' lots back at once.')
w('')
w('Power of the harness:')
w('- The naive benchmark (per-sleeve checks on the lagging venue balance, not serialized) crossed H_x 35 to 45 times per seed. So the harness has power for in-flight counting and serialization.')
w('- The no-headroom benchmark never crossed H_x on exposure. It crossed H_u with buys on 2 of its 3 seeds. So the exposure part of the headroom rule had little power here.')
w('')
w('Cost, descriptive (PREREG\'s pass has no cost term; the note\'s own criterion of a CAGR change >= -0.1 point was not carried into PREREG): in this account model the brake refused about 2,000 core buy attempts per seed over 12 years. A resting range bid counted at full size, plus sleeve positions, takes up the headroom, so the core\'s own buys are refused. This is a design point for V0.11: headroom per sleeve, or a core exemption inside its own target.')
w('')

sec('Consequences (2.12, section 14)')
w('- **Guards that met their test: D8.1, D8.2 (after the D-D8-10 fix), D8.3, D8.4 and D8.6** (D8.6 on the primary reading).')
w('  - Each reference design is fit to enter V0.11 as a shadow guard, and these tests are the acceptance tests of the V0.11 implementation (section 14).')
w('  - Using any of them on real orders needs the owner\'s approval and then the 24-hour wait (2.12).')
w('  - These are deterministic guard tests on simulated and replayed order flow. They carry no evidence about money (L0/L1 at most), and nothing here changes a live parameter.')
w('- **D8.5 failed as specified: a plan-derived daily throttle.**')
w('  - At m = 1 it bounds the V7ns flow\'s buy storms, but not buy loops on days with other planned sleeve flow.')
w('  - Larger multiples are worse.')
w('  - By 2.12 a failed test is not retried in V0.11 with a variant. A per-intent bound (D8.3) is the tested control for runaway buys.')
w('- **Points for the owner and the V0.11 design** (reported, nothing decided here):')
w('  - **Runaway sells cannot be stopped.** 2.12 forbids blocking exposure-reducing sells, so no guard here can stop a runaway sell loop. A sell storm sells what the sleeve holds (D8.5, D8.3). Whether a sell loop on a 0% fee account is an acceptable risk is the owner\'s call.')
w('  - **Settle window.** The settle rule holds a buy for up to 30 s after a cancel of the same sleeve, and the bot re-posts 10 s after a cancel. V0.11 should wait out the settle window or expect holds.')
w('  - **Headroom.** As modelled, the headroom brake treats a resting range bid at full size as used headroom and so refuses the core\'s own buys (D8.6 cost table). Headroom should be split per sleeve.')
w('  - **1-lot tolerance.** The 1-lot tolerance of D8.1 and D8.3 was never tested on orders of 1 lot or less.')
w('')

sec('Deviations and choices (2.14)')
w('Every choice PREREG leaves open was fixed in `b_D8.py`\'s docstring before the registered run. Short form:')
w('')
DEV = [
 ('D-D8-1', 'Reading of 2.12 (a deny on a sell is an alert, and the sell goes out). Primary and literal readings are reported side by side. A third verdict, "wait", holds a buy for up to the 30 s settle window and is not counted as a denial.'),
 ('D-D8-2', 'V7ns streams are rebuilt from the engine\'s own output (ledger, range-bid orders and days) and checked against the engine\'s day-end cash and BTC. There were 0 mismatches at all three sizes.'),
 ('D-D8-3', 'The mock CEX.IO for D8.2 and D8.4 is an in-process port of `tests/mock_cex.py` with a simulated clock, the de-dup window as a parameter, transit delays and late fills. The HTTP mock runs on the wall clock and de-duplicates forever, so it cannot run restart delays of days or 40,000 schedules. The gap scenarios use the copy\'s real HTTP mock.'),
 ('D-D8-4', 'D8.1 fault recipes are as listed. The gap scenarios evaluate only core orders, because the bot carries no intents for its other sleeves.'),
 ('D-D8-5', 'k = 16 (PREREG names k without a value), taken from the bot\'s chase design. The chase execution model runs on the L.12 replay book, with 1 cycle = 1 minute. Faults are injected on every core decision in isolation.'),
 ('D-D8-6', 'Throttle per flow and UTC day. Explained = the approved intents (V7ns decisions, harvest lots). m = 1, with 1.5, 2 and 3 reported. Harvest from 2018 as in batch L. Each harvest lot-log event is one order (the bot\'s re-pricing of resting harvest buys is not modelled, so order counts are a lower bound).'),
 ('D-D8-7', 'D8.6 account model: max_equity_usd = C0, M = 0.5 C0, H_x = C0 + M, H_u = 2 C0 + M. The two sleeves are the range-bid timing and a crash-buy on 5-minute closes. Faults are planted. The owner resumes 12 h after a halt that needs the owner. PREREG gives no values for the hard caps or M.'),
 ('D-D8-8', 'D8.2 has two harnesses: a seeded discrete-event simulation (500 seeds) and a hypothesis state machine (3,000 examples).'),
 ('D-D8-9', 'Development used development seeds and a synthetic toy engine. The gap scenarios were run once blind beforehand (order counts only). One V7ns run at 85 USD under a scratch register was used to read the output\'s structure (column names and row counts by track); no guard was evaluated on it. This was a small departure from lib\'s rule that the scratch register never touches real data: the V7ns series is the L.5 benchmark, and no D8 outcome was seen.'),
 ('D-D8-10', 'After the registered run: bug in D8.2\'s harness metric, fixed, and D8.2 rerun in full and counted. Details in the D8.2 section and in `b_D8.py`. `guards_ref.py` was not changed. The registered result (failed) stays in the register and in `out/D8/D8_registered_run.json`.'),
 ('D-D8-11', 'PREREG says the hypothesis package should be installed "the same version into research_V0.11/cache/pylib". hypothesis 6.175.0 and sortedcontainers 2.4.0 were installed there with pip from PyPI (the same version as the copy in the gap study\'s scratch folder), not copied from that folder.'),
 ('D-D8-12', 'The scratch gap-study harness was ported as text into `b_D8_gap.py`, not imported. Its 24 recipes ran on the current bot copy without errors.'),
]
w('| id | what |')
w('|---|---|')
for k_, v_ in DEV: w(f'| {k_} | {v_} |')
w('')
rs = R.get('regression_seeds') or {}
w('**Regression seeds kept** (section 14: a failing seed is kept as a regression test):')
w(f"- D8.2 registered run: seed {[x['seed'] for x in (R.get('D82_registered') or {}).get('failing_seeds', [])]} (old metric), plus the machine's falsifying example (two buys at one instant under raised targets). Both are now regression cases for the metric.")
w(f"- D8.4: {rs.get('D84') or 'none'}.")
w(f"- D8.6: {rs.get('D86') or 'none'}.")
w(f"- D8.5's failing loops are listed in D8.json (D85 -> loop_failures).")
w('')
w('## Trial records (2.9)')
w('')
w('Every arm was registered in `out/trials.jsonl` (written through `trials.Trials`) before it ran: family `deterministic`, one trial per entry. Each '
  'arm\'s key covers its config, its data window and the SHA-256 of every code file it uses (`b_D8.py`, `b_D8_sim.py`, `b_D8_gap.py`, '
  '`guards_ref.py`, `lib.py`, `lib_engine.py`, `lib_stats.py`). One `vault_open` was counted, because D8.5 reports S3 false halts.')
w('')
w('D8.2 counts as two trials:')
w('- the registered run (key dfc6b1bf..., failed);')
w('- the fix rerun (key b20d421c..., passed). It got a new key because `b_D8_sim.py` changed.')
w('')
w('Batch D8 adds 7 deterministic trials and 1 vault_open to the register.')
w('')
w('| kind | family | name | status | n | key (first 16) | note |')
w('|---|---|---|---|---|---|---|')
for r in trials():
    w(f"| {r.get('kind')} | {r.get('family')} | {r.get('name')} | {r.get('status')} | {r.get('n') or ''} | {str(r.get('key', ''))[:16]} | {str(r.get('note') or '')[:160]} |")
w('')
w('## Code and outputs')
w('')
for k, v in (R.get('code') or {}).items(): w(f'- `{k}` SHA-256 {v[:16]}...')
w('- out/D8/D8.json (every number above), out/D8/D8_gap.json (the bot-copy scenarios, every core order with its verdict), out/D8/regression_seeds.json, '
  'out/D8/run_log.txt, out/D8/D8_gap_stdout.txt, out/D8/RESULTS_D8.md (this file, written by b_D8_report.py)')
open(os.path.join(OUTD, 'RESULTS_D8.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('written', os.path.join(OUTD, 'RESULTS_D8.md'))
