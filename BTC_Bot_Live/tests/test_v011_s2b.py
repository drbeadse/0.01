"""V0.11 stage 2, batch S2B (recommendations Part A, batch B3: price, flow and headroom).
M4   the dual-band collar as D10.4 arm C (app/refprice.py: the three-source reference of O7 with each source's own staleness, the bands from the
     prior hours, the velocity hold; pretrade.collar: check 11, one-sided), the Bitstamp-alone variant logged beside it, enforce.collar = shadow
     (the live 2% price pause stays as it is), and the D13.2 jump sentinel (enforce.sentinel = shadow, records only, z > 11.5).
X4   the venue ladder (app/venuewatch.py): L1a/L1b/L1c (they feed M4) and L2a online in the executor, every gap against both references with
     the same sign, L2b/L2c/L3 in the engine's hourly watch, the L2 buy freeze as a would-record (enforce.venue_freeze = shadow), and the fee
     watchdog L2d (an alert, never an order change).
M5   the flow brake (D9.6, pretrade.FlowBrake), conservation per intent (D8.3, pretrade.flow / counted / k_children) and the day's turnover cap,
     enforce.flow_brake = shadow; exit attempts feed none of them.
M6   the headroom per sleeve (D8.6, pretrade.headroom in check 9) and the guardian's independent audit from its own exchange reader
     (guardian.audit / audit_one), enforce.headroom = shadow; the automatic-resume cap is M3's (tradestate.resume_allowed).
Off- and shadow-equivalence: tests/s2b_scen.py's afternoon (a frozen CEX.IO quote while Bitstamp falls, a CEX.IO-only spike, a real jump, CEX.IO
60 bp under both references while the core sells, a stale plan, a balance mismatch, a manual order, the emergency sale) and its variants (the
M5 cascade, a quiet day) give the orders, books and halts of tests/fixtures/s2b_equiv.json (recorded on the code at this batch's start) with B3
off (no record at all), at its defaults (shadow: records only) and with every gate check on (B3's own switches in shadow), under halt_mode warn,
entry and stop; the 2025-10-10 crash replay too when the bot's minute store is there. The ports of the research's injected-fault tests
(tests/s2b_ports.py: D10.4, D8.3, D9.6, D8.6 and the VEN Q5 counts) run on the store when it is there and on seeded synthetic minutes always.
The fix round's own checks are in tests/test_v011_s2b_fix.py. Stored rows dated 2025-12-09 or later are read by D4 only (the ladder's counts on
the 801 stored days); every other check on stored data ends at 2025-12-08 or earlier.
Throwaway folders, the in-process paper venue and fake exchange readers only: no internet, no keys, no real orders."""
import os, sys, json, time, copy, math, random, re, shutil, tempfile, traceback, collections
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, gapaudit as GA, policy as PL, cexapi as CX, pretrade as PT, tradestate as TS, guardian as GD
try: import refprice as RF
except ImportError: RF = None
try: import venuewatch as VW
except ImportError: VW = None
import s2b_scen as SC, s2b_ports as SP, s2a_replay as RP

B3 = ('collar', 'flow_brake', 'headroom', 'venue', 'venue_freeze', 'sentinel')
B3_OFF = {'collar': 'off', 'flow_brake': 'off', 'headroom': 'off', 'venue': 'off', 'venue_freeze': 'off', 'sentinel': 'off',
          'envelope': 'off', 'intent_ids': 'off', 'order_fsm': 'off', 'sleeve_ctl': 'off', 'harm': 'off'}      # V0.11 S2C (B4): its records are measured in tests/test_v011_s2c.py (these plans carry no envelope)
B3_SHADOW = {'collar': 'shadow', 'flow_brake': 'shadow', 'headroom': 'shadow', 'venue': 'on', 'venue_freeze': 'shadow', 'sentinel': 'shadow'}
CH = ('state', 'plan', 'safety', 'exch', 'side_size', 'inflight', 'budget', 'cash', 'exposure', 'dup_intent', 'collar', 'flow', 'venue', 'clock', 'envelope', 'pair')
# every check of the gate on, B3's own switches at their defaults (shadow): a B3 code is enforced only when its mechanism's switch is 'on' too
ALL_ON = {'gate': 'on', **{'gate.' + c: 'on' for c in CH}}
# every mechanism at the strongest value the registry allows in this build (0.3-7): the collar on; the flow brake, the headroom and the L2 freeze
# act through the enforced trading states (C9a), so 'on' is reserved for them and they stay in shadow
EVERY_ON = dict(ALL_ON, collar='on', flow_brake='shadow', headroom='shadow', venue='on', venue_freeze='shadow', sentinel='shadow')
FIX = json.load(open(os.path.join(here, 'fixtures', 's2b_equiv.json'), encoding='utf-8'))
B3_CODES = ('collar_bs_would', 'collar_weak_would', 'collar_jump', 'venue_na', 'venue_l1a', 'venue_l1b', 'venue_l1c', 'venue_l2a', 'venue_l2', 'venue_l2d', 'venue_freeze_would', 'sentinel_glitch',
            'sentinel_jump', 'sentinel_na', 'flow_brake_would', 'turnover_would', 'kill_exits_would')
B3_GATE = ('G_COLLAR_TOUCH', 'G_COLLAR_REF', 'G_VELOCITY', 'G_STALE_QUOTE', 'G_FLOW', 'G_CONSERVATION', 'G_HEADROOM')
VT = math.log1p(.02)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


def codes(b): return collections.Counter(x.get('code') for x in blocks(b))


def b3_records(b): return {c: n for c, n in codes(b).items() if c in B3_CODES or str(c).split('_would')[0] in B3_GATE}


def cctx(bid=70000., ask=70001., ref=None, w1=math.log1p(.003), w2=math.log1p(.004), vel_ref=0., vel_mid=0., cool=None, l1=None, ref_bs=None, w2_bs=None, now=1.8e9, ok=True):
    """a collar context as refprice.context gives it"""
    mid = (bid + ask) / 2.
    return dict(ok=ok, why=None if ok else 'test', bid=bid, ask=ask, mid=mid, ref=ref or mid, w1=w1, w2=w2, vel_ref=vel_ref, vel_mid=vel_mid, vel_thr=VT, cool_until=cool,
                l1=l1 or {}, ref_bs=ref_bs, w2_bs=w2_bs, tick=.1, now=now)


def lim(): return dict(base_min=LB.Limits(None).base_min, quote_min=10., lot=1e-8)


def ctx0(**kw):
    """a clean gate context (S2A's), with B3's providers present: the collar, the flow and the headroom contexts clean"""
    c = dict(now=1.8e9, na={'dup_intent': 'provider_absent:intent_ids', 'envelope': 'provider_absent:envelope', 'clock': 'paper_venue'},
             px=70000., lim=lim(), lot1=PT.min_qty(70000., lim()), fee=.0025, settle_s=30., plan_age_s=10., plan_max_age_s=900., parts_bad={},
             books=dict(core=.002, harvest=0., bid=0., swing=0., lab=0., manual=0.), orders=[], explained=dict(core=dict(buy=.004, sell=.004, decision='d1')),
             enabled=dict(core=True, bid=False, swing=False, lab=False, harvest=True), free_usd=1000., free_btc=.002, bot_free_btc=.002, open_n=0, inputs={},
             collar=cctx(), flow=dict(tripped=None, turnover={}), headroom=dict(caps={}, of={}, lot_usd=10.))
    c.update(kw); return c


def order(side='buy', qty=.001, sleeve='core', price=70000., **kw):
    o = dict(sleeve=sleeve, side=side, qty=qty, price=price, otype='Limit', tif='GTC', pair='BTC-USD', decision='d1'); o.update(kw); return o


def mk(enforce=None, usd=1000., core=.5, **kw):
    E = Env(usd=usd, px=70000., core_target=core, cfg=dict(enforce=dict(enforce)) if enforce is not None else None, **kw)
    def comp(p, cap=None):
        p['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=E.T[0]); p['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=cap)
    E.comp = comp; comp(E.plan); return E


def feed(R, t0, n, mid_fn, bs_fn=None, bn_fn=None, spread=1.2e-4, ratio=1.0003):
    """n minutes of two samples each into a refprice state: the CEX.IO mid mid_fn(i), Bitstamp bs_fn(i) (default the mid), Binance bn_fn(i)
    (default the mid / ratio, as quoted in USDT); returns the completed minute rows"""
    rows = []
    for i in range(n):
        for k in (1, 31):
            t = t0 + i * 60 + k; m = mid_fn(i); h = m * spread / 2.
            bs = bs_fn(i) if bs_fn else m; bn = bn_fn(i) if bn_fn else m / ratio
            rows += RF.feed(R, t, round(m - h, 2), round(m + h, 2), bs=(bs, t), bn=(bn, t))
    return rows


def mrow(em, b, a, bs=None, bn=None, flat=True):
    """a completed minute row (refprice's shape): flat = open = high = low = close"""
    return dict(em=em, bo=b, bh=b, bl=b, bc=b, ao=a, ah=a, al=a, ac=a, bs=bs, bn=bn)


T0 = 1_800_000_000 // 3600 * 3600          # an hour start


def known_hours(E):
    """the eight hours before the scenario in the executor's ladder, as a running bot has them: L1a and L1b compare CEX.IO with Binance in dollars, whose
    ratio needs six"""
    L = VW.fresh(); hr = int(E.T[0] // 3600); L['hours'] = [[hr - k, 1. / 1.0003, 0., 0., 1.2] for k in range(8, 0, -1)]; E.bot.st['venue_l'] = L


# ================================================================ A. the switches, the registry, the docs
def switches():
    R = PL.registry(); cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); en = cx.get('enforce') or {}; dv = cx.get('_doc_V0.11') or {}
    want = dict(collar=('shadow', True, ('off', 'shadow', 'on')), flow_brake=('shadow', True, ('off', 'shadow', 'on')), headroom=('shadow', True, ('off', 'shadow', 'on')),
                venue=('on', False, ('off', 'on')), venue_freeze=('shadow', True, ('off', 'shadow', 'on')), sentinel=('shadow', False, ('off', 'shadow')))
    bad = [k for k, (d, dn, vs) in want.items() if not R.get('enforce.' + k) or R['enforce.' + k]['default'] != d or bool(R['enforce.' + k]['deny']) != dn or tuple(R['enforce.' + k]['values']) != vs]
    check('A1. the B3 enforce keys are declared (collar, flow_brake, headroom and venue_freeze can deny or hold an entry when on, so they default to shadow; the venue ladder\'s '
          'alerts and the sentinel deny nothing: venue on, sentinel shadow) and documented in the enforce section and _doc_V0.11; config.example.json carries them at their defaults',
          not bad and all(en.get(k) == v[0] for k, v in want.items()) and 'S2B' in en.get('_doc', '') and all(k in en.get('_doc', '') for k in want) and all('enforce.' + k in dv for k in want), bad)
    nv = [PL.validate('enforce.' + k, 'on') for k in ('flow_brake', 'headroom', 'venue_freeze')]
    check('A2. the values reserved for later are refused (flow_brake, headroom and venue_freeze on: they act through the owner-only REDUCING of the enforced states, C9a; the '
          'sentinel has no on) and a hand-edited config cannot turn them on (read as the default); collar on is a value the owner may click',
          all(v.get('code') == 'not_yet' for v in nv) and PL.mode({'flow_brake': 'on'}, 'flow_brake') == 'shadow' and PL.mode({'headroom': 'on'}, 'headroom') == 'shadow'
          and PL.mode({'venue_freeze': 'on'}, 'venue_freeze') == 'shadow' and not PL.validate('enforce.sentinel', 'on')['ok'] and PL.validate('enforce.collar', 'on')['ok']
          and PL.validate('enforce.venue', 'off')['ok'], nv)
    pk = dict(**{'collar.c': 2., 'collar.m_hours': 24, 'collar.w1_floor_bp': 30., 'collar.w2_floor_bp': 40., 'collar.vel_pct': 2., 'collar.vel_min': 5, 'collar.bs_max_age_s': 60.,
                 'collar.bn_max_age_s': 120., 'collar.quote_max_age_s': 60., 'collar.cool_off_min': 30., 'flow.h_min': 5., 'flow.r': 2., 'flow.s_min': .3, 'flow.theta': .5,
                 'flow.window_s': 600., 'flow.k_slack': 2, 'flow.turnover_m': 2., 'flow.turnover_k_lots': 4, 'headroom.grace_s': 300., 'headroom.apply_s': 120., 'sentinel.z': 11.5})
    bp = [k for k, v in pk.items() if not R.get('param.' + k) or not R['param.' + k].get('uncal') or float(PL.param(k)) != float(v)]
    check('A3. the numeric parameters of B3 (the collar\'s c, M, floors, velocity and source ages; the flow brake\'s h, r, s_min, theta, the window, k\'s slack, the turnover m and '
          'lots; the guardian\'s grace; the sentinel\'s z) are in the registry at the design\'s defaults and marked uncalibrated',
          not bp and set('param.' + k for k in pk) <= set(PL.uncalibrated()), bp)
    rows = {r['key']: r for r in PL.view()['rows']}
    lbsrc = src('livebot.py'); top = [l for l in lbsrc.splitlines() if re.match(r'^(import|from) ', l)]
    check('A4. every B3 switch shows on the rules/management page through the registry (PL.view, with its value now and its off meaning); the executor imports the new modules '
          'inside its functions only (its top-level import lines are unchanged: 1f)',
          all(('enforce.' + k) in rows and rows['enforce.' + k]['now'] == want[k][0] and rows['enforce.' + k]['off_means'] for k in want)
          and top == ['import re, json, os, time, math, threading, traceback, random, csv, calendar, copy', 'import cexapi as CX', 'import harvest as HV', 'import execution as EXE'], top)
    allc = set(B3_CODES) | set(B3_GATE) | {c + '_would' for c in B3_GATE}
    check('A5. every code B3 can write is registered in gapaudit.GATES (the would-records as kind would, the ladder and the sentinel as notes); the gate codes have their check',
          allc <= set(GA.GATES) and all(GA.GATES[c]['kind'] == 'would' for c in ('flow_brake_would', 'turnover_would', 'venue_freeze_would', 'collar_bs_would'))
          and all(GA.GATES[c]['kind'] == 'note' for c in ('venue_l1a', 'venue_l1b', 'venue_l1c', 'venue_l2', 'venue_l2d', 'sentinel_glitch', 'sentinel_jump', 'sentinel_na', 'collar_jump'))
          and all(PT.CODE_CHECK.get(c) for c in B3_GATE) and PT.CODE_PROVIDER['G_HEADROOM'] == 'headroom' and PT.CODE_PROVIDER['G_FLOW'] == 'flow_brake', sorted(allc - set(GA.GATES)))


sect('switches', switches)


# ================================================================ B. off- and shadow-equivalence with the batch-start fixture (0.3-1/2)
def equivalence():
    bad = []; n = 0; recs = {}
    for hm in ('warn', 'entry', 'stop'):
        for nm, en in (('off', B3_OFF), ('shadow', None), ('gate_on_b3_off', dict(ALL_ON, **B3_OFF)), ('gate_on', ALL_ON)):
            r = SC.run(hm, enforce=en, prep=known_hours if nm in ('shadow', 'gate_on') else None); n += 1
            if nm == 'gate_on_b3_off': g0 = SC.canon(r); continue
            if SC.canon(r) != (g0 if nm == 'gate_on' else FIX['modes'][hm]): bad.append((hm, nm))
            b = r['bot']; rc = b3_records(b); recs[(hm, nm)] = rc
            if nm == 'off' and (rc or b.st.get('ref') or b.st.get('venue_l') or b.st.get('flow') or b.st.get('headroom_pub') or b.st.get('hr') or b.st.get('fee_watch')): bad.append((hm, 'off left B3 records', rc))
            if nm == 'shadow' and not (rc.get('G_VELOCITY_would') and rc.get('venue_l1a') and rc.get('collar_jump')): bad.append((hm, 'shadow did not record', rc))
            if nm == 'shadow' and (rc.get('flow_brake_would') or rc.get('turnover_would')): bad.append((hm, 'false flow record', rc))
    check('B1. off- and shadow-equivalence: the scenario (a frozen CEX.IO quote while Bitstamp falls 1.2%, a CEX.IO-only spike of 3%, a real jump on every venue, CEX.IO 60 bp under '
          'both references while the core sells, the harvest ladder, a stale plan, a balance mismatch, a manual order, the emergency sale) gives the orders, books and halts recorded at '
          'this batch\'s start with B3 off (no B3 record or state at all), at its defaults (shadow: it records the glitch and the real jump\'s velocity hold, L1a and the jump, and no '
          'false flow-brake or turnover record); with every gate check on, B3 in shadow gives what the gate gives with B3 off; under halt_mode warn, entry and stop', not bad and n == 12, (bad, recs.get(('stop', 'shadow'))))
    bad = []
    for key, rec in sorted(FIX['variants'].items()):
        vn, hm = key.split('|')
        for nm, en in (('off', B3_OFF), ('shadow', None), ('gate_on_b3_off', dict(ALL_ON, **B3_OFF)), ('gate_on', ALL_ON)):
            r = SC.run(hm, enforce=en, hook=vn)
            if nm == 'gate_on_b3_off': g0 = SC.canon(r); continue
            if SC.canon(r) != (g0 if nm == 'gate_on' else rec): bad.append((key, nm))
    check('B2. the same for the variants (the M5 cascade: a 20-minute stale Bitstamp feed, stage 0\'s feed pause and its resume, while the ladder and a core chase rest; a quiet day '
          'with no V7ns change) in every halt_mode, B3 off and in shadow, and with every gate check on (B3 in shadow = B3 off)', not bad and len(FIX['variants']) == 6, bad)


def crash_equiv():
    r0 = SC.crash('stop', enforce=B3_OFF)
    if r0 is None:
        check('B3. the 2025-10-10 crash replay: skipped (the bot\'s minute store data/hist/btc.sqlite is not in this folder: the CI); it runs wherever the store is', True); return
    bad = []; info = {}
    for hm in ('warn', 'entry', 'stop'):
        for nm, en in (('off', B3_OFF), ('shadow', None)):
            r = SC.crash(hm, enforce=en)
            if SC.canon(r) != {k: FIX['crash'][hm][k] for k in ('sent', 'books', 'halts', 'n_orders')}: bad.append((hm, nm))
            if nm == 'shadow': info[hm] = b3_records(r['bot'])
    check('B3. the 2025-10-10 crash replay (CEX.IO up to 175 bp under Bitstamp for 1.5 hours, the core exit planted at 21:25): the orders, books and halts recorded at this batch\'s start '
          'with B3 off and in shadow, in every halt_mode', not bad, (bad, info))


sect('equivalence', equivalence)
sect('crash_equiv', crash_equiv)


# ================================================================ C. M4: the reference, the bands, the one-sided collar, the velocity hold
def reference():
    R = RF.fresh(); m0 = 70000.
    feed(R, T0, 7 * 60 + 5, lambda i: m0)
    now = T0 + 7 * 3600 + 5 * 60 + 40.
    C = RF.context(R, now, m0 - 4, m0 + 4, q_t=now, bs=(m0, now), bn=(m0 / 1.0003, now))
    C2 = RF.context(R, now, m0 - 4, m0 + 4, q_t=now, bs=(m0 * 1.01, now - 120.), bn=(m0 / 1.0003, now))        # Bitstamp 2 minutes old (and 1% away)
    C3 = RF.context(R, now, m0 - 4, m0 + 4, q_t=now, bs=(m0, now - 120.), bn=(m0 / 1.0003, now - 300.))           # both outside sources stale
    C4 = RF.context(R, now, m0 - 4, m0 + 4, q_t=now - 120., bs=(m0, now), bn=(m0 / 1.0003, now))                 # the CEX.IO quote 2 minutes old
    C5 = RF.context(R, now, m0 * .994 - 4, m0 * .994 + 4, q_t=now, bs=(m0, now), bn=(m0 / 1.0003, now))          # CEX.IO 60 bp under both
    check('C1. the reference (O7): the median of Bitstamp (<= 60 s), Binance in USD (the trailing median Bitstamp/Binance ratio, >= 6 hours) and the CEX.IO mid, each with its own '
          'staleness: a stale Bitstamp is no value (the 1% stale print does not move the reference); with no fresh outside source, or a CEX.IO quote older than 60 s, the context '
          'is not ok (a risk-adding order fails closed); CEX.IO 60 bp under both references: the reference stays with them (the mutation "the CEX.IO mid alone" fails here)',
          C['ok'] and C['n_src'] == 3 and abs(C['ref'] / m0 - 1) < 1e-4 and abs(C['bna'] / m0 - 1) < 1e-4 and C2['ok'] and C2['bs'] is None and abs(C2['ref'] / m0 - 1) < 1e-4
          and not C3['ok'] and 'Bitstamp' in str(C3['why']) and not C4['ok'] and C5['ok'] and abs(C5['ref'] / m0 - 1) < 2e-4 and abs(math.log(C5['mid'] / C5['ref'])) > .005,
          (C.get('ref'), C2.get('ref'), C3.get('why'), C4.get('why'), C5.get('ref')))
    w0 = RF.bands(RF.fresh())
    R2 = RF.fresh(); feed(R2, T0, 7 * 60, lambda i: m0)
    feed(R2, T0 + 7 * 3600, 3 * 60 + 2, lambda i: m0 * 1.003, bs_fn=lambda i: m0, bn_fn=lambda i: m0 / 1.0003)          # CEX.IO 30 bp over both, 3 hours
    w1_, w2_, w2b_, nh = RF.bands(R2)
    R3 = RF.fresh(); feed(R3, T0, 3 * 60 + 2, lambda i: m0 * 1.0005, bs_fn=lambda i: m0, bn_fn=lambda i: m0 / 1.0003)         # 5 bp: 2x is under the floor
    w3 = RF.bands(R3)
    check('C2. the bands (D10.4 arm C with M4\'s floors): no history = the floors (w1 30 bp, w2 40 bp: the tightest band, never a neutral value); after 3 hours of CEX.IO 30 bp over both '
          'references w2 = 2 x the prior 24 hours\' largest basis (about 61 bp; Bitstamp alone the same); a 5 bp basis keeps the 40 bp floor (w2 = max(floor, c x max))',
          abs(w0[0] - math.log1p(.003)) < 1e-9 and abs(w0[1] - math.log1p(.004)) < 1e-9 and nh == 10 and abs(w2_ - 2 * math.log(1.003 * 1.00006)) < 3e-5 and abs(w2b_ - w2_) < 3e-5
          and abs(w3[1] - math.log1p(.004)) < 1e-9, (w0, (w1_, w2_, w2b_, nh), w3))


def collar_pure():
    C = cctx(); a = 70001.; b_ = 70000.
    t1 = PT.collar(dict(side='buy', price=a * 1.01), C, True, False, 'harvest', 'risk', 1.8e9)[0]
    t2 = PT.collar(dict(side='buy', price=b_ * .9), C, True, False, 'harvest', 'risk', 1.8e9)[0]
    t3 = PT.collar(dict(side='buy', price=a * 10), C, True, False, 'core', 'risk', 1.8e9)[0]
    t4 = PT.collar(dict(side='buy', price=a / 10), C, True, False, 'core', 'risk', 1.8e9)[0]
    e1 = PT.collar(dict(side='sell', price=b_ * .99), C, False, True, 'core', 'exit', 1.8e9)
    e2 = PT.collar(dict(side='sell', price=a * 10), C, False, True, 'harvest', 'exit', 1.8e9)
    s1 = PT.collar(dict(side='buy', price=a * 1.002, stop_px=a * 1.001), C, True, False, 'test', 'risk', 1.8e9)[0]
    s2 = PT.collar(dict(side='buy', price=a * 1.002, stop_px=b_ * .99), C, True, False, 'test', 'risk', 1.8e9)[0]
    check('C3. the collar is one-sided (M4): a buy 1% over the ask is G_COLLAR_TOUCH and G_COLLAR_REF, a x10 buy too; a buy far below (a resting ladder level, a /10 buy) is allowed; '
          'an exit under the band is only a re-price note (never a code), a sell far above passes; a stop-buy\'s limit within w2 of its trigger with the trigger above the ask passes, '
          'a trigger at or below the ask (fires at once) is G_COLLAR_REF',
          {c for c, _ in t1} == {'G_COLLAR_TOUCH', 'G_COLLAR_REF'} and t3 and not t2 and not t4 and not e1[0] and [c for c, _ in e1[1]] == ['G_COLLAR_REF'] and not e2[0] and not e2[1]
          and not s1 and [c for c, _ in s2] == ['G_COLLAR_REF'], (t1, t2, t3, t4, e1, e2, s1, s2))
    g_ = PT.collar(dict(side='buy', price=a), cctx(vel_mid=.03), True, False, 'core', 'risk', 1.8e9)
    g_h = PT.collar(dict(side='buy', price=a), cctx(vel_mid=.03), True, False, 'harvest', 'risk', 1.8e9)
    j_c = PT.collar(dict(side='buy', price=a), cctx(vel_mid=.03, vel_ref=.03), True, False, 'core', 'risk', 1.8e9)
    j_h = PT.collar(dict(side='buy', price=a), cctx(vel_mid=.03, vel_ref=.03), True, False, 'harvest', 'risk', 1.8e9)
    c_c = PT.collar(dict(side='buy', price=a), cctx(cool=1.8e9 + 600), True, False, 'core', 'risk', 1.8e9)
    c_h = PT.collar(dict(side='buy', price=a), cctx(cool=1.8e9 + 600), True, False, 'harvest', 'risk', 1.8e9)
    c_x = PT.collar(dict(side='buy', price=a), cctx(cool=1.8e9 - 1), True, False, 'harvest', 'risk', 1.8e9)
    o_ = PT.collar(dict(side='buy', price=a), cctx(vel_ref=.03), True, False, 'harvest', 'risk', 1.8e9)
    check('C4. the velocity hold (M4): a CEX.IO move over 2% in 5 minutes on CEX.IO alone is a glitch (every risk-adding buy, the core\'s too, is G_VELOCITY); the same move on a second '
          'venue is a real jump: the sleeves\' buys wait (G_VELOCITY) and the core is not held (a note only), also during the 30-minute cool-off after it; an outside venue\'s move '
          'without CEX.IO\'s is no velocity hold (the mutation "the velocity hold never checks the second venue" fails here)',
          [c for c, _ in g_[0]] == ['G_VELOCITY'] and [c for c, _ in g_h[0]] == ['G_VELOCITY'] and not j_c[0] and [c for c, _ in j_c[1]] == ['G_VELOCITY'] and [c for c, _ in j_h[0]] == ['G_VELOCITY']
          and not c_c[0] and c_c[1] and [c for c, _ in c_h[0]] == ['G_VELOCITY'] and not c_x[0] and not o_[0], (g_, j_c, j_h, c_c, c_h, c_x, o_))
    l_b = PT.collar(dict(side='buy', price=a), cctx(l1=dict(l1a=True)), True, False, 'core', 'risk', 1.8e9)
    l_b2 = PT.collar(dict(side='buy', price=a), cctx(l1=dict(l1b=True)), True, False, 'harvest', 'risk', 1.8e9)
    l_c = PT.collar(dict(side='buy', price=a), cctx(l1=dict(l1c=True)), True, False, 'harvest', 'risk', 1.8e9)
    l_e = PT.collar(dict(side='sell', price=b_), cctx(l1=dict(l1a=True)), False, True, 'core', 'exit', 1.8e9)
    nf = PT.collar(dict(side='buy', price=a), cctx(ok=False), True, False, 'core', 'risk', 1.8e9); nf_e = PT.collar(dict(side='sell', price=b_), cctx(ok=False), False, True, 'core', 'exit', 1.8e9)
    v_ = PT.collar(dict(side='buy', price=a), cctx(ref_bs=b_ * .99, w2_bs=math.log1p(.004)), True, False, 'harvest', 'risk', 1.8e9)
    check('C5. the stale-quote guard = venue L1 (VEN Q5): under L1a or L1b a risk-adding buy is G_STALE_QUOTE, under L1c (a wide quote) nothing is held; an exit under L1a is never '
          'delayed (a note: it would go as a limit IOC at the reference band); a context that is not ok denies a buy (G_SAFETY_INPUT) and only notes an exit; the Bitstamp-alone '
          'variant (O7) is reported beside the composite and denies nothing',
          [c for c, _ in l_b[0]] == ['G_STALE_QUOTE'] and [c for c, _ in l_b2[0]] == ['G_STALE_QUOTE'] and not l_c[0] and not l_e[0] and [c for c, _ in l_e[1]] == ['G_STALE_QUOTE']
          and [c for c, _ in nf[0]] == ['G_SAFETY_INPUT'] and not nf_e[0] and nf_e[1] and not v_[0] and v_[2] == ['G_COLLAR_REF', 'G_COLLAR_REF'], (l_b, l_c, l_e, nf, nf_e, v_))


def velocity_ref():
    m0 = 70000.
    # a real jump: CEX.IO and Bitstamp (and Binance) fall 3% within two minutes
    R = RF.fresh(); feed(R, T0, 30, lambda i: m0)
    rows = feed(R, T0 + 30 * 60, 4, lambda i: m0 * (.985 if i == 1 else .97 if i >= 2 else 1.))
    jr = [RF.real_jump(R, r_) for r_ in rows]
    nowj = T0 + 34 * 60 + 5.; Cj = RF.context(R, nowj, m0 * .97 - 4, m0 * .97 + 4, q_t=nowj, bs=(m0 * .97, nowj), bn=(m0 * .97 / 1.0003, nowj))
    # a CEX.IO-only spike of 3%
    R2 = RF.fresh(); feed(R2, T0, 30, lambda i: m0)
    rows2 = feed(R2, T0 + 30 * 60, 3, lambda i: m0 * (1.03 if i >= 1 else 1.), bs_fn=lambda i: m0, bn_fn=lambda i: m0 / 1.0003)
    jr2 = [RF.real_jump(R2, r_) for r_ in rows2]
    nows = T0 + 33 * 60 + 5.; Cs = RF.context(R2, nows, m0 * 1.03 - 4, m0 * 1.03 + 4, q_t=nows, bs=(m0, nows), bn=(m0 / 1.0003, nows))
    # a Bitstamp-only spike of 3% (CEX.IO and Binance flat)
    R3 = RF.fresh(); feed(R3, T0, 30, lambda i: m0)
    rows3 = feed(R3, T0 + 30 * 60, 3, lambda i: m0, bs_fn=lambda i: m0 * (1.03 if i >= 1 else 1.), bn_fn=lambda i: m0 / 1.0003)
    jr3 = [RF.real_jump(R3, r_) for r_ in rows3]
    Cb = RF.context(R3, nows, m0 - 4, m0 + 4, q_t=nows, bs=(m0 * 1.03, nows), bn=(m0 / 1.0003, nows))
    cb = PT.collar(dict(side='buy', price=m0 + 4), Cb, True, False, 'core', 'risk', nows)[0]
    check('C6. the velocity on the minute book: a real jump (CEX.IO with Bitstamp and Binance, -3% in two minutes) sets the cool-off and its context carries both moves; a CEX.IO-only '
          'spike sets no cool-off and its context shows CEX.IO\'s move alone (a glitch); a Bitstamp-only spike is neither (CEX.IO did not move), and the median keeps the reference '
          'on CEX.IO and Binance: a buy at the ask passes',
          any(x for x in jr) and R.get('cool_until') and Cj['vel_mid'] > VT and Cj['vel_ref'] > VT and not any(jr2) and not R2.get('cool_until') and Cs['vel_mid'] > VT
          and Cs['vel_ref'] < .001 and not any(jr3) and not R3.get('cool_until') and Cb['vel_mid'] < .001 and abs(Cb['ref'] / m0 - 1) < 1e-4 and not cb,
          (jr, Cj.get('vel_mid'), Cj.get('vel_ref'), jr2, Cs.get('vel_mid'), Cs.get('vel_ref'), jr3, Cb.get('ref'), cb))


def collar_gate():
    a = 70001.
    g1 = PT.check(order(price=a * 1.01), ctx0())
    g2 = PT.check(order(price=a), ctx0())
    g3 = PT.check(order(side='sell', qty=.001, price=70000. * .98), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006, explained=dict(core=dict(buy=.004, sell=.004, decision='d1'))))
    g4 = PT.check(order(price=a), ctx0(collar=None))
    g5 = PT.check(order(price=a), ctx0(na={'collar': 'provider_off:collar', 'dup_intent': 'x', 'envelope': 'x', 'clock': 'x', 'flow': 'provider_off:flow_brake', 'headroom': 'provider_off:headroom'}, collar=None, flow=None, headroom=None))
    g6 = PT.check(order(price=a), ctx0(collar=cctx(ref_bs=70000. * .99, w2_bs=math.log1p(.004))))
    check('C7. check 11 in the gate: a buy 1% over the ask is denied with the collar\'s codes, each marked as the collar\'s (provider-gated: enforced only when enforce.collar is on too); '
          'a buy at the ask passes; an exit 2% under the market is allowed (the re-price is a note); a deployed collar without its context fails closed for a buy (G_SAFETY_INPUT, '
          'the collar\'s); the collar off is n/a; the Bitstamp-alone variant is a note (collar_bs) on an allowed order',
          not g1['allow'] and {c for c, _ in g1['codes']} == {'G_COLLAR_TOUCH', 'G_COLLAR_REF'} and all((x.check, x.prov) == ('collar', 'collar') for x in g1['codes']) and g2['allow'] and g3['allow'] and g3['exit']
          and any(c == 'G_COLLAR_REF' for c, _ in g3['notes']) and not g4['allow'] and g4['code'] == 'G_SAFETY_INPUT' and (g4['codes'][0].check, g4['codes'][0].prov) == ('collar', 'collar') and g5['allow']
          and 'collar' in g5['na'] and g6['allow'] and any(c == 'collar_bs' for c, _ in g6['notes']), (g1, g3['notes'], g4['codes'], g5['na'], g6['notes']))


GATE_COLLAR = {'gate': 'on', 'gate.collar': 'on', 'gate.safety': 'on', **{'gate.' + c: 'off' for c in CH if c not in ('collar', 'safety')}}


def collar_bot():
    out = {}
    for nm, en in (('shadow', dict(GATE_COLLAR, collar='shadow')), ('on', dict(GATE_COLLAR, collar='on')), ('off', dict(GATE_COLLAR, collar='off'))):
        E = mk(en); b = E.bot
        for _ in range(4): E.comp(E.plan); E.step(1, dt=30.)
        q = b.last_quote; n0 = len(b.venue.ords)
        r1 = b._place('harvest', 'buy', .0003, round(q['ask'] * 1.02, 1), tif='GTC')
        r2 = b._place('core', 'buy', .0003, round(q['ask'] * 1.02, 1), tif='GTC')
        g_ = [x for x in blocks(b) if x['code'] in ('G_COLLAR_TOUCH', 'G_COLLAR_REF', 'G_COLLAR_TOUCH_would', 'G_COLLAR_REF_would')]
        b.px_live = (E.P[0], E.T[0] - 90.); b.ref_live = {}; b.plan['ref'] = {}       # Bitstamp 90 s old: stale for the collar (60 s), fresh for stage 0's 120 s
        gx = b._gate(dict(sleeve='core', side='buy', qty=.0003, price=q['ask'], otype='Limit'))
        out[nm] = (r1 is not None, r2 is not None, len(b.venue.ords) - n0, sorted({x['code'] for x in g_}), gx.get('code'), gx.get('enforce'))
    sh, on, off = out['shadow'], out['on'], out['off']
    check('C8. the collar in the executor, the gate on with its collar and safety checks on: in shadow a buy 2% over the ask is sent as before and recorded (G_COLLAR_*_would); with '
          'enforce.collar on (the owner\'s click) it is not sent and the denial is recorded; off: no collar code; without any fresh outside reference a buy is G_SAFETY_INPUT, enforced '
          'only with the collar on (off: n/a, allowed)',
          sh[0] and sh[1] and sh[2] == 2 and sh[3] and all(c.endswith('_would') for c in sh[3]) and sh[4] == 'G_SAFETY_INPUT' and sh[5] is False
          and not on[0] and not on[1] and on[2] == 0 and on[3] and not any(c.endswith('_would') for c in on[3]) and on[4] == 'G_SAFETY_INPUT' and on[5] is True
          and off[0] and off[1] and off[2] == 2 and not off[3] and off[4] is None, out)


sect('reference', reference)
sect('collar_pure', collar_pure)
sect('velocity_ref', velocity_ref)
sect('collar_gate', collar_gate)
sect('collar_bot', collar_bot)


def d104_port():
    r = SP.d104(n_pts=200)
    if r is None:
        check('C9. D10.4 arm C on the stored minutes: skipped (no minute store in this folder: the CI); C3-C7 hold the same rules on constructed data', True); return
    st = r['stale_ge1pct']; sp = r['spike_1pct']
    check(f"C9. D10.4 arm C (PAT-H9V) on the bot's own code and the stored minutes 2024-09-30..2025-12-08 ({r['points']} five-minute decision points, faults at {r['n_pts']} points a kind): "
          f"detection of the injected price errors >= 1% on the side that can hurt {r['pool_hurt']['detected']}/{r['pool_hurt']['n']} (>= 99%; the frozen quotes counted when their touch "
          f"is >= 1% off: {st['detected']}/{st['n']}); the other side allowed ({r['other_side']['flagged']} of {r['other_side']['n']} flagged); false alarms {r['false_share'] * 100:.3f}% "
          f"of decision points (<= 0.1%); a frozen or spiked reference falsely blocks {r['ref_faults']['false_blocks']} of {r['ref_faults']['n']} with the composite and "
          f"{r['ref_faults']['false_blocks_bs_alone']} with Bitstamp alone (the variant logged beside it)",
          r['pool_hurt']['rate'] >= .99 and r['other_side']['flagged'] == 0 and r['false_share'] <= .001 and r['ref_faults']['false_blocks'] <= r['ref_faults']['false_blocks_bs_alone']
          and st['detected'] == st['n'], {k: v for k, v in r.items() if k not in ('faults',)})
    s30, s60 = r['faults']['cexstale_30'], r['faults']['cexstale_60']
    check(f"C9b. M4's acceptance item read word for word is NOT MET, and this line pins it: 'at least 99% detection of stale quotes >= 30 minutes' over every injected frozen quote is "
          f"{s30['flagged']} of {s30['n']} at 30 minutes and {s60['flagged']} of {s60['n']} at 60 (a frozen quote whose price has not moved away hurts nobody and arm C, one-sided, does not flag it: D10.4's own "
          f"finding), and the CEX.IO-only spikes of 1% read alone are {sp['detected']} of {sp['n']}; the 99% of C9 is the pooled count of the errors that can hurt",
          s30['flagged'] < .99 * s30['n'] and s60['flagged'] < .99 * s60['n'] and sp['detected'] < .99 * sp['n'], (s30, s60, sp))


sect('d104_port', d104_port)


# ================================================================ D. X4: the venue ladder
def ladder_synth():
    L = VW.fresh(); em0 = T0 // 60; m0 = 70000.
    # 7 hours of normal minutes (the Bitstamp/Binance ratio builds), then a stale run of 16 minutes 50 bp under Bitstamp
    em = em0; flags = []
    for i in range(7 * 60):
        b_, a_ = (m0 - 4 + (i % 3), m0 + 4 + (i % 3)); VW.on_minute(L, dict(em=em, bo=b_ - 1, bh=b_ + 1, bl=b_ - 1, bc=b_, ao=a_ - 1, ah=a_ + 1, al=a_ - 1, ac=a_, bs=m0, bn=m0 / 1.0003)); em += 1
    ep0 = dict(L['ep'])
    for i in range(16): f_ = VW.on_minute(L, mrow(em, m0 * .995 - 4, m0 * .995 + 4, bs=m0, bn=m0 / 1.0003)); flags.append(bool(f_['l1a'])); em += 1
    l1a_16 = L['ep']['l1a'] - ep0['l1a']; on_at = flags.index(True) + 1 if True in flags else None          # the first flat minute is the change; 15 unchanged after it
    VW.on_minute(L, mrow(em, m0 - 4, m0 + 4, bs=m0, bn=m0 / 1.0003)); em += 1          # the quote moves: the run ends
    off_after = not L['flags']['l1a']
    for i in range(14): VW.on_minute(L, mrow(em, m0 * .995 - 3, m0 * .995 + 3, bs=m0, bn=m0 / 1.0003)); em += 1          # 14 minutes: too short
    VW.on_minute(L, mrow(em, m0 - 4, m0 + 4, bs=m0, bn=m0 / 1.0003)); em += 1
    for i in range(20): VW.on_minute(L, mrow(em, m0 * .997 - 3, m0 * .997 + 3, bs=m0, bn=m0 / 1.0003)); em += 1          # 20 minutes but a 30 bp gap
    l1a_all = L['ep']['l1a'] - ep0['l1a']
    check('D1. L1a (VEN Q5): a CEX.IO quote unchanged for 15 minutes and more (flat within each minute and equal to the previous close) with a gap of 40 bp or more to both references is one '
          'episode (on at the 15th unchanged minute, off when the quote moves); 13 unchanged minutes is none, and 19 with a 30 bp gap is none (the mutation "the stale test drops '
          'the gap condition" fails here)', l1a_16 == 1 and on_at == 16 and off_after and l1a_all == 1, (l1a_16, on_at, off_after, l1a_all, L['log'][-3:]))
    # L1b: an hour 60 bp under both references; again 3 hours later (merged), 8 hours later (a new episode); L1c: 3 hours of a 30 bp spread
    L2 = VW.fresh(); em = em0
    def hour(L_, em_, gap_bp=0., sp_bp=1.2):
        for i in range(60):
            m = m0 * (1 + gap_bp / 1e4); h = m * sp_bp / 2e4
            VW.on_minute(L_, dict(em=em_, bo=m - h - 1, bh=m - h + 1, bl=m - h - 1, bc=m - h + (i % 2), ao=m + h - 1, ah=m + h + 1, al=m + h - 1, ac=m + h + (i % 2), bs=m0, bn=m0 / 1.0003)); em_ += 1
        return em_
    for _ in range(7): em = hour(L2, em)
    em = hour(L2, em, -60.); em = hour(L2, em); e1 = L2['ep']['l1b']; f1 = L2['flags']['l1b']
    for _ in range(2): em = hour(L2, em)
    em = hour(L2, em, -60.); em = hour(L2, em); e2 = L2['ep']['l1b']
    for _ in range(8): em = hour(L2, em)
    em = hour(L2, em, -60.); em = hour(L2, em); e3 = L2['ep']['l1b']
    L3 = VW.fresh(); em = em0
    for _ in range(2): em = hour(L3, em)
    for _ in range(2): em = hour(L3, em, 0., 30.)
    em = hour(L3, em); c2 = L3['ep']['l1c']
    for _ in range(3): em = hour(L3, em, 0., 30.)
    em = hour(L3, em); c3 = L3['ep']['l1c']
    check('D2. L1b: an hour whose median gap is beyond 50 bp against both references is an episode (said at the hour\'s close), another within 6 hours is the same episode, after more '
          'than 6 hours a new one; L1c: an hourly median spread over 25 bp for 3 hours in a row is an episode, 2 hours is none',
          e1 == 1 and e2 == 1 and e3 == 2 and c2 == 0 and c3 == 1, (e1, f1, e2, e3, c2, c3))
    L4 = VW.fresh(); em = (T0 // 86400 + 1) * 1440
    for d in range(2):
        g = 25. if d == 0 else 0.
        for i in range(1440):
            m = m0 * (1 + g / 1e4); VW.on_minute(L4, dict(em=em, bo=m - 4, bh=m - 3, bl=m - 5, bc=m - 4 + (i % 2), ao=m + 4, ah=m + 5, al=m + 3, ac=m + 4 + (i % 2), bs=m0, bn=m0 / 1.0003)); em += 1
        VW.on_minute(L4, mrow(em, m0 - 4, m0 + 4, bs=m0, bn=m0 / 1.0003)); em += 1          # the next day's first minute closes the day
        if d == 0: d1 = (L4['ep']['l2a'], L4['flags']['l2a'])
    check('D3. L2a: a UTC day whose median gap to both references is beyond 20 bp on the same side is an L2a day (flagged at the day\'s close; the next normal day clears it)',
          d1 == (1, True) and not L4['flags']['l2a'], (d1, L4['flags']))
    r = SC.run('stop', enforce=dict(B3_SHADOW, venue='off', venue_freeze='off'), prep=known_hours); rc = b3_records(r['bot'])
    check('D3b. the venue ladder off: the collar still reads the L1 flags (the minute book runs), but no venue record or alert is written',
          not any(str(c).startswith('venue_') for c in rc) and rc.get('G_VELOCITY_would') and (r['bot'].st.get('venue_l') or {}).get('ep', {}).get('l1a') == 1, rc)


def ladder_store():
    r = SP.ladder()
    if r is None:
        check('D4. the VEN Q5 counts on the stored minutes: skipped (no minute store in this folder: the CI); D1-D3 hold the same rules on constructed minutes', True); return
    v = r['vec']; o = r['online']
    check(f"D4. the counts of the written rule (M4, X4: every gap against both references with the same sign) on the 801 stored days 2024-09-30..2026-12-09 (CEX.IO bid/ask, Bitstamp and Binance minutes): "
          f"L1a {v['l1a']}, L1b {v['l1b']}, L1c {v['l1c']}, L2a {v['l2a']} (11/5/2/0) with the vector reference, and the executor's own online ladder (venuewatch.on_minute, minute by minute) gives the same "
          f"counts and the same L1a dates. The design's stated 12 for L1a is NOT MET AS STATED: that count comes from a one-reference reading, the gap to Bitstamp alone, while its text asks for two (side "
          f"figure, that reading here: {v['l1a_one_ref']})",
          (v['l1a'], v['l1b'], v['l1c'], v['l2a']) == (11, 5, 2, 0) and (o['l1a'], o['l1b'], o['l1c'], o['l2a']) == (11, 5, 2, 0) and r['dates_equal'] and v['l1a_one_ref'] == 12, r)


def ladder_l2():
    ok_ = {'data': {'BTC': {'blockchains': {'bitcoin': {'deposit': 'enabled', 'withdrawal': 'enabled'}}},
                    'USDT': {'blockchains': {'tron': {'withdrawal': 'enabled'}, 'solana': {'withdrawal': 'enabled'}}}, 'USDC': {'blockchains': {'ethereum': {'withdrawal': 'enabled'}}}}}
    cl_ = copy.deepcopy(ok_); cl_['data']['BTC']['blockchains']['bitcoin']['withdrawal'] = 'disabled'
    W = {}; t0 = 1.8e9
    a1 = VW.l2b_step(W, ok_, t0); a2 = VW.l2b_step(W, cl_, t0 + 3600); a3 = VW.l2b_step(W, cl_, t0 + 5 * 3600); a4 = VW.l2b_step(W, None, t0 + 6 * 3600)
    a5 = VW.l2b_step(W, cl_, t0 + 7.5 * 3600); a6 = VW.l2b_step(W, ok_, t0 + 8 * 3600)
    st_ = VW.processing(cl_)
    check('D5. L2b (VEN Q5): get_processing_info parsed per currency and chain; BTC on bitcoin closed (or no cheap USDC/USDT chain open) for more than 6 hours is L2b, 5 hours is not; '
          'a failed read changes nothing (counted); reopened clears it',
          not a1 and not a2 and not a3 and not a4 and W.get('l2b_fail', 0) == 0 and a5 and not a6 and st_[('BTC', 'bitcoin')] == 'disabled' and st_[('USDT', 'solana')] == 'enabled'
          and VW.l2b_closed(VW.processing(ok_)) is None, (a1, a2, a3, a4, a5, a6, W))
    W = {}
    p1 = 'Terms of Use\nLast update: 2026-03-01\nThe first document.\nPrivacy Policy\nLast updated: 2026-05-10\nIt may support an orderly wind-down.\n'; p2 = p1.replace('2026-05-10', '2026-12-15'); p3 = p2 + '\nThe platform is moving to withdrawal-only mode.\n'
    c1 = VW.l2c_step(W, 'terms', p1, t0); c2 = VW.l2c_step(W, 'terms', p1, t0 + 86400); c3 = VW.l2c_step(W, 'terms', p2, t0 + 2 * 86400); c4 = VW.l2c_step(W, 'terms', p3, t0 + 3 * 86400)
    c5 = VW.l2c_step(W, 'terms', None, t0 + 4 * 86400)
    pairs_ok = {f'P{i}-USD' for i in range(20)} | {'BTC-USD'}; pairs_no = {f'P{i}-USD' for i in range(20)}
    W3 = {}; l3a = VW.l3_step(W3, False, False, pairs_ok, t0); l3b = VW.l3_step(W3, False, False, pairs_no, t0 + 3600); l3c = VW.l3_step(W3, False, False, None, t0 + 7200); l3d = VW.l3_step(W3, False, False, pairs_ok, t0 + 10800); l3n = VW.l3_step({}, False, False, None, t0)
    W4 = {}; l4 = [VW.l3_step(W4, True, True, pairs_ok, t0 + h * 3600) for h in (0, 12, 23, 24)]
    l5 = VW.l3_step(W, False, False, pairs_ok, t0 + 5 * 86400)
    check('D6. L2c: the legal pages\' dated documents (the first reading is the baseline, an unchanged page is nothing, a changed date is that document\'s change, a withdrawal-only or wind-down '
          'sentence that was not there before is a notice; a failed read changes nothing); L3: BTC-USD gone from the pairs list, or L2a and L2b together for 24 hours (a failed read of the '
          'pairs is not "gone" and ends no "gone" either: the last answer stands until the next one; a page\'s text alone is never L3)',
          c1 is None and c2 is None and c3 and [(x['title'], x['old'], x['new']) for x in c3['changed']] == [('Privacy Policy', '2026-05-10', '2026-12-15')] and not c3['notices'] and c4 and len(c4['notices']) == 1 and not c4['changed']
          and c5 is None and not l3a and l3b and l3c and not l3d and not l3n and l4 == [False, False, False, True] and not l5, (c1, c2, c3, c4, l3a, l3b, l3c, l3d, l3n, l4, l5))
    F = {}; tw = 1.8e9
    f1 = VW.fee_fill(F, {'feeAmount': '0', 'tradingFeeBalanceAmount': '0.0123'}, 0., 50., True, tw)
    f2 = VW.fee_fill(F, {'feeAmount': '0.01', 'feeCurrency': 'USD'}, .01, 50., False, tw)
    f3 = VW.fee_fill(F, {'feeAmount': '0', 'tradingFeeBalanceAmount': '0'}, 0., 50., True, tw)
    f4 = VW.fee_fill(F, None, .125, 50., False, tw)
    check('D7. L2d, the fee watchdog: a fill whose own fee fields show tradingFeeBalanceAmount > 0 (a promotional balance paying the fee) or feeAmount > 0 is the measured fee leaving 0%; '
          'zero fields are not; a fill with no fee fields from the exchange (the paper venue\'s modelled fee) measures nothing; each fill is counted in its {resting, taker} x '
          '{weekday, weekend} cell', f1 and 'tradingFeeBalanceAmount' in f1 and f2 and 'feeAmount' in f2 and f3 is None and f4 is None
          and sum(c['n'] for c in F['cells'].values()) == 4 and set(F['cells']) <= {'rest|weekday', 'rest|weekend', 'taker|weekday', 'taker|weekend'}, (f1, f2, f3, f4, F))


sect('ladder_synth', ladder_synth)
sect('ladder_store', ladder_store)
sect('ladder_l2', ladder_l2)


def ladder_bot():
    # L2a in the executor: the owner told once per episode (enforce.venue on), the buy freeze a would-record; the episode ends when it clears
    E = mk(dict(gate='shadow')); b = E.bot
    for _ in range(2): E.comp(E.plan); E.step(1, dt=30.)
    n_ev = len(b.st['events']); m0 = E.P[0]
    b._venue_l2('l2a', VW.HE['l2a']); b._venue_l2('l2a', VW.HE['l2a'])
    told = [e for e in b.st['events'][n_ev:] if 'סולם הזירה' in e['text']]
    fz = [x for x in blocks(b) if x['code'] == 'venue_freeze_would']
    b.venue_l2_clear('l2a'); b._venue_l2('l2a', VW.HE['l2a'])
    told2 = [e for e in b.st['events'][n_ev:] if 'סולם הזירה' in e['text']]
    E2 = mk(dict(gate='shadow', venue='off', venue_freeze='off')); b2 = E2.bot
    for _ in range(2): E2.comp(E2.plan); E2.step(1, dt=30.)
    b2._venue_l2('l2a', VW.HE['l2a'])
    check('D8. an L2 in the executor: said to the owner once per episode with the exit checklist (code venue_l2; never a sale, never a withdrawal), the buy freeze it asks for is a '
          'would-record (enforce.venue_freeze shadow; its on waits for the owner\'s approval of the ladder, C10), a new episode after it cleared is told again; with the venue and the '
          'freeze off nothing is said or recorded',
          len(told) == 1 and len(fz) == 1 and len(told2) == 2 and 'רשימת היציאה' in told[0]['text'] and not [e for e in b2.st['events'] if 'סולם הזירה' in e['text']]
          and not [x for x in blocks(b2) if x['code'] in ('venue_freeze_would', 'venue_l2')], (told, fz, told2))
    # L2d in the executor: a fill whose fee fields show tradingFeeBalanceAmount > 0: a record, one alert a day, the orders as without it
    res = {}
    for nm in ('fee', 'clean'):
        E = mk(dict(gate='shadow')); b = E.bot
        if nm == 'fee':
            u0 = b._update
            def u1(rec, o, u0=u0):
                if o and float(o.get('filled') or 0.) > float(rec.get('filled') or 0.) + 1e-12: o = dict(o, fee_raw={'feeAmount': '0', 'tradingFeeBalanceAmount': '0.0042'})
                return u0(rec, o)
            b._update = u1
        for i in range(6): E.comp(E.plan); E.LOW[0] = E.P[0] * .99; E.step(1, dt=30.)
        res[nm] = ([(c, o['side'], round(o['qty'], 8), o['price'], round(o['filled'], 8)) for c, o in sorted(b.venue.ords.items())], [x for x in blocks(b) if x['code'] == 'venue_l2d'],
                   [e for e in b.st['events'] if 'שומר העמלה' in e['text']], round(float(b.st['core'].get('btc') or 0.), 8))
    f_, c_ = res['fee'], res['clean']
    check('D9. L2d in the executor: a fill whose fee fields show tradingFeeBalanceAmount > 0 is a venue_l2d record and one alert that day (it re-runs nothing and freezes nothing: the '
          'orders and the books are those of the same run without it); the paper venue\'s own fills measure nothing',
          len(f_[1]) == 1 and len(f_[2]) == 1 and [x[1:] for x in f_[0]] == [x[1:] for x in c_[0]] and f_[3] == c_[3] and not c_[1] and not c_[2], (f_[1:], c_[1:]))


sect('ladder_bot', ladder_bot)


def venue_engine():
    h = EG.make_home(cfg=dict(enforce=dict(venue='on', venue_freeze='shadow')))
    E = EG.import_engine(h)
    ok_ = {'data': {'BTC': {'blockchains': {'bitcoin': {'withdrawal': 'enabled'}}}, 'USDT': {'blockchains': {'solana': {'withdrawal': 'enabled'}}}}}
    cl_ = {'data': {'BTC': {'blockchains': {'bitcoin': {'withdrawal': 'disabled'}}}, 'USDT': {'blockchains': {'solana': {'withdrawal': 'disabled'}}}}}
    state = dict(proc=ok_, pairs={f'P{i}-USD' for i in range(20)} | {'BTC-USD'}, legal='Last update: 2026-03-01'); calls = []
    def fetch(kind, arg=None): calls.append(kind); return state['proc'] if kind == 'processing' else state['pairs'] if kind == 'pairs' else state['legal']
    told = []; tg0 = E.tg; E.tg = lambda t, *a, **k: told.append(t)
    Eb = mk(dict(gate='shadow')); lvb0 = E.LVB; E.LVB = Eb.bot; o0 = json.dumps(Eb.bot.venue.ords, sort_keys=True, default=str)
    try:
        t0 = 1.8e9
        r1 = E.venue_watch_hourly(fetch=fetch, now=t0); state['proc'] = cl_
        r2 = E.venue_watch_hourly(fetch=fetch, now=t0 + 3600); r3 = E.venue_watch_hourly(fetch=fetch, now=t0 + 8 * 3600)
        state['pairs'] = {f'P{i}-USD' for i in range(20)}; r4 = E.venue_watch_hourly(fetch=fetch, now=t0 + 9 * 3600)
        W = json.load(open(os.path.join(h, 'state', 'venuewatch.json'), encoding='utf-8'))
        fz = [x for x in blocks(Eb.bot) if x['code'] == 'venue_freeze_would']
    finally: E.tg = tg0; E.LVB = lvb0
    check('D10. the engine\'s hourly venue watch (enforce.venue on) with the public answers faked: L2b after more than 6 hours of closed exit routes, said once with the checklist and '
          'recorded in the executor as the buy freeze it would make; BTC-USD gone from the pairs is L3 (said: stop and withdraw, which the bot never does itself); the legal pages are '
          'read once a day; the state is state/venuewatch.json; no order is placed or cancelled by it',
          r1 and not r1['l2b'] and not r2['l2b'] and r3['l2b'] and not r3['l3'] and r4['l3'] and calls.count('legal') == 2 and W.get('l3') and len([t for t in told if 'L2b' in t]) == 1
          and len([t for t in told if 'L3' in t]) == 1 and len(fz) == 1 and fz[0].get('level') == 'l2b' and json.dumps(Eb.bot.venue.ords, sort_keys=True, default=str) == o0, (r1, r2, r3, r4, told, fz))
    EG.HOMES.append(h)


sect('venue_engine', venue_engine)


# ================================================================ E. M5: the flow brake, conservation, the turnover cap
def flow_pure():
    def run(B, n, **ev):
        for c in range(1, n + 1):
            e = {k: (v(c) if callable(v) else v) for k, v in ev.items()}
            why = B.cycle(float(c * 60), e.get('sent', []), e.get('cancels', 0), e.get('acks', []), e.get('cancel_acks', 0), e.get('bad', 0), e.get('echo', 0), e.get('live', 0), e.get('intents', 0), e.get('unexpl', 0))
            if why: return c, why
        return None, None
    n_ = run(PT.FlowBrake(), 600, sent=lambda c: [f'o{c}'], acks=lambda c: [f'o{c}'], cancels=1, cancel_acks=1, live=1, intents=1)
    rs = run(PT.FlowBrake(), 30, sent=lambda c: [f'r{c}'], acks=lambda c: [f'r{c}'], unexpl=1, live=lambda c: c, intents=1)
    na = run(PT.FlowBrake(), 30, sent=lambda c: [f'n{c}'], live=1, intents=1)
    ra = run(PT.FlowBrake(ack_wait=10 ** 6), 30, sent=lambda c: [f'q{c}'], live=1, intents=1)
    ec = run(PT.FlowBrake(), 30, sent=lambda c: [f'e{c}'] if c == 1 else [], acks=lambda c: [f'e{c}'] if c == 1 else [], echo=lambda c: 1 if c == 3 else 0, live=1, intents=1)
    cs = run(PT.FlowBrake(), 30, cancels=1, bad=1, live=1, intents=1)
    B1 = PT.FlowBrake(); B1.cycle(60., ['a'], 0, ['a'], 0, 0, 0, 1, 1); B2 = PT.FlowBrake(state=copy.deepcopy(B1.s)); B1.idle(37); [B2.cycle(None, [], 0, [], 0, 0, 0, 0, 0) for _ in range(37)]
    S = dict(B1.s); B3_ = PT.FlowBrake(state=json.loads(json.dumps(S)))
    check('E1. the flow brake (D9.6: h 5 cycles, r 2, s_min 0.3, theta 0.5, one cycle a minute): a normal flow of one send, one cancel and their acks a minute never trips in 10 hours; '
          'a resend storm (new orders no intent explains), sends the venue stops acknowledging, a duplicate fill echo and a cancel storm each trip within 10 cycles; the ratio test alone '
          '(acks never late) trips too; idle minutes decay in closed form exactly; the state is a plain dict that survives a restart',
          n_[0] is None and rs[0] is not None and rs[0] <= 10 and na[0] is not None and na[0] <= 10 and ra == (ra[0], 'ratio') and ra[0] is not None and ra[0] <= 10
          and ec[0] == 3 and ec[1] == 'comovement' and cs[0] is not None and cs[0] <= 10 and all(abs(B1.s[k] - B2.s[k]) < 1e-12 for k in ('Es', 'Ec', 'Eu')) and B1.s['c'] == B2.s['c']
          and B3_.s['Es'] == B1.s['Es'], (n_, rs, na, ra, ec, cs))
    now = 1000.
    k4 = PT.k_children(4.); k1 = PT.k_children(1.)
    cn = [PT.counted(dict(qty=.01, filled=.004, final=True, final_t=now - 10), now), PT.counted(dict(qty=.01, filled=.004, final=True, final_t=now - 31), now),
          PT.counted(dict(qty=.01, filled=.004, final=False), now), PT.counted(dict(qty=.01, filled=.004, final=True, final_t=None), now)]
    check('E2. what a child of an intent counts (D8.3, M5 b): a final child its filled quantity once 30 s have passed since its final status (before that, at full size: a late fill can '
          'still come); a live child at full size; k from the code path: 20 children at a 4-hour chase (1 + 6 + 3 hourly re-prices + 5 IOC tries + 2 retries + 1 re-send + 2 slack)',
          k4 == 20 and k1 == 17 and cn == [.01, .004, .01, .004], (k4, k1, cn))
    q = .002; px = 70000.
    f1 = PT.flow(order(), dict(tripped=dict(why='ratio')), q, px)
    f2 = PT.flow(order(), dict(turnover=dict(used=900., cap=1000.)), q, px)
    f3 = PT.flow(order(), dict(turnover=dict(used=500., cap=1000.)), q, px)
    cs0 = dict(id='c1', intended=.01, used=.0, used_hi=.0, children=3, k=20, win_used=0., win_used_hi=0., win_plan=700., lot=.00026)
    f4 = PT.flow(order(), dict(cons=dict(cs0, used=.01, used_hi=.01)), .005, px)
    f5 = PT.flow(order(), dict(cons=dict(cs0, used=.002, used_hi=.012)), .002, px)
    f6 = PT.flow(order(), dict(cons=dict(cs0, children=20)), .002, px)
    f7 = PT.flow(order(), dict(cons=dict(cs0, win_used=600.)), .002, px)
    f8 = PT.flow(order(), dict(cons=dict(cs0, used=.008, used_hi=.008)), .002, px)
    check('E3. check 12: a tripped brake is G_FLOW; the day\'s risk-adding turnover over its cap (m x explained + k lots) is G_FLOW; an intent\'s filled + live + the order beyond its '
          'quantity + 1 lot is G_CONSERVATION, and a breach only while a just-final child has not settled is a wait (G_SETTLE, D8.3\'s wait), never a denial; the 21st child is '
          'G_CONSERVATION; the 10-minute notional beyond the plan + 1 lot is G_CONSERVATION; the intent\'s own remainder passes',
          [c for c, _ in f1[0]] == ['G_FLOW'] and [c for c, _ in f2[0]] == ['G_FLOW'] and not f3[0] and [c for c, _ in f4[0]] == ['G_CONSERVATION'] and not f5[0]
          and [c for c, _ in f5[1]] == ['G_SETTLE'] and [c for c, _ in f6[0]] == ['G_CONSERVATION'] and [c for c, _ in f7[0]] == ['G_CONSERVATION'] and not f8[0] and not f8[1],
          (f1, f2, f3, f4, f5, f6, f7, f8))
    ex = PT.check(order(side='sell', qty=.001, price=70000.), ctx0(books=dict(core=.006), free_btc=.006, bot_free_btc=.006, flow=dict(tripped=dict(why='ratio'), turnover=dict(used=9e9, cap=1.))))
    by = PT.check(order(), ctx0(flow=dict(tripped=dict(why='ratio'), turnover={})))
    nf = PT.check(order(), ctx0(flow=None))
    check('E4. in the gate: an exit never meets the flow brake or the turnover cap (allowed with both tripped); a buy under a tripped brake is denied, marked as the flow brake\'s '
          '(provider-gated); a deployed brake without its context fails closed for a buy (G_SAFETY_INPUT, the flow brake\'s)',
          ex['allow'] and ex['exit'] and not by['allow'] and by['code'] == 'G_FLOW' and (by['codes'][0].check, by['codes'][0].prov) == ('flow', 'flow_brake') and not nf['allow'] and nf['code'] == 'G_SAFETY_INPUT'
          and (nf['codes'][0].check, nf['codes'][0].prov) == ('flow', 'flow_brake'), (ex, by['codes'], nf['codes']))


sect('flow_pure', flow_pure)


def flow_ports():
    A = SP.synth_minutes(90, seed=5); Mn = SP.Minutes(A); rows = SP.synth_rows(A); t_lo = float(A['em'][0] * 60); t_hi = float(A['em'][-1] * 60 - 2 * 86400)
    d3 = SP.d83_on(Mn, rows, t_lo, t_hi, caps=(85., 250., 1000.), max_faults=10)
    ok3 = all(x['clean']['false_blocks'] == 0 and x['clean']['sends'] > 0 and all(f['fail'] == 0 and f['risk_after'] == 0 and f['manifested'] == f['n_buy'] for f in x['faults'].values()) for x in d3.values())
    I = SP.core_intents(Mn, rows, 85., t_lo, t_hi)
    d6 = SP.d96_on(Mn, A, I, 90 / 365.25, n_inj=6)
    ok6 = d6['false']['halts'] == 0 and all(v['observable'] > 0 and v['le10'] == v['observable'] for v in d6['injected'].values())
    check(f"E5. D8.3 and D9.6 on seeded synthetic minutes (the research's harnesses with the bot's code: the maker-first chase on the replay book, pretrade.flow / counted / k_children "
          f"for D8.3, pretrade.FlowBrake on app/replayvenue.py for D9.6): clean core intents 0 false blocks; knight (fills not fed back), duplicate fill bookings and stale acks are "
          f"caught within 1 cycle with no risk-adding send after the breach; the brake has no false trip on the clean stream and catches a resend storm, lost acks, fill echoes and a "
          f"cancel storm within 10 cycles", ok3 and ok6 and len(I) >= 15, (d3, d6))


def flow_store():
    r3 = SP.d83(max_faults=60)
    if r3 is None:
        check('E6. D8.3 and D9.6 on the stored minutes 2021-01-01..2025-12-08: skipped (no minute store in this folder: the CI); E5 runs the same harnesses on synthetic minutes', True); return
    r6 = SP.d96(n_inj=30)
    ok3 = all(x['clean']['false_blocks'] == 0 and all(f['fail'] == 0 and f['risk_after'] == 0 for f in x['faults'].values()) for x in r3.values())
    ok6 = r6['false']['per_year'] <= 1. and all(v['le10'] == v['observable'] and v['observable'] > 0 for v in r6['injected'].values())
    check(f"E6. D8.3 (REL-H15V) and D9.6 (PAT-H11V) on the stored minutes 2021-01-01..2025-12-08 and the V7ns decisions at 85, 250 and 1,000 USD: D8.3 clean false blocks "
          f"{[x['clean']['false_blocks'] for x in r3.values()]}, every injected fault caught within 1 cycle with no risk-adding send after it; D9.6 false trips "
          f"{r6['false']['halts']} in {r6['false']['years']} years (<= 1 a year), injected faults caught within 10 cycles "
          f"{ {k: (v['le10'], v['observable']) for k, v in r6['injected'].items()} }", ok3 and ok6, (r3, r6))


sect('flow_ports', flow_ports)
sect('flow_store', flow_store)


def flow_bot():
    # the venue stops answering new orders (a timeout: no ack) from a set minute: the brake's record within 10 minutes, as data-integrity (the API is
    # degraded); off: no record; the orders the same either way (shadow changes nothing)
    res = {}
    for nm in ('off', 'shadow'):
        E = mk(dict(gate='shadow', flow_brake=nm), core=.3); b = E.bot
        pl0 = b.venue.place; t_fault = [None]
        def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None, pl0=pl0, E=E):
            if side == 'buy' and t_fault[0] is not None and E.T[0] >= t_fault[0]: raise CX.CexError('timeout (test)')
            return pl0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
        b.venue.place = place
        for i in range(30):
            if i == 4: t_fault[0] = E.T[0]; E.plan['twin']['core_target'] = .8; E.plan['twin']['decision_day'] = '2027-02-02'
            E.comp(E.plan); E.step(1, dt=60.)
        fw = [x for x in blocks(b) if x['code'] == 'flow_brake_would']
        res[nm] = ([(o['side'], round(o['qty'], 8), o['price']) for c, o in sorted(b.venue.ords.items())], fw, (b.st.get('flow') or {}).get('n'), [r.get('status') for r in b.st['orders'].values()])
    s, o = res['shadow'], res['off']
    check('E7. the executor with the venue not answering new buys (a timeout from a set minute): the flow brake (shadow) records flow_brake_would within 10 minutes, as data-integrity '
          '(the exchange API degraded: an automatic resume within the cap would follow), and changes no order (the same orders as with the brake off, which records nothing)',
          s[1] and s[1][0].get('kind') == 'integrity' and not o[1] and s[0] == o[0] and ('unknown' in str(s[3]) or 'lost' in str(s[3])), (s[1][:2], s[2], o[1], s[3]))
    # exits are counted apart and never feed the brake; the kill switch's count with and without exit attempts (M5 d) is a record
    r = SC.run('stop')
    F = r['bot'].st.get('flow') or {}; sells = sum(1 for x in r['sent'] if x[0] == 'sell')
    check('E8. the scenario\'s exit attempts (core sells, take-profits, the emergency sale) are counted apart (reported, never a send of the brake) and the normal afternoon trips nothing',
          int(F.get('exits') or 0) >= min(sells, 3) and not F.get('trips') and int(F.get('n') or 0) >= 200, (F.get('exits'), sells, F.get('trips'), F.get('n')))


sect('flow_bot', flow_bot)


def cascade_quiet():
    out = {}
    for hm in ('warn', 'entry', 'stop'):
        for vn in ('cascade', 'quiet'):
            r = SC.run(hm, hook=vn); b = r['bot']; rc = b3_records(b); F = b.st.get('flow') or {}
            tu = b._turnover(float(b.clock()), (b.last_quote or {}).get('mid'))
            out[(hm, vn)] = (rc.get('flow_brake_would', 0), rc.get('turnover_would', 0), rc.get('G_FLOW_would', 0) + rc.get('G_CONSERVATION_would', 0), 'kill' in r['halts'], tu)
    bad = {k: v for k, v in out.items() if v[0] or v[1] or v[2] or v[3]}
    check('E9. the M5 cascade scenario (a 20-minute stale Bitstamp feed: stage 0\'s feed pause and its automatic resume while the ladder and a core chase rest) and a quiet day, in every '
          'halt_mode: no flow-brake, turnover or conservation would-record, no kill switch; the day\'s turnover stays under its cap', not bad and all(v[4] is None or v[4]['used'] <= v[4]['cap'] for v in out.values()), out)


sect('cascade_quiet', cascade_quiet)


def crash_every_on():
    r = SC.crash('stop', enforce=EVERY_ON)
    if r is None:
        check('E10. the 2025-10-10 crash replay with every mechanism on (0.3-7): skipped (no minute store in this folder: the CI); B1/E7-E9 hold the rules on constructed data', True); return
    b = r['bot']; rc = b3_records(b); ex_ = [x for x in r['sent'] if x[0] == 'sell' and x[5] == 'core']
    f0 = FIX['crash']['stop']
    check(f"E10. the 2025-10-10 crash replay with every mechanism on (0.3-7: every gate check, the collar on, the flow brake, the headroom and the L2 freeze at their strongest allowed value, "
          f"shadow): the core exit planted at 21:25 goes out (first exit {r.get('first_exit')}, done {r.get('done_exit')}; stage 1 {f0.get('first_exit')}, {f0.get('done_exit')}) and is never "
          f"denied or delayed by B3 ({len(ex_)} core sells); no flow-brake, turnover or conservation record from the exits; the stage-0 kill switch does not fire. (It shows that exits are left alone, not that the "
          f"mechanisms act in a crash: B3's gate codes found something {sum(n_ for c_, n_ in rc.items() if str(c_).split('_would')[0] in B3_GATE)} times in it; and the attempt bound of an exit, 1 + T_exit / N_exit, is not "
          f"tested because the collar's re-price of exits is not built)",
          r.get('done_exit') is not None and r.get('first_exit') == f0.get('first_exit') and not rc.get('flow_brake_would') and not rc.get('turnover_would')
          and not rc.get('G_CONSERVATION') and not rc.get('G_FLOW') and 'kill' not in r['halts'], (rc, r.get('first_exit'), r.get('done_exit'), r['halts']))


sect('crash_every_on', crash_every_on)


# ================================================================ F. M6: the headroom per sleeve and the guardian's audit
def headroom_pure():
    H = dict(caps={'acct': dict(cap_usd=1000., mo_usd=200., exp_usd=850., expl_usd=600.), 'acct:core': dict(cap_usd=850., mo_usd=200., exp_usd=500., expl_usd=600.),
                   'harvest': dict(cap_usd=150., mo_usd=30., exp_usd=140., expl_usd=150., hard=True)}, of={'core': ['acct:core'], 'harvest': ['harvest', 'acct']}, lot_usd=10.)
    h1 = PT.headroom(order(), H, 'core', .002, 70000.)
    h2 = PT.headroom(order(sleeve='harvest'), H, 'harvest', .0001, 70000.)
    H3 = copy.deepcopy(H); H3['caps']['acct']['expl_usd'] = 845.; h3 = PT.headroom(order(sleeve='harvest'), H3, 'harvest', .0001, 70000.)
    H4 = copy.deepcopy(H); H4['caps']['harvest']['exp_usd'] = 100.; H4['caps']['acct']['exp_usd'] = 500.; h4 = PT.headroom(order(sleeve='harvest'), H4, 'harvest', .001, 70000.)
    H5 = copy.deepcopy(H); H5['caps']['acct:core'].update(exp_usd=700., expl_usd=650.); h5 = PT.headroom(order(), H5, 'core', .0001, 70000.)
    H6 = copy.deepcopy(H); H6['caps']['acct:core'].update(exp_usd=700., expl_usd=800.); h6 = PT.headroom(order(), H6, 'core', .004, 70000.)
    check('E12. the headroom per sleeve (M6, D8.6): the account\'s exposure near its cap with the harvest\'s resting buys does not take the core\'s room (a core buy passes on its own '
          'share); a harvest buy meets the account\'s headroom (exposure >= cap - the largest order and beyond the plan\'s explained exposure + 1 lot); a plan that sits at the cap by '
          'design is no breach; the harvest\'s own budget is hard (exposure + the order above it); the core beyond its explained exposure near its share trips; the core at its '
          'explained exposure never does, even with a large order (the account\'s hard part is check 9)',
          not h1 and [c for c, _ in h2] == ['G_HEADROOM'] and 'acct' in h2[0][1] and not h3 and [c for c, _ in h4] == ['G_HEADROOM'] and 'harvest' in h4[0][1]
          and [c for c, _ in h5] == ['G_HEADROOM'] and not h6, (h1, h2, h3, h4, h5, h6))
    nh = PT.check(order(), ctx0(headroom=None)); hc = PT.check(order(sleeve='harvest', qty=.0003), ctx0(headroom=H))
    hx = PT.check(order(sleeve='harvest', qty=.0003), ctx0(headroom=H, na=dict(ctx0()['na'], exposure='switched_off')))
    check('E13. in the gate (check 9): a harvest buy at the account\'s headroom is denied G_HEADROOM, marked as the headroom\'s (provider-gated: enforced only when enforce.headroom is on, '
          'which this build reserves); a deployed headroom without its context fails closed for a buy (G_SAFETY_INPUT, the headroom\'s); with check 9 n/a (gate.exposure off) its '
          'headroom part is n/a too', not hc['allow'] and hc['code'] == 'G_HEADROOM' and (hc['codes'][0].check, hc['codes'][0].prov) == ('exposure', 'headroom') and not nh['allow'] and nh['code'] == 'G_SAFETY_INPUT'
          and (nh['codes'][0].check, nh['codes'][0].prov) == ('exposure', 'headroom') and hx['allow'], (hc, nh['codes'], hx))


def headroom_bot():
    E = mk(dict(gate='shadow'), core=.3); b = E.bot
    try: E.harvest_on(budget=150.)
    except Exception: pass
    for _ in range(4): E.comp(E.plan, cap=300.); E.LOW[0] = E.P[0] * .99; E.step(1, dt=30.)
    H = b._headroom_ctx(); pub = b.st.get('headroom_pub') or {}
    hv_rest = sum(max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.) * float(r.get('price') or 0.) for r in b.st['orders'].values() if r.get('sleeve') == 'harvest' and r.get('side') == 'buy' and not r.get('final'))
    c = H['caps']
    check('F1. the executor\'s headroom context: the owner\'s cap (the Risk Authority\'s room) gives the account cap and the core\'s share (the cap less the harvest\'s budget), the '
          'harvest\'s budget is a hard cap of its own; the harvest\'s resting buys count in its own and the account\'s exposure, never in the core\'s; what the guardian reads is '
          'published (headroom_pub: the caps, the largest order, the explained exposure, the executor\'s booted stamp)',
          set(c) == {'acct', 'acct:core', 'harvest'} and abs(c['acct:core']['cap_usd'] - (c['acct']['cap_usd'] - 150.)) < .02 and c['harvest'].get('hard') and not c['acct'].get('hard')
          and H['of']['core'] == ['acct:core'] and H['of']['harvest'] == ['harvest', 'acct'] and hv_rest > 0 and c['harvest']['exp_usd'] >= hv_rest - .02
          and c['acct']['exp_usd'] >= c['acct:core']['exp_usd'] + hv_rest - .02 and pub.get('caps') and pub.get('booted_t') is not None, (H, pub, hv_rest))
    for nm, en in (('shadow', dict(ALL_ON)), ('on_refused', dict(ALL_ON, headroom='on'))):
        E2 = mk(en, core=.3); b2 = E2.bot
        for _ in range(3): E2.comp(E2.plan, cap=20.); E2.step(1, dt=30.)
        g = b2._gate(dict(sleeve='core', side='buy', qty=.004, price=b2.last_quote['ask'], otype='Limit'))
        if nm == 'shadow': gs = g
        else: go = g
    check('F2. in the executor with every gate check on: a core buy over the owner\'s cap meets check 9 (G_EXPOSURE_CAP, the gate\'s own) while a G_HEADROOM of the same order is never '
          'enforced in this build (enforce.headroom shadow; a hand-edited on reads as shadow)',
          not gs['allow'] and not any(c_ == 'G_HEADROOM' and gs['enforce'] and gs['code'] == 'G_HEADROOM' for c_, _ in gs['codes']) and go.get('mode') == 'on'
          and PL.mode({'headroom': 'on'}, 'headroom') == 'shadow', (gs.get('codes'), gs.get('enforce'), go.get('codes')))


def guardian_audit():
    now = 1.8e9
    tk = dict(bestBid='69990', bestAsk='70010')
    pub = dict(t=now - 10., caps={'acct': dict(cap_usd=1000., mo_usd=200., expl_usd=600.), 'acct:core': dict(cap_usd=850., mo_usd=200., expl_usd=600.)}, lot_usd=10., booted_t=now - 100., ext_btc=0., mid=70000.)
    bal = {'BTC': {'balance': '0.008'}, 'USD': {'balance': '100'}}
    opn = [dict(clientOrderId='blc1', side='BUY', requestedAmountCcy1='0.004', executedAmountCcy1='0', price='70000'),
           dict(clientOrderId='bls1', side='SELL', requestedAmountCcy1='0.003', executedAmountCcy1='0', price='72000'),
           dict(clientOrderId='blst', side='BUY', requestedAmountCcy1='0.001', executedAmountCcy1='0', price='71000', stopPrice='70900'),
           dict(clientOrderId='web1', side='BUY', requestedAmountCcy1='0.5', executedAmountCcy1='0', price='60000')]
    orders = {'blc1': {}, 'bls1': {}, 'blst': {}}
    a1 = GD.audit_one(bal, opn, tk, pub, orders, now)
    p2 = copy.deepcopy(pub); p2['caps']['acct']['expl_usd'] = 1000.; a2 = GD.audit_one(bal, opn, tk, p2, orders, now)
    a3 = GD.audit_one(bal, opn + [dict(clientOrderId='blzz', side='BUY', requestedAmountCcy1='0.0003', price='69000')], tk, pub, orders, now)
    p4 = dict(pub, booted_t=now - 400.); a4 = GD.audit_one(bal, opn + [dict(clientOrderId='blzz', side='BUY', requestedAmountCcy1='0.0003', price='69000')], tk, p4, orders, now)
    a5 = GD.audit_one({'BTC': {'balance': '0'}}, [], tk, pub, orders, now)
    p6 = dict(pub, ext_btc=.01); a6 = GD.audit_one(bal, opn, tk, p6, orders, now)
    exp1 = .008 * 70000. + .004 * 70000. + .001 * 71000.          # 911 USD: over the cap - the largest order (800), under the cap itself (1,000)
    check('F3. the guardian\'s audit (M6) from its own reads: exposure = the BTC balance x mid + every open bot buy at full size, the stop-buy included, no sell subtracted, website '
          'orders not the bot\'s; a finding when exposure >= the account cap - the largest order and beyond the explained exposure + 1 lot; a plan at its cap (explained) or the owner\'s '
          'attested external BTC is no finding; the venue shows the account only, so only the account cap is audited; an open bot order the executor\'s books do not hold counts '
          'only after its booted stamp + 5 minutes; with no BTC and no buys on the venue there is no exposure, whatever the books say',
          abs(a1['exposure_usd'] - exp1) < .01 and [f['kind'] for f in a1['findings']] == ['headroom'] and set(a1['caps']) == {'acct'} and not a2['findings']
          and [f['kind'] for f in a3['findings']] == ['headroom'] and a3['unknown'] == ['blzz'] and sorted(f['kind'] for f in a4['findings']) == ['headroom', 'unknown_order']
          and a5['exposure_usd'] == 0 and not a5['findings'] and not a6['findings'], (a1, a2, a3, a4, a5, a6))
    # the guardian process end to end: its own reader (a fake exchange), the executor's published record, the records it writes; nothing is cancelled
    h = tempfile.mkdtemp(prefix='s2bg_'); EG.HOMES.append(h); os.makedirs(os.path.join(h, 'state', 'live')); os.makedirs(os.path.join(h, 'secrets'))
    json.dump(dict(mode='live', headroom_pub=pub, orders=orders), open(os.path.join(h, 'state', 'live', 'state.json'), 'w'))
    json.dump(dict(key='k', secret='s', account_id='a'), open(os.path.join(h, 'secrets', 'cex_keys.json'), 'w'))
    class Api:
        cancelled = []
        def balances(self, acc): return bal
        def orders(self, acc): return opn
        def ticker(self, pair): return tk
        def cancel(self, *a, **k): Api.cancelled.append(a); return {}
        def cancel_order(self, *a, **k): Api.cancelled.append(a); return {}
    res = {}
    for m in ('shadow', 'off'):
        json.dump(dict(enforce=dict(headroom=m)), open(os.path.join(h, 'config.json'), 'w'))
        try: os.remove(os.path.join(h, 'state', 'guardian.jsonl'))
        except OSError: pass
        g = GD.Guardian(h, api_factory=lambda k, s: Api(), notify=lambda t: None, clock=lambda: now)
        out = g.audit()
        rec = [json.loads(l) for l in open(os.path.join(h, 'state', 'guardian.jsonl'), encoding='utf-8')] if os.path.exists(os.path.join(h, 'state', 'guardian.jsonl')) else []
        res[m] = (out, [r_['ev'] for r_ in rec])
    json.dump(dict(enforce=dict(headroom='shadow')), open(os.path.join(h, 'config.json'), 'w')); os.remove(os.path.join(h, 'secrets', 'cex_keys.json'))
    try: os.remove(os.path.join(h, 'state', 'guardian.jsonl'))
    except OSError: pass
    g = GD.Guardian(h, api_factory=lambda k, s: Api(), notify=lambda t: None, clock=lambda: now); g.audit(); g.audit()
    nk = [json.loads(l)['ev'] for l in open(os.path.join(h, 'state', 'guardian.jsonl'), encoding='utf-8')].count('audit_no_keys')
    check('F4. the guardian process (enforce.headroom shadow): audit() reads every live account with its own exchange reader, writes ev audit and audit_would (each finding, the '
          'reduction it would demand) and cancels nothing; off: no audit and no record; an account without keys is said once an hour, not every minute',
          res['shadow'][0] and res['shadow'][0][0]['findings'] and 'audit' in res['shadow'][1] and 'audit_would' in res['shadow'][1] and not Api.cancelled
          and res['off'][0] is None and not res['off'][1] and nk == 1, (res, nk))


def resume_cap():
    t = 1.8e9; R_ = []
    a1 = TS.resume_allowed(R_, t, t - 1000); R_.append(t)
    a2 = TS.resume_allowed(R_, t + 3600, t + 2000); R_.append(t + 3600)
    a3 = TS.resume_allowed(R_, t + 7200, t + 5000)
    a4 = TS.resume_allowed(R_, t + 86400 + 10, t + 80000)
    a5 = TS.resume_allowed([], t, t - 100)
    A = SP.synth_minutes(120, seed=8, sig=.0012); rows = SP.synth_rows(A); tgt = {d: x for d, _, x in rows}
    r = SP.d86_on(A, tgt, caps=(85., 250., 1000.), seeds=1)
    ok = all(x['crossings'] == 0 and x['max_auto_24h'] <= 2 and x['money_auto'] == 0 and x['core_refused_by_sleeve'] == 0 and x['core_refused'] == 0 for v in r.values() for x in v)
    check('F5. the automatic-resume cap (M3, with M6): a data-integrity REDUCING resumes by itself only after its cause has been clear 15 minutes and at most 2 times in a rolling day, '
          'the third needs the owner; D8.6 per sleeve on synthetic minutes (the research\'s account model with the bot\'s pretrade.headroom and tradestate.resume_allowed: two sleeves '
          'firing at once, partial fills, stale-data episodes, planted money-rule halts, restarts): no buy fill above the hard cap, at most 2 automatic resumes a rolling day, none '
          'after a money-rule halt, and no core buy refused, by a sleeve\'s resting buy or otherwise',
          a1 == (True, None) and a2 == (True, None) and a3 == (False, 'needs_owner') and a4 == (True, None) and a5 == (False, 'wait_clear') and ok, (a1, a2, a3, a4, a5, r))
    r2 = SP.d86(seeds=2)
    if r2 is None:
        check('F6. D8.6 on the stored minutes 2021-2024: skipped (no minute store in this folder: the CI); F5 runs the same harness on synthetic minutes', True); return
    ok2 = all(x['crossings'] == 0 and x['max_auto_24h'] <= 2 and x['money_auto'] == 0 and x['core_refused_by_sleeve'] == 0 and x['core_refused'] == 0 for v in r2.values() for x in v)
    check(f"F6. D8.6 (PAT-H10V) per sleeve on the stored minutes 2021-2024 at 85, 250 and 1,000 USD, 2 seeds: 0 fills above the hard cap, at most 2 automatic resumes a rolling day, 0 "
          f"after a money-rule halt, 0 core buys refused (the whole-account reference brake would have refused "
          f"{sum(x['ref_would_refuse_core'] for v in r2.values() for x in v)} core buys with a sleeve's buy resting: D8.6's finding)", ok2, r2)


sect('headroom_pure', headroom_pure)
sect('headroom_bot', headroom_bot)
sect('guardian_audit', guardian_audit)
sect('resume_cap', resume_cap)


# ================================================================ G. D13.2: the jump sentinel (records only)
def sentinel():
    vol = dict(sigma_d=.02, slots=[1. / 288] * 288)
    em0 = (T0 // 60) + 4
    def pair(c1, b1, n1, z_thr=11.5):
        R = RF.fresh()
        RF.sentinel_step(R, mrow(em0, 70000. - 4, 70000. + 4, bs=70000., bn=69980.), vol, z_thr)
        return R, RF.sentinel_step(R, mrow(em0 + 5, c1 - 4, c1 + 4, bs=b1, bn=n1), vol, z_thr)
    R1, g = pair(70000. * 1.02, 70000., 69980.)
    R2, j = pair(70000. * .98, 70000. * .98, 69980. * .98)
    R3, s = pair(70000., 70000. * 1.02, 69980.)
    R4, q = pair(70000. * 1.005, 70000. * 1.005, 69980. * 1.005)
    R5 = RF.fresh(); RF.sentinel_step(R5, mrow(em0, 69996., 70004., bs=70000., bn=69980.), None); na = RF.sentinel_step(R5, mrow(em0 + 5, 69996., 70004., bs=70000., bn=69980.), None)
    check('G1. the jump sentinel (D13.2, records only): z = |the 5-minute log return| / (sigma_day x sqrt(the slot\'s share)); above 11.5 on CEX.IO alone it is a glitch, on Bitstamp and '
          'Binance a real jump (the sleeves\' cool-off recorded, the core never held); a Bitstamp-only spike is neither; a 0.5% move is under the threshold; without the engine\'s '
          'expected volatility it is n/a (said, never a silent pass)',
          g and g.get('kind') == 'glitch' and j and j.get('kind') == 'jump' and R2.get('jump_until') and s and s.get('kind') is None and q and q.get('kind') is None
          and na == dict(na=True) and R1['sent_n']['glitch'] == 1 and R2['sent_n']['jump'] == 1, (g, j, s, q, na))
    import numpy as np
    r = np.random.default_rng(3); n = 288 * 90; t = (T0 // 86400) * 86400 + 300 * np.arange(1, n + 1)
    c = 30000. * np.exp(np.cumsum(r.normal(0., .0015, n)))
    v = RF.vol(list(zip(t.tolist(), c.tolist())))
    check('G2. the sentinel\'s inputs (the engine\'s once-a-day refprice.vol on Bitstamp 5-minute closes): 288 slot shares summing to 1 and a positive sigma_day near the sample\'s own',
          v and len(v['slots']) == 288 and abs(sum(v['slots']) - 1.) < 1e-6 and .005 < v['sigma_d'] < .05, v and dict(sigma_d=v['sigma_d'], n_days=v['n_days']))
    vol_ = dict(sigma_d=.012, slots=[1. / 288] * 288)
    f0 = SC._feed
    def f1(E, bs_t=None):
        f0(E, bs_t); E.plan['ref_vol'] = vol_; E.bot.set_plan(E.plan)
    SC._feed = f1
    try: rs = SC.run('stop')
    finally: SC._feed = f0
    rc = b3_records(rs['bot']); r0 = SC.run('stop', enforce=dict(B3_SHADOW, sentinel='off'))
    check('G3. the sentinel in the executor (the scenario with the engine\'s expected volatility in the plan): the CEX.IO-only spike is recorded as a glitch and the real jump as a jump '
          '(sentinel_glitch, sentinel_jump), and nothing else changes (the orders of the fixture); without the volatility it says n/a once a day; off: no sentinel record',
          rc.get('sentinel_glitch', 0) >= 1 and rc.get('sentinel_jump', 0) >= 1 and SC.canon(rs) == FIX['modes']['stop'] and not b3_records(r0['bot']).get('sentinel_na')
          and not b3_records(r0['bot']).get('sentinel_glitch'), (rc, b3_records(r0['bot'])))


sect('sentinel', sentinel)


# ================================================================ H. properties: exits never blocked, no risk raised, restart, the core unchanged
def properties():
    rng = random.Random(20261222); bad_exit = []; bad_raise = []; n = 0
    for i in range(3000):
        px = 70000. * math.exp(rng.gauss(0, .02)); bid = px - rng.uniform(1, 40); ask = px + rng.uniform(1, 40)
        cc = cctx(bid=bid, ask=ask, ref=px * math.exp(rng.gauss(0, .01)), w1=rng.uniform(.001, .01), w2=rng.uniform(.002, .02), vel_ref=rng.choice((0., .03)), vel_mid=rng.choice((0., .03)),
                  cool=rng.choice((None, 1.8e9 + 900)), l1=dict(l1a=rng.random() < .3, l1b=rng.random() < .2), ok=rng.random() > .1)
        fl = dict(tripped=rng.choice((None, dict(why='ratio'))), turnover=rng.choice(({}, dict(used=1e9, cap=10.))), cons=rng.choice((None, dict(id='c', intended=.001, used=.01, used_hi=.01, children=40, k=20, win_used=1e9, win_used_hi=1e9, win_plan=1., lot=.00026))))
        hr = rng.choice((dict(caps={}, of={}, lot_usd=10.), dict(caps={'acct': dict(cap_usd=10., mo_usd=5., exp_usd=1e6, expl_usd=0.)}, of={'core': ['acct'], 'harvest': ['acct']}, lot_usd=10.), None))
        held = rng.uniform(.001, .02); tgt = held * rng.uniform(0, .9)
        sl = rng.choice(('core', 'harvest')); q = round(rng.uniform(.0003, held), 8)
        base = dict(books=dict(core=held if sl == 'core' else 0., harvest=held if sl == 'harvest' else 0., bid=0., swing=0., lab=0., manual=0.), free_btc=held, bot_free_btc=held,
                    explained=dict(core=dict(buy=tgt, sell=tgt, decision='d1')) if sl == 'core' else {})
        e_ = PT.check(order(side='sell', qty=q, sleeve=sl, price=rng.choice((bid * .9, bid, ask * 1.5))), ctx0(collar=cc, flow=fl, headroom=hr, **base)); n += 1
        if e_['exit'] and not e_['allow']: bad_exit.append((i, e_['codes']))
        ob = order(side='buy', qty=round(rng.uniform(.0003, .003), 8), sleeve='core', price=rng.choice((bid, ask, ask * 1.02, bid * .98)))
        cb = dict(explained=dict(core=dict(buy=.01, sell=.01, decision='d1')))
        w = PT.check(ob, ctx0(collar=cc, flow=fl, headroom=hr, **cb))
        wo = PT.check(ob, ctx0(na={'dup_intent': 'x', 'envelope': 'x', 'clock': 'x', 'collar': 'provider_off:collar', 'flow': 'provider_off:flow_brake', 'headroom': 'provider_off:headroom'}, collar=None, flow=None, headroom=None, **cb))
        if w['allow'] and not wo['allow']: bad_raise.append((i, wo['codes']))
    check(f'H1. on {n} random states (any collar context, velocity, cool-off, L1 flags, a tripped brake, a blown turnover cap, a conservation breach, a headroom breach, missing contexts): '
          f'an exit is never denied (0.1-3), and B3 never lets through an order the gate without B3 would deny (it only adds denials: no real-money risk raised)', not bad_exit and not bad_raise, (bad_exit[:3], bad_raise[:3]))
    # restart: the minute book, the ladder and the brake are persisted with the books and read back
    r = SC.run('stop'); b = r['bot']; b._persist()
    b2 = LB.LiveBot(b.home, cfg=b.cfg, notify=lambda t: None, clock=b.clock, sim_quote=lambda: dict(b.last_quote), log=lambda *a: None)
    if isinstance(b.st.get('headroom_pub'), dict): b.st['headroom_pub']['booted_t'] = None          # the one field a new process must not keep: the first sync of the process before it (M6)
    same = all(json.dumps(b.st.get(k), sort_keys=True, default=str) == json.dumps(b2.st.get(k), sort_keys=True, default=str) for k in ('ref', 'venue_l', 'flow', 'headroom_pub'))
    check('H2. a restart neither loses a band nor re-arms anything: the collar\'s minute book (bands, hours, cool-off), the venue ladder (flags, episodes, the stale run) and the flow '
          'brake (EWMAs, pending acks, the day\'s turnover) are sections of state.json and read back as they were',
          same and RF.valid(b2.st.get('ref')) and VW.valid(b2.st.get('venue_l')) and (b2.st.get('flow') or {}).get('brake'), [k for k in ('ref', 'venue_l', 'flow') if json.dumps(b.st.get(k), sort_keys=True, default=str) != json.dumps(b2.st.get(k), sort_keys=True, default=str)])


def replay_core():
    rows = RP.days(start='2020-02-15', end='2020-04-15') + RP.days(start='2021-05-01', end='2021-06-10')
    R0 = [RP.run(cap, rows, enforce=dict(gate='shadow', **B3_OFF)) for cap in (85., 250., 1000.)]
    R1 = [RP.run(cap, rows, enforce=dict(gate='shadow')) for cap in (85., 250., 1000.)]
    S1 = RP.summary(R1)
    same = [(a['final_eq'], a['core_btc'], a['clean']) == (b_['final_eq'], b_['core_btc'], b_['clean']) for a, b_ in zip(R0, R1)]
    check(f"H3. the executor itself on V7ns's daily targets ({S1['days']} decision-days incl. March 2020, at 85, 250 and 1,000 USD) with B3 at its defaults: 0 legitimate core orders "
          f"would-denied ({S1['clean']} core orders, {S1['waits']} settle waits) and the core's orders, its BTC and the final equity identical to B3 off (the core's V7ns path is unchanged)",
          S1['false'] == 0 and all(same) and S1['clean'] >= 30, (S1, same, [x for r in R1 for x in r['false']][:5]))


sect('properties', properties)
sect('replay_core', replay_core)


# ================================================================ K. D3 and D4 (the CI bots) on B3
def ci_bots():
    ci = os.path.join(here, '..', 'tools', 'ci'); sys.path.insert(0, ci)
    import switchcov as SW, gapreg as GR
    F = SW.check(os.path.join(here, '..'))
    mine = [f for f in F if f['where'] in {'enforce.' + k for k in B3}]
    und = [f for f in F if f['rule'] == 'undeclared']
    check('K1. D3 on the tree: every switch the code reads is declared; every B3 switch is exercised off and on (or shadow) by a test', not und and not mine, (und[:3], mine))
    G = GR.check(os.path.join(here, '..'))
    blk = [f for f in G if f.get('block')]; unc = sorted(f['where'] for f in G if f['rule'] == 'fault_uncovered')
    check('K2. D4 on the tree: every gate code is registered and every fault class of the gate\'s registry has a check; B3\'s classes (touch off, x10, a CEX.IO-only spike, a resend '
          'storm, lost acks, fills not fed back, unexplained exposure near a cap) are covered; none is left uncovered since S2C built the duplicate intent and the envelope',
          not blk and set(unc) == set() and {'touch_off', 'resend_storm', 'fills_not_fed_back', 'unexplained_near_cap'} <= set(PT.FAULTS), (blk[:3], unc))


sect('ci_bots', ci_bots)
SC.cleanup()
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
