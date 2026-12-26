"""9.9.3 tests: a shared harness (not a test itself). LiveBot in 'live' mode against an in-process paper venue that counts as a RealVenue
(so the live-only paths run: flows, holds, the harvest's real ladder), with optional partial fills and cancels that land one poll late.
Taken from the audit's reproduction harness (audit_v991/evidence/deep/A2-harvest-accounting/hx.py), unchanged in what it simulates."""
import os, sys, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import livebot as LB, cexapi as CX, harvest as HV

FAILS = []; HOMES = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600]); (None if cond else FAILS.append(name))


def done():
    for h in HOMES: shutil.rmtree(h, ignore_errors=True)
    print(f'FAILED {len(FAILS)}: {FAILS}' if FAILS else 'FAILED: 0')
    sys.exit(1 if FAILS else 0)


class Env:
    def __init__(self, usd=1000., btc=0., px=70000., part=1.0, delay_cancel=False, curves=False, cfg=None, core_target=None, safety=None):
        self.T = [1_800_000_000.]; self.P = [px]; self.LOW = [None]; self.HIGH = [None]; self.part = part; self.delay_cancel = delay_cancel
        home = tempfile.mkdtemp(prefix='t993_'); HOMES.append(home); os.makedirs(f'{home}/state', exist_ok=True); self.home = home; self.msgs = []
        c = dict(poll_sec=1, sleeves=dict(core=core_target is not None, bid=False, swing=False, lab=False)); c.update(cfg or {})
        if safety: c['safety'] = dict(safety)
        self.bot = LB.LiveBot(home, cfg=c, notify=self.msgs.append, clock=self.clock, sim_quote=self.quote, log=lambda *a: None)
        if not curves: self.bot.curves = None
        env = self

        class PV(LB.SimVenue, LB.RealVenue):
            kind = 'live'

            class _Api:
                expire_mode = None
                def orders(self, *a, **k): return []
            api = _Api(); gtd = None; account = 'spot'          # (account: _scan_external asks for the finished orders of an account; without it the list was never read here)

            def __init__(s, *a, **k):
                LB.SimVenue.__init__(s, *a, **k); s.pend_cancel = []; s.cancel_fail = 0; s.cancels = []

            def all_open_orders(s): return [dict(o, pair='BTC-USD') for o in s.ords.values() if o['status'] == 'open']

            def _match(s, q):
                if env.delay_cancel:
                    for cid in list(s.pend_cancel):
                        o = s.ords.get(cid)
                        if o and o['status'] == 'open': o['status'] = 'cancelled'
                    s.pend_cancel.clear()
                for o in s.ords.values():
                    if o['status'] != 'open': continue
                    left = o['qty'] - o['filled']
                    if o['side'] == 'buy' and s.lo is not None and s.lo <= o['price'] * (1 - .0002): s._fill(o, left if env.part >= 1 else round(left * env.part, 8), o['price'], s.fm)
                    elif o['side'] == 'sell' and s.hi is not None and s.hi >= o['price'] * (1 + .0002): s._fill(o, left if env.part >= 1 else round(left * env.part, 8), o['price'], s.fm)
                s.lo = q['bid']; s.hi = q['ask']

            def cancel(s, cid):
                s._call(); s.cancels.append((env.T[0], cid))
                if s.cancel_fail > 0: s.cancel_fail -= 1; raise CX.CexError('cancel: timeout', retry=True)
                o = s.ords.get(cid)
                if o and o['status'] == 'open':
                    if env.delay_cancel: s.pend_cancel.append(cid)
                    else: o['status'] = 'cancelled'

        self.PV = PV
        b = self.bot
        b.venue = PV(self.quote, LB.Limits(None), .0025, .0025, state=dict(bal={'USD': usd, 'BTC': btc}, ords={}), clock=self.clock)
        q = b.venue.quote()
        b.st.update(mode='live', started_at=self.T[0], start_equity=usd + btc * q['mid'], start_price=q['mid'], flows_v80=True)
        b.st['core']['btc'] = btc
        self.plan = dict(t='x', px=px, harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.), short=dict(window=False))
        if core_target is not None:
            self.plan['twin'] = dict(value=usd + btc * px, capital=usd + btc * px, core_target=core_target, decision_day='2027-01-01', bid=dict(state=0))
        b.set_plan(self.plan); b.px_live = (px, self.T[0]); self.step(1)

    def clock(self): return self.T[0]

    def quote(self):
        p = self.P[0]; q = dict(bid=p - 5, ask=p + 5, last=p, t=self.T[0])
        if self.LOW[0] is not None: q['low'] = self.LOW[0]
        if self.HIGH[0] is not None: q['high'] = self.HIGH[0]
        self.LOW[0] = self.HIGH[0] = None; return q

    def step(self, n=1, dt=10., fresh_bal=True):
        for _ in range(n):
            self.T[0] += dt; self.plan['px'] = self.P[0]; self.bot.set_plan(self.plan); self.bot.px_live = (self.P[0], self.T[0])
            if fresh_bal: self.bot._bal_t = 0
            self.bot.step()

    def harvest_on(self, budget=100.):
        b = self.bot; r = b.set_harvest(budget=budget); r = b.set_harvest(mode='real', confirm=LB.HV_CONFIRM); assert r['ok'], r; return r

    def R(self): return self.bot.st['harvest'].get('real') or {}
    def lots(self): return self.R().get('lots') or []
    def halts(self): return [h['kind'] for h in self.bot.st['halts']]
    def hv_orders(self): return [(c, o['side'], round(o['qty'], 8), o['price'], round(o['filled'], 8), o['status']) for c, o in self.bot.venue.ords.items() if c.startswith('blha')]
    def texts(self, n=12): return [e['text'] for e in self.bot.st['events'][-n:]]


# ---- the shadow-mode harness of tests/test_v992_safety.py (scripted quote, simulated clock, SimVenue)
T = [1_850_000_000.]; P = [60000.]


def sclock(): return T[0]
def squote(): return dict(bid=P[0] - 1, ask=P[0] + 1, last=P[0])
def iso(t): return __import__('pandas').Timestamp(t, unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M:%S+00:00')


def mk(usd=1000., **cfg):
    h = tempfile.mkdtemp(prefix='t993s_'); HOMES.append(h); os.makedirs(h + '/state', exist_ok=True)
    b = LB.LiveBot(h, cfg=dict(dict(poll_sec=1), **cfg), clock=sclock, sim_quote=squote, log=lambda *a: None); b.set_mode('shadow', usd=usd); return b


def plan(target=.5, day='2027-01-15', **x):
    p_ = dict(t=iso(T[0]), px=P[0], twin=dict(value=1000., capital=1000., core_target=target, decision_day=day, bid=dict(state=0)), short=dict(window=False)); p_.update(x); return p_


def run(bot, pl=None, sec=60, n=1):
    for _ in range(n):
        T[0] += sec
        if pl is not None: pl['px'] = P[0]; bot.set_plan(pl)
        bot.px_live = (P[0], T[0]); bot.step()


def open_on_venue(bot): return [c for c, o in bot.venue.ords.items() if o['status'] == 'open']
def texts(bot, n=10): return [e['text'] for e in bot.st['events'][-n:]]
