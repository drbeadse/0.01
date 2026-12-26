"""V0.11 stage 2, batch S2A (B2: one gate, three states, temporal monitors): the fix round after the adversarial review.
Each section is one of the review's findings: a check that fails on the batch as first built and passes on the fix.
L  the 16 gate sub-switches (enforce.gate.<check>), each run off, in shadow and on in the executor's own gate: off = the check is not
   evaluated at all (n/a, no record), shadow = a would-deny and the order goes, on = the denial is enforced; with mixed modes an enforced
   denial is recorded under the check that enforced it, and the check that only watched keeps its own would-deny (D3, findings 3 and 5).
M  the exits-never-blocked watchdog with the running bot's clock (it moves between an order's 'placed' and the monitor's read): an attempt
   is an order, told by its id; a resting exit is no page; a full exit is not hidden behind "no free BTC"; "2 steps" are steps that ran;
   the clocks stand still under a hold; the maker-first phase is bounded by the chase's own waiting time; the terminal monitor leaves
   the orders that rest by design alone (findings 1 and 11).
N  the equivalence evidence: every parameter of the test paths' requests against the stage-1 recording, four stage-0 holds that the first
   fixture never exercised, and a ReplayVenue day; each with the gate off, in shadow and on (finding 12).
O  the gate's details: cancel-on-cut credits the chase's decision-time target (no cancel / re-place loop when the price rises under a
   resting core buy), a buy S0-10 still holds as lost is in flight for the projections, an exit cut below the exchange minimum is not
   sent, the n/a rule is decided from the build (never from an input), the private order calls outside the one sender are pinned
   (findings 4, 9, 10, 13, 8).
P  the restart budget inside the bot (a thread restart, a process start and a wake are no hang; an escalation ends when the loop works
   again, or by the owner) and the state record with the policy's own time rules (T_clear, the cap on automatic resumes, the owner's
   resume for a money-rule cause) (findings 2 and 6).
Q  the phone loop beside the setup's chat discovery and beside a second reader of the same Telegram bot (finding 7).
R  the CI bots: a table of switch values that no test reads is no evidence (D3), the stage-0 catalogue mapped to its regression checks and
   the parts that are not built listed on every run (D4) (findings 3 and 13).
The second fix round (after the re-check of the first one) adds:
M11-M19  the exit watchdog follows the core's own last sizing (a deposit, a lower cap or dial, a release or a budget of the harvest inside a
   decision day), not the target frozen at the decision; one plan period without a sizing falls back to the plan.
L5-L7  an enforced wait (a late fill may still come) stays enforced whatever any other check does, for each of the 16 sub-switches.
O6-O10  details no check noticed: the chase of an old decision, lost buys at the 20 order limit, an exit cut under the dollar minimum, the
   price of that test, the core sleeve switched off by the owner.
P9-P16  the record's own ticket: it clears the record and lifts nothing; a paper account; a loop name of an older build; the page's row.
Q4-Q7  the Telegram setup never takes a stranger's chat.
tests/fixtures/s2a_fix_equiv.json was recorded on the stage-1 code (fac90a9) by tests/s2a_fix_scen.py. Throwaway folders, the in-process
paper venue, the replay venue and the mock CEX.IO and Telegram only: no internet, no keys, no real orders. No stored market data is read
but the replay sample of O1 (the V7ns daily targets, 2017-11-15 to 2017-12-15)."""
import os, sys, json, time, copy, math, random, re, ast, shutil, tempfile, traceback, itertools, threading
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, gapaudit as GA, policy as PL, pretrade as PT, monitors as MO, phone as PH, tradestate as TS
import s2a_scen as SC, s2a_replay as RP, s2a_fix_scen as FS

CH = ('state', 'plan', 'safety', 'exch', 'side_size', 'inflight', 'budget', 'cash', 'exposure', 'dup_intent', 'collar', 'flow', 'venue', 'clock', 'envelope', 'pair')
ALL_ON = dict({'gate': 'on'}, **{'gate.' + c: 'on' for c in CH})
B3_OFF = {'collar': 'off', 'flow_brake': 'off', 'headroom': 'off', 'venue': 'off', 'venue_freeze': 'off', 'sentinel': 'off',
          'envelope': 'off', 'intent_ids': 'off', 'order_fsm': 'off', 'sleeve_ctl': 'off', 'harm': 'off'}      # V0.11 S2C (B4): its records are measured in tests/test_v011_s2c.py (these plans carry no envelope)
OFF = dict({'gate': 'off', 'states': 'off', 'post_trade': 'off', 'phone': 'off'}, **B3_OFF)
S2A_SHADOW = dict(B3_OFF)
FIX2 = json.load(open(os.path.join(here, 'fixtures', 's2a_fix_equiv.json'), encoding='utf-8'))


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


def mk(enforce=None, usd=1000., core=.5, **kw):
    E = Env(usd=usd, px=70000., core_target=core, cfg=dict(enforce=dict(enforce)) if enforce is not None else None, **kw)

    def comp(p):
        p['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=E.T[0]); p['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=None)
    E.comp = comp; comp(E.plan); return E


def lim(base_min=LB.Limits(None).base_min, quote_min=10.): return dict(base_min=base_min, quote_min=quote_min, lot=1e-8)


def order(side='buy', qty=.001, sleeve='core', price=50000., **kw):
    o = dict(sleeve=sleeve, side=side, qty=qty, price=price, otype='Limit', tif='GTC', pair='BTC-USD', decision='d1'); o.update(kw); return o


def ctx0(**kw):
    """a clean gate context (the core at 0.002 BTC, explained 0.004 BTC, a fresh plan, 1,000 USD free); the checks whose provider is another
    batch's or not built are n/a, as the executor's own context has them with those providers off"""
    c = dict(now=1.8e9, na={'dup_intent': 'provider_absent:intent_ids', 'envelope': 'provider_absent:envelope', 'collar': 'provider_off:collar', 'flow': 'provider_off:flow_brake',
                            'headroom': 'provider_off:headroom', 'budget': 'not_built:sleeve_budgets', 'clock': 'paper_venue'},
             px=50000., lim=lim(), lot1=PT.min_qty(50000., lim()), fee=.0025, settle_s=30., plan_age_s=10., plan_max_age_s=900., parts_bad={},
             books=dict(core=.002, harvest=0., bid=0., swing=0., lab=0., manual=0.), orders=[], explained=dict(core=dict(buy=.004, sell=.004, decision='d1')),
             enabled=dict(core=True, bid=False, swing=False, lab=False, harvest=True), free_usd=1000., free_btc=.002, bot_free_btc=.002, open_n=0, inputs={})
    c.update(kw); return c


# ================================================================ L. the gate's sub-switches, each run off, in shadow and on (findings 3, 5)
SUB_RUNS = [                 # (sub-switch, value): every pair below is run in the executor's own _gate by L1 (one line a switch; D3 reads the lines, the loop runs them)
    ('gate.state', 'off'), ('gate.state', 'shadow'), ('gate.state', 'on'),
    ('gate.plan', 'off'), ('gate.plan', 'shadow'), ('gate.plan', 'on'),
    ('gate.safety', 'off'), ('gate.safety', 'shadow'), ('gate.safety', 'on'),
    ('gate.exch', 'off'), ('gate.exch', 'shadow'), ('gate.exch', 'on'),
    ('gate.side_size', 'off'), ('gate.side_size', 'shadow'), ('gate.side_size', 'on'),
    ('gate.inflight', 'off'), ('gate.inflight', 'shadow'), ('gate.inflight', 'on'),
    ('gate.budget', 'off'), ('gate.budget', 'shadow'), ('gate.budget', 'on'),
    ('gate.cash', 'off'), ('gate.cash', 'shadow'), ('gate.cash', 'on'),
    ('gate.exposure', 'off'), ('gate.exposure', 'shadow'), ('gate.exposure', 'on'),
    ('gate.dup_intent', 'off'), ('gate.dup_intent', 'shadow'), ('gate.dup_intent', 'on'),
    ('gate.collar', 'off'), ('gate.collar', 'shadow'), ('gate.collar', 'on'),
    ('gate.flow', 'off'), ('gate.flow', 'shadow'), ('gate.flow', 'on'),
    ('gate.venue', 'off'), ('gate.venue', 'shadow'), ('gate.venue', 'on'),
    ('gate.clock', 'off'), ('gate.clock', 'shadow'), ('gate.clock', 'on'),
    ('gate.envelope', 'off'), ('gate.envelope', 'shadow'), ('gate.envelope', 'on'),
    ('gate.pair', 'off'), ('gate.pair', 'shadow'), ('gate.pair', 'on')]


def fault(c):
    """(order, context, the codes of check c) of a fault that only check c of the gate catches; no codes for a check this build cannot raise"""
    o = order(qty=.001); k = {}; drop = (); codes = set()
    if c == 'state': k = dict(state=dict(state='REDUCING', why='feed', enforced=True)); codes = {'G_REDUCING'}
    elif c == 'plan': k = dict(plan_age_s=2000.); codes = {'G_PLAN_STALE'}
    elif c == 'safety': k = dict(inputs=dict(risk=dict(fn=lambda: None, max_age_s=900., key='block_entries', kind='bool'))); codes = {'G_SAFETY_INPUT'}
    elif c == 'exch': o = order(qty=.0001); codes = {'G_EXCH_MIN'}
    elif c == 'side_size': o = order(qty=.004); codes = {'G_SIZE', 'G_SIDE'}          # twice what the plan explains (0.002 BTC to the target), well within the free dollars
    elif c == 'inflight':                    # a buy cancelled 5 s ago can still show a late fill: the same buy again waits (G_SETTLE)
        o = order(qty=.002); k = dict(orders=[dict(cid='z', sleeve='core', side='buy', qty=.002, filled=0., final=True, status='cancelled', placed=1.8e9 - 60, final_t=1.8e9 - 5)]); codes = {'G_SETTLE'}
    elif c == 'budget': o = order(qty=.002); k = dict(explained=dict(core=dict(buy=.004, sell=.004, decision='d1', budget=50.))); drop = ('budget',); codes = {'G_SLEEVE_BUDGET'}
    elif c == 'cash': k = dict(free_usd=10.); codes = {'G_CASH'}
    elif c == 'exposure': k = dict(cap_room_usd=10., cap_inflight_usd=0.); codes = {'G_EXPOSURE_CAP'}
    elif c == 'collar':
        o = order(qty=.001, price=51000.); k = dict(collar=dict(ok=True, bid=49995., ask=50005., mid=50000., ref=50000., w1=.003, w2=.004, tick=.1, l1={})); drop = ('collar',); codes = {'G_COLLAR_TOUCH', 'G_COLLAR_REF'}
    elif c == 'flow': k = dict(flow=dict(tripped=dict(why='test'))); drop = ('flow',); codes = {'G_FLOW'}
    elif c == 'venue': k = dict(open_n=20, orders=[dict(cid=f'r{i}', sleeve='harvest', side='buy', qty=.0003, filled=0., final=False, status='open', placed=1.8e9 + i) for i in range(20)]); codes = {'G_OPEN_CAP'}
    elif c == 'clock': k = dict(clock_off_s=30.); drop = ('clock',); codes = {'G_CLOCK'}
    elif c == 'pair': o = order(qty=.001, pair='XRP-USD'); codes = {'G_PAIR'}

    def ctx():
        x = ctx0(**k); x['na'] = {a: b for a, b in x['na'].items() if a not in drop}; return x
    return o, ctx, codes


def subswitches():
    E = mk(dict(ALL_ON, collar='on')); b = E.bot
    bad = []; seen = set(); n = 0
    for key, mode in SUB_RUNS:
        c = key[len('gate.'):]; o, ctx, codes = fault(c); seen.add((c, mode)); n += 1
        b.cfg['enforce'] = dict(ALL_ON, collar='on', **{key: mode}); b._gate_ctx = lambda o_: ctx()
        E.T[0] += 400.; n0 = len(blocks(b)); g = b._gate(dict(o)); new = [x['code'] for x in blocks(b)[n0:]]
        found = [x for x, _ in (g.get('codes') or []) + (g.get('notes') or [])]
        if not codes:              # a check this build cannot raise (its provider is absent): n/a whatever its switch says, and nothing is denied by it
            if not (g['allow'] and c in g['na'] and not any(x.startswith('G_') for x in new)): bad.append((c, mode, 'not n/a', g.get('code'), new))
            continue
        if mode == 'off':
            if not (g['allow'] and c in g['na'] and not (set(found) & codes) and not any(x in codes or x[:-6] in codes for x in new)): bad.append((c, mode, g.get('allow'), found, new))
        elif mode == 'shadow':
            if not (not g['allow'] and not g['enforce'] and g['code'] in codes and (g['code'] + '_would') in new and g['code'] not in new and c not in g['na']): bad.append((c, mode, g.get('code'), g.get('enforce'), new))
        else:
            enf = c not in ('flow', 'state')      # enforce.flow_brake and enforce.states cannot be on in this build (they wait for the enforced states), so their codes stay would-denies
            if not (not g['allow'] and bool(g['enforce']) == enf and g['code'] in codes and ((g['code'] in new) if enf else ((g['code'] + '_would') in new and g['code'] not in new))): bad.append((c, mode, g.get('code'), g.get('enforce'), new))
    check(f'L1. each of the 16 gate sub-switches run off, in shadow and on in the executor\'s own gate ({n} runs, one fault per check that only that check catches): off = the check is '
          'not evaluated (n/a "switched_off", none of its codes is a finding and nothing is recorded: the order goes), shadow = its would-deny is recorded (<code>_would) and nothing '
          'is enforced, on = the denial is enforced and recorded under its code; a check this build cannot raise (duplicate intent, the envelope) is n/a whatever its switch says; '
          'the codes of the flow brake and of the trading states stay would-denies because enforce.flow_brake and enforce.states cannot be on yet',
          not bad and seen == {(c, m) for c in CH for m in ('off', 'shadow', 'on')}, bad[:6])
    # L2 end to end through _place: a real order on the paper venue, three checks with a fault the executor itself can meet
    res = {}; bad = []
    for c in ('side_size', 'cash', 'exposure'):
        for mode in ('on', 'off', 'shadow'):
            E = mk(dict(ALL_ON, **{'gate.' + c: mode}), usd=1000., core=.3); b = E.bot
            for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
            b.st['core']['target'] = .6                                        # a further buy is explained by the plan
            q = .001
            if c == 'side_size':
                cx = b._gate_ctx(dict(sleeve='core', side='buy', qty=q, price=E.P[0] - 5)); q = round(float(cx['explained']['core']['buy']) - PT.p_risk('core', cx, hi=False) + .002, 8)
            elif c == 'cash': b.free_usd = lambda exclude=None: 5.
            else: E.plan['risk']['max_buy_usd'] = 1.; b.set_plan(E.plan)
            n0 = len(b.venue.ords); k0 = len(blocks(b)); r = b._place('core', 'buy', q, E.P[0] - 5, tif='GTC')
            new = [x['code'] for x in blocks(b)[k0:] if x['code'].startswith('G_')]; sent = len(b.venue.ords) - n0
            res[(c, mode)] = (r is not None, sent, new)
            want = dict(side_size={'G_SIZE', 'G_SIDE'}, cash={'G_CASH'}, exposure={'G_EXPOSURE_CAP'})[c]
            ok = ((r is None and sent == 0 and set(new) & want) if mode == 'on' else
                  (r is not None and sent == 1 and not any(x in want or x[:-6] in want for x in new)) if mode == 'off' else
                  (r is not None and sent == 1 and {x + '_would' for x in want} & set(new) and not set(new) & want))
            if not ok: bad.append((c, mode, res[(c, mode)]))
    check('L2. end to end through _place on the paper venue (an oversized core buy, a buy with no free dollars, a buy above the Risk Authority\'s room), every other check on: the '
          'check on = the order is not sent and the denial is recorded; the check off = the order is sent and nothing of that check is recorded; the check in shadow = the '
          'order is sent and its would-deny is recorded', not bad and len(res) == 9, bad or res)
    # L3 mixed modes: the first reason belongs to a check that only watches, another check enforces
    # (B3's mechanisms off: each of them keeps its own would-deny of the same order beside these two, tests/test_v011_s2b_fix.py W4)
    E = mk(dict(ALL_ON, **B3_OFF, **{'gate.side_size': 'shadow'}), usd=1000., core=.3); b = E.bot
    for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    held = b.st['core']['btc']; b.free_usd = lambda exclude=None: 5.
    k0 = len(blocks(b)); n0 = len(b.venue.ords); G0 = copy.deepcopy(b.gate_view())
    r = b._place('core', 'buy', round(held * 10 + .01, 8), E.P[0] - 5, tif='GTC'); new = blocks(b)[k0:]; G1 = b.gate_view()
    nc = [x['code'] for x in new if x['code'].startswith('G_')]; w = next((x for x in new if x['code'] in ('G_SIDE_would', 'G_SIZE_would')), {})
    dd = {k: v - (G0['deny'].get(k) or 0) for k, v in G1['deny'].items() if v != (G0['deny'].get(k) or 0)}; dw = {k: v - (G0['would'].get(k) or 0) for k, v in G1['would'].items() if v != (G0['would'].get(k) or 0)}
    check('L3. mixed modes (side_size in shadow, cash on; a 10x buy with no free dollars): the order is not sent; the denial is recorded and counted under G_CASH, the check that '
          'enforced it; the side and size check, which only watched, keeps its own would-deny (G_SIDE_would or G_SIZE_would, sent false, denied_by G_CASH) and its would count; '
          'nothing is booked as an enforced G_SIDE or G_SIZE (the per-check shadow counts are the evidence for moving each check on)',
          r is None and len(b.venue.ords) == n0 and 'G_CASH' in nc and not ({'G_SIDE', 'G_SIZE'} & set(nc)) and w.get('sent') is False and w.get('denied_by') == 'G_CASH'
          and dd == {'G_CASH': 1} and set(dw) <= {'G_SIDE', 'G_SIZE'} and sum(dw.values()) == 1, (nc, w, dd, dw))
    # L4 the step's own part of check 6 (cancel-on-cut, the stop-sell invariant) follows gate.inflight too
    out = {}
    for mode in ('on', 'off'):
        E = mk(dict(ALL_ON, **{'gate.inflight': mode}), usd=1000., core=.6); b = E.bot
        E.comp(E.plan); E.step(1)
        rb = [r_ for r_ in b.st['orders'].values() if r_.get('sleeve') == 'core' and r_['side'] == 'buy' and not r_.get('final')]
        if rb: rb[0].pop('chase', None); [b.st['chases'].pop(k_, None) for k_ in list(b.st['chases'])]
        b.st['core']['target'] = .05; b.st['core']['pending'] = False
        E.comp(E.plan); b._gate_step()
        out[mode] = ([x['code'] for x in blocks(b) if x['code'].startswith('G_CUT')], [bool(r_.get('cancel_req')) for r_ in rb], (b.gate_view().get('na') or {}).get('inflight'))
    check('L4. gate.inflight off: the step\'s cancel-on-cut is not evaluated (no G_CUT record, nothing cancelled, the check counted n/a); on: the resting buy above the cut target is cancelled',
          out['on'][0] == ['G_CUT'] and out['on'][1] == [True] and out['off'][0] == [] and out['off'][1] == [False] and (out['off'][2] or 0) >= 1 and not out['on'][2], out)


sect('subswitches', subswitches)


# ================================================================ M. the exits-never-blocked watchdog with a clock that moves (findings 1, 11)
def moving(E):
    """the running bot's clock: every read is a little later than the one before (a test's frozen clock hides every comparison of two reads)"""
    tick = itertools.count(); E.bot.clock = lambda: E.T[0] + next(tick) * 1e-4


def crit(b):
    pages = []
    b.notify = type('N', (), {'__call__': lambda s, t: pages.append(('push', t)), 'critical': lambda s, k, t: pages.append((k, t))})()
    return pages


def watchdog_bot():
    # M1 a partial exit whose maker order rests at the exchange: the owner is not paged
    E = mk(dict(gate='shadow'), usd=1000., core=.5); b = E.bot; pages = crit(b); moving(E)
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-02-01'
    for _ in range(8): E.comp(E.plan); E.LOW[0] = E.P[0] * .999; E.HIGH[0] = E.P[0] * .9995; E.step(1)
    W = (b.st.get('mon') or {}).get('exit') or {}; sells = [o for o in b.st['orders'].values() if o.get('sleeve') == 'core' and o['side'] == 'sell' and not o.get('final')]
    check('M1. with the running bot\'s clock (it moves between an order\'s "placed" and the monitor\'s read) a partial core exit whose maker order rests at the exchange is seen as '
          'attempted (first attempt recorded, 1 attempt) and the owner is not paged; the first build compared the two clock reads for equality and paged every such exit',
          len(sells) == 1 and W.get('t_first') is not None and W.get('attempts') == 1 and not W.get('paged') and not [x for x in blocks(b) if x['code'] == 'mon_exit_blocked']
          and not [p for p in pages if p[0] == 'money'], (W, len(sells), pages[:2]))
    # M2 the exit is never attempted: no page within 2 steps, one page after them, the phone paged once (a real-money account)
    E = mk(dict(gate='shadow'), usd=1000., core=.6); b = E.bot; pages = crit(b); moving(E)
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    b._core = lambda q: None; b._chases = lambda q: None
    E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-01-09'; n_at = []
    for _ in range(7):
        E.comp(E.plan); E.step(1); n_at.append(len([x for x in blocks(b) if x['code'] == 'mon_exit_blocked']))
    check('M2. with the moving clock an exit that is never attempted is paged: nothing within the 2 steps after the want was seen, one record and one phone page after them '
          '(counted in steps that ran), and no second page for the same exit', n_at[:3] == [0, 0, 0] and n_at[3:] == [1, 1, 1, 1] and len([p for p in pages if p[0] == 'money']) == 1, (n_at, pages))
    # M3 a full exit resting at the exchange is not a "physical reason"; BTC locked by the owner's own sell, or left as the owner's lot, is
    E = mk(dict(gate='shadow'), usd=1000., core=.5); b = E.bot; pages = crit(b); moving(E)
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    E.plan['twin']['core_target'] = 0.; E.plan['twin']['decision_day'] = '2027-02-02'
    for _ in range(5): E.comp(E.plan); E.LOW[0] = E.P[0] * .999; E.HIGH[0] = E.P[0] * .9995; E.step(1)
    cb = float(b.st['core']['btc']); L_ = b.venue.limits(); mid = E.P[0]; W = (b.st.get('mon') or {}).get('exit') or {}
    fb = float(b.last_bal['BTC']['total']) - float(b.last_bal['BTC']['hold']); p_own = b._exit_physical(cb, cb, L_, mid)
    for r_ in b.st['orders'].values():
        if r_.get('sleeve') == 'core' and r_['side'] == 'sell' and not r_.get('final'): r_['external'] = True          # the same lock, by the owner's own website sell
    p_ext = b._exit_physical(cb, cb, L_, mid)
    b.last_bal['BTC'] = dict(total=cb, hold=0.); [r_.update(final=True) for r_ in b.st['orders'].values()]; b.st.setdefault('manual', {})['lot'] = cb
    p_own_btc = b._exit_physical(cb, cb, L_, mid); b.st['manual']['lot'] = 0.; p_free = b._exit_physical(cb, cb, L_, mid)
    check('M3. a full core exit whose own order locks all the free BTC is no physical reason (the exit is going: the watchdog keeps its clocks, first attempt recorded, no page); '
          'the same lock by the owner\'s own sell is "no free BTC", free BTC that is the owner\'s manual lot by the books is "the owner\'s BTC", and free BTC of the bot is no reason',
          fb < L_.base_min and p_own is None and W.get('t_first') is not None and not W.get('paged') and p_ext == 'no_free_btc' and p_own_btc == 'owner_btc' and p_free is None
          and not [p for p in pages if p[0] == 'money'], (fb, p_own, p_ext, p_own_btc, p_free, W))
    # M7 the maker-first phase against the chase's own waiting time
    E = mk(dict(gate='shadow'), usd=1000., core=.5); b = E.bot; pages = crit(b); moving(E)
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-02-03'
    for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .999; E.HIGH[0] = E.P[0] * .9995; E.step(1)
    ch = b._chase_of('core'); n_before = len([x for x in blocks(b) if x['code'] == 'mon_exit_blocked'])
    b._chases = lambda q: None                                                  # the chase never crosses (the fault)
    ch['start'] = E.T[0] - float(b._wait_h()) * 3600. - 5 * 60. - 30.
    E.comp(E.plan); E.LOW[0] = E.P[0] * .999; E.HIGH[0] = E.P[0] * .9995; E.step(1); mk1 = [x for x in blocks(b) if x['code'] == 'mon_exit_blocked']
    b.st['limit_only'] = True; b.st['mon']['exit']['paged'] = []; E.T[0] += 400; E.comp(E.plan); E.LOW[0] = E.P[0] * .999; E.HIGH[0] = E.P[0] * .9995; E.step(1)
    mk2 = [x for x in blocks(b) if x['code'] == 'mon_exit_blocked']
    check('M7. the maker-first phase of a non-urgent core exit is bounded by the chase\'s own waiting time (chase_max_hours): a chase still resting as a limit N_exit + 2 steps '
          'after it is paged once; in limit-only mode (the owner\'s choice: the chase never crosses) there is no such bound', ch is not None and n_before == 0 and len(mk1) == 1
          and 'ממתין כלימיט' in mk1[0]['text'] and len(mk2) == 1, (n_before, [x['text'] for x in mk1], len(mk2)))
    # M8 the cadence alert counts the attempts that cross, not a maker order's re-prices
    def attempts(tif, rest):
        E = mk(dict(gate='shadow'), usd=1000., core=.5); b = E.bot; moving(E)
        for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
        b._core = lambda q: None; b._chases = lambda q: None
        E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-02-04'
        for i in range(18):                                                      # the first two are stamped before the exit's own sizing: they are not attempts of it (third fix round)
            b.st['orders'][f'blcoX{i}'] = dict(cid=f'blcoX{i}', sleeve='core', side='sell', qty=.001, filled=0., final=True, status='cancelled', placed=E.T[0], tif=tif, rest=rest, price=E.P[0])
            E.comp(E.plan); E.step(1)
        return [x for x in blocks(b) if x['code'] == 'mon_exit_attempts'], (b.st['mon'].get('exit') or {})
    a_mk, w_mk = attempts('GTD', True); a_io, w_io = attempts('IOC', False)
    check('M8. exit attempts above the cadence (1 + T_exit / N_exit = 13 per exit intent) are an alert only for attempts that cross: 16 re-prices of a maker order are none '
          '(16 attempts seen, none marketable), 16 immediate tries are one alert', not a_mk and w_mk.get('attempts') == 16 and not w_mk.get('mkt_n') and len(a_io) == 1 and w_io.get('mkt_n') >= 14, (len(a_mk), w_mk, len(a_io), w_io))
    # M9 a paper account's finding is a record, never a page of the phone
    E = mk(dict(gate='shadow'), usd=1000., core=.6); b = E.bot; pages = crit(b); moving(E)
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    b._core = lambda q: None; b._chases = lambda q: None; b.st['mode'] = 'shadow'
    E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-01-10'
    for _ in range(6): E.comp(E.plan); E.step(1)
    pb = [x for x in blocks(b) if x['code'] == 'mon_exit_blocked']
    check('M9. the phone is paged for a real-money account only: the same unattempted exit on a paper account is recorded (paged false) and sends nothing',
          len(pb) == 1 and pb[0].get('paged') is False and not [p for p in pages if p[0] == 'money'], (pb, pages))


def watchdog_pure():
    # M4 "2 steps" are steps that ran: slow steps (25 s with poll_sec 10) are not read as more
    def run(tl, **kw):
        W = {}; out = []
        for x in tl: out += [(x[0], k_) for k_, _ in MO.exit_check(W, x[0], 10., *x[1:8], n_exit_min=5., t_exit_min=60., **kw)]
        return out, W
    slow_ok = [(0., True, False, False, False, False, None, None), (25., True, False, False, False, False, None, None), (50., True, True, True, False, False, None, None), (75., True, True, False, False, False, None, None)]
    slow_bad = [(0., True, False, False, False, False, None, None), (25., True, False, False, False, False, None, None), (50., True, False, False, False, False, None, None), (75., True, False, False, False, False, None, None)]
    p1, _ = run(slow_ok); p2, _ = run(slow_bad)
    check('M4. "within 2 steps" counts steps that ran: with steps 25 s apart (poll_sec 10) a first attempt on the second step after the want is no page (the first build '
          'paged at the first step: 25 s is more than 2 x 10 s); no attempt by the third step is a page, at that step; the reference property agrees',
          p1 == [] and p2 == [(75., 'page')] and MO.exit_property(slow_ok, 10., 5., 60.) and not MO.exit_property(slow_bad, 10., 5., 60.), (p1, p2))
    rest0 = [(10. * k, True, True, False, False, False, None, None) for k in range(1, 12)]          # an exit already resting when the watch begins (the monitor switched on, a first look after an upgrade)
    p4b, W4b = run(rest0)
    check('M4b. an exit order that already rests when the watch begins is an attempt that was sent: first attempt recorded, 1 attempt, no "no first attempt" page; the property agrees',
          p4b == [] and W4b.get('t_first') == 10. and W4b.get('attempts') == 1 and MO.exit_property(rest0, 10., 5., 60.), (p4b, W4b))
    # M5 the clocks stand still under a hold or a physical reason
    tl = [(0., True, True, True, True, False, None, None)] + [(60. * k, True, True, False, True, False, None, 'pause_price') for k in range(1, 121)] + [(7260., True, True, False, True, False, None, None), (7320., True, True, False, True, False, None, None)]
    p5, W5 = run(tl); late = tl + [(7320. + 60. * k, True, True, False, True, False, None, None) for k in range(1, 70)]; p6, _ = run(late)
    check('M5. the time under a stage-0 hold is not the exit\'s: a marketable attempt, then a 2-hour price pause: no "not complete" page when the pause ends (the first build '
          'paged at once: 2 hours is more than T_exit + N_exit); the page comes T_exit + N_exit minutes of free time after the attempt; the property agrees on both',
          not [x for x in p5 if x[1] == 'page'] and len([x for x in p5 if x[1] == 'held']) == 120 and [x[1] for x in p6 if x[1] == 'page'] == ['page'] and MO.exit_property(tl, 10., 5., 60.)
          and not MO.exit_property(late, 10., 5., 60.), (p5[-3:], [x for x in p6 if x[1] == 'page']))
    # M6 the watchdog and the 0.3-3 property agree on 10,000 random timelines with uneven steps and the maker bound
    rng = random.Random(7); dis = []; pages = 0; fails = 0; kinds = set()
    for i in range(10000):
        T = []; t = 0.; done = False; live = False; mkt = False; mage = None
        for k in range(rng.randint(3, 80)):
            t += rng.choice([10., 10., 10., 12., 25., 40., 300.])
            wanted = not done
            new = rng.random() < (.5 if not live else .05)
            if rng.random() < .03: new = False; live = False
            if new: live = True
            if rng.random() < .05: mkt = True
            if live and rng.random() < .04: done = True
            mage = ((mage or 0.) + rng.choice([10., 600., 3000.])) if (live and not mkt) else None
            T.append((t, wanted, live and not done, new, mkt, done, rng.choice([None] * 30 + ['below_min']), rng.choice([None] * 25 + ['pause_price']), mage))
            if done: break
        ok = MO.exit_property(T, 10., 5., 60., maker_s=4 * 3600.)
        W = {}; pg = False
        for x in T:
            for k_, why in MO.exit_check(W, x[0], 10., x[1], x[2], x[3], x[4], x[5], x[6], x[7], 5., 60., maker_age_s=x[8], maker_s=4 * 3600.):
                if k_ == 'page': pg = True
            kinds |= set(W.get('paged') or [])
        pages += pg; fails += (not ok)
        if pg == ok: dis.append((i, ok, pg))
    check(f'M6. the watchdog and the 0.3-3 property agree on 10,000 random timelines with uneven steps (10 s to 5 minutes), physical reasons, stage-0 holds and the maker bound: '
          f'a page exactly where the property fails ({fails} failing timelines, {pages} pages, every kind of page met)', not dis and fails > 300 and kinds == {'first', 'live', 'complete', 'maker'}, (dis[:5], sorted(kinds)))
    # M10 the terminal monitor: orders that rest by design are bounded by their own expiry
    now = 1.8e9; O = dict(
        hv=dict(sleeve='harvest', side='buy', final=False, placed=now - 30 * 3600, rest=True, tif='GTC', chase=None),
        bid_ok=dict(sleeve='bid', side='buy', final=False, placed=now - 30 * 3600, rest=True, tif='GTD', chase=None, expire_at=now + 3600),
        bid_late=dict(sleeve='bid', side='buy', final=False, placed=now - 60 * 3600, rest=True, tif='GTD', chase=None, expire_at=now - 7 * 3600),
        child=dict(sleeve='core', side='buy', final=False, placed=now - 7 * 3600, rest=True, tif='GTD', chase='ch1', expire_at=now - 5 * 3600),
        cross=dict(sleeve='lab', side='buy', final=False, placed=now - 7 * 3600, rest=False, tif='GTC', chase=None),
        young=dict(sleeve='core', side='buy', final=False, placed=now - 3600, rest=True, tif='GTD', chase='ch2'),
        done=dict(sleeve='core', side='buy', final=True, placed=now - 9 * 3600, rest=True, tif='GTD', chase='ch3'))
    tl_ = sorted(c for c, _ in MO.terminal_late(O, now, 6.))
    check('M10. the terminal monitor (every risk-adding order final within 6 hours): a chase\'s child and an order that crosses are late 6 hours after they were sent; an order that '
          'rests by design (no chase, not crossing: the harvest ladder\'s GTC buy, the range buy\'s GTD) is late only 6 hours after its own expiry, and a GTC one is not this '
          'monitor\'s (the first build flagged every ladder buy older than 6 hours); the page counts the ones resting by design',
          tl_ == ['bid_late', 'child', 'cross'] and MO.resting(O) == 3 and MO.rests_by_design(O['hv']) and not MO.rests_by_design(O['child']), tl_)


sect('watchdog_bot', watchdog_bot)
sect('watchdog_pure', watchdog_pure)


# ================================================================ N. the equivalence evidence (finding 12)
def equivalence():
    bad = []; recs = {}
    for nm, en in (('off', OFF), ('shadow', None), ('on', ALL_ON)):
        out, tests = FS.testpaths(en); recs[nm] = tests
        if out != FIX2['testpaths']: bad.append((nm, [k for k in out if out[k] != FIX2['testpaths'].get(k)]))
    n_req = sum(len(v['reqs']) for v in FIX2['testpaths'].values())
    check(f'N1. the Trade-permission test, the order-type probe and the execution check, with dollars and with only BTC (the sell fallback): every parameter of each of the {n_req} '
          'requests the mock exchange received (side, type, amount, price, time in force, stop price, post-only, account, comment) equals the stage-1 recording, with the gate off, '
          'in shadow (the defaults) and on with every check on; with the gate off no test record is kept, otherwise each test order leaves an allowed one',
          not bad and n_req >= 6 and not recs['off'] and all(len(recs[k] or []) >= 1 and all(x.get('allow') and x.get('kind') == 'test' for x in recs[k]) for k in ('shadow', 'on')), (bad, recs))
    bad = []; n = 0; same = []; unseen = []
    for hm in FS.HALT_MODES:
        for nm in FS.HOLDS:
            fx = FIX2['holds'][f'{nm}|{hm}']
            if fx['canon'] == FIX2['base'][hm]: same.append((nm, hm))
            if not fx['seen']: unseen.append((nm, hm, 'fixture'))
            for en_n, en in (('off', OFF), ('s2a_shadow', S2A_SHADOW), ('defaults', None), ('on', ALL_ON)):
                c, seen = FS.hold(nm, hm, en); n += 1
                if c != fx['canon']: bad.append((nm, hm, en_n))
                if not seen: unseen.append((nm, hm, en_n))
    check(f'N2. M2 test 15 for the four stage-0 holds the first fixture never exercised ({n} runs): a stale Bitstamp feed, a data-quality block and the exchange not answering (each '
          'while the core must sell: the exit stays held until the hold ends) and another copy of the bot on the account; each hold really is in force (its pause code or the twin '
          'halt is there) and changes the run against the base scenario; the orders, books and halts equal the stage-1 recording with the gate off, in shadow (the S2B providers off, '
          'and everything at its default) and on with every check on, under halt_mode warn, entry and stop', not bad and not same and not unseen and n == 48, (bad[:6], same, unseen[:6]))
    bad = []; n = 0; k = 0
    for hm in FS.HALT_MODES:
        for en_n, en in (('off', OFF), ('s2a_shadow', S2A_SHADOW), ('defaults', None), ('on', ALL_ON)):
            r = FS.rday(hm, en); n += 1; k = len(r['sent'])
            if FS.canon(r) != FIX2['rday'][hm]: bad.append((hm, en_n, len(r['sent']), r['books']))
            if en is OFF and (r['bot'].st.get('gate') or r['bot'].st.get('tstate') or r['bot'].st.get('mon')): bad.append((hm, 'off left records'))
    check(f'N3. off-, shadow- and on-equivalence on a ReplayVenue day (0.3-1; {n} runs): the executor on the replay venue (a book row every 15 s, resting orders filled through '
          f'their queue), six hours, the core following eight target changes with its real chase and the harvest ladder beside it ({k} orders): the orders, books and halts equal the '
          'stage-1 recording under halt_mode warn, entry and stop; with everything off no record is left at all', not bad and n == 12 and k >= 15, bad[:6])


sect('equivalence', equivalence)


# ================================================================ O. the gate's details (findings 4, 9, 10, 13, 8)
def gate_details():
    # O1 cancel-on-cut credits the chase's decision-time target: the price rising under a resting core buy cuts nothing
    out = {}
    for mode in ('shadow', 'on'):
        E = Env(usd=1000., px=70000., core_target=.5, cfg=dict(enforce=dict(ALL_ON) if mode == 'on' else dict(gate='shadow'), reprice_minutes=30, chase_minutes=30)); b = E.bot

        def comp(p): p['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=E.T[0]); p['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=None)
        comp(E.plan); E.LOW[0] = E.P[0] * 1.001; E.HIGH[0] = E.P[0] * 1.002; E.step(1)
        E.P[0] = E.P[0] * 1.05
        for _ in range(8): comp(E.plan); E.LOW[0] = E.P[0] * 1.001; E.HIGH[0] = E.P[0] * 1.002; E.step(1)
        O_ = [o for o in b.st['orders'].values() if o['sleeve'] == 'core' and o['side'] == 'buy' and o.get('status') != 'rejected']
        cx = b._gate_ctx(dict(sleeve='core', side='sell', qty=0.))
        out[mode] = (len(O_), sum(1 for o in O_ if o.get('cancel_req')), [x['code'] for x in blocks(b) if x['code'].startswith('G_CUT')], PT.cut_list('core', cx),
                     round(float(cx['explained']['core']['cut']) - float(cx['explained']['core']['buy']), 8))
    c1 = ctx0(books=dict(core=.002), orders=[dict(cid='a', sleeve='core', side='buy', qty=.002, filled=0., final=False, status='open', placed=1.)], explained=dict(core=dict(buy=.0034, sell=.0034, decision='d1')))
    c2 = dict(c1, explained=dict(core=dict(buy=.0034, sell=.0034, decision='d1', cut=.004)))
    check('O1. cancel-on-cut credits a resting core buy the decision-time target of its chase, as the size check does: the price rising 5% under the resting buy of a 1,000 USD '
          'account (the target in BTC falls by more than a lot) cuts nothing: in shadow no G_CUT_would against the core\'s own legitimate order, with the gate on one buy and no '
          'cancel (the first build cancelled it and the chase placed it again, a loop); a real cut, with no chase of the current decision behind the order, still lists it',
          out['shadow'][:4] == (1, 0, [], []) and out['on'][:4] == (1, 0, [], []) and out['on'][4] > PT.LOT and PT.cut_list('core', c1) == ['a'] and PT.cut_list('core', c2) == [], out)
    rows = RP.days(start='2017-11-15', end='2017-12-15')
    r = RP.run(1000., rows, enforce=dict(gate='shadow', **B3_OFF), steps=24, fill_from=99, dt=60., drift=.003, cfg_extra=dict(chase_max_hours=.5, reprice_minutes=5.))
    check(f"O1b. on the replay's chase at 1,000 USD ({r['days']} decision-days of V7ns's targets, 2017-11-15 to 2017-12-15, the mid running up 0.3% a minute under the resting "
          f"maker order, which the chase re-prices every 5 minutes): 0 cancel-on-cut would-records against the core's own orders ({r['clean']} core orders, {r['children']} chase "
          f"children; the replay counts these records now: the first build wrote 9 here and counted none), and 0 false would-denies",
          r['cuts'] == 0 and not r['false'] and r['clean'] >= 40 and r['children'] >= 30, (r['cuts'], r['false'][:3], r['clean'], r['children']))
    # O2 a buy S0-10 declared lost and still holds is in flight for the projections
    E = mk(dict(gate='shadow', **B3_OFF), usd=1000., core=.3); b = E.bot
    for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    b.st['core']['target'] = .6
    cx = b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=E.P[0])); gap = round(float(cx['explained']['core']['buy']) - PT.p_risk('core', cx, hi=False), 8)
    b.st['orders']['blcoLOST1'] = dict(cid='blcoLOST1', sleeve='core', side='buy', qty=gap, filled=0., final=True, status='lost', lost=True, lost_t=E.T[0] - 300, placed=E.T[0] - 500, price=E.P[0])
    o_dup = dict(sleeve='core', side='buy', qty=gap, price=E.P[0], otype='Limit', tif='GTC', pair='BTC-USD')
    cx1 = b._gate_ctx(o_dup); v1 = PT.check(o_dup, cx1); held = b._lost_held('core')
    E.T[0] += float(b.safe('lost_hold_h', 2.)) * 3600; b.plan_at = E.T[0]; b._bal_t = E.T[0]; E.comp(E.plan); b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0])
    cx2 = b._gate_ctx(o_dup); v2 = PT.check(o_dup, cx2)
    check('O2. a core buy S0-10 declared lost (not found on the exchange) and still holds counts in P_risk for the whole of its hold (lost_hold_h), as the sleeve\'s own sizing '
          'leaves it out: the same buy sent again is a would-deny (the first build counted it for 30 s only, then let the duplicate through); when the hold ends it is final',
          abs(held - gap) < 1e-9 and not v1['allow'] and v1['code'] in ('G_SIDE', 'G_SIZE') and next(x for x in cx1['orders'] if x['cid'] == 'blcoLOST1')['final'] is False
          and next(x for x in cx2['orders'] if x['cid'] == 'blcoLOST1')['final'] is True and v2['allow'], (held, gap, v1['code'], v2.get('code'), v2.get('why')))
    # O3 an exit cut below the exchange minimum is not sent (gate on); in shadow the order goes whole (stage 1)
    out = {}
    for mode in ('shadow', 'on'):
        E = mk(dict(ALL_ON) if mode == 'on' else dict(gate='shadow'), usd=1000., core=.5); b = E.bot
        for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
        held = float(b.st['core']['btc']); b.st['core']['target'] = .25
        b.st.setdefault('manual', {})['lot'] = round(float(b.last_bal['BTC']['total']) - .0001, 8)          # by the books all but 0.0001 of the free BTC is the owner's
        n0 = set(b.venue.ords); k0 = len(blocks(b)); r = b._place('core', 'sell', round(held / 2, 8), E.P[0] + 5, tif='GTC')
        out[mode] = (r is not None, [round(o['qty'], 8) for c_, o in b.venue.ords.items() if c_ not in n0], [x['code'] for x in blocks(b)[k0:]], [e['text'] for e in b.st['events'][-2:]])
    check('O3. with the gate on, an exit cut to a bound below the exchange minimum (0.0001 BTC of the bot\'s own free BTC, 7 USD) is not sent in that step and is recorded with '
          'stage 0\'s own minimum code (the first build sent it: the exchange refuses it, and refused sells count toward the day\'s sell-refusal cap); in shadow the exit goes out whole',
          out['on'][0] is False and out['on'][1] == [] and 'exch_min' in out['on'][2] and out['shadow'][0] is True and len(out['shadow'][1]) == 1, out)
    # O4 the n/a rule from the build; the parts verdict of check 2 alone waits for plan_parts_gate
    E = mk(dict(gate='shadow'), usd=1000., core=.5); b = E.bot; E.comp(E.plan); E.step(1)
    cx = b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=E.P[0])); na = dict(cx['na'])
    E2 = mk(dict(gate='shadow'), usd=1000., core=.5, safety=dict(plan_parts_gate=False)); b2 = E2.bot; E2.comp(E2.plan); E2.step(1)
    na2 = dict(b2._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=E2.P[0]))['na'])
    wb = PT.check(order(qty=.002), ctx0(explained=dict(core=dict(buy=.004, sell=.004, decision='d1', budget=50.))))          # a budget in the input: still n/a, by the build
    pp = dict(ctx0()['na'], plan_parts='stage0_off:plan_parts_gate')
    v_part = PT.check(order(qty=.001), ctx0(na=pp, parts_bad={'dq': 'failed'})); v_age = PT.check(order(qty=.001), ctx0(na=pp, plan_age_s=2000.)); v_id = PT.check(order(qty=.001, decision='d0'), ctx0(na=pp))
    b._gate_step(); recs = {x.get('check'): x.get('why') for x in blocks(b) if x['code'] == 'gate_na'}
    check('O4. the n/a rule is decided from the build, never from an input: check 7 (sleeve budgets) and the shared per-key points counter of check 13 are n/a because this build '
          'has not built them (recorded as gate_na, also with a budget in the input); with stage 0\'s plan_parts_gate off only the parts verdict of check 2 is n/a: a failed part '
          'no longer denies, a stale plan and a stale decision id still do',
          na.get('budget') == 'not_built:sleeve_budgets' and na.get('points_shared') == 'not_built:shared_points_counter' and 'plan' not in na and 'plan_parts' not in na
          and na2.get('plan_parts') == 'stage0_off:plan_parts_gate' and 'plan' not in na2 and wb['allow'] and 'budget' in wb['na'] and v_part['allow'] and v_age['code'] == 'G_PLAN_STALE'
          and v_id['code'] == 'G_PLAN_STALE' and recs.get('budget') == 'not_built:sleeve_budgets' and recs.get('points_shared') == 'not_built:shared_points_counter', (na, na2, recs))
    # O5 the private calls: outside the exchange client every one is a named read, but the margin account's own (pinned: outside the spot gate)
    S = {f: src(f) for f in os.listdir(APP) if f.endswith('.py')}
    MARGIN = {('margin.py', 'MarginBot.test_position'), ('margin.py', 'MarginBot.discover'), ('margin.py', 'MarginBot._live'), ('margin.py', 'MarginBot._close_live')}

    def prv_sites(sources):
        out = []
        for fn, s in sources.items():
            def walk(node, stack):
                for ch in ast.iter_child_nodes(node):
                    if isinstance(ch, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): walk(ch, stack + [ch.name]); continue
                    if isinstance(ch, ast.Call) and isinstance(ch.func, ast.Attribute) and ch.func.attr == 'prv':
                        a0 = ch.args[0] if ch.args else None
                        out.append((fn, '.'.join(stack[-2:]), a0.value if isinstance(a0, ast.Constant) else None, ch.lineno))
                    walk(ch, stack)
            walk(ast.parse(s), [])
        return out
    sites = prv_sites(S)
    sends = [x for x in sites if x[0] == 'cexapi.py' and str(x[2]).startswith('do_')]
    outside = [x for x in sites if x[0] != 'cexapi.py']
    unread = [x for x in outside if not (isinstance(x[2], str) and x[2].startswith('get_'))]
    bad = [x for x in unread if (x[0], x[1]) not in MARGIN]
    mut = S['livebot.py'] + "\n    def zz_side_door(self):\n        return self.venue.api.prv(self.cfg['actions']['open'], {})\n"
    bad2 = [x for x in prv_sites({'livebot.py': mut}) if not (isinstance(x[2], str) and x[2].startswith('get_'))]
    check('O5. the one sender is the sender of the spot orders, and that is all the send-site scan proves; so the other door is pinned too: in the exchange client the order '
          'action do_my_new_order is called only inside CexSpot.new_order (cancels are the two other do_ calls); outside it every private call names a read (get_...), except '
          f'the margin account\'s own position calls ({len(unread)} sites in margin.py, by function: the legacy margin API with its own switches, outside the spot gate); a new '
          'private call with a computed action anywhere else is a finding',
          {(x[1], x[2]) for x in sends} == {('CexSpot.new_order', 'do_my_new_order'), ('CexSpot.cancel', 'do_cancel_my_order'), ('CexSpot.cancel_all', 'do_cancel_all_orders')}
          and not bad and len(unread) >= 4 and {x[0] for x in unread} == {'margin.py'} and len(bad2) == 1 and 'zz_side_door' in bad2[0][1], (sends, bad, unread, bad2))


sect('gate_details', gate_details)


# ================================================================ P. the restart budget in the bot, the state record's time rules (findings 2, 6)
def run_loop(E, n=1, dt=10.):
    """what LiveBot.run does around each step: the step, then _step_good (the completed step the restart budget hears of)"""
    for _ in range(n): E.step(1, dt=dt); E.bot._step_good()


def restart_budget():
    # P1 one restart of the account's thread by the engine's supervisor, the executor healthy: no escalation
    E = mk(dict(gate='shadow')); b = E.bot; run_loop(E)
    a0 = b.restart_note('executor', 'thread_restart'); a1 = b.restart_note('thread', 'thread_restart'); acts = []
    for i in range(60):
        run_loop(E)
        if i % 3 == 2: acts += b.states_watch()
    b._states_step(); sv = b.states_view()
    check('P1. a restart of the account\'s thread counts against the executor\'s own loop (any other name too: nothing reports steps for it), so the completed steps that follow '
          'are heard: 10 minutes of healthy steps and hang checks later nothing escalated and the record is ACTIVE (the first build counted it under a loop of its own with no '
          'completed step, and the hang check escalated about 4 minutes later, for good)',
          a0 == 'restart' and a1 == 'restart' and not acts and sv['state'] == 'ACTIVE' and not sv['restart_budget'] and list(b._rb_state['loops']) == ['executor']
          and len(b._rb_state['loops']['executor']['restarts']) == 2, (a0, a1, acts[:3], sv['state'], b._rb_state))
    # P2 four quick starts of the process: a start is no hang
    E = mk(dict(gate='shadow')); b = E.bot; run_loop(E, 2); b.save(); res = []
    b.st['tstate']['rb']['loops']['thread'] = dict(last_ok=E.T[0] - 500, restarts=[E.T[0] - 500], fails=1); b.save()          # and a loop an older build left behind
    for k in range(4):
        E.T[0] += 120.
        b2 = LB.LiveBot(E.home, cfg=copy.deepcopy(b.cfg), notify=lambda *a: None, clock=E.clock, sim_quote=E.quote, log=lambda *a: None)
        res.append(b2.states_watch()); b2._states_step(); b2.save(); b = b2
    check('P2. four starts of the process within 10 minutes (the owner restarting it, an upgrade): the supervisor\'s first hang check after each start counts nothing (the hang '
          'clock starts at the start; the first build read the last completed step of the process before and counted every start as a hang), and a loop an older build left in '
          'the state is dropped', res == [[], [], [], []] and b.states_view()['state'] == 'ACTIVE' and list(b._rb_state['loops']) == ['executor'] and not b._rb_state['loops']['executor']['restarts'], (res, b._rb_state))
    # P3 a persistent hang escalates; a completed step ends the cause; T_clear later the record resumes by itself; the owner's resume ends an escalation at once
    E = mk(dict(gate='shadow')); b = E.bot; run_loop(E); acts = []
    for i in range(20): E.T[0] += 30.; acts += [a for _, a in b.states_watch()]
    b._states_step(); s1 = b.states_view()
    run_loop(E); s2 = b.states_view(); esc2 = b._rb().escalated()                # the step completed (the record looks inside the step, before its end is known)
    run_loop(E); run_loop(E, dt=600.); s3 = b.states_view(); run_loop(E, dt=301.); s4 = b.states_view()
    for i in range(20): E.T[0] += 30.; b.states_watch()
    b._states_step(); s5 = b.states_view(); b.not_trading_reason = lambda: None; r_ = b.resume(); s6r = b._rb().escalated(); b._states_step(); s6 = b.states_view()
    rec = [x['code'] for x in blocks(b)]
    check('P3. D9.2 in the bot: a hang that lasts (no completed step for 10 minutes) uses the 3 restarts and escalates (restart_budget_would; the record is REDUCING, cause '
          'restart_budget); when the loop completes a step again the cause is gone, the record stays REDUCING for T_clear (15 minutes) and then resumes by itself (1 of the 2 '
          'automatic resumes of the day); a second escalation ends at once with the owner\'s resume (the first build never cleared one: REDUCING for good)',
          acts.count('restart') == 3 and 'escalate' in acts and s1['state'] == 'REDUCING' and s1['causes'] == ['restart_budget'] and esc2 is None and s2['state'] == 'REDUCING'
          and s3['state'] == 'REDUCING' and s4['state'] == 'ACTIVE' and s4['resumes_left'] == 1 and s5['state'] == 'REDUCING' and r_.get('ok') and s6r is None and s6['state'] == 'ACTIVE'
          and s6['resumes_left'] == 1 and 'restart_budget_would' in rec, (acts, s1['state'], s2['state'], s3['state'], s4, s5['state'], s6['state']))
    # P4 the whole process stood still (the computer slept): the watcher's own gap is not the loop's hang
    E = mk(dict(gate='shadow')); b = E.bot; run_loop(E); w0 = b.states_watch(); E.T[0] += 3 * 3600.; w1 = b.states_watch(); E.T[0] += 30.; w2 = b.states_watch()
    E.T[0] += 30.; w3 = b.states_watch(); E.T[0] += 40.; w4 = b.states_watch()
    check('P4. the computer slept for 3 hours: the hang check that runs first after the wake counts nothing (the watcher itself had not run: the gap is the process\'s, not the '
          'loop\'s) and the hang clock starts again; a loop that then really completes no step for 90 s is counted', w0 == [] and w1 == [] and w2 == [] and w3 == [] and w4 == [('executor', 'restart')], (w0, w1, w2, w3, w4))
    # D9.2's own pass rule on the bot's wiring: a transient fault does not escalate, a persistent one does (the step raising, through run()'s own sequence)
    def faulty(n_bad):
        E = mk(dict(gate='shadow')); b = E.bot; run_loop(E); st0 = b.step; k = [0]; acts = []

        def st():
            k[0] += 1
            if k[0] <= n_bad: raise RuntimeError('F24: the step raises')
            return st0()
        b.step = st
        for _ in range(8):
            E.T[0] += 10.
            try: b.step(); b._step_good()
            except Exception: acts.append(b.restart_note('executor', 'exception'))
        b._states_step(); return acts, b.states_view()
    a_t, v_t = faulty(2); a_p, v_p = faulty(99)
    check('P5. D9.2\'s pass rule on the bot\'s own wiring (the step raising, through the run loop\'s sequence): a transient fault (2 failed steps) uses 2 restarts and does not '
          'escalate; a persistent one escalates at its 4th failure and the record is REDUCING', a_t == ['restart', 'restart'] and v_t['state'] == 'ACTIVE' and not v_t['restart_budget']
          and a_p[:4] == ['restart', 'restart', 'restart', 'escalate'] and set(a_p[4:]) == {'escalated'} and v_p['state'] == 'REDUCING', (a_t, v_t['state'], a_p, v_p['state']))


def state_record():
    # P6 the pure record: random sequences of causes against the policy's rules
    rng = random.Random(11); bad = []; n_auto = 0; n_wait = 0
    integ = ['feed', 'plan', 'dq', 'api', 'restart_budget']; money = ['kill', 'balance', 'unknown', 'headroom']; other = ['twin', 'manual', 'exit', 'manifest', 'manifest_pending']
    for seed in range(400):
        R = {}; t = 0.; pres = set(); gone_at = {}; resumes = []
        for k in range(rng.randint(5, 60)):
            t += rng.choice([10., 60., 300., 900., 1800., 7200.])
            for c in sorted(pres):
                if rng.random() < .35: pres.discard(c); gone_at[c] = t
            if rng.random() < .3: pres.add(rng.choice(integ))
            if rng.random() < .06: pres.add(rng.choice(money))
            if rng.random() < .05: pres.add(rng.choice(other))
            for c in pres: gone_at.pop(c, None)
            own = rng.random() < .04; prev = R.get('state') or TS.ACTIVE; held0 = set((R.get('held') or {})); capw0 = (R.get('wait') or {}).get('why') == 'resume_cap'
            ev = TS.record_step(R, set(pres), t, 2, 900., owner_resume=own)
            st = R['state']; held = set(R['held'])
            if not pres <= held: bad.append((seed, 'a named cause is not held'))
            if st != TS.assign(list(held))[0]: bad.append((seed, 'state is not the held causes\' state'))
            for e, cz, x in ev:
                if e == 'auto_resume':
                    n_auto += 1; resumes.append(t)
                    if own or st != TS.ACTIVE or any(TS.kind_of(c) != 'integrity' for c in cz): bad.append((seed, 'auto resume of a cause that is not integrity', cz))
                    if any(t - gone_at.get(c, t) < 900. - 1e-6 for c in cz): bad.append((seed, 'auto resume before T_clear', cz))
                    if len([r for r in resumes if t - r < 86400.]) > 2: bad.append((seed, 'more than N_resume automatic resumes in 24 h'))
                    if capw0: bad.append((seed, 'an automatic resume while the record waited for the owner (the cap)'))
                if e == 'needs_owner': n_wait += 1
            for c in held0 - held:              # every release: by the owner, by its own kind's rule, or after T_clear
                kd = TS.kind_of(c)
                if c in pres: bad.append((seed, 'released while named', c))
                if not own and kd in ('money', 'halt'): bad.append((seed, 'a money-rule or halt cause ended without the owner', c))
                if not own and kd == 'integrity' and t - gone_at.get(c, t) < 900. - 1e-6: bad.append((seed, 'an integrity cause released before T_clear', c))
            if TS.RANK[st] < TS.RANK[prev] and not own and not any(e in ('auto_resume', 'release') for e, _, _ in ev): bad.append((seed, 'a looser state with no release'))
            if R.get('wait') and st == TS.ACTIVE: bad.append((seed, 'waiting for the owner while ACTIVE'))
    # the wait for the owner is not ended by anything but the owner: another cause beside it, a day passing, the orderly exit of a restart
    R = {}; t = 0.
    for k in range(3):
        TS.record_step(R, {'feed'}, t); t += 60; TS.record_step(R, set(), t); t += 901; TS.record_step(R, set(), t); t += 60
    w0 = (R.get('wait') or {}).get('why'); s_w = R['state']
    TS.record_step(R, {'exit'}, t); t += 120; TS.record_step(R, set(), t); s_x = R['state']               # the engine's orderly exit and the start after it
    TS.record_step(R, {'plan'}, t); t += 60; TS.record_step(R, set(), t); t += 901; TS.record_step(R, set(), t); s_p = R['state']
    t += 2 * 86400; e_d = TS.record_step(R, set(), t); s_d = R['state']; e_o = TS.record_step(R, set(), t + 1, owner_resume=True); s_o = R['state']
    check(f'P6. the record with the policy\'s time rules (400 random sequences of causes; {n_auto} automatic resumes, {n_wait} waits for the owner): every named cause is held; a '
          'data-integrity cause is released only after it has been gone for T_clear, and at most N_resume = 2 releases a rolling day end a REDUCING by themselves (the next waits '
          'for the owner); a money-rule or halt cause that stage 0 ended is held until the owner\'s resume; another copy and the owner\'s own stop end with stage 0; the state is '
          'always the most restrictive of the held causes and never loosens without a release', not bad and n_auto > 100 and n_wait > 50, bad[:6])
    check('P6b. a resume the cap denied waits for the owner and for nothing else: the orderly exit of a restart beside it, another data episode, two days passing (the rolling '
          'window has room again): the record is still REDUCING; the owner\'s resume makes it ACTIVE', w0 == 'resume_cap' and s_w == 'REDUCING' and s_x == 'REDUCING' and s_p == 'REDUCING'
          and s_d == 'REDUCING' and not any(e == 'auto_resume' for e, _, _ in e_d) and s_o == 'ACTIVE' and R.get('wait') is None, (w0, s_w, s_x, s_p, s_d, e_d, s_o))
    # P7 in the executor: a money-rule cause stage 0 ends by itself (the kill switch's 30-minute block) waits for the owner in the record
    E = mk(dict(gate='shadow')); b = E.bot; E.comp(E.plan); E.step(1)
    b.st['halts'].append(dict(kind='kill', reason='מתג עצירה אוטומטי: מבחן', t=E.T[0], last=E.T[0], entry_only=True)); b._states_step(); s1 = b.states_view()
    b.st['halts'] = [h for h in b.st['halts'] if h.get('kind') != 'kill']; E.T[0] += 60; b._states_step(); s2 = b.states_view()
    E.T[0] += 7200; b._states_step(); s3 = b.states_view(); note = (b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=E.P[0])).get('state') or {}).get('why')
    g = b._gate(dict(sleeve='core', side='buy', qty=.001, price=E.P[0], pair='BTC-USD'))
    b.not_trading_reason = lambda: None; r_ = b.resume(); b._states_step(); s4 = b.states_view(); rec = [x for x in blocks(b) if x['code'] == 'resume_owner_would']
    check('P7. in the executor: the kill switch\'s block is a money-rule cause; when stage 0 ends it by itself the record stays REDUCING (resume_owner_would: it would wait for the '
          'owner; also two hours later), the gate\'s state note on a buy says so and still denies nothing; the owner\'s resume on the page is the consent ticket and the record is ACTIVE again',
          s1['state'] == 'REDUCING' and s1['causes'] == ['kill'] and s2['state'] == 'REDUCING' and (s2['wait'] or {}).get('why') == 'owner_ticket' and s3['state'] == 'REDUCING' and len(rec) == 1
          and 'ממתין' in str(note) and not g.get('enforce') and any(c_ == 'G_REDUCING' for c_, _ in g.get('notes') or []) and r_.get('ok') and s4['state'] == 'ACTIVE' and s4['wait'] is None and s4['waits'] == 1,
          (s1['state'], s2, s3['state'], note, g.get('notes'), s4))
    # P8 states off: the owner's resume leaves no record (stage 1)
    E = mk(dict(OFF)); b = E.bot; E.step(1); b.not_trading_reason = lambda: None; r_ = b.resume()
    check('P8. states off: the owner\'s resume writes no state record (stage 1 exactly)', r_.get('ok') and not b.st.get('tstate'), b.st.get('tstate'))


sect('restart_budget', restart_budget)
sect('state_record', state_record)


# ================================================================ Q. the phone loop beside the setup and beside another reader (finding 7)
def phone_class():
    calls = []; conflict = [False]; T = [1000.]; logs = []
    U = [dict(update_id=5, message=dict(chat=dict(id=777), text='hello')), dict(update_id=6, message=dict(chat=dict(id=111), text='/status'))]

    def fetch(off):
        calls.append(off)
        if conflict[0]: raise PH.Conflict()
        return [u for u in U if u['update_id'] >= off]
    h = tempfile.mkdtemp(prefix='s2af_ph_'); HX.HOMES.append(h); allow = [[]]; sent = []
    P = PH.Phone(os.path.join(h, 'phone.json'), mode=lambda: 'shadow', allow=lambda: allow[0], fetch=fetch, reply=lambda c, t: sent.append((c, t)), status_fn=lambda: 'OK', kill_fn=lambda w: dict(ok=True),
                 clock=lambda: T[0], log=lambda *a: logs.append(a))
    d0 = P.poll_once(); n0 = len(calls)
    allow[0] = ['111']; d1 = P.poll_once(); seen = dict(P.st.get('seen') or {})
    conflict[0] = True; d2 = P.poll_once(); n2 = len(calls); T[0] += 60; d3 = P.poll_once(); n3 = len(calls); v3 = P.view()
    T[0] += PH.CONFLICT_HOLD_S; conflict[0] = False; d4 = P.poll_once(); n4 = len(calls)
    check('Q1. the phone: with no chat on the list nothing is fetched (nobody could be answered, and a fetch confirms the messages away from the setup\'s chat discovery); the chat '
          'of the last message seen is kept for the setup; when another program reads the same bot (409) the phone waits 5 minutes without another fetch and shows it, then reads again',
          d0 == [] and n0 == 0 and d1 == ['/status'] and seen.get('chat') == '111' and d2 == [] and n2 == 2 and d3 == [] and n3 == 2 and (v3.get('conflict') or {}).get('n') == 1
          and d4 == [] and n4 == 3 and P.view().get('conflict') is None, (d0, n0, d1, seen, n2, n3, v3, n4))


def phone_engine():
    import http.client
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
    E = EG.import_engine(home)

    class TG:
        def __init__(self):
            M = self; self.updates = []; self.conflict = False; self.gets = []; self.sent = []

            class Hd(BaseHTTPRequestHandler):
                def log_message(self, *a): pass
                def do_GET(self): self._ans()
                def do_POST(self): self._ans(self.rfile.read(int(self.headers.get('Content-Length') or 0)))

                def _ans(self, body=b''):
                    if '/getUpdates' in self.path:
                        M.gets.append(self.path)
                        if M.conflict:
                            b_ = json.dumps(dict(ok=False, error_code=409, description='Conflict: terminated by other getUpdates request')).encode()
                            self.send_response(409); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b_); return
                        off = int((re.search(r'offset=(\d+)', self.path) or [0, 0])[1]); o = dict(ok=True, result=[u for u in M.updates if u['update_id'] >= off])
                    else: M.sent.append(json.loads(body or b'{}')); o = dict(ok=True)
                    b_ = json.dumps(o).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b_)
            self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Hd); threading.Thread(target=self.srv.serve_forever, daemon=True).start(); self.url = f'http://127.0.0.1:{self.srv.server_address[1]}'
    M = TG(); E.TGB = M.url; tok = '123456789:' + 'A' * 35
    E.conf['telegram_token'] = tok; E.conf['telegram_chat_id'] = ''; E.conf.pop('telegram_allow_chats', None)
    t0 = E.phone_tick(); g0 = len(M.gets)
    M.updates = [dict(update_id=7, message=dict(chat=dict(id=31337), text='hi'))]
    c0, w0 = E.tg_find_chat(tok); g1 = len(M.gets)
    E.conf['telegram_chat_id'] = '31337'; t1 = E.phone_tick(); g2 = len(M.gets); seen = dict(E.PHONE.st.get('seen') or {})
    M.updates = []                                                    # the loop confirmed the owner's message: Telegram has nothing left
    c1, w1 = E.tg_find_chat(tok); c2, w2 = E.tg_find_chat('987654321:' + 'B' * 35)
    hold = []; E.TG_UPD.acquire(); th = threading.Thread(target=lambda: hold.append(E.tg_find_chat(tok))); th.start(); th.join(.4); waiting = th.is_alive(); E.TG_UPD.release(); th.join(10)
    M.conflict = True; cf = None
    try: E.phone_fetch(0)
    except Exception as e: cf = type(e).__name__
    c3, w3 = E.tg_find_chat('987654321:' + 'B' * 35); g3 = len(M.gets); t2 = E.phone_tick(); g4 = len(M.gets); t3 = E.phone_tick(); g5 = len(M.gets)
    es = open(os.path.join(home, 'app', 'engine.py'), encoding='utf-8').read()
    check('Q2. in the engine: with a token and no chat yet (the first setup) the phone loop polls nothing, so the setup finds the owner\'s chat in getUpdates; once the loop reads '
          'the bot\'s messages (and confirms them) the setup falls back to the chat of the last message the loop saw, for the configured bot only; the two never call getUpdates '
          'at the same time (one lock); another reader of the bot (409) is told to the setup in words, raises Conflict in the loop\'s fetch, and the loop then waits without polling',
          t0 is False and g0 == 0 and c0 == '31337' and t1 is True and g2 == g1 + 1 and seen.get('chat') == '31337' and c1 == '31337' and c2 is None and waiting and hold and hold[0][0] == '31337'
          and cf == 'Conflict' and c3 is None and 'תוכנה אחרת' in str(w3) and t2 is True and g4 == g3 + 1 and t3 is True and g5 == g4, (t0, g0, c0, t1, seen, c1, c2, w2, waiting, hold, cf, w3, g3, g4, g5))
    check('Q3. the engine\'s supervisor reports a restarted account thread as a failure of the executor\'s own loop (no loop name of its own)',
          "restart_note('executor','thread_restart')" in es and "restart_note('thread'" not in es and 'def phone_tick' in es)
    M.srv.shutdown()


sect('phone_class', phone_class)
sect('phone_engine', phone_engine)


# ================================================================ M (second fix round). the watchdog holds the core to the target the core itself last sized to
def core_env(usd, core, moving_clock=True, **kw):
    """the executor with its pages caught, its monitors' records, and a step helper (fill: the resting orders of the step are filled)"""
    en = kw.pop('enforce', None); E = mk(en, usd=usd, core=core, **kw); b = E.bot; E.pages = crit(b)
    if moving_clock: moving(E)

    def go(n, dt=10., fill=True, live=True):
        for _ in range(n):
            E.comp(E.plan)
            if fill: E.LOW[0] = E.P[0] * .99; E.HIGH[0] = E.P[0] * 1.01
            E.step(1, dt=dt)
    E.go = go; E.mon = lambda: [x['code'] for x in blocks(b) if x['code'].startswith('mon_')]; E.money = lambda: [p for p in E.pages if p[0] == 'money']
    E.sells = lambda: [o for o in b.st['orders'].values() if o.get('sleeve') == 'core' and o['side'] == 'sell']
    E.W = lambda: (b.st.get('mon') or {}).get('exit') or {}; E.sized = lambda: b.st['core'].get('sized') or {}
    return E


def target_followed():
    # M11 the owner deposits inside the decision day: the core invests it at once, and holds more than the target of the day's decision
    res = {}
    for usd in (85., 250.):
        for tgt in (.5, .75, 1.):
            E = core_env(usd, tgt); b = E.bot; E.go(6); h0 = float(b.st['core']['btc']); b.venue.bal['USD'] += 25.; E.go(20)
            res[(usd, tgt)] = (round(float(b.st['core']['btc']) - h0, 8), len(E.sells()), E.mon(), len(E.money()), E.sized().get('why'), E.W().get('t_want'), len(b.st['flows']))
    check('M11. a deposit of 25 USD inside a decision day (accounts of 85 and 250 USD, targets 50%, 75% and 100%): the core sizes itself again and holds more than the target the day '
          'began with, so nothing is watched as an exit, no monitor record is written and the owner is not paged (the first fix round compared with the target frozen at the '
          'decision and paged "an exit is wanted and no attempt was sent" after every such deposit); the core\'s own record says what made it size again: the flow',
          len(res) == 6 and all(v[0] > 0 and v[1] == 0 and v[2] == [] and v[3] == 0 and 'flow' in (v[4] or []) and v[5] is None and v[6] >= 1 for v in res.values()), res)
    # M12 the harvest gives its free cash back to the core inside the day (no owner action)
    E = core_env(250., .75); b = E.bot; E.go(6)
    r1 = b.set_harvest(budget=60.); r2 = b.set_harvest(mode='real', confirm=LB.HV_CONFIRM); E.plan['harvest'] = dict(vol=.02, gate=False, k=1., m=2., widen=1.); E.go(6)
    E.T[0] += 86400; E.plan['twin']['decision_day'] = '2027-01-02'; E.go(6); h0 = float(b.st['core']['btc']); r3 = b.set_harvest(mode='paused')
    for _ in range(9): E.go(1, dt=600.)
    E.go(12); rel = b.st['harvest'].get('released') or {}
    check('M12. the harvest cannot use its cash and gives it back to the core inside a decision day (_hv_release): the core invests it at once; no monitor record and no page (the first '
          'fix round paged a blocked exit here, with no act of the owner at all); the record names the harvest as the cause',
          r1.get('ok') and r2.get('ok') and r3.get('ok') and rel.get('usd') and float(b.st['core']['btc']) > h0 + 1e-6 and 'harvest' in (E.sized().get('why') or []) and E.mon() == [] and not E.money(),
          (r1, r2, r3, rel, h0, b.st['core']['btc'], E.sized(), E.mon()))
    # M13 no-flip and the core's own band: its own answer is 'no trade', also when the price moves afterwards
    E = core_env(85., .5); b = E.bot; E.go(6); E.T[0] += 86400. - 60; eq = float(b.eq_used(b.last_quote))
    E.plan['twin']['core_target'] = (b.st['core']['btc'] * E.P[0] - 10.5) / eq; E.plan['twin']['decision_day'] = '2027-02-01'
    b.cfg.setdefault('safety', {})['core_band'] = .0; b.cfg['safety']['core_band_min_usd'] = 0.; E.go(8, fill=False); nf = (E.sized().get('ans'), len(E.sells()), E.mon(), len(E.money()))
    mn = b.venue.limits().min_usd(E.P[0]) * float(b.safe('min_buffer', 1.1))
    E = core_env(85., .75); b = E.bot; E.go(6); eq = float(b.eq_used(b.last_quote)); band = max(float(b.safe('core_band', .02)) * eq, float(b.safe('core_band_min_usd', 10.)))
    E.plan['twin']['core_target'] = (b.st['core']['btc'] * E.P[0] - .99 * band) / eq; E.plan['twin']['decision_day'] = '2027-02-01'
    E.go(3, fill=False); a0 = E.sized().get('ans'); E.P[0] *= 1.05; E.go(6, fill=False); bd = (a0, E.sized().get('ans'), len(E.sells()), E.mon(), len(E.money()))
    gapb = (float(b.st['core']['btc']) - float(E.sized().get('want') or 0.)) * E.P[0]
    check(f'M13. the core answered "no trade" by its own rules: a sell under the exchange minimum with the buffer ({mn:.2f} USD) that would undo its last trade (no flip, the band set to 0), and '
          'a sell gap just under its own band followed by a price rise of 5% that carries the gap over the band before the core looks again (an hour): no sell, no monitor record '
          'and no page (the first fix round paged both as a blocked exit)', nf == ('no_flip', 0, [], 0) and bd == ('band', 'band', 0, [], 0) and gapb > band, (nf, bd, gapb, band))
    # M14 the owner causes an exit inside the day (a lower capital cap, a lower dial, the harvest taking money back) and the chase never sends
    out = {}
    for how in ('cap', 'dial', 'harvest'):
        E = core_env(1000., 1.); b = E.bot; E.go(6); real_ch = b._chases; b._chases = lambda q: None; n_at = []
        r = b.set_risk(max_equity_usd=500.) if how == 'cap' else b.set_risk(risk_dial=.5) if how == 'dial' else dict(ok=b.hv_set_reserve(True, 300.) is not False)
        for _ in range(6): E.go(1, fill=False); n_at.append(E.mon().count('mon_exit_blocked'))
        s_ = dict(E.sized()); rec = next((x for x in blocks(b) if x['code'] == 'mon_exit_blocked'), {}); n_p = len(E.money())
        b._chases = real_ch; E.go(12); n_end = E.mon().count('mon_exit_blocked')
        out[how] = (r.get('ok'), n_at, n_p, s_.get('ans'), how in (s_.get('why') or []), how in (rec.get('cause') or []), rec.get('ref'), len(E.sells()) >= 1, E.W().get('t_want'), n_end)
    check('M14. an exit the owner causes inside the day is watched from the moment the core is sized down: with a lower capital cap (all in BTC, 1,000 to 500 USD), a lower risk '
          'dial (x0.5) and 300 USD set aside for the harvest (his request for real money), and a chase that never sends: nothing within the 2 steps after the want was seen, then one record and one page '
          '(the first fix round never saw these three); the record names the cause (cap, dial, harvest) and the target the core sized to; when the chase works again the exit '
          'goes out and the watch ends', all(v[0] and v[1][:3] == [0, 0, 0] and v[1][-1] == 1 and sum(v[1]) == v[1].count(1) and v[2] == 1 and v[3] == 'sell' and v[4] and v[5] and v[6] == 'core' and v[7]
                                              and v[8] is None and v[9] == 1 for v in out.values()) and len(out) == 3, out)
    # M15 the tolerance: small exits, with the core working (its own sizing) and with the core dead (the plan's target)
    out = {}
    for how in ('core', 'plan'):
        E = core_env(85., .75); b = E.bot; E.go(6); lim_ = b.venue.limits(); lot = lim_.min_usd(E.P[0]) / E.P[0]; eq = float(b.eq_used(b.last_quote))
        tol = max(lot, max(float(b.safe('core_band', .02)) * eq, float(b.safe('core_band_min_usd', 10.))) / E.P[0]); x_ = 1.6 * tol * E.P[0]
        if how == 'core': b._chases = lambda q: None
        else: b._core = lambda q: None; b._chases = lambda q: None
        E.plan['twin']['core_target'] = (b.st['core']['btc'] * E.P[0] - x_) / eq; E.plan['twin']['decision_day'] = '2027-02-01'; E.go(7, fill=False)
        rec = next((x for x in blocks(b) if x['code'] == 'mon_exit_blocked'), {})
        out[how] = (round(x_, 2), E.mon().count('mon_exit_blocked'), len(E.money()), rec.get('ref'), round((float(b.st['core']['btc']) - float(rec.get('want') or 0.)) / lot, 2))
    check('M15. the tolerance is one lot (or the core\'s band): on an 85 USD account an exit of 1.6 times it that never goes out is recorded and paged, both when the core sized '
          'itself and its chase is dead and when the core itself does not run (the plan\'s target); most exits of such an account are smaller than 5 times it',
          all(v[1] == 1 and v[2] == 1 and v[4] < 5 for v in out.values()) and out['core'][3] == 'core' and out['plan'][3] == 'plan', out)
    # M16 the core owes a sizing for longer than a plan period (it does not run): the plan's target is read again, so the owner's own cut is seen
    E = core_env(1000., 1.); b = E.bot; E.go(6); b._core = lambda q: None; r = b.set_risk(max_equity_usd=500.); E.go(28, fill=False); n1 = E.mon().count('mon_exit_blocked'); E.go(12, fill=False)
    rec = [x for x in blocks(b) if x['code'] == 'mon_exit_blocked']; want_ = .5 * 1000. / E.P[0]
    check('M16. the core does not run any more (its step dies before it sizes itself) and the owner lowers his cap: for one plan period (300 s) the core\'s last answer counts, after it '
          'the plan\'s target read again at the new cap: one record against 500 USD of BTC, and one page', r.get('ok') and n1 == 0 and len(rec) == 1 and rec[0].get('ref') == 'plan'
          and abs(float(rec[0]['want']) - want_) < .02 * want_ and len(E.money()) == 1, (r, n1, rec[:2], want_))
    # M17 the first run of this build on books the core already answered; no balance; experiment mode; a finished exit is not reopened by the price; off
    E = core_env(250., .5); b = E.bot; E.go(6); b.venue.bal['USD'] += 25.; E.go(6); b.st['core'].pop('sized', None); b.st.pop('mon', None); E.go(6); up = (E.mon(), len(E.money()), (b.st['mon'].get('dec') or {}).get('src'))
    E = core_env(1000., .5); b = E.bot; E.go(6); eu_ = b.eq_used; b.eq_used = lambda *a, **k: None; b.st.pop('mon', None); b.st['core'].pop('sized', None); E.go(1, fill=False)
    w0 = (b.st['mon'].get('dec') or {}).get('want'); b.eq_used = eu_; E.go(6); w1 = (b.st['mon'].get('dec') or {}).get('want'); nb = (w0, w1 is not None and w1 > 0, E.mon(), len(E.money()))
    E = core_env(1000., .6); b = E.bot; E.go(6); E.plan['twin']['core_target'] = .3; E.plan['twin']['decision_day'] = '2027-02-01'; E.go(12); s_ = dict(E.sized()); done = b.st['mon'].get('exit_done')
    E.P[0] *= 1.4; E.go(8, fill=False); again = (s_.get('ans'), done == s_.get('t'), E.mon().count('mon_exit_blocked'), len(E.money()))
    check('M17. an upgrade in the middle of a day (books the core already sized, no record of it): what the core holds is what it decided, no page; no balance read yet: the target is '
          'unknown (never 0) and is read when the balance comes; an exit that was completed is done: a price rise of 40% afterwards does not reopen it',
          up == ([], 0, 'held') and nb == (None, True, [], 0) and again == ('sell', True, 0, 0), (up, nb, again))
    en = dict(OFF); E = core_env(1000., .5, enforce=en); b = E.bot; E.go(3); off_ = 'sized' in b.st['core']; b.cfg['enforce'] = dict(OFF, post_trade='shadow'); b.st['core']['pending'] = True; E.go(2); on_ = 'sized' in b.st['core']
    b.cfg['enforce'] = dict(OFF); b.st['core']['pending'] = True; E.go(2); off2_ = 'sized' in b.st['core']
    check('M18. with enforce.post_trade and enforce.flow_brake off the core keeps no record of its sizings (stage 1 exactly; one that was kept is dropped at the next sizing), '
          'and with post_trade in shadow it does', not off_ and on_ and not off2_, (off_, on_, off2_))


def target_pure():
    # M19 which target counts: the table of the rule, on the pure functions
    D0 = lambda **k: dict(dict(day='d1', tgt=.5, want=.004, t=0.), **k); S0 = lambda **k: dict(dict(t=100., day='d1', tgt=.5, mode='v7', want=.006, to=.006, ans='buy', why=['flow']), **k)
    r = {}
    r['core'] = MO.core_ref(D0(), S0(), 200.); r['other_day'] = MO.core_ref(D0(), S0(day='d0'), 200.); r['other_tgt'] = MO.core_ref(D0(), S0(tgt=.4), 200.); r['none'] = MO.core_ref(D0(want=None), None, 200.)
    r['exp'] = MO.core_ref(D0(exp=True, day=None, tgt=None, want=None), S0(mode='experiment', day='x', tgt=.1), 200.); r['exp_v7'] = MO.core_ref(D0(), S0(mode='experiment'), 200.)
    D = D0(); a1 = MO.core_ref(D, S0(), 200., pending=True, want_now=lambda: .002); a2 = MO.core_ref(D, S0(), 200. + MO.P['plan_s'], pending=True, want_now=lambda: .002)
    a3 = MO.core_ref(D, S0(), 201. + MO.P['plan_s'], pending=True, want_now=lambda: .002); a4 = MO.core_ref(D, S0(t=900.), 901., pending=False)
    D = D0(); MO.core_ref(D, S0(), 200., pending=True, want_now=lambda: .002); MO.core_ref(D, S0(t=300.), 400., pending=True, want_now=lambda: .002)
    a5 = MO.core_ref(D, S0(t=300.), 520., pending=True, want_now=lambda: .002)          # it sized itself in between: the wait starts again
    a6 = MO.core_ref(D0(), S0(), 9999., pending=True, want_now=lambda: None)
    pl = MO.core_ref(D0(), None, 200.); sell = dict(src='core', t=100., ans='sell', want=.002, to=.002)
    e = dict(plan_in=MO.core_exit(pl, .004 + .0001, .0001, .0001 * (1 + 1e-6)), plan_over=MO.core_exit(pl, .004 + .00011, .0001, .0001), buy=MO.core_exit(r['core'], .009, .0001, .0001),
             none=MO.core_exit(None, .009, .0001, .0001), sell=MO.core_exit(sell, .00211, .0001, .0009)[0], lot=MO.core_exit(sell, .0021, .0001, .0009), latched=MO.core_exit(sell, .005, .0001, .0009, done=100.)[0],
             again=MO.core_exit(dict(sell, t=101.), .005, .0001, .0009, done=100.)[0])
    e['no_trade'] = [MO.core_exit(dict(sell, ans=a_, to=None), .009, .0001, .0001)[0] for a_ in MO.NO_TRADE]
    g = (MO.core_gap(dict(sell, ans='band', to=None), .009), MO.core_gap(sell, .003), MO.core_gap(dict(sell, ans='buy_cut', to=.0025, want=.004), .0025), MO.core_gap(pl, .001), MO.core_gap(None, 1.))
    check('M19. the target the core is held to: its own record when it serves the plan\'s decision (the same day and target, or the experiment\'s own rule), else the plan\'s target, else '
          'none; a sizing the core owes for longer than a plan period hands over to the plan\'s target read again, until the core sizes itself; an exit is wanted against the plan '
          'above the tolerance, against the core\'s own record only after a "sell" and until the rest is one lot, once (a later price does not reopen it); "no trade" and a buy want none; the '
          'decision\'s gap counts what the core\'s order left out by the core\'s own answer as nothing, and what a risk limit cut as a gap',
          r['core']['src'] == 'core' and r['core']['to'] == .006 and r['other_day']['src'] == 'plan' and r['other_tgt']['src'] == 'plan' and r['none'] is None and r['exp']['src'] == 'core' and r['exp_v7']['src'] == 'plan'
          and a1['src'] == 'core' and a2['src'] == 'core' and a3['src'] == 'plan' and a3['want'] == .002 and a4['src'] == 'core' and a5['src'] == 'core' and a6['src'] == 'core'
          and not e['plan_in'][0] and e['plan_over'][0] and not e['buy'][0] and not e['none'][0] and e['sell'] and e['lot'][0] is False and e['lot'][2] == 100. and not e['latched'] and e['again'] and not any(e['no_trade'])
          and g[0] == 0. and abs(g[1] + .001) < 1e-12 and abs(g[2] - .0015) < 1e-12 and abs(g[3] - .003) < 1e-12 and g[4] == 0., (r, a1, a2, a3, a4, a5, a6, e, g))


sect('target_followed', target_followed)
sect('target_pure', target_pure)


# ================================================================ L (second fix round). a check that only watches changes nothing of an enforced wait
def settled(ctx):
    """the context with one more thing in it: a buy of the same sleeve cancelled 5 s ago that would complete the core's target if it filled late (check 6 waits for it)"""
    x = ctx(); hold = float((x['explained'].get('core') or {}).get('buy') or .004) - float(x['books']['core'])
    x['orders'] = list(x['orders']) + [dict(cid='zz', sleeve='core', side='buy', qty=round(hold, 8), filled=0., final=True, status='cancelled', placed=1.8e9 - 60, final_t=1.8e9 - 5)]
    return x


def enforced_waits():
    E = mk(dict(ALL_ON, collar='on')); b = E.bot; bad = []; n = 0; seen = set()
    for key, mode in SUB_RUNS:
        c = key[len('gate.'):]; o, ctx, codes = fault(c)
        fx = ctx() if c == 'inflight' else settled(ctx)
        if c == 'side_size': o = order(qty=.001); fx = settled(lambda: ctx0(explained=dict(core=dict(buy=.004, sell=.004, decision='d1', max_order=.0005))))      # twice the plan's largest order: the size check's own reason, beside the wait
        b.cfg['enforce'] = dict(ALL_ON, collar='on', **{key: mode}); b._gate_ctx = lambda o_: dict(fx, na=dict(fx['na']))
        E.T[0] += 400.; k0 = len(blocks(b)); G0 = copy.deepcopy(b.gate_view()); g = b._gate(dict(o)); new = [x['code'] for x in blocks(b)[k0:]]; n += 1; seen.add((c, mode))
        wait_ = bool(g['enforce']) and not g['allow'] and g.get('verdict_enf') == 'wait' and g.get('code_enf') == 'G_SETTLE' and 'G_SETTLE' in new
        if c == 'inflight': ok = g['allow'] if mode == 'off' else (not g['enforce'] and 'G_SETTLE_would' in new) if mode == 'shadow' else wait_
        elif mode == 'off': ok = wait_ and not any(x in codes or x[:-6] in codes for x in new)
        elif mode == 'shadow' or not codes or c in ('flow', 'state'): ok = wait_ and not (set(new) & codes) and (not codes or bool({x + '_would' for x in codes} & set(new)))
        else: ok = bool(g['enforce']) and g.get('verdict_enf') == 'deny' and g.get('code_enf') in codes and bool(set(new) & codes)
        if not ok: bad.append((c, mode, g.get('verdict_enf'), g.get('code_enf'), g.get('verdict'), new))
    fx = settled(lambda: ctx0()); b.cfg['enforce'] = dict(ALL_ON, **{'gate.side_size': 'off'}); g_ = [b._gate(order(qty=q_))['verdict_enf'] for q_ in (.0045, .001)]
    if g_ != [None, 'wait']: bad.append(('side_size', 'off, both sizes', g_))
    check(f'L5. mixed sub-switches and an enforced wait ({n} runs: each of the 16 checks off, in shadow and on, with a fault only it catches, while a buy that ended 5 s ago could still '
          'show a late fill and gate.inflight is on): a check that is off or only watches leaves the wait enforced (G_SETTLE: the order does not go) and keeps its own would-deny; a '
          'check that is on (with its mechanism\'s own key: the flow brake\'s and the trading states\' cannot be yet) denies under its own code; the first fix round let the order out as soon as a watching check found anything beside the wait, and with gate.side_size '
          'off the wait was not even looked at (an order over the plan\'s size with and without the late fill is the size check\'s alone: waiting would not change it)', not bad and seen == {(c, m) for c in CH for m in ('off', 'shadow', 'on')}, bad[:6])
    # L6 the same end to end through _place: the free dollars are short and the same buy was cancelled 5 s ago
    out = {}
    for mode in ('off', 'shadow', 'on'):
        E = mk(dict(ALL_ON, **B3_OFF, **{'gate.cash': mode}), usd=1000., core=.3); b = E.bot
        for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
        b.st['core']['target'] = .6; cx = b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=E.P[0] - 5)); gap = round(float(cx['explained']['core']['buy']) - PT.p_risk('core', cx, hi=False), 8)
        b.st['orders']['blcoZZ'] = dict(cid='blcoZZ', sleeve='core', side='buy', qty=gap, filled=0., final=True, status='cancelled', placed=E.T[0] - 60, price=E.P[0]); b.st['gate']['ft']['blcoZZ'] = E.T[0] - 5
        b.free_usd = lambda exclude=None: 5.; n0 = len(b.venue.ords); k0 = len(blocks(b)); r = b._place('core', 'buy', gap, E.P[0] - 5, tif='GTC'); L_ = (b.gate_view().get('last') or [{}])[-1]
        out[mode] = (r is None, len(b.venue.ords) - n0, L_.get('code'), L_.get('enforced'), L_.get('wait'), sorted(x['code'] for x in blocks(b)[k0:] if x['code'].startswith('G_')))
    check('L6. end to end through _place on the paper venue: gate.inflight waits for a buy cancelled 5 s ago and the free dollars are short: with gate.cash off or in shadow nothing is sent '
          'and the record is the wait (in shadow with the cash check\'s own would-deny beside it); with gate.cash on nothing is sent and the record is its denial',
          out['off'] == (True, 0, 'G_SETTLE', True, True, ['G_SETTLE']) and out['shadow'] == (True, 0, 'G_SETTLE', True, True, ['G_CASH_would', 'G_SETTLE'])
          and out['on'][:5] == (True, 0, 'G_CASH', True, False) and 'G_CASH' in out['on'][5], out)
    # L7 the counters: a wait is counted as a wait, also the one of a mechanism that only watches
    E = mk(dict(ALL_ON, flow_brake='shadow')); b = E.bot; o, ctx, _ = fault('inflight'); x = ctx(); x['na'] = {a: v for a, v in x['na'].items() if a != 'flow'}
    x['flow'] = dict(cons=dict(id='core:d1', intended=.004, used=.002, used_hi=.004, lot=1e-4, children=0, k=99)); b._gate_ctx = lambda o_: dict(x, na=dict(x['na']))
    G0 = copy.deepcopy(b.gate_view()); g = b._gate(dict(o)); G1 = b.gate_view(); d_ = {k: {c: v - ((G0.get(k) or {}).get(c) or 0) for c, v in (G1.get(k) or {}).items() if v != ((G0.get(k) or {}).get(c) or 0)} for k in ('would', 'wait', 'deny')}
    r_ = [dict(code='G_AAA', why='a'), dict(code='G_SETTLE', why='b')]; w_ = [(z['code'], z['why']) for z in r_]          # the first wait only watched, the second enforced
    G0 = copy.deepcopy(b.gate_view()); b._gate_record(dict(o), dict(g, code='G_AAA', why='a', codes=w_, waits=w_, prov=[('G_AAA', 'a', 'flow_brake')], verdict='wait', verdict_enf='wait', code_enf='G_SETTLE', why_enf='b', enforce=True, notes=[]))
    G1 = b.gate_view(); d2 = {k: {c: v - ((G0.get(k) or {}).get(c) or 0) for c, v in (G1.get(k) or {}).items() if v != ((G0.get(k) or {}).get(c) or 0)} for k in ('would', 'wait', 'deny')}
    check('L7. a wait is booked as a wait, never as a would-deny: gate.inflight waits and the flow brake, in shadow, would wait too: one enforced wait (G_SETTLE) and one would-wait '
          '(G_SETTLE_would), no would-deny; the same when the first reason found is the one that only watched', g.get('verdict_enf') == 'wait' and len(g.get('waits') or []) == 2
          and d_ == dict(would={}, wait={'G_SETTLE': 1, 'G_SETTLE_would': 1}, deny={}) and d2 == dict(would={}, wait={'G_SETTLE': 1, 'G_AAA_would': 1}, deny={}), (g.get('waits'), d_, d2))


sect('enforced_waits', enforced_waits)


# ================================================================ O (second fix round). the gate's and the watchdog's details that no check noticed
def gate_details_2():
    # O6 cancel-on-cut credits the chase of the CURRENT decision only: a new decision cuts the target, whatever the chase of the old one wanted
    out = {}
    for day, tgt in (('2027-01-01', .5), ('2027-02-01', .1)):
        E = mk(dict(ALL_ON), usd=1000., core=.5); b = E.bot; E.comp(E.plan); E.LOW[0] = E.P[0] * 1.001; E.HIGH[0] = E.P[0] * 1.002; E.step(1)
        rb = [r_ for r_ in b.st['orders'].values() if r_.get('sleeve') == 'core' and r_['side'] == 'buy' and not r_.get('final')]; ch = b._chase_of('core') or {}
        b.st['core'].update(day=day, target=tgt); cx = b._gate_ctx(dict(sleeve='core', side='sell', qty=0.)); X_ = cx['explained']['core']; b._gate_step()
        out[day] = (len(rb), ch.get('dec'), round(float(X_['cut']) / float(X_['buy']), 3), len(PT.cut_list('core', cx)), [x['code'] for x in blocks(b) if x['code'].startswith('G_CUT')], [bool(r_.get('cancel_req')) for r_ in rb])
    check('O6. a resting core buy of the 50% decision: while that decision stands nothing is cut; a new decision (10%) cuts it although its chase, of the old decision, is still there and '
          'wanted 50%: cancel-on-cut credits only the chase of the current decision (the resting buy is cancelled, one G_CUT)', out['2027-01-01'] == (1, '2027-01-01', 1., 0, [], [False])
          and out['2027-02-01'] == (1, '2027-01-01', 1., 1, ['G_CUT'], [True]), out)
    # O7 a buy S0-10 holds as lost is no order the exchange could cancel: it is never the one named to make room for an exit at 20 orders
    rs = [dict(cid=f'r{i}', sleeve='harvest', side='buy', qty=.0003, filled=0., final=False, status='open', placed=100. + i, lost=(i == 0)) for i in range(20)]
    ex = dict(order(side='sell', qty=.001, price=50000.)); c_ = ctx0(open_n=20, orders=rs, explained=dict(core=dict(buy=0., sell=0., decision='d1')))
    v1 = PT.check(ex, c_); v2 = PT.check(ex, dict(c_, orders=[dict(r_, lost=True) for r_ in rs]))
    E = mk(dict(gate='shadow', **B3_OFF), usd=1000., core=.3); b = E.bot; E.comp(E.plan); E.step(1)
    b.st['orders']['blhaL'] = dict(cid='blhaL', sleeve='harvest', side='buy', qty=.001, filled=0., final=True, status='lost', lost=True, lost_t=E.T[0] - 60, placed=E.T[0] - 600, price=E.P[0])
    lost_ = next((x.get('lost') for x in b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=E.P[0]))['orders'] if x['cid'] == 'blhaL'), None)
    check('O7. an exit at 20 open orders names the oldest buy the exchange still holds to cancel first; the older one that is lost (not found on the exchange, S0-10 waits for it) is '
          'never named: cancelling it frees no place; when only lost ones are left the exit is physically blocked (G_OPEN_CAP) and says so; the executor marks such a buy as lost',
          v1['allow'] and v1['cancel_first'] == 'r1' and not v2['allow'] and v2['code'] == 'G_OPEN_CAP' and v2.get('cancel_first') is None and lost_ is True, (v1, v2, lost_))
    # O8 "too little of the bot's BTC to sell" is the order path's own test, at the exit's own price: the BTC minimum and the dollar minimum
    res = {}
    for left in (.000105, .00013, .00016):
        E = core_env(1000., .5, enforce=dict(ALL_ON), safety=dict(manage_manual=False)); b = E.bot
        E.go(4); b.st.setdefault('manual', {})['lot'] = round(float(b.last_bal['BTC']['total']) - left, 8); E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-02-01'
        E.go(8, fill=False); L_ = b.venue.limits(); cb = float(b.st['core']['btc']); sent = E.sells()
        res[left] = (round(left * E.P[0], 2), len(sent), b._exit_physical(cb - float(b.st['core']['sized']['want']), cb, L_, E.P[0]) if not sent else None, E.mon().count('mon_exit_blocked'), len(E.money()))
    check(f'O8. the gate on, an exit wanted and only a little of the free BTC is the bot\'s own (0.000105, 0.00013 and 0.00016 BTC: above the exchange\'s BTC minimum of {L_.base_min:g}, the first two '
          'under its 10 USD minimum): what the order path does not send is a physical reason (owner_btc), recorded and never paged; the third is sent (the first fix round looked at the '
          'BTC minimum only and paged the owner about an exit his own BTC leaves no room for)', res[.000105][1:] == (0, 'owner_btc', 0, 0) and res[.00013][1:] == (0, 'owner_btc', 0, 0) and res[.00016][1] >= 1
          and res[.00016][3:] == (0, 0), res)
    # O9 the price that test uses is the price the chase sends at
    bad = []; kinds = set()
    for name, cfgs in (('maker', {}), ('wide', dict(spread=40.)), ('late', dict(late=True)), ('limit_only', dict(late=True, limit_only=True)), ('peg', dict(safety=dict(quote_policy='inside_peg'), spread=40.)), ('urgent', dict(urgent=True))):
        E = mk(dict(gate='shadow'), usd=1000., core=.6, safety=cfgs.get('safety')); b = E.bot; got = []
        for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
        if cfgs.get('spread'):
            def wide(sp=cfgs['spread'], E=E):
                p = E.P[0]; E.LOW[0] = E.HIGH[0] = None; return dict(bid=p - sp / 2, ask=p + sp / 2, last=p, t=E.T[0])
            b.venue.qf = wide
        pl0 = b._place

        def place(sl, side, qty, price, *a, **k):
            if sl == 'core' and side == 'sell': got.append((b._exit_px(b.venue.limits()), price, k.get('tif')))
            return pl0(sl, side, qty, price, *a, **k)
        b._place = place; b.st['limit_only'] = bool(cfgs.get('limit_only'))
        E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-02-01'
        if cfgs.get('late') or cfgs.get('urgent'):
            ch0 = b._chases; b._chases = lambda q: None; E.comp(E.plan); E.step(1); b._chases = ch0; ch = b._chase_of('core')
            if cfgs.get('urgent'): ch['urgent'] = True
            else: ch['start'] = E.T[0] - float(b._wait_h()) * 3600. - 60.
        for _ in range(2): E.comp(E.plan); E.step(1)
        kinds |= {(name, x[2]) for x in got}
        if not got or any(x[0] is None or abs(x[0] - x[1]) > 1e-9 for x in got): bad.append((name, got))
    check('O9. the exit price the physical test uses equals the price of every core sell the chase really sent: resting at the ask, one tick inside a wide spread, through the bid after its '
          'waiting time and when urgent, resting for ever in limit-only mode, and under the inside_peg policy', not bad and {('maker', 'GTD'), ('late', 'IOC'), ('urgent', 'IOC'), ('limit_only', 'GTD'), ('peg', 'GTD'), ('wide', 'GTD')} <= kinds, (bad, sorted(kinds)))
    # O10 the core sleeve switched off by the owner: V7's exit is held by his own choice, not blocked
    E = core_env(1000., .6); b = E.bot; E.go(4); b.cfg['sleeves']['core'] = False; E.plan['twin']['core_target'] = .2; E.plan['twin']['decision_day'] = '2027-02-01'; E.go(8, fill=False)
    m_ = b.st['mon']; a_ = (E.mon().count('mon_exit_blocked'), len(E.money()), (m_.get('held_last') or {}).get('hold'), int(m_.get('held') or 0) >= 6)
    b.cfg['sleeves']['core'] = True; b._chases = lambda q: None; E.go(8, fill=False); b_ = (E.mon().count('mon_exit_blocked'), len(E.money()))
    check('O10. the core sleeve switched off in the settings while V7 wants an exit: held (core_off), counted and shown, no page; switched on again with a chase that never sends, the page '
          'comes', a_ == (0, 0, 'core_off', True) and b_ == (1, 1), (a_, b_))


sect('gate_details_2', gate_details_2)


# ================================================================ P (second fix round). the record's own ticket; it waits for nothing but the owner
def waiting(b, T, why='resume_cap'):
    """the record of an account brought to 'waits for the owner': the third data episode of a day (resume_cap), or a kill block stage 0 ended by itself"""
    if why == 'resume_cap':
        for _ in range(3):
            b.st['pauses']['feed'] = 'x'; b._states_step(); b.st['pauses'].pop('feed'); T[0] += 60; b._states_step(); T[0] += 901; b._states_step()
    else:
        b.st['halts'].append(dict(kind='kill', reason='test', t=T[0], last=T[0], entry_only=True)); b._states_step(); b.st['halts'].pop(); T[0] += 60; b._states_step()
    return (b.states_view()['wait'] or {}).get('why')


def trade_state(b):
    """everything the page's resume may touch and the record's ticket may not"""
    x = {k: copy.deepcopy(b.st.get(k)) for k in ('halts', 'pauses', 'pending_mode', 'override', 'overrides', 'orders', 'chases', 'mode', 'halt_mode', 'core', 'guard_state', 'twin', 'harvest', 'accept', 'limit_only')}
    if isinstance(x['guard_state'], dict): x['guard_state'].pop('at', None)
    return json.dumps(x, sort_keys=True, default=str), b._streak


def states_ticket():
    # P9 the ticket clears the record and nothing else, whatever real block is on
    out = {}
    for name in ('none', 'twin', 'kill', 'manual', 'pause', 'pending'):
        E = mk(dict(gate='shadow')); b = E.bot; b.st['halt_mode'] = 'warn'; b.not_trading_reason = lambda: None; E.comp(E.plan); E.step(1); w0 = waiting(b, E.T)
        E.comp(E.plan); E.step(1)
        if name == 'twin': b.halt('twin', 'עותק אחר שולח פקודות')
        if name == 'kill': b.st['halts'].append(dict(kind='kill', reason='מתג עצירה', t=E.T[0], last=E.T[0], entry_only=True))
        if name == 'manual': b.st['halt_mode'] = 'stop'; b.halt('manual', 'עצירה שלך')
        if name == 'pause': b.st['pauses']['plan'] = 'התוכנית ישנה'
        if name == 'pending': b.st['pending_mode'] = dict(mode='shadow', usd=None)
        b._states_step(); v0 = b.states_view(); s0 = trade_state(b); g0 = bool(b.blocked(entry=True, sleeve='core')); r = b.states_ticket(); v1 = b.states_view(); s1 = trade_state(b); g1 = bool(b.blocked(entry=True, sleeve='core'))
        kept = {h['kind'] for h in b.st['halts']} | set(b.st['pauses'])
        r2 = b.resume() if name in ('twin', 'kill') else None
        out[name] = dict(w0=w0, wait0=(v0['wait'] or {}).get('why'), block0=(v0['block'] or {}).get('code'), ok=r['ok'], cleared=r['cleared'], wait1=v1['wait'], state1=v1['state'], same=s0 == s1, g=(g0, g1), block=(r['block'] or {}).get('code'),
                         lift=(r['block'] or {}).get('resume'), names=(r['block'] or {}).get('why', '-') in r['note'], kept=sorted(kept), lifted=(r2 or {}).get('lifted'))
    want = dict(none=(None, None, False, []), twin=('twin', True, True, ['twin']), kill=('kill', True, True, ['kill']), manual=('manual', True, True, ['manual']), pause=('pause_plan', False, True, ['plan']), pending=(None, None, False, []))
    ok = {k: x['w0'] == x['wait0'] == 'resume_cap' and x['ok'] and x['cleared'] == ['feed'] and x['wait1'] is None and x['same'] and x['g'] == (want[k][2], want[k][2]) and (x['block'], x['lift']) == want[k][:2] and x['block0'] == x['block']
          and x['names'] == (want[k][0] is not None) and x['kept'] == want[k][3] for k, x in out.items()}
    check('P9. the record\'s own ticket (states_ticket) while no block, another copy of the bot, the kill switch\'s block, the owner\'s own stop, a data pause or a mode change that waits is '
          'on: the record no longer waits, and no halt, pause, waiting mode, order, chase or book of the trading changes: what was blocked for buying stays blocked; the answer and the '
          'page\'s view name the real block and whether the page\'s resume lifts it (the first fix round sent the owner to "continue trading", which lifted the other copy\'s block without a question)',
          all(ok.values()) and out['twin']['lifted'] == ['twin'] and out['kill']['lifted'] == ['kill'], (ok, {k: out[k] for k in out if not ok[k]}))
    # P10 the page's resume gives the ticket too; nothing waiting; states off
    E = mk(dict(gate='shadow')); b = E.bot; b.not_trading_reason = lambda: None; E.comp(E.plan); E.step(1); n_ = b.states_ticket(); w = waiting(b, E.T, 'owner_ticket'); r = b.resume(); b._states_step(); v = b.states_view()
    Eo = mk(dict(OFF)); bo = Eo.bot; Eo.step(1); ro = bo.states_ticket()
    check('P10. "continue trading" still gives the record\'s ticket too (a resume is the owner\'s yes to both); with nothing waiting the ticket changes nothing and says so; with enforce.states '
          'off it is refused and writes no record', n_['ok'] and n_['cleared'] == [] and w == 'owner_ticket' and r['ok'] and v['wait'] is None and v['state'] == 'ACTIVE' and ro['ok'] is False
          and not bo.st.get('tstate'), (n_, w, r, v['state'], ro, bo.st.get('tstate')))
    # P11 a guard cause the owner himself lifted ends in the record; the guardian's own lift waits for the owner
    res = {}
    for by in ('user', 'guardian'):
        E = mk(dict(gate='shadow')); b = E.bot; E.comp(E.plan); E.step(1); G = b.st.setdefault('guard_state', {}); G['causes'] = {'stop_new:x': dict(kind='money', t=E.T[0], why='test')}
        b._states_step(); s1 = b.states_view()['state']; E.T[0] += 60; G['causes'] = {}; G['cleared'] = [dict(name='stop_new:x', by=by, t=E.T[0])]; b._states_step(); v = b.states_view(); res[by] = (s1, v['state'], (v['wait'] or {}).get('why'))
    check('P11. a money-rule cause of the guardian that the owner himself lifted ends in the record at once; the same cause lifted by the guardian waits for the owner\'s ticket',
          res == dict(user=('REDUCING', 'ACTIVE', None), guardian=('REDUCING', 'REDUCING', 'owner_ticket')), res)
    # P12 the ticket refills the restart budget
    n = {}
    for tick in (False, True):
        E = mk(dict(gate='shadow')); b = E.bot; run_loop(E); a = [b.restart_note('executor', 'exception') for _ in range(3)]
        b._rb().s['escalated'] = dict(t=E.T[0], loop='executor', why='hang', n=3)
        if tick: r = b.states_ticket()
        n[tick] = (a, b._rb().escalated() is None, b.restart_note('executor', 'exception'))
    check('P12. the owner\'s ticket ends an escalation of the restart budget and gives the loop a full budget again: the next failure is a restart, not an escalation; without the ticket it is escalated',
          n[True] == (['restart'] * 3, True, 'restart') and r['ok'] and r['cleared'] == ['restart_budget'] and n[False][1] is False and n[False][2] == 'escalated', (n, r))
    # P13 a paper account (no keys): its record can be cleared
    b = HX.mk(usd=1000.); p = HX.plan(.5); HX.run(b, p, n=2); keys = bool(b.keys().get('key')); w = waiting(b, HX.T); r0 = b.resume(); b._states_step(); w1 = (b.states_view()['wait'] or {}).get('why'); r1 = b.states_ticket(); v = b.states_view()
    check('P13. a paper account without keys: "continue trading" is refused (there is nothing to resume) and leaves its record waiting; the record\'s own ticket clears it (the first fix round had no way)',
          b.st['mode'] == 'shadow' and not keys and w == 'resume_cap' and r0['ok'] is False and w1 == 'resume_cap' and r1['ok'] and v['wait'] is None and v['state'] == 'ACTIVE', (w, r0, w1, r1, v['state'], v['wait']))
    # P14 an escalation of a loop this build does not have ends at the start of the process
    E = mk(dict(gate='shadow')); b = E.bot; run_loop(E, 2); got = {}
    for loop in ('thread', 'executor'):
        b.st['tstate']['rb'] = dict(loops=dict(executor=dict(last_ok=E.T[0], restarts=[], fails=0), thread=dict(last_ok=E.T[0] - 600, restarts=[], fails=5)), escalated=dict(t=E.T[0] - 300, loop=loop, why='hang', n=3)); b.save()
        b2 = LB.LiveBot(E.home, cfg=copy.deepcopy(b.cfg), notify=lambda *a: None, clock=E.clock, sim_quote=E.quote, log=lambda *a: None); b2._states_step(); got[loop] = ((b2._rb().escalated() or {}).get('loop'), b2.states_view()['causes'])
    check('P14. an escalation an older build left under a loop name this build does not have (nothing could ever report a completed step for it) ends at the start of the process; one of the '
          'executor\'s own loop stays until a step completes', got['thread'] == (None, []) and got['executor'] == ('executor', ['restart_budget']), got)


PAGE2 = r"""// control.html's inline scripts with a small DOM, fed by a real /api/control answer: the row of one approval kind, its button, the approval window and what is sent
const fs=require('fs');const html=fs.readFileSync(process.argv[2],'utf8');const C=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const scr=[...html.matchAll(/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n;\n');
class El{constructor(tag,id){this.tagName=tag;this.id=id||'';this.children=[];this.style={};this.className='';this._t='';this.dataset={};this.value='';this.checked=false;this.files=[]}
 get textContent(){return this._t+this.children.map(c=>c.textContent).join('')} set textContent(v){this._t=String(v);this.children=[]}
 set innerHTML(v){this._t=''} get innerHTML(){return ''} append(...c){this.children.push(...c)} appendChild(c){this.children.push(c);return c} replaceChildren(...c){this.children=[...c]}
 setAttribute(){} addEventListener(){} querySelectorAll(){return []} querySelector(){return null} remove(){} focus(){} get classList(){return {add(){},remove(){},toggle(){},contains:()=>false}}}
const E={};for(const m of html.matchAll(/<(\w+)[^>]*\sid="([A-Za-z0-9_]+)"/g))E[m[2]]=new El(m[1].toLowerCase(),m[2]);
global.document={getElementById:i=>E[i]||(E[i]=new El('div',i)),createElement:t=>new El(t),createElementNS:(n,t)=>new El(t),querySelectorAll:()=>[],querySelector:()=>null,body:new El('body'),addEventListener(){}};
global.window={addEventListener(){}};global.location={hash:'',search:'',pathname:'/control'};global.setInterval=()=>0;global.setTimeout=()=>0;global.localStorage={getItem:()=>null,setItem(){}};
global.confirm=()=>true;global.alert=()=>{};
const POSTS=[],ASKS=[];
global.fetch=async(u,o)=>{u=String(u);if(o&&o.method==='POST'){POSTS.push([u,o.body?JSON.parse(o.body):null]);return {status:200,ok:true,json:async()=>C.answer}}
 if(u.includes('/api/control'))return {status:200,ok:true,json:async()=>C.control};return {status:200,ok:true,json:async()=>({})}};
process.on('unhandledRejection',e=>{console.log(JSON.stringify({unhandled:String((e&&e.stack)||e)}));process.exit(3)});
try{(0,eval)(scr)}catch(e){console.log(JSON.stringify({evalerr:String(e)}));process.exit(2)}
const spin=async n=>{for(let i=0;i<n;i++)await new Promise(r=>setImmediate(r))};
(async()=>{await spin(8);draw(C.control);const approve0=global.approve;global.approve=async(k,ask)=>{ASKS.push([k,ask||null]);return 'T1'};const out={rows:{},buttons:{}};
 const rows=E.groups.children.flatMap(w=>(w.children||[]).flatMap(t=>(t.children||[]).flatMap(b=>b.children||[])));
 for(const k of C.kinds){const he=C.control.consent.kinds[k].he;const tr=rows.find(t=>t.tagName==='tr'&&t.children[0]&&t.children[0].textContent.startsWith(he));if(!tr){out.rows[k]=null;continue}
  out.rows[k]=tr.children[1].textContent;const bs=tr.children[2].children.filter(x=>x.tagName==='button');out.buttons[k]=bs.map(b=>b.textContent);if(C.click.includes(k)&&bs[0]){await bs[0].onclick();await spin(6)}}
 out.posts=POSTS;out.asks=ASKS;console.log(JSON.stringify(out))})();
"""


def page2(control, kinds, click=(), answer=None):
    import subprocess
    d = tempfile.mkdtemp(prefix='s2ap_'); HX.HOMES.append(d); js = os.path.join(d, 'p.js'); cf = os.path.join(d, 'c.json'); open(js, 'w', encoding='utf-8').write(PAGE2)
    json.dump(dict(control=control, kinds=list(kinds), click=list(click), answer=answer or dict(ok=True, note='x')), open(cf, 'w', encoding='utf-8'), ensure_ascii=False, default=str)
    r = subprocess.run([shutil.which('node') or shutil.which('nodejs'), js, os.path.join(APP, 'control.html'), cf], capture_output=True, text=True, encoding='utf-8', timeout=120)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return dict(_error=(r.stdout + r.stderr)[-900:])


def states_ticket_page():
    import http.client, consent as CN
    home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
    E = EG.import_engine(home); E.tg = lambda *a, **k: None
    srv = E.Srv(('127.0.0.1', 0), E.H); port = srv.server_address[1]; E.PORT = port; E.S['port'] = port; E.TOKEN = 'tokS2Ax' + 'x' * 25; threading.Thread(target=srv.serve_forever, daemon=True).start()

    def req(method, path, body=None):
        k = http.client.HTTPConnection('127.0.0.1', port, timeout=120); k.request(method, path, body=None if body is None else json.dumps(body), headers={'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN} if method == 'POST' else {})
        r = k.getresponse(); x = r.read(); k.close(); return json.loads(x)
    b = E.LVB; T = [1.8e9]; b.clock = lambda: T[0]; b.st['halt_mode'] = 'warn'; b.st['halts'] = []; b.st['pauses'] = {}
    w = waiting(b, T, 'owner_ticket'); C0 = req('GET', '/api/control'); b.halt('twin', 'עותק אחר שולח פקודות'); b._states_step(); C1 = req('GET', '/api/control'); h0 = copy.deepcopy(b.st['halts'])
    r_no = req('POST', '/api/live/states_ticket?acct=main', dict(acct='main')); w_no = (b.states_view()['wait'] or {}).get('why')
    r_ok = req('POST', '/api/live/states_ticket?acct=main', dict(acct='main', confirm=CN.CLICK)); w_ok = b.states_view()['wait']; h1 = b.st['halts']; C2 = req('GET', '/api/control'); srv.shutdown()
    S0, S1, S2 = (c_['state'].get('states_ticket') or {} for c_ in (C0, C1, C2)); K = C0['consent']['kinds'].get('states_ticket') or {}
    check('P15. in the engine: POST /api/live/states_ticket needs the owner\'s click (without it: refused, the record still waits); with it the record is cleared and the other copy\'s block stays; '
          '/api/control carries the row (the wait, and the real block while there is one)', w == w_no == 'owner_ticket' and r_no.get('ok') is False and r_ok.get('ok') and r_ok['cleared'] == ['kill'] and w_ok is None and h1 == h0 and [h['kind'] for h in h1] == ['twin']
          and (S0.get('wait') or {}).get('why') == 'owner_ticket' and S0.get('block', {}) != S1.get('block') and (S1.get('block') or {}).get('code') == 'twin' and S2.get('wait') is None and K and not K.get('critical'), (w, r_no, w_no, r_ok, w_ok, S0, S1, S2, K))
    if not (shutil.which('node') or shutil.which('nodejs')): print('NOTE: node is not installed: P16 (the control page in a DOM) not run'); return
    kinds = ('states_ticket', 'gate_states', 'resume'); C1['state']['gate_states'] = dict(C1['state'].get('gate_states') or {}, monitors=dict((C1['state'].get('gate_states') or {}).get('monitors') or {}, resting=3))
    p1 = page2(C1, kinds, click=('states_ticket',)); p2 = page2(C2, kinds)
    C3 = copy.deepcopy(C1); C3['state']['states_ticket']['block'] = dict(code='loss_stop', entry_only=True, resume=False, why='קניות חדשות חסומות: עצירת הפסד'); r3_ = str((page2(C3, kinds).get('rows') or {}).get('states_ticket')); a_ = (p1.get('asks') or [[None, None]])[0]; r_ = (p1.get('rows') or {})
    check('P16. the control page (its own script in a DOM, fed by the engine\'s answers): while the record waits and another copy of the bot blocks buying, its row names the block first and then '
          'the record ("a record only"), its button is the record\'s own ("אשר את הרישום"), the approval window says the same, and the click sends /api/live/states_ticket, never the resume; '
          'the row names the line that lifts that block, or says that the resume does not (a loss stop); the line of the gate shows how many buys rest at the exchange by design; once cleared there is no button',
          str(r_.get('states_ticket')).startswith((S1.get('block') or {}).get('why', '?')) and 'רישום בלבד' in r_['states_ticket'] and p1['buttons']['states_ticket'] == ['אשר את הרישום'] and a_[0] == 'states_ticket' and (S1.get('block') or {}).get('why', '?') in str(a_[1])
          and 'רישום בלבד' in str(a_[1]) and [u.split('?')[0] for u, _ in p1['posts'] if '/api/live/' in u] == ['/api/live/states_ticket'] and [x_.get('confirm') for u, x_ in p1['posts'] if '/api/live/' in u] == ['T1']
          and 'מוסרת רק בשורה "המשך אחרי עותק שני"' in r_['states_ticket'] and 'לא מסירה אותה' in r3_ and 'מוסרת רק' not in r3_
          and 'קניות שנחות בבורסה לפי התכנון: 3' in str(r_.get('gate_states')) and p2['buttons']['states_ticket'] == [], (p1, p2, r3_))


sect('states_ticket', states_ticket)
sect('states_ticket_page', states_ticket_page)


# ================================================================ Q (second fix round). the setup never takes a stranger's chat
def phone_stranger():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    U = [dict(update_id=5, message=dict(chat=dict(id=111), text='/status')), dict(update_id=6, message=dict(chat=dict(id=666), text='whose bot is this?'))]
    h = tempfile.mkdtemp(prefix='s2af_st_'); HX.HOMES.append(h)
    P = PH.Phone(os.path.join(h, 'phone.json'), mode=lambda: 'shadow', allow=lambda: ['111'], fetch=lambda off: [u for u in U if u['update_id'] >= off], reply=lambda c, t: None, status_fn=lambda: 'OK', kill_fn=lambda w: dict(ok=True),
                 clock=lambda: 1000., log=lambda *a: None)
    P.poll_once(); s1 = dict(P.st.get('seen') or {}); ig = P.st.get('ignored'); P.st.pop('seen', None); U.append(dict(update_id=7, message=dict(chat=dict(id=666), text='/kill'))); d2 = P.poll_once()
    check('Q4. the phone loop keeps the chat of the last message only when that chat is on the list: a stranger who writes to the bot after the owner is ignored, counted and never kept (the first '
          'fix round kept the last chat it saw, whoever\'s it was)', s1.get('chat') == '111' and ig == 1 and d2 == [] and 'seen' not in P.st and P.st.get('ignored') == 2, (s1, ig, d2, P.st))
    home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False))); E = EG.import_engine(home); sent = []; M = dict(updates=[])

    class Hd(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): self._a()
        def do_POST(self): self._a(self.rfile.read(int(self.headers.get('Content-Length') or 0)))

        def _a(self, body=b''):
            if '/getUpdates' in self.path:
                m = re.search(r'offset=(\d+)', self.path); off = int(m[1]) if m else 0
                if off: M['updates'] = [u for u in M['updates'] if u['update_id'] >= off]            # Telegram drops the confirmed ones
                o = dict(ok=True, result=list(M['updates']))
            else: sent.append(json.loads(body or b'{}')); o = dict(ok=True, result=dict())
            x = json.dumps(o).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(x)
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Hd); threading.Thread(target=srv.serve_forever, daemon=True).start(); E.TGB = f'http://127.0.0.1:{srv.server_address[1]}'
    tok, tok2 = '123456789:' + 'A' * 35, '987654321:' + 'B' * 35; msg = lambda i, c, **k: dict(update_id=i, message=dict(chat=dict(dict(id=c), **k), text='hi')); now = time.time(); out = {}

    def find(updates, seen=None, token=tok, allow=None, chat='111', phone='shadow'):
        M['updates'] = list(updates); E.conf['telegram_token'] = tok; E.conf['telegram_chat_id'] = chat; E.conf.pop('telegram_allow_chats', None); E.conf.setdefault('enforce', {})['phone'] = phone
        if allow is not None: E.conf['telegram_allow_chats'] = allow
        E.PHONE.st.pop('seen', None)
        if seen: E.PHONE.st['seen'] = seen
        return E.tg_find_chat(token)[0]
    out = dict(stranger_waits=find([msg(9, 666)]), both=find([msg(8, 111), msg(9, 666)]), old_seen=find([], dict(chat='666', t=now)), own_seen=find([msg(9, 666)], dict(chat='111', t=now)), stale=find([], dict(chat='111', t=now - 90000)),
               second=find([msg(8, 222), msg(9, 666)], allow=['111', '222']), named=find([msg(8, 5, username='owner'), msg(9, 666, username='x')], allow=['@owner']), new_token=find([msg(9, 777)], token=tok2), new_seen=find([], dict(chat='111', t=now), token=tok2),
               first=find([msg(9, 777)], chat=''), off=find([msg(9, 666)], phone='off'), off_seen=find([], dict(chat='111', t=now), phone='off'))
    want = dict(stranger_waits=None, both='111', old_seen=None, own_seen='111', stale=None, second='222', named='5', new_token=None, new_seen=None, first='777', off=None, off_seen=None)
    check('Q5. the setup with the chat left blank, for the bot the phone already reads: only a chat on the list is taken (the owner\'s waiting message, not the stranger\'s later one; the last chat the '
          'loop kept, 24 hours; a stranger an older version kept is not taken; any listed chat, also by its @name), also for a new token and with enforce.phone off (the third fix round of S2B: the list is used whenever it is not empty); for a first setup, with an empty list, as before (F4)', out == want, {k: (out[k], want[k]) for k in want if out[k] != want[k]})
    # Q6 end to end: the owner writes, a stranger writes after him, both read by the loop; the owner opens the card again and leaves the chat blank
    E.conf['enforce']['phone'] = 'shadow'; E.conf.update(telegram_token=tok, telegram_chat_id='111'); E.conf.pop('telegram_allow_chats', None); E.PHONE.st.pop('seen', None); E.PHONE.st['offset'] = 0
    M['updates'] = [dict(update_id=50, message=dict(chat=dict(id=111), text='hello'))]; E.phone_tick(); M['updates'].append(dict(update_id=51, message=dict(chat=dict(id=666), text='/status'))); E.phone_tick(); n0 = len(sent)
    r = E.tg_setup(tok, ''); a_ = E.conf['telegram_chat_id']; to_ = {str(x.get('chat_id')) for x in sent[n0:]}
    E.PHONE.st['seen'] = dict(chat='666', t=now); M['updates'] = [msg(52, 666)]; r2 = E.tg_setup(tok, ''); b_ = E.conf['telegram_chat_id']; E.conf['telegram_chat_id'] = '111'; r3 = E.tg_setup(tok, '222'); c_ = E.conf['telegram_chat_id']
    check('Q6. end to end: after a stranger wrote to the bot, the setup with a blank chat keeps the owner\'s chat and sends its test message there; when only the stranger\'s message is there it finds '
          'nothing and changes nothing; a new chat is set by typing its number', r.get('ok') and a_ == '111' and to_ == {'111'} and r2.get('ok') is False and 'לא נמצאה הודעה' in r2.get('error', '') and b_ == '111' and r3.get('ok') and c_ == '222', (r, a_, to_, r2, b_, r3, c_))
    # Q7 the loop's side of the lock: while the setup reads the bot, the phone's fetch waits
    got = []; M['updates'] = []; E.conf['telegram_chat_id'] = '111'; E.TG_UPD.acquire(); th = threading.Thread(target=lambda: got.append(E.phone_fetch(0))); th.start(); th.join(.6); waiting_ = th.is_alive() and not got; E.TG_UPD.release(); th.join(20)
    check('Q7. one getUpdates at a time, on both sides: the phone loop\'s fetch waits while the setup holds the bot\'s lock (Telegram answers 409 to the second reader), and goes on after it', waiting_ and got == [[]], (waiting_, got))
    srv.shutdown()


sect('phone_stranger', phone_stranger)


# ================================================================ R. the CI bots (findings 3, 13)
def ci_bots():
    ci = os.path.join(here, '..', 'tools', 'ci'); sys.path.insert(0, ci)
    import switchcov as SW, gapreg as GR
    decoy = "ALL_ON = {'gate': 'on',\n          'gate.cash': 'on'}\nALL_OFF = {'gate': 'on',\n           'gate.cash': 'off'}\nprint(ALL_ON)\n"
    used = "import x\nALL_OFF = {'gate.cash': 'off'}\ndef f():\n    return x.run(ALL_OFF)\n"
    d1 = SW.dead_lines(decoy); d2 = SW.dead_lines(used); d3 = SW.dead_lines(decoy, SW.used_names({'t.py': 'import m\nm.ALL_OFF\n'}))
    F = SW.check(os.path.join(here, '..'))
    mine = [f for f in F if f['where'].startswith(('enforce.gate', 'enforce.states', 'enforce.integrity_mode', 'enforce.post_trade', 'enforce.phone')) and f.get('block')]

    def scan(files):
        h = tempfile.mkdtemp(prefix='s2af_sw_'); HX.HOMES.append(h); os.makedirs(h + '/app'); os.makedirs(h + '/tests'); open(h + '/app/x.py', 'w').write('x = 1\n')
        for n_, t_ in files.items(): open(f'{h}/tests/{n_}', 'w', encoding='utf-8').write(t_)
        return {f['where']: f['text'] for f in SW.check(h) if f['rule'] == 'not_both_ways'}
    f_decoy = scan({'test_a.py': decoy}); f_used = scan({'test_a.py': decoy, 'test_b.py': 'import test_a\nrun(test_a.ALL_OFF)\n'})
    check('R1. D3: a table of switch values that no test reads is no evidence that a test ran the switch: the lines of a top-level name that is assigned and never read (not in '
          'its file, not from another test file) do not count: on a folder whose only "off" line for gate.cash is such a table the scan reports that no test runs it off, and '
          'no longer once a test reads the table; on the tree every gate sub-switch has a line that is run off and on (this file\'s section L), and the unused table of the '
          'first test file is gone', d1 == {3, 4} and d2 == set() and d3 == set() and 'off' in f_decoy.get('enforce.gate.cash', '') and 'enforce.gate.cash' not in f_used and not mine
          and 'ALL_OFF' not in open(os.path.join(here, 'test_v011_s2a.py'), encoding='utf-8').read(), (d1, d2, d3, f_decoy.get('enforce.gate.cash'), mine[:4]))
    G = GR.check(os.path.join(here, '..')); rules = {f['rule'] for f in G}
    s0 = open(os.path.join(here, 'test_v011_stage0.py'), encoding='utf-8').read()
    G2 = GR.catalogue(os.path.join(here, '..'), s0_src=re.sub(r'S0-05(?!\d)', 'S0-xx', s0)); miss = [f['where'] for f in G2 if f['rule'] == 'catalogue_no_test']
    unc_h = sorted(f['where'] for f in GR.check(os.path.join(here, '..'), enforce={'headroom': 'off'}) if f['rule'] == 'fault_uncovered')
    check('R2. D4: each stage-0 item S0-01..S0-27 is named by a check of tests/test_v011_stage0.py (a file without S0-05 is a finding); what is not mapped or not built is a note on '
          'every run (the audits\' E and F items, D4 (c), D3 (c)) instead of a silent pass; a sleeve over its budget is listed under the check that catches it (the headroom part '
          'of check 9), which is n/a when its own provider is',
          not [f for f in G if f['rule'] == 'catalogue_no_test'] and miss == ['S0-05'] and {'catalogue_unmapped', 'not_built'} <= rules and any(f['rule'] == 'not_built' and 'D3 (c)' in f['where'] for f in F)
          and len(GR.S0_ITEMS) == 27 and PT.FAULTS['over_budget'] == ('exposure', 'G_HEADROOM') and 'over_budget' not in [f['where'] for f in G if f['rule'] == 'fault_uncovered']
          and {'over_budget', 'unexplained_near_cap'} <= set(unc_h), (miss, sorted(rules), unc_h))


sect('ci_bots', ci_bots)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
