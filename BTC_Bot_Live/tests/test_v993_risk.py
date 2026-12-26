"""9.9.3 batch C5 (audit v2 stage 5.1, component 18): the Risk Authority (app/risk.py) and how the executors read plan['risk'].
Acceptance of stage 5.1: every limit is tried with an attempt to get around it, 0 get through. The authority can only block entries or
make buys smaller; it never sells and never makes anything bigger. With the defaults a single account sees no change at all."""
import os, sys, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *
import hx993 as HX
import risk as RSK, margin as MG


class FB:
    """A spot account as the authority reads it (the attributes read_spot uses)."""
    def __init__(s, name, mode='live', usd=1000., btc=0., flows=0., started=1.):
        s.name = name; s.st = dict(mode=mode, started_at=started); s.last_bal = {'USD': {'total': usd}, 'BTC': {'total': btc}}; s.last_quote = {}; s.flows = flows; s.plan_at = None
    def net_flows(s): return s.flows
    def set(s, usd=None, btc=None, flows=None):
        if usd is not None: s.last_bal['USD']['total'] = usd
        if btc is not None: s.last_bal['BTC']['total'] = btc
        if flows is not None: s.flows = flows


def RA(cfg=None, dd=True):
    # dd_block is OFF by default since 9.9.3/C8; the drawdown tests below turn it on explicitly (dd=False = the real default)
    cfg = dict(dict(dd_block=True) if dd else {}, **(cfg or {}))
    h = tempfile.mkdtemp(prefix='t993r_'); HOMES.append(h); os.makedirs(h + '/state'); msgs = []
    return RSK.Authority(h, cfg=cfg, notify=msgs.append), msgs


def dec(a, bots, px=50000., dq=None, **k): return a.decide([RSK.read_spot(b, px) for b in bots], dq, **k)


# ---- 1. defaults: one account, no change
a, msgs = RA(dd=False); b = FB('main', usd=500., btc=.01)
for _ in range(5): o = dec(a, [b])
d = o['accounts']['main']
check('1 defaults, one account: no block, size 1, no dollar ceiling (nothing changes)', d['block_entries'] is False and d['size_factor'] == 1. and d['max_buy_usd'] is None, d)
b2 = FB('sub', usd=50., btc=.02); o = dec(a, [b, b2])
check('1 defaults, two accounts with very different BTC shares: still no ceiling for either (caps are permissive)', all(v['max_buy_usd'] is None and not v['block_entries'] for v in o['accounts'].values()), o['accounts'])

# ---- 1b. the real default (C8): dd_block off - a fall of 40% warns but blocks nothing
a, msgs = RA(dd=False); x = FB('main', btc=.02, usd=0.); y = FB('sub', usd=1000.)
dec(a, [x, y]); o = dec(a, [x, y], px=10000.)
check('1b default dd_block off: a fall of 40% warns (Telegram) and blocks no entry', RSK.DEF['dd_block'] is False and o['groups']['live']['warn'] and not any(v['block_entries'] for v in o['accounts'].values()) and any('אזהרה' in m for m in msgs), (o['groups'], msgs))

# ---- 2. the drawdown budget: -25% warns, -35% blocks entries in every account of the group, back above -30% releases
a, msgs = RA(); x = FB('main', btc=.02, usd=0.); y = FB('sub', usd=1000.)
dec(a, [x, y])                                    # equity 1000 + 1000 at 50k
o = dec(a, [x, y], px=27000.)                     # main 540: the group (1540 / 2000) is -23%
check('2 a fall of 23%: no warning, no block', not o['groups']['live']['warn'] and not any(v['block_entries'] for v in o['accounts'].values()), o['groups'])
o = dec(a, [x, y], px=20000.)                     # 400 + 1000 = 1400: -30% (one bar of -26%: the price explains it, so it counts)
check('2 a fall of 30%: a warning (once, by Telegram), no block', o['groups']['live']['warn'] and not any(v['block_entries'] for v in o['accounts'].values()) and len([m for m in msgs if 'אזהרה' in m]) == 1, (o['groups'], msgs))
o = dec(a, [x, y], px=10000.)                     # 200 + 1000: -40%
check('2 a fall of 40%: new entries blocked in EVERY account of the group, also the one that holds only cash', all(v['block_entries'] for v in o['accounts'].values()) and o['groups']['live']['blocked_dd'], o['accounts'])
check('2 ... and the reason says how far from the peak', 'ירידה של 40.0%' in o['accounts']['sub']['why'][0], o['accounts']['sub']['why'])
check('2 ... and it was announced', any('אין כניסות חדשות' in m for m in msgs), msgs)
o = dec(a, [x, y], px=17500.)                     # 350 + 1000: -32.5%, between release and block
check('2 back to -32.5% (still below -30%): the block stays', all(v['block_entries'] for v in o['accounts'].values()), o['groups'])
o = dec(a, [x, y], px=22500.)                     # 450 + 1000: -27.5%
check('2 back above -30%: the block ends by itself', not any(v['block_entries'] for v in o['accounts'].values()) and not o['groups']['live']['blocked_dd'], o['groups'])
# acct and money (V0.11 S2B third fix round): records too, for which account and which money (paper or real, since when) the decision was made
# cap_set (V0.11 S2B second fix round): a record, whether an owner's cap is set at all; beside a cap the decision says cap_usd and btc too, the numbers it used
check('2 it never sells: a decision has no field that asks for a sale or a bigger size', all(set(v) <= {'v', 'group', 'block_entries', 'why', 'size_factor', 'max_buy_usd', 'dd_pct', 'warn', 'cycle_id', 't', 'cap_set', 'acct', 'money'} for v in o['accounts'].values()), o['accounts'])

# ---- 3. flow-adjusted: a withdrawal is not a loss
a, msgs = RA(); x = FB('main', usd=1000.)
dec(a, [x]); x.set(usd=600., flows=-400.); o = dec(a, [x])
check('3 a 40% withdrawal (recorded as a flow): no drawdown, no block', o['groups']['live']['dd_pct'] == 0 and not o['accounts']['main']['block_entries'], o['groups'])
x.set(usd=300.); o = dec(a, [x]); x.set(flows=-700.); o2 = dec(a, [x])
check('3 a withdrawal seen before the bot recorded it (one bar of -50%) is left out, and so is the bar that records it', o['groups']['live']['dd_pct'] == 0 and o2['groups']['live']['dd_pct'] == 0 and o2['groups']['live']['skipped'] == 2, (o['groups'], o2['groups']))
a, msgs = RA(); x = FB('main', usd=0., btc=.02); dec(a, [x]); x.set(usd=500., flows=500.); dec(a, [x]); o = dec(a, [x], px=27500.)
check('3 a deposit does not hide a loss: 1000$ of BTC + 500$ deposited, BTC -45%: the index is -30% (450 of 1500), not -2%', o['groups']['live']['dd_pct'] == -30., o['groups'])
o = dec(a, [x], px=20000.)
check('3 ... and at -40% of the money (BTC -60% in one bar, a crash the price explains) it blocks', o['groups']['live']['dd_pct'] == -40. and o['accounts']['main']['block_entries'] and o['groups']['live']['skipped'] == 0, o['groups'])

# ---- 4. groups: a shadow account never blocks real money
a, msgs = RA(); L = FB('real', usd=1000.); S = FB('shadow', mode='shadow', btc=.02, usd=0.)
dec(a, [L, S]); o = dec(a, [L, S], px=10000.)
check('4 the shadow account falls 80%: it is blocked, the real one is not', o['accounts']['shadow']['block_entries'] and not o['accounts']['real']['block_entries'], o['accounts'])
off = FB('off', mode='off'); o = dec(a, [L, S, off], px=10000.)
check('4 an account that is off gets the real group\'s verdict (turning it on cannot skip a block)', o['accounts']['off']['block_entries'] is False and o['accounts']['off']['group'] is None, o['accounts']['off'])

# ---- 5. exposure cap and account share (set by the user)
a, _ = RA(dict(max_btc_exposure_pct=50.)); x = FB('main', usd=400., btc=.012); o = dec(a, [x])      # 600$ BTC of 1000$ = 60%
check('5 exposure 60% over a cap of 50%: no new entries', o['accounts']['main']['block_entries'] and 'החשיפה' in o['accounts']['main']['why'][0], o['accounts'])
x.set(usd=700., btc=.006); o = dec(a, [x])                                                            # 300$ of 1000$: room 200$
check('5 exposure 30% under a cap of 50%: buys up to the room left (200$)', not o['accounts']['main']['block_entries'] and abs(o['accounts']['main']['max_buy_usd'] - 200.) < .01, o['accounts'])
a, _ = RA(dict(max_btc_usd=100.)); x = FB('main', usd=1000., btc=.001); o = dec(a, [x])
check('5 a dollar cap of 100$ with 50$ of BTC: at most 50$ more', abs(o['accounts']['main']['max_buy_usd'] - 50.) < .01, o['accounts'])
a, _ = RA(dict(max_account_share_pct=60.)); x = FB('big', usd=800.); y = FB('small', usd=200.); o = dec(a, [x, y])
check('5 one account above 60% of all the equity: it gets no new entries, the other does', o['accounts']['big']['block_entries'] and not o['accounts']['small']['block_entries'], o['accounts'])
o = dec(a, [x])
check('5 the share limit needs two accounts (one account is always 100%)', not o['accounts']['big']['block_entries'], o['accounts'])

# ---- 6. data quality and plan age
a, _ = RA(); x = FB('main', usd=1000.); o = dec(a, [x], dq=dict(blocked=[dict(k='clock', why='x')]))
check('6 the bar\'s data-quality record is blocked: entries blocked here too, with the reason', o['accounts']['main']['block_entries'] and 'clock' in o['accounts']['main']['why'][-1], o['accounts'])
a, _ = RA(dict(degraded_size_factor=.5)); o = dec(a, [x], dq=dict(blocked=[], candles=dict(official=False)))
check('6 no official candle this bar, degraded_size_factor 0.5: buys at half size', o['accounts']['main']['size_factor'] == .5, o['accounts'])
a, _ = RA(); o = dec(a, [x], dq=dict(blocked=[], candles=dict(official=False)))
check('6 ... with the default (1) it is recorded only', o['accounts']['main']['size_factor'] == 1. and o['groups']['live']['degraded'], o)
x.plan_at = a.clock() - 2000; o = dec(a, [x], on_demand=True)
check('6 on demand: a plan older than 15 minutes blocks that account\'s entries', o['accounts']['main']['block_entries'] and 'ישנה' in o['accounts']['main']['why'][-1], o['accounts'])

# ---- 7. bypass attempts on the decision itself: it can never ask for more
for bad, want in ((dict(size_factor=5.), 1.), (dict(size_factor=-3.), 0.), (dict(size_factor=float('nan')), 1.), (dict(size_factor='x'), 1.), (dict(size_factor=None), 1.)):
    c = RSK.clamp_decision(bad); check(f'7 clamp size_factor {bad["size_factor"]!r} -> {want}', c['size_factor'] == want, c)
c = RSK.clamp_decision(dict(max_buy_usd=-50.)); check('7 clamp a negative dollar ceiling -> 0 (block buys), never "unlimited"', c['max_buy_usd'] == 0., c)
c = RSK.clamp_decision(dict(max_buy_usd=float('inf'))); check('7 an infinite ceiling is no ceiling (not more than without it)', c['max_buy_usd'] is None, c)
a, _ = RA(dict(degraded_size_factor=3.)); o = dec(a, [FB('main')], dq=dict(candles=dict(official=False)))
check('7 a config factor of 3 is clamped to 1 (the authority cannot enlarge)', o['accounts']['main']['size_factor'] == 1., o['accounts'])
a, _ = RA(dict(on=False)); o = dec(a, [FB('main')])
check('7 risk.on false: no decision at all (9.9.2 behaviour)', o['accounts'] == {} and o['on'] is False, o)
a, _ = RA(); dec(a, [FB('m', btc=.02, usd=0.)]); dec(a, [FB('m', btc=.02, usd=0.)], px=10000.)
was = bool(a.st['groups']['live']['blocked'])
r = a.reset_peak('live', 'wrong'); still = bool(a.st['groups']['live']['blocked']); r2 = a.reset_peak('live', RSK.RESET_CONFIRM)
check('7 resetting the peak needs its phrase (blocked before, still blocked after the wrong phrase, released after the right one)', was and still and not r['ok'] and r2['ok'] and not a.st['groups']['live']['blocked'], (was, still, r, r2))

# ---- 8. the executor (livebot): every entry path is blocked, every exit still goes, size only ever smaller
BLOCK = dict(v=1, block_entries=True, why=['ירידה של 40% מהשיא'], size_factor=1., max_buy_usd=None)
b = mk(); pl = plan(target=.5, risk=BLOCK); run(b, pl, 10); run(b, pl, 10)
check('8 core: no buy while blocked (0 orders on the venue)', open_on_venue(b) == [] and not b.st['chases'], (open_on_venue(b), b.st['chases']))
check('8 core: the skip names the Risk Authority', any('רשות הסיכון' in t for t in texts(b)), texts(b))
pl['risk'] = dict(BLOCK, block_entries=False); run(b, pl, 10); run(b, pl, 10)
check('8 core: once the block ends, the pending buy goes (it was kept, not dropped)', len(open_on_venue(b)) == 1, open_on_venue(b))
b = mk(); b.venue.bal['BTC'] = .008; b.st['core']['btc'] = .008; held = b.st['core']['btc']
pl2 = plan(target=0., day='2027-01-16', risk=BLOCK); run(b, pl2, 10); run(b, pl2, 10)
sells = [o for o in b.venue.ords.values() if o['side'] == 'sell']
check('8 core: a SELL to a lower target still goes while entries are blocked', held > 0 and len(sells) >= 1, (held, sells))
# bid
b = mk(); w = iso(HX.T[0]); bd = dict(state=1, level=HX.P[0] * .97, notional=300., placed=w, hold_days=2)
pl = plan(target=0., risk=BLOCK); pl['twin']['bid'] = bd; run(b, pl, 10); run(b, pl, 10)
check('8 range buy: not placed while blocked', not [o for o in b.venue.ords.values() if o['side'] == 'buy'], b.venue.ords)
# swing (shadow, phrase typed)
b = mk(); b.set_swing(True, LB.SWING_CONFIRM); pl = plan(target=0., risk=BLOCK, swing=dict(p=.8, at=iso(HX.T[0]), theta=.65)); run(b, pl, 10); run(b, pl, 10)
check('8 swing: no entry while blocked', b.st['swing']['state'] == 'idle' and not open_on_venue(b), (b.st['swing'], open_on_venue(b)))
# lab
b = mk(lab_rules=['r1']); pl = plan(target=0., risk=BLOCK, lab=[dict(id='r1', name='r1', target=1.)]); run(b, pl, 10); run(b, pl, 10)
check('8 lab: no buy while blocked', not b.st['chases'] and not open_on_venue(b), (b.st['chases'], open_on_venue(b)))
# harvest (live harness)
E = Env(); E.harvest_on(100.); E.plan['risk'] = BLOCK; E.step(3)
check('8 harvest: no buy while blocked, the reason is the Risk Authority', not [o for o in E.hv_orders() if o[1] == 'buy' and o[5] == 'open'] and 'רשות הסיכון' in str(E.bot.st['harvest'].get('no_buy')), (E.hv_orders(), E.bot.st['harvest'].get('no_buy')))
E.plan.pop('risk'); E.step(3)
check('8 harvest: without the block the ladder buys again', [o for o in E.hv_orders() if o[1] == 'buy' and o[5] == 'open'], E.hv_orders())
# manual orders stay the owner's
b = mk(); pl = plan(target=0., risk=BLOCK); run(b, pl, 10); r = b.manual_order('buy', 'limit', usd=50., price=HX.P[0] * .9)
check('8 an order you place yourself is not blocked (the authority blocks the bot, not you)', r.get('ok'), r)
# sizes: factor and ceiling, only smaller
def core_buy_usd(risk=None, **cfg):
    b = mk(**cfg); pl = plan(target=.5, **({'risk': risk} if risk is not None else {})); run(b, pl, 10); run(b, pl, 10)
    ch = list(b.st['chases'].values()); return round(ch[0]['qty'] * HX.P[0], 2) if ch else 0.
base = core_buy_usd()
check('8 size_factor 0.5: the core buy is half', abs(core_buy_usd(dict(size_factor=.5)) - base / 2) < 1., (base, core_buy_usd(dict(size_factor=.5))))
check('8 max_buy_usd 100: the core buy is at most 100$', 0 < core_buy_usd(dict(max_buy_usd=100.)) <= 100.01, core_buy_usd(dict(max_buy_usd=100.)))
for junk in ('block', ['x'], 5, None, dict(size_factor='abc'), dict(size_factor=float('nan')), dict(size_factor=7.), dict(max_buy_usd='a'), dict(max_buy_usd=1e12), dict(block_entries='yes please')):
    v = core_buy_usd(junk)
    # V0.11 S2B third fix round (live.safety.cap_unknown_waits): an amount that cannot be read is a cap that is not known, so the buy waits; with the switch off as before
    if isinstance(junk, dict) and junk.get('max_buy_usd') == 'a': check('8 a cap whose amount cannot be read: the buy waits (with cap_unknown_waits off it went whole)', v == 0. and core_buy_usd(junk, safety=dict(cap_unknown_waits=False)) == base, v); continue
    ok = v == base if not (isinstance(junk, dict) and junk.get('block_entries')) else v <= base
    check(f'8 a broken risk field {str(junk)[:30]!r}: never a bigger buy (base {base})', ok and v <= base, v)
check('8 safety.risk_gate false: the field is ignored', core_buy_usd(BLOCK, safety=dict(risk_gate=False)) == base)

# ---- 9. margin: no new short while blocked, closing always goes
class FakeAPI:
    def __init__(s): s.calls = []
def mkmg(stage='paper'):
    h = tempfile.mkdtemp(prefix='t993m_'); HOMES.append(h)
    m = MG.MarginBot(h, name='m1', cfg=dict(paper_usd=100.), clock=sclock, api_factory=lambda k, s: None, keys_file=h + '/k.json'); m.st['stage'] = stage
    m.st['paper'] = dict(usd=100., short_btc=0., entry=None, opened=None, fees=0., rollover=0., trades=[], equity=[], start=100.); return m
m = mkmg(); m.set_plan(dict(px=60000., window=True, core_target=.2, lab=[], risk=BLOCK)); HX.T[0] += 61; m.step()
check('9 margin paper: the short window opens but no short is opened while blocked', m.st['paper']['short_btc'] == 0, m.st['paper'])
m.set_plan(dict(px=60000., window=True, core_target=.2, lab=[])); HX.T[0] += 61; m.step(); n1 = m.st['paper']['short_btc']
m.set_plan(dict(px=60000., window=False, core_target=.5, lab=[], risk=BLOCK)); HX.T[0] += 61; m.step()
check('9 margin paper: opened when the block ends, and covered while blocked again (a cover is an exit)', n1 > 0 and m.st['paper']['short_btc'] == 0, (n1, m.st['paper']['short_btc']))
done()
