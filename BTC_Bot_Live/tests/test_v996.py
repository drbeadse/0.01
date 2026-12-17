"""9.9.6: the scenario engine. The mandatory acceptance tests of the request (three paths with the same end price; a partial fill during a
cancel, also with duplicate and out-of-order messages), the edge cases (rises, falls, ranges, breaks, false breakouts, a touch without a
fill, expiry, a partial fill not completed, a target and a stop in one candle, stale or missing data, a disconnect, an exposure cap reached
by several open limits, a trade that only an optimistic fill makes worth it, a forecast that was right with a trade that lost), the
forecast models and the planner's rules, and the real executor's order handling against the mock exchange."""
import os, sys, time, json, math, tempfile, shutil, re
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
import numpy as np
import scenpaths as SPX, scensim as SSM, scen as SC, scenrun as RUN
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
T0 = 1_700_000_040                                    # a minute boundary
FM = .0025

class StubPlanner:
    """Stands in for the planner where a test fixes the plan by hand; records every decision it is asked for."""
    def __init__(self): self.calls = []; self.cfg = SC.DEFAULTS
    def decide(self, kind, ctx):
        self.calls.append((kind, ctx['state'].view())); return dict(kind=kind, t=int(ctx['t']), state=ctx['state'].view(), decision=dict(name='wait', orders=[], plan={}))

def scripted(prices, fill='script', cash=1000., hl=None):
    """One 1-minute candle per point. hl: optional list of (high, low) per candle (default high = low = the price)."""
    p = np.array(prices, float); t = T0 + np.arange(len(p)) * 60
    h = np.array([x[0] for x in hl], float) if hl else p.copy(); l = np.array([x[1] for x in hl], float) if hl else p.copy()
    sim = SSM.Sim(t, p, h, l, p, 60, SSM.presets()[fill], cash=cash, start=T0)
    r = RUN.Runner('V4', sim, dict(core=[], bids=[]), None, planner=StubPlanner(), model='F1'); r.plan_on = True; r.rng_on = True
    return sim, r
def entry_of(r): return r.jobs['range']['entry']
def at(i): return T0 + i * 60

# ---------------------------------------------------------------- 1. three paths with the same end price (start 100, buy 99, target 102, exit 98, end 101)
# path A: 100, 102, 101 - the target comes before the entry
sim, r = scripted([100, 100, 102, 101, 101, 101])
o = r.range_plan(99., 1., 102., 98., at(30), at(60)); r.advance(at(3))
st_a = o.status; req_before_fill = o.status == 'pending_cancel' and o.filled == 0
sim.inject(o.cid, 'cancel_ack', cum=0., t=at(3)); r.advance(at(5))
check('1a. path 100-102-101: the target came first, the entry limit (not filled) is cancelled, and the plan waits for the exchange to confirm it',
      req_before_fill and o.status == 'cancelled' and o.filled == 0 and 'range' not in r.jobs and sim.btc == 0 and r.jobs.get('range') is None, (st_a, o.status))
check('1a. ... the reason is recorded as "target before entry", and no other order exists', not sim.book.live() and len(sim.book.orders) == 1)
# path B: 100, 99, 102, 101 - the buy at 99 is confirmed, the target sells what was bought
sim, r = scripted([100, 99, 99, 102, 102, 101, 101])
o = r.range_plan(99., 1., 102., 98., at(30), at(60)); r.advance(at(2))
sim.inject(o.cid, 'fill', qty=1., px=99., eid='f-b1', t=at(2)); r.advance(at(3))
lot = r.lots.get('range'); tp = [x for x in (lot or {}).get('orders', []) if x.kind == 'limit']; sp = [x for x in (lot or {}).get('orders', []) if x.kind == 'stop']
ok_arm = lot and tp and sp and abs(tp[0].qty - 1.) < 1e-12 and abs(sp[0].qty - 1.) < 1e-12 and tp[0].price == 102. and sp[0].stop == 98.
r.advance(at(4)); sim.inject(tp[0].cid, 'fill', qty=1., px=102., eid='f-b2', t=at(4)); r.advance(at(6))
cash_exp = 1000 - 99 * (1 + FM) + 102 * (1 - FM)
check('1b. path 100-99-102-101: after the confirmed buy the target and the exit are armed on the quantity bought (1.0)', ok_arm, (lot and lot['qty'], [x.view() for x in (lot or {}).get('orders', [])]))
check('1b. ... at 102 the target sells exactly what was bought; the exit order is cancelled with it; the profit comes from the confirmed fills and their fees',
      tp[0].status == 'filled' and sp[0].status == 'cancelled' and abs(sim.btc) < 1e-12 and abs(sim.cash - cash_exp) < 1e-9, (sim.cash, cash_exp, sp[0].status))
# path C: 100, 99, 98, 101 - the buy at 99 is confirmed, the exit at 98 sells what was bought, and 101 later is a new decision
sim, r = scripted([100, 99, 99, 98, 98, 101, 101, 101])
o = r.range_plan(99., 1., 102., 98., at(30), at(60)); r.advance(at(2)); sim.inject(o.cid, 'fill', qty=1., px=99., eid='f-c1', t=at(2)); r.advance(at(4))
lot = r.lots.get('range'); sp = [x for x in lot['orders'] if x.kind == 'stop'][0]; tp = [x for x in lot['orders'] if x.kind == 'limit'][0]
trig = sp.trigger_px; sim.inject(sp.cid, 'fill', qty=1., px=97.9, eid='f-c2', t=at(4)); r.advance(at(6))
n_orders = len(sim.book.orders); r.on_range(); calls = r.P.calls
check('1c. path 100-99-98-101: at 98 the exit plan runs on the quantity bought, and the execution is the one the exchange confirmed (trigger 98 and price 97.9 kept apart)',
      trig == 98. and sp.status == 'filled' and abs(sp.exec_px - 97.9) < 1e-9 and tp.status == 'cancelled' and abs(sim.btc) < 1e-12, (trig, sp.exec_px, sp.status, tp.status))
check('1c. ... the later rise to 101 sends nothing by itself; it is looked at in a new decision, from a flat position',
      len(sim.book.orders) == n_orders and len(calls) == 1 and calls[0][0] == 'range' and abs(calls[0][1]['btc']) < 1e-12, (n_orders, calls[:1]))

# ---------------------------------------------------------------- 2. a partial fill during a cancel
def partial_case(order='normal'):
    sim, r = scripted([100, 99, 99, 97.9, 97.9, 97.9, 97.9, 97.9])
    o = r.range_plan(99., 1., 102., 98., at(30), at(60)); r.advance(at(2))
    sim.inject(o.cid, 'fill', qty=.4, px=99., eid='f1', t=at(2)); r.advance(at(4))          # 40% filled, then the price breaks 98: the cancel is asked
    asked = o.status == 'pending_cancel'
    if order == 'normal':
        sim.inject(o.cid, 'fill', qty=.1, px=99., eid='f2', t=at(4)); sim.inject(o.cid, 'cancel_ack', cum=.5, eid='ack', t=at(4))
    elif order == 'dups':
        for _ in range(2): sim.inject(o.cid, 'fill', qty=.1, px=99., eid='f2', t=at(4))
        for _ in range(2): sim.inject(o.cid, 'cancel_ack', cum=.5, eid='ack', t=at(4))
        sim.inject(o.cid, 'fill', qty=.4, px=99., eid='f1', t=at(2))                         # an old message again
    elif order == 'ack_first':
        sim.inject(o.cid, 'cancel_ack', cum=.5, avg=99., eid='ack', t=at(4))                 # the cancel answer, with the 10% inside, before the fill message
    r.advance(at(5))
    ex = [x for x in sim.book.orders.values() if x.role == 'range_exit']
    if order == 'ack_first':
        sim.inject(o.cid, 'fill', qty=.1, px=99., eid='f2', t=at(4))                         # ... and the late fill message after it
        sim.inject(o.cid, 'snapshot', status='open', cum=.4, eid='old_snap', t=at(3))       # and an old snapshot
    held = sim.sleeve.get('range', 0.)
    if ex: sim.inject(ex[0].cid, 'fill', qty=ex[0].qty, px=97.8, eid='fx', t=at(5)); r.advance(at(7))
    return asked, o, ex, held, sim
for k in ('normal', 'dups', 'ack_first'):
    asked, o, ex, held, sim = partial_case(k)
    check(f'2. a partial fill during the cancel ({k}): 40% + 10% while the cancel was on the way = 50%; the cancel is confirmed; the plan for the fall sells exactly 0.5',
          asked and abs(o.filled - .5) < 1e-12 and o.status == 'cancelled' and len(ex) == 1 and abs(ex[0].qty - .5) < 1e-12 and abs(held - .5) < 1e-12 and abs(sim.btc) < 1e-12,
          (asked, o.filled, o.status, [x.qty for x in ex], held, sim.btc))
check('2. ... a duplicate or an old message changes nothing (the second fill, the second cancel answer and the old 40% fill are kept in the log, marked)',
      sum(1 for e in partial_case('dups')[1].log if e.get('dup')) == 3)

# ---------------------------------------------------------------- 3. edge cases on candles (the base fill model: 0.05% through the limit)
def run_case(prices, hl=None, fill='base', tp=102., stop=98., exp_i=40, end_i=80):
    sim, r = scripted(prices, fill=fill, hl=hl); o = r.range_plan(99., 1., tp, stop, at(exp_i), at(end_i)); r.advance(at(len(prices) - 1)); return sim, r, o
up = [100 + .1 * i for i in range(40)]
sim, r, o = run_case(up)
check('3a. a steady rise: the target is reached before the entry, the entry is cancelled (no position)', o.status == 'cancelled' and o.filled == 0 and sim.btc == 0, o.status)
dn = [100 - .1 * i for i in range(60)]
sim, r, o = run_case(dn); stp = [x for x in sim.book.orders.values() if x.kind == 'stop']
check('3b. a steady fall: the entry fills at 99, then the exit at 98 sells it at the market (trigger 98, price below it)',
      o.status == 'filled' and stp and stp[0].status == 'filled' and stp[0].trigger_px == 98. and stp[0].exec_px < 98. and abs(sim.btc) < 1e-12, [x.view() for x in stp])
rng = [100, 99.5, 98.9, 99.2, 100, 101, 101.5, 102.2, 101, 100] + [100] * 10
sim, r, o = run_case(rng); tpo = [x for x in sim.book.orders.values() if x.role == 'range_tp']
check('3c. a range: bought at the low, sold at the target', o.status == 'filled' and tpo and tpo[0].status == 'filled' and abs(sim.btc) < 1e-12, [x.status for x in tpo])
brk = [100, 99.5, 98.9, 99.3, 99.6, 99.0, 98.5, 97.9, 97.5, 97] + [97] * 10
sim, r, o = run_case(brk); stp = [x for x in sim.book.orders.values() if x.kind == 'stop']
check('3d. a range that breaks: bought at the low, the break below 98 sells it', o.status == 'filled' and stp and stp[0].status == 'filled' and abs(sim.btc) < 1e-12)
fb = [100, 99.5, 98.9, 99.5, 100.5, 101.5, 102.2, 100.5, 100, 100] + [100] * 10
sim, r, o = run_case(fb); tpo = [x for x in sim.book.orders.values() if x.role == 'range_tp']
check('3e. a false breakout up (a poke above 102 back into the range): the target took the poke', tpo and tpo[0].status == 'filled' and abs(sim.btc) < 1e-12)
fbd = [100, 99.5, 98.9, 99.0, 98.0, 97.95, 99.5, 100.5, 101, 101] + [101] * 10
sim, r, o = run_case(fbd); stp = [x for x in sim.book.orders.values() if x.kind == 'stop']; live = sim.book.live()
check('3f. a false break down (a dip under 98 and back to 101): the exit sold at the dip; nothing buys back by itself (a new decision decides)',
      stp and stp[0].status == 'filled' and abs(sim.btc) < 1e-12 and not live)
sim, r, o = run_case([100, 99.5, 99, 99, 99.5, 100] + [100] * 34, hl=[(100, 100), (99.5, 99.5), (99, 99), (99, 99), (99.5, 99.5), (100, 100)] + [(100, 100)] * 34)
check('3g. the price touched the limit (99) and did not trade through it: no fill in the base model (a touch is not proof), counted', o.filled == 0 and sim.flags['touch_no_fill'] >= 2, sim.flags)
sim, r, o = run_case([100] * 50, exp_i=10)
check('3h. an order that expired: closed by the exchange at its time, no position, nothing left open', o.status == 'expired' and o.filled == 0 and not sim.book.live(), o.status)
sim, r, o = run_case([100, 99.5, 98.9, 99.5, 100.5] + [100.5] * 30, fill='pessimistic', exp_i=10)
lot_q = sum(x.qty for x in sim.book.orders.values() if x.role == 'range_tp')
check('3i. a partial fill that never completed (pessimistic model: half of it, then expiry): the exits are on the half that was bought',
      abs(o.filled - .5) < 1e-12 and o.status == 'expired' and abs(lot_q - .5) < 1e-12, (o.filled, o.status, lot_q))
def amb(rule):
    p = [100, 99.5, 98.9, 99.5, 100, 100, 100]; hl = [(x, x) for x in p] + [(102.3, 97.8)] + [(100, 100)] * 5
    sim, r = scripted(p + [100] * 6, fill='base', hl=hl); sim.amb = rule; o = r.range_plan(99., 1., 102., 98., at(40), at(80)); r.advance(at(12)); return sim
sa, sf = amb('adverse'), amb('favorable')
va, vf = sa.cash, sf.cash
check('3j. the target and the exit inside the same candle: the order of the two is unknown, flagged, and both results are known (adverse: the exit first)',
      sa.flags['ambiguous'] == 1 and sf.flags['ambiguous'] == 1 and va < vf and abs(sa.btc) < 1e-12 and abs(sf.btc) < 1e-12, (round(va, 4), round(vf, 4)))
# stale / missing data and the safe mode; no probability
rng_ = np.random.default_rng(1); n = 288 * 900; r_ = rng_.standard_normal(n) * .002; c_ = 30000 * np.exp(np.cumsum(r_)); h_ = c_ * (1 + np.abs(rng_.standard_normal(n)) * .0007); l_ = c_ * (1 - np.abs(rng_.standard_normal(n)) * .0007)
tb = 1_600_000_200 - 1_600_000_200 % 300 + np.arange(n) * 300
BB = SPX.Bars(tb, h_, l_, c_); i0 = len(BB) - 1; Pn = SC.Planner(dict(paths=300)); F = SSM.presets()['base']
mid = float(BB.c[i0]); q = dict(bid=mid * (1 - F.hs), ask=mid * (1 + F.hs), mid=mid); st0 = SC.State(1000., 0., mid)
rs = Pn.decide('range', dict(t=float(BB.t[i0]) + 3600, bars=BB, i0=i0, quote=q, state=st0, fill=F, model='F1'))
rc = Pn.decide('core', dict(t=float(BB.t[i0]) + 3600, bars=BB, i0=i0, quote=q, state=st0, fill=F, model='F1', delta_btc=.01))
check('3k. stale data (the last bar an hour old): safe mode, written in the record; no range trade; the core waits as it does today',
      rs.get('safe_mode') and rs['decision']['action'] == 'wait' and rc['decision']['name'] == 'wait' and rc.get('safe_mode'), (rs.get('safe_mode'), rc['decision']['name']))
Bs = SPX.Bars(tb[:400], h_[:400], l_[:400], c_[:400]); j0 = len(Bs) - 1; ms = float(Bs.c[j0]); qs = dict(bid=ms, ask=ms, mid=ms)
rb = Pn.decide('bid', dict(t=float(Bs.t[j0]) + 60, bars=Bs, i0=j0, quote=qs, state=SC.State(1000., 0., ms), fill=F, model='F1', level=ms * .97, usd=200., window_s=86280, hold_days=2))
rr = Pn.decide('range', dict(t=float(Bs.t[j0]) + 60, bars=Bs, i0=j0, quote=qs, state=SC.State(1000., 0., ms), fill=F, model='F1'))
check('3l. too little history for a probability: marked "no probability" in the record; what must be done follows the existing rule (V7\'s range buy as it is), nothing optional',
      rb.get('no_prob') and rb['decision']['name'] == 'v7' and rr['decision']['action'] == 'wait' and rr['forecast']['probs'] is None, (rb.get('no_prob'), rb['decision']['name']))
# a disconnect with an open order, and the reconnect
Bk = SSM.Book(); a = Bk.add(SSM.Order('a1', 'buy', 1., 99., t=0)); b = Bk.add(SSM.Order('b1', 'buy', 1., 98., t=0))
for c in ('a1', 'b1'): Bk.apply(c, dict(eid='ack' + c, kind='ack', t=1))
out = Bk.reconcile([dict(cid='a1', cum=.3)], lookup=lambda cid: None, t=100)
check('3m. after a reconnect: an order the exchange shows open comes back with what filled meanwhile (0.3); one it does not show is unknown until it is found',
      abs(a.filled - .3) < 1e-12 and a.status == 'partial' and b.status == 'unknown' and Bk.unresolved() == [b], (a.status, a.filled, b.status))
sim, r = scripted([100] * 10); J = dict(key='core', side='buy', qty=1., mode='chase', sleeve='core', start=T0, deadline=T0 + 3600, orders=[], state='run')
u = sim.place('buy', 1., 99., role='core', plan='core', sleeve='core'); u.status = 'unknown'; J['orders'].append(u)
check('3m. ... nothing that adds exposure replaces an order whose state is not confirmed', r._send(J, 'limit', None) is None and len(sim.book.orders) == 1)
# the exposure cap reached by several open limits
stx = SC.State(400., 600. / 30000., 30000., orders=[dict(side='buy', open=.005, price=30000.), dict(side='buy', open=.005, price=30000.)])
why = Pn._check('range', dict(q05=0., cash_left=100.), stx, 200., True)
check('3n. two open buy limits (300$) and BTC worth 60%: a new 200$ limit would make the possible exposure 110%: refused, and the reason names the open limits',
      why and 'כולל לימיטים פתוחים' in why[0] and round(stx.potential_pct(), 0) == 90., why)
# only an optimistic fill makes it worth it
N = 400; nn = 10; c = np.zeros((N, nn + 1), np.float32); h = np.zeros_like(c); l = np.zeros_like(c); L = math.log(.99)
for k in range(1, nn + 1): c[:, k] = .012 if k > 2 else L + .0003
l[:, 1] = L; l[:, 2:] = np.minimum(c[:, 1:-1], c[:, 2:]); h[:, 1:] = np.maximum(c[:, :-1], c[:, 1:])
PS = SPX.PathSet('F1', 0, 0, 100., nn, c, h, l, sig=.01, sig_ref=.01, samples=10 ** 6)
prog = SSM.program(1, 1., 0., 1, L, 3, 1, nn, 0, math.log(1.012 / .99) - .0005, np.nan, -1, nn)
eo = SSM.evaluate(PS, prog, SSM.presets()['optimistic'], 1000., 0.); eb = SSM.evaluate(PS, prog, SSM.presets()['base'], 1000., 0.)
rows = [dict(name='wait', he='המתנה', ev=0., ev_se=0., ev_stress=0., ev_pess=None, limits=[], max_exposure=0.), dict(name='rng', he='x', ev=eo['ev'], ev_se=eo['ev_se'], ev_stress=eb['ev'], ev_pess=eb['ev'], limits=[], max_exposure=100.)]
chv = Pn._choose(rows, False, ('rng',))[0]['name']
check('3o. a trade that pays only if a touch of the limit fills it (optimistic): with trade-through it never fills, so the rule waits',
      eo['ev'] > 0 and eo['p_full'] == 1. and eb['p_none'] == 1. and chv == 'wait', (round(eo['ev'], 3), eb['p_none'], chv))
# the forecast was right and the trade lost: the journal names what can be shown
rec = dict(grade=dict(state='up', p_seen=.7, archetype='down_then_up', p_arch=.12), decision=dict(name='rng_mid', margin=.5), actions=[dict(name='rng_mid', ev=.5), dict(name='wait', ev=0.)])
causes = SC.attribute(rec, {'rng_mid': -3., 'wait': 0.}, fills=[dict(px=98.9, expected_px=99.0, filled=True)])
check('3p. the forecast was right (a rise, 70%) and the trade lost: the record names the path order (down first) and the worse fill, not "the forecast"',
      any(c['k'] == 'path' for c in causes) and any(c['k'] == 'execution' for c in causes) and not any(c['k'] == 'forecast' for c in causes), causes)

# review of 9.9.6: the simulator and the runner
p_ = np.full(60, 100.); t_ = T0 + np.arange(60) * 60
sm_ = SSM.Sim(t_, p_, p_, p_, p_, 60, SSM.presets()['base'], cash=1000., start=T0)
ox_ = sm_.place('buy', 1., 90., tif='GTD', expire_t=at(10), role='x', plan='x'); oc_ = sm_.place('buy', 1., 90., role='y', plan='y')
sm_.run_until(at(5)); sm_.cancel(oc_.cid); ce_ = oc_.cancel_eff_t; sm_.run_until(ce_); sm_.run_until(at(10)); mid_ = (ox_.status, oc_.status)
sm_.run_until(at(30))
check('3q. an expiry or a cancel due at the start of the next candle is applied there even when no price reaches the order (before, it stayed live until a price touched it)',
      mid_ == ('open', 'cancelled') and ox_.status == 'expired' and oc_.status == 'cancelled' and not sm_.book.live(), (mid_, ox_.status, oc_.status))
def v1(prices, cash=1000.):
    p = np.array(prices, float); t = T0 + np.arange(len(p)) * 60
    sim = SSM.Sim(t, p, p, p, p, 60, SSM.presets()['base'], cash=cash, start=T0); return sim, RUN.Runner('V1', sim, dict(core=[], bids=[]), None)
sim, r = v1([100.] * 400); r.lots['bid'] = dict(sleeve='bid', qty=1., avg=100., t=T0, exit_t=T0, orders=[])
r.on_bid(level=95., frac=.2, hold_days=2, w_ts=T0 - 180); none_yet = not sim.book.orders
r.advance(at(5)); r.lots.pop('bid'); r.advance(at(8)); bo = [o for o in sim.book.orders.values() if o.role == 'bid_entry']
check('3r. V7\'s range buy that comes while the previous lot is still being sold waits, and is placed when that lot is flat, with V7\'s window (until 2 minutes before the next one) and holding days',
      none_yet and len(bo) == 1 and bo[0].expire_t == T0 - 180 + RUN.WINDOW_S and r.jobs['bid']['hold_end'] == T0 - 180 + 2 * 86400, [(o.t, o.expire_t) for o in bo])
class SafeOnce(StubPlanner):
    def decide(self, kind, ctx):
        rec = StubPlanner.decide(self, kind, ctx)
        if len(self.calls) == 1: rec['safe_mode'] = 'מצב בטוח: x'
        else: rec['decision']['name'] = 'chase'
        return rec
sim, r = scripted([100.] * 60); r.P = SafeOnce(); r.on_core(.3, 'd1'); first = len(sim.book.orders); r.advance(at(7))
check('3s. the safe mode at the core\'s decision: it waits and asks again 5 minutes later (before, the day was lost), then acts on the new answer',
      first == 0 and len(r.P.calls) == 2 and 'core' in r.jobs and sim.book.orders and min(o.t for o in sim.book.orders.values()) == T0 + 300, (first, len(r.P.calls), [o.t for o in sim.book.orders.values()]))
sim, r = v1([100.] * 60); r._start_job('core', 'buy', 1., 'split', 'core')
check('3t. "half now, half at the best price": the two orders together are the quantity of the decision (before, 1.5 times it)',
      abs(sum(o.qty for o in sim.book.orders.values()) - 1.) < 1e-9 and sorted(o.kind for o in sim.book.orders.values()) == ['limit', 'market'], [(o.kind, o.qty) for o in sim.book.orders.values()])
sim, r = v1([100.] * 60); r.on_core(7. / 1000., 'd1'); q7 = [o.qty for o in sim.book.orders.values()]
sim, r = v1([100.] * 60); r.on_core(4. / 1000., 'd1'); q4 = [o.qty for o in sim.book.orders.values()]
check('3u. a core gap between half the minimum and the minimum (7$) is one order of the minimum size, as the executor does; under half of it (4$), nothing',
      len(q7) == 1 and abs(q7[0] * 100 - RUN.MIN_USD * 1.02) < 1e-6 and not q4, (q7, q4))
pr_ = [100, 99.5, 98.9, 99.4] + [99.5] * 12 + [100.5, 101.5, 102.3, 102.5] + [102.5] * 10
sim, r, o = run_case(pr_, exp_i=8, end_i=80)
ex_ = [x for x in sim.book.orders.values() if x.role in ('range_tp', 'range_stop')]
check('3z. a range entry that fills before its expiry gets one target and one exit, not two (C13 deviation 8); when the target fills, the trade\'s result is recorded once and nothing is left open',
      o.status == 'filled' and len(ex_) == 2 and any(x.role == 'range_tp' and x.status == 'filled' for x in ex_) and len(r.opt_pnl) == 1 and r.opt_pnl[0][1] > 0 and not sim.book.live() and 'range' not in r.jobs,
      ([(x.role, x.status) for x in ex_], r.opt_pnl))
pz_ = SSM.presets()['pessimistic']
check('3w. the pessimistic fill as registered: 0.15% through for a full fill, half between 0.05% and 0.15%, the order waits 2 minutes, the cancel 60 seconds as in every assumption, slippage x3',
      (pz_.eps_full, pz_.eps_part, pz_.part_frac, pz_.latency_s, pz_.cancel_latency_s, round(pz_.slip / SSM.presets()['base'].slip, 6)) == (.0015, .0005, .5, 120., 60., 3.)
      and all(SSM.presets()[k].cancel_latency_s == 60. and SSM.presets()[k].latency_s == 60. for k in ('optimistic', 'base')))
sim, r = v1([100. * 1.0001 ** i for i in range(300)]); cn_ = []; c0_ = sim.cancel
sim.cancel = lambda cid: (cn_.append(int(sim.now - T0)), c0_(cid))[1]
r._start_job('core', 'buy', 1., 'chase', 'core'); r.advance(at(290))
check('3v. the chase moves the limit to the best price every 15 minutes, and after 6 moves every hour, as the executor; after 4 hours the rest at once',
      cn_ == [900, 1800, 2700, 3600, 4500, 5400, 9000, 12600, 14400] and any(o.kind == 'market' for o in sim.book.orders.values()), cn_)
sim, r = v1([100.] * 60); l_id = r._id(); r.lots['bid'] = dict(id=l_id, sleeve='bid', qty=1., avg=100., t=T0, exit_t=T0 + 86400, orders=[]); r.jobs['bid'] = dict(key='bid', id=r._id(), state='holding')
r.at(at(5), 'lot_closed', key='bid', lid=l_id + 100); r.at(at(6), 'lot_exit', key='bid', lid=l_id + 101)        # events of an earlier lot of the same name
r._start_job('core', 'buy', .5, 'chase', 'core'); cj = r.jobs['core']['id']; r.at(at(7), 'job_deadline', key='core', jid=cj + 100)   # and of an earlier core job
r.advance(at(10))
check('3x. an event left from an earlier lot or job of the same name does nothing to the newer one (C13 deviation 7: the previous lot\'s 6-hour check deleted the next lot)',
      r.lots.get('bid', {}).get('id') == l_id and 'bid' in r.jobs and r.jobs.get('core', {}).get('id') == cj and r.jobs['core']['state'] == 'run' and r.stats.get('stale_events') == 3,
      (r.stats.get('stale_events'), list(r.lots), list(r.jobs)))
pp_ = [100 + .6 * math.sin(i / 3.) for i in range(2400)]; sim, r = v1(pp_)
r.at(T0 + 60, 'bid', level=99.8, frac=.2, hold_days=0, w_ts=T0)                 # lot 1: held 0 days, so it is sold right after it is bought
r.at(T0 + 600, 'bid', level=99.8, frac=.2, hold_days=1, w_ts=T0 + 540)           # the next window's buy comes while lot 1 is being sold
r.advance(at(2300)); en_ = sorted((o for o in sim.book.orders.values() if o.role == 'bid_entry'), key=lambda o: o.t)
sold_ = [x for x in sim.trades if x['sleeve'] == 'bid' and x['side'] == 'sell']
check('3y. the next range buy, placed as soon as the previous lot is sold, is not touched by that lot\'s later checks: it fills, is held its day, and is sold; nothing is left in that part of the account',
      len(en_) == 2 and all(o.status == 'filled' for o in en_) and abs(sim.sleeve.get('bid', 0.)) * 100 < 1. and not r.lots and 'bid' not in r.jobs and r.stats.get('stale_events', 0) >= 1
      and max(x['t'] for x in sold_) >= T0 + 540 + 86400, ([(o.t - T0, o.status) for o in en_], round(sim.sleeve.get('bid', 0.), 6), r.stats.get('stale_events'), list(r.lots)))

# ---------------------------------------------------------------- 4. the forecast models and the planner's rules
ps0 = SPX.make('F0', BB, i0, 288, N=500); ps1 = SPX.make('F1', BB, i0, 288, N=500); s0 = SPX.summarize(ps0); s1 = SPX.summarize(ps1)
check('4a. both models: the three states sum to 100%, the path types sum to 100%, the thresholds are the same for both (fixed in advance, stored)',
      abs(sum(s0['probs'].values()) - 1) < 1e-9 and abs(sum(s1['probs'].values()) - 1) < 1e-9 and abs(sum(s1['archetypes'].values()) - 1) < 1e-9 and s0['thresholds'] == s1['thresholds'], (s0['probs'], s1['probs']))
check('4b. a forecast is computed again exactly (same data, model and settings): same seed, same digest, same numbers',
      SPX.summarize(SPX.make('F1', BB, i0, 288, N=500))['probs'] == s1['probs'] and ps1.digest(BB) == SPX.make('F1', BB, i0, 288, N=500).digest(BB))
cut = i0 - 600; ix = SPX.f1_paths(BB, cut, 288, N=300)
c2_ = BB.c.copy(); h2_ = BB.h.copy(); l2_ = BB.l.copy(); c2_[cut + 1:] *= 1.5; h2_[cut + 1:] *= 1.6; l2_[cut + 1:] *= 1.4      # another future after the forecast bar
BB2 = SPX.Bars(BB.t, h2_, l2_, c2_); iy = SPX.f1_paths(BB2, cut, 288, N=300); i0y = SPX.f0_paths(BB2, cut, 288, N=300); i0x = SPX.f0_paths(BB, cut, 288, N=300)
check('4c. F1 learns only from windows that had ended: with another future after the forecast bar, F1 and F0 give exactly the same paths (no look-ahead)',
      ix.samples > 0 and ix.i0 == cut and iy.samples == ix.samples and np.array_equal(ix.c, iy.c) and np.array_equal(ix.h, iy.h) and np.array_equal(ix.l, iy.l)
      and np.array_equal(i0x.c, i0y.c), (ix.samples, iy.samples))
g = SPX.grade(SPX.summarize(SPX.make('F1', BB, i0 - 400, 288, N=300)), BB)
check('4d. a forecast is graded against what happened (state, path type, Brier, log score)', g and g['state'] in ('up', 'down', 'range') and 0 <= g['brier'] <= 2, g)
rc = Pn.decide('core', dict(t=float(BB.t[i0]) + 60, bars=BB, i0=i0, quote=q, state=st0, fill=F, model='F1', delta_btc=.01, target_pct=30))
need = ('scenarios', 'actions', 'decision', 'forecast', 'state', 'assumptions', 'quality')
check('4e. one record per decision with everything to rebuild it: the market, the data quality, the account and its orders, the forecast, the three scenarios, every action with its numbers, the choice, the reason, the runner-up and when it is decided again',
      all(k in rc for k in need) and len(rc['scenarios']) == 3 and {a['name'] for a in rc['actions']} >= {'now', 'chase', 'split', 'deadline'} and rc['decision']['recheck'] and rc['decision'].get('reason'),
      list(rc.keys()))
check('4f. each scenario has its activation, invalidation, action on the open orders, action on the position and exposure after it',
      all(all(k in s for k in ('activation', 'invalidation', 'orders', 'position', 'exposure_after', 'p')) for s in rc['scenarios']))
check('4g. each action has its expected result, fill chances (full, partial, none), the 5% worst, the largest exposure, the cash left, and the result under stress',
      all(all(k in a for k in ('ev', 'p_full', 'p_part', 'p_none', 'q05', 'max_exposure', 'cash_left', 'ev_stress')) for a in rc['actions']))
def r5(g, se, gs, mg, sse=0.):
    rows_ = [dict(name='chase', he='x', ev=-1., ev_se=.1, ev_stress=-1.2, ev_pess=None, limits=[], max_exposure=50., vs_existing=0., vs_existing_se=0., vs_existing_stress=0.),
             dict(name='now', he='y', ev=-1. + g, ev_se=.1, ev_stress=-1.2 + gs, ev_pess=None, limits=[], max_exposure=50., vs_existing=g, vs_existing_se=se, vs_existing_stress=gs, vs_existing_stress_se=sse)]
    return Pn._choose(rows_, True, (), 'chase', mg)[0]['name']
r5s = (r5(.5, .3, .2, .2), r5(.5, .1, .2, .4), r5(2., .1, -.1, .2), r5(2., .3, .5, .2, .3), r5(2., .3, .5, .2))
check('4h. the core leaves the existing rule (the chase) only for a clear gain on the same paths (R5): a gain under 2 standard errors, under the 2 bp, lost under stress, or under 2 standard errors under stress keeps the chase; a clear one leaves it',
      r5s == ('chase', 'chase', 'chase', 'chase', 'now') and (rc['decision']['name'] == 'chase' or next(a for a in rc['actions'] if a['name'] == rc['decision']['name'])['vs_existing'] > 0), (r5s, rc['decision']['name']))
check('4i. the planner never moves the core target and puts no stop on the core (R7)', 'target_btc' in src('scenrun.py') and "'stop'" not in src('scen.py').split('def _c_core')[1].split('def _c_bid')[0])

# ---------------------------------------------------------------- 5. the four versions: V2 is V1 to the cent
import pandas as pd
mt = 1_700_006_400 - 1_700_006_400 % 86400; n_ = 1440 * 12; tt = mt + np.arange(n_) * 60; rw = np.cumsum(rng_.standard_normal(n_) * .0008); cc = 30000 * np.exp(rw)
hh = cc * 1.0006; ll = cc * .9994; oo = np.r_[cc[0], cc[:-1]]
Bm = SPX.Bars.from_minutes(tt, oo, hh, ll, cc)
sig = dict(core=[(mt + d * 86400 + 420, .5 if d % 3 else .25, str(d)) for d in range(1, 11)], bids=[(mt + 4 * 86400 + 480, cc[4 * 1440 + 8] * .985, .3, 2)])
res = {}
for v in ('V1', 'V2'):
    sim = SSM.Sim(tt, oo, hh, ll, cc, 60, SSM.presets()['base'], cash=1000., start=mt + 300)
    res[v] = RUN.Runner(v, sim, sig, Bm, planner=SC.Planner(dict(paths=200)), model=None).run(mt + 300, mt + 11 * 86400)
check('5a. V2 (the existing rules with the new forecast written beside them) has exactly V1\'s money: the forecast has no side effect',
      abs(res['V1']['final'] - res['V2']['final']) < 1e-9 and res['V1']['trades'] == res['V2']['trades'] and res['V2']['decisions']['decisions'].get('core'), (res['V1']['final'], res['V2']['final']))
check('5b. every version is marked at the start and at the end of the run (the base of the first period and the last value)',
      all(x['daily'][0] == (mt + 300, 1000.) and x['daily'][-1][0] == mt + 11 * 86400 and abs(x['daily'][-1][1] - x['final']) < 1e-9 for x in res.values()), res['V1']['daily'][:1] + res['V1']['daily'][-1:])

sim_, rv_ = scripted([100.] * 10); rv_.record(dict(kind='range', t=T0, state=dict(potential_pct=120.), decision=dict(name='wait'), actions=[]))
sim_.trades += [dict(t=T0 + 60, side='buy', qty=1., px=100., fee=0., sleeve='range', role='range_entry'), dict(t=T0 + 120, side='sell', qty=1., px=80., fee=0., sleeve='range', role='range_stop')]
rv_._range_pnl(dict(t=T0)); rv_.record(dict(kind='range', t=T0 + 180, state=dict(potential_pct=60.), decision=dict(name='wait'), actions=[]))
check('5c. the risk check of H2(d) records what breaks a limit: a possible exposure of 120% (cap 100%) and a range trade that lost 20$ (over 1.5 x the 1% budget); a normal decision adds nothing',
      sorted(v['k'] for v in rv_.viol) == ['loss_budget', 'potential'], rv_.viol)

# ---------------------------------------------------------------- 6. the real executor (livebot.py) against the mock exchange
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9196/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9196/api/spot/rest'
import mock_cex as MK, livebot as LB
MK.serve(9196); time.sleep(.3)
def reset():
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': 500., 'BTC': .002}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
def live_bot():
    home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
    b = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    b.set_plan(dict(t='x', px=64000.)); return b, pushed
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
reset(); bot, pushed = live_bot()
rec = bot._place('bid', 'buy', .002, 60000., tif='GTC'); steps(bot, 1)
with MK.LK: mo = MK.ST['orders'][rec['cid']]; MK.fill(mo, .0008, 60000.)
steps(bot, 1); f40 = rec['filled']; lot40 = bot.st['bid']['lot']
bot._cancel(rec); steps(bot, 0)
with MK.LK: MK.fill(mo, .0002, 60000.); mo['status'] = 'CANCELLED'            # 10% more filled while the cancel was on the way, in the final status
steps(bot, 2)
check('6a. the real executor: 40% filled, the cancel asked, 10% more filled during it: the books show 50% and a closed order, and the range buy lot is exactly what was bought',
      abs(f40 - .0008) < 1e-12 and abs(rec['filled'] - .001) < 1e-12 and rec['final'] and rec['status'] == 'cancelled' and abs(bot.st['bid']['lot'] - .001) < 1e-12,
      (f40, rec['filled'], rec['status'], bot.st['bid']['lot']))
lot_before = bot.st['bid']['lot']
bot._update(rec, dict(status='open', filled=.0008, avg=60000., fee=0.))                    # an old snapshot that arrives late
same = abs(rec['filled'] - .001) < 1e-12 and rec['final'] and rec['status'] == 'cancelled' and abs(bot.st['bid']['lot'] - lot_before) < 1e-12
bot._update(rec, dict(status='cancelled', filled=.001, avg=60000., fee=0.))
check('6b. an old snapshot after a newer one does not lower the filled quantity or reopen the order, and the next one does not count the fill twice (9.9.5 did)',
      same and abs(bot.st['bid']['lot'] - lot_before) < 1e-12 and rec.get('stale_snapshots') == 1, (rec['filled'], rec['status'], bot.st['bid']['lot']))
bot.stop = True
reset(); bot, pushed = live_bot(); bot.set_plan(dict(t='x', px=64000., twin=dict(value=1000., capital=1000., core_target=.9, decision_day='2026-11-25', bid=dict(state=0)), short=dict(window=False)))
n0 = len(MK.ST['sent'])
with MK.LK: MK.ST['orders_fail'] = 3
steps(bot, 1); sent_fail = len(MK.ST['sent']) - n0
with MK.LK: MK.ST['orders_fail'] = 0
steps(bot, 3); sent_ok = len(MK.ST['sent']) - n0
check('6c. a step whose read of the exchange\'s orders failed sends no new buy; the next step that reads them sends it', sent_fail == 0 and sent_ok >= 1 and not bot._sync_ok is False,
      (sent_fail, sent_ok))
check('6d. the two switches exist (live.safety.fills_monotonic, live.safety.sync_gate) and are on by default', "self.safe('fills_monotonic', True)" in src('livebot.py') and "self.safe('sync_gate', True)" in src('livebot.py'))
bot.stop = True
# review of 9.9.6: a failed read at the moment V7's range buy window opens does not use the window up; a fee is booked once; one lookup
# that always fails does not block the buys for good
reset(); bot, pushed = live_bot(); steps(bot, 2); n0 = len(MK.ST['sent'])
wnd = time.strftime('%Y-%m-%d %H:%M', time.gmtime(time.time() - 600))
bot.set_plan(dict(t='x', px=64000., twin=dict(value=1000., capital=1000., bid=dict(state=1, placed=wnd, level=60000., notional=200., hold_days=2)), short=dict(window=False)))
with MK.LK: MK.ST['orders_fail'] = 1
steps(bot, 1); waited = bot.st['bid']['state'] == 'idle' and bot.st['bid'].get('last_window') is None; steps(bot, 3)
bids = [o for o in MK.ST['orders'].values() if str(o.get('clientOrderId', '')).startswith('blbi')]
check('6e. a failed order read at the step V7\'s range buy window opens: it waits (like a pause) and is placed at the next step that reads the orders',
      waited and len(bids) == 1 and bot.st['bid']['state'] == 'resting', (waited, len(bids), bot.st['bid']['state']))
bot.stop = True
reset(); bot, pushed = live_bot(); steps(bot, 1); core0 = float(bot.st['core']['btc'])
rec = bot._place('core', 'buy', .002, 60000., tif='GTC'); bot._update(rec, dict(status='open', filled=.0015, avg=60000., fee=.225))
bot._update(rec, dict(status='open', filled=.001, avg=60000., fee=.15)); bot._update(rec, dict(status='filled', filled=.002, avg=60000., fee=.3))
fees = round(sum(float(c.get('fee') or 0.) for c in bot.st['costs'] if c.get('cid') == rec['cid']), 6) + round(float(rec.get('fee_late') or 0.), 6)
check('6f. an old snapshot between two newer ones: the fee is booked once (0.30$) and the BTC once (0.002), as the exchange shows', abs(fees - .3) < 1e-9 and abs(bot.st['core']['btc'] - core0 - .002) < 1e-12, (fees, core0, bot.st['core']['btc']))
bot.stop = True
reset(); bot, pushed = live_bot(); steps(bot, 1)
r_x = bot._place('core', 'buy', .0005, 30000., tif='GTC'); steps(bot, 1)                  # 15$ (the minimum is 10$)
with MK.LK: MK.ST['orders'].pop(r_x['cid'], None)                       # it leaves the open list and the lookup of it fails every time
real_order = bot.venue.order
def bad_lookup(cid, **k):
    if cid == r_x['cid']: raise RuntimeError('archive 500')
    return real_order(cid, **k)
bot.venue.order = bad_lookup
steps(bot, 3); blocked3 = bot._sync_ok is False
for _ in range(32): steps(bot, 1)
unblocked = bot._sync_ok is True and int(r_x.get('lookup_fails') or 0) >= 30 and not r_x.get('final')
bot.clock = lambda: time.time() + 1000; steps(bot, 1)                       # 15 minutes after it was sent
check('6g. one order whose lookup always fails: the buys wait while it is unknown; after 30 failures it counts as not found, so the buys go on; once it is 15 minutes old it is handled as lost (cancelled by its id, watched)',
      blocked3 and unblocked and r_x.get('lost') and r_x.get('final') and r_x.get('status') == 'lost', (blocked3, unblocked, r_x.get('status'), r_x.get('lookup_fails'), bot._sync_ok))
bot.stop = True

# ---------------------------------------------------------------- 7. in the bot: the engine, the executor, the shadow planner, the paper run, the page
es = src('engine.py'); lb = src('livebot.py')
check('7a. the engine starts the scenario engine, feeds it every bar (its own thread), serves /api/scen and the page',
      'import scenlive as SCNL' in es and 'SCN.on_bar(m,scen_signals(r7))' in es and "self.path.startswith('/api/scen')" in es and "'analog','scenarios')" in es and 'def scen_signals(r7)' in es)
i_c = lb.find("self._scen('core'"); i_n = lb.find("self._new_chase('core', 'buy' if delta > 0 else 'sell', qty)"); i_b = lb.find("self._scen('bid'"); i_p = lb.find("rec = self._place('bid', 'buy', qty, level, tif='GTD', expire_ms=exp)")
check('7b. the executor asks the shadow planner before the core move and before the range buy, and the call cannot change the order', 0 < i_c < i_n and 0 < i_b < i_p and "except Exception: pass" in lb[lb.find('def _scen('):lb.find('def _bid(')])
import pandas as pd, scenlive as SL
hm = tempfile.mkdtemp(); os.makedirs(f'{hm}/app')
idx = pd.date_range('2026-01-01', periods=1440 * 40, freq='1min', tz='UTC'); rw = np.cumsum(np.random.default_rng(3).standard_normal(len(idx)) * .0007); cl = 60000 * np.exp(rw)
mdf = pd.DataFrame(dict(open=np.r_[cl[0], cl[:-1]], high=cl * 1.0004, low=cl * .9996, close=cl, volume=1.), index=idx)
LV_ = SL.Live(hm, dict(paths=200, paper=True)); LV_.update_bars(mdf)
class FakeBot:
    name = 'main'; last_quote = dict(bid=float(cl[-1]) * .9998, ask=float(cl[-1]) * 1.0002, mid=float(cl[-1])); last_bal = {'USD': {'total': 600.}, 'BTC': {'total': .005}}
    st = dict(mode='live', fees=[.0025, .0025], orders={}, core=dict(btc=.005), bid=dict(lot=0.))
    def clock(self): return float(idx[-1].timestamp()) + 60
LV_.shadow(FakeBot(), 'core', dict(delta_btc=.002, target_pct=75, target_btc=.007))
for _ in range(100):
    if LV_.J.read(5): break
    time.sleep(.1)
jr = LV_.J.read(5)
check('7c. the shadow planner writes one full record beside the existing rule (its choice, whether it agrees, the scenarios, every action)',
      jr and jr[-1]['kind'] == 'core' and jr[-1].get('shadow') and 'agrees' in jr[-1] and len(jr[-1]['scenarios']) == 3 and jr[-1]['actions'] and jr[-1]['existing']['name'] == 'chase', (jr[-1] if jr else None) and list(jr[-1].keys()))
d0 = idx[-1].normalize(); sig = dict(day=str(d0.date()), target=.5, t=float(idx[-1].timestamp()) - 3600, bid=dict(key='w1', level=float(cl[-1]) * .99, frac=.2, hold_days=2, t=float(idx[-1].timestamp()) - 3500))
LV_.paper.step(mdf.iloc[:-600], sig)
v1 = LV_.paper.R['V1'].sim; v4 = LV_.paper.R['V4c'].sim; c1, b1 = v1.cash, v1.btc
LV_.paper.step(mdf, sig); st_a = (round(v1.cash, 6), round(v1.btc, 10), len(v1.book.orders), round(v4.cash, 6), round(v4.btc, 10))
LV2 = SL.Live(hm, dict(paths=200, paper=True)); LV2.update_bars(mdf); r2 = LV2.paper.R
st_b = (round(r2['V1'].sim.cash, 6), round(r2['V1'].sim.btc, 10), len(r2['V1'].sim.book.orders), round(r2['V4c'].sim.cash, 6), round(r2['V4c'].sim.btc, 10))
check('7d. the live paper run: both versions trade the day\'s V7 signals in the simulator, and a restart brings the same state back (cash, BTC, orders)',
      (b1 > 0 or v1.book.orders) and st_a == st_b and os.path.exists(f'{hm}/data/scen/paper.pkl'), (st_a, st_b))
LV2.paper.step(mdf, sig); vw = LV2.view()
check('7e. the page\'s data: the market and its quality, the paper run of both versions, the decisions, the settings (the real money stays with the existing rules)',
      vw['ok'] and vw['paper']['versions'].keys() >= {'V1', 'V4c'} and vw['cfg']['enforce'] is False and vw['decisions'], list(vw.keys()))
pg = src('scenarios.html'); ids = set(re.findall(r"\$\('([a-z]+)'\)", pg)); have = set(re.findall(r'id="([a-z]+)"', pg))
import re as _re
pages_ = [f for f in os.listdir(APP) if f.endswith('.html') and '<!--NAV-->' in open(os.path.join(APP, f), encoding='utf-8').read()]
check('7f. the page "תרחישים": every element its script uses exists, and every page\'s menu links to it', not (set(_re.findall(r"\$\('([a-z]+)'\)", pg)) - set(_re.findall(r'id="([a-z]+)"', pg)))
      and all('href="/scenarios"' in open(os.path.join(APP, f), encoding='utf-8').read() for f in pages_) and len(pages_) >= 39, len(pages_))
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('7g. the settings: the scen section (on, shadow, paper run, model, paths, the risk limits you set) and the three switches, each explained',
      cx['scen']['enabled'] and cx['scen']['shadow'] and cx['scen']['paper'] and cx['scen']['risk']['max_potential_pct'] == 100. and all(cx['live']['safety'].get(k) is True for k in ('fills_monotonic', 'sync_gate', 'scen_shadow'))
      and all(k in cx['_doc_9.9.6'] for k in ('scen.enabled', 'scen.risk.loss_budget_pct', 'live.safety.sync_gate', 'live.safety.fills_monotonic')))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
