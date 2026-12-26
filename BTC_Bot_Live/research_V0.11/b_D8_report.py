"""research_V0.11 batch D8: writes out/D8/RESULTS_D8.md from out/D8/D8.json, D8_registered_run.json, D8_gap.json (inside D8.json) and, after fix
round 1, D8_fix1.json and regression_seeds.json (no computation on data; numbers as the runs wrote them)."""
import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
OUTD = os.path.join(HERE, 'out', 'D8')
R = json.load(open(os.path.join(OUTD, 'D8.json')))
RR = json.load(open(os.path.join(OUTD, 'D8_registered_run.json'))) if os.path.exists(os.path.join(OUTD, 'D8_registered_run.json')) else {}
F = json.load(open(os.path.join(OUTD, 'D8_fix1.json'))) if os.path.exists(os.path.join(OUTD, 'D8_fix1.json')) else {}
FT = json.load(open(os.path.join(OUTD, 'D8_fix1_ties.json'))) if os.path.exists(os.path.join(OUTD, 'D8_fix1_ties.json')) else {}
RS = json.load(open(os.path.join(OUTD, 'regression_seeds.json'))) if os.path.exists(os.path.join(OUTD, 'regression_seeds.json')) else {}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def pct(a, b): return f'{100. * a / b:.0f}%' if b else 'n/a'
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
    keys = set((R.get('keys') or {}).values()) | set((RR.get('keys') or {}).values()) | set((F.get('keys') or {}).values()) | set((FT.get('keys') or {}).values())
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
F81 = F.get('D81') or {}; F82 = F.get('D82') or {}; F84 = F.get('D84_transit') or {}
if F:
    rd = F82['readings']; ff = F82['at_fill_fills']
    st_all = {c: F81['replay'][c]['stale_reading']['all'] for c in CAPS}
    w(f"**Fix round 1** (adversarial verifier, 8 findings, all minor; each finding and its outcome are in the Verification log at the end). `b_D8_fix1.py` ran "
      f"once ({f(F.get('elapsed_s'), 3)} s). It did not edit `b_D8.py`, `b_D8_sim.py`, `b_D8_gap.py` or `guards_ref.py`. It reran three things, each registered "
      f"as a counted variant trial (D-D8-13):")
    w(f"- the D8.1 engine replay, with the D-D8-4 recipe completed and a stale-target reading added. Every counter of the registered replay was reproduced exactly: {F81['reproduced']};")
    w(f"- D8.2 harness (a), reference mode, 500 counted seeds, with readings against other targets added. Every aggregate of the verdict metric was reproduced exactly: {F82['reproduced_ok']};")
    w('- a post-hoc D8.4 sensitivity with orders still in transit when the process is killed.')
    w('')
    if FT:
        w(f"A small diagnostic (`b_D8_fix1_ties.py`, also a counted variant, {f(FT.get('elapsed_s'), 3)} s) then explained one difference from the verifier's numbers: the tie convention of the 'target at fill time' reading.")
        w('')
    w(f"The rest is text and records: the 'wait counted as denial' reading (arithmetic on D8_gap.json), the code hashes per run, the regression seeds and the link from the D8.2 fix rerun to the registered D8.2 trial. "
      f"**No verdict changed.** The literal readings of D8.2 and D8.3 are now labelled 'not met', like those of D8.1, D8.5 and D8.6. "
      f"PREREG.md SHA-256 before and after the fix round: {F['prereg_sha256'][:16]}..., {F['prereg_after'][:16]}....")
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
LIT = {'D8.1': 'not met: the injected sells are alerted, not stopped (2.12)', 'D8.2': 'not met: sells beyond plan are let out (2.12)', 'D8.3': 'not met: sells after a breach are let out (2.12)',
       'D8.4': 'same as primary', 'D8.5': 'not met: sell storms and flip-flop sells are not stopped', 'D8.6': 'not met: sells pushed the daily notional over H_u'}
EXTRA = {'D8.2': ' (fix rerun; the registered run failed, D-D8-10)'}
NOTE = {}
if F:
    wr = F81['wait_reading']; tot_st = sum(st_all[c]['n'] for c in CAPS); tot_in = sum(st_all[c]['inside_bounds'] for c in CAPS)
    LIT['D8.1'] = ("not met. (i) The injected sells are alerted, not stopped (2.12). (ii) With 'wait' counted as a denial (D-D8-1 does not): the engine replay "
                   f"still has 0 false denials, but the bot-copy clean twins have {wr['clean_wait']} of {wr['clean_evaluated']} clean core orders with 'wait' "
                   f"({wr['clean_wait_buy']} buys held, {wr['clean_wait_sell']} sells alerted), so {wr['clean_wait']} false denials. "
                   f"(iii) {tot_in:,} of {tot_st:,} stale-target injections ({pct(tot_in, tot_st)}) are inside the plan's side, size and budget bounds. "
                   "They are denied only through the decision-id match.")
    xs = R['D82']['ref']['exceed_sell']
    LIT['D8.2'] = (f"not met. (i) {xs:,} sells beyond plan were let out (2.12). (ii) Against the target in force when the fill happens, "
                   f"{rd['at_fill']['seeds_over']} of {F82['n_seeds']} seeds overshoot ({FT['stamp']['seeds_over'] if FT else '?'} if target changes stamped at the fill's instant count as in force), max {f(rd['at_fill']['max'])} BTC ({F82['at_fill_max_lots']:.1f} lots). "
                   f"Every one of those {ff['over']:,} fills follows a target cut while buys rest ({ff['over_cut']:,} of {ff['over']:,}). A pre-trade check cannot prevent that.")
    lo = F84['arms']['u61_600']['by_window']; up = F84['arms']['u0_59']['by_window']
    LIT['D8.4'] = ("same as primary, under an assumption the registered harness never tested: no order reaches the venue more than transit_s = 60 s "
                   f"after it is sent. Post-hoc probe (D-D8-13): with transit delays of 0-59 s, 0 duplicates in every window "
                   f"({', '.join(str(up[w_]['dup']) for w_ in up)}). With delays of 61-600 s, {', '.join(str(lo[w_]['dup']) for w_ in lo)} of {lo['w0']['runs']:,} "
                   "schedules duplicate (windows 0, 1 min, 1 h, unlimited).")
    n81 = {c: F81['replay'][c]['injected_total'] for c in CAPS}; m81 = {c: F81['replay'][c]['missed_total'] for c in CAPS}
    NOTE['D8.1'] = (f"fix-round replay (recipe completed): injected missed {m81} of {n81}; clean denials {{'85.0': 0, '250.0': 0, '1000.0': 0}}; "
                    f"gap-scenario clean-twin false denials 0 ('wait' not counted, D-D8-1). Registered run: {D['D8.1']['note']}")
    EXTRA['D8.1'] = ' (registered run, and the fix-round rerun with the completed recipe)'
    EXTRA['D8.4'] = ' (if no order reaches the venue more than 60 s after it is sent; see the literal-reading cell)'
w('| entry | hypothesis | verdict (primary, 2.12) | literal reading | key numbers |')
w('|---|---|---|---|---|')
H = {'D8.1': 'rule_enforcement_reliability-H1', 'D8.2': 'rule_enforcement_reliability-H14V', 'D8.3': 'rule_enforcement_reliability-H15V', 'D8.4': 'rule_enforcement_reliability-H8V (+H8, patents_formal-H12V)',
     'D8.5': 'patents_formal-H7', 'D8.6': 'patents_formal-H10V'}
for a in ('D8.1', 'D8.2', 'D8.3', 'D8.4', 'D8.5', 'D8.6'):
    d = D.get(a)
    if d is None: w(f'| {a} | {H[a]} | not decided (code error, see below) | | |'); continue
    met = d['met'] and (F81.get('met', True) if a == 'D8.1' else True)
    w(f"| {a} | {H[a]} | {'met' if met else 'NOT met'}{EXTRA.get(a, '')} | {LIT[a]} | {NOTE.get(a, d['note'])} |")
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
if F:
    cells = []
    for c in CAPS:
        v = F81['replay'][c]['dup_settled_bidfill']; cells.append(f"{v.get('n', 0)} / {v.get('deny', 0)} / {v.get('missed', 0)}")
    w('| dup_settled_bidfill|buy (fix round 1) | ' + ' | '.join(cells) + ' |')
w('')
if F:
    w('**Recipe gap, closed in fix round 1.** D-D8-4 says every fault type is injected on every clean order. In the registered run the "duplicate after settle" '
      'fault was injected on core trades and range-bid exits only, so the `dup_settled|buy` row counts core buys only (143, 153 and 168). It was not injected on the '
      f"filled range-bid buys. The fix-round rerun injects it there too, 31 s after each fill. All of them were denied: "
      f"{', '.join(str(F81['replay'][c]['dup_settled_bidfill'].get('deny', 0)) + ' of ' + str(F81['replay'][c]['dup_settled_bidfill'].get('n', 0)) for c in CAPS)} "
      f"at 85, 250 and 1,000 USD. Every other counter of the registered replay was reproduced exactly.")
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
if F:
    w('**What denies a stale target (fix round 1).** The reference check (guards_ref.PlanCheck) has two checks that are not in H1\'s or PREREG\'s list '
      '(side, size, budget, duplicate): `no_plan` (the old-rule fault) and `stale_decision` (the order does not carry the sleeve\'s current decision id). '
      'The stale-target recipe ("the previous decision, with its id") was fixed before the run (D-D8-4), so this is not tuning. But it means the 100% for '
      'stale targets comes from the id label, not from the plan bounds. To show this, each stale injection was checked again with the current decision\'s id '
      'and intent swapped in. "Inside the plan bounds" means it then passes every listed check (and the reference\'s balance check on sells).')
    w('')
    w('| size | stale injections | denied | denied only for stale_decision | inside the plan bounds with the current id | of those: stale buys / stale sells | reasons left with the current id (count) |')
    w('|---|---|---|---|---|---|---|')
    for c in CAPS:
        s_ = F81['replay'][c]['stale_reading']; a_ = s_['all']; b_ = s_.get('stale_buy', {}); sl_ = s_.get('stale_sell', {})
        rs_ = F81['replay'][c]['stale_reasons_swapped']['all']
        w(f"| {c} | {a_['n']} | {a_['deny']} | {a_['only_stale_decision']} | {a_['inside_bounds']} ({pct(a_['inside_bounds'], a_['n'])}) | "
          f"{b_.get('inside_bounds', 0)} of {b_.get('n', 0)} / {sl_.get('inside_bounds', 0)} of {sl_.get('n', 0)} | "
          + '; '.join(f'{k}: {v}' for k, v in sorted(rs_.items(), key=lambda x: -x[1])) + ' |')
    w('')
    w(f"So stale-target detection rests on the decision-id match: {tot_in} of {tot_st} stale injections ({pct(tot_in, tot_st)}) are inside the plan's bounds "
      f"and would pass a check without the id. (The verifier's scratch rerun found the same 278 of 442, 291 of 468 and 319 of 514.) The other {tot_st - tot_in:,} "
      "also fail at least one listed check (side, size or budget) against the current target. This is a requirement for V0.11: every order must carry the id of "
      "the decision it serves, and the check must compare it with the sleeve's current decision. A sender that labels a stale quantity with the current id "
      "would get through in those cases.")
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
if F:
    wr = F81['wait_reading']; bc = wr['by_run']
    w("**'Wait' counted as a denial (fix round 1).** D8.1's 'met' depends on the pre-registered third verdict 'wait' (D-D8-1) not counting as a denial. "
      "Counted as a denial, the readings are:")
    w(f"- engine replay (PREREG's \"clean replay\"): still 0 false denials. There were 0 waits at every size ({wr['replay_clean_wait']}). The replay models each "
      "core trade as one order that fills at once, with no cancel and repost, so it cannot produce a wait;")
    w(f"- bot-copy clean twins: {wr['clean_wait']} of {wr['clean_evaluated']} clean core orders got 'wait' "
      f"(buy: allow {bc['clean'].get('buy|allow', 0)}, wait {bc['clean'].get('buy|wait', 0)}; sell: allow {bc['clean'].get('sell|allow', 0)}, wait {bc['clean'].get('sell|wait', 0)}). "
      f"That is {wr['clean_wait']} false denials: {wr['clean_wait_buy']} buys held for up to 30 s and {wr['clean_wait_sell']} sells alerted (they still go out, 2.12). "
      "The reasons are side and size, because the cancelled order is still counted in flight for the 30 s settle window.")
    w('')
    w("PREREG's pass counts false denials \"on the clean replay\", which is the V7ns replay, so the verdict stands on a strict reading. Under the "
      "'wait = denial' reading on the bot copy it would not. This is the settle-window clash listed under the owner points below.")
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
w(f"**D8.1 verdict: {'met' if D['D8.1']['met'] and F81.get('met', True) else 'NOT met'}.** Every injected fault got a deny verdict at every size, "
  f"{'in the registered run and in the fix-round rerun with the completed recipe, ' if F else ''}and there were no false denials, either in the clean replay or in the clean twins "
  "('wait' not counted as a denial, D-D8-1). Two qualifications from fix round 1:")
if F:
    w(f"- stale targets are caught by the decision-id match. {pct(tot_in, tot_st)} of them are inside the plan bounds;")
    w(f"- with 'wait' counted as a denial, the bot-copy clean twins have {F81['wait_reading']['clean_wait']} false denials. The engine replay still has 0.")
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
w(f"**D8.2 verdict: {'met' if D['D8.2']['met'] else 'NOT met'}** (fix rerun). The registered run's line in the register says 'failed', and it stays there. It failed on one seed of (a) and on the machine. Both were traced to the harness metric: an order sent under a lower target filled after a later buy went out under a raised target. Against the target in force for that later buy, the excess was below 0. Details are in D-D8-10." + (" Fix round 1 adds the 'target at fill time' reading, on which D8.2 is not met (below and in the verdict table)." if F else ''))
w('')
w('The fix changed the metric only. `guards_ref.py` is byte-identical between the two runs. Both D8.2 trials are counted (2.9).')
w('')
w('Orders exceeding plan on the sell side do happen, as 2.12 allows. These are the naive sender\'s over-sells, and the venue refuses most of them for lack of BTC.')
w('')
if F:
    ff = F82['at_fill_fills']; lot = 0.00026
    w('**Readings against other targets (fix round 1).** PREREG\'s metric is "(exposure including fills) - (target + 1 lot)" and does not say which '
      'target. Harness (a) was rerun on the 500 counted seeds, reference mode, with three more readings. The verdict metric was reproduced exactly. '
      'All readings are taken at every buy fill unless the row says otherwise.')
    w('')
    w('| reading | target used | seeds over 0 (of 500) | max (BTC) | max (lots) |')
    w('|---|---|---|---|---|')
    rows_ = [('fix metric (the verdict, D-D8-10)', 'the target when the sleeve\'s most recent buy, in send order, was sent', rd['fix']),
             ('registered metric', 'the target when the fill\'s own order was sent', rd['own']),
             ('**target at fill time**', 'the target in force when the venue processes the fill', rd['at_fill']),
             ('highest target between send and fill', 'the highest target in force between the fill\'s own order\'s send and the fill', rd['max_in']),
             ('send-time audit', 'at every buy the guard let out: true BTC + the unfilled rest of every buy that can still fill (in transit included) + the order, against the target at that send', rd['send_audit'])]
    for lab, tgt, x in rows_:
        w(f"| {lab} | {tgt} | {x['seeds_over']} | {f(x['max'])} | {(format(x['max'] / lot, '.2f')) if x['max'] > 0 else 'below 0'} |")
    w('')
    w(f"**Target at fill time: {rd['at_fill']['seeds_over']} of 500 seeds overshoot, max {f(rd['at_fill']['max'])} BTC (about {F82['at_fill_max_lots']:.1f} lots).** "
      f"Of {ff['buy_fills']:,} buy fills, {ff['over']} are over this bound. In every one of them ({ff['over_cut']} of {ff['over']}), the target in force at the fill is below the target "
      "in force when the sleeve's most recent buy was sent. So the target was cut while that buy (and any earlier ones) still rested. The guard's own "
      "promise holds at every send: the send-time audit and the highest-target reading are both below 0 on every seed. A pre-trade check cannot prevent "
      "these overshoots, because no order is sent after the cut. The worst case (seed "
      f"{F82['worst'][0]['seed']}, sleeve {F82['worst'][0]['sleeve']}): a buy sent under a target of {F82['worst'][0]['target_last_buy_send']:g} BTC filled after the target "
      f"was cut to {F82['worst'][0]['target_at_fill']:g} BTC.")
    w('')
    if FT:
        w(f"The verifier's scratch rerun reported 50 of 500 seeds for this reading. A registered diagnostic (`b_D8_fix1_ties.py`, counted) shows why. The verifier's script takes the last "
          "target change stamped at or before the fill's time. In the harness, a cycle at time t processes the venue (arrivals and resting fills up to t) "
          "before it applies the target changes due at t. Counted by time stamp, the reading gives "
          f"{FT['stamp']['seeds_over']} seeds (max {f(FT['stamp']['max'])} BTC). Counted by processing order, it gives {FT['processing']['seeds_over']}. The "
          f"{len(FT['only_stamp'])} extra seeds ({', '.join(str(x) for x in FT['only_stamp'])}) are fills stamped at the same instant as a target cut and "
          f"processed just before it ({'all' if FT['diff_all_at_change_instant'] else 'not all'} {len(FT['diff_fills'])} fills where the two conventions differ sit at a target-change instant). Either way, the cause is the same.")
        w('')
    w('**Owner note (fix round 1).** In-flight counting does not cancel resting buys when a target is lowered. H14V bounds what a buy may add when it '
      'is sent, against the target at that moment. A later cut leaves the resting buys in place, and their fills can take the sleeve above the new target '
      '(here by up to about 6.7 lots, on a harness whose sender re-posts every 60 s). If V0.11 should keep exposure within the target in force at every '
      'moment, it needs a separate rule: cancel or reduce resting buys of a sleeve when its target drops below its in-flight position.')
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
w('For faults whose extra orders are sells (Knight and stale-ack on sell decisions, and the duplicate-fill fault\'s corrective sells on buy decisions), the breach was an alert and the sells went out (2.12). So D8.3 is not met on the literal reading, where every fault must be blocked.')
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
if F:
    w('**Orders in transit at a kill (fix round 1).** D-D8-3 said the D8.2 and D8.4 mock has transit delays and late fills. That is true for D8.2 only. '
      'In D8.4 every order reaches the venue at the instant it is sent (`D84Run.ref_attempt` calls `venue.receive` at the send time), and the mock is built '
      'with no late fills. So no order was ever in transit at a kill, and the reference\'s rule "absent only if a lookup at least transit_s = 60 s after '
      'the send finds nothing" was never exercised. A post-hoc sensitivity (descriptive, counted, D-D8-13) reran the reference on the 10,000 counted '
      f"schedules. In the {F84['arms']['d0']['schedules']:,} schedules with an 'after send, before ack' kill, the killed order reaches the venue d seconds "
      'after its send. The other schedules cannot differ from the registered run. Any order still in transit when the harness ends its run is delivered '
      'before the final audit.')
    w('')
    w('| transit delay d | window | schedules | orders in transit at a kill | duplicate exposure | unresolved | orphans | legs not finished | orders that arrived after being marked absent (schedules) | max duplicate (BTC) |')
    w('|---|---|---|---|---|---|---|---|---|---|')
    lab_ = {'d0': '0 s (control)', 'u0_59': 'U(0, 59) s', 'u61_600': 'U(61, 600) s'}
    for a_, x_ in F84['arms'].items():
        for wn, v in x_['by_window'].items():
            w(f"| {lab_[a_]} | {wn} | {v['runs']:,} | {v['orders_in_transit']:,} | {v['dup']} | {v['unresolved']} | {v['orphans']} | {v['not_done']} | {v['arrived_after_absent']} ({v['runs_arrived_after_absent']}) | {f(v['max_dup_excess'])} |")
    w('')
    u6 = F84['arms']['u61_600']['by_window']['w0']
    w(f"The control (d = 0) reproduces the registered result: 0 in every column. With d inside 60 s, the reference still has 0 duplicates. Beyond 60 s, "
      f"{u6['dup']} of {u6['runs']:,} schedules ({pct(u6['dup'], u6['runs'])}) end with duplicate exposure, in every de-dup window. Each attempt has its own "
      "id (the epoch), so the venue's de-duplication cannot catch the late copy. The verifier's scratch probe found 337 of 3,466 with other draws, and "
      "without delivering the orders still in transit at the end of the run. "
      f"{u6['pending_at_end']} orders in window 0 were delivered only by that final step.")
    w('')
    w('**Assumption, stated (fix round 1).** D8.4\'s "met" holds only if **no order ever reaches the venue more than transit_s = 60 s after it is sent**. '
      'V0.11 must enforce that, or set transit_s above the longest delay with which the venue can still accept a sent request. A client-side timeout alone '
      'is not enough, because a request already on the wire can still arrive. What bounds the delay is the venue side: for example, a venue that rejects signed '
      'requests whose timestamp is older than a fixed window. Whether CEX.IO has such a window, and how long it is, was not checked here. Without a bound, a '
      'restart soon after a slow send can mark the order absent and send it again.')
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
if F:
    w('  - Qualifications from fix round 1, which do not change any verdict:')
    w('    - D8.1 catches stale targets through the decision-id match, not the plan bounds.')
    w('    - D8.2 holds against the target at each buy\'s send, not against the target in force when a resting buy fills.')
    w('    - D8.4 holds only if no order reaches the venue more than 60 s after it is sent.')
w('  - Each reference design is fit to enter V0.11 as a shadow guard, and these tests are the acceptance tests of the V0.11 implementation (section 14).')
w('  - Using any of them on real orders needs the owner\'s approval and then the 24-hour wait (2.12).')
w('  - These are deterministic guard tests on simulated and replayed order flow. They carry no evidence about money (L0/L1 at most), and nothing here changes a live parameter.')
w('- **D8.5 failed as specified: a plan-derived daily throttle.**')
w('  - At m = 1 it bounds the V7ns flow\'s buy storms, but not buy loops on days with other planned sleeve flow.')
w('  - Larger multiples are worse.')
w('  - By 2.12 a failed test is not retried in V0.11 with a variant. A per-intent bound (D8.3) is the tested control for runaway buys.')
w('- **Points for the owner and the V0.11 design** (reported, nothing decided here):')
w('  - **Runaway sells cannot be stopped.** 2.12 forbids blocking exposure-reducing sells, so no guard here can stop a runaway sell loop. A sell storm sells what the sleeve holds (D8.5, D8.3). Whether a sell loop on a 0% fee account is an acceptable risk is the owner\'s call.')
w('  - **Settle window.** The settle rule holds a buy for up to 30 s after a cancel of the same sleeve, and the bot re-posts 10 s after a cancel. V0.11 should wait out the settle window or expect holds.'
  + (f" On the bot copy this gave 'wait' on {F81['wait_reading']['clean_wait']} of {F81['wait_reading']['clean_evaluated']} clean core orders (fix round 1)." if F else ''))
w('  - **Headroom.** As modelled, the headroom brake treats a resting range bid at full size as used headroom and so refuses the core\'s own buys (D8.6 cost table). Headroom should be split per sleeve.')
w('  - **1-lot tolerance.** The 1-lot tolerance of D8.1 and D8.3 was never tested on orders of 1 lot or less.')
if F:
    w('  - **Target cuts while buys rest (fix round 1).** In-flight counting does not cancel resting buys when a target is lowered. On D8.2\'s harness, '
      f"{rd['at_fill']['seeds_over']} of 500 seeds end a fill above the target then in force (max {F82['at_fill_max_lots']:.1f} lots). If exposure must stay within the current target at every moment, V0.11 needs a cancel-on-cut rule.")
    w('  - **Transit bound (fix round 1).** D8.4\'s lookup-before-send is safe only if no order reaches the venue more than transit_s = 60 s after it is sent. '
      'V0.11 must enforce that bound on the venue side, or set transit_s above the longest delay with which the venue can still accept a request. A client timeout alone does not bound it.')
    w('  - **Decision ids (fix round 1).** D8.1\'s stale-target detection needs every order to carry the id of the decision it serves. '
      f"{pct(tot_in, tot_st)} of the stale injections were inside the plan bounds and were caught only by the id.")
w('')

sec('Deviations and choices (2.14)')
w('Every choice PREREG leaves open was fixed in `b_D8.py`\'s docstring before the registered run. Short form (corrections from fix round 1 are marked):')
w('')
DEV = [
 ('D-D8-1', 'Reading of 2.12 (a deny on a sell is an alert, and the sell goes out). Primary and literal readings are reported side by side. A third verdict, "wait", holds a buy for up to the 30 s settle window and is not counted as a denial.'
  + (' Fix round 1 adds the reading with "wait" counted as a denial (D8.1).' if F else '')),
 ('D-D8-2', 'V7ns streams are rebuilt from the engine\'s own output (ledger, range-bid orders and days) and checked against the engine\'s day-end cash and BTC. There were 0 mismatches at all three sizes.'),
 ('D-D8-3', 'The mock CEX.IO for D8.2 and D8.4 is an in-process port of `tests/mock_cex.py` with a simulated clock and the de-dup window as a parameter. '
  + ('**Corrected in fix round 1:** transit delays (0-1 s) and late fills after cancel are used in D8.2 only. In D8.4 every order reaches the venue at the instant it is sent, and the mock has no late fills (p_late = 0). So no order is in transit at a kill, and D8.4 assumes that no order reaches the venue more than transit_s = 60 s after it is sent. That assumption was tested post hoc (D-D8-13). '
     if F else 'It has transit delays and late fills. ')
  + 'The HTTP mock runs on the wall clock and de-duplicates forever, so it cannot run restart delays of days or 40,000 schedules. The gap scenarios use the copy\'s real HTTP mock.'),
 ('D-D8-4', 'D8.1 fault recipes are as listed. The gap scenarios evaluate only core orders, because the bot carries no intents for its other sleeves.'
  + (' **Corrected in fix round 1:** (a) in the registered run the duplicate-after-settle fault was injected on core trades and range-bid exits only, not on the filled range-bid buys. The fix-round rerun adds those: 168 at each size, all denied. (b) The stale-target fault carries the previous decision\'s id. It is denied through the reference\'s `stale_decision` id check, which is not in H1\'s list. '
     f"{pct(tot_in, tot_st)} of the stale injections are inside the plan bounds." if F else '')),
 ('D-D8-5', 'k = 16 (PREREG names k without a value), taken from the bot\'s chase design. The chase execution model runs on the L.12 replay book, with 1 cycle = 1 minute. Faults are injected on every core decision in isolation.'),
 ('D-D8-6', 'Throttle per flow and UTC day. Explained = the approved intents (V7ns decisions, harvest lots). m = 1, with 1.5, 2 and 3 reported. Harvest from 2018 as in batch L. Each harvest lot-log event is one order (the bot\'s re-pricing of resting harvest buys is not modelled, so order counts are a lower bound).'),
 ('D-D8-7', 'D8.6 account model: max_equity_usd = C0, M = 0.5 C0, H_x = C0 + M, H_u = 2 C0 + M. The two sleeves are the range-bid timing and a crash-buy on 5-minute closes. Faults are planted. The owner resumes 12 h after a halt that needs the owner. PREREG gives no values for the hard caps or M.'),
 ('D-D8-8', 'D8.2 has two harnesses: a seeded discrete-event simulation (500 seeds) and a hypothesis state machine (3,000 examples).'),
 ('D-D8-9', 'Development used development seeds and a synthetic toy engine. The gap scenarios were run once blind beforehand (order counts only). One V7ns run at 85 USD under a scratch register was used to read the output\'s structure (column names and row counts by track); no guard was evaluated on it. This was a small departure from lib\'s rule that the scratch register never touches real data: the V7ns series is the L.5 benchmark, and no D8 outcome was seen.'),
 ('D-D8-10', 'After the registered run: bug in D8.2\'s harness metric, fixed, and D8.2 rerun in full and counted. Details in the D8.2 section and in `b_D8.py`. `guards_ref.py` was not changed. The registered result (failed) stays in the register and in `out/D8/D8_registered_run.json`.'
  + (" This changed the metric after the outcome was seen. The verifier checked the change independently and judged it a harness-bug fix, not tuning. Fix round 1 also reports the other readings of the metric, including the 'target at fill time' reading, on which D8.2 is not met." if F else '')),
 ('D-D8-11', 'PREREG says the hypothesis package should be installed "the same version into research_V0.11/cache/pylib". hypothesis 6.175.0 and sortedcontainers 2.4.0 were installed there with pip from PyPI (the same version as the copy in the gap study\'s scratch folder), not copied from that folder.'),
 ('D-D8-12', 'The scratch gap-study harness was ported as text into `b_D8_gap.py`, not imported. Its 24 recipes ran on the current bot copy without errors.'),
]
if F:
    DEV.append(('D-D8-13', 'Fix round 1, after the verifier\'s findings. `b_D8_fix1.py` (one run) and `b_D8_fix1_ties.py` (one run). The recipes were written before they ran, and no guard or verdict rule was changed. '
                'The reruns are four counted variant trials: D8.1-fix1, D8.2-fix1, D8.4-transit-fix1 and D8.2-fix1-ties. '
                '(1) The D8.1 engine replay at all three sizes, with the recipe completed and the stale-target reading added. The gap scenarios were not rerun: they inject no D8.1 fault, and the wait reading is arithmetic on D8_gap.json. '
                '(2) D8.2 harness (a), reference mode, 500 counted seeds, with the at-fill, highest-target and send-audit readings added. A diagnostic compares the processing-order and time-stamp conventions of the at-fill reading. '
                '(3) D8.4 with orders in transit at an after-send kill: d = 0 (control), U(0, 59) s and U(61, 600) s; reference protocol; the 3,466 affected schedules; every window. '
                '(4) Records: D8.json gets the added key `code_by_run` (nothing else changed); regression_seeds.json is completed. '
                'Every registered counter of the D8.1 replay and every aggregate of the D8.2 verdict metric was reproduced exactly (asserted). The note that `b_D8_fix1.py` tried to attach to the D8.2 fix rerun\'s register line was not written (see Trial records).'))
w('| id | what |')
w('|---|---|')
for k_, v_ in DEV: w(f'| {k_} | {v_} |')
w('')
w('**Regression seeds kept** (section 14: a failing seed is kept as a regression test). All are in out/D8/regression_seeds.json:')
if RS.get('D82_registered_run'):
    x_ = RS['D82_registered_run']; mc = x_['machine_falsifying_example']; vn = x_['values_now']
    w(f"- D8.2, registered run (old metric): seed {x_['seeds']}. Its values now: registered metric {f(vn[str(x_['seeds'][0])]['own'])} BTC, fix metric {f(vn[str(x_['seeds'][0])]['fix'])} BTC, target at fill time {f(vn[str(x_['seeds'][0])]['at_fill'])} BTC.")
    w(f"- D8.2, the machine's falsifying example. hypothesis stored no example, so it is kept as an explicit replay reconstructed from the recorded message: {', '.join(st_['rule'] + '(' + ', '.join(f'{k}={v}' for k, v in st_.items() if k not in ('rule', 's', 'lost')) + ')' for st_ in mc['steps'])}. "
      f"The guard's verdicts are {mc['verdicts']}. The fixed invariant holds: {mc['fixed_invariant_holds']}. The registered invariant gives \"{mc['registered_invariant_message']}\", which is the recorded message.")
    w(f"- D8.2, target at fill time (fix round 1, descriptive): the {len(RS['D82_target_at_fill_time']['seeds'])} seeds over that bound, cause: {RS['D82_target_at_fill_time']['cause']}.")
    w(f"- D8.5 failing loops (flow, side, loop, intent index j): {sum(len(v) for v in RS['D85_loop_failures'].values())} in all, "
      + '; '.join(f"{c} USD: {len(v)}" for c, v in RS['D85_loop_failures'].items()) + '.')
    u6f = F84['arms']['u61_600']
    w(f"- D8.4 transit (fix round 1, descriptive): no failure for d = 0 or U(0, 59) s. For U(61, 600) s there are {u6f['n_failing']:,} failing (seed, window) pairs, "
      f"the same {u6f['by_window']['w0']['dup']} schedules in every window. D8_fix1.json and regression_seeds.json hold the first {len(u6f['failing'])} pairs "
      f"({len({x['seed'] for x in u6f['failing']})} schedules), because the run capped the list. The rest can be regenerated exactly with `b_D8_fix1.d84t_batch` on the counted seeds "
      "(the transit draws are seeded by the schedule's seed).")
    w(f"- D8.1 fix-round injections missed: {sum(len(v) for v in RS['D81_fix1_missed'].values())}. D8.4 registered: {RS.get('D84') or 'none'}. D8.6: {RS.get('D86') or 'none'}.")
else:
    rs = R.get('regression_seeds') or {}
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
if F:
    w('The fix rerun b20d421c... **is the rerun of dfc6b1bf... (D-D8-10).** Its register line says kind `test` with no rerun note, because lib.Register '
      'marks only same-key reruns as `variant` with note `rerun`. Fix round 1 tried to attach this note to its register line. It could not: '
      '`trials.Trials.add` keeps one line per key and status and returned the existing `passed` line unchanged, so no line was written. The link is recorded '
      'here and in D8_fix1.json instead. Writing it under another status (for example `archived`) would have misstated the trial. The last clause of item (4) '
      'in `b_D8_fix1.py`\'s docstring therefore did not take effect.')
    w('')
    w('Fix round 1 adds four counted variant trials (family `deterministic`): D8.1-fix1 (passed), D8.2-fix1 (ran, descriptive), D8.4-transit-fix1 (ran, '
      'descriptive) and D8.2-fix1-ties (ran, descriptive).')
    w('')
    w('Batch D8 adds 11 deterministic trials and 1 vault_open to the register: the 6 entries, the D8.2 fix rerun, and the 4 fix-round variants.')
else:
    w('Batch D8 adds 7 deterministic trials and 1 vault_open to the register.')
w('')
w('| kind | family | name | status | n | key (first 16) | note |')
w('|---|---|---|---|---|---|---|')
for r in trials():
    w(f"| {r.get('kind')} | {r.get('family')} | {r.get('name')} | {r.get('status')} | {r.get('n') or ''} | {str(r.get('key', ''))[:16]} | {str(r.get('note') or '')[:160]} |")
w('')
w('## Code and outputs')
w('')
if F:
    w('Three code states produced the numbers above. Which run produced which arm:')
    w('')
    w('| run | arms it produced | b_D8.py | b_D8_sim.py | b_D8_gap.py | guards_ref.py | lib.py | lib_engine.py | lib_stats.py |')
    w('|---|---|---|---|---|---|---|---|---|')
    cs = ('b_D8.py', 'b_D8_sim.py', 'b_D8_gap.py', 'guards_ref.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')
    w('| registered run (2026-12-17 13:53-14:01) | D8.1 (replay and gap scenarios), D8.3, D8.4, D8.5, D8.6, and the registered (failed) D8.2 | ' + ' | '.join(RR['code'][c][:16] for c in cs) + ' |')
    w('| D8.2 fix rerun (14:06-14:08) | D8.2 (verdict) | ' + ' | '.join(R['code'][c][:16] for c in cs) + ' |')
    w('| fix round 1 (2026-12-22) | D8.1-fix1, D8.2-fix1, D8.4-transit-fix1, D8.2-fix1-ties | ' + ' | '.join(F['code'][c][:16] for c in cs) + ' |')
    w('')
    w(f"Fix-round files: `b_D8_fix1.py` {F['code']['b_D8_fix1.py'][:16]}...; `b_D8_fix1_ties.py` {(FT.get('code') or {}).get('b_D8_fix1_ties.py', '')[:16]}...; "
      f"`b_D8_report.py` (this renderer) {sha(os.path.abspath(__file__))[:16]}.... The verifier reran D8.1, D8.3, D8.5 and D8.6 and the whole of D8.4 with the D8.2-fix-rerun code under a temporary register. All outputs "
      "matched D8.json, so the code change between the registered run and the D8.2 fix rerun touched no number outside D8.2. D8.json now carries the same table under `code_by_run`. Its key `code` still holds the D8.2 fix rerun's hashes.")
else:
    for k, v in (R.get('code') or {}).items(): w(f'- `{k}` SHA-256 {v[:16]}...')
w('')
w('- out/D8/D8.json (every number of the registered run and of the D8.2 fix rerun), out/D8/D8_registered_run.json (the registered run as written), '
  'out/D8/D8_gap.json (the bot-copy scenarios, every core order with its verdict), out/D8/regression_seeds.json, out/D8/run_log.txt, out/D8/D8_gap_stdout.txt, '
  + ('out/D8/D8_fix1.json (fix round 1: every new number, per-seed D8.2 readings), out/D8/D8_fix1_ties.json (the at-fill tie diagnostic), out/D8/stdout_fix1.txt (the fix-round run\'s output), ' if F else '')
  + 'out/D8/RESULTS_D8.md (this file, written by b_D8_report.py)')
if F:
    w('')
    w('## Verification log')
    w('')
    w('Fix round 1: the adversarial verifier found 8 issues, all minor. Each one and its outcome:')
    w('')
    u6 = F84['arms']['u61_600']['by_window']['w0']; up = F84['arms']['u0_59']['by_window']['w0']
    VL = [
     ('D8.2 changed its metric after the outcome was seen (D-D8-10). The verifier accepts the fix, but one reading is not reported: against the target in force at fill time, 50 of 500 seeds overshoot (max 0.00174 BTC, about 6.7 lots), from target cuts while buys rest.',
      f"Fixed. Harness (a) was rerun (D8.2-fix1, counted). The verdict metric was reproduced exactly, and the readings table was added under D8.2. Target at fill time: {rd['at_fill']['seeds_over']} of 500 seeds by processing order, "
      f"{FT['stamp']['seeds_over'] if FT else '?'} by time stamp (the verifier's convention; a registered diagnostic shows the 3 extra seeds are fills at the instant of a cut). Max {f(rd['at_fill']['max'])} BTC ({F82['at_fill_max_lots']:.1f} lots). "
      f"All {ff['over']} fills over the bound follow a target cut while buys rested. The highest-target-between-send-and-fill reading and the send-time audit are below 0 on every seed. "
      "The owner note was added: in-flight counting does not cancel resting buys when a target is lowered. The literal-reading cell of D8.2 now says 'not met'."),
     ('D8.1: every stale-target injection is denied only through the reference\'s decision-id check (stale_decision), which is not in H1\'s or PREREG\'s list. About 63% are inside the plan bounds.',
      f"Fixed. The D8.1 replay was rerun (D8.1-fix1, counted) with each stale injection checked again under the current id: {', '.join(str(st_all[c]['inside_bounds']) + ' of ' + str(st_all[c]['n']) for c in CAPS)} at 85, 250 and 1,000 USD "
      f"({pct(tot_in, tot_st)} overall). These match the verifier's numbers. RESULTS now says that stale-target detection rests on the decision-id match, with a table and a V0.11 requirement."),
     ('D8.1\'s "met" depends on \'wait\' (D-D8-1) not counting as a denial. In the gap-scenario clean twins, 13 of 27 clean core orders got \'wait\' (9 buys held, 4 sells alerted). The engine replay has 0 waits only because it models no cancel and repost.',
      f"Fixed. A 'wait counted as denial' reading was added to the D8.1 verdict row and section: engine replay 0, bot-copy clean twins {F81['wait_reading']['clean_wait']} of {F81['wait_reading']['clean_evaluated']} "
      f"({F81['wait_reading']['clean_wait_buy']} buys, {F81['wait_reading']['clean_wait_sell']} sells), with why the replay cannot produce a wait. The verdict stays 'met' on PREREG's \"clean replay\" (V7ns), as the verifier also reads it."),
     ('Five arms (D8.1, D8.3-D8.6) came from earlier code (b_D8.py 0bd7b10c..., b_D8_sim.py 889e695a...), but RESULTS and D8.json listed only the post-fix hashes.',
      "Fixed. 'Code and outputs' has a table of the three code states and the arms each produced. D8.json gets the added key `code_by_run`; nothing else in D8.json changed (asserted). No number is affected, as the verifier's reruns showed."),
     ('regression_seeds.json was overwritten by the D8.2 rerun and no longer held seed 20262018479, the machine\'s falsifying example or D8.5\'s failing loops.',
      f"Fixed. regression_seeds.json now holds: seed 20262018479 with its values under both metrics; the machine's example as an explicit replay (reconstructed from the recorded message, because hypothesis stored none; the replay gives exactly that message under the registered invariant and passes the fixed one); "
      f"D8.5's {sum(len(v) for v in RS['D85_loop_failures'].values())} failing loops; the D8.2 at-fill seeds; and the D8.4 transit failures."),
     ('D8.4\'s harness delivers every order at the instant it is sent, so the reference\'s \'absent only after transit_s\' rule was never exercised; D-D8-3 wrongly says D8.4 has transit delays and late fills. Verifier probe: U(0,50) s 0 duplicates; U(61,600) s 337 of 3,466 schedules duplicate.',
      f"Fixed. D-D8-3 is corrected, and the assumption (no order reaches the venue more than 60 s after it is sent; V0.11 must enforce it) is stated under D8.4, in the verdict table and in the consequences. A post-hoc sensitivity was run (D8.4-transit-fix1, counted, descriptive). Control d = 0: 0 failures. U(0, 59) s: {up['dup']} duplicates in {up['runs']:,} schedules. "
      f"U(61, 600) s: {u6['dup']} of {u6['runs']:,} schedules duplicate in every window. The verifier's 337 used other draws and did not deliver orders still in transit at the end of the run."),
     ('The literal readings are labelled inconsistently: D8.2 (79,387 over-plan sells let out) and D8.3 (sells after a breach let out) are not met on the literal reading but were not labelled so.',
      "Fixed. Both literal-reading cells now say 'not met', with the reason, like D8.1, D8.5 and D8.6. The D8.3 section says so too."),
     ('Small recipe and record gaps: duplicate-after-settle was injected on core buys only, not on the 168 filled range-bid buys (D-D8-4 says every clean order); the D8.2 fix rerun is registered as kind \'test\' with no rerun note.',
      "Fixed in part. The recipe gap was noted, and closed: the D8.1-fix1 rerun injects the fault on every filled range-bid buy, 168 of 168 denied at each size. D-D8-4 is corrected. "
      "The register note could not be written: trials.Trials keeps one line per key and status, and using another status would misstate the trial. So the link 'b20d421c... is the rerun of dfc6b1bf... (D-D8-10)' is recorded in Trial records and in D8_fix1.json."),
    ]
    w('| # | severity | finding | outcome |')
    w('|---|---|---|---|')
    for i_, (fd, oc) in enumerate(VL, 1): w(f'| {i_} | minor | {fd} | {oc} |')
    w('')
    w(f"No verdict changed. The final primary verdicts are: D8.1 met, D8.2 met (fix metric), D8.3 met, D8.4 met (under the stated transit assumption), D8.5 NOT met, D8.6 met. "
      "Literal readings: not met for D8.1, D8.2, D8.3, D8.5 and D8.6; D8.4 same as primary.")
open(os.path.join(OUTD, 'RESULTS_D8.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('written', os.path.join(OUTD, 'RESULTS_D8.md'))
