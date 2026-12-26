"""V0.11 stage 1, batch F4 (ops, alerts and measurement): the field bugs and proposals FB-15..FB-20 of the owner's V0.10 run.
FB-19: execution showed -129 bp against a 30 bp model with a measured fee of 0% (6 fills). Reproduced below with the harvest ladder's own fills
(the stage-0 report gives -195 bp against 30): every fill was measured against the mid when its order was SENT, so a resting level order (a
harvest step, a range buy) counted the level's distance as an execution gain, and the model took the declared taker fee while only the maker
fee was measured. Now a level order is measured against its own limit, a stale or Bitstamp send mid is no benchmark, and the model is each
fill's measured fee + 5 bp. Constructed fills check the benchmark, the sign, the units, the fee and partial fills.
FB-20: dollars held with no open order. Every held or set-aside dollar is named with its owner (a sleeve's order, an order outside the bot, the
harvest's cash, a waiting request's reserve, a chase, buys after the balance read, the core); dollars with no owner on two fresh reads alert.
FB-16: the account loss stop of the real-money sleeves and the core's deviations from V7ns: shadow by default (would-stop records, orders
identical), 'on' only by the owner's click (entries of the sleeves denied, exits never; a core above V7ns comes down to it, never up).
FB-17: 0 backups on the owner's PC: reproduced (the heavy-job slot at 356 MB free never runs it); now a first backup 2 minutes after the start,
written to the disk, opened and checked, retried, shown on the pages. The post-only/taker check gets a clear prompt (never automatic).
FB-18: an upgrade backs up the state first, undoes a half swap, and ROLLBACK.cmd puts the previous program back (fake installs).
FB-15: critical events are kept in an outbox until a phone channel delivers them, shown on every page meanwhile; a setup card with a test.
Each check fails on the stage-0 code and passes on the change; each switch off gives stage 0 back. Throwaway folders, mock amounts, a local
mock of Telegram: no internet, no keys, no real orders."""
import os, sys, json, time, threading, http.client, traceback, tempfile, subprocess, zipfile, shutil, re, tracemalloc
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, tools as TL, upgrade as UPG, health as HLT, consent as CNSN, gapaudit as GA
try: import outbox as OBX                 # new in F4 (on the stage-0 code its checks fail one by one)
except ImportError: OBX = None


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1200:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


# ================================================================ FB-19: the execution measurement
def env_hv(fee=0., **safety):
    E = Env(usd=300., px=70000., safety=safety); b = E.bot; b.venue.fm = fee; b.venue.ft = fee; E.harvest_on(100.); return E


def hv_fills(E):
    E.step(2); E.LOW[0] = 68500.; E.step(3)                                            # the first level (2% under) fills
    lv2 = min(l['ent'] for l in E.lots()) * .975; E.LOW[0] = lv2; E.step(3)           # the next level
    E.P[0] = 71500; E.HIGH[0] = 72500; E.step(5)                                       # a lot's target sell fills
    return E


def fb19_field():
    E0 = hv_fills(env_hv(0., exec_measure_v2=False)); r0 = E0.bot.cost_report()
    E1 = hv_fills(env_hv(0.)); b = E1.bot; r1 = b.cost_report(); fm = b.fee_model()
    check('FB-19a. reproduced: the harvest ladder\'s fills with a 0% fee measured from the balance: stage 0 reports an execution cost far below zero against a '
          f'30 bp model (the field report: -129 against 30; here {r0.get("cost_bp")} against {r0.get("model_bp")}), because its resting level orders are measured from the '
          'mid when they were sent and the model takes the declared taker fee',
          r0.get('cost_bp') is not None and r0['cost_bp'] < -100 and r0.get('model_bp') == 30. and fm['maker'] == 0. and fm.get('observed') == 0. and r1.get('v2') is True, (r0, fm))
    lv = r1.get('level') or {}
    check('FB-19b. with exec_measure_v2 the same fills cost about nothing (the level orders filled at their own limit, the taker sell crossed at the touch), the '
          'level\'s distance from the send mid is shown apart (not a cost), and the model is the measured maker fee (0) for the maker fills + 5 bp',
          r1.get('v2') is True and abs(r1['cost_bp']) < 5 and lv.get('fills', 0) >= 2 and lv.get('dist_bp') is not None and lv['dist_bp'] < -100 and lv.get('vs_limit_bp') is not None and abs(lv['vs_limit_bp']) < 1
          and r1['model_bp'] < 30 and r1.get('stale_ref') == 0, r1)
    C = [c for c in b.st['costs'] if c.get('mode') == 'live']
    check('FB-19c. each cost row now carries what a benchmark needs: the order\'s limit, the send mid\'s age and source, the mid when the fill was seen, and '
          'whether it was a chase (stage 0: only the send mid)', C and all('limit' in c and 'mid_age' in c and 'mid_fill' in c and 'chase' in c for c in C)
          and all('limit' not in c for c in E0.bot.st['costs']), C[:2])


def mk_cost(side, px, mid, qty=.001, fee_rate=0., rest=True, chase=False, arr=None, limit=None, mid_age=0., mid_src=None, sleeve='harvest', t=1_800_000_000, cid='x'):
    return dict(t=t, sleeve=sleeve, side=side, qty=qty, px=px, mid=mid, fee=fee_rate * qty * px, fee_rate=fee_rate, maker=None, mode='live', cid=cid, rest=rest, arr=arr,
                chase=chase, limit=limit if limit is not None else px, mid_age=mid_age, mid_src=mid_src, mid_fill=px, fee_verified=True)


def fb19_constructed():
    E = Env(usd=300., px=70000.); b = E.bot; b.st['fees'] = [.0025, .0025]
    # six harvest fills, as the field report's: three buys 1.3% under the send mid, three sells 1.3% above it, all resting, a 0% fee checked
    C = [mk_cost('buy', 70000 * .987, 70000, cid=f'b{i}') for i in range(3)] + [mk_cost('sell', 70000 * 1.013, 70000, cid=f's{i}') for i in range(3)]
    b.st['costs'] = [dict(c, t=E.T[0]) for c in C]
    r1 = b.cost_report(); b.cfg.setdefault('safety', {})['exec_measure_v2'] = False; r0 = b.cost_report(); b.cfg['safety'].pop('exec_measure_v2')
    check('FB-19d. constructed: 6 level fills at 1.3% from the send mid, fee 0% measured: stage 0 says -130 bp against a 30 bp model; now 0 bp against 5 bp (the '
          'measured maker fee + 5 bp), the -130 bp shown as the levels\' distance', abs(r0['cost_bp'] + 130) < .5 and r0['model_bp'] == 30.
          and abs(r1['cost_bp']) < .01 and abs(r1['model_bp'] - 5.) < .01 and abs(r1['level']['dist_bp'] + 130) < .5, (r0.get('cost_bp'), r0.get('model_bp'), r1.get('cost_bp'), r1.get('model_bp'), r1.get('level')))
    # execution orders: a chase sell filled 10 bp under its send mid (a cost, +10), a crossing buy 5 bp over it (+5); a stale send mid (10 minutes old,
    # 2% away) and a Bitstamp start value are no benchmark; units: a 0.1% fee is 10 bp; a partial fill in two pieces weighs by value
    t0 = E.T[0]
    X = [mk_cost('sell', 70000 * .999, 70000, rest=False, chase=True, arr=70000, cid='c1', sleeve='core', t=t0),
         mk_cost('buy', 70000 * 1.0005, 70000, rest=False, cid='c2', sleeve='core', fee_rate=.001, t=t0),
         mk_cost('buy', 70000 * 1.02, 70000, rest=False, cid='c3', sleeve='core', mid_age=600., t=t0),
         mk_cost('buy', 70000 * .98, 70000, rest=False, cid='c4', sleeve='core', mid_src='bitstamp', t=t0),
         mk_cost('buy', 70070., 70000, qty=.003, rest=False, cid='c5', sleeve='core', t=t0), mk_cost('buy', 70140., 70000, qty=.001, rest=False, cid='c5', sleeve='core', t=t0)]
    b.st['costs'] = X; r = b.cost_report(); ex = r.get('exec') or {}
    w = [.001 * 70000 * .999, .001 * 70000 * 1.0005, .003 * 70070, .001 * 70140]; sl = [10., 5., 10., 20.]; fe = [0., 10., 0., 0.]
    want_cost = sum((a + f) * x for a, f, x in zip(sl, fe, w)) / sum(w)
    check('FB-19e. constructed execution fills: the sign (a sell under its mid and a buy over it are costs), the units (a 0.1% fee = 10 bp), two pieces of one partial '
          f'fill weighted by value, and a stale (600 s) or Bitstamp send mid left out and counted (stale_ref 2): cost {r.get("cost_bp")} = {want_cost:.2f}',
          r.get('stale_ref') == 2 and r.get('measured') == 4 and abs((r.get('cost_bp') or 0) - want_cost) < .02 and abs(ex.get('slip_bp') - sum(a * x for a, x in zip(sl, w)) / sum(w)) < .02, r)


def fb19_20_equiv():
    def run(hm, **sw):
        E = env_hv(0., **sw); E.bot.st['halt_mode'] = hm; hv_fills(E); V = E.bot.venue; ob = V.balances
        def bal2(ob=ob):
            r = ob(); r['USD']['hold'] += 3.; return r
        V.balances = bal2
        for _ in range(4): E.step(1, dt=130)
        return [(o['side'], round(o['qty'], 8), round(o['price'], 2), o['status']) for o in V.ords.values()], E.bot
    eq_ = {}
    for hm in ('warn', 'entry', 'stop'):
        o0, _ = run(hm, exec_measure_v2=False, usd_owners=False); o1, b1 = run(hm)
        eq_[hm] = o0 == o1 and bool(b1.st.get('usd_owners')) and b1.cost_report().get('v2') is True
    check('FB-19f/20f. the measurement and the dollar ledger change no order: the same path with exec_measure_v2 and usd_owners on (both recording) or off gives the '
          'same orders, under each halt mode', all(eq_.values()), eq_)


sect('FB-19 field', fb19_field)
sect('FB-19/20 equivalence', fb19_20_equiv)
sect('FB-19 constructed', fb19_constructed)


# ================================================================ FB-20: dollars held with no open order
def fb20():
    E = env_hv(0.); b = E.bot; E.step(3); E.step(2, dt=130)          # a holds check after the harvest's buy rests (every 120 s)
    O = b.st.get('usd_owners') or {}; R = {r['owner']: r for r in O.get('rows') or []}
    check('FB-20a. the dollar ledger: every dollar of the account named (the harvest\'s resting buy as its sleeve\'s order, the harvest\'s cash not on an order, '
          'the rest free for the core of V7), the parts add up to the exchange\'s total, and the core\'s free part is what the sleeves may spend (free_usd)',
          O.get('ok') is True and abs(sum(r['usd'] for r in O['rows']) - O['total']) < .02 and 'harvest' in R and 'core' in R and abs(R['core']['usd'] - b.free_usd()) < .05
          and any(r['kind'] == 'exchange' and r.get('sleeve') == 'harvest' for r in O['rows']), O)
    b.hv_set_reserve(False)                 # (nothing waits)
    # a waiting request's reserve (V0.10) is owned by the request; with the engine's list of waiting requests empty it has no owner
    b.st['harvest']['real']['lots'] = []; b.st['harvest']['mode'] = 'shadow'; b.st['harvest'].pop('real', None); b.hv_set_reserve(True, 40.)
    O1 = b.usd_owners(); O2 = b.usd_owners(gov={})
    check('FB-20b. a waiting harvest request\'s reserve (hv_reserve, V0.10) is named as the request\'s; a reserve no waiting request asks for has no owner',
          any(r['owner'] == 'request' and r['usd'] > 39 for r in O1['rows']) and any(r['owner'] == 'none' and r['kind'] == 'bot' for r in O2['rows']) and O2['no_owner_usd'] > 39, (O1['rows'], O2['rows']))


def fb20_race():
    res = {}
    for sw in (False, True):
        E = env_hv(0., usd_owners=sw); b = E.bot; E.step(3); V = b.venue; ob = V.balances; n = [0]
        def bal1(ob=ob, n=n):
            r = ob(); n[0] += 1
            if n[0] == 1: r['USD']['hold'] += 6.        # one read only: an order that filled between the balance read and the order list
            return r
        V.balances = bal1; E.step(1, dt=130); V.balances = ob
        for _ in range(4): E.step(1, dt=130)
        res[sw] = [e['text'] for e in b.st['events'] if 'בלי פקודה פתוחה' in e['text'] or 'בלי בעלים' in e['text']]
    check('FB-20c. a hold seen on one balance read only (a race between the balance read and the order list) is no alarm now; stage 0 warned at once',
          res[False] and not res[True], res)


def fb20_noowner():
    E = env_hv(0.); b = E.bot; E.step(3); crit = []
    b.notify = type('N', (), {'__call__': lambda s, t: E.msgs.append(t), 'critical': lambda s, k, t: crit.append((k, t))})()
    V = b.venue; ob = V.balances
    def bal2(ob=ob):
        r = ob(); r['USD']['hold'] += 12.5; return r
    V.balances = bal2
    for _ in range(6): E.step(1, dt=130)
    ev = [e['text'] for e in b.st['events'] if 'בלי בעלים' in e['text']]; bl = [x for x in blocks(b) if x.get('code') == 'usd_no_owner']
    check('FB-20d. 12.50$ the exchange holds with no open order on two fresh reads: one alert that names the amount and every other owner (the harvest\'s order and '
          'cash, the core), as a critical event (the outbox), and a line in the block ledger (usd_no_owner); nothing is blocked',
          len(ev) == 1 and '12.50$' in ev[0] and 'קציר' in ev[0] and bl and any(k == 'owner' for k, _ in crit) and not b.st['halts'], (ev, bl[:1], crit))
    check('FB-20e. stage 0 items the ledger builds on are merged: S0-05 hv_release_v2, S0-06 one_free_usd, S0-09 usd_reconcile (switches on), and the code is registered',
          all(src('livebot.py').count(f"{k}=(True") >= 1 for k in ('hv_release_v2', 'one_free_usd', 'usd_reconcile')) and 'usd_no_owner' in GA.GATES)


sect('FB-20 ledger', fb20)
sect('FB-20 race', fb20_race)
sect('FB-20 no owner', fb20_noowner)


# ================================================================ FB-16: the account loss stop
def ls_run(mode, set_on=False, pct=1., path=None, halt=None, **kw):
    sf = dict(loss_stop_pct=pct)
    if mode is not None and not set_on: sf['loss_stop'] = mode
    E = Env(usd=300., px=70000., safety=sf, **kw); b = E.bot; b.venue.fm = 0.; b.venue.ft = 0.
    if halt: b.st['halt_mode'] = halt
    if set_on: r = b.set_loss_stop('on', confirm=CNSN.CLICK); assert r.get('ok'), r
    if not kw.get('core_target'): E.harvest_on(100.)
    for p in path or [70000, 69000, 68000, 67000, 66000, 65000, 64000, 63000, 62000]:
        E.P[0] = p; E.LOW[0] = p - 300; E.step(3)
    return E


def ords(E): return [(o['side'], round(o['qty'], 8), round(o['price'], 2)) for o in E.bot.venue.ords.values()]


def fb16_shadow():
    Eo = ls_run('off'); Es = ls_run(None); b = Es.bot; L = b.st.get('loss_stop') or {}
    bl = [x for x in blocks(b) if x.get('code') == 'loss_stop_would']
    check('FB-16a. shadow by default: the same falling path gives the same orders as with the stop off (shadow changes nothing), and records the would-stop: the '
          'drop against V7ns from its best point over the limit (1% here), one event with the cost against V7ns, and would-deny lines (loss_stop_would) for the harvest\'s entries',
          ords(Eo) == ords(Es) and L.get('breached') and L['breached'].get('mode') == 'shadow' and L.get('cum') is not None and L['cum'] < 0 and L['dd'] >= L['limit']
          and any('היה עוצר' in e['text'] for e in b.st['events']) and any(x.get('sleeve') == 'harvest' for x in bl) and not Eo.bot.st.get('loss_stop'),
          (len(ords(Eo)), len(ords(Es)), {k: L.get(k) for k in ('cum', 'dd', 'limit', 'breached')}, len(bl)))
    eq_ = {}
    for hm in ('warn', 'entry', 'stop'):
        Es_ = ls_run(None, halt=hm); eq_[hm] = ords(ls_run('off', halt=hm)) == ords(Es_) and bool((Es_.bot.st.get('loss_stop') or {}).get('breached'))
    check('FB-16a2. shadow-equivalence under each halt mode (warn, the owner\'s; entry; stop, the CI\'s): the orders with the stop in shadow (and breached) equal those with it off', all(eq_.values()), eq_)
    check('FB-16b. the default is shadow (never on) in the executor and in config.example.json; on is refused from the generic safety switch',
          LB.V006_SAFE['loss_stop'][0] == 'shadow' and json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))['live']['safety']['loss_stop'] == 'shadow'
          and b.set_safety('loss_stop', 'on').get('ok') is False and b._ls_mode() == 'shadow')


def fb16_on():
    E = Env(usd=300., px=70000.); b = E.bot
    r1 = b.set_loss_stop('on'); r2 = b.set_safety('loss_stop', 'on')
    check('FB-16c. on only by the owner\'s click: without the click\'s approval it is refused (and from the generic safety switch too); off needs a reason',
          r1.get('ok') is False and r2.get('ok') is False and b._ls_mode() == 'shadow' and b.set_safety('loss_stop', 'off').get('ok') is False and b._ls_mode() == 'shadow', (r1, r2))
    Es = ls_run(None); Eon = ls_run(None, set_on=True); b = Eon.bot
    bs = sum(1 for o in ords(Es) if o[0] == 'buy'); bo = sum(1 for o in ords(Eon) if o[0] == 'buy'); bl = [x for x in blocks(b) if x.get('code') == 'loss_stop']
    sells = [o for c, o in b.venue.ords.items() if o['side'] == 'sell' and o['status'] == 'open']
    check('FB-16d. on (after the click) and breached: no new harvest buys (code loss_stop in the ledger), while the open lots keep their sell orders (exits are never '
          'blocked); the breach is a halt-kind critical event', bo < bs and bl and len(sells) >= len(b.st['harvest']['real'].get('lots') or []) and sells
          and any(e['kind'] == 'halt' and 'עצירת הפסד' in e['text'] for e in b.st['events']), (bs, bo, len(bl), len(sells)))
    r3 = b.loss_stop_reset(); r4 = b.loss_stop_reset(confirm=CNSN.CLICK)
    check('FB-16e. a reset while on and breached lets the sleeves in again, so it needs the click too; after it the measure starts again', r3.get('ok') is False and r4.get('ok') is True
          and not (b.st.get('loss_stop') or {}).get('breached') and (b.st['loss_stop'].get('cum') == 0.), (r3, r4))


def core_run(mode, ct, v7, path, pct=1.):
    E = Env(usd=300., px=70000., core_target=ct, safety=dict(loss_stop=mode, loss_stop_pct=pct)); b = E.bot; b.venue.fm = 0.; b.venue.ft = 0.
    E.plan['twin']['v7_target'] = v7
    for _ in range(6): E.LOW[0] = E.P[0] - 200; E.HIGH[0] = E.P[0] + 200; E.step(2, dt=900)
    for p in path:
        E.P[0] = p; E.LOW[0] = p - 200; E.HIGH[0] = p + 200; E.step(2, dt=900)
    for _ in range(8): E.LOW[0] = E.P[0] - 200; E.HIGH[0] = E.P[0] + 200; E.step(2, dt=900)
    q = b.venue.quote(); return E, b.st['core']['btc'] * q['mid'] / b.equity(q)


def fb16_core():
    down = [69000, 68000, 67000, 66000, 65000]
    Es, xs = core_run('shadow', .6, .4, down); Eo, xo = core_run('on', .6, .4, down)
    check('FB-16f. the core\'s deviation from V7ns counts (core 60% against V7ns 40% on a falling price): shadow records the would-stop and keeps the core at 60%; on '
          f'brings it down to the V7ns target (shadow {xs:.3f}, on {xo:.3f})', (Es.bot.st.get('loss_stop') or {}).get('breached') and abs(xs - .6) < .03 and abs(xo - .4) < .03, (xs, xo))
    Eb, xb = core_run('on', .3, .4, [71000, 72000, 73000, 74000, 75000, 76000, 77000, 78000], pct=.5)
    check(f'FB-16g. a core BELOW V7ns (30% against 40%) that costs on a rising price breaches the stop, and on never raises it toward V7ns ({xb:.3f}): the stop only lowers risk',
          (Eb.bot.st.get('loss_stop') or {}).get('breached') and abs(xb - .3) < .03, (xb, (Eb.bot.st.get('loss_stop') or {}).get('dd')))


def fb16_paper():
    HX.T[0] = 1_850_000_000.; bsh = HX.mk(usd=300., safety=dict(loss_stop='on')); HX.run(bsh, HX.plan(.5), n=3)
    check('FB-16h. real money only: an account in shadow mode is not measured (no state); the core and the range buy are never sleeves of the stop',
          not bsh.st.get('loss_stop') and LB.LS_SLEEVES == ('swing', 'harvest', 'lab') and bsh._loss_stop_gate('core') is None and bsh._loss_stop_gate('bid') is None)


sect('FB-16 shadow', fb16_shadow)
sect('FB-16 on', fb16_on)
sect('FB-16 core', fb16_core)
sect('FB-16 paper', fb16_paper)


# ================================================================ FB-17: the backups and the order-type check
def fake_home():
    h = tempfile.mkdtemp(prefix='f4b_'); EG.HOMES.append(h)
    for d in ('state/live', 'learn', 'data/collect', 'secrets', 'data/historical'): os.makedirs(f'{h}/{d}', exist_ok=True)
    json.dump({'mode': 'live'}, open(f'{h}/state/live/state.json', 'w')); json.dump({'port': 1, 'telegram_token': 'T', 'telegram_chat_id': 'C'}, open(f'{h}/config.json', 'w'))
    open(f'{h}/secrets/cex_keys.json', 'w').write('{"key":"K","secret":"S"}'); open(f'{h}/data/collect/x.csv', 'w').write('a,b\n1,2\n')
    return h


def fb17_repro():
    calls = []
    J = HLT.Heavy(tempfile.mkdtemp(prefix='f4j_'), full_size=True, mem_fn=lambda: dict(free_mb=356., commit_free_mb=900., proc_mb=300.)); EG.HOMES.append(J.home)
    r = J.run('auto_backup', lambda: calls.append(1) or 1, wait=600, tries=0)
    J2 = HLT.Heavy(tempfile.mkdtemp(prefix='f4j_'), full_size=False, mem_fn=lambda: dict(free_mb=9000., commit_free_mb=9000., proc_mb=300.)); EG.HOMES.append(J2.home)
    J2.sem = threading.BoundedSemaphore(1); J2.sem.acquire(); J2.running = 'lab_job'        # the owner's PC: one heavy slot (4 GB), taken by a research job
    r2 = J2.run('auto_backup', lambda: calls.append(2) or 1, wait=.5, tries=0); J2.sem.release()
    h = fake_home(); rn = TL.auto_backup_v2(h, '0.11', log=lambda *a: None)
    check('FB-17a. reproduced: the stage-0 automatic backup on the owner\'s PC (356 MB free of 4 GB): in the heavy-job slot it waits for memory with no retry chain '
          '(tries=0), and behind a long research job it is skipped, so each hourly try makes nothing: 0 backups; the new backup does not go through that slot and is made',
          r is None and r2 is None and not calls and (J.jobs.get('auto_backup') or {}).get('postponed') == 1 and not J.pending and rn and rn.get('ok'), (r, r2, calls, J.jobs.get('auto_backup'), rn))


def fb17_backup():
    h = fake_home(); big = os.path.join(h, 'data', 'collect', 'big.bin'); open(big, 'wb').write(os.urandom(24_000_000))
    tracemalloc.start(); r = TL.auto_backup_v2(h, '0.11', log=lambda *a: None); pk_new = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
    zs = [f for f in os.listdir(f'{h}/backups') if f.startswith('auto_') and f.endswith('.zip')]
    with zipfile.ZipFile(os.path.join(h, 'backups', zs[0])) as z: names = z.namelist(); cfg = json.loads(z.read('config.json'))
    st = TL.backup_status(h); lb = TL.list_backups(h)
    check('FB-17b. the automatic backup is made, opened and checked before it counts (verified), shown with its time, size and files on the backup page, the '
          'keys left out (and the Telegram token blanked) unless asked; the same day it is not made twice', r and r.get('ok') and r.get('verified') and zs and 'state/live/state.json' in names
          and not any(n.startswith('secrets/') for n in names) and cfg.get('telegram_token') == '' and st.get('verified') and st.get('last_ok') and st.get('count') == 1
          and (lb.get('auto') or {}).get('verified') and TL.auto_backup_v2(h, '0.11', log=lambda *a: None) is None and not [f for f in os.listdir(f'{h}/backups') if f.endswith('.part')], (r, st, names[:5]))
    os.remove(os.path.join(h, 'backups', zs[0]))
    tracemalloc.start(); TL.auto_backup(h, '0.11', log=lambda *a: None); pk_old = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
    TL.BACKUP_CFG['sure'] = False; lb0 = TL.list_backups(h); TL.BACKUP_CFG['sure'] = True
    check('FB-17c0. backup.sure off: the backup page\'s list as stage 0 (no automatic-backup status)', 'auto' not in lb0 and 'auto' in TL.list_backups(h))
    check(f'FB-17c. written to the disk, not built in memory: with a 24 MB file in the data the new backup peaks at {pk_new / 1e6:.1f} MB of Python memory, stage 0 at {pk_old / 1e6:.1f} MB',
          pk_new < 12e6 and pk_old > 24e6, (pk_new, pk_old))


def fb17_fail():
    h = fake_home(); m0 = TL.make_backup
    def boom(*a, **k): raise MemoryError()
    TL.make_backup = boom
    try: r = TL.auto_backup_v2(h, '0.11', log=lambda *a: None)
    finally: TL.make_backup = m0
    st = TL.backup_status(h)
    v0 = TL.verify_backup
    TL.verify_backup = lambda p, man=None: dict(ok=False, why='test')
    try: r2 = TL.auto_backup_v2(h, '0.11', log=lambda *a: None)
    finally: TL.verify_backup = v0
    left = os.listdir(f'{h}/backups')
    TL.BACKUP_CFG['auto_keys'] = True
    try: r3 = TL.auto_backup_v2(h, '0.11', log=lambda *a: None)
    finally: TL.BACKUP_CFG['auto_keys'] = False
    with zipfile.ZipFile(os.path.join(h, r3['path'])) as z: nk = [n for n in z.namelist() if n.startswith('secrets/')]
    bad = os.path.join(h, 'bad.zip'); d3 = open(os.path.join(h, r3['path']), 'rb').read(); open(bad, 'wb').write(d3[:len(d3) // 2])
    check('FB-17d. a failure is kept for the page with its reason and the next try (here: no memory), a backup that does not open is not kept (no .zip, no .part), '
          'the keys go in only when asked (backup.auto_keys), and a cut file fails the check',
          r.get('ok') is False and st.get('last_error') == 'חסר זיכרון' and st.get('next') and r2.get('ok') is False and not left and r3.get('ok') and nk and not TL.verify_backup(bad)['ok'],
          (r, st, r2, left, nk))


def fb17_pages():
    lv = src('live.html'); en = src('engine.py')
    check('FB-17e. the post-only / taker check never ran on the owner\'s PC: the account page shows one clear prompt while the account is live and it has not run, '
          'with a button that asks the click\'s approval; the engine never runs it by itself (only the page\'s POST route calls it)',
          'id="xv_prompt"' in lv and "approve('verify_exec').then(c=>{if(c)post('verify_execution',{confirm:c})})" in lv and "const show=s.mode==='live'&&!(ev&&ev.t);" in lv
          and len(re.findall(r'\.verify_execution\(', en)) == 1 and "elif a=='verify_execution': r=bot.verify_execution() if consent_ok('verify_exec',b)" in en)


sect('FB-17 reproduce', fb17_repro)
sect('FB-17 backup', fb17_backup)
sect('FB-17 failure', fb17_fail)
sect('FB-17 pages', fb17_pages)


# ================================================================ FB-18: the safe upgrade and the rollback (fake installs)
def fake_install(root, name, v, new_key=None):
    d = os.path.join(root, name, 'BTC_Bot_Live')
    for x in ('app', 'frozen', 'tests', 'secrets', 'state/live', 'learn', 'research_V0.09'): os.makedirs(os.path.join(d, x), exist_ok=True)
    open(f'{d}/app/engine.py', 'w').write(f"PKG='BTC_Bot_Live_v{v}.zip'\n"); open(f'{d}/app/only_{v}.py', 'w').write('x'); open(f'{d}/frozen/f.py', 'w').write(v)
    open(f'{d}/secrets/cex_keys.json', 'w').write('{"key":"K1","secret":"S1"}'); open(f'{d}/learn/w.json', 'w').write('{}')
    json.dump({'mode': 'live', 'started_at': 1, 'n': 1}, open(f'{d}/state/live/state.json', 'w')); json.dump({'port': 8765, 'telegram_token': ''}, open(f'{d}/config.json', 'w'))
    ex = {'port': 8765}; ex.update({new_key: True} if new_key else {}); json.dump(ex, open(f'{d}/config.example.json', 'w'))
    open(f'{d}/README.txt', 'w').write(v); open(f'{d}/ROLLBACK.cmd', 'w').write('rem ' + v)
    return d


def fb18():
    root = tempfile.mkdtemp(prefix='f4u_'); EG.HOMES.append(root)
    old = fake_install(root, 'old', '0.09'); new = fake_install(root, 'new', '0.11', 'new_key'); os.remove(f'{old}/ROLLBACK.cmd')
    msgs = []; rc = UPG.upgrade_in_place(new, old, yes=True, out=msgs.append)
    U = os.path.join(old, 'upgrades'); zs = [f for f in os.listdir(U) if f.startswith('state_before_0.09_')] if os.path.isdir(U) else []
    names = zipfile.ZipFile(os.path.join(U, zs[0])).namelist() if zs else []
    rec = json.load(open(os.path.join(U, 'last.json'))) if os.path.isfile(os.path.join(U, 'last.json')) else {}
    check('FB-18a. an upgrade backs up the state first (state, learn and config.json in upgrades/state_before_0.09_*.zip, opened and checked), records itself '
          '(upgrades/last.json done: from, to, the program kept aside, the state backup) and keeps a copy of config.json before adding the new keys',
          rc == 0 and UPG.version_of(old) == '0.11' and zs and 'state/live/state.json' in names and 'config.json' in names and 'learn/w.json' in names and not any(n.startswith('secrets') for n in names)
          and rec.get('status') == 'done' and rec.get('from') == '0.09' and rec.get('to') == '0.11' and any(f.startswith('config_before_0.09_') for f in os.listdir(U))
          and json.load(open(f'{old}/config.json')).get('new_key') is True and UPG.upgrade_status(old).get('can_rollback'), (rc, msgs, rec, zs))
    # the rollback: the bot's state moved on after the upgrade; the previous program comes back, the state, keys and settings stay
    json.dump({'mode': 'live', 'started_at': 1, 'n': 2}, open(f'{old}/state/live/state.json', 'w'))
    msgs = []; rb = UPG.rollback(old, yes=True, out=msgs.append, stop=lambda *a: None)
    check('FB-18b. ROLLBACK.cmd: the previous program (0.09) is back, the new one kept aside to upgrade again later, and the state written after the upgrade, the keys '
          'and the settings stay; real money as it was; a second rollback has nothing to do', rb == 0 and UPG.version_of(old) == '0.09' and os.path.isfile(f'{old}/app/only_0.09.py')
          and not os.path.exists(f'{old}/app/only_0.11.py') and any(n.startswith('app_rolledback_0.11') and os.path.isfile(os.path.join(old, n, 'app', 'only_0.11.py')) for n in os.listdir(old))
          and json.load(open(f'{old}/state/live/state.json')) == {'mode': 'live', 'started_at': 1, 'n': 2} and os.path.isfile(f'{old}/secrets/cex_keys.json')
          and open(f'{old}/README.txt').read() == '0.09' and UPG.rollback(old, yes=True, out=lambda *a: None, stop=lambda *a: None) == 2
          and not UPG.upgrade_status(old).get('can_rollback'), (rb, msgs, sorted(os.listdir(old))))
    # with the state from before: the current state set aside, the old one back, real money off
    old2 = fake_install(root, 'old2', '0.09'); UPG.upgrade_in_place(new, old2, yes=True, out=lambda *a: None)
    json.dump({'mode': 'live', 'started_at': 1, 'n': 3}, open(f'{old2}/state/live/state.json', 'w'))
    rb2 = UPG.rollback(old2, yes=True, with_state=True, out=lambda *a: None, stop=lambda *a: None); s2 = json.load(open(f'{old2}/state/live/state.json'))
    check('FB-18c. --with-state: the state from before the upgrade comes back (the current one kept aside), and real money is turned off (the books from before may not '
          'match the exchange)', rb2 == 0 and s2.get('n') == 1 and s2.get('mode') == 'off' and s2.get('resume_live') is True
          and any(n.startswith('state_after_0.11') and json.load(open(os.path.join(old2, n, 'live', 'state.json'))).get('n') == 3 for n in os.listdir(old2)), (rb2, s2))
    # a state backup that fails: nothing upgraded
    old3 = fake_install(root, 'old3', '0.09'); b0 = UPG.backup_state_first
    UPG.backup_state_first = lambda *a, **k: dict(ok=False, error='test')
    try: rc3 = UPG.upgrade_in_place(new, old3, yes=True, out=lambda *a: None)
    finally: UPG.backup_state_first = b0
    check('FB-18d. without a good state backup nothing is upgraded (the old program in place, nothing kept aside)', rc3 == 4 and UPG.version_of(old3) == '0.09'
          and not any(n.startswith('app_before_') for n in os.listdir(old3)), (rc3, os.listdir(old3)))
    # a program swap that fails half way is undone
    old4 = fake_install(root, 'old4', '0.09'); ct0 = shutil.copytree
    def ct_fail(a, b, *x, **k):
        if os.path.basename(a) == 'frozen': raise OSError('disk full (test)')
        return ct0(a, b, *x, **k)
    UPG.shutil.copytree = ct_fail
    try: rc4 = UPG.upgrade_in_place(new, old4, yes=True, out=lambda *a: None)
    finally: UPG.shutil.copytree = ct0
    r4 = json.load(open(os.path.join(old4, 'upgrades', 'last.json')))
    check('FB-18e. a swap that fails half way (the frozen folder could not be copied) is undone: the old program is whole again (never half of each version), the '
          'record says failed, and there is nothing to roll back', rc4 == 5 and UPG.version_of(old4) == '0.09' and os.path.isfile(f'{old4}/app/only_0.09.py') and open(f'{old4}/frozen/f.py').read() == '0.09'
          and not os.path.exists(f'{old4}/app/only_0.11.py') and r4.get('status') == 'failed' and not UPG.upgrade_status(old4).get('can_rollback'), (rc4, r4, os.listdir(old4)))
    # a rollback while an engine holds the folder's lock (another process): refused, nothing moved
    rc5 = {}
    for nm_, sm_ in (('old5', True), ('old5b', False)):          # old5b: without the liveness check (continuity.safe_move false) only the lock refuses
        o5 = fake_install(root, nm_, '0.09'); UPG.upgrade_in_place(new, o5, yes=True, out=lambda *a: None)
        if not sm_: c5 = json.load(open(f'{o5}/config.json')); c5['continuity'] = {'safe_move': False}; json.dump(c5, open(f'{o5}/config.json', 'w'))
        p_ = subprocess.Popen([sys.executable, '-c', f"import sys,time; sys.path.insert(0,{APP!r}); import instlock as I; I.acquire({o5!r},wait_s=0); print('held',flush=True); time.sleep(30)"], stdout=subprocess.PIPE, text=True)
        try:
            p_.stdout.readline(); rc5[nm_] = (UPG.rollback(o5, yes=True, out=lambda *a: None, stop=lambda *a: None), UPG.version_of(o5))
        finally: p_.kill(); p_.wait()
    check('FB-18f. a rollback while the folder\'s engine runs (it holds engine.lock) is refused and moves nothing (by the liveness check, and by the lock itself)',
          rc5 == {'old5': (3, '0.11'), 'old5b': (3, '0.11')}, rc5)
    # switch off: V0.10's upgrade (no state backup, no record)
    old6 = fake_install(root, 'old6', '0.09'); c6 = json.load(open(f'{old6}/config.json')); c6['continuity'] = {'safe_upgrade': False}; json.dump(c6, open(f'{old6}/config.json', 'w'))
    rc6 = UPG.upgrade_in_place(new, old6, yes=True, out=lambda *a: None)
    check('FB-18g. continuity.safe_upgrade false: the V0.10 upgrade (no state backup, no record, nothing to roll back); ROLLBACK.cmd ships as a program file',
          rc6 == 0 and not os.path.isdir(f'{old6}/upgrades') and not UPG.upgrade_status(old6).get('can_rollback') and 'ROLLBACK.cmd' in UPG.PROGRAM_FILES
          and os.path.isfile(os.path.join(APP, '..', 'ROLLBACK.cmd')) and '--rollback' in open(os.path.join(APP, '..', 'ROLLBACK.cmd'), encoding='utf-8').read())


sect('FB-18', fb18)


# ================================================================ FB-15: the outbox (module)
def fb15_module():
    d = tempfile.mkdtemp(prefix='f4o_'); EG.HOMES.append(d); p = os.path.join(d, 'state', 'outbox.json'); T = [1000.]; sent = []; mode = ['fail']
    def send(t):
        if mode[0] == 'fail': raise OSError('down')
        sent.append(t); return True, None
    O = OBX.Outbox(p, send=send, configured=lambda: True, clock=lambda: T[0])
    O.put('halt', 'עצירה: בדיקה'); O.put('halt', 'עצירה: בדיקה'); O.pump()
    e = O.st['unsent'][0]; n1 = (e['tries'], e['next'])
    T[0] += 31; O.pump(); n2 = (O.st['unsent'][0]['tries'], O.st['unsent'][0]['next'])
    O2 = OBX.Outbox(p, send=send, configured=lambda: True, clock=lambda: T[0])
    mode[0] = 'ok'; T[0] += 10; d0 = O2.pump(); T[0] += 60; d1 = O2.pump()
    check('FB-15a. the outbox keeps a critical event until it is delivered: a repeat within 10 minutes is counted on the first, a failed try backs off (30 s, then 60 s), '
          'the events outlive a restart (read back from state/outbox.json), and once the channel works it is delivered once, with its repeat count',
          len(O.st['unsent']) == 1 and e['n'] == 2 and n1 == (1, 1030.) and n2 == (2, 1091.) and d0 == 0 and d1 == 1 and not O2.st['unsent'] and len(sent) == 1 and '×2' in sent[0], (n1, n2, d0, d1, sent))
    O3 = OBX.Outbox(os.path.join(d, 'o3.json'), send=send, configured=lambda: False); O3.put('engine', 'x')
    check('FB-15b. without a configured channel nothing is tried and the banner every page shows says so', O3.pump() == 0 and O3.banner()['unsent'] == 1 and O3.banner()['why'] == 'טלגרם לא מוגדר')


def fb15_guardian():
    import guardian as GD
    h = tempfile.mkdtemp(prefix='f4g_'); EG.HOMES.append(h); os.makedirs(f'{h}/state'); json.dump({'port': 1}, open(f'{h}/config.json', 'w'))
    G = GD.Guardian(h); G._tg('השומר: המנוע לא כתב דופק 15 דקות (בדיקה)'); G._tg('השומר: שני')
    O = OBX.Outbox(os.path.join(h, 'state', 'outbox.json'), send=lambda t: (True, None), configured=lambda: False)
    n1 = O.ingest(f'{h}/state/outbox_in.jsonl'); n2 = O.ingest(f'{h}/state/outbox_in.jsonl')
    h2 = tempfile.mkdtemp(prefix='f4g_'); EG.HOMES.append(h2); os.makedirs(f'{h2}/state'); json.dump({'port': 1, 'engine_safety': {'alert_outbox': False}}, open(f'{h2}/config.json', 'w'))
    GD.Guardian(h2)._tg('x')
    check('FB-15b2. the guardian (its own process, often alone when the engine is down) keeps what it could not send for the engine\'s outbox: read once each, then '
          'delivered and shown like the engine\'s own; with the switch off nothing is kept (stage 0)', n1 == 2 and n2 == 0 and len(O.st['unsent']) == 2 and O.st['unsent'][0]['text'].startswith('🛡')
          and not os.path.exists(f'{h2}/state/outbox_in.jsonl'), (n1, n2, O.st['unsent'][:1]))


sect('FB-15 module', fb15_module)
sect('FB-15 guardian', fb15_guardian)


# ================================================================ the engine: FB-15 wiring and setup, FB-16 control, FB-17 loop
home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = EG.import_engine(home)
ES_CFG = E.conf.setdefault('engine_safety', {})


class TGMock:
    """a local stand-in for api.telegram.org: getUpdates gives one chat, sendMessage is recorded (or fails with 500)"""
    def __init__(self):
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        M = self; self.sent = []; self.fail = False; self.paths = []
        class Hd(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self): self._ans()
            def do_POST(self): self._ans(self.rfile.read(int(self.headers.get('Content-Length') or 0)))
            def _ans(self, body=b''):
                M.paths.append(self.path)
                if M.fail: self.send_response(500); self.end_headers(); return
                if self.path.endswith('/getUpdates'): o = dict(ok=True, result=[dict(update_id=1, message=dict(chat=dict(id=424242), text='hi'))])
                else: M.sent.append(json.loads(body or b'{}')); o = dict(ok=True)
                b = json.dumps(o).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), Hd); threading.Thread(target=self.srv.serve_forever, daemon=True).start(); self.url = f'http://127.0.0.1:{self.srv.server_address[1]}'


TGM = TGMock(); E.TGB = TGM.url
srv = E.Srv(('127.0.0.1', 0), E.H); port = srv.server_address[1]; E.PORT = port; E.S['port'] = port; E.TOKEN = 'tokF4' + 'x' * 27
threading.Thread(target=srv.serve_forever, daemon=True).start()


def req(method, path, body=None):
    h = {'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN} if method == 'POST' else {}
    k = http.client.HTTPConnection('127.0.0.1', port, timeout=60); k.request(method, path, body=None if body is None else json.dumps(body), headers=h); r = k.getresponse(); b = r.read(); k.close()
    return r.status, (json.loads(b) if b[:1] in (b'{', b'[') else b)


def fb15_engine():
    E.conf['telegram_token'] = ''; E.conf['telegram_chat_id'] = ''
    ES_CFG['alert_outbox'] = False; q0 = E.tgq.qsize(); u0 = len(E.OB.st['unsent']); E.alert('halt', 'בדיקה: עצירה (כבוי)'); lost = E.tgq.qsize() == q0 and len(E.OB.st['unsent']) == u0
    st0, bar0 = req('GET', '/api/bar'); ES_CFG.pop('alert_outbox')
    E.alert('halt', 'בדיקה: עצירה'); E.integrity_alarms((('D', 3),))
    st1, bar1 = req('GET', '/api/bar'); _, al = req('GET', '/api/outbox')
    K = {e['kind'] for e in E.OB.st['unsent']}
    check('FB-15c. reproduced: without Telegram a critical event was simply lost in stage 0 (switch off: nothing queued, nothing kept, nothing on the pages); now it '
          'is kept in the outbox, the integrity alarm too, every page\'s top bar carries the banner (/api/bar alerts: count, why, the last one) and the control '
          'page\'s card lists it', lost and 'alerts' not in bar0 and {'halt', 'integrity'} <= K and (bar1.get('alerts') or {}).get('unsent', 0) >= 2
          and bar1['alerts']['why'] == 'טלגרם לא מוגדר' and al.get('telegram') is False and al['outbox']['unsent'] >= 2 and os.path.isfile(os.path.join(home, 'state', 'outbox.json')), (bar0, bar1.get('alerts'), K))
    # an executor's critical push (a halt) goes to the outbox; an ordinary push (a fill) stays the plain push
    n0 = len(E.OB.st['unsent']); b = LB.LiveBot(tempfile.mkdtemp(prefix='f4lb_'), cfg=dict(poll_sec=1), notify=E.notify_for('acct2', False), log=lambda *a: None); EG.HOMES.append(b.home)
    b.st['mode'] = 'live'; b._event('halt', 'עצירה: בדיקה של חשבון', push=True); b._event('fill', 'מילוי: בדיקה', push=True)
    new = E.OB.st['unsent'][n0:]
    check('FB-15d. an executor\'s critical push (a halt of real money) reaches the outbox with its account\'s name; an ordinary push (a fill) does not',
          len(new) == 1 and new[0]['kind'] == 'halt' and '[acct2]' in new[0]['text'] and 'עצירה: בדיקה של חשבון' in new[0]['text'], new)
    st_, r_ = req('POST', '/api/alerts/setup', dict(token='nope', chat_id=''))
    check('FB-15e. a token that is not a Telegram token is refused and nothing is saved', r_.get('ok') is False and not json.load(open(os.path.join(home, 'config.json'), encoding='utf-8')).get('telegram_token'), r_)
    tok = '123456789:' + 'A' * 35; un0 = len(E.OB.st['unsent'])
    st_, r_ = req('POST', '/api/alerts/setup', dict(token=tok, chat_id=''))
    cfg = json.load(open(os.path.join(home, 'config.json'), encoding='utf-8')); blank = not cfg.get('telegram_token') and not cfg.get('telegram_chat_id'); cfg = dict(cfg, **json.load(open(os.path.join(home, 'secrets', 'ops.json'), encoding='utf-8'))); _, bar2 = req('GET', '/api/bar'); _, al2 = req('GET', '/api/outbox')
    check('FB-15f. the setup card: the token only (the chat is found from the last message to the bot), saved in secrets/ops.json and no longer in config.json (V0.11 S2D, X7 S4; with enforce.security off in config.json, as stage 1: test_v011_s2d H4) and used at once, a test message sent, '
          f'and the {un0} waiting events delivered; the answers never carry the token; the banner is gone',
          r_.get('ok') is True and blank and cfg.get('telegram_token') == tok and cfg.get('telegram_chat_id') == '424242' and r_.get('delivered') == un0 and not E.OB.st['unsent']
          and any(str(m.get('chat_id')) == '424242' for m in TGM.sent) and len(TGM.sent) >= un0 + 1 and tok not in json.dumps(r_) and tok not in json.dumps(al2)
          and 'alerts' in bar2 and bar2['alerts'] is None and al2.get('telegram') is True, (r_, len(TGM.sent), bar2.get('alerts')))
    TGM.fail = True; E.alert('engine', 'בדיקה: תקלה'); q_ = E.OB.st['unsent'][-1]['next'] - time.time(); E.OB.pump(force=True); _, bar3 = req('GET', '/api/bar'); st_, rt = req('POST', '/api/alerts/test', {})
    TGM.fail = False; st_, rt2 = req('POST', '/api/alerts/test', {})
    check('FB-15g. a channel that stops answering: the event waits (the banner says the channel does not answer), the test button says it failed; when it answers '
          'again the test button delivers what waited; with Telegram set up the event also goes on the stage-0 queue at once and the outbox gives that queue '
          f'{E.OBX.QUEUED_S:.0f} s before it sends it itself', q_ > 100 and (bar3.get('alerts') or {}).get('why') == 'הערוץ לא עונה' and rt.get('ok') is False and rt2.get('ok') is True and rt2.get('delivered') == 1
          and not E.OB.st['unsent'], (bar3.get('alerts'), rt, rt2))
    c = src('control.html'); u = src('ui.js')
    check('FB-15h. the pages: the control page has the phone-alerts card (setup, test, the waiting events, the backups and the way back from an upgrade), and ui.js '
          'shows the banner on every page from /api/bar; the switch is on the safety page and in config.example.json',
          'id="alerts"' in c and "/api/alerts/setup" in c and "/api/alerts/test" in c and "getElementById('ui-alerts')" in u and 'd.alerts.unsent' in u
          and 'alert_outbox' in E.ENGINE_V006 and json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))['engine_safety']['alert_outbox'] is True)


def fb16_engine():
    _, cv = req('GET', '/api/control'); row = (cv.get('state') or {}).get('loss_stop') or {}
    st_, r1 = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='on'))
    st_, r2 = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='on', confirm=CNSN.CLICK)); m2 = E.LVB._ls_mode()
    st_, r3a = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='shadow')); m3a = E.LVB._ls_mode()
    st_, r3 = req('POST', '/api/live/loss_stop?acct=main', dict(acct='main', mode='shadow', confirm=CNSN.CLICK, reason='back to shadow: test')); m3 = E.LVB._ls_mode()      # (fix round: a reason too)
    c = src('control.html')
    check('FB-16i. the control page: a loss-stop row (mode, drop against V7ns and its limit), its consent kind (not critical), "on" refused without the click and taken '
          'with it; leaving on (back to shadow) lets the sleeves in again, so it needs the click too', row.get('mode') == 'shadow' and 'loss_stop' in cv['consent']['kinds'] and not CNSN.critical('loss_stop') and r1.get('ok') is False
          and r2.get('ok') is True and m2 == 'on' and r3a.get('ok') is False and m3a == 'on' and r3.get('ok') is True and m3 == 'shadow' and re.search(r'\bloss_stop:\{', c) and all(k in GA.GATES for k in ('loss_stop', 'loss_stop_would')), (row, r1, r2, r3))


def fb17_engine():
    E.BKS_['next'] = 0.; R_ = []; th_ = threading.Thread(target=lambda: R_.append(E.backup_tick())); th_.start(); th_.join(300)      # its own thread (it lowers its priority)
    r = R_[0] if R_ else None; st = E.TL.backup_status(home); _, lb = req('GET', '/api/tools/backups')
    m0 = E.TL.make_backup
    def boom(*a, **k): raise MemoryError()
    E.TL.make_backup = boom
    try: rf = E.TL.auto_backup_v2(home, E.PKG, force=True, log=lambda *a: None)
    finally: E.TL.make_backup = m0
    for f_ in os.listdir(os.path.join(home, 'backups')):
        if f_.startswith('auto_'): os.remove(os.path.join(home, 'backups', f_))      # today has none again: only the retry's wait keeps the tick from making one
    E.BKS_['next'] = time.time() + 600; R2 = []; th_ = threading.Thread(target=lambda: R2.append(E.backup_tick())); th_.start(); th_.join(60); r2 = R2[0] if R2 else 'x'
    en = src('engine.py')
    check('FB-17f. the engine makes the first automatic backup on its own loop (2 minutes after the start, then once a day; not the heavy-job slot), checked and shown '
          'on the backup page; after a failure the next try waits retry_min minutes', r and r.get('ok') and st.get('verified') and (lb.get('auto') or {}).get('last_ok')
          and rf.get('ok') is False and r2 is None and not [f_ for f_ in os.listdir(os.path.join(home, 'backups')) if f_.startswith('auto_')] and "if TL.BACKUP_CFG.get('sure',True): SUP.keep('backup',backup_loop)" in en
          and E.TL.BACKUP_CFG.get('first_after_s') == 120, (r, st, rf, r2))


sect('FB-15 engine', fb15_engine)
sect('FB-16 engine', fb16_engine)
sect('FB-17 engine', fb17_engine)


# ================================================================ the switches
def switches():
    cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}; s_ = cx_['live']['safety']
    ok_ = (s_.get('exec_measure_v2') is True and s_.get('usd_owners') is True and s_.get('loss_stop') == 'shadow' and s_.get('loss_stop_pct') == 3.0 and s_.get('loss_stop_min_usd') == 1.0
           and cx_['engine_safety'].get('alert_outbox') is True and cx_['backup'].get('sure') is True and cx_['backup'].get('first_after_s') == 120 and cx_['backup'].get('auto_keys') is False
           and cx_['continuity'].get('safe_upgrade') is True and 'safe_upgrade' in cx_['continuity']['_doc'] and 'sure' in cx_['backup']['_doc']
           and all(k in dv_ for k in ('engine_safety.alert_outbox', 'backup.sure', 'live.safety.exec_measure_v2', 'live.safety.usd_owners', 'live.safety.loss_stop', 'continuity.safe_upgrade'))
           and all(k in LB.V006_SAFE for k in ('exec_measure_v2', 'usd_owners', 'loss_stop', 'loss_stop_pct', 'loss_stop_min_usd')))
    check('F4. the new switches: live.safety exec_measure_v2, usd_owners (on), loss_stop (shadow, never on by default), engine_safety.alert_outbox, backup.sure and its '
          'settings, continuity.safe_upgrade (on), each explained in its section and in _doc_V0.11', ok_)


sect('switches', switches)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
