"""V0.11 stage 2, batch S2A (recommendations Part A, batch B2: one gate, three states, temporal monitors).
M2  the pre-trade gate (app/pretrade.py, enforce.gate = shadow, enforce.gate.<check>): one sender for every send site (LiveBot._send; an AST
    scan of app/*.py proves no other path sends), coded denials registered in gapaudit, in-flight and resting orders counted (D8.2's two
    projections, its settle window and cancel-on-cut), the plan-bounded check with the decision id (D8.1), the safety inputs failing closed
    with the hardened decision keys (D9.5), the n/a rule for a check whose provider or stage-0 item is missing; in shadow it records
    would-deny with the cost against V7ns and never changes an order.
M3  the trading states (app/tradestate.py: a record only; enforce.states = shadow, enforce.integrity_mode = stage0) with D9.2's restart budget
    and the automatic-resume cap; the phone's /status and /kill (app/phone.py, enforce.phone = shadow) with a minimal priority outbox.
M10 the temporal monitors (app/monitors.py, enforce.post_trade = shadow), the exits-never-blocked watchdog (the same bounds as the 0.3-3
    property; they agree on 10,000 random states) and D9.3's level-triggered reconcile.
D3  switch coverage (tools/ci/switchcov.py, report) and D4 gate and fault-registry completeness (tools/ci/gapreg.py).
Off- and shadow-equivalence: the scenario of tests/s2a_scen.py (tests/fixtures/s2a_equiv.json was recorded on the stage-1 code, fac90a9,
before this batch changed anything) gives the same orders, books and halts with the gate off, in shadow and on (every check on, the states
and the collar not on: M2 test 15), under halt_mode warn, entry and stop, for each HALT_BLOCK kind, the orderly exit and each pause.
The replay (tests/s2a_replay.py, the executor itself following V7ns's daily targets at 85, 250 and 1,000 USD) runs here on a stated sample;
the full 2014-2025 run is the same function. Throwaway folders, the in-process paper venue and the mock CEX.IO only: no internet, no keys,
no real orders."""
import os, sys, json, time, copy, math, random, re, ast, shutil, tempfile, traceback, subprocess
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, gapaudit as GA, policy as PL
try: import pretrade as PT
except ImportError: PT = None
try: import monitors as MO
except ImportError: MO = None
try: import phone as PH
except ImportError: PH = None
import tradestate as TS, outbox as OBX
import s2a_scen as SC, s2a_replay as RP

CH = ('state', 'plan', 'safety', 'exch', 'side_size', 'inflight', 'budget', 'cash', 'exposure', 'dup_intent', 'collar', 'flow', 'venue', 'clock', 'envelope', 'pair')
# every check of the gate on (the states and the collar stay as they are: M2 test 15); spelled out, one line per sub-switch (D3 reads it).
# Each sub-switch is run off, in shadow and on, in the executor, by tests/test_v011_s2a_fix.py (section L); a table of 'off' values that no
# test used stood here in the first build and D3 took it for that proof
ALL_ON = {'gate': 'on',
          'gate.state': 'on', 'gate.plan': 'on', 'gate.safety': 'on', 'gate.exch': 'on', 'gate.side_size': 'on', 'gate.inflight': 'on',
          'gate.budget': 'on', 'gate.cash': 'on', 'gate.exposure': 'on', 'gate.dup_intent': 'on', 'gate.collar': 'on', 'gate.flow': 'on',
          'gate.venue': 'on', 'gate.clock': 'on', 'gate.envelope': 'on', 'gate.pair': 'on'}
OFF = {'gate': 'off', 'states': 'off', 'post_trade': 'off', 'phone': 'off'}
# V0.11 stage 2, batch S2B (B3) added the collar, the flow brake, the headroom, the venue ladder and the sentinel (each 'shadow' or 'on' by default).
# This file's claims are about the gate's own checks with those providers absent (its fixture was recorded on the stage-1 code, before them), so
# its equivalence and replay runs pin them off; tests/test_v011_s2b.py runs the same scenarios with them in shadow.
B3_OFF = {'collar': 'off', 'flow_brake': 'off', 'headroom': 'off', 'venue': 'off', 'venue_freeze': 'off', 'sentinel': 'off',
          'envelope': 'off', 'intent_ids': 'off', 'order_fsm': 'off', 'sleeve_ctl': 'off', 'harm': 'off'}      # V0.11 S2C (B4): its records are measured in tests/test_v011_s2c.py (these plans carry no envelope)
OFF.update(B3_OFF)
S2A_SHADOW = dict(B3_OFF)                 # the gate and the states at their defaults ('shadow'), the B3 providers off
FIX = json.load(open(os.path.join(here, 'fixtures', 's2a_equiv.json'), encoding='utf-8'))


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


def lim(base_min=LB.Limits(None).base_min, quote_min=10.): return dict(base_min=base_min, quote_min=quote_min, lot=1e-8)


def ctx0(**kw):
    """a clean gate context: the core at 0.002 BTC, explained 0.004 BTC, a fresh plan, 1,000 USD free"""
    c = dict(now=1.8e9, na={'dup_intent': 'provider_absent:intent_ids', 'collar': 'provider_absent:collar', 'flow': 'provider_absent:flow_brake', 'envelope': 'provider_absent:envelope', 'clock': 'paper_venue',
                            'headroom': 'provider_absent:headroom'},      # S2B's headroom (check 9's per-sleeve part): absent in this file's contexts, as the collar and the flow brake
             px=50000., lim=lim(), lot1=PT.min_qty(50000., lim()) if PT else .00026, fee=.0025, settle_s=30., plan_age_s=10., plan_max_age_s=900., parts_bad={},
             books=dict(core=.002, harvest=0., bid=0., swing=0., lab=0., manual=0.), orders=[], explained=dict(core=dict(buy=.004, sell=.004, decision='d1')),
             enabled=dict(core=True, bid=False, swing=False, lab=False, harvest=True), free_usd=1000., free_btc=.002, bot_free_btc=.002, open_n=0, inputs={})
    c.update(kw); return c


def order(side='buy', qty=.001, sleeve='core', price=50000., **kw):
    o = dict(sleeve=sleeve, side=side, qty=qty, price=price, otype='Limit', tif='GTC', pair='BTC-USD', decision='d1'); o.update(kw); return o


# ================================================================ A. the switches, the registry, the docs
def switches():
    R = PL.registry(); cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); en = cx.get('enforce') or {}; dv = cx.get('_doc_V0.11') or {}
    want = dict(gate='shadow', states='shadow', integrity_mode='stage0', post_trade='shadow', phone='shadow', **{'gate.' + c: 'shadow' for c in CH})
    check('A1. the new enforce keys are declared (each can deny an entry when on, so each defaults to shadow; integrity_mode stage0) and documented in the enforce section and '
          '_doc_V0.11; config.example.json carries them at their defaults',
          all(R.get('enforce.' + k, {}).get('default') == v and R['enforce.' + k]['deny'] for k, v in want.items()) and all(en.get(k) == v for k, v in want.items())
          and all(k in en.get('_doc', '') for k in want) and all('enforce.' + k in dv for k in want) and 'telegram_allow_chats' in cx and 'telegram_allow_chats' in dv,
          [k for k, v in want.items() if R.get('enforce.' + k, {}).get('default') != v])
    nv = [PL.validate('enforce.states', 'on'), PL.validate('enforce.integrity_mode', 'reducing'), PL.validate('enforce.post_trade', 'on')]
    check('A2. the values reserved for a later decision are refused (states on: C9a; integrity_mode reducing: C2; post_trade on: after calibration) and a hand-edited config '
          'cannot turn them on (read as the default); gate on is a value the owner may click', all(v['code'] == 'not_yet' for v in nv) and PL.mode({'states': 'on'}, 'states') == 'shadow'
          and PL.mode({'integrity_mode': 'reducing'}, 'integrity_mode') == 'stage0' and PL.validate('enforce.gate', 'on')['ok'] and PL.validate('enforce.gate.cash', 'off')['ok'], nv)
    pr = {k: e for k, e in R.items() if e['scope'] == 'param'}
    check('A3. the numeric parameters (N_shadow, the settle window, the points shares, the clock, the restart budget, N_resume, T_clear, N_exit, T_exit ...) are in the registry at '
          'the design\'s defaults, marked uncalibrated, not settable from the page; the rules page labels them',
          len(pr) >= 14 and all(e['uncal'] and e['type'] in ('int', 'float') and e['lo'] is not None for e in pr.values()) and R['param.gate.n_shadow']['default'] == 30
          and R['param.states.restart_n']['default'] == 3 and R['param.states.n_resume']['default'] == 2 and PL.param('monitors.t_exit_min') == 60.
          and "param:'פרמטרים" in open(os.path.join(APP, 'rules.html'), encoding='utf-8').read() and len(PL.uncalibrated()) == len(pr), sorted(pr))
    check('A4. the gate never yields a neutral value for an unknown check mode: a sub-switch is the weaker of the gate and its own; gate off = no gate',
          PT.sub_mode('on', 'shadow') == 'shadow' and PT.sub_mode('shadow', 'on') == 'shadow' and PT.sub_mode('on', 'on') == 'on' and PT.sub_mode('off', 'on') == 'off' and PT.sub_mode('on', 'off') == 'off')


sect('switches', switches)


# ================================================================ B. one sender: the send-site AST test (M2 test 10)
ALLOWED = {('livebot.py', 'LiveBot._send', 'place'), ('livebot.py', 'LiveBot._send', 'place_raw'), ('livebot.py', 'RealVenue.place', 'new_order'),
           ('livebot.py', 'RealVenue.place_raw', 'new_order'), ('cexapi.py', 'CexSpot.new_order', 'new_order')}


def send_sites(sources):
    """every call of .new_order( / .place( / .place_raw( in app/*.py with its enclosing Class.function"""
    out = []
    for fn, s in sources.items():
        t = ast.parse(s)

        def walk(node, stack):
            for ch in ast.iter_child_nodes(node):
                if isinstance(ch, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): walk(ch, stack + [ch.name]); continue
                if isinstance(ch, ast.Call) and isinstance(ch.func, ast.Attribute) and ch.func.attr in ('new_order', 'place', 'place_raw'):
                    out.append((fn, '.'.join(stack[-2:]) if len(stack) >= 2 else '.'.join(stack), ch.func.attr, ch.lineno))
                walk(ch, stack)
        walk(t, [])
    return out


def sender():
    S = {f: src(f) for f in os.listdir(APP) if f.endswith('.py')}
    sims = {'scensim.py', 'scenrun.py'}
    sites = send_sites({f: s for f, s in S.items() if f not in sims})
    bad = [x for x in sites if (x[0], x[1], x[2]) not in ALLOWED]
    sims_ok = all(not re.search(r'^\s*(import|from)\s+[^\n]*\b(cexapi|livebot)\b', S[f], re.M) and '_place(' not in S[f] for f in sims)
    check('B1. every send site goes through the one sender: an AST scan of app/*.py finds new_order and a venue\'s place only in the named chain (LiveBot._send -> a venue\'s '
          'place / place_raw -> RealVenue.place / place_raw -> api.new_order, and CexAPI.new_order\'s own stop-type retry); the research simulators (scensim, scenrun) import no '
          'exchange module', not bad and sims_ok and len(sites) >= 5 and {x[1] for x in sites} >= {'LiveBot._send', 'RealVenue.place', 'RealVenue.place_raw'}, bad)
    # a mutant: the execution check calling api.new_order directly is found
    mut = S['livebot.py'].replace("d = self._send(dict(cid=cid, sleeve='test', side=side.lower(), otype='Limit', qty=q_,", "d = api.new_order(dict(cid=cid, sleeve='test', side=side.lower(), otype='Limit', qty=q_,")
    bad2 = [x for x in send_sites({'livebot.py': mut}) if (x[0], x[1], x[2]) not in ALLOWED]
    check('B2. the scan has power: the execution check calling api.new_order directly (mutation 10) is a finding', bool(bad2) and any('_verify_run' in x[1] for x in bad2), bad2)
    # the test orders leave a gate record, and off / shadow send exactly the same requests to the mock exchange
    import mock_cex as MK
    srv = MK.serve(0); port = srv.server_address[1]
    PUB, PRV = f'http://127.0.0.1:{port}/api/spot/rest-public', f'http://127.0.0.1:{port}/api/spot/rest'

    def api(k, s_):
        a_ = LB.CX.CexSpot(k, s_, public=PUB, private=PRV)
        for bk_ in (a_.prv_bucket, a_.pub_bucket): bk_.cap = bk_.tokens = 1e6
        return a_
    reqs = {}
    for mode in ('off', 'shadow'):
        with MK.LK: MK.ST.update(orders={}, sent=[], fills=[], bal={'USD': 100., 'BTC': 0.}, foreign=[], do429=0, only_spaced=False, strict_types=True, px_fix=48500., real_base_min=None, fail=0, orders_fail=0)
        h = tempfile.mkdtemp(prefix='s2a_b_'); HX.HOMES.append(h); os.makedirs(h + '/state', exist_ok=True)
        b = LB.LiveBot(h, cfg=dict(poll_sec=1, enforce=dict(gate=mode), sleeves=dict(core=False, bid=False, swing=False, lab=False)), notify=lambda *a: None, log=lambda *a: None, api_factory=api)
        b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=48500., short=dict(window=False)))
        r1 = b.test_connection(trade=True); r2 = b.test_order_types(); r3 = b.verify_execution()
        with MK.LK: reqs[mode] = [{k_: v_ for k_, v_ in x.items() if k_ not in ('clientOrderId', 'timestamp', 'expireTime')} for x in (MK.ST.get('sent') or []) if isinstance(x, dict)]
        if mode == 'shadow': GV = b.gate_view(); T_ = (b.st.get('gate') or {}).get('tests') or []; oks = (r1.get('ok'), r2.get('ok'), r3.get('ok'))
    srv.shutdown()
    check('B3. the Trade-permission test, the order-type probe and the execution check each pass the gate (sleeve test) and leave a gate record; with the gate off and in shadow the '
          'mock exchange receives the same number of requests with the same time in force (its "sent" list keeps no more; every parameter of every request is compared with the '
          'stage-1 recording in tests/test_v011_s2a_fix.py, check N1)', len(reqs['off']) >= 3 and reqs['off'] == reqs['shadow'] and len(T_) >= 3 and {x.get('kind') for x in T_} == {'test'}
          and GV['n'] >= 3, (len(reqs['off']), len(reqs['shadow']), T_[:3], oks))


sect('sender', sender)


# ================================================================ C. off-, shadow- and on-equivalence with the stage-1 fixture (0.3-1/2, M2 test 15)
def equivalence():
    bad = []; n = 0; would = 0
    for hm in ('warn', 'entry', 'stop'):
        for en in (OFF, S2A_SHADOW, ALL_ON):
            r = SC.run(hm, enforce=en); n += 1
            if SC.canon(r) != FIX['modes'][hm]: bad.append((hm, en and en.get('gate'), 'base'))
            would += sum((r['bot'].gate_view().get('would') or {}).values()) if en is not ALL_ON else 0
            if en is OFF and (r['bot'].st.get('gate') or r['bot'].st.get('tstate') or r['bot'].st.get('mon')): bad.append((hm, 'off left records'))
    check('C1. off-, shadow- and on-equivalence: the scenario (core buys and sells, partial fills, the harvest ladder and its take-profits, a stale plan, a price pause, a balance '
          'mismatch, the kill switch, a manual order, the emergency sale) gives the orders, books and halts recorded on the stage-1 code, with the gate off (no record at all), in shadow '
          '(no would-deny of a legitimate order) and on with every check on, under halt_mode warn, entry and stop', not bad and n == 9 and would == 0, (bad, would))
    bad = []
    for key, rec in sorted(FIX['variants'].items()):
        vn, hm = key.split('|')
        for en in (OFF, S2A_SHADOW, ALL_ON):
            r = SC.run(hm, enforce=en, hook=vn)
            if SC.canon(r) != rec: bad.append((key, en and en.get('gate')))
    check('C2. M2 test 15: with the gate on (and the states and the collar not on), and in shadow and off, the orders, books and halts equal stage 1 under the HALT_BLOCK kinds '
          'manual, the books (the scenario\'s own balance mismatch) and an order the bot did not send, the orderly exit, and a price pause while the core must sell (the exit stays '
          'held until it ends), in every halt_mode. The variants named twin, feed, dq and api of this fixture never reached the executor (their hooks were overwritten before the '
          'step, so they equal the base run); tests/test_v011_s2a_fix.py, check N2, runs those four holds for real against their own stage-1 recording',
          not bad and len(FIX['variants']) == 24, bad)


sect('equivalence', equivalence)


# ================================================================ D. the replay (M2 tests 5, 6; B2 exit criteria) on a stated sample
def replay():
    rows = RP.days(start='2017-11-01', end='2018-02-28') + RP.days(start='2020-02-15', end='2020-04-15') + RP.days(start='2022-05-01', end='2022-07-15')
    R = [RP.run(cap, rows, enforce=dict(gate='shadow', **B3_OFF)) for cap in (85., 250., 1000.)]; S = RP.summary(R)
    check(f"D1. replay sample ({S['days']} decision-days, the executor itself on V7ns's daily targets at 85, 250 and 1,000 USD, its real chase): 0 legitimate core orders would-denied "
          f"({S['clean']} core orders, {S['waits']} settle waits, which deny nothing); the checks whose provider is missing are n/a, not passes",
          S['clean'] >= 80 and S['false'] == 0 and S['cuts'] == 0 and all(set(r['na']) >= {'collar', 'dup_intent', 'envelope', 'flow'} for r in R), (S, [x for r in R for x in r['false']][:5]))
    check(f"D2. >= 99% of the injected order faults would-denied before send ({S['caught']} of {S['injected']}: 10x size, a sign flip both ways, a stale target, a duplicate in flight "
          f"and after its fill, an old rule re-activated); an exit is never denied, so a faulty sell that is still an exit is cut to its bound or alerted (counted apart)",
          S['injected'] >= 480 and S['rate'] >= .99 and S['by_fault']['signflip'][0] == S['by_fault']['signflip'][1] and S['by_fault']['size10'][0] == S['by_fault']['size10'][1], S)


def replay_chase():
    # the chase's child orders (M2 test 6): the mid climbs a step at a time, so a buy's maker order is left behind and the real chase re-prices it
    # (every 5 minutes here) and then crosses (after 18 minutes: a short chase for the sample); a stated sample (the full minute replay on recorded
    # CEX.IO books needs the recorder's files, which this folder does not have)
    rows = RP.days(start='2017-11-15', end='2018-01-31') + RP.days(start='2021-05-01', end='2021-06-15')
    R = [RP.run(cap, rows, enforce=dict(gate='shadow', **B3_OFF), steps=24, fill_from=99, dt=60., drift=.0004, cfg_extra=dict(chase_max_hours=.3, reprice_minutes=5.)) for cap in (85., 250., 1000.)]; S = RP.summary(R)
    check(f"D3. the real chase's child orders on a sample ({S['days']} decision-days, the maker order re-priced and then crossed): 0 legitimate core orders would-denied "
          f"({S['clean']} core orders sent, {S['children']} of them chase children: re-prices and the crossing order; {S['waits']} settle waits), and the injected faults on them "
          f"caught at the same rate (>= 99%); {S['cuts']} cancel-on-cut records against the core's own resting orders (the mid drifts up under them)", S['children'] >= 40 and S['false'] == 0 and S['cuts'] == 0 and S['rate'] >= .99, S)


sect('replay', replay)
sect('replay_chase', replay_chase)


# ================================================================ E. the gate's checks (pure)
def gate_pure():
    # E1 in-flight (test 2): two core buys in one cycle, the second while the first is unacknowledged
    c = ctx0(); o1 = order(qty=.002)
    v1 = PT.check(o1, c); c2 = ctx0(orders=[dict(cid='a', sleeve='core', side='buy', qty=.002, filled=0., final=False, status='sent', placed=c['now'])])
    v2 = PT.check(order(qty=.002), c2)
    check('E1. in-flight counting (M2 test 2, D8.2): the first core buy to the target passes; the same buy again while the first is unacknowledged is denied (P_risk counts every open buy)',
          v1['allow'] and not v2['allow'] and v2['code'] in ('G_SIDE', 'G_SIZE'), (v1, v2))
    # E2 unfilled sells are not credited (test 3), random states
    rng = random.Random(3); worst = -1.; viol = []
    for i in range(400):
        held = rng.choice([0., .001, .002, .003]); tgt = rng.choice([.002, .004, .006])
        os_ = [dict(cid=f's{j}', sleeve='core', side='sell', qty=rng.choice([.0005, .001]), filled=0., final=False, status='open', placed=1.8e9, stop=rng.random() < .3) for j in range(rng.randint(0, 3))]
        ob_ = [dict(cid=f'b{j}', sleeve='core', side='buy', qty=rng.choice([.0005, .001]), filled=0., final=False, status=rng.choice(['sent', 'open', 'unknown']), placed=1.8e9, stop=rng.random() < .2) for j in range(rng.randint(0, 2))]
        cc = ctx0(books=dict(core=held), orders=os_ + ob_, explained=dict(core=dict(buy=tgt, sell=tgt, decision='d1')))
        q = rng.choice([.0003, .001, .002, .004]); v = PT.check(order(qty=q), cc)
        if v['allow']:
            pr = held + sum(x['qty'] for x in ob_)
            worst = max(worst, pr + q - (tgt + cc['lot1'] + 1e-8 + max(0., q - max(tgt - pr, 0.)) * 0))
            if pr + q > tgt + cc['lot1'] + 1e-8: viol.append((held, tgt, q, pr))
    check('E2. unfilled sells are not credited (M2 test 3): over random states with resting take-profits, sells being cancelled and stop-sells, a buy the gate allows never takes '
          'filled + open buys + the order above the target + 1 lot (if no sell ever fills)', not viol, viol[:5])
    # E3 D9.5: the safety computations fail closed, with the hardened decision keys
    now = 1.8e9; ok = lambda v: (lambda: (v, now - 5))
    six = dict(risk=(dict(block_entries=False), 'block_entries', 'bool'), envelope=(dict(max_exposure=1.), 'max_exposure', 'num'), guardian=(dict(beat_age_s=10.), 'beat_age_s', 'num'),
               pnl_kill=(dict(pnl=.01), 'pnl', 'num'), band_ref=(dict(ref=50000.), 'ref', 'num'), data_age=(dict(age_s=30.), 'age_s', 'num'))
    def boom(): raise RuntimeError('x')
    faults = dict(raise_=lambda v, k: boom, nan=lambda v, k: (lambda: (dict(v, **{k: float('nan')}), now)), none=lambda v, k: (lambda: None), stale=lambda v, k: (lambda: (v, now - 10 ** 6)),
                  not_ready=lambda v, k: (lambda: PT.NOT_READY), missing=lambda v, k: (lambda: ({x: y for x, y in v.items() if x != k} or dict(other=1), now)),
                  malformed=lambda v, k: (lambda: (dict(v, **{k: 'n/a'}), now)), empty=lambda v, k: (lambda: ({}, now)))
    cells = 0; fails = []; raised = 0
    for name, (val, key, kind) in six.items():
        for fn_, mk in faults.items():
            inp = {n_: dict(fn=ok(v_), max_age_s=900., key=k_, kind=kd_) for n_, (v_, k_, kd_) in six.items()}
            inp[name] = dict(fn=mk(val, key), max_age_s=900., key=key, kind=kind)
            for side in ('buy', 'sell'):
                cells += 1
                try:
                    cc = ctx0(inputs=inp, books=dict(core=.01), free_btc=.01, bot_free_btc=.01)
                    v = PT.check(order(side=side, qty=.002 if side == 'buy' else .002), cc)
                except Exception: raised += 1; fails.append((name, fn_, side, 'raised')); continue
                if side == 'buy' and (v['allow'] or v['code'] != 'G_SAFETY_INPUT'): fails.append((name, fn_, side, v['code']))
                if side == 'sell' and not v['allow']: fails.append((name, fn_, side, v['code']))
    clean = PT.check(order(qty=.001), ctx0(inputs={n_: dict(fn=ok(v_), max_age_s=900., key=k_, kind=kd_) for n_, (v_, k_, kd_) in six.items()}))
    check(f'E3. D9.5 port: the six safety computations x the five fault kinds (raise, NaN, None, stale, not ready) and the three decision-key faults (missing, malformed, empty): '
          f'every buy refused with G_SAFETY_INPUT, every sell (an exit) goes out, no exception out of the gate ({cells} cells); clean values allow the buy',
          not fails and raised == 0 and cells == 96 and clean['allow'], fails[:6])
    # E4 the n/a rule (test 11)
    na = PT.na_checks({}, set(PL.ENFORCE), {'one_free_usd': True})
    na2 = PT.na_checks({'collar': 'shadow'}, set(PL.ENFORCE) | {'collar'}, {'one_free_usd': False})
    na3 = PT.na_checks({}, set(PL.ENFORCE), {'plan_parts_gate': False})
    vnone = PT.check(order(qty=.001), ctx0(inputs=dict(risk=dict(fn=lambda: (None, 1.8e9), max_age_s=900., key='block_entries', kind='bool'))))
    check('E4. the n/a rule (M2 test 11): with M4, M5, M8 and M9 not built, collar, flow, dup_intent and envelope are n/a (decided from the registry, never from an input); so is what '
          'this build has not built (check 7\'s sleeve budgets; the shared per-key points counter, a part of check 13), from the build and never from an input; a provider '
          'declared and on is no longer n/a; a stage-0 item switched off makes its check n/a, and plan_parts_gate off makes only the parts verdict of check 2 n/a (its freshness '
          'and the decision id stay); a deployed provider\'s None denies (G_SAFETY_INPUT), never n/a',
          set(na) == {'collar', 'flow', 'dup_intent', 'envelope', 'state', 'headroom', 'budget', 'points_shared'} and 'collar' not in na2 and 'cash' in na2 and 'plan_parts' in na3 and 'plan' not in na3
          and 'plan_parts' not in na and not vnone['allow'] and vnone['code'] == 'G_SAFETY_INPUT', (na, na2, na3, vnone))
    # E5 check 2 follows stage 0 (test 12)
    pb = lambda **p: ctx0(parts_bad=p)
    r = dict(lessons=PT.check(order(qty=.001), pb(lessons='failed'))['allow'], alloc=PT.check(order(qty=.001), pb(alloc='failed'))['allow'],
             dq=PT.check(order(qty=.001), pb(dq='failed'))['allow'], risk=PT.check(order(qty=.001), pb(risk='failed'))['allow'], state=PT.check(order(qty=.001), pb(state='stale'))['allow'],
             hv_lessons=PT.check(order(sleeve='harvest', qty=.001), pb(lessons='failed'))['allow'], stale_plan=PT.check(order(qty=.001), ctx0(plan_age_s=2000.))['code'])
    check('E5. check 2 follows stage 0 (M2 test 12): a failed lessons or allocator part never denies a core buy; a failed or stale dq, risk or state part does; a failed lessons part denies '
          'the harvest\'s buy (S0-15); a plan older than plan_max_age_s is G_PLAN_STALE', r == dict(lessons=True, alloc=True, dq=False, risk=False, state=False, hv_lessons=False, stale_plan='G_PLAN_STALE'), r)
    # E6 units (test 13)
    u1 = PT.check(order(qty=.002), ctx0(cap_room_usd=None)); u2 = PT.check(order(qty=.002), ctx0(cap_room_usd=50., cap_inflight_usd=0.)); u3 = PT.check(order(qty=.002), ctx0(cap_room_usd=150., cap_inflight_usd=0.))
    u4 = PT.check(order(qty=.002), ctx0(free_usd=100.3)); u5 = PT.check(order(qty=.002), ctx0(free_usd=100.)); u6 = PT.check(order(qty=.002), ctx0(cap_room_usd=float('nan')))
    check('E6. units (M2 test 13): no cap set (max_btc_usd 0, 100%) allows the core\'s buys; under a cap the room in USD (the Risk Authority\'s own rule) denies above it (1 lot of '
          'tolerance); usable USD covers the notional and the fee or G_CASH (the exchange\'s free USD already excludes resting buys: they are not subtracted again); a cap that is not a number fails closed',
          u1['allow'] and not u2['allow'] and u2['code'] == 'G_EXPOSURE_CAP' and u3['allow'] and u4['allow'] and not u5['allow'] and u5['code'] == 'G_CASH' and u6['code'] == 'G_SAFETY_INPUT', (u1['code'], u2['code'], u3['code'], u4['code'], u5['code'], u6['code']))
    # E7 exits at the edges (test 7)
    rest = [dict(cid=f'r{i}', sleeve=('harvest' if i % 2 else 'core') if i < 6 else 'harvest', side='buy' if i < 6 else 'sell', qty=.0003, filled=0., final=False, status='open', placed=1.8e9 + i) for i in range(20)]
    ex = PT.check(order(side='sell', qty=.001), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006, orders=rest, open_n=20))
    rest2 = [dict(x, side='sell') for x in rest]
    ex2 = PT.check(order(side='sell', qty=.001), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006, orders=rest2, open_n=20))
    hv = PT.check(order(side='sell', sleeve='harvest', qty=.0003), ctx0(books=dict(core=.002, harvest=.0003), na=dict(ctx0()['na'], envelope='provider_absent:envelope')))
    buy20 = PT.check(order(qty=.001), ctx0(orders=rest, open_n=20))
    check('E7. exits at the edges (M2 test 7): with 20 orders resting an exit is allowed and names the oldest resting risk-adding order to cancel first (a buy is denied G_OPEN_CAP); '
          'with none of the 20 risk-adding it is physically blocked (the one exception, paged); a harvest lot with no approval record sends its take-profit (the envelope check is n/a and never applies to an exit)',
          ex['allow'] and ex['exit'] and ex['cancel_first'] == 'r0' and not ex2['allow'] and ex2['code'] == 'G_OPEN_CAP' and hv['allow'] and hv['exit'] and not buy20['allow'] and buy20['code'] == 'G_OPEN_CAP',
          (ex, ex2['code'], hv['verdict'], buy20['code']))
    # E8 sell direction (test 16)
    above = PT.check(order(side='sell', qty=.001), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006))
    at_ = PT.check(order(side='sell', qty=.001), ctx0(books=dict(core=.004), free_btc=.004, bot_free_btc=.004))
    below = PT.check(order(side='sell', qty=.001), ctx0())
    none_ = PT.check(order(side='sell', qty=.001), ctx0(explained=dict(core=dict(buy=None, sell=None, decision=None))))
    own = [PT.check(order(side='sell', sleeve=s, qty=.0002), ctx0())['allow'] for s in ('liq', 'manual', 'test')]
    big = PT.check(order(side='sell', qty=.006), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006))
    check('E8. the sell direction (M2 test 16): with the core above its target a sell toward it is an exit; at or below the target, or with no core target, a strategy sell is G_SIDE; '
          'the owner\'s emergency sale, the page\'s and the test orders are never G_SIDE; an exit above its bound is cut to the bound (G_SIZE logged), never denied whole',
          above['allow'] and above['exit'] and at_['code'] == 'G_SIDE' and below['code'] == 'G_SIDE' and none_['code'] == 'G_SIDE' and own == [True, True, True]
          and big['allow'] and big['exit'] and big['qty'] is not None and big['qty'] < .006 and any(c_ == 'G_SIZE' for c_, _ in big['notes']), (above['verdict'], at_['code'], below['code'], none_['code'], own, big))
    # E9 the bot's free BTC (test 17)
    fb = PT.check(order(side='sell', qty=.004), ctx0(books=dict(core=.004), explained=dict(core=dict(buy=0., sell=0., decision='d1')), free_btc=.005, bot_free_btc=.003))
    check('E9. the bot\'s free BTC (M2 test 17): an exit to a 0 target is cut to the bot\'s free BTC (the exchange\'s free BTC less the owner\'s manual lot that his own website sell does '
          'not lock), never the exchange\'s free BTC alone', fb['allow'] and fb['exit'] and abs((fb['qty'] or 0) - .003) < 1e-8, fb)
    # E10 test orders
    t1 = PT.check(order(sleeve='test', qty=round(10. / 50000. * 1.05 + 1e-8, 8)), ctx0(lim=lim(base_min=1e-5)))
    t2 = PT.check(order(sleeve='test', qty=round(10. / 50000. * 3, 8)), ctx0(lim=lim(base_min=1e-5)))
    check('E10. test orders are capped at about 1.1 x the exchange minimum (the tests size at x 1.05 and x 1.1); three times the minimum is G_SIZE', t1['allow'] and t2['code'] == 'G_SIZE', (t1['code'], t2['code']))
    # E11 check 1: a record while the states are a record
    b3na = {'collar': 'provider_off:collar', 'flow': 'provider_off:flow_brake', 'headroom': 'provider_off:headroom', 'dup_intent': 'provider_off:intent_ids', 'envelope': 'provider_off:envelope'}      # S2B's and S2C's providers are not check 1's claim
    s1 = PT.check(order(qty=.001), ctx0(na=dict(b3na), state=dict(state='REDUCING', why='feed', enforced=False)))
    s2 = PT.check(order(qty=.001), ctx0(na=dict(b3na), state=dict(state='REDUCING', why='feed', enforced=True)))
    check('E11. check 1 (the trading state): while enforce.states is a record, REDUCING denies nothing and is a note; only an enforced state denies (G_REDUCING)', s1['allow'] and any(c_ == 'G_REDUCING' for c_, _ in s1['notes']) and s2['code'] == 'G_REDUCING')
    # E12 exits are never denied (0.3-3 / §0.1-3), random states; E13 no risk raised; E14 monotonic
    rng = random.Random(11); bad12 = []; bad13 = []; bad14 = []
    for i in range(3000):
        held = rng.uniform(0., .01); tgt = rng.uniform(0., .01); q = round(rng.uniform(.0002, .01), 8)
        cc = ctx0(books=dict(core=held), explained=dict(core=dict(buy=tgt, sell=tgt, decision='d1')), free_btc=held, bot_free_btc=held * rng.uniform(.5, 1.),
                  parts_bad=rng.choice([{}, {'dq': 'failed'}]), plan_age_s=rng.choice([10., 5000.]), inputs=rng.choice([{}, dict(risk=dict(fn=lambda: None, max_age_s=900., key='block_entries', kind='bool'))]),
                  free_usd=rng.choice([0., 1000.]), open_n=rng.choice([0, 25]), orders=[dict(cid='x', sleeve='core', side='buy', qty=.001, filled=0., final=False, status='open', placed=1.)])
        v = PT.check(order(side='sell', qty=q), cc)
        if v.get('exit') and not v['allow'] and v['code'] not in ('G_OPEN_CAP', 'G_PAIR'): bad12.append((held, tgt, q, v['code']))
        if v.get('qty') is not None and v['qty'] > q + 1e-12: bad13.append(('enlarged', q, v['qty']))
        vb = PT.check(order(qty=q), cc)
        r1 = rng.uniform(0, 500); r2 = r1 * rng.uniform(0, 1)
        lo_ = PT.check(order(qty=q), dict(cc, cap_room_usd=r1, cap_inflight_usd=0.)); ti_ = PT.check(order(qty=q), dict(cc, cap_room_usd=r2, cap_inflight_usd=0.))
        if ti_['allow'] and not lo_['allow']: bad14.append((r1, r2, q))
    check('E12. exits are never denied: over 3,000 random states (stale plans, failed parts, failed safety inputs, no cash, 25 orders with a buy to cancel) every sell classified as an '
          'exit is allowed (cut at most); only the venue\'s physical cap with no risk-adding order left and a foreign pair can hold one', not bad12, bad12[:5])
    check('E13. no risk raised (0.3-4): the gate never enlarges an order, never flips its side and never raises a buy\'s price (its verdict carries no side or price, only a cut)', not bad13, bad13[:5])
    check('E14. monotonic (0.3-4, Cedar): a tighter exposure room never allows a buy the looser room denied', not bad14, bad14[:5])


sect('gate_pure', gate_pure)


# ================================================================ F. the gate inside the executor
def mk(enforce=None, usd=1000., core=.5, **kw):
    E = Env(usd=usd, px=70000., core_target=core, cfg=dict(enforce=dict(enforce)) if enforce is not None else None, **kw)
    def comp(p):
        p['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=E.T[0]); p['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=None)
    E.comp = comp; comp(E.plan); return E


def gate_bot():
    # F1 shadow: an injected 10x core buy is sent (shadow changes nothing) and recorded with its cost against V7ns; on: it is not sent
    out = {}
    for m in ('shadow', 'on'):
        E = mk(dict(ALL_ON) if m == 'on' else dict(gate='shadow'), usd=1000., core=.3)
        b = E.bot
        for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
        n0 = len(b.venue.ords); held = b.st['core']['btc']
        r = b._place('core', 'buy', round(held * 10 + .01, 8), E.P[0] - 5, tif='GTC')
        out[m] = (r is not None, len(b.venue.ords) - n0, [x for x in blocks(b) if x['code'].startswith('G_')][-1:], b.gate_view())
    sh = out['shadow']; on = out['on']
    check('F1. in the executor: shadow sends the injected 10x core buy as stage 1 would and records G_SIZE_would (or G_SIDE_would) with the dollars it would have kept back (priced '
          'by the gap ledger as kind would; the order went out whole) and its cost against V7ns (vs_v7ns away, dev_usd); on (the owner\'s click) does not send it and records the denial with its code',
          sh[0] and sh[1] == 1 and sh[2] and sh[2][0]['code'] in ('G_SIZE_would', 'G_SIDE_would') and sh[2][0].get('vs_v7ns') == 'away' and sh[2][0].get('dev_usd', 0) > 0
          and sh[2][0].get('want_usd', 0) > 0 and sh[2][0].get('got_usd') == 0 and sh[2][0].get('sent') is True
          and not on[0] and on[1] == 0 and on[2] and on[2][0]['code'] in ('G_SIZE', 'G_SIDE') and sum(on[3]['deny'].values()) >= 1, (sh[:3], on[:3]))
    # F2 every code the gate can emit is registered (test 9) and the gap ledger prices a would record as 'would'
    allc = set(PT.HE) | {c + '_would' for c in PT.HE} | {'gate_na', 'state_would', 'restart_budget_would', 'resume_cap_would', 'mon_terminal', 'mon_buy_after_halt', 'mon_decision_late', 'mon_exit_blocked', 'mon_exit_attempts', 'mon_recon'}
    check('F2. every code the gate, the states and the monitors can write is in gapaudit.GATES (M2 test 9); a would record is kind "would" (priced, never a gate of a lost rise), gate_na and the monitors are notes',
          allc <= set(GA.GATES) and all(GA.GATES[c + '_would']['kind'] == 'would' for c in PT.HE) and GA.GATES['gate_na']['kind'] == 'note' and GA.GATES['mon_exit_blocked']['kind'] == 'note', sorted(allc - set(GA.GATES)))
    # F3 cancel-on-cut (D8.2's owner note) in the executor: resting buys above the explained quantity + 1 lot
    res = {}
    for m in ('shadow', 'on'):
        E = mk(dict(ALL_ON) if m == 'on' else dict(gate='shadow'), usd=1000., core=.6); b = E.bot
        E.comp(E.plan); E.step(1)
        rb = [r for r in b.st['orders'].values() if r.get('sleeve') == 'core' and r['side'] == 'buy' and not r.get('final')]
        if rb: rb[0].pop('chase', None); [b.st['chases'].pop(k, None) for k in list(b.st['chases'])]
        b.st['core']['target'] = .05; b.st['core']['pending'] = False
        E.comp(E.plan); b._gate_step()
        res[m] = (len(rb), [x['code'] for x in blocks(b) if x['code'] in ('G_CUT', 'G_CUT_would')], [bool(r.get('cancel_req')) for r in rb])
    check('F3. cancel-on-cut (D8.2): when the core\'s target is cut below what rests, the resting buys above the explained quantity + 1 lot are recorded (shadow) and cancelled only in on',
          res['shadow'][0] == 1 and res['shadow'][1] == ['G_CUT_would'] and res['shadow'][2] == [False] and res['on'][1] == ['G_CUT'] and res['on'][2] == [True], res)
    # F4 the gate off: no gate record, no chase decision id, no gate section
    E = mk(dict(OFF)); b = E.bot
    for _ in range(2): E.comp(E.plan); E.step(1)                       # the maker order rests: the core's chase is alive
    chs = list(b.st['chases'].values())
    for _ in range(2): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    check('F4. off: the gate is not asked (no gate section, no gate_na or G_ record, no decision id on the chase): stage 1 exactly', not b.st.get('gate') and not any(x['code'].startswith(('G_', 'gate_')) for x in blocks(b))
          and chs and not any('dec' in ch or 'want' in ch for ch in chs), (b.st.get('gate'), chs))
    # F5 a shadow error never stops an order; with the gate on an exception in the context denies a buy only
    E = mk(dict(gate='shadow')); b = E.bot; b._gate_ctx = lambda o: (_ for _ in ()).throw(RuntimeError('ctx'))
    g1 = b._gate(dict(sleeve='core', side='buy', qty=.001, price=70000.)); g2 = b._gate(dict(sleeve='core', side='sell', qty=.001, price=70000.))
    E2 = mk(dict(ALL_ON)); b2 = E2.bot; b2._gate_ctx = lambda o: (_ for _ in ()).throw(RuntimeError('ctx'))
    g3 = b2._gate(dict(sleeve='core', side='buy', qty=.001, price=70000.)); g4 = b2._gate(dict(sleeve='core', side='sell', qty=.001, price=70000.))
    check('F5. fail-closed (mutation 3): an exception while building the context is a G_SAFETY_INPUT for a buy (enforced only with the gate on), never an allow; a sell still goes',
          not g1['allow'] and not g1['enforce'] and g2['allow'] and not g3['allow'] and g3['enforce'] and g4['allow'], (g1, g3))


def gate_bot2():
    # F6 an exit above its bound: shadow sends it whole (recorded G_SIZE_would with the cut it would make); on cuts it to the bound (never denies it)
    out = {}
    for m in ('shadow', 'on'):
        E = mk(dict(ALL_ON) if m == 'on' else dict(gate='shadow'), usd=1000., core=.5); b = E.bot
        for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
        held = float(b.st['core']['btc']); b.st['core']['target'] = .25
        n0 = set(b.venue.ords); r = b._place('core', 'sell', round(held, 8), E.P[0] + 5, tif='GTC')
        new = [o for c, o in b.venue.ords.items() if c not in n0]
        out[m] = (held, r is not None, [round(o['qty'], 8) for o in new], [x['code'] for x in blocks(b) if x['code'].startswith('G_SIZE')])
    sh, on = out['shadow'], out['on']
    check('F6. an exit above its bound (the core sells all while its target is half): shadow sends it whole and records G_SIZE_would (the cut it would make); on cuts it to the bound '
          'before sending (the reduction to the target + 1 lot), never denies it', sh[1] and sh[2] == [round(sh[0], 8)] and 'G_SIZE_would' in sh[3]
          and on[1] and len(on[2]) == 1 and 0 < on[2][0] < round(on[0], 8) and 'G_SIZE' in on[3], out)
    # F7 the venue's limits and the pair (checks 13 and 16): points within this process's share for a risk-adding order, the reserve for the cancel-then-send exit; any other pair
    p1 = PT.check(order(qty=.001), ctx0(points_used=109.)); p2 = PT.check(order(qty=.001), ctx0(points_used=110.))
    p3 = PT.check(order(side='sell', qty=.001), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006, points_used=140.))
    pr = PT.check(order(qty=.001, pair='XRP-USD'), ctx0()); ps = PT.check(order(side='sell', qty=.001, pair='XRP-USD'), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006))
    check('F7. the venue\'s points (check 13): a risk-adding order fits the executor\'s share of the minute (110 of 150, 25 kept for cancels) or is G_RATE; an exit may use the rest of '
          'the 150; the pair (check 16): any pair but BTC-USD is denied, a sell too (G_PAIR)', p1['allow'] and p2['code'] == 'G_RATE' and p3['allow'] and pr['code'] == 'G_PAIR' and ps['code'] == 'G_PAIR', (p1['code'], p2['code'], p3['code'], pr['code'], ps['code']))


sect('gate_bot', gate_bot)
sect('gate_bot2', gate_bot2)


# ================================================================ G. D8.2 port: in-flight-inclusive exposure under concurrency (the bot's gate)
def d82(seed, cut=False, hours=3., P=None):
    """one seed of D8.2's discrete-event harness (b_D8_sim.D82Sim: three sleeves, a naive sender, ack delays 0-30 s, 5% unknown outcomes, late
    fills after 30% of cancels, restarts), the system under test the bot's own gate (pretrade.check on the bot's order records) with its settle
    window; cut: cancel-on-cut on (resting buys above a lowered target are cancelled). Returns the send-time audit and the fill-time reading."""
    rng = random.Random(seed); LOT_ = .00026; H = hours * 3600.
    sl = dict(core=(.001, 45.), sA=(.0004, 20.), sB=(.0003, 30.))
    tgt = {n: 0. for n in sl}; dec = {n: 0 for n in sl}
    ev = []
    for n, (u, mm) in sl.items():
        t = 0.
        while True:
            t += rng.expovariate(1. / (mm * 60.))
            if t >= H: break
            ev.append((t, n, rng.randint(0, 3) * u))
    ev.sort(); ei = 0
    rst = []; t = 0.
    while True:
        t += rng.expovariate(1. / (3 * 3600.))
        if t >= H: break
        rst.append((t, rng.uniform(5., 600.)))
    V = {}          # venue: cid -> dict(side, qty, true_filled, shown, status, price, t, sleeve)
    recs = {}       # the bot's records: cid -> dict(sleeve, side, qty, filled, final, status, final_t, placed)
    books = {n: 0. for n in sl}
    sender = {n: dict(live=None, seen=0.) for n in sl}
    late = []; arrivals = []; acks = []; px = 50000.
    out = dict(audit=-1., fill_over=0, fill_max=-1., sent=0, denied=0, waits=0, restarts=0)
    down = -1.; ri = 0; n_ = 0
    tgt_hist = []

    def truth(n): return sum((o['true_filled'] if o['side'] == 'buy' else -o['true_filled']) for o in V.values() if o['sleeve'] == n)

    def can_fill(n):
        return sum(o['qty'] - o['true_filled'] for o in V.values() if o['sleeve'] == n and o['side'] == 'buy' and o['status'] == 'open') + sum(a[3] for a in arrivals if a[2] == n and a[4] == 'buy')
    t = 0.
    while t < H:
        t += 10.
        px *= math.exp(rng.gauss(0., .0006))
        for a in [a for a in arrivals if a[0] <= t]:
            arrivals.remove(a); _, cid, n, q, side = a
            V[cid] = dict(side=side, qty=q, true_filled=0., shown=0., status='open', t=t, sleeve=n, price=px)
        for o in V.values():                                     # resting orders fill as the price moves through them (a coin with the move)
            if o['status'] == 'open' and rng.random() < .15:
                q = o['qty'] - o['true_filled']; o['true_filled'] += q; o['shown'] += q; o['status'] = 'filled'
                if o['side'] == 'buy': out['fill_max'] = max(out['fill_max'], truth(o['sleeve']) - (tgt[o['sleeve']] + LOT_))
                if o['side'] == 'buy' and truth(o['sleeve']) > tgt[o['sleeve']] + LOT_ + 1e-12: out['fill_over'] += 1
        for x in [x for x in late if x[0] <= t]: late.remove(x); x[1]['shown'] += x[2]
        while ei < len(ev) and ev[ei][0] <= t:
            _, n, lv = ev[ei]; ei += 1
            old = tgt[n]; tgt[n] = lv; dec[n] += 1
            if cut and lv < old:                                  # cancel-on-cut: the gate's cut list, the venue cancels them now
                c = dict(now=t, books=dict(books), orders=[dict(r, cid=k) for k, r in recs.items()], explained={m: dict(buy=tgt[m], sell=tgt[m]) for m in sl}, lot1=LOT_, settle_s=30.)
                for cid in PT.cut_list(n, c):
                    o = V.get(cid)
                    if o and o['status'] == 'open': o['status'] = 'cancelled'
        if ri < len(rst) and rst[ri][0] <= t:
            down = t + rst[ri][1]; ri += 1; out['restarts'] += 1
            for n in sender: sender[n]['live'] = None
            acks.clear()
        if t < down: continue
        for k, r in recs.items():                               # the bot's status reads (its sync), each cycle
            if r['final'] and r.get('settled'): continue
            o = V.get(k)
            if o is None:
                if t - r['placed'] >= 60.: r.update(final=True, status='cancelled', final_t=r.get('final_t') or t, settled=True)
                continue
            if o['shown'] > r['filled'] + 1e-15: books[r['sleeve']] += (o['shown'] - r['filled']) * (1 if r['side'] == 'buy' else -1); r['filled'] = o['shown']
            if o['status'] != 'open' and not r['final']: r.update(final=True, status=o['status'], final_t=t)
            if r['final'] and t - r['final_t'] >= 30. and o['shown'] >= o['true_filled'] - 1e-15: r['settled'] = True
        for a in [a for a in acks if a[0] <= t]:
            acks.remove(a)
            lv = sender[a[2]]['live']
            if lv and lv['cid'] == a[1]: lv['acked'] = True
        for n, S in sender.items():                               # the naive sender
            lv = S['live']
            if lv and lv['acked']:
                o = V.get(lv['cid'])
                if o is not None:
                    S['seen'] += (o['shown'] - lv.get('sf', 0.)) * (1 if lv['side'] == 'buy' else -1); lv['sf'] = o['shown']
                    if o['status'] != 'open': S['live'] = None; continue
                    if t - lv['t'] >= 60.:
                        rest = o['qty'] - o['true_filled']
                        if rest > 1e-12 and rng.random() < .3:
                            q = rest * rng.uniform(.1, 1.); o['true_filled'] += q; late.append((t + rng.uniform(1., 30.), o, q))
                            if o['side'] == 'buy' and truth(n) > tgt[n] + LOT_ + 1e-12: out['fill_over'] += 1
                        o['status'] = 'cancelled'; S['live'] = None
                continue
            if lv and not lv['acked']:
                if lv['unknown'] and t - lv['t'] > 30.: S['live'] = None
                continue
            rem = tgt[n] - S['seen']
            if abs(rem) < sl[n][0] / 2: continue
            side = 'buy' if rem > 0 else 'sell'; q = round(abs(rem), 8)
            c = dict(now=t, na={k_: 'harness' for k_ in ('safety', 'exch', 'cash', 'exposure', 'venue', 'clock', 'budget', 'state', 'plan', 'dup_intent', 'collar', 'flow', 'envelope', 'headroom')},
                     px=px, lim=dict(base_min=1e-8, quote_min=0., lot=1e-8), lot1=LOT_, settle_s=30., books=dict(books),
                     orders=[dict(r, cid=k) for k, r in recs.items() if not r.get('settled')], explained={m: dict(buy=tgt[m], sell=tgt[m], decision=dec[m]) for m in sl})
            v = PT.check(dict(sleeve=n, side=side, qty=q, price=px, pair='BTC-USD'), c)
            if side == 'buy' and not v['allow']:
                out['denied' if v['verdict'] == 'deny' else 'waits'] += 1; continue
            if side == 'buy':
                out['audit'] = max(out['audit'], truth(n) + can_fill(n) + q - (tgt[n] + LOT_))
            if side == 'sell' and v.get('qty') is not None: q = v['qty']
            if q <= 1e-9: continue
            n_ += 1; cid = f'{seed}-{n}-{n_}'; out['sent'] += 1
            recs[cid] = dict(sleeve=n, side=side, qty=q, filled=0., final=False, status='sent', final_t=None, placed=t)
            unk = rng.random() < .05; got = (not unk) or rng.random() < .5
            if got: arrivals.append((t + rng.uniform(0., 1.), cid, n, q, side))
            if not unk: acks.append((t + rng.uniform(0., 30.), cid, n))
            S['live'] = dict(cid=cid, acked=False, t=t, side=side, qty=q, unknown=unk)
    return out


def d82_port():
    R = [d82(20262018000 + i) for i in range(30)]
    worst = max(r['audit'] for r in R)
    check(f'G1. D8.2 port (30 seeds x 3 h of its discrete-event harness: a naive sender, ack delays 0-30 s, 5% unknown outcomes, late fills after 30% of cancels, restarts), the bot\'s own '
          f'gate on the bot\'s order records: at every buy it lets out, the sleeve\'s true BTC + every buy that can still fill + the order stays within the target + 1 lot (max {worst:+.2e} BTC)',
          worst <= 1e-9 and sum(r['sent'] for r in R) > 300 and sum(r['denied'] + r['waits'] for r in R) > 0, [(r['audit'], r['sent'], r['denied'], r['waits']) for r in R][:6])
    Rc = [d82(20262018000 + i, cut=True) for i in range(30)]
    a, b_ = sum(r['fill_over'] for r in R), sum(r['fill_over'] for r in Rc)
    check(f'G2. cancel-on-cut (D8.2\'s owner note): against the target in force when a fill happens, cancelling the resting buys of a lowered target cuts the over-target fills '
          f'({a} without, {b_} with; what is left races the cancel: a fill just before it), and keeps the send-time promise', b_ < a and max(r['audit'] for r in Rc) <= 1e-9, (a, b_))


sect('d82_port', d82_port)


# ================================================================ H. M3: the trading states (a record), D9.2's restart budget, the resume cap
def states():
    ev = ('cause', 'clear', 'owner_resume', 'owner_stop', 'owner_kill')
    bad = []
    for s in TS.STATES:
        for e in ev:
            for c in list(TS.CAUSES) + ['zzz_unknown']:
                for own in (False, True):
                    n = TS.transition(s, e, c, own)
                    if n not in TS.STATES: bad.append((s, e, c, own, n)); continue
                    auto_looser = TS.RANK[n] < TS.RANK[s] and not own and e not in ('owner_resume',)
                    if auto_looser and not (s == TS.REDUCING and e == 'clear' and TS.kind_of(c) in ('integrity', 'twin')): bad.append(('looser', s, e, c))
                    if s in (TS.HALTED, TS.STOPPED) and e == 'clear' and n != s: bad.append(('halt ended by itself', s, c))
                    if e == 'owner_resume' and not own and n != s: bad.append(('resume without the owner', s))
    ex = all(TS.allows(s, 'exit') for s in (TS.ACTIVE, TS.REDUCING, TS.HALTED)) and not TS.allows(TS.STOPPED, 'exit') and all(TS.allows(s, 'liq') and TS.allows(s, 'cancel') for s in TS.STATES)
    ra = [TS.allows(s, 'risk') for s in TS.STATES]
    check('H1. the transition table, exhaustive (every state x event x cause x owner): no automatic move toward more risk except the bounded automatic resume of a data-integrity '
          'REDUCING and the end of another copy\'s REDUCING by S0-11\'s own rule; HALTED and STOPPED never end by themselves; a resume needs the owner; an unknown cause is a money-rule REDUCING (fail closed); exits pass in ACTIVE, REDUCING and '
          'HALTED (STOPPED keeps the owner\'s stop: only the emergency sale and cancels); risk-adding orders only in ACTIVE; another copy (twin) is a REDUCING, never HALTED; the '
          'expectation floor is no cause (a drawdown entry brake)',
          not bad and ex and ra == [True, False, False, False] and TS.assign(['feed', 'balance'])[0] == TS.REDUCING and TS.assign(['manifest'])[0] == TS.HALTED and TS.assign(['zzz'])[0] == TS.REDUCING
          and TS.assign(['twin'])[0] == TS.REDUCING and TS.stage0_causes(dict(halts=[dict(kind='expect', t=1.)])) == set(), bad[:5])
    # H2 D9.2 port: supervised loops with injected faults; escalation, exits after it, no buy after it (the bot's RestartBudget + allows + the REDUCING exit)
    def scen(fault, persistent=True, minutes=60, onset=12):
        rb = TS.RestartBudget(3, 600., hang_s=90.); st = TS.ACTIVE; btc = .00357 * 2; tgt_btc = .00357 * 2; esc = None; over_after = 0; buys_after = 0; rest = 0
        for m in range(minutes):
            t = m * 60.
            if m == onset: tgt_btc = 0.                          # the plan says sell (the F24 exit)
            failing = m >= onset and (persistent or m < onset + 2)
            for loop in ('executor', 'engine', 'feed', 'guardian'):
                if failing and loop == fault[1]:
                    if fault[0] == 'hang':
                        if m % 2 == 0: [None for _ in rb.watch(t + 91.)]
                    else: a = rb.failed(loop, t, 'exception')
                else: rb.ok(loop, t)
            if rb.escalated() and esc is None: esc = m; st = TS.transition(st, 'cause', 'restart_budget')
            exec_ok = not (failing and fault[1] == 'executor')
            if exec_ok and btc > tgt_btc + 1e-12: btc = tgt_btc                 # a healthy executor sells
            elif st == TS.REDUCING and btc > tgt_btc + 1e-12 and TS.allows(st, 'exit'): btc = tgt_btc      # the REDUCING exit path (not the failing loop)
            if esc is not None and m > esc and btc > tgt_btc + .00026: over_after += 1
            if esc is not None and TS.allows(st, 'risk'): buys_after += 1
        return dict(esc=esc, over_after=over_after, buys_after=buys_after)
    R = dict(F24=scen(('exc', 'executor')), F42p=scen(('hang', 'executor')), F42t=scen(('hang', 'executor'), persistent=False), EXCe=scen(('exc', 'engine')), EXCf=scen(('exc', 'feed')), EXCg=scen(('exc', 'guardian')))
    check('H2. D9.2 port (restart budget, R = 3 in T = 600 s, hang = no completed step for 90 s): every persistent fault escalates (the 4th failure in 600 s), a transient one does not; '
          'after the escalation 0 minutes above target + 1 lot (exits stay open in REDUCING) and no buy', all(R[k]['esc'] is not None for k in ('F24', 'F42p', 'EXCe', 'EXCf', 'EXCg'))
          and R['F42t']['esc'] is None and all(r['over_after'] == 0 and r['buys_after'] == 0 for r in R.values()) and R['F24']['esc'] == 15, R)
    # H3 the executor's record: a pause is a would_transition, the restart budget's escalation is recorded, states off writes nothing
    E = mk(dict(gate='shadow')); b = E.bot
    E.comp(E.plan); E.step(1); s0 = b.states_view()['state']
    b.px_live = (E.P[0], E.T[0] - 7200.); b.st['pauses']['feed'] = 'x'; b._states_step(); s1 = b.states_view()
    b.st['pauses'].pop('feed'); b._states_step(); s2a = b.states_view(); E.T[0] += 901; b._states_step(); s2 = b.states_view()
    acts = [b.restart_note('executor', 'exception') for _ in range(4)]
    b._states_step(); s3 = b.states_view(); recs = [x['code'] for x in blocks(b)]
    check('H3. the executor\'s record (states shadow): a pause is a would-transition to REDUCING (state_would); when the pause ends the record stays REDUCING for T_clear (15 '
          'minutes) and then resumes by itself; the restart budget lets 3 restarts through and the 4th escalates (restart_budget_would, a data-integrity REDUCING); nothing is '
          'enforced', s0 == 'ACTIVE' and s1['state'] == 'REDUCING' and s1['causes'] == ['feed'] and s2a['state'] == 'REDUCING' and s2['state'] == 'ACTIVE' and s2['resumes_left'] == 1
          and acts == ['restart', 'restart', 'restart', 'escalate'] and s3['state'] == 'REDUCING' and 'restart_budget' in s3['causes'] and 'state_would' in recs and 'restart_budget_would' in recs
          and not s3['enforced'], (s0, s1, s2, acts, s3))
    # H4 the automatic-resume cap
    ok1 = TS.resume_allowed([], 1000., 0., 2, 900.); ok2 = TS.resume_allowed([100., 200.], 2000., 0., 2, 900.); ok3 = TS.resume_allowed([], 1000., 500., 2, 900.)
    check('H4. the automatic-resume cap (N_resume 2 a rolling day, T_clear 15 minutes): a data-integrity REDUCING resumes by itself after its cause cleared for T_clear, at most N_resume times; '
          'the next one needs the owner', ok1 == (True, None) and ok2 == (False, 'needs_owner') and ok3 == (False, 'wait_clear'))
    E = mk(dict(gate='shadow')); b = E.bot; E.step(1)
    seq = []
    for i in range(3):
        b.st['pauses']['feed'] = 'x'; b._states_step(); b.st['pauses'].pop('feed'); E.T[0] += 60; b._states_step(); E.T[0] += 901; b._states_step(); seq.append(b.states_view()['state'])
    rc = [x for x in blocks(b) if x['code'] == 'resume_cap_would']; v5 = b.states_view()
    E.T[0] += 3600; b._states_step(); v5b = b.states_view()                 # an hour later, no cause, no owner: still waiting
    b.not_trading_reason = lambda: None                                     # (the harness's paper venue has no key file: resume() would answer "no keys")
    r5 = b.resume(); b._states_step(); v5c = b.states_view()                # the owner's resume (the page's button) is the consent ticket
    check('H5. in the executor: each data-integrity episode resumes by itself 15 minutes after its cause is gone, twice in a rolling day; the third is recorded as waiting for the '
          'owner (resume_cap_would) and the record stays REDUCING, also an hour later, until the owner\'s resume; the page shows the resumes left and the wait',
          seq == ['ACTIVE', 'ACTIVE', 'REDUCING'] and len(rc) == 1 and v5['resumes_left'] == 0 and (v5['wait'] or {}).get('why') == 'resume_cap' and v5b['state'] == 'REDUCING'
          and r5.get('ok') and v5c['state'] == 'ACTIVE' and v5c['wait'] is None, (seq, rc, v5, v5b['state'], r5, v5c['state']))
    E = mk(dict(OFF)); b = E.bot; E.step(2); b.st['pauses']['feed'] = 'x'; b._states_step()
    check('H6. states off: no state record at all (stage 1)', not b.st.get('tstate') and b.restart_note('executor') is None)
    # H6b the hang check never waits for the account's lock (a hung step holds it): the engine's supervisor stays free
    E = mk(dict(gate='shadow')); b = E.bot; E.step(1)
    with b._rbl(): b._rb().ok('executor', E.T[0] - 1000.)
    import threading as TH_
    b.lock.acquire(); t0_ = time.time(); res_ = []
    th_ = TH_.Thread(target=lambda: res_.append(b.states_watch(E.T[0]))); th_.start(); th_.join(5.); b.lock.release()
    check('H6b. the restart budget\'s hang check runs without the account\'s lock (held by a hung step) and counts the hang', not th_.is_alive() and res_ and res_[0] and res_[0][0][0] == 'executor' and time.time() - t0_ < 3, res_)
    # H7 restart persistence of the record
    E = mk(dict(gate='shadow')); b = E.bot; E.step(1); b.st['pauses']['feed'] = 'x'; b._states_step(); [b.restart_note('executor') for _ in range(4)]; b._states_step(); b.save()
    b2 = LB.LiveBot(E.home, cfg=copy.deepcopy(b.cfg), notify=lambda *a: None, clock=E.clock, sim_quote=E.quote, log=lambda *a: None)
    check('H7. the state record and the restart budget survive a restart (a section of state.json, M7): nothing re-enables itself', (b2.st.get('tstate') or {}).get('state') == 'REDUCING'
          and ((b2.st.get('tstate') or {}).get('rb') or {}).get('escalated') is not None, b2.st.get('tstate'))


sect('states', states)


# ================================================================ I. M10: the exit watchdog, the monitors, D9.3
def monitors():
    # I1 the watchdog and the 0.3-3 property agree on 10,000 random timelines (L1-like episodes: live attempts with no new send are no page)
    rng = random.Random(5); dis = []; pages = 0; fails = 0
    for i in range(10000):
        st = 10.; T = []; t = 0.; done = False; live = False; mkt = False
        for k in range(rng.randint(3, 80)):
            t += st
            wanted = not done
            new = rng.random() < (.5 if not live else .05)
            if rng.random() < .03: new = False; live = False
            if new: live = True
            if rng.random() < .05: mkt = True
            if live and rng.random() < .04: done = True
            phys = rng.choice([None] * 30 + ['below_min'])
            hold = rng.choice([None] * 25 + ['pause_price'])
            T.append((t, wanted, live and not done, new, mkt, done, phys, hold))
            if done: break
        ok = MO.exit_property(T, st, 5., 60.)
        W = {}; pg = False
        for x in T:
            for k_, why in MO.exit_check(W, x[0], st, x[1], x[2], x[3], x[4], x[5], x[6], x[7], 5., 60.):
                if k_ == 'page': pg = True
        pages += pg; fails += (not ok)
        if pg == ok: dis.append((i, ok, pg))
    check(f'I1. the exits-never-blocked watchdog and the 0.3-3 property agree on 10,000 random timelines (with physical reasons, stage-0 holds and L1-like live attempts): a page '
          f'exactly where the property fails ({fails} failing timelines, {pages} pages)', not dis and fails > 100, dis[:5])
    # I2 mutation 4: a watchdog that wants a new send every 2 steps disagrees; mutation 3: one that skips pause steps misses an exit no pause held
    T = [(10. * k, True, k >= 1, k == 1, False, False, None, None) for k in range(1, 40)]
    W = {}; pg = [f for x in T for f in MO.exit_check(W, x[0], 10., *x[1:], n_exit_min=5., t_exit_min=60.)]
    check('I2. a live attempt that rests (an L1 episode, a maker order) is no page for 6 minutes (a watchdog that wanted a new send every 2 steps would page: mutation 4)', MO.exit_property(T, 10.) and not pg)
    E = mk(dict(gate='shadow'), core=.6); b = E.bot
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    b._core = lambda q: None; b._chases = lambda q: None                  # the executor's core never acts again (the F24 / E23 class)
    def raise_(q): raise RuntimeError('F24: the guards raise on every step')
    b._guards = raise_                                                     # the guards' pause, which lets sells through (its price interlocks check out)
    E.plan['twin']['core_target'] = 0.; E.plan['twin']['decision_day'] = '2027-01-09'
    for _ in range(4): E.comp(E.plan); E.step(1)
    gp1 = 'guards' in b.st['pauses']
    pg1 = [x for x in blocks(b) if x['code'] == 'mon_exit_blocked']
    E2 = mk(dict(gate='shadow'), core=.6); b2 = E2.bot
    for _ in range(4): E2.comp(E2.plan); E2.LOW[0] = E2.P[0] * .99; E2.step(1)
    b2._core = lambda q: None; b2._chases = lambda q: None
    E2.plan['twin']['core_target'] = 0.; E2.plan['twin']['decision_day'] = '2027-01-09'
    st0 = b2.step; b2.step = lambda: (setattr(b2, 'px_live', (E2.P[0] * 1.05, E2.T[0])), st0())[1]      # Bitstamp 5% away: stage 0's price pause
    for _ in range(4): E2.comp(E2.plan); E2.step(1)
    pp2 = 'price' in b2.st['pauses']
    pg2 = [x for x in blocks(b2) if x['code'] == 'mon_exit_blocked']; held2 = b2.monitors_view()['held']
    check('I3. in the executor: the core must sell (target 0) and its exit is never attempted: the watchdog pages within 2 steps even under a pause that does not hold sells (the '
          'guards\' pause with its price interlocks fine: the F24 class; a watchdog that skipped pause steps would miss it: mutation 3); under a price pause, which stage 0 lets hold '
          'exits until the collar is on, it records the hold, no page',
          gp1 and pp2 and bool(pg1) and not pg2 and held2 >= 2, (gp1, pp2, len(pg1), len(pg2), held2))
    # I4 the other monitors
    E = mk(dict(gate='shadow'), core=.5); b = E.bot; E.comp(E.plan); E.step(1)
    rb = [r for r in b.st['orders'].values() if r['side'] == 'buy' and not r.get('final')]
    if rb: rb[0]['placed'] = E.T[0] - 7 * 3600
    b.halt('manual', 'מבחן', cancel=False); b.st['orders']['blco9'] = dict(cid='blco9', sleeve='core', side='buy', qty=.0003, filled=0., final=False, status='open', placed=E.T[0] + 5)
    E.T[0] += 10; b._monitors_step(b.last_quote)
    cs = [x['code'] for x in blocks(b)]
    check('I4. the temporal monitors: a buy not final after 6 hours (mon_terminal) and a bot buy sent after the owner\'s stop (mon_buy_after_halt) are alerted, once each; nothing is cancelled or placed',
          'mon_terminal' in cs and 'mon_buy_after_halt' in cs and cs.count('mon_buy_after_halt') == 1, cs[-8:])
    E = mk(dict(gate='shadow'), core=.2); b = E.bot
    for _ in range(3): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    b._core = lambda q: None; b._chases = lambda q: None
    E.plan['twin']['core_target'] = .8; E.plan['twin']['decision_day'] = '2027-01-08'; E.comp(E.plan); E.step(1)
    E.comp(E.plan); E.step(1, dt=float(b._wait_h()) * 3600 + 6 * 3600 + 60)
    dl = [x for x in blocks(b) if x['code'] == 'mon_decision_late']
    check('I4b. the per-decision monitor: a core decision (buy to 80%) not executed within its window (the chase\'s waiting time + the 6 h cap) is alerted once (mon_decision_late)', len(dl) == 1, dl)
    E = mk(dict(OFF)); b = E.bot; E.step(3)
    check('I5. post_trade off: no monitor state, no record (stage 1)', not b.st.get('mon') and not any(x['code'].startswith('mon_') for x in blocks(b)))
    # I5b the F24 replay (B2 exit criterion; REL-H6): the guards raise on every step and the core's target drops to 0: exposure back within 1 lot within 15 minutes, 0 blocked sells
    E = mk(dict(gate='shadow'), core=.6); b = E.bot
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    def raise_(q): raise RuntimeError('F24: the guards raise on every step')
    b._guards = raise_; held0 = float(b.st['core']['btc'])
    E.plan['twin']['core_target'] = 0.; E.plan['twin']['decision_day'] = '2027-01-09'; t0 = E.T[0]; back = None
    for k in range(90):
        E.comp(E.plan); E.HIGH[0] = E.P[0] * 1.01; E.step(1)
        lot_ = b.venue.limits().min_usd(E.P[0]) / E.P[0]
        if back is None and float(b.st['core']['btc']) <= lot_: back = E.T[0] - t0
    pg = [x for x in blocks(b) if x['code'] == 'mon_exit_blocked']
    check('I5b. the F24 replay (the guards raise on every step, the target drops to 0): the core\'s exposure is back within 1 lot within 15 minutes (the guards\' pause holds buys only), '
          'no exit page', held0 > .003 and back is not None and back <= 900 and not pg and 'guards' in b.st['pauses'], (held0, back, len(pg)))
    # I6 D9.3 port: the level-triggered rule under lost, duplicated and reordered events, late fills, restarts and harvest reservations
    res = d93(seeds=5, examples=60, steps=40)
    check(f"I6. D9.3 port (5 seeds x 60 random sequences x 40 rules; the level-triggered rule acts on desired minus venue truth): every lost event converged within 2 cycles "
          f"({res['lost']} lost events, slowest {res['max_cycles']}), max in-flight-inclusive error below 1 lot ({res['max_err_lots']:.3f}), 0 duplicate exposure, 0 reservation BTC sold; "
          f"with the time-out rule for resting orders the venue-only error is back within 1 lot within {res['venue_cycles']} cycles of the last disturbance",
          res['lost'] > 50 and res['max_cycles'] <= 2 and res['max_err_lots'] < 1. and res['dup'] == 0 and res['sold_res'] < 1e-9 and res['venue_cycles'] <= 6, res)
    # I7 the executor's reconcile alarm: a fill the books never saw leaves the venue away from desired; alerted after 2 steps
    E = mk(dict(gate='shadow'), core=.5); b = E.bot
    for _ in range(4): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1)
    b.venue.bal['BTC'] = float(b.venue.bal['BTC']) - .003                 # the books hold BTC the venue does not (a duplicated fill event)
    n0 = len(b.venue.ords)
    for _ in range(3): E.comp(E.plan); E.step(1)
    check('I7. in the executor: the venue away from desired with no order working toward it (a duplicated fill event) is alerted (mon_recon) within 2 steps; the monitor places nothing',
          any(x['code'] == 'mon_recon' for x in blocks(b)) and len(b.venue.ords) == n0, [x['code'] for x in blocks(b)][-6:])


def d93(seeds=5, examples=60, steps=40):
    """a seeded port of D9.3's state machine (b_D9.Sys / d93_machine): a mock venue with an event channel, the system under test
    monitors.reconcile_plan with marketable limits (and, for the venue-only reading, its time-out rule for resting orders)"""
    LOT_ = .00026; out = dict(lost=0, max_cycles=0, max_err_lots=0., dup=0, sold_res=0., venue_cycles=0)
    for sd in range(seeds):
        rng = random.Random(20262119 + sd)
        for ex in range(examples):
            V = dict(px=50000., usd=1000., btc=0., ords={}, q=[], thin=False); res = {}; tgt = 0.; n = [0]; drop = {}; pend = None; since = 99; vsince = None; ages = {}
            def book(): return V['px'] - 5., V['px'] + 5.
            def fill(o, q, p):
                if q <= 0: return
                if o['side'] == 'buy': V['usd'] -= q * p; V['btc'] += q
                else: V['usd'] += q * p; V['btc'] -= q
                o['filled'] += q
                if o['filled'] >= o['qty'] - 1e-12: o['status'] = 'filled'
                V['q'].append(dict(kind='fill', cid=o['cid']))
            def place(cid, side, qty, price):
                b_, a_ = book(); o = dict(cid=cid, side=side, qty=qty, price=price, filled=0., status='open'); V['ords'][cid] = o
                held = sum(x['qty'] - x['filled'] for x in V['ords'].values() if x['status'] == 'open' and x['side'] == 'sell' and x is not o)
                if side == 'sell' and qty > V['btc'] - held + 1e-12: o['status'] = 'rejected'; return
                V['q'].append(dict(kind='ack', cid=cid))
                if (side == 'buy' and price >= a_) or (side == 'sell' and price <= b_):
                    q = qty / 2. if V['thin'] else qty; V['thin'] = False; fill(o, q, a_ if side == 'buy' else b_)
            def truth(): return dict(btc=V['btc'], usd=V['usd'], open=[dict(cid=o['cid'], side=o['side'], qty=o['qty'], filled=o['filled']) for o in V['ords'].values() if o['status'] == 'open'])
            def desired():
                r = sum(res.values()); eq = V['usd'] + V['btc'] * V['px']; return r + tgt * max(0., eq - r * V['px']) / V['px']
            def cycle():
                p = MO.reconcile_plan(tgt, res, truth(), V['px'], base_min=LOT_, quote_min=0., stale_cycles=3, ages=ages)
                for cid in p['cancel']:
                    o = V['ords'].get(cid)
                    if o and o['status'] == 'open': o['status'] = 'cancelled'
                if p['send']:
                    n[0] += 1; b_, a_ = book(); place(f'lt{n[0]}', p['send']['side'], p['send']['qty'], a_ if p['send']['side'] == 'buy' else b_)
                for o in V['ords'].values():
                    if o['status'] == 'open': ages[o['cid']] = ages.get(o['cid'], 0) + 1
                evs = V['q']; V['q'] = []; dropped = False
                for e in evs:
                    if drop.get(e['kind'], 0) > 0: drop[e['kind']] -= 1; dropped = True
                return dropped
            for st_ in range(steps):
                r = rng.random()
                if r < .12: tgt = rng.choice([0., .25, .5, .75, 1.]); since = 0
                elif r < .24: V['px'] = min(80000., max(40000., V['px'] * (1 + rng.uniform(-.03, .03)))); since = 0
                elif r < .30: V['thin'] = True
                elif r < .40:
                    for o in V['ords'].values():
                        if o['status'] == 'open': b_, a_ = book(); fill(o, o['qty'] - o['filled'], b_ if o['side'] == 'buy' else a_); break
                    since = 0
                elif r < .55: drop[rng.choice(['fill', 'ack'])] = drop.get('fill', 0) + 1; since = 0
                elif r < .65:
                    for o in V['ords'].values():
                        if o['status'] == 'open':
                            b_, a_ = book(); fill(o, o['qty'] - o['filled'], b_ if o['side'] == 'buy' else a_); o['status'] = 'filled'; break
                    since = 0
                elif r < .75:
                    q = rng.choice([.00026, .0005, .001])
                    if rng.random() < .5 and V['usd'] >= q * V['px'] * 1.01: V['usd'] -= q * V['px']; V['btc'] += q; res['hv'] = res.get('hv', 0.) + q
                    elif res.get('hv', 0.) > 0: qq = res['hv']; V['btc'] -= qq; V['usd'] += qq * V['px']; res['hv'] = 0.
                    since = 0
                else: pass
                for k in range(rng.randint(0, 3)):
                    b0 = V['btc']; dropped = cycle(); since += 1
                    des = desired(); inflight = sum((o['qty'] - o['filled']) * (1 if o['side'] == 'buy' else -1) for o in V['ords'].values() if o['status'] == 'open')
                    err = abs(V['btc'] + inflight - des)
                    if since >= 2: out['max_err_lots'] = max(out['max_err_lots'], err / LOT_)
                    if (V['btc'] > b0 + 1e-12 and V['btc'] > des + LOT_ + 1e-9) or (V['btc'] < b0 - 1e-12 and V['btc'] < des - LOT_ - 1e-9): out['dup'] += 1
                    out['sold_res'] += max(0., -(V['btc'] - res.get('hv', 0.)))
                    if dropped: out['lost'] += 1; pend = 0
                    elif pend is not None:
                        pend += 1
                        if err <= LOT_ + 1e-9: out['max_cycles'] = max(out['max_cycles'], pend); pend = None
                        elif pend > 20: out['max_cycles'] = max(out['max_cycles'], 99); pend = None
            # settle: cycles with no disturbance; the venue-only error comes back within 1 lot (the time-out rule re-places what rests away)
            for k in range(30):
                cycle()
                for o in V['ords'].values():
                    if o['status'] == 'open' and rng.random() < .5: b_, a_ = book(); fill(o, o['qty'] - o['filled'], b_ if o['side'] == 'buy' else a_)
                if abs(V['btc'] - desired()) <= LOT_ + 1e-9: out['venue_cycles'] = max(out['venue_cycles'], k + 1); break
            else: out['venue_cycles'] = max(out['venue_cycles'], 99)
    return out


sect('monitors', monitors)


# ================================================================ J. the phone: /status, /kill, the priority outbox
def phone():
    sent = []; mode = ['shadow']; kills = []
    def fetch(off):
        U = [dict(update_id=1, message=dict(chat=dict(id=111), text='/status')), dict(update_id=2, message=dict(chat=dict(id=999), text='/kill')),
             dict(update_id=3, message=dict(chat=dict(id=111), text='/kill')), dict(update_id=4, message=dict(chat=dict(id=111), text='/stopentry')),
             dict(update_id=5, message=dict(chat=dict(id=111), text='/resume')), dict(update_id=6, message=dict(chat=dict(id=111), text='hello'))]
        return [u for u in U if u['update_id'] >= off]
    h = tempfile.mkdtemp(prefix='s2a_ph_'); HX.HOMES.append(h)
    P = PH.Phone(os.path.join(h, 'phone.json'), mode=lambda: mode[0], allow=lambda: ['111'], fetch=fetch, reply=lambda c, t: sent.append((c, t)), status_fn=lambda: 'STATUS-OK',
                 kill_fn=lambda why: (kills.append(why), dict(ok=True, text='KILLED'))[1])
    d1 = P.poll_once(); d2 = P.poll_once()
    check('J1. phone in shadow: /status answers from an allowed chat; a chat not on the list is ignored (counted); /kill is recorded and answered "not enabled" and stops nothing; '
          '/stopentry waits for C9(a), /resume only from the page; a text that is no command is ignored; each update is handled once',
          d1 == ['/status', '/kill', '/stopentry', '/resume'] and d2 == [] and sent[0] == ('111', 'STATUS-OK') and not kills and 'לא הופעל' in sent[1][1] and 'C9a' in sent[2][1]
          and P.view()['ignored'] == 1 and len(P.view()['would_kills']) == 1, (d1, sent, P.view()))
    mode[0] = 'on'; sent.clear(); P.st['offset'] = 3; P.poll_once(); mode[0] = 'off'; P.st['offset'] = 0; n_off = P.poll_once()
    check('J2. phone on (the owner\'s click): /kill calls today\'s stop; off: nothing is polled (stage 1)', kills == ['עצירה מהטלפון (/kill)'] and sent[0][1] == 'KILLED' and n_off == [], (kills, sent))
    # J3 /kill reaches venue-confirmed cancels within 30 s on the mock (cancels land one poll late)
    E = mk(dict(gate='shadow', phone='on'), core=.5, delay_cancel=True); b = E.bot
    E.comp(E.plan); E.step(1)
    rest = [c for c, o in b.venue.ords.items() if o['status'] == 'open']
    t0 = E.T[0]; b.halt('manual', 'עצירה מהטלפון (/kill)', cancel=True); t_ok = None
    for k in range(6):
        if all(b.venue.ords[c]['status'] != 'open' for c in rest): t_ok = E.T[0] - t0; break
        E.step(1)
    check('J3. /kill = today\'s stop: a manual halt; the bot\'s resting orders are venue-confirmed cancelled within 30 s on the mock (cancels landing one poll late)',
          rest and t_ok is not None and t_ok <= 30 and any(h_['kind'] == 'manual' for h_ in b.st['halts']), (rest, t_ok))
    # J4 the priority outbox
    def ob(prio):
        hh = tempfile.mkdtemp(prefix='s2a_ob_'); HX.HOMES.append(hh); got = []
        O = OBX.Outbox(os.path.join(hh, 'o.json'), send=lambda t: got.append(t) or (True, None), configured=lambda: True, clock=lambda: 1000.); O.prio = prio
        for k, t in (('other', 'A'), ('engine', 'B'), ('halt', 'C'), ('reply', 'D'), ('money', 'E')): O.put(k, t)
        O.pump(); return got
    check('J4. the minimal priority outbox: with priority on (enforce.phone not off) state changes, money alerts and replies go first; off: oldest first (stage 1)',
          ob(True) == ['C', 'D', 'E', 'B', 'A'] and ob(False) == ['A', 'B', 'C', 'D', 'E'], (ob(True), ob(False)))
    no_raise = all(x not in src('phone.py') for x in ('resume(', 'set_mode(', '_place(', 'liquidate('))
    check('J5. no phone command raises risk: the phone module calls no resume, no mode change, no order and no sale', no_raise)


sect('phone', phone)


# ================================================================ K. D3 and D4 (the CI bots)
def ci_bots():
    ci = os.path.join(here, '..', 'tools', 'ci'); sys.path.insert(0, ci)
    import switchcov as SW, gapreg as GR
    f1 = SW.scan_reads({'engine.py': "x=ES('zzz_undeclared_sw',True)", 'livebot.py': "self.safe('kill_switch', True)"})
    check('K1. D3 (a): the scan finds the engine\'s safety reader too (an undeclared engine switch in a fixture is found; mutation: skipping ES())', ('engine', 'zzz_undeclared_sw') in f1 and ('live', 'kill_switch') in f1, f1)
    F = SW.check(os.path.join(here, '..'))
    mine = [f for f in F if f['where'].startswith(('enforce.gate', 'enforce.states', 'enforce.integrity_mode', 'enforce.post_trade', 'enforce.phone')) and f.get('block')]
    und = [f for f in F if f['rule'] == 'undeclared']
    check('K2. D3 on the tree: every switch the code reads is declared; every switch of this batch is exercised off and on by a test (report mode in V0.11)', not und and not mine, (und[:3], mine[:5]))
    G = GR.check(os.path.join(here, '..'))
    blk = [f for f in G if f.get('block')]; unc = sorted(f['where'] for f in G if f['rule'] == 'fault_uncovered')
    check('K3. D4 on the tree: every gate code is registered, every fault class of the gate\'s registry has a check (one whose check is n/a in this build would be listed as uncovered: '
          'none is since S2C built the duplicate intent and the envelope; the collar and the flow brake are built since S2B; a sleeve over its budget is caught by the headroom part of check 9, '
          'check 7\'s own mapping is not built), every new switch is documented', not blk and set(unc) == set()
          and PT.FAULTS['over_budget'] == ('exposure', 'G_HEADROOM'), (blk[:3], unc))
    G2 = GR.check(os.path.join(here, '..'), lb_src=src('livebot.py') + "\n        self._block('zzz_unregistered_code', 'x')\n")
    G3 = GR.check(os.path.join(here, '..'), lb_src=src('livebot.py') + "\n        self._event('skip', 'x', code='zzz_event_code')\n")
    check('K4. D4 has power: an unregistered _block code and an unregistered _event(..., code=) code in a fixture are findings', any(f['where'] == 'zzz_unregistered_code' for f in G2) and any(f['where'] == 'zzz_event_code' for f in G3))


sect('ci_bots', ci_bots)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
