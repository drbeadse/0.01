"""V0.11 stage 2: the fix round after the third independent check of batches S2A (exit watchdog) and S2B (switches of the pre-trade gate, the owner's cap).
Each section is one or more of that check's 21 issues (counted from 1); its checks fail on the code before this round and pass on it. Checks that pass
on both are named so: they pin a behaviour nothing held (each has its break in tests/mutate.py).
A  issues 1 and 2: every sleeve's buy leaves room under the owner's cap for every other buy that can still fill; V7's core before V7's range buy.
B  issues 3, 4 and 10: a cap whose amount is not known, or is for other money, is no 'no cap'.
C  issue 5: a buy whose answer was lost is counted once.
D  issues 6 and 16: an exit is never held because the gate's context could not be built; an error of the gate answers to gate.safety's own mode.
E  issues 17 and 18: the control page's line of the gate and of the approvals.
F  issues 19 and 20: what the plan explains is cut at the cap; the turnover explains the part of a buy the cap lets through.
G  issues 7, 8, 9, 11, 12, 13 and 14: the exit watchdog, the target of the same day, exits in pieces, an exit the owner's lower cap causes.
H  issue 15: the chat of the alerts.   I  issue 21: legal documents that look the same.   J  the switches in the registry, the example config and the page.
K  the last fix round (after a re-check): the owner's own amounts are in no text of the package; the supervisor reads the account's size from its file of facts. (G13, G14 and the changed I1, I2 are of that round too.)
Throwaway folders, the in-process paper venue, a fake Telegram on 127.0.0.1 and constructed pages only: no internet, no keys, no real orders. No stored market data is read."""
import os, sys, json, time, copy, random, re, shutil, subprocess, tempfile, traceback, collections, itertools, inspect, threading
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, policy as PL, pretrade as PT, guardian as GD, venuewatch as VW, risk as RK, monitors as MO, cexapi as CX

CH = PT.CHECKS
ALL_ON = {'gate': 'on', **{'gate.' + c: 'on' for c in CH}}
NEW = ('cap_all_sleeves', 'cap_core_first', 'cap_unknown_waits', 'cap_down_sells', 'exit_pieces')          # this round's switches of live.safety, all on by default
iso = lambda t: time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t)) + '+00:00'
NODE = shutil.which('node')


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


def codes(b): return collections.Counter(x.get('code') for x in blocks(b))


def spy(E):
    """every call the bot makes on the venue that changes something, with its time (a cancel by the number of the order it cancels: the ids hold a random part)"""
    v = E.bot.venue; out = []; ids = []; p0, c0 = v.place, v.cancel
    def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        out.append(('P', round(E.T[0] - 1.8e9, 1), (E.bot.st['orders'].get(cid) or {}).get('sleeve'), side, otype, round(float(qty), 8), price, tif)); ids.append(cid); return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
    def cancel(cid): out.append(('C', round(E.T[0] - 1.8e9, 1), ids.index(cid) if cid in ids else -1)); return c0(cid)
    v.place, v.cancel = place, cancel; return out


# ================================================================ A. the owner's cap and every sleeve's buys (issues 1, 2)
class Acc:
    """a real-money executor on the paper venue under an owner's cap, with the real Risk Authority deciding every 5 minutes as the engine's bar does"""
    def __init__(self, usd=1000., pct=80., core=0., sleeves=None, enforce=None, safety=None, cfg=None, usd_cap=0., **kw):
        sl = dict(core=True, bid=False, swing=False, lab=False); sl.update(sleeves or {})
        self.E = E = Env(usd=usd, px=70000., core_target=core, cfg=dict(dict(enforce=dict(enforce or {'gate': 'shadow'}), sleeves=sl), **(cfg or {})), safety=dict(dict(kill_switch=False), **(safety or {})), **kw)
        self.b = b = E.bot; b.net_flows = lambda: 0.; self.usd = usd; self.pct = pct; self.v = b.venue; E.plan['twin']['value'] = usd
        self.A = RK.Authority(E.home, cfg=dict(max_btc_exposure_pct=pct, max_btc_usd=usd_cap, dd_block=False), clock=E.clock); self.dec = None; self.at = -1e9; self.top = -1e9

    def decide(self): self.dec = (self.A.decide([RK.read_spot(self.b, self.E.P[0])], dq={}, cycle_id=None).get('accounts') or {}).get('main'); self.at = self.E.T[0]; return self.dec

    def open_buys(self): return [((self.b.st['orders'].get(c) or {}).get('sleeve'), round((o['qty'] - o['filled']) * o['price'], 2)) for c, o in self.v.ords.items() if o['status'] == 'open' and o['side'] == 'buy']

    def go(self, n=1, dt=20., low=0., bar=300.):
        E, b = self.E, self.b
        for _ in range(n):
            E.T[0] += dt
            if E.T[0] - self.at >= bar: self.decide()
            p = E.plan; p['risk'] = self.dec; p['px'] = E.P[0]; p['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=E.T[0]); p['dq'] = dict(blocked=[], ok=True); b.set_plan(copy.deepcopy(p))
            b.px_live = (E.P[0], E.T[0]); b.ref_live = dict(binance=(E.P[0] * 1.0003, E.T[0]), bitstamp=(E.P[0], E.T[0])); b._bal_t = 0
            if low: E.LOW[0] = E.P[0] * (1 - low)
            b.step(); self.top = max(self.top, round(self.held() + sum(u for _, u in self.open_buys()) - self.cap(), 2))
        return self

    def bid(self, share=.3, depth=.01): self.E.plan['twin']['bid'] = dict(state=1, placed=iso(self.E.T[0]), level=round(self.E.P[0] * (1 - depth), 1), notional=self.usd * share, hold_days=2); return self
    def target(self, t, day): self.E.plan['twin'].update(core_target=t, decision_day=day); return self
    def held(self): return float(self.v.bal['BTC']) * self.E.P[0]

    def fill(self):
        """every buy that rests fills whole at its price: the dollars of BTC held and bought over the cap as it was before (below 0: under it)"""
        h, c, u = self.held(), self.cap(), sum(u for _, u in self.open_buys())
        for o in list(self.v.ords.values()):
            if o['status'] == 'open' and o['side'] == 'buy': self.v._fill(o, o['qty'] - o['filled'], o['price'], self.v.fm)
        assert not self.open_buys(); return round(h + u - c, 2)

    def cap(self): return min(self.pct / 100. * (float(self.v.bal['BTC']) * self.E.P[0] + float(self.v.bal['USD'])), float('inf'))
    def lot(self): return self.v.limits().min_usd(self.E.P[0])


def after_core(usd, pct, who, safety=None, enforce=None):
    A = Acc(usd, pct, sleeves=dict(bid=True, swing=True), safety=dict(dict(swing_real=True, swing_needs_confirm=False, swing_max_share=.2), **(safety or {})), enforce=enforce); b = A.b; A.go(3, dt=10.).target(1., '2027-01-09')
    if who == 'bid first': A.bid()
    A.go(4 if who != 'bid first' else 6, dt=10.)
    if who == 'bid': A.bid()
    if who == 'ladder': A.E.harvest_on(budget=max(30., usd * .15)); b.st['harvest']['depth'] = 2
    if who == 'swing': A.E.plan['swing'] = dict(at=iso(A.E.T[0]), p=.8, theta=.65)
    A.go(3, dt=10.); r = A.open_buys(); return dict(over=A.fill(), lot=A.lot(), rest=r, top=A.top, core=round(sum(u for s, u in r if s == 'core'), 2), n=len([1 for r_ in b.st['orders'].values() if r_['side'] == 'buy']), deny=(b.st.get('gate') or {}).get('deny') or {})


def retried_bid(usd, pct, t, safety=None):
    """V7's decision and its range buy in one plan; the exchange refuses the first placement of the range buy, the bot tries again 10 minutes later beside the core's resting order"""
    A = Acc(usd, pct, sleeves=dict(bid=True), safety=safety); A.go(5); n = [0]; p0 = A.v.place; b = A.b
    def place(cid, side, *a, **k):
        if (b.st['orders'].get(cid) or {}).get('sleeve') == 'bid' and not n[0]: n[0] = 1; raise CX.CexError('Too many requests', http=429)
        return p0(cid, side, *a, **k)
    A.v.place = place; A.target(t, '2027-02-02').bid(share=(1 - t) * .99, depth=.04); A.go(45); r = A.open_buys(); return dict(over=A.fill(), lot=A.lot(), rest=r, refused=n[0], bid=round(sum(u for s, u in r if s == 'bid'), 2))


def cap_every_sleeve():
    out = {(u, p, w): after_core(u, p, w) for u in (250., 1000., 10000.) for p in (50., 80.) for w in ('bid', 'ladder', 'swing', 'bid first')}
    bad = {k: r for k, r in out.items() if r['over'] > r['lot'] + .01 or r['top'] > r['lot'] + .01 or not r['rest']}
    off = {(u, p, w): after_core(u, p, w, safety=dict(cap_all_sleeves=False)) for u in (1000.,) for p in (50., 80.) for w in ('bid', 'swing')}
    check('A1. an owner\'s cap (50%, 80%; 250, 1,000, 10,000 USD), V7 at 100%, the core\'s buy resting, then another sleeve\'s buy comes (the range buy\'s window, the ladder, a swing) or came first: at no step do the BTC held '
          'and every resting buy pass the cap by more than one minimum order, and neither does the account after all of them fill; with live.safety.cap_all_sleeves off (stage 1) the second sleeve\'s buy passed it',
          not bad and all(r['over'] > 2 * r['lot'] for r in off.values()), (bad, off))
    R = {(u, p, t): retried_bid(u, p, t) for u in (250., 1000., 10000.) for p, t in ((50., .5), (80., .75), (95., .75))}; R0 = retried_bid(1000., 80., .75, safety=dict(cap_all_sleeves=False))
    check('A2. the same when the exchange refuses the range buy once and the bot sends it again ten minutes later (429, safety.bid_window_retry) beside the core\'s resting order, at caps of 50, 80 and 95%: what fills stays under the '
          'cap plus one minimum order, and the retry is really there wherever the cap leaves room for it; with the switch off the second try passed the cap',
          all(r['over'] <= r['lot'] + .01 for r in R.values()) and all(R[(u, p, .75)]['bid'] > 10. and R[(u, p, .75)]['refused'] for u in (250., 1000., 10000.) for p in (80., 95.)) and R0['over'] > 2 * R0['lot'], (R, R0))


def random_day(seed, safety, pct=100., steps=120, usd_cap=0.):
    """a random day of the executor with every sleeve: targets, the range buy's window, a swing, the ladder, touches, partial fills, cancels a poll late; every venue call with its time"""
    rng = random.Random(seed * 7919 + 5); usd = rng.choice([250., 1000.])
    A = Acc(usd, pct, core=rng.choice([0., .3]), sleeves=dict(bid=True, swing=True), safety=dict(dict(swing_real=True, swing_needs_confirm=False, swing_max_share=.2), **safety), usd_cap=usd_cap,
            cfg=dict(reprice_minutes=rng.choice([1., 3.]), chase_max_hours=.4, max_order_usd=rng.choice([0, 0, 120.])), part=rng.choice([1., .5]), delay_cancel=rng.random() < .3); c = spy(A.E); d = 0
    if rng.random() < .6: A.E.harvest_on(budget=usd * .15)
    for i in range(steps):
        if rng.random() < .07: d += 1; A.target(rng.choice([0., .3, .6, .9, 1.]), f'2027-02-{d % 28 + 1:02d}')
        if rng.random() < .04: A.bid(share=rng.choice([.1, .3]), depth=rng.choice([.004, .02]))
        if rng.random() < .04: A.E.plan['twin']['bid'] = dict(state=0)
        if rng.random() < .04: A.E.plan['swing'] = dict(at=iso(A.E.T[0]), p=.8, theta=.65)
        A.E.P[0] = round(A.E.P[0] * (1 + rng.gauss(0, .0015)), 1); A.go(1, dt=rng.choice([20., 60.]), low=rng.choice([0., 0., .002, .006]))
    return dict(calls=c, over=A.top, lot=A.lot(), sleeves=sorted({r['sleeve'] for r in A.b.st['orders'].values() if r['side'] == 'buy'}), cut=codes(A.b).get('size_cut', 0) + codes(A.b).get('cap_room', 0))


def cap_identity():
    off = {k: False for k in NEW}; seen = set(); diff = []; n = 0
    for s in range(8):
        a, b_ = random_day(s, {}), random_day(s, off); seen |= set(a['sleeves']); n += len(a['calls'])
        if a['calls'] != b_['calls']: diff.append((s, next((i, x, y) for i, (x, y) in enumerate(itertools.zip_longest(a['calls'], b_['calls'])) if x != y)))
    check(f'A3. with no owner\'s cap set (the default) this round changes no order: eight random days with the core, the range buy, the swing and the ladder, partial fills, late cancels and touches give the same {n} calls of the '
          'venue at the same times with the round\'s five switches on and off (passes on both)', not diff and n > 180 and {'core', 'bid', 'swing', 'harvest'} <= seen, (diff[:3], n, sorted(seen)))
    R = [random_day(s, {}, pct=p) for s in range(5) for p in (50., 80.)]; R0 = [random_day(s, off, pct=p) for s in range(5) for p in (50., 80.)]
    # the drift of the price can carry what is held over the cap; what the bot itself adds is judged at the moment it is sent (Acc.top: the most, over the steps, of the BTC held and every resting buy at its price, less the cap of that step)
    check('A4. on the same random days under a cap of 50 or 80% the round\'s sizing keeps the BTC held and every resting buy closer to the cap than stage 1 did, on every day, and it is stage 1 that passes it by more than two minimum orders and the price\'s own move',
          all(r['over'] <= max(r0['over'], r['lot'] * 2) + .01 for r, r0 in zip(R, R0)) and sum(max(r0['over'], 0.) - max(r['over'], 0.) for r, r0 in zip(R, R0)) > 100., [(r['over'], r0['over']) for r, r0 in zip(R, R0)])


sect('A1_cap_sleeves', cap_every_sleeve)
sect('A3_cap_identity', cap_identity)


def core_first():
    def day(first, pieces=0, **sf):
        A = Acc(1000., 80., sleeves=dict(bid=True), safety=sf, cfg=dict(max_order_usd=pieces)); A.go(3)
        if first == 'bid': A.bid().go(3).target(1., '2027-01-09').go(4)
        else: A.target(.75, '2027-01-09').go(1); A.bid().go(3)
        r = dict(A.open_buys()); return {k: round(v) for k, v in r.items()}, A.top, codes(A.b)
    on, off, pc, pc0 = day('bid'), day('bid', cap_core_first=False), day('core', 120.), day('core', 120., cap_core_first=False)
    check('A5. V7\'s core before V7\'s range buy (the owner session\'s order, live.safety.cap_core_first): an owner\'s cap of 80% of 1,000 USD, a range buy of 300 resting, then V7 goes to 100%: the range buy gives way in the same step '
          'and the core asks for the whole 800; with the switch off the core got the 500 the range buy left. The range buy that comes while the core buys 750 in pieces of 120 leaves room for the pieces not sent yet (50 of its 120 are left for it; off: 120)',
          on[0].get('core') == 800 and 'bid' not in on[0] and 299 <= off[0].get('bid', 0) <= 300 and 499 <= off[0].get('core', 0) <= 501 and pc[0].get('core') == 120 and 45 <= pc[0].get('bid', 0) <= 50 and pc0[0].get('bid') == 120 and on[1] <= 10., (on, off, pc, pc0))


def cap_lowered():
    out = {}
    for who in ('bid', 'core', 'ladder', 'swing'):
        A = Acc(1000., 80., sleeves=dict(bid=True, swing=True), safety=dict(swing_real=True, swing_needs_confirm=False, swing_max_share=.6)); b = A.b; A.go(3)
        if who == 'bid': A.bid(share=.6)
        if who == 'core': A.target(.7, '2027-01-09')
        if who == 'ladder': A.E.harvest_on(budget=600.); b.st['harvest']['depth'] = 3
        if who == 'swing': A.E.plan['swing'] = dict(at=iso(A.E.T[0]), p=.8, theta=.65)
        A.go(4); mine = b._place('manual', 'buy', round(50. / A.E.P[0], 8), round(A.E.P[0] * .95, 1), tif='GTC'); A.go(1); r0 = A.open_buys(); o0 = [dict(r) for r in b.st['orders'].values() if not r.get('final') and r['side'] == 'buy' and r['sleeve'] not in ('manual',)]
        A.A.cfg['max_btc_exposure_pct'] = A.pct = 10. if who == 'ladder' else 25.; A.at = -1e9; A.go(1); r1 = A.open_buys(); o1 = [dict(r) for r in b.st['orders'].values() if not r.get('final') and r['side'] == 'buy' and r['sleeve'] not in ('manual',)]
        same = {(r['price'], r.get('expire_ms')) for r in o1} <= {(r['price'], r.get('expire_ms')) for r in o0} if who == 'bid' else True
        out[who] = dict(was=round(sum(u for _, u in r0)), now=round(sum(u for _, u in r1)), manual=[u for s, u in r1 if s == 'manual'], own=round(sum(u for s, u in r1 if s != 'manual')), same=same, one_step=True, cut=codes(b).get('size_cut', 0), mine=mine is not None and not mine.get('final'), cap=round(A.cap()))
    check('A6. the owner lowers his cap from 80% to 25% (10% for the ladder) while a buy rests (the range buy, the core, the ladder, a swing): in the step of the new decision the resting buys come down to the new cap plus less than one minimum order (the owner\'s own order of 47.50 counted and '
          'never touched), what is left is sent again smaller in the same step (the range buy at its own price until its own hour), and each one taken back is recorded with its reason (stage 1 left them as they were, above the cap)',
          all(r['was'] > r['cap'] + 30 and r['now'] <= r['cap'] + 10 and r['manual'] == [47.5] and r['mine'] and r['cut'] >= 1 and r['same'] for r in out.values()) and all(out[k]['own'] >= 185 for k in ('bid', 'core')), out)


def ladder_and_retry():
    # the most of (the BTC held + every open buy + this order) over the cap at the moment each buy is sent
    def watch(A):
        p0 = A.v.place; A.sent = []; A.over = -1e9
        def place(cid, side, otype, qty, price=None, *a, **k):
            if side == 'buy': A.over = max(A.over, round(A.held() + sum(u for _, u in A.open_buys()) + qty * (price or A.E.P[0]) - A.cap(), 2)); A.sent.append(((A.b.st['orders'].get(cid) or {}).get('sleeve'), round(qty * (price or A.E.P[0]))))
            return p0(cid, side, otype, qty, price, *a, **k)
        A.v.place = place; return A
    def ladder(on, pct=46., depth=1):
        A = watch(Acc(10000., pct, core=.45, safety=dict(cap_all_sleeves=on))); A.go(6, low=.004); A.over = -1e9; h = A.held(); A.E.harvest_on(budget=4000.); A.target(.75, '2027-01-09'); A.b.st['harvest']['depth'] = depth          # 75% of the 6,000 beside the ladder: the core keeps its 4,500
        A.go(6); n0 = len(A.sent); first = A.sent[-1:] or None; rng = random.Random(5)
        for i in range(60): A.E.P[0] = round(A.E.P[0] * (1 + rng.uniform(-.0008, .0008)), 1); A.go(1)
        return dict(held=round(min(h, A.held())), over=A.over, n=len(A.sent) - n0, first=first, rest=A.open_buys())
    r, off = ladder(True), ladder(False); two = ladder(True, pct=50., depth=3)
    check('A7. the ladder\'s buy beside a core that holds 45% under a cap of 46% of 10,000 USD: it is sent with the 100 USD the cap leaves (off: with its whole lot, over the cap), at no moment does the order that is sent carry the BTC held and the open buys over the cap by more than the fee paid since the decision, and the smaller order rests while the '
          'price moves the room a little (60 steps, at most 2 orders sent; a size compared with the uncut lot is cancelled and sent again all the time)', r['held'] > 4400 and r['over'] <= 6. and r['first'] and r['first'][0][0] == 'harvest' and 80 <= r['first'][0][1] <= 105 and r['n'] <= 2 and off['over'] > 50. and two['over'] <= 6. and two['n'] <= 6 and len(two['rest']) >= 2, (r, off, two))
    # a range buy the exchange itself cancelled is sent again: under the cap as it is now, and not while its amount is unknown
    def again(how):
        A = watch(Acc(1000., 80., sleeves=dict(bid=True))); b = A.b; A.go(3).bid().go(3); c = b.st['bid']['cid']; q0 = A.open_buys(); A.v.ords[c]['status'] = 'cancelled'; n0 = len(A.sent); A.over = -1e9; b.cap_cfg = lambda: dict(on=True, pct=80., usd=0.); out = dict(was=q0)
        if how == 'core': A.target(1., '2027-01-09')
        if how == 'unknown':
            d0 = A.decide; A.decide = lambda: (setattr(A, 'dec', dict(v=1, block_entries=False, why=[], size_factor=1., max_buy_usd=None, cap_set=True, t=round(A.E.T[0]))), setattr(A, 'at', A.E.T[0])); A.at = -1e9; A.go(4); out['waited'] = (len(A.sent) - n0, codes(b).get('cap_unknown', 0) > 0, b.st['bid']['state']); A.decide = d0; A.at = -1e9
        A.go(3); return dict(out, now=A.open_buys(), over=A.over, sent=A.sent[n0:])
    p, c, u = again('plain'), again('core'), again('unknown')
    check('A8. a range buy of 300 USD that the exchange cancelled on its own is sent again: whole when nothing changed; when V7\'s core took a target of 100% in the same step under a cap of 80% the core comes first with the whole 800 and it is not sent (before: both, 300 over the cap); while the amount of the cap is not known it waits, and goes when it is known',
          299 <= sum(x for _, x in p['now']) <= 300.1 and [s for s, _ in p['now']] == ['bid'] and c['over'] <= .5 and [s for s, _ in c['now']] == ['core'] and c['now'][0][1] > 795. and [s for s, _ in c['sent']] == ['core'] and u['waited'][0] == 0 and u['waited'][1] and u['waited'][2] == 'resting' and [s for s, _ in u['now']] == ['bid'], (p, c, u))


sect('A5_core_first', core_first)
sect('A7_ladder', ladder_and_retry)
sect('A6_cap_lowered', cap_lowered)


# ================================================================ B. a cap whose amount is not known is no 'no cap' (issues 3, 4, 10)
def unknown_cap():
    out = {}
    for nm, risk in (('no amount', dict(cap_set=True, max_buy_usd=None)), ('text', dict(cap_set=True, max_buy_usd='x')), ('nan', dict(cap_set=True, max_buy_usd=float('nan'))), ('other money', dict(cap_set=True, max_buy_usd=500., cap_usd=500., btc=0., money='shadow:1.0', acct='main')),
                     ('other account', dict(cap_set=True, max_buy_usd=500., cap_usd=500., btc=0., acct='second'))):
        for on in (True, False):
            A = Acc(1000., 80., core=0., sleeves=dict(bid=True), enforce={'gate': 'off'}, safety=dict(cap_unknown_waits=on)); b = A.b; b.cap_cfg = lambda: dict(on=True, pct=80., usd=0.); asked = []; b.risk_fn = lambda b_: asked.append(round(A.E.T[0] - 1.8e9)) and None
            A.decide = lambda A=A, risk=risk: (setattr(A, 'dec', dict(dict(v=1, block_entries=False, why=[], size_factor=1., t=round(A.E.T[0])), **risk)), setattr(A, 'at', A.E.T[0]))
            A.target(1., '2027-01-09').bid(); A.at = -1e9; A.go(5); out[(nm, on)] = (round(sum(u for _, u in A.open_buys())), len(asked), codes(b).get('cap_unknown', 0) + codes(b).get('size_cut', 0))
    wait = {k: v for k, v in out.items() if k[1]}; go_ = {k: v for k, v in out.items() if not k[1]}
    check('B1. a decision that says an owner\'s cap is set and gives no amount, an amount that cannot be read, or one made for other money or for another account: with the gate off no sleeve sends a buy, the Risk Authority is asked '
          'again (at most every 30 seconds) and the wait is in the ledger; with live.safety.cap_unknown_waits off as in stage 1 (the amount missing was read as no cap: the whole account)',
          all(v[0] == 0 and 2 <= v[1] <= 5 and v[2] >= 1 for v in wait.values()) and go_[('no amount', False)][0] >= 990 and all(v[1] == 0 for v in go_.values()), out)
    # the balance comes a minute after the bar: the answer of the authority is there in the next step, not in the next bar
    A = Acc(1000., 50., enforce={'gate': 'off'}); b = A.b; bal = A.v.balances; b.last_bal = None; b.cap_cfg = lambda: dict(on=True, pct=50., usd=0.); b.risk_fn = lambda b_: A.A.decide([RK.read_spot(b_, A.E.P[0])], dq={}, cycle_id=None, on_demand=True)['accounts'].get('main')
    A.v.balances = lambda: (_ for _ in ()).throw(CX.CexError('timeout', retry=True)); A.target(1., '2027-01-09').go(3); d0 = dict(A.dec); n0 = len(b.st['orders']); A.v.balances = bal; A.go(1); n1 = round(sum(u for _, u in A.open_buys())); A.dec = b.plan['risk']; A.go(1); n2 = round(sum(u for _, u in A.open_buys())); left = 300. - (A.E.T[0] - A.at)
    check('B2. the bar\'s decision was made while the balance could not be read (cap_set, no amount): nothing is bought until the balance is there, and in the step that reads it the authority is asked, answers for this money and the core asks for the cap (500 of 1,000 USD), long before the next bar',
          d0.get('cap_set') is True and d0.get('max_buy_usd') is None and n0 == 0 and max(n1, n2) == 500 and n2 <= 510 and left > 100, (d0, n0, n1, n2, left))
    # no cap set at all: nothing waits, whatever is missing
    r = {}
    for nm, dec in (('cap_set False', dict(cap_set=False, max_buy_usd=None)), ('no decision', None)):
        A = Acc(1000., 100., enforce={'gate': 'off'}); A.b.cap_cfg = lambda: dict(on=True, pct=100., usd=0.); A.decide = lambda A=A, dec=dec: (setattr(A, 'dec', None if dec is None else dict(dict(v=1, block_entries=False, t=round(A.E.T[0])), **dec)), setattr(A, 'at', A.E.T[0])); A.target(1., '2027-01-09'); A.at = -1e9; A.go(3); r[nm] = (round(sum(u for _, u in A.open_buys())), A.b._cap_why(), A.b._cap_miss())
    A = Acc(1000., 50.); A.go(2); A.b.plan = dict(A.b.plan, risk=None); A.b.cap_cfg = lambda: dict(on=True, pct=50., usd=0.); w1 = A.b._cap_why(); A.b.cap_cfg = lambda: dict(on=False, pct=50., usd=0.); w2 = A.b._cap_why(); A.b.cap_cfg = lambda: dict(on=True, pct=100., usd=200.); w3 = A.b._cap_why()
    check('B3. with no owner\'s cap nothing waits, also with no decision at all; when the decision is missing it is the settings that say whether a cap is set (a percentage under 100, or dollars; the authority switched off: none)',
          all(v[0] >= 990 and v[1] is None and v[2] is None for v in r.values()) and w1 and w2 is None and w3, (r, w1, w2, w3))


def exits_go_on():
    A = Acc(1000., 80., core=.6, enforce=ALL_ON); b = A.b; A.go(6, low=.003); h0 = A.held(); b.cap_cfg = lambda: dict(on=True, pct=80., usd=0.)
    A.decide = lambda: (setattr(A, 'dec', dict(v=1, block_entries=False, why=[], size_factor=1., max_buy_usd=None, cap_set=True, t=round(A.E.T[0]))), setattr(A, 'at', A.E.T[0])); A.at = -1e9; A.target(.1, '2027-01-09'); A.go(1)
    s = [r for r in b.st['orders'].values() if r['side'] == 'sell']; g = b.st['gate']
    check('B4. while the amount of the cap is not known an exit goes on (the core from 60% to 10%, every switch of the gate on): its order is sent in the same step and the gate has nothing against it', h0 > 500 and len(s) == 1 and s[0]['qty'] * A.E.P[0] > 400 and not any(x.get('side') == 'sell' and x.get('code', '').startswith('G_') and not x['code'].endswith('_would') for x in blocks(b)), (h0, s, g.get('deny')))


def paper_to_real(paper, pct, wait, on=True, gate='off'):
    """the account trades on paper money under a cap, the owner clicks to real money `wait` steps before the next bar; the engine's hooks (risk_ask, cap_hooks) as engine.py sets them"""
    A = Acc(1000., pct, enforce={'gate': 'off'} if gate == 'off' else ALL_ON, safety=dict(cap_unknown_waits=on), cfg=dict(shadow_usd=paper)); E, b = A.E, A.b; real = b.venue; RV0 = LB.RealVenue
    b.keys = lambda: dict(key='k', secret='s'); b.account = lambda: 'sub1'; b.api_factory = lambda k, s: None; b.test_connection = lambda *a, **k: None; real.fee_known = True
    def build(): b.venue = real if b.st['mode'] == 'live' else LB.SimVenue(E.quote, LB.Limits(None), .0025, .0025, state=b.st['sim'], clock=E.clock) if b.st['mode'] == 'shadow' else None
    b._build_venue = build; LB.RealVenue = type('RV', (RV0,), {'__new__': lambda cls, *a, **k: real}); b.cap_cfg = lambda: dict(on=True, pct=pct, usd=0.); b.risk_fn = lambda b_: A.A.decide([RK.read_spot(b_, E.P[0])], dq={}, cycle_id=None, on_demand=True)['accounts'].get('main')
    try:
        assert b.set_mode('off')['ok'] and b.set_mode('shadow', usd=paper)['ok']; A.v = b.venue; A.go(20, dt=15.); A.target(.9, '2027-01-20'); A.at = -1e9; A.go(20 - wait, dt=15.); d0 = dict(b.plan['risk'])
        r = b.set_mode('live', LB.CONFIRM); assert r.get('ok'), r; none_ = b.last_bal; A.v = real; top = 0.
        for i in range(wait + 60):
            k = b.plan['risk'] if isinstance(b.plan, dict) and (b.plan.get('risk') or {}).get('money') == b._cap_money() else None if on else A.dec          # the plan of the bar stays as it was until the next bar
            if k is not None and A.at > -1: A.dec = k
            A.go(1, dt=15., low=.003); top = max(top, A.held())
        return dict(d=d0.get('max_buy_usd'), money=str(d0.get('money')).split(':')[0], none=none_ is None, top=round(top), end=round(A.held()))
    finally: LB.RealVenue = RV0


def money_of_a_decision():
    R = {(p, w, g): paper_to_real(p, 50., w, gate=g) for p in (1000., 5000.) for w in (1, 6, 18) for g in ('off', 'on')}; off = paper_to_real(5000., 50., 18, on=False)
    check('B5. from paper money to real money with an owner\'s cap of 50%, 15, 90 and 270 seconds before the next bar, the paper account of the same size and five times larger, the gate off and on: the decision names the money it was made for (the mode '
          'and its start), the click clears the balance that was read on paper, and the real account (1,000 USD) never holds more than its own 500 + one minimum order; with the switch off the paper account\'s amount was used',
          all(r['money'] == 'shadow' and r['none'] and 450 <= r['end'] <= 510 and r['top'] <= 510 for r in R.values()) and off['top'] > 700, (R, off))


def own_switches():
    """check 9 and the headroom, each alone on (the rest of the gate in shadow), with an owner's cap and its decision missing in each way"""
    en = {'gate': 'on', **{'gate.' + c: 'shadow' for c in CH}}; out = {}
    F = {'missing': lambda A: A.b.plan.update(risk=None), 'empty': lambda A: A.b.plan.update(risk={}), 'other money': lambda A: A.b.plan['risk'].update(money='shadow:5'), 'one hour old': lambda A: A.b.plan['risk'].update(t=A.E.T[0] - 3600), '11 minutes old': lambda A: A.b.plan['risk'].update(t=A.E.T[0] - 660),
         'as it should be': lambda A: None, 'four minutes old': lambda A: A.b.plan['risk'].update(t=A.E.T[0] - 240)}
    for nm, f in F.items():
        for ck, e in (('exposure', dict(en, **{'gate.exposure': 'on'})), ('headroom', dict(en, **{'gate.exposure': 'on'}, headroom='on')), ('neither', en)):
            for cap in (50., 100.):
                A = Acc(1000., cap, core=.1, enforce=e); b = A.b; A.go(4, low=.003); b.cap_cfg = lambda: dict(on=True, pct=cap, usd=0.); f(A); g = b._gate(dict(sleeve='core', side='buy', qty=.0005, price=A.E.P[0], otype='Limit', pair='BTC-USD', decision=b.st['core'].get('day')))
                out[(nm, ck, cap)] = (g.get('code_enf') if g['enforce'] else None, {PT.who(r) for r in g['codes'] if r[0] == 'G_SAFETY_INPUT'})
    bad = [k for k, v in out.items() if (v[0] == 'G_SAFETY_INPUT') != (k[1] != 'neither' and k[2] == 50. and k[0] not in ('as it should be', 'four minutes old'))]
    who = {k[0]: v[1] for k, v in out.items() if k[1] == 'headroom' and k[2] == 50. and v[0]}
    check('B6. check 9 and the headroom fail closed under their own switches when an owner\'s cap is set and its decision is missing, empty, for other money, 11 minutes or an hour old (two bars are 10 minutes); 4 minutes old is fine; with the check in shadow the order '
          'goes; with no cap set it always goes (before: each of them was a pass)', not bad and all({'exposure', 'headroom'} <= v for v in who.values()), (bad, {str(k): str(v) for k, v in out.items() if k in bad}, who))
    # the three numbers of the cap live in the registry (uncalibrated), and the executor reads them there
    pr = {k: (PL.PARAMS[k][1], 'param.' + k in PL.uncalibrated(), PL.registry()['param.' + k].get('uncal')) for k in PL.PARAMS if k.startswith('cap.')}; lim = {}
    for v in (None, 900.):
        A = Acc(1000., 50., core=.1); b = A.b; A.go(4, low=.003); b.cfg['params'] = {'cap.decision_max_s': v} if v else {}; b.plan['risk'].update(t=A.E.T[0] - 660); lim[v] = bool(b._cap_miss())
    check('B8. the numbers of the cap (how old a decision may be, how often the authority is asked, how long the core waits for a cancel) are declared parameters at their design default, marked uncalibrated; a decision of 11 minutes is too old at 600 and not at 900',
          pr == {'cap.decision_max_s': (600., True, True), 'cap.ask_s': (30., True, True), 'cap.core_wait_s': (120., True, True)} and lim == {None: True, 900.: False}, (pr, lim))


def engine_asks():
    """the engine's own hooks on its own accounts: the executor can ask the Risk Authority inside its step, and knows what the settings say of the cap"""
    home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False), risk=dict(max_btc_exposure_pct=50.))); EN = EG.import_engine(home); b = EN.LVB; S0 = EN.S.get('price'); r = {}
    try:
        EN.S['price'] = 70000.; b.st['mode'] = 'shadow'; b.st['started_at'] = 1.8e9; b.last_bal = dict(BTC=dict(total=.001, hold=0.), USD=dict(total=930., hold=0.)); b.last_quote = dict(bid=69995., ask=70005., mid=70000., t=b.clock()); r['cfg'] = b.cap_cfg(); d = b.risk_fn(b); r['d'] = {k: d.get(k) for k in ('cap_set', 'cap_usd', 'max_buy_usd', 'money', 'acct')}
        b.plan = dict(risk=dict(v=1, cap_set=True, max_buy_usd=None, block_entries=False)); r['before'] = bool(b._cap_why()); r['asked'] = b._cap_ask(); r['after'] = b._cap_why()
    finally: EN.S['price'] = S0
    check('B7. the engine gives every account the two hooks: what the settings say of the owner\'s cap (50%), and the question to the Risk Authority inside a step (an account of 1,000 USD that holds 70 of BTC: a cap of 500, room for 430, for this account and this money); with them a cap without an amount is known in the next step',
          r['cfg'] == dict(on=True, pct=50., usd=0.) and r['d'] == dict(cap_set=True, cap_usd=500., max_buy_usd=430., money='shadow:1800000000.0', acct='main') and r['before'] and r['asked'] is True and r['after'] is None, r)


sect('B7_engine_asks', engine_asks)
sect('B1_unknown_cap', unknown_cap)
sect('B4_exits', exits_go_on)
sect('B5_paper_to_real', money_of_a_decision)
sect('B6_own_switches', own_switches)


# ================================================================ C. a buy whose answer was lost, counted once (issue 5)
def lost_once(usd, then, pct=50., tgt=.3):
    """the core's buy is sent, its answer is lost and the exchange does not show it (S0-10 holds it as lost); then another buy; then the lost one shows again and everything fills. Every check of the gate is on"""
    A = Acc(usd, pct, sleeves=dict(bid=True), enforce=ALL_ON, cfg=dict(chase_max_hours=4.)); b, v = A.b, A.v; hid = {}; lose = [False]; p0, o0, l0, c0 = v.place, v.open_orders, v.order, v.cancel
    def place(cid, side, *a, **k):
        r = p0(cid, side, *a, **k)
        if lose[0] and side == 'buy': hid[cid] = 1; lose[0] = False; raise CX.CexError('timeout', retry=True)
        return r
    def cancel(cid):
        if cid in hid: raise CX.CexError('Order not found')
        return c0(cid)
    v.place, v.cancel = place, cancel; v.open_orders = lambda: [o for o in o0() if o['cid'] not in hid]; v.order = lambda cid, since=None, created=None: None if cid in hid else l0(cid); A.go(20); A.target(tgt, '2027-01-09'); lose[0] = True; A.go(1); n = 0
    while n < 200 and not any(b._lost_wait(r) for r in b.st['orders'].values()): A.go(1); n += 1
    lost = sum(b._rest_btc(r) for r in b.st['orders'].values() if b._lost_wait(r)); mid = A.E.P[0]; c = b._gate_ctx(dict(sleeve='bid', side='buy', qty=.0005, price=mid, otype='Limit')); left = c['cap_room_usd'] - c['cap_inflight_usd']
    if then == 'bid': A.bid()
    else: A.target(1., '2027-01-10')
    A.go(6); hid.clear(); A.go(2); rest = A.open_buys(); return dict(over=A.fill(), lot=A.lot(), lost=round(lost * mid), left=round(left, 1), rest=rest, deny=(b.st.get('gate') or {}).get('deny') or {})


def lost_buy():
    R = {(u, w): lost_once(u, w) for u in (250., 1000., 10000.) for w in ('bid', 'core')}
    check('C1. a core buy of 30% whose answer was lost, held as lost, under a cap of 50% with every check of the gate on: check 9 counts it once (what it leaves of the cap is the cap less that buy), the range buy, or the core\'s own next '
          'buy to 100%, gets what is left, and when the lost one turns up and both fill the account is not above the cap (the range buy passed it to 60% without a denial); nothing is denied for it',
          all(r['over'] <= r['lot'] and abs(r['lost'] - .3 * k[0]) < 1.5 and abs(r['left'] - .2 * k[0]) < .02 * k[0] and len(r['rest']) == 2 and 'G_EXPOSURE_CAP' not in r['deny'] for k, r in R.items()), R)


sect('C1_lost_buy', lost_buy)


# ================================================================ D. the gate when its own context fails (issues 6, 16)
def every_line():
    """the context builder raises at each of its own lines in turn: (the gate's answer for five orders, the lines that ran)"""
    en = dict(ALL_ON, collar='on', flow_brake='on', headroom='on', envelope='on', intent_ids='on'); A = Acc(1000., 80., core=.5, enforce=en); b = A.b; A.go(6, low=.004); px = A.E.P[0]; hb = float(b.st['core']['btc'])
    b.st['core']['target'] = .1; b.st['bid']['lot'] = .0005; b.st['core']['btc'] = hb - .0005; day = b.st['core'].get('day'); p = A.E.plan; p['envelope'] = dict(mode='on', target=.1, codes=[], sleeves=dict(harvest=dict(ok=True))); b.set_plan(copy.deepcopy(p))
    sell = dict(sleeve='core', side='sell', qty=round(hb * .8, 8), price=round(px - 5, 1), otype='Limit', tif='IOC', pair='BTC-USD', decision=day)
    O = {'core exit': sell, 'the owner\'s sale': dict(sell, sleeve='liq', decision=None), 'a page sale': dict(sell, sleeve='manual', decision=None), 'range buy exit': dict(sell, sleeve='bid', qty=.0005, decision=None), 'buy': dict(sell, side='buy', qty=.0004)}
    code = LB.LiveBot._gate_ctx.__code__; l0 = code.co_firstlineno; lines = sorted({l for _, _, l in code.co_lines() if l and l > l0 + 3}); seen = collections.defaultdict(set); held = []; went = []; own = collections.Counter()
    def ask(o, line):
        fired = [0]
        def local(fr, ev, arg):
            if ev == 'line' and fr.f_lineno == line and not fired[0]: fired[0] = 1; raise RuntimeError('injected')
            return local
        sys.settrace(lambda fr, ev, arg: local if fr.f_code is code else None)
        try: return b._gate(dict(o)), fired[0]
        finally: sys.settrace(None)
    clean = {k: b._gate(dict(o))['enforce'] for k, o in O.items() if o['side'] == 'sell'}
    for l in lines:
        for k, o in O.items():
            g, f = ask(o, l)
            if not f: continue
            seen[k].add(l)
            if o['side'] == 'sell' and g['enforce']: held.append((k, l, g['code_enf'], g['why_enf']))
            if o['side'] == 'buy':
                b.cfg['enforce'] = dict(en, **{'gate.safety': 'shadow', 'intent_ids': 'shadow', 'envelope': 'shadow'}); g2, _ = ask(o, l); b.cfg['enforce'] = dict(en)
                if not g['enforce']: went.append((l, 'the buy went'))
                own[g['code_enf']] += 1
                if g2['enforce'] and 'רצועת המחיר' not in str(g2['why_enf']): went.append((l, 'held with gate.safety in shadow', g2['code_enf'], g2['why_enf']))
    return clean, seen, held, went, blocks(b), own


def broken_context():
    clean, seen, held, went, rec, own = every_line(); n = min(len(x) for x in seen.values()); cx = [x for x in rec if x.get('code') == 'gate_ctx']; same = collections.Counter((x.get('line'), x.get('text', '')[:60]) for x in cx)
    check(f'D1. an error at each line of the gate\'s context builder in turn ({n} lines and more, every switch on): no exit of the core or of the range buy, no sale of the owner and no sale from the page is held (the books that were not read counted as 0 held, and the exit was denied '
          'as a sale of nothing); a buy is held, under gate.safety (the last lines, which only read one check\'s own input, under that check), and with gate.safety in shadow it goes: no other check speaks of an input it never got (the free dollars, the plan\'s age; the collar answers for its own reference price); it is recorded with the line where it failed, once a day a line', not any(clean.values()) and n > 40 and not held and not went and own['G_SAFETY_INPUT'] > 40 and set(own) <= {'G_SAFETY_INPUT', 'G_DUP_INTENT', 'G_ENVELOPE'} and len(same) > 25 and set(same.values()) == {1} and all(x.get('line') for x in cx),
          (clean, {k: len(v) for k, v in seen.items()}, held[:4], went[:6], dict(own), len(cx), same.most_common(3)))
    # end to end: the core must go from 60% to 10% while the context cannot be built, for two hours
    out = {}
    for fault in (False, True):
        A = Acc(1000., 100., core=.6, enforce=ALL_ON, cfg=dict(chase_max_hours=.3)); A.go(20, dt=30., low=.004); A.target(.1, '2027-01-20'); f0 = PT.na_checks
        if fault: PT.na_checks = lambda *a, **k: 1 / 0
        try: A.go(120, dt=60.)
        finally: PT.na_checks = f0
        out[fault] = (round(A.held()), len([m for m in A.E.msgs if 'לא יצאה' in str(m)]))
    check('D2. the same end to end: the core goes from 60% to 10% in two hours whether the context is built or fails at every order (before: held at 60% with the owner paged)', out[False] == out[True] and out[True][0] <= 110 and out[True][1] == 0, out)


def broken_gate():
    """the pretrade module itself fails: which switch holds a buy"""
    r = {}; f0 = PT.check
    for sm in ('on', 'shadow', 'off'):
        A = Acc(1000., 100., core=.3, enforce=dict(ALL_ON, **{'gate.safety': sm})); A.go(2); PT.check = lambda *a, **k: 1 / 0
        try: r[sm] = tuple(A.b._gate(dict(sleeve='core', side=s, qty=.0005, price=A.E.P[0], otype='Limit', pair='BTC-USD'))['enforce'] for s in ('buy', 'sell'))
        finally: PT.check = f0
    A = Acc(1000., 100., core=.3, enforce=ALL_ON); A.go(2); e0 = A.b._en; A.b._en = lambda k: 1 / 0 if k.startswith('gate.') else e0(k); r['no mode can be read'] = tuple(A.b._gate(dict(sleeve='core', side=s, qty=.0005, price=A.E.P[0], otype='Limit', pair='BTC-USD'))['enforce'] for s in ('buy', 'sell'))
    check('D3. an error of the gate itself (pretrade.check raises) with the gate on: a buy is held when gate.safety is on, goes when it is in shadow or off, and when even that switch cannot be read its shipped default (shadow) counts; a sale always goes '
          '(before: with the module broken every buy was held whatever gate.safety said)', r == {'on': (True, False), 'shadow': (False, False), 'off': (False, False), 'no mode can be read': (False, False)}, r)


sect('D1_context', broken_context)
sect('D3_broken_gate', broken_gate)


# ================================================================ E. the control page's words (issues 17, 18)
def page_rows(key, states):
    """the page's own expression of a row, run in node on each of these answers"""
    html = open(os.path.join(APP, 'control.html'), encoding='utf-8').read(); d = tempfile.mkdtemp(prefix='t3p_'); HX.HOMES.append(d); p = os.path.join(d, 'l.js')
    if key == 'gate_states': m = re.search(r"if\(k=='gate_states'\)\{(.*?)\n (?=/\*|if\()", html, re.S); body = m.group(1).rstrip(); body = body[:-1] if body.endswith('}') and body.count('{') < body.count('}') else body
    else: body = re.search(r"if\(k=='" + key + r"'\)(return .*?;)\n", html).group(1)
    open(p, 'w', encoding='utf-8').write('const F=(k,s)=>{' + body + '};console.log(JSON.stringify(' + json.dumps(states, ensure_ascii=False, default=str) + ".map(s=>F('" + key + "',s))))")
    r = subprocess.run([NODE, p], capture_output=True, text=True, encoding='utf-8', timeout=60)
    try: return json.loads(r.stdout)
    except Exception: return [(r.stdout + r.stderr)[-500:]] * len(states)


def gate_line():
    if not NODE: print('NOTE: node is not installed: E1 and E2 (the lines of the control page) not run'); return
    PV = PT.PROVIDER; full = dict(ALL_ON, **{k: 'on' for k in PV.values() if k in PL.ENFORCE}); ny = dict(PL.ENFORCE_NOT_YET); PL.ENFORCE_NOT_YET.clear()
    try:
        A = Acc(1000., 100., core=.3, enforce=dict(full, **{'gate.cash': 'off'})); b = A.b; A.go(2); view = lambda: dict(gate=b.gate_view(), states=b.states_view(), monitors=b.monitors_view(), collar=b.collar_view(), flow=b.flow_view(), headroom=b.headroom_view()); S = [('cash off', view())]
        b.cfg['enforce'] = dict(full, **{'gate.cash': 'shadow'}); A.go(2); S.append(('cash shadow', view())); b.cfg['enforce'] = dict(full); A.go(2); S.append(('all on', view()))
        for ck, pv in PV.items():
            if pv in full and ck in CH: b.cfg['enforce'] = dict(full, **{pv: 'shadow'}); S.append((pv, view()))
        b.cfg['enforce'] = dict(full, gate='shadow'); S.append(('gate shadow', view()))
    finally: PL.ENFORCE_NOT_YET.update(ny)
    L = dict(zip([k for k, _ in S], [x.split(' · מצב מסחר')[0] for x in page_rows('gate_states', [v for _, v in S])])); sh = lambda t: t.split('בדיקות שעוד בצל: ')[1].split(') · ')[0] if 'בדיקות שעוד בצל: ' in t else ''
    own = {pv: (ck, sh(L[pv])) for ck, pv in PV.items() if pv in L and ck in CH}; n_ = re.search(r'ספירה מההתחלה\): .*?cash (\d+)', L['all on'])
    check('E1. the control page\'s line of the gate follows gate_view\'s effective mode, whatever the check was before: gate.cash off, then in shadow, then on (before: a check that was off once was "not relevant" for good, and one in shadow was left out); a check '
          'its mechanism\'s own key holds back is named with that key; how many steps a check was not relevant is a number beside it', 'בדיקות כבויות: cash' in L['cash off'] and sh(L['cash shadow']).startswith('cash') and 'cash' not in sh(L['all on']) and 'כבויות' not in L['all on'] and n_ and int(n_[1]) >= 1
          and len(own) == 5 and all(x == f'{ck} (מחזיק: enforce.{pv})' for pv, (ck, x) in own.items()) and sh(L['gate shadow']) == '' and 'שער: צל' in L['gate shadow'], (L, own))


def approvals_row():
    if not NODE: return
    h = EG.make_home(cfg=dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False), enforce=dict(envelope='on'))); E = EG.import_engine(h); A = Acc(1000., 100., core=.3); A.go(2); a0, l0 = dict(E.ACCTS), E.LVB; rows = {}
    try:
        E.ACCTS['main'] = E.LVB = A.b
        for nm, en in (('gate shadow', {'gate': 'shadow', 'gate.envelope': 'on', 'envelope': 'on'}), ('gate.envelope shadow', dict(ALL_ON, envelope='on', **{'gate.envelope': 'shadow'})), ('whole chain', dict(ALL_ON, envelope='on')), ('all in shadow', dict(ALL_ON, envelope='shadow'))):
            A.b.cfg['enforce'] = en; E.conf.setdefault('enforce', {})['envelope'] = en['envelope']; rows[nm] = dict(E.control_view()['state'].get('route_approve') or {})
    finally: E.ACCTS.clear(); E.ACCTS.update(a0); E.LVB = l0
    t = dict(zip(rows, page_rows('route_approve', list(rows.values()))))
    check('E2. the row of the routes\' approvals shows the weakest switch of its chain and names it: enforce.envelope on under a gate in shadow is "shadow (held by gate)", under gate.envelope in shadow the same with that name, and "enforces" only with the whole chain on (it always '
          'read "enforces"); and it says in words that on the core\'s target enforce.envelope acts alone', t['gate shadow'].startswith('צל: רישום בלבד (מחזיק אותה: gate)') and t['gate.envelope shadow'].startswith('צל: רישום בלבד (מחזיק אותה: gate.envelope)') and t['whole chain'].startswith('אוכפת · ')
          and t['all in shadow'].startswith('צל: רישום בלבד') and all('על היעד של הליבה enforce.envelope פועל לבד: ' + ('אוכף' if k != 'all in shadow' else 'צל') in x for k, x in t.items()), (rows, t))


sect('E1_gate_line', gate_line)
sect('E2_approvals', approvals_row)


# ================================================================ F. what the plan explains, under a cap (issues 19, 20)
def beside_ladder(usd, pct, lots, extra=.05, cut=True):
    """the ladder holds lots, V7 goes to 100% and the core buys what the cap leaves; then a buy nothing explains fills. The guardian's findings before and after it, with its own reading of the exchange"""
    A = Acc(usd, pct, safety=dict(cap_all_sleeves=cut), cfg=dict(chase_max_hours=1., harvest_orders_per_day=900, max_orders_per_day=900)); E, b, v = A.E, A.b, A.v; A.go(3); E.harvest_on(budget=usd * .15); b.st['harvest']['depth'] = 3; A.go(4); k = 0
    while lots and b.hv_btc() * E.P[0] < lots * usd and k < 60: k += 1; E.P[0] = round(E.P[0] * .996, 1); A.go(3, low=.001)
    A.target(1., '2027-01-09').go(6); A.go(12, low=.0015); A.go(60)
    def audit():
        q = b.last_quote; opn = [dict(clientOrderId=c, side=o['side'].upper(), status='NEW', requestedAmountCcy1=o['qty'], executedAmountCcy1=o['filled'], price=o['price']) for c, o in v.ords.items() if o['status'] == 'open']
        a = GD.audit_one({'BTC': {'balance': v.bal['BTC']}}, opn, dict(bestBid=q['bid'], bestAsk=q['ask']), b.st.get('headroom_pub') or {}, b.st['orders'], E.T[0]); c_ = ((b.st.get('headroom_pub') or {}).get('caps') or {}).get('acct') or {}; return [f for f in a['findings'] if f['kind'] == 'headroom'], a['exposure_usd'], c_
    f0, _, c0 = audit(); mid = E.P[0]; v.bal['USD'] = max(float(v.bal['USD']), extra * usd * 1.1); g0 = b._gate; b._gate = lambda o: None; b._place('core', 'buy', v.limits().qty(extra * usd / mid), v.limits().px_buy(mid * 1.003), tif='IOC'); b._gate = g0; A.go(3); f1, x1, c1 = audit()
    return dict(before=bool(f0), found=bool(f1), over=round(x1 - c1.get('cap_usd', 0), 1), expl=round(c0.get('expl_usd', 0) - max(c0.get('cap_usd', 0), c0.get('kept_usd') or 0), 1), lots=round(b.hv_btc() * mid), lot=A.lot())


def explained_cut():
    R = {(u, p, l): beside_ladder(u, p, l, cut=c) for u, p, l, c in ((1000., 80., .06, True), (1000., 80., .12, True), (10000., 50., .06, True), (10000., 95., .12, True), (1000., 50., 0., True))}; R[(1000., 80., .12, 'stage 1 sizing')] = beside_ladder(1000., 80., .12, cut=False)
    real = {k: r for k, r in R.items() if r['over'] > r['lot']}
    check('F1. an owner\'s cap, the ladder\'s lots, V7 at the cap: what the plan explains (the core\'s part, the lots and the resting buys together) is never above the cap in what the executor publishes, no finding before; an extra buy of 5% that nothing explains and that '
          'ends more than one minimum order above the cap is found by the guardian from its own reading (before: inside the ladder\'s share it was not)', len(real) >= 3 and all(r['found'] for r in real.values()) and not any(r['before'] for r in R.values()) and all(r['expl'] <= .02 for r in R.values()), R)
    # the guardian does not believe an executor that says more is explained than the cap
    pub = dict(t=1000., booted_t=0., caps=dict(acct=dict(cap_usd=800., mo_usd=10., exp_usd=800., expl_usd=950.)), lot_usd=10., manual_btc=0., ext_btc=0., mid=70000.); a = lambda **k: GD.audit_one({'BTC': {'balance': 860. / 70000.}}, [], dict(bestBid=70000., bestAsk=70000.), dict(pub, caps=dict(acct=dict(pub['caps']['acct'], **k))), {}, 1000.)['findings']
    check('F2. the guardian cuts the explained amount at the cap itself, whatever the executor wrote (860 held, 950 "explained", a cap of 800: found); only what the executor says was explained before and is still held (kept_usd) may stand above it', [f['kind'] for f in a()] == ['headroom'] and a(kept_usd=860.) == [], (a(), a(kept_usd=860.)))


def turnover_cut():
    out = {}
    for usd, pct, share, tgt in ((1000., 50., .45, 1.), (1000., 80., .18, 1.), (250., 50., .45, 1.), (1000., 100., .18, .5)):
        A = Acc(usd, pct, cfg=dict(chase_max_hours=1.)); b, E = A.b, A.E; A.go(3, dt=60.); A.target(tgt, '2027-01-02').go(10, dt=60., low=.002); quiet = []; day = lambda: E.T.__setitem__(0, float(int(E.T[0] // 86400 + 1) * 86400 + 60.))
        for _ in range(3): day(); A.go(12, dt=6000.); quiet.append(round(b._turnover(E.T[0], E.P[0])['expl'], 1))
        day(); A.go(3, dt=600.); n0 = codes(b)['turnover_would']; g0 = b._gate; b._gate = lambda o: None
        for z in range(3): b._place('core', 'buy', round(share * usd / 3 / E.P[0], 6), round(E.P[0] * 1.002, 1), tif='IOC')
        b._gate = g0; A.go(2, dt=60.); out[(usd, pct, tgt)] = (quiet, round(b._turnover(E.T[0], E.P[0])['cap']), codes(b)['turnover_would'] > n0)
    check('F3. V7 at 100% under an owner\'s cap of 50 or 80%: on a quiet day the turnover limit explains nothing (it explained the part of the target that the cap forbids, about half of the account, every day), and a second buy that nothing explains is found, as without a cap',
          all(q == [0., 0., 0.] and found for q, _, found in out.values()), out)


sect('F1_explained', explained_cut)
sect('F3_turnover', turnover_cut)


# ================================================================ G. the exit watchdog and the core's exits (issues 7, 8, 9, 11, 12, 13, 14)
class Dog:
    """an executor on real money with a moving clock (every read a little later than the one before), a complete plan, and the pages of the phone"""
    def __init__(self, **k):
        c = dict(poll_sec=10); c.update(k.pop('cfg', {}) or {}); self.E = Env(cfg=c, **k); self.pages = []; self.said = []; self.wire()

    def wire(self):
        b = self.b = self.E.bot; tick = itertools.count(); b.clock = lambda: self.E.T[0] + (next(tick) % 9000) * 1e-4; me = self; t = lambda: round(me.E.T[0] - 1.8e9)
        b.notify = type('N', (), {'__call__': lambda s_, x: me.said.append((t(), x)), 'critical': lambda s_, k, x: me.pages.append((t(), k, x)), 'digest': lambda s_, k, x: None})()

    def plan(self): p = self.E.plan; p['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=self.E.T[0]); p['risk'] = dict(v=1, block_entries=False, why=[], size_factor=1., max_buy_usd=None, cap_set=False, t=self.E.T[0])

    def go(self, n=1, dt=10., fill=False, plan=None):
        E = self.E
        for _ in range(n):
            self.plan(); E.LOW[0] = E.P[0] * .999 if fill else None; E.HIGH[0] = E.P[0] * 1.001 if fill else None
            if plan is None: E.step(1, dt=dt)
            else: E.T[0] += dt; self.plan(); p = plan(); (None if p is None else self.b.set_plan(p)); self.b.px_live = (E.P[0], E.T[0]); self.b._bal_t = 0; self.b.step()
        return self

    def dec(self, t, day, **k): self.E.plan['twin'].update(core_target=t, decision_day=day, **k); return self
    def exits(self): return [p for p in self.pages if 'לא יצאה בזמן' in p[2]]
    def sells(self, t=None): return [r for r in self.b.st['orders'].values() if r['sleeve'] == 'core' and r['side'] == 'sell' and (t is None or r['placed'] >= t)]
    def now(self): return self.E.T[0]
    def worth(self): return round(self.b.st['core']['btc'] * self.E.P[0], 1)


def same_day(late=None, first=.75, own=.5, twin=None):
    """the kept target of the on-chain hold in the morning, today's own value in the afternoon, both for the same decision day (the engine's own oc_hold makes the two plans)"""
    home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False))); EN = EG.import_engine(home); D = Dog(usd=1000., px=70000., core_target=first, cfg=dict(enforce=dict({'gate': 'shadow'}, **(dict(late_target=late) if late else {}))))
    F_, R_ = dict(on=True, mode='full', age_days=.5), dict(on=True, mode='reduced', age_days=3.5)
    def day(n, dt, oc, raw, d, **k):
        for _ in range(n): t, h = EN.oc_hold('main', oc, raw, d, now=D.now()); D.dec(t, d, v7_target=t, onchain_hold=h, **k); D.go(1, dt=dt, fill=True)
        return t, h
    day(8, 10., F_, first, '2027-01-01'); D.E.T[0] += 80000; m = day(70, 600., R_, 0., '2027-01-02'); D.pages.clear(); t2 = D.now()
    a = day(68, 60., F_, own, '2027-01-02', **(twin or {})); n2 = len(D.sells(t2)); w2 = D.worth(); pages = list(D.exits()); lt = [x for x in blocks(D.b) if x.get('code') == 'late_target_would']; moved = (D.b.st['mon'].get('plan_moved') or {}).get('plan')
    day(8, 10., F_, own, '2027-01-03', **(twin or {})); return dict(morning=(m[0], bool((m[1] or {}).get('held'))), after=(a[0], bool((a[1] or {}).get('held'))), sells2=n2, held2=w2, pages=len(pages), told=[(x['want_usd'], round(x['qty'], 6), x['ans'], x['day']) for x in lt], moved=moved, sells=len(D.sells(t2)), held3=D.worth())


def target_of_the_day():
    r = same_day()
    check('G1. the engine changes the target of the same decision day (stale on-chain data in the morning: the kept 75%; the data back at noon: today\'s own 50%): the core keeps the target it took, nobody is paged about an exit it does not owe (one page after 30 seconds '
          'before), the plan\'s change is written down, and the core sells on the next day', r['morning'] == (.75, True) and r['after'] == (.5, False) and r['pages'] == 0 and r['sells2'] == 0 and r['held2'] > 740 and r['moved'] == .5 and r['sells'] >= 1 and r['held3'] < 510, r)
    sh, on, off = r, same_day('on'), same_day('off'); up = same_day('on', first=.5, own=.9); ch = same_day('on', twin=dict(champion=dict(x=1)))
    check('G2. enforce.late_target: in shadow (as it ships) one record of what the core would have sold and when (about 250 of 1,000 USD) and no order; off: no record; on (the owner\'s click only): the lower target is taken the same day; a higher one never, and a target the '
          'champion changed waits for the next day as before', PL.ENFORCE['late_target'][:3] == (('off', 'shadow', 'on'), 'shadow', False) and len(sh['told']) == 1 and 245 < sh['told'][0][0] < 255 and sh['told'][0][2:] == ('sell', '2027-01-02') and off['told'] == [] and off['sells2'] == 0
          and on['sells2'] >= 1 and on['held2'] < 510 and on['pages'] == 0 and on['told'] == [] and up['sells2'] == 0 and up['held2'] < 510 and up['held3'] > 850 and ch['sells2'] == 0 and ch['told'] == [], dict(sh=sh, on=on, off=off, up=up, ch=ch))
    check('G3. an exit that is really stuck on such a day is still paged (the core\'s own exit of the day sends no order, and the plan changes its target meanwhile): one page (passes on both)', stuck_exit_same_day() == 1)


def stuck_exit_same_day():
    D = Dog(usd=1000., px=70000., core_target=1.); D.go(6, fill=True); D.b._chases = lambda q: None; D.dec(.7, '2027-02-01').go(1); D.dec(.4, '2027-02-01').go(8); return len(D.exits())


def no_plan(how, act, minutes=8., on=True, dead=None):
    """the owner lowers his capital cap (or his dial) while the plan has no target for the core: after a start before the first plan, a plan without the twin, a hold that cannot be read"""
    D = Dog(usd=1000., px=70000., core_target=1.); E = D.E; D.go(6, fill=True); b = D.b; b.save()
    b2 = LB.LiveBot(E.home, cfg=copy.deepcopy(b.cfg), notify=lambda *a: None, clock=E.clock, sim_quote=E.quote, log=lambda *a: None); b2.venue = b.venue; b2.curves = None; E.bot = b2; D.wire(); b = D.b; b.cfg['safety'] = dict(b.cfg.get('safety') or {}, cap_down_sells=on)
    P = {'none': lambda: None, 'notwin': lambda: {k: v for k, v in E.plan.items() if k != 'twin'}, 'hold_err': lambda: dict(E.plan, twin=dict(E.plan['twin'], core_target=None, decision_day='2027-01-02'))}[how]
    D.go(3, plan=P); t = D.now(); r = b.set_risk(max_equity_usd=500.) if act == 'cap' else b.set_risk(risk_dial=.4); assert r['ok'], r
    if dead: setattr(b, dead, (lambda q: None) if dead == '_chases' else (lambda q: 1 / 0))
    D.go(2, plan=P); two = len(D.sells(t)); D.go(int(minutes * 6), plan=P); D.go(3, fill=False, plan=P); E.HIGH[0] = None; buys = len([r_ for r_ in b.st['orders'].values() if r_['side'] == 'buy' and r_['placed'] > t])
    s = D.sells(t); return dict(two=two, usd=round(sum(x['qty'] for x in s[:1]) * E.P[0]), buys=buys, pages=len(D.exits()), codes=sorted(k for k in codes(b) if k.startswith('mon_exit')))


def owner_lowers():
    R = {(h, a): no_plan(h, a) for h in ('none', 'notwin', 'hold_err') for a in ('cap', 'dial')}; off = no_plan('none', 'cap', on=False); dead = no_plan('none', 'cap', dead='_chases'); stuck = no_plan('none', 'cap', dead='_core')
    D = Dog(usd=1000., px=70000., core_target=.3); D.go(6, fill=True); E = D.E; t = D.now(); D.b.venue.bal['USD'] += 500.; D.go(2, plan=lambda: {k: v for k, v in E.plan.items() if k != 'twin'}); D.b.set_risk(max_equity_usd=1400.); D.go(60, plan=lambda: {k: v for k, v in E.plan.items() if k != 'twin'}); up = len([r for r in D.b.st['orders'].values() if r['placed'] > t and r['side'] == 'buy'])
    check('G4. the owner lowers his cap to 500 USD, or his dial to 0.4, while the plan has no target for the core (three states of the engine): the core sells down to the target it keeps within 2 steps and buys nothing, also when that target is above what it holds (30% of 1,400 after a deposit); with live.safety.cap_down_sells off nothing is sent (stage 1: 997 USD '
          'stayed under a cap of 500 for hours)', all(r['two'] >= 1 and abs(r['usd'] - (497 if a == 'cap' else 598)) < 8 and r['buys'] == 0 and r['pages'] == 0 for (h, a), r in R.items()) and off['two'] == 0 and off['usd'] == 0 and up == 0, (R, off, up))
    check('G5. the same with a chase that never sends its order: the owner is paged about the exit he caused, and the same when the core cannot size itself at all (before: silence)', dead['two'] == 0 and dead['pages'] == 1 and dead['codes'] == ['mon_exit_blocked'] and stuck['two'] == 0 and stuck['pages'] == 1, (dead, stuck))


def in_pieces(usd=1000., piece=100., on=True, fills=True, split=False, buy=False, part=1., lower=None, dies=None, back=True):
    """an exit (or a buy) in pieces of the owner's largest order: the chase waits a quarter of an hour, then crosses. part: the share of every immediate sell that the
    exchange fills; lower: the owner's largest order once two of them were sent; dies: from this immediate sell on nothing is filled; back: live.safety.exit_backoff (the last
    checks' rule for an exit nothing fills, tests/test_v011_fina.py B)"""
    D = Dog(usd=usd, px=70000., core_target=0. if buy else 1., cfg=dict(chase_max_hours=.25, max_order_usd=0, exec_split=split), safety=dict(exit_pieces=on, exit_backoff=on and back)); E, b = D.E, D.b; D.go(6, fill=True)
    if split: b.depth_fn = lambda side: piece * 4. / E.P[0]                 # exec_split cuts an order to a quarter of the BTC within 0.1% of the price
    else: b.cfg['max_order_usd'] = piece
    v = b.venue; side_ = 'buy' if buy else 'sell'
    if not fills:
        f0 = v._fill; v._fill = lambda o, q, *a, **k: None if o['side'] == side_ else f0(o, q, *a, **k)
    n_ioc = lambda: sum(1 for r in b.st['orders'].values() if r['sleeve'] == 'core' and r['side'] == side_ and r.get('tif') == 'IOC')
    if part < 1. or dies is not None:
        p0 = v.place
        def partly(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
            if tif != 'IOC' or side != 'sell': return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
            f1 = v._fill; v._fill = lambda o, q, *a, **k: f1(o, round(q * part, 8), *a, **k) if dies is None or n_ioc() <= dies else None
            try: return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
            finally: v._fill = f1
        v.place = partly
    D.dec(1. if buy else 0., '2027-02-01'); t = D.now(); last = t; idle = 0.; w = lambda: b.st['core']['btc'] * E.P[0]
    for i in range(6 * 75):
        if lower and n_ioc() >= 2: b.cfg['max_order_usd'] = lower
        n = len(b.st['orders']); D.go(1); live = any(r.get('sleeve') == 'core' and r['side'] == side_ and not r.get('final') for r in b.st['orders'].values())
        if live or len(b.st['orders']) > n: last = E.T[0]
        idle = max(idle, E.T[0] - last)
        if (w() > usd * .97 if buy else w() < 10.): break
    ioc = [r for r in b.st['orders'].values() if r['sleeve'] == 'core' and r['side'] == side_ and r.get('tif') == 'IOC' and r['placed'] >= t]
    return dict(minutes=round((E.T[0] - t) / 60), left=round(w()), idle=round(idle), ioc=len(ioc), pages=len(D.exits()), ended=b._chase_of('core') is None, said=sum(1 for x in blocks(b) if x.get('code') == 'mon_exit_attempts'))


def pieces():
    r = {(u, p): in_pieces(u, p) for u, p in ((1000., 100.), (1000., 60.), (10000., 700.))}; r['exec_split'] = in_pieces(split=True); off = in_pieces(on=False); dead = in_pieces(fills=False, back=False); b1, b0 = in_pieces(buy=True), in_pieces(buy=True, on=False)
    check('G6. a full exit in pieces (10 to 17 of them: the owner\'s largest order, or the depth split, live.exec_split): once its waiting time is over the pieces follow each other to the end with no gap longer than two steps and no page; with live.safety.exit_pieces off the chase ended after five FILLED pieces and nothing '
          'was on the exchange for an hour', all(x['left'] < 10 and x['idle'] <= 20 and x['pages'] == 0 and x['minutes'] <= 22 for x in r.values()) and off['idle'] > 1800 and off['left'] > 300, (r, off))
    check('G7. with live.safety.exit_backoff off an exchange that fills nothing ends the chase after five immediate tries, and a buy in pieces counts its tries as before (both switch positions the same) (passes on both)', dead['ioc'] >= 5 and dead['left'] > 990 and dead['ioc'] <= 10 and b1 == b0, (dead, b1, b0))
    p = {(u, m, x): in_pieces(u, m, part=x) for u, m, x in ((1000., 100., .6), (5000., 100., .6), (5000., 100., .75), (5000., 250., .6))}; p['lower'] = in_pieces(5000., 1000., lower=200.); p['lower, partly'] = in_pieces(5000., 1000., lower=200., part=.6)
    check('G13. the pieces of an exit fill only in part (60 or 75% of each), or the owner lowers his largest order after two of them (from 1,000 to 200 USD): the exit runs to its end with no gap longer than two steps and no page. The bound on its immediate orders is counted from what is still unsold at every one of '
          'them; counted once, at the first, it ended the chase with 9 to 34% unsold and nothing on the exchange for an hour. The watchdog counts the same way: no "more attempts than the cadence explains"',
          all(x['left'] < 11 and x['idle'] <= 20 and x['pages'] == 0 and x['minutes'] <= 40 and x['said'] == 0 for x in p.values()), p)
    d3, d0, d4 = in_pieces(5000., 250., dies=3, back=False), in_pieces(5000., 250., part=.4, back=False), in_pieces(5000., 100., part=.6, dies=20, back=False)
    check('G14. (live.safety.exit_backoff off) what ends a chase is five immediate tries that fill less than half: an exchange that stops filling after 3 whole or 20 partial pieces, or fills 40% of every one, still ends it after five more (passes on both)', d3['ioc'] == 8 and d3['ended'] and d0['ioc'] == 5 and d0['ended'] and d4['ioc'] == 25 and d4['ended'], (d3, d0, d4))


def two_exits():
    """exit A's last piece is found filled by the same step in which the owner's lower cap is sized (exit B)"""
    D = Dog(usd=1000., px=70000., core_target=1., cfg=dict(chase_max_hours=.05)); b = D.b; D.go(6, fill=True); D.dec(.6, '2027-02-01').go(1); v = b.venue; p0 = v.place
    def late(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        r = p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
        if tif == 'IOC': raise CX.CexError('timeout (test)', retry=True)
        return r
    v.place = late
    for _ in range(60):
        D.go(1)
        if any(r.get('tif') == 'IOC' for r in b.st['orders'].values()): break
    v.place = p0; b.cfg['chase_max_hours'] = 4.; b.set_risk(max_equity_usd=400.); D.go(1); t = D.now(); W = dict(b.st['mon'].get('exit') or {}); D.go(65, dt=60.); early = len(D.exits()); b._chases = lambda q: None; ch = b._chase_of('core'); D.go(200, dt=60.)
    return dict(want=round((W.get('t_want') or 0) - t, 1), mkt=W.get('t_mkt'), early=early, late=len(D.exits()), b=ch is not None)


def next_exit_first_attempt(missed=False):
    """the last fill of exit A is seen in the step where a new decision starts, and the new exit never sends an order: how long until the page. missed: the watchdog did not see the
    first exit's orders before (a step it did not run in)"""
    D = Dog(usd=1000., px=70000., core_target=1.); b = D.b; D.go(6, fill=True); D.dec(.6, '2027-02-01').go(3); b._chases = lambda q: None; D.dec(.2, '2027-02-02'); b.st['mon'].update(exit_seen=[]) if missed else None; D.go(1, fill=True); t = D.now(); n = 0
    while not D.exits() and n < 60: D.go(1); n += 1
    return dict(sold=round(1000. - D.worth()), after=round(D.now() - t) if D.exits() else None)


def clocks():
    r = two_exits(); check('G8. two exits one after the other in the same step (the first one\'s immediate order was filled and its answer lost; the owner lowers his cap): the second starts its own clock, no page 65 minutes later while it waits as a limit (one before); when it is '
                           'really stuck past its own waiting time the page comes', abs(r['want']) < 1 and r['mkt'] is None and r['early'] == 0 and r['late'] >= 1 and r['b'], r)
    r, m = next_exit_first_attempt(), next_exit_first_attempt(missed=True); check('G9. an attempt of an exit is an order sent after the exit was sized: the last fill of the exit before it, seen in the step where the new decision starts (also when the watchdog had not seen that order before), is not its first attempt, so a new exit that sends nothing is paged after its 2 steps (30 '
                                         'seconds, not 5 minutes)', 380 < r['sold'] < 420 and r['after'] is not None and r['after'] <= 40 and m == r, (r, m))


def dead_core(usd, was, new, last='buy', short=0., steps=60):
    """the core cannot run (its sizing raises) when the new decision comes; short: dollars the harvest waits for"""
    D = Dog(usd=usd, px=70000., core_target=was); b = D.b; D.go(6, fill=True); b.st['core']['last_trade'] = dict(side=last, t=D.now() - 3600.); b.hv_reserve_short = lambda: short; D.dec(new, '2027-02-01'); b._core = lambda q: 1 / 0; t = D.now(); D.go(steps)
    st = [x for x in blocks(b) if x.get('code') == 'mon_core_stuck']; return dict(exits=[p[0] - round(t - 1.8e9) for p in D.exits()], stuck=len(st), told=[(p[0] - round(t - 1.8e9), p[1]) for p in D.pages if 'לא הצליחה לחשב' in p[2]], text=st[0]['text'][:90] if st else '')


def core_rules():
    a = dead_core(500., .5, .479); w = dead_core(1000., .8, .3); u = dead_core(1000., .3, .8); z = dead_core(500., .5, .484, last='sell', short=6.)
    check('G10. the core cannot size itself for 300 seconds: a gap of 10.50 USD that its no-flip rule leaves alone is no late exit: one message that the core has not computed itself, and no page about an exit; the same for a buy it owes; an exit it really owes is paged as an exit, and '
          'a gap under the minimum that it would round up to one sell (dollars set aside for the harvest) is an exit too (that one was never paged)', a['exits'] == [] and a['stuck'] == 1 and len(a['told']) == 1 and 300 < a['told'][0][0] <= 340 and u['exits'] == [] and u['stuck'] == 1
          and len(w['exits']) == 1 and w['exits'][0] <= 50 and w['stuck'] == 0 and len(z['exits']) == 1 and z['exits'][0] <= 50, dict(noflip=a, exit=w, buy=u, reserve=z))
    # the missed daily decision has the tolerance of one lot or the band: 30 USD that were never bought are a missed decision, 9.50 USD are not
    late = {}
    for new in (.56, .519):
        D = Dog(usd=500., px=70000., core_target=.5, cfg=dict(chase_max_hours=.05)); b = D.b; D.go(6, fill=True); D.dec(new, '2027-02-01'); b._core = lambda q: 1 / 0; D.go(200, dt=120.); late[new] = codes(b).get('mon_decision_late', 0)
    check('G13. a daily decision the core never carried out is recorded once after its window (6 hours and the waiting time) when it leaves more than one lot or the band (30 USD on an account of 500), and not when it leaves less (passes on both)', late == {.56: 1, .519: 0}, late)
    # the watchdog's copy of the core's rules against the core itself, on random states
    rng = random.Random(11); bad = []; seen = collections.Counter(); D = Dog(usd=1000., px=70000., core_target=.5); b = D.b; D.go(6, fill=True); lh = [0.]; sh = [0.]; b._lost_held = lambda s_: lh[0]; b.hv_reserve_short = lambda: sh[0]; b._cliff_check = lambda *a: None
    for i in range(900):
        eq = rng.choice([60., 130., 300., 500., 1000.]); mid = 70000.; b.last_quote = dict(bid=mid - 5, ask=mid + 5, mid=mid, t=D.now()); c = b.st['core']; have = rng.choice([0., .00005, .0002, rng.random() * eq / mid]); gap = rng.choice([0., .004, 4., 5.4, 7., 10.4, 10.5, 10.6, 10.7, 11.2, 14., 60.]) * rng.choice([-1, 1]) + rng.uniform(-.3, .3)
        b.eq_used = lambda q, eq=eq: eq; tgt = min(max((have * mid + gap) / eq, 0.), 1.); b.st['chases'].clear(); c.clear(); c.update(btc=have, target=None, day=None); lh[0] = rng.choice([0., 0., 0., .0004]); sh[0] = rng.choice([0., 0., 6.])
        if rng.random() < .6: c['last_trade'] = dict(side=rng.choice(['buy', 'sell']), t=D.now() - rng.choice([3600., 5 * 86400.]))
        for k_ in ('core_v006', 'no_min_flip', 'core_retry', 'hv_reserve_band'): b.cfg['safety'][k_] = rng.random() < .85
        b.plan = dict(b.plan, twin=dict(value=eq, capital=eq, core_target=tgt, decision_day=f'd{i}', bid=dict(state=0)), risk=dict(v=1, block_entries=False, size_factor=1., max_buy_usd=None, cap_set=False, t=D.now())); b.plan_at = D.now(); w_ = b._core_owes(b.last_quote, tgt); got = b._core_answer(b.last_quote, w_)
        b._core(b.last_quote); S = c.get('sized') or {}; d = None if S.get('to') is None else round(abs(S['to'] - have), 8); seen[S.get('ans')] += 1
        if S.get('ans') != got[0] or (d is not None and abs(d - got[1]) > 2e-8): bad.append((i, S.get('ans'), d, got, round(gap, 2), eq))
    check('G11. the answer the watchdog expects of the core (_core_answer) is the core\'s own, on 900 random states (the band, no-flip, minimum rounding, dollars set aside, a lost buy, the four switches of those rules): the same answer and the same amount',
          not bad and len(seen) >= 8 and all(n >= 10 for n in seen.values()), (len(bad), bad[:4], dict(seen)))


def ghost(gone=False):
    """the exit's order is at the exchange but nothing finds it: its answer was lost, no lookup and no list shows it, the BTC stays on hold in it. gone: the BTC is not there at all"""
    D = Dog(usd=1000., px=70000., core_target=1.); E, b = D.E, D.b; D.go(6, fill=True); v = b.venue; p0, o0, l0, c0, b0 = v.place, v.order, v.open_orders, v.cancel, v.balances; G = {}
    def definite(t): e = CX.CexError(t); e.definite = lambda: True; return e
    def place(cid, side, otype, qty, *a, **k):
        if side == 'sell':
            if not G: G[cid] = 1; p0(cid, side, otype, qty, *a, **k); raise CX.CexError('timeout (test)', retry=True)
            if gone or qty * (1 - 1e-9) > v.bal['BTC'] - sum(v.ords[c]['qty'] - v.ords[c]['filled'] for c in G): raise definite('Insufficient funds')
        return p0(cid, side, otype, qty, *a, **k)
    def cancel(cid):
        if cid in G: raise definite('Order not found')
        return c0(cid)
    v.place, v.cancel = place, cancel; v.order = lambda cid, **k: None if cid in G else o0(cid, **k); v.open_orders = lambda *a, **k: [o for o in l0(*a, **k) if (o.get('cid') or o.get('clientOrderId')) not in G]
    if gone: v.balances = lambda: (lambda x: dict(x, BTC=dict(x['BTC'], total=0., hold=0.)))(b0())
    D.dec(0., '2027-02-01').go(1); t = D.now(); D.go(130, dt=30.); return [(p[0] - round(t - 1.8e9), p[2]) for p in D.exits()]


def ghost_order():
    a, g = ghost(), ghost(gone=True)
    check('G12. an exit whose own order the exchange holds and never shows: the BTC on hold in a sell declared lost is no "no free BTC", so the critical page goes out after the normal time and says to look at the exchange\'s site (before: six hours of silence); when the BTC is '
          'really gone there is no such page', len(a) >= 1 and a[0][0] <= 900 and 'בדוק באתר של CEX.IO' in a[0][1] and g == [], (a, g))


sect('G1_same_day', target_of_the_day)
sect('G4_owner_lowers', owner_lowers)
sect('G6_pieces', pieces)
sect('G8_clocks', clocks)
sect('G10_core_rules', core_rules)
sect('G12_ghost', ghost_order)


# ================================================================ H. the chat of the alerts (issue 15)
def alerts_chat():
    """every case of 'save and test' with the chat left blank: whose message waits or was read, against the state of the settings; a Telegram on 127.0.0.1"""
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False))); E = EG.import_engine(home); log0 = E.log; E.log = lambda *a: None; Q = {}; sent = []

    class Hd(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): self._a()
        def do_POST(self): self._a(self.rfile.read(int(self.headers.get('Content-Length') or 0)))

        def _a(self, body=b''):
            tk = re.search(r'/bot([^/]+)/', self.path)[1]
            if '/getUpdates' in self.path:
                m = re.search(r'offset=(\d+)', self.path); off = int(m[1]) if m else 0
                if off: Q[tk] = [u for u in Q.get(tk, []) if u['update_id'] >= off]
                o = dict(ok=True, result=list(Q.get(tk, [])))
            else: sent.append(json.loads(body or b'{}').get('chat_id')); o = dict(ok=True, result=dict(chat=dict(id=1)))
            x = json.dumps(o).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(x)
    srv = ThreadingHTTPServer(('127.0.0.1', 0), Hd); threading.Thread(target=srv.serve_forever, daemon=True).start(); E.TGB = f'http://127.0.0.1:{srv.server_address[1]}'
    T1, T2 = '123456789:' + 'A' * 35, '987654321:' + 'B' * 35; uid = itertools.count(10); en0 = E.EN; en = {}; E.EN = lambda k: en.get(k, en0(k)); msg = lambda c, **k: dict(update_id=next(uid), message=dict(chat=dict(dict(id=c), **k), text='hi')); own = lambda: msg(111, username='theowner'); st_ = lambda: msg(666, username='stranger')
    SET = ('same token', 'a list of two', '@name on the list', 'enforce.phone on', 'new token', 'enforce.phone off', 'empty list'); EV = ('stranger waits', 'owner, then stranger wait', 'stranger, then owner wait', 'stranger read', 'owner read, stranger read', 'owner read, stranger waits', 'stored stranger', 'nothing'); R = {}
    for se in SET:
        for ev in EV:
            E.conf['telegram_token'] = T1; E.conf['telegram_chat_id'] = '' if se == 'empty list' else '111'; E.conf.pop('telegram_allow_chats', None); en.clear(); Q.clear(); sent.clear(); E.PHONE.st.update(offset=0, ignored=0); E.PHONE.st.pop('seen', None); E.PHONE.hold_until = 0; tok = T2 if se == 'new token' else T1
            if se == 'a list of two': E.conf['telegram_allow_chats'] = ['111', '222']
            if se == '@name on the list': E.conf['telegram_allow_chats'] = ['@theowner']
            if se.startswith('enforce.phone'): en['phone'] = se.split()[-1]
            json.dump(dict(json.load(open(home + '/config.json')), telegram_token=T1, telegram_chat_id=E.conf['telegram_chat_id']), open(home + '/config.json', 'w')); q = Q.setdefault(tok, [])
            if ev == 'stranger waits': q += [st_()]
            elif ev == 'owner, then stranger wait': q += [own(), st_()]
            elif ev == 'stranger, then owner wait': q += [st_(), own()]
            elif ev == 'stranger read': q += [st_()]; E.phone_tick()
            elif ev == 'owner read, stranger read': q += [own()]; E.phone_tick(); q += [st_()]; E.phone_tick()
            elif ev == 'owner read, stranger waits': q += [own()]; E.phone_tick(); q += [st_()]
            elif ev == 'stored stranger': E.PHONE.st['seen'] = dict(chat='666', t=time.time() - 100)
            r = E.tg_setup(tok, '') or {}; R[(se, ev)] = (str(E.conf.get('telegram_chat_id') or ''), sorted(set(map(str, sent))), bool(r.get('ok')), str(r.get('error') or ''))
    srv.shutdown(); E.log = log0; E.EN = en0
    bad = {k: v for k, v in R.items() if k[0] != 'empty list' and ('666' in v[0] or '666' in v[1] or v[0] != '111')}; none_ = [v for k, v in R.items() if k[0] != 'empty list' and not v[2]]
    check(f'H1. the chat of the alerts, {len(R)} cases of "save and test" with the chat left blank: whenever the list of chats is not empty (the same token, a new one, enforce.phone off or on) only a chat of the list is taken, the chat that was set stays and no message goes to a '
          'stranger (a new token and enforce.phone off took whoever wrote last); when only strangers wrote, it says so and how to go on; with an empty list, a first setup, whoever wrote last is taken, as before (KNOWN_LIMITS)', not bad and len(none_) >= 10 and all('מצ׳אט שברשימה' in v[3] or 'לא נמצאה' in v[3] for v in none_)
          and sum(v[2] for k, v in R.items() if k[1] in ('owner, then stranger wait', 'stranger, then owner wait') and k[0] != 'empty list') == 12 and R[('empty list', 'stranger waits')][0] == '666', (bad, none_[:3], {k: v[:3] for k, v in R.items() if k[0] in ('new token', 'enforce.phone off')}))


sect('H1_alerts_chat', alerts_chat)


# ================================================================ I. legal documents that look the same (issue 21)
def legal_documents():
    page = lambda D: '\n'.join(f'{t}\nLast update: {d}\n{i}\nMore words about lamps and kites follow here.' for t, d, i in D); P_ = 'Privacy Policy'; S = lambda k: f'The keeper number {k} of the village tells you here how the lamp is lit and put out.'
    def step(a, b_): W = {}; assert VW.l2c_step(W, 'privacy', page(a), 1.8e9) is None; return VW.l2c_step(W, 'privacy', page(b_), 1.8e9 + 86400)
    D = [(P_, '2026-01-01', S(1)), (P_, '2026-02-02', S(2)), ('Card Rules', '2026-03-03', S(3))]; f = lambda c: None if c is None else ([(x['title'], x['old'], x['new']) for x in c['changed']], [x['new'] for x in c['added']], [x['old'] for x in c['removed']], [(x['title'], x['was'], x['now']) for x in c['unclear']])
    words = step(D, D[:2] + [('Card Rules', '2026-03-03', S(8))])
    r = dict(swap=step(D, [D[0], (P_, '2026-12-01', S(9)), D[2]]), alone=step(D, D[:2] + [('Card Rules', '2026-12-02', S(8))]), date=step(D, [(P_, '2026-12-03', S(1))] + D[1:]), same=step([(P_, '2026-01-01', S(1)), (P_, '2026-02-02', S(1))], [(P_, '2026-01-01', S(1)), (P_, '2026-12-04', S(1))]))
    check('I1. one document of a title removed and another added at once are never told as an update of one document (its date "updated" from the old one\'s): the owner is told that a document of that title changed, without a date, also when it is the only document of its title and its first sentence and its date '
          'both changed; a new date is claimed only of a document whose title and first sentence are the same in both readings and its alone; two that share both are "documents of this title changed"; a new first sentence under the same date says nothing', f(r['swap']) == ([], [], [], [(P_, 2, 2)]) and f(r['alone']) == ([], [], [], [('Card Rules', 1, 1)]) and f(r['date']) == ([(P_, '2026-01-01', '2026-12-03')], [], [], [])
          and f(r['same']) == ([], [], [], [(P_, 2, 2)]) and '2026-12' not in VW.l2c_text(r['swap']) and 'מסמכים בכותרת הזו השתנו' in VW.l2c_text(r['swap']) and 'אי אפשר לדעת אילו מהם' in VW.l2c_text(r['swap'])
          and '2026-' not in VW.l2c_text(r['alone']) and 'המסמך בכותרת הזו השתנה' in VW.l2c_text(r['alone']) and 'הוחלף במסמך אחר' in VW.l2c_text(r['alone']) and '2026-01-01 ← 2026-12-03' in VW.l2c_text(r['date']) and words is None, ({k: f(v) for k, v in r.items()}, VW.l2c_text(r['alone'])[:200], f(words)))
    T = ['General Terms Of The Blue Lamp', 'Privacy Note Of The Red Kite', 'Card Rules Of The Tin Drum']; bad = []; n = c_ = quiet = 0
    for seed in range(1500):
        g = random.Random(seed); day = lambda: f'20{g.randint(20, 26)}-{g.randint(1, 12):02d}-{g.randint(1, 28):02d}'; doc = lambda: (g.choice(T), day(), S(1) if g.random() < .4 else S(g.randint(2, 10 ** 6))); A = [doc() for _ in range(g.randint(2, 8))]; B = list(A)
        for k in g.choice((['remove', 'add'], ['date'], ['intro'], ['remove', 'add', 'date'], ['add', 'add'], ['move', 'date'])):
            i = g.randrange(len(B))
            if k == 'add': B.insert(g.randint(0, len(B)), doc())
            elif k == 'remove': B.pop(i)
            elif k == 'date': B[i] = (B[i][0], day(), B[i][2])
            elif k == 'intro': B[i] = (B[i][0], B[i][1], S(g.randint(2, 10 ** 6)))
            elif k == 'move': B.insert(g.randint(0, len(B) - 1), B.pop(i))
        if not B: continue
        ch = step(A, B); n += 1; one = lambda D_, f_: collections.Counter(f_(x) for x in D_)
        if ch is None: quiet += sorted(x[:2] for x in A) != sorted(x[:2] for x in B); continue
        for x in ch['changed']:
            c_ += 1; t = x['title']; o = [d for d in A if d[0] == t and d[1] == x['old']]; w = [d for d in B if d[0] == t and d[1] == x['new']]; sa, sb = one(A, lambda d: (d[0], d[2])), one(B, lambda d: (d[0], d[2]))
            if not any(a[2] == b_[2] and sa[(t, a[2])] == 1 and sb[(t, b_[2])] == 1 for a in o for b_ in w): bad.append((seed, x))
    check(f'I2. on {n} random pages (three titles, a first sentence shared by many; documents removed, added, moved, dated anew, rewritten) every one of the {c_} "updated from ... to ..." names a document whose title and first sentence are the same in both readings and its alone there, and no change of a document or a date passes in '
          'silence', not bad and c_ > 200 and quiet == 0, (len(bad), bad[:3], c_, quiet))


sect('I1_legal', legal_documents)


# ================================================================ J. the switches and their documents
def documents():
    C = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); D = C.get('_doc_V0.11') or {}; sf = (C.get('live') or {}).get('safety') or {}; reg = {r['key']: r for r in PL.view(C.get('live') or {})['rows']}; out = {}
    for k in NEW:
        r = reg.get('live.safety.' + k) or {}; out[k] = (LB.V006_SAFE.get(k, (None,))[0] is True, sf.get(k) is True, len(str(D.get('live.safety.' + k) or '')) > 120, r.get('default') is True and r.get('now') is True, bool(r.get('he')), bool(r.get('deny')) == (k in ('cap_all_sleeves', 'cap_core_first', 'cap_unknown_waits')))
    e = reg.get('enforce.late_target') or {}; K = open(os.path.join(here, '..', 'KNOWN_LIMITS.txt'), encoding='utf-8').read(); G_ = open(os.path.join(APP, 'gapaudit.py'), encoding='utf-8').read()
    check('J1. the round\'s five switches of live.safety are declared (default on, on the management page with their text, those that can hold a buy counted so), in the example config and documented; enforce.late_target ships in shadow and is no denial; the ledger knows the five new codes; the accepted '
          'limits are written', all(all(v) for v in out.values()) and e.get('default') == 'shadow' and not e.get('deny') and e.get('he') and (C.get('enforce') or {}).get('late_target') == 'shadow' and len(str(D.get('enforce.late_target') or '')) > 120 and all(f"'{c}'" in G_ or f'{c}=' in G_ for c in ('cap_unknown', 'cap_room', 'gate_ctx', 'mon_core_stuck', 'late_target_would'))
          and all(x in K for x in ('שומר היציאות: מכירה שהתשובה עליה אבדה', 'תקלה קיצונית של הבורסה', 'הגדרת טלגרם ראשונה', 'עמודים משפטיים של הזירה', 'תקרת חשיפה: היא נמדדת')), (out, {k: e.get(k) for k in ('default', 'deny')}))


sect('J1_documents', documents)


# ================================================================ K. the owner's own amounts are in no text of the package (the last fix round)
def supervisor_size():
    """the static prompt of the AI supervisor says no size; the file of facts sent with each question carries the account's value of now"""
    import aisuper as AS
    D = Acc(1000., 100., core=.5); D.go(4); b = D.b; D.fill() if not float(b.last_bal['BTC']['total']) else None; D.go(2); btc = float(b.last_bal['BTC']['total']); E = EG.import_engine(EG.make_home()); keep = dict(E.ACCTS); out = {}          # (with bitcoin in the account: its value is not the dollars alone)
    try:
        for usd in (0., 777.):
            b.last_bal = dict(b.last_bal, USD=dict((b.last_bal or {}).get('USD') or {}, total=float(b.last_bal['USD']['total']) + usd)); E.ACCTS.clear(); E.ACCTS['main'] = b
            d = E.aisuper_dossier(); out[usd] = (round(float(b.equity(b.last_quote, b.last_bal)), 2), (d.get('capital') or {}).get('equity') if isinstance(d.get('capital'), dict) else str(d.get('capital'))[:80])
        # batch FINB (THIRD-T6): what is not known is None with its reason, never 0 and never the dollars alone; whose value it is stands beside it
        cap = lambda: E.aisuper_dossier()['capital']; bal, q, md = b.last_bal, b.last_quote, b.st['mode']; W = dict(live=cap())
        b.last_bal = None; W['no_bal'] = cap(); b.last_bal = {}; W['empty'] = cap(); b.last_bal = dict(USD=bal['USD']); W['half'] = cap(); b.last_bal, b.last_quote = bal, None; W['no_px'] = cap(); b.last_quote = q
        b.st['mode'] = 'shadow'; W['paper'] = cap(); txt = E.capital_view()['text']; b.st['mode'] = md; E.ACCTS.clear(); lv, E.LVB = E.LVB, None
        try: W['none'] = cap()
        finally: E.LVB = lv
    finally: E.ACCTS.clear(); E.ACCTS.update(keep)
    h_ = tempfile.mkdtemp(prefix='third_k_'); os.makedirs(h_ + '/state', exist_ok=True); S = AS.Supervisor(h_); shutil.rmtree(h_, ignore_errors=True); body = json.dumps(S._params(d, AS.ASK_SCHEMA, 'medium', 1000, question='x'), ensure_ascii=False, default=str)
    check('K1. the AI supervisor\'s prompt says "a small account" and no amount of one, and names where its value is; the file of facts sent with each question holds the account\'s value of that moment (capital.equity)',
          'a small account: its value now is capital.equity in the dossier,' in AS.SYSTEM and 'when capital.equity is missing' in AS.SYSTEM and not re.search(r'account of (?:about |around )?\$?\d', AS.SYSTEM) and all(v == w for v, w in out.values()) and out[777.][1] == round(out[0.][1] + 777., 2) and str(out[777.][1]) in body and btc * b.last_quote['mid'] > 100., (out, btc))
    N_ = ('no_bal', 'empty', 'half', 'no_px', 'none')
    check('K1b. with the balance not read yet, half read or empty, with no price, and with no account the value is None with its reason (it was 0.0, or the dollars alone, or no key); the mode beside it says live or paper, the page\'s line says "on paper", and the prompt says that a missing value is not known',
          all(W[k].get('equity', 0) is None and W[k].get('ok') is False and len(str(W[k].get('why') or '')) > 10 for k in N_) and W['live']['equity'] == out[777.][1] and (W['live']['mode'], W['paper']['mode'], W['no_px']['mode'], W['none']['mode']) == ('live', 'paper', 'live', None)
          and W['paper']['equity'] == W['live']['equity'] and 'על הנייר' in txt and 'capital.mode' in AS.SYSTEM and 'the value is not known' in AS.SYSTEM, W)


OWN = re.compile(r"אצלך|בחשבון שלך|בחשבון האמיתי|מהגיבוי|בגיבוי|בייצוא|מהייצוא|(?:the|your|user's|owner's) (?:own )?(?:export|backup)|(?:the|your) user's own|owner's own account|real account", re.I)
AMOUNT = re.compile(r'(?<![\d.,])\d[\d,]*(?:\.\d+)?\$|\$\d|(?<!\d)0?\.000\d{3,}')
GENERAL = ('פקודה אחת בגודל המינימום', 'צריך שווי של 10$ לפחות', 'V7 ספוט כמו בחשבון האמיתי', "real account's value against the cliff", 'expected range of the real account from $100')          # the exchange's minimum, a floor of the code, a model account
# batch FINB (THIRD-T1): an amount that is not written can still be worked out: a budget, a minimum and a count of lots beside words about the real account, or two counts of
# lots alone (the price of that day is public). Read per paragraph: up to three lines before the words and four after, and never past an empty line
LOTS = re.compile(r"(?<![\d.])\d{1,2} ?(?:<->|/|-| to | or | and | ל-| או )\d{0,2} ?-?(?:lots?\b|מנות)|(?<![\d.])\d{1,2}[ -]lots?\b|(?<![\d.])\d{1,2} מנות|(?<![\d.])\d{1,2} ל-\d{1,2}\b")
LOTS2 = re.compile(r"(?<![\d.])\d{1,2} ?(?:<->|/|-| to | or | and | ל-| או )\d{1,2}[ -]?(?:lots?\b|מנות)")
BUDGET = re.compile(r'budget|תקציב', re.I); MINIMUM = re.compile(r'minimum|מינימום|(?<!\d)0?\.000\d+', re.I)


def worked_out(L):
    """the lines (1..) of L whose paragraph gives away an amount of the owner's own account by its parts"""
    out = []
    for i, l in enumerate(L):
        for m in OWN.finditer(l):
            a = b = i
            while a > 0 and i - a < 3 and L[a - 1].strip(): a -= 1
            while b + 1 < len(L) and b - i < 4 and L[b + 1].strip(): b += 1
            t = '\n'.join([x[-500:] for x in L[a:i]] + [l[max(0, m.start() - 500):m.end() + 500]] + [x[:500] for x in L[i + 1:b + 1]])
            if LOTS2.search(t) or (LOTS.search(t) and BUDGET.search(t) and MINIMUM.search(t)): out.append(i + 1); break
    return out


# batch FINB, second fix round: a share of the owner's account is a detail of it too, also with no amount: a half, a third or a percent of the account in a paragraph that tells what was kept for
# a harvest that could not buy (the story of V0.09)
SHARE = re.compile(r"מחצית|חצי (?:מה|ישב|היה|מכל)|שליש|רבע מה|(?:about |only )?half (?:of|the)|other half|third of the|quarter of the|\d+(?:\.\d+)?% (?:of the|מה)(?:account|money|חשבון|כסף)", re.I)
STORY = re.compile(r"קציר שלא יכול|שמור(?:ה|ים)? לקציר|harvest that could not buy|(?:held|kept) (?:by|for) (?:a|the) harvest|paused harvest still held|מצב האמיתי של החשבון", re.I)


def shares(L):
    """the lines (1..) of L that name such a share within two lines of the story (never past an empty line)"""
    out = []
    for i, l in enumerate(L):
        for m in STORY.finditer(l):
            a = b = i
            while a > 0 and i - a < 2 and L[a - 1].strip(): a -= 1
            while b + 1 < len(L) and b - i < 2 and L[b + 1].strip(): b += 1
            if SHARE.search('\n'.join([x[-300:] for x in L[a:i]] + [l[max(0, m.start() - 300):m.end() + 300]] + [x[:300] for x in L[i + 1:b + 1]])): out.append(i + 1); break
    return out


def own_amounts():
    root = os.path.join(here, '..'); bad = []; n = 0; parts = []; share = []
    F = [f for f in ('README.txt', 'CHANGELOG.txt', 'CHECKLIST.txt', 'KNOWN_LIMITS.txt', 'INSTALL.txt', 'DISCLAIMER.txt', 'config.example.json') if os.path.exists(os.path.join(root, f))]
    for d, ext in (('app', ('.py', '.html', '.json')), ('tests', ('.py', '.json')), ('tools', ('.py',))):
        for p, dd, ff in os.walk(os.path.join(root, d)): dd[:] = [x for x in dd if x not in ('__pycache__', 'fixtures')]; F += [os.path.relpath(os.path.join(p, x), root) for x in ff if x.endswith(ext)]
    for f in F:
        L = open(os.path.join(root, f), encoding='utf-8', errors='replace').read().split('\n'); n += len(L); parts += [f'{f}:{i}' for i in worked_out(L)]; share += [f'{f}:{i}' for i in shares(L) if os.path.basename(f) != 'mutation_report.json' and not any(x.startswith('def shares(') for x in L)]
        for i, l in enumerate(L):
            for m in OWN.finditer(l):
                x = l[max(0, m.start() - 90):m.end() + 90]
                if AMOUNT.search(x) and not any(g in l for g in GENERAL): bad.append(f'{f}:{i + 1}')
    check('K2. no line of the package names an amount beside words that say it is the owner\'s own account ("yours", "in the backup", "in the export", "the real account"): a text says what was learned, not how much was there (a general amount: the exchange\'s minimum, a model account)', not bad and n > 30000, (sorted(set(bad))[:20], n))

    me = 'the real ' + 'account'; o_ = 'בחשבון ' + 'האמיתי'                      # texts of the kind that was in the package, with numbers of their own
    S = ([f'{o_}: the reason is int(budget / (0.0009 x price x 1.02))', 'which goes from 5 ל-4 at the price of those days'], [f'{me}: its budget and the minimum put', 'the 5/4-lot border at the price of two days'], [f'{o_} המחיר נע על הגבול בין 5 ל-4 מנות'],
         [f'({me}, two days) the number of lots', 'flipped 5<->4 lots'])
    ok_ = ([f'{me}: the price stood on the border between two numbers of lots'], [f'{me} is read', '', 'budget, minimum and 5 lots of a made-up ladder'])
    check('K2b. ...nor the parts it can be worked out from: a budget, a minimum and a count of lots in one paragraph beside such words, or two counts of lots alone (four made-up texts of that kind are all reported; the plain words "between two numbers of lots" and a paragraph of its own are not)',
          not parts and all(worked_out(x) for x in S) and not any(worked_out(x) for x in ok_), (parts[:20], [worked_out(x) for x in S], [worked_out(x) for x in ok_]))
    H = (['הליבה ראתה רק ' + 'שליש מהחשבון,', 'כי השאר היה שמור לקציר'], ['about a ' + 'quarter of the account was held', 'by a harvest that could not buy'], ['70% ' + 'מהחשבון ישב בקציר שלא יכול לקנות']); G = (['הליבה ראתה רק חלק מהחשבון,', 'כי השאר היה שמור לקציר'], ['half of the account in a short', '', 'a harvest that could not buy'])
    check('K2c. ...nor a share of it: no half, third or percent of the account beside the story of the harvest that could not buy (three made-up texts of that kind are reported; "a part of the account" is not). app/mutation_report.json keeps the names of the checks of its last run and is written again by the next one',
          not share and all(shares(x) for x in H) and not any(shares(x) for x in G), (share[:20], [shares(x) for x in H], [shares(x) for x in G]))


sect('K1_supervisor', supervisor_size)
sect('K2_own_amounts', own_amounts)

if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
