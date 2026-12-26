"""V0.11 stage 2, batch S2E (the owner's request, task 60; PREREG-2, P0-C1 and P0-C2): the paper twins of the real-money modules.

A twin is the executor itself (TwinBot is livebot.LiveBot: the same code, the live configuration, the same plan) on the same prices, on a paper venue
with the measured fill model (hvgate.fills). It has no keys, no exchange client, no messages, no audit journal and no block ledger, and it writes only in
state/twins/<account>. Nothing the real executor does depends on it: the real step hands over what it saw (Feed: memory only, no disk and no network)
and the engine's own thread steps the twin afterwards.

  mirror    one per account in real money, with every module as it is there (a module in shadow is off in it too). Its daily difference from the real account, in
            basis points of equity, is P0-C1: does the paper engine reproduce the real account?
  counter   only while the owner has a module in shadow: the same account as if that module were still in real money. That is where a module in shadow
            goes on trading; its result is a paper result and is shown as such.

The result of both sides is metered in the same way, per module and per step: (BTC held at the last step) x (price move) + each fill against the price now - its
fee. So a transfer (a deposit, bitcoin the owner adds, an anchor) is no result.

Anchors. The twin starts as a copy of the real books, and is copied again where the difference would not be the paper engine's: after a gap in the prices, and,
for the one module concerned, when something outside the rules changed its books (a button, an approved change, a hand-made order). The books are compared at
the end of each step and the start of the next, so every such change is seen; each is counted by its reason and shown with the result. An anchor moves no
result: positions move at the price now, and the day's result stays. Once a day the twin's dollars are set so that its equity equals the real one (its orders are sized on
it); that moves no result either.

What is published (export): pass or fail, days, shares, the spread: unitless numbers, with no account, amount, id or folder (O15)."""
import os, json, time, copy, math, random, threading, traceback, collections
import livebot as LB
import hvgate as HG
import policy as PL

MODS = LB.MODULES
SECT = dict(core=('core', 'core_idx', 'experiment'), bid=('bid',), harvest=('harvest', 'hv_day', '_hvcash', '_hvfix'), swing=('swing',), lab=('lab',))
# the settings and stops that hold for the whole account: the twin has them as the real account does, on every step
GLOB = ('halts', 'pauses', 'guard_state', 'halt_mode', 'limit_only', 'exec_auto', 'core_mode', 'overrides', 'swing_ok', 'order_types', 'post_only', 'limits', 'fees', 'fees_known')
ACTS_HE = dict(start='התחלה', gap='הפסקה במחירים', restart='הפעלה מחדש', mode='החשבון עבר לכסף אמיתי', lost='צעדים שלא נקלטו', core='פעולה בליבה', bid='פעולה בקניית הטווח', harvest='פעולה בקציר',
               swing='פעולה בתנודה הקצרה', lab='פעולה במסלול המעבדה')
P0C1 = 'P0-C1'
THROUGH = (0., .0002, .0005, .001, .0015)       # how far the other side of the book must pass a resting order for the paper venue to fill it: the table measured on the module's own orders
SLV = {m[:2]: m for m in MODS}                  # an order id is 'bl' + the first two letters of its sleeve
QMAX = 5000


CONF = None          # the engine's config (its 'params' section may set twin.*)


def param(k): return PL.param('twin.' + k, CONF)


def _f(x, d=0.):
    try:
        v = float(x); return v if v == v else d
    except Exception: return d


def _iso_day(t): return time.strftime('%Y-%m-%d', time.gmtime(float(t)))


# ---------------------------------------------------------------- the real side: what a step saw
def digest(b):
    """{module: text}: the parts of the books a rule's step or the owner's act changes. Two that differ between the end of a step and the start of the next = an act from outside"""
    st = b.st; C = (st.get('ctl') or {}).get('sl') or {}; M = st.get('modules') or {}; sl = b.cfg.get('sleeves') or {}; out = {}
    for m in MODS:
        c = C.get(m) or {}; x = [st.get(k) for k in SECT[m][:1]] + [(M.get(m) or {}).get('state'), bool(c.get('stopped') or c.get('stopping')), sl.get(m, True), c.get('state')]
        out[m] = json.dumps(x, sort_keys=True, default=str)
    out['core'] += json.dumps([st.get('core_mode'), st.get('manual')], sort_keys=True, default=str)
    return out


def settings(b):
    """what the owner may set while the engine is down or between two saves of the twins: the harvest's budget, depth and loss limit, the core's mode"""
    h = b.st.get('harvest') or {}; return [round(_f((h.get('real') or {}).get('budget_in')), 4), h.get('depth'), h.get('max_loss_pct'), b.st.get('core_mode', 'v7')]


class Feed:
    """the real executor's side (LiveBot.twin_feed): called inside its step, with its lock held. Memory only; everything here is a copy"""

    def __init__(self, b, qmax=QMAX):
        self.q = collections.deque(maxlen=qmax); self.n = 0; self.fills = []; self.acts = set(); self.dig = None; self.want = 'start'; self.F_t = 0.; self.F = None; self.b = b; self.rest = {}

    def begin(self, b):
        if self.dig is None: return
        d = digest(b); self.acts |= {m for m in MODS if d[m] != self.dig[m]}

    def note(self, s, dq, px, fee):
        if s in MODS: self.fills.append((s, float(dq), float(px), float(fee)))
        else: self.acts.add('core')                                 # a hand-made order, an emergency sale, a test order: the core's books take what is left of it

    def __call__(self, b, q):
        st = b.st
        if st.get('mode') != 'live' or not q or not b.last_bal: self.dig = None; self.fills = []; self.want = self.want or 'mode'; return
        t = float(b.clock()); bal = b.last_bal
        if self.F is None or t - self.F_t >= 3600.:
            try: au = b.fill_audit_fn() if getattr(b, 'fill_audit_fn', None) else None
            except Exception: au = None
            self.F = fill_model(b.fee_model(), au); self.F_t = t
        ext = [0., 0.]
        own = self._own(st['orders'], q)
        for r in st['orders'].values():
            if r.get('final') or r.get('sleeve') in MODS: continue
            left = max(_f(r.get('qty')) - _f(r.get('filled')), 0.); ext[0 if r.get('side') == 'buy' else 1] += left * (_f(r.get('price')) if r.get('side') == 'buy' else 1.)
        acts = sorted(self.acts); full = self.want; self.n += 1
        s = dict(n=self.n, t=t, q=dict(q), plan=b.plan, plan_at=b.plan_at, px=getattr(b, 'px_live', None), ref=getattr(b, 'ref_live', None), gov=getattr(b, 'gov_hint', None), usd=_f(bal['USD']['total']), btc=_f(bal['BTC']['total']), ext=ext,
                 held={m: b._held(m) for m in MODS}, man=_f((st.get('manual') or {}).get('lot')), fills=self.fills, acts=acts, started=st.get('started_at'), flows=round(sum(_f(f.get('usd')) for f in st.get('flows') or []), 6),
                 mod={m: b.module_state(m) for m in MODS}, glob={k: copy.deepcopy(st[k]) for k in GLOB if k in st}, F=self.F, lim=b.venue.limits(), own=own, set=settings(b))
        if full or acts: s['st'] = json.dumps(st, default=str); s['full'] = full
        self.fills = []; self.acts = set(); self.want = None; self.dig = digest(b); self.q.append(s)


    def _own(self, orders, q):
        """the module's own resting orders that ended in this step: (sleeve, how far the other side of the book passed the order while it rested, was it filled).
        The quotes are the ones the steps read, as the twin sees them; the step that sent the order is not counted (its quote came before the order)"""
        out = []
        for c, r in orders.items():
            w = self.rest.get(c)
            if w is None:
                if not r.get('final') and r.get('rest') and r.get('price') and not r.get('stop') and r.get('sleeve') in MODS: self.rest[c] = [None]
                continue
            x = float(q['ask'] if r.get('side') == 'buy' else q['bid']); w[0] = x if w[0] is None else min(w[0], x) if r.get('side') == 'buy' else max(w[0], x)
            if r.get('final'):
                self.rest.pop(c); d = w[0] / float(r['price']) - 1.; out.append((r['sleeve'], -d if r.get('side') == 'buy' else d, _f(r.get('filled')) >= .5 * _f(r.get('qty'), 1.)))
        for c in [c for c in self.rest if c not in orders]: self.rest.pop(c)
        return out


def own_add(T, rows):
    """the table of a module's own orders: for each trade-through of THROUGH, how many orders the paper rule would have judged as the exchange did"""
    for s, d, filled in rows:
        x = T.setdefault(s, dict(n=0, fills=0, ok=[0] * len(THROUGH))); x['n'] += 1; x['fills'] += int(bool(filled))
        for i, th in enumerate(THROUGH): x['ok'][i] += int((d >= th - 1e-12) == bool(filled))


def own_through(T):
    """{module: trade-through} where the module's own fills are dense (twin.dense_fills): the row of the table that agreed most often, the stricter one of two equal rows"""
    return {s: max(zip(x['ok'], THROUGH))[1] for s, x in (T or {}).items() if x.get('fills', 0) >= param('dense_fills')}


def fill_model(fee_model, audit):
    """the measured fill model (hvgate.fills): the account's own measured maker and taker fee; the trade-through a resting order needs comes from the audit of
    the harvest's fills on the tape only where they are dense (twin.dense_fills), else the rule's 0.05%; a module whose own orders are dense uses their own table
    (own_through). No state of the market changes it (PREREG-2, section 10)"""
    a = audit if isinstance(audit, dict) and _f(audit.get('filled')) >= param('dense_fills') else None
    return dict(HG.fills(fee_model, a), dense=a is not None)


# ---------------------------------------------------------------- the paper side
class TwinVenue(LB.SimVenue):
    """the paper venue of a twin: the quote of the real step, the measured fees, and a resting limit that fills once the other side of the book passed it by
    the measured trade-through (the lowest ask for a buy, the highest bid for a sell; livebot's paper venue compares the last price with 0.02%)"""
    kind = 'twin'

    def __init__(self, limits, F, state=None, clock=time.time):
        super().__init__(lambda: self.cur, limits, F['maker'], F['taker'], state=state, clock=clock); self.cur = None; self.th = float(F['through']); self.own = {}; self.ext = (0., 0.)

    def model(self, F, limits, own=None): self.own = own or {}; self.fm = float(F['maker']); self.ft = float(F['taker']); self.th = float(F['through']); self.lim = limits

    def balances(self):
        b = super().balances(); b['USD']['hold'] += self.ext[0]; b['BTC']['hold'] += self.ext[1]; return b

    def quote(self):
        self._call(); q = dict(self.cur); q.setdefault('mid', (q['bid'] + q['ask']) / 2); q.setdefault('last', q['mid']); q.setdefault('t', self.clock())
        self.lo = q['ask'] if self.lo is None else min(self.lo, q['ask']); self.hi = q['bid'] if self.hi is None else max(self.hi, q['bid']); self._match(q); return q

    def _match(self, q):
        now = self.clock()
        for o in self.ords.values():
            if o['status'] != 'open': continue
            if o.get('expire') and now * 1000 >= o['expire']: o['status'] = 'expired'; continue
            if o.get('stop') and not o.get('armed'):
                if (o['side'] == 'sell' and q['bid'] <= o['stop']) or (o['side'] == 'buy' and q['ask'] >= o['stop']): o['armed'] = True
                else: continue
            left = o['qty'] - o['filled']; th = self.own.get(SLV.get(str(o.get('cid'))[2:4]), self.th)
            if not o.get('price'): continue
            if o['side'] == 'buy' and q['ask'] <= o['price'] and o.get('armed'): self._fill(o, left, q['ask'], self.ft)
            elif o['side'] == 'sell' and q['bid'] >= o['price'] and o.get('armed'): self._fill(o, left, q['bid'], self.ft)
            elif o['side'] == 'buy' and self.lo <= o['price'] * (1 - th): self._fill(o, left, o['price'], self.fm)
            elif o['side'] == 'sell' and self.hi >= o['price'] * (1 + th): self._fill(o, left, o['price'], self.fm)
        self.lo = q['ask']; self.hi = q['bid']


class _Pad:
    """the twin's own fills of a step"""
    def __init__(self): self.fills = []
    def begin(self, b): self.fills = []
    def note(self, s, dq, px, fee): self.fills.append((s, dq, px, fee))
    def __call__(self, b, q): pass


class TwinBot(LB.LiveBot):
    """the executor on paper. Everything it could reach outside itself is cut: the keys, the exchange client, the messages, the audit journal, the approvals, the block
    ledger, the records on disk. Its clock is the time of the real step it follows"""
    dir = property(lambda s: s.__dict__['_twd'], lambda s, v: None)

    def __init__(self, folder, real):
        self.__dict__['_twd'] = folder; self._t = float(real.clock()); self._F = dict(maker=.0025, taker=.0025, through=HG.THROUGH[0]); self._lim = real.venue.limits(); self.errs = 0; self.err = None; self._rng = random.Random(1)
        self._saved = None
        super().__init__(folder, cfg=copy.deepcopy(real.cfg), notify=None, log=self._note_log, clock=lambda: self._t, api_factory=self._no_api)
        try: os.rmdir(f'{folder}/secrets')
        except OSError: pass
        self.home = real.home; self.name = real.name; self.cfg = real.cfg; self.twin_feed = _Pad(); self.depth_fn = getattr(real, 'depth_fn', None); self.alive_fn = real._alive; self.cap_cfg = getattr(real, 'cap_cfg', None); self._booted = True

    @staticmethod
    def _no_api(*a, **k): raise RuntimeError('a paper twin has no exchange client')

    def _note_log(self, *a):
        x = ' '.join(str(v) for v in a)
        if 'Traceback' in x or 'Error' in x: self.errs += 1; self.err = x[-240:]

    # what a twin never does
    def keys(self): return {}
    def save_keys(self, *a, **k): return dict(ok=False, error='לתאום אין מפתחות')
    def set_mode(self, *a, **k): return dict(ok=False, error='לתאום אין מצב משלו')
    def _audit(self, kind, data, fsync=False): return None
    def _approve_page(self, kind, limits): return None
    def _block(self, *a, **k): return None
    def _journal(self, **r): return None
    def _life(self, rec, ev, **kw): return None
    def _mm_rec(self, *a, **k): return False
    def _cancel_note(self, rec, why): return None
    def _equity_log(self, q): return None
    def exchange_history(self, force=False): return None

    def _archive_orders(self, keep=300, age_days=3.):
        o = self.st.get('orders') or {}; now = self.clock()
        for c in [c for c, r in o.items() if r.get('final') and now - float(r.get('placed') or now) > age_days * 86400. and not self._referenced(c)]: o.pop(c, None)

    def _new_id(self, pre, held):
        ms = int(self.clock() * 1000); cid = f'{pre}{ms}{self._rng.randint(10, 99)}'
        while cid in held: cid = f'{pre}{ms}{self._rng.randint(100, 99999)}'
        self._my_cids.add(cid); return cid

    def _build_venue(self): self.venue = TwinVenue(self._lim, self._F, state=self.st.get('sim'), clock=self.clock)

    def _publish(self, q): self.status = {}

    def _persist(self):
        """nothing on every step; Account.save writes both sides together"""

    def write(self):
        with self.lock:
            self.st['sim'] = self.venue.dump(); self.st['events'] = self.st['events'][-40:]; self.st['costs'] = (self.st.get('costs') or [])[-300:]; p = f'{self.dir}/state.json'
            with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False, default=str)
            os.replace(p + '.tmp', p)

    # -- copies of the real books
    def _eq(self, mid): return self.venue.bal['USD'] + self.venue.bal['BTC'] * mid

    def _orders_in(self, R, mods):
        """the real orders of these modules, in place of the twin's own: open ones rest on the paper venue at their level, with what they had already filled"""
        for c in [c for c, r in self.st['orders'].items() if r.get('sleeve') in mods]: self.st['orders'].pop(c); self.venue.ords.pop(c, None)
        for c in [c for c, x in (self.st.get('chases') or {}).items() if x.get('sleeve') in mods]: self.st['chases'].pop(c)
        for c, x in (R.get('chases') or {}).items():
            if x.get('sleeve') in mods: self.st['chases'][c] = x
        for c, r in (R.get('orders') or {}).items():
            if r.get('sleeve') not in mods or r.get('external'): continue
            f = _f(r.get('filled')); px = _f(r.get('avg'), _f(r.get('price'))); fee = _f(r.get('fee')); st_ = r.get('status') if r.get('final') else 'open'; self.st['orders'][c] = r
            self.venue.ords[c] = dict(cid=c, side=r.get('side'), type=r.get('type'), qty=_f(r.get('qty')), price=r.get('price'), tif=r.get('tif'), expire=_f(r.get('expire_at')) * 1000. or None, status=st_ or 'cancelled', filled=f, quote=f * px, avg=r.get('avg'), fee=fee,
                                      quote_spent=f * px + fee if r.get('side') == 'buy' else 0., t=_f(r.get('placed')), reject=None, stop=r.get('stop'), armed=False)

    def anchor(self, s, mods=None, own=()):
        """the real books of the snapshot s: every module (mods None) or these. own: modules whose books here stay the twin's (in shadow there, counter twin). Moves no result:
        the bitcoin moves at the price now"""
        R = json.loads(s['st']); mid = float(s['q']['mid']); mods = [m for m in (MODS if mods is None else mods) if m not in own]
        with self.lock:
            if mods is None or not self.st.get('started_at') or len(mods) + len(own) == len(MODS):
                keep = {k: self.st.get(k) for m in own for k in SECT[m]}; ko = {c: r for c, r in self.st['orders'].items() if r.get('sleeve') in own}; kc = {c: x for c, x in (self.st.get('chases') or {}).items() if x.get('sleeve') in own}
                vo = {c: self.venue.ords[c] for c in ko if c in self.venue.ords}; h = {m: self._held(m) for m in own}; n = {k: v for k, v in R.items() if k not in ('orders', 'chases', 'sim', 'journal_q', 'liq_pending', 'pending_mode')}
                self.st.clear(); self.st.update(n); self.st.update({k: v for k, v in keep.items() if v is not None}); self.st.update(orders=ko, chases=kc, mode='live', flows_v80=True); self.venue.ords = vo
                self.venue.bal = {'USD': 0., 'BTC': sum(h.values())}; self.venue.lo = self.venue.hi = None
            else:
                self.venue.bal['BTC'] -= sum(self._held(m) for m in mods)
                for m in mods:
                    for k in SECT[m]:
                        if k in R: self.st[k] = R[k]
                        else: self.st.pop(k, None)
                    for a, b in ((self.st.setdefault('modules', {}), R.get('modules') or {}), (self.st.setdefault('ctl', {}).setdefault('sl', {}), (R.get('ctl') or {}).get('sl') or {})):
                        if m in b: a[m] = b[m]
                        else: a.pop(m, None)
            self._orders_in(R, mods); mine = sum(self._held(m) for m in own) if len(mods) + len(own) == len(MODS) else 0.
            if len(mods) + len(own) == len(MODS): self.venue.bal['BTC'] = mine + sum(self._held(m) for m in mods) + s['man']; self.st.setdefault('manual', {})['lot'] = s['man']
            else: self.venue.bal['BTC'] += sum(self._held(m) for m in mods)
            self.trueup(s)

    def trueup(self, s):
        """the twin's dollars so that its equity is the real one (no result: the meter reads positions and fills)"""
        mid = float(s['q']['mid']); self.venue.bal['USD'] = s['usd'] + (s['btc'] - self.venue.bal['BTC']) * mid; self._need_bal = True

    def follow(self, s, own=None):
        """one step on what the real step saw"""
        with self.lock:
            self._t = float(s['t']); v = self.venue; v.cur = s['q']; v.ext = tuple(s['ext']); v.model(s['F'], s['lim'], own)
            for k in GLOB:
                if k in s['glob']: self.st[k] = copy.deepcopy(s['glob'][k])
                else: self.st.pop(k, None)
            self.st['limits_learned'] = {}
            if s['plan'] is not self.__dict__.get('_pref'): self._pref = s['plan']; self.plan = copy.deepcopy(s['plan'])
            self.plan_at = s['plan_at']; self.px_live = s['px']; self.ref_live = s['ref']; self.gov_hint = s['gov']
            d = s['man'] - _f((self.st.get('manual') or {}).get('lot'))
            if abs(d) > 1e-12: self.st.setdefault('manual', {})['lot'] = s['man']; v.bal['BTC'] += d; v.bal['USD'] -= d * float(s['q']['mid']); self._need_bal = True
            self.twin_feed.fills = []; self._halt_now = None; self.step(); return list(self.twin_feed.fills)


# ---------------------------------------------------------------- one account: both sides, metered
def moved(prev, mid0, mid, fills):
    """{module: dollars} of one step: what was held x the price move, and every fill against the price now, less its fee"""
    out = {m: _f(prev.get(m)) * (mid - mid0) for m in MODS}
    for s, dq, px, fee in fills:
        if s in out: out[s] += (dq * (mid - px) if dq else 0.) - fee
    return out


class Account:
    """the twins of one real-money account and their record (state/twins/<account>/record.json: basis points of the day's opening equity, no dollars)"""

    def __init__(self, root, b, log=None):
        self.b = b; self.dir = os.path.join(root, 'main' if b.name == 'main' else str(b.name)); os.makedirs(self.dir, exist_ok=True); self.log = log or (lambda *a: None); self.m = None; self.c = None; self.t = None; self.n = None; self.fresh = True; self.saved = 0.
        try:
            with open(f'{self.dir}/record.json', encoding='utf-8') as f: self.rec = json.load(f)
        except Exception: self.rec = {}
        self.rec.setdefault('days', {}); self.rec.setdefault('v', 1)

    # -- the bots
    def _bot(self, kind):
        d = f'{self.dir}/{kind}'; os.makedirs(d, exist_ok=True); return TwinBot(d, self.b)

    def _count(self, why):
        D = self.rec.get('day')
        for w in ([why] if isinstance(why, str) else why):
            if D is not None: D.setdefault('anchors', {})[w] = int((D.get('anchors') or {}).get(w) or 0) + 1

    def _full(self, s, why):
        """every module of the mirror from the real books; the counter twin keeps its own books of the modules in shadow"""
        sh = [m for m in MODS if s['mod'].get(m) == 'shadow']
        if self.m is None: self.m = self._bot('mirror')
        self.m._t = float(s['t']); self.m.venue.model(s['F'], s['lim']); self.m.anchor(s)
        if sh:
            old = self.c is not None or os.path.exists(f'{self.dir}/counter/state.json')
            if self.c is None: self.c = self._bot('counter')
            self.c._t = float(s['t']); self.c.venue.model(s['F'], s['lim'])
            if old and self.c.st.get('started_at'): self.c.anchor(s, own=sh)
            else: self.c.anchor(s); self._unshadow(self.c)
            self.c.st['modules'] = {}
        else: self.c = None
        self.prev = dict(mid=float(s['q']['mid']), real=dict(s['held']), mirror={m: self.m._held(m) for m in MODS}, counter={m: self.c._held(m) for m in MODS} if self.c else None); self._count(why)

    @staticmethod
    def _unshadow(c):
        """a counter twin with no earlier books of its own: the harvest that was moved to shadow trades again with the money it had"""
        h = c.st.get('harvest') or {}
        if h.get('real') and h.get('mode') == 'paused' and ((c.st.get('modules') or {}).get('harvest') or {}).get('state') == 'shadow': h['mode'] = 'real'
        h.pop('rel', None); c.st['modules'] = {}
        if c.st.get('core'): c.st['core'].pop('owner_down', None); c.st['core']['pending'] = True

    def _acts(self, s):
        """a change from outside the rules: that module's books are copied again (the mirror always; the counter twin only for a module that is not in shadow)"""
        A = [m for m in s['acts'] if m in MODS]; sh = [m for m in MODS if s['mod'].get(m) == 'shadow']
        if sh and self.c is None:
            self.m.write(); d = f'{self.dir}/counter'; os.makedirs(d, exist_ok=True)              # the mirror as it was before the move goes on as the counter twin
            with open(f'{self.dir}/mirror/state.json', encoding='utf-8') as f: x = f.read()
            with open(f'{d}/state.json', 'w', encoding='utf-8') as f: f.write(x)
            self.c = self._bot('counter'); self._unshadow(self.c)
        if A: self.m.anchor(s, mods=A)
        if self.c is not None:
            if not sh:
                self.c = None
                try: os.replace(f'{self.dir}/counter/state.json', f'{self.dir}/counter/last.json')
                except OSError: pass
            else:
                back = [m for m in A if m not in sh]
                if back: self.c.anchor(s, mods=back)
                self.c.st['modules'] = {}
        self._count(A)

    # -- one step of the real account
    def take(self, s):
        t = float(s['t']); mid = float(s['q']['mid']); lim = param('gap_min') * 60.; full = s.get('full'); self._day(s); own_add(self.rec.setdefault('own', {}), s['own'])
        D = self.rec['day']; dt = None if self.t is None else t - self.t
        if self.fresh and full:
            # the first step of this process: what was between is in neither side; the twins go on from their files when nothing happened meanwhile
            self.fresh = False; P = self.rec.get('at') or {}
            if P.get('started') == s['started'] and t - _f(P.get('t')) <= lim and P.get('mod') == s['mod'] and P.get('budget') == s['set'] and len(P.get('held') or []) == len(MODS) and all(abs(_f(v) - s['held'][m]) < 1e-9 for v, m in zip(P['held'], MODS)) and os.path.exists(f'{self.dir}/mirror/state.json') and not s['acts']:
                self.m = self._bot('mirror'); self.c = self._bot('counter') if any(v == 'shadow' for v in s['mod'].values()) and os.path.exists(f'{self.dir}/counter/state.json') else None
                self.prev = dict(mid=mid, real=dict(s['held']), mirror={m: self.m._held(m) for m in MODS}, counter={m: self.c._held(m) for m in MODS} if self.c else None); self._step(s, mid, D, None)
            else: self._full(s, 'start' if not P else 'mode' if P.get('started') != s['started'] else 'gap' if t - _f(P.get('t')) > lim else 'restart')
        elif self.ask or self.m is None or (dt is not None and dt > lim) or (self.n is not None and s['n'] != self.n + 1) or (full and s['started'] != (self.rec.get('at') or {}).get('started')):
            if not s.get('st'): self.ask = self.ask or ('gap' if dt is not None and dt > lim else 'lost'); return False          # the feed sends the books with its next step; what is queued until then is left out
            self._full(s, full if full in ACTS_HE else 'mode'); self.fresh = False
        else: self._step(s, mid, D, dt)
        self.ask = None; self.t = t; self.n = s['n']; self.rec['at'] = dict(t=round(t, 1), started=s['started'], held=[s['held'][m] for m in MODS], mod=dict(s['mod']), budget=s['set'])          # (lists under the names of amounts: privacy.py masks them in an export)
        return True

    ask = None

    def _step(self, s, mid, D, dt):
        P = self.prev; e0 = self.m.errs + (self.c.errs if self.c else 0); real = moved(P['real'], P['mid'], mid, s['fills']); own = own_through(self.rec.get('own')); fm = self.m.follow(s, own); mir = moved(P['mirror'], P['mid'], mid, fm); cnt = None
        if self.c is not None: fc = self.c.follow(s, own); cnt = moved(P['counter'], P['mid'], mid, fc)
        A = [m for m in s['acts'] if m in MODS]
        if A or (self.c is None and any(v == 'shadow' for v in s['mod'].values())) or (self.c is not None and not any(v == 'shadow' for v in s['mod'].values())):
            if s.get('st'): self._acts(s)
            for m in A: mir[m] = real[m]                           # the step of the act itself: the same on both sides
        elif abs(s['flows'] - _f(D.get('flows'), s['flows'])) > 1e-6:
            self.m.trueup(s); (self.c.trueup(s) if self.c else None)
        D['flows'] = s['flows']; k = 1e4 / D['eq'] if D.get('eq') else 0.
        for m in MODS:
            D['real'][m] = D['real'].get(m, 0.) + real[m] * k; D['twin'][m] = D['twin'].get(m, 0.) + mir[m] * k
            if cnt is not None and s['mod'].get(m) == 'shadow': D.setdefault('paper', {})[m] = _f((D.get('paper') or {}).get(m)) + cnt[m] * k
        if dt is not None: D['secs'] += dt
        D['steps'] += 1; D['errs'] = int(D.get('errs') or 0) + (self.m.errs + (self.c.errs if self.c else 0) - e0)
        for m in MODS:
            if s['mod'].get(m) == 'real': D.setdefault('on', {})[m] = 1
        self.prev = dict(mid=mid, real=dict(s['held']), mirror={m: self.m._held(m) for m in MODS}, counter={m: self.c._held(m) for m in MODS} if self.c else None)

    # -- the day (UTC)
    def _day(self, s):
        d = _iso_day(s['t']); D = self.rec.get('day')
        if D is not None and D.get('d') == d: return
        if D is not None: self._close(D)
        self.rec['day'] = dict(d=d, eq=round(s['usd'] + s['btc'] * float(s['q']['mid']), 6), real={}, twin={}, secs=0., steps=0, errs=0, flows=s['flows'], through=s['F'].get('through'), dense=s['F'].get('dense'))
        for x in (self.m, self.c):
            if x is not None: x.trueup(s)

    def _close(self, D):
        ok = D['secs'] >= 86400. - param('gap_min') * 60.; r = {m: round(_f(D['real'].get(m)), 4) for m in MODS}; w = {m: round(_f(D['twin'].get(m)), 4) for m in MODS}
        self.rec['days'][D['d']] = dict(ok=bool(ok), diff=round(sum(r.values()) - sum(w.values()), 4), mods={m: round(r[m] - w[m], 4) for m in MODS}, real=r, twin=w, paper={m: round(v, 4) for m, v in (D.get('paper') or {}).items()} or None, on=sorted(D.get('on') or {}),
                                        hours=round(D['secs'] / 3600., 2), steps=D['steps'], errs=int(D.get('errs') or 0), anchors=D.get('anchors') or None, through=D.get('through'), dense=D.get('dense'))
        for k in sorted(self.rec['days'])[:-1500]: self.rec['days'].pop(k)

    def save(self):
        """both sides of one moment: the twins' books, then the record"""
        for x in (self.m, self.c):
            if x is not None: x.write()
        p = f'{self.dir}/record.json'
        with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(self.rec, f, ensure_ascii=False)
        os.replace(p + '.tmp', p)


# ---------------------------------------------------------------- P0-C1: the verdict of a record (pure)
def _numbers(rows, lim_bp):
    """rows: [(difference in bp)] of counted days -> n, the share within lim_bp, the standard deviation, the cumulative difference in points and per 30 days"""
    n = len(rows)
    if not n: return dict(n=0, share=None, sd_bp=None, cum_pts=None, te_pts=None)
    mu = sum(rows) / n; sd = math.sqrt(sum((x - mu) ** 2 for x in rows) / (n - 1)) if n > 1 else None; cum = sum(rows) / 100.
    return dict(n=n, share=round(sum(1 for x in rows if abs(x) <= lim_bp + 1e-9) / n, 4), sd_bp=None if sd is None else round(sd, 3), cum_pts=round(cum, 4), te_pts=round(abs(cum) / (n / 30.), 4))


def verdict(days, module=None):
    """P0-C1 of PREREG-2 on one record: pass = on the first twin.days counted days, and on the last ones, the daily difference is within twin.daily_bp on at least twin.day_share of them
    and the cumulative difference is at most twin.te_pts points a month. Fewer days: inconclusive; none: not_run. module: the same numbers for one module (days it was in real money)"""
    N = param('days'); bp = param('daily_bp'); K = [d for d in sorted(days) if days[d].get('ok') and (module is None or module in (days[d].get('on') or []))]
    x = [_f(days[d]['diff'] if module is None else (days[d].get('mods') or {}).get(module)) for d in K]; allv = _numbers(x, bp); first = _numbers(x[:N], bp); last = _numbers(x[-N:], bp)
    ok = lambda r: r['n'] >= N and r['share'] >= param('day_share') and r['te_pts'] <= param('te_pts')
    v = 'not_run' if not K else 'inconclusive' if len(K) < N else 'pass' if ok(first) and ok(last) else 'fail'
    return dict(verdict=v, need=N, **allv, first=first, last=last, uncounted=sum(1 for d in days if not days[d].get('ok')), days_anchored=sum(1 for d in K if days[d].get('anchors')), errs=sum(int(days[d].get('errs') or 0) for d in K), since=K[0] if K else None)


VERDICT_HE = dict(**{'pass': 'עבר: התאום משחזר את החשבון האמיתי', 'fail': 'נכשל: התאום לא נאמן, והוא לא תומך באף הצעה'}, inconclusive='עוד לא הוכרע: חסרים ימים של שתי הסדרות', not_run='לא נמדד עדיין')


def p0c2(sd=None):
    """the operating-characteristics card of the promotion and demotion rules (PREREG-2, P0-C2). A place holder: it states what the calculation will use and that it was not made; the
    planning value holds until P0-C1 has measured the spread of the daily difference"""
    v = param('plan_sd_bp')
    return dict(id='P0-C2', state='planned', computed=False, sd_bp=v if sd is None else sd, sd_src='planning' if sd is None else 'measured', plan_sd_bp=v, kill_e=20, null_days=730, false_demotion_max=.05, delay_ir=-2, false_demotion=None, delay_days=None,
                he=f'עוד לא חושב. ערך התכנון: פיזור של {v:g} נקודות בסיס מהחשבון ביום בהפרש בין האמיתי לתאום' + ('' if sd is None else f'; נמדד עד עכשיו: {sd:g}') + '. כשיחושב, הכרטיס יראה באיזה חלק מהמקרים כלל ההורדה (e של 20) מציע להוריד מסלול תקין במשך 730 ימים '
                   '(עד 5% מותר), ותוך כמה ימים הוא תופס מסלול שמפסיד באמת.')


# ---------------------------------------------------------------- all the accounts (the engine's thread)
class Layer:
    """accts: name -> executor (the engine's live dict); mode(): enforce.twins now"""

    def __init__(self, home, accts, mode, log=None, clock=time.time):
        self.root = f'{home}/state/twins'; self.accts = accts; self.mode = mode; self.log = log or (lambda *a: None); self.clock = clock; self.A = {}; self.lock = threading.RLock(); self.stop = False; self.err = None; self.pub_t = 0.

    def attach(self):
        """the feeds as the switch says: 'off' = the real executors hand over nothing"""
        on = self.mode() != 'off'
        for n, b in list(self.accts.items()):
            if on and b.twin_feed is None: b.twin_feed = Feed(b)
            elif not on and isinstance(b.twin_feed, Feed): b.twin_feed = None; self.A.pop(n, None)
        return on

    def tick(self, force=False):
        """what the real steps handed over since the last call; returns how many steps were followed"""
        n = 0
        with self.lock:
            if not self.attach(): return 0
            for name, b in list(self.accts.items()):
                f = b.twin_feed
                if not isinstance(f, Feed): continue
                while f.q:
                    s = f.q.popleft()
                    try:
                        a = self.A.get(name)
                        if a is None: os.makedirs(self.root, exist_ok=True); a = self.A[name] = Account(self.root, b, self.log)
                        if not a.take(s) and a.ask: f.want = a.ask
                        n += 1
                        if force or s['t'] - a.saved >= param('save_s') or s['t'] < a.saved: a.save(); a.saved = s['t']
                    except Exception:
                        self.err = traceback.format_exc()[-600:]; self.log('twins', name, self.err); self.A.pop(name, None); f.want = 'restart'; f.q.clear()
            if n and (force or self.clock() - self.pub_t >= 3600.): self.pub_t = self.clock(); self.publish()
        return n

    def run(self, every=2.):
        while not self.stop:
            try: self.tick()
            except Exception: self.log('twins', traceback.format_exc()[-400:])
            time.sleep(every)

    def _days(self, name):
        a = self.A.get(name)
        if a is not None: return dict(a.rec['days'])
        try:
            with open(os.path.join(self.root, 'main' if name == 'main' else str(name), 'record.json'), encoding='utf-8') as f: return json.load(f).get('days') or {}
        except Exception: return {}

    def view(self, name):
        """one account for the page. Basis points and shares only"""
        with self.lock:
            days = self._days(name); a = self.A.get(name); on = self.mode() != 'off'; v = verdict(days); D = (a.rec.get('day') if a else None) or {}; b = self.accts.get(name)
            why = None if v['n'] else 'התאומים כבויים (enforce.twins)' if not on else 'החשבון לא בכסף אמיתי, אין מול מה למדוד' if b is None or b.st.get('mode') != 'live' else 'היום המלא הראשון עוד לא נסגר'
            ap = {k: sum(int((x.get('anchors') or {}).get(k) or 0) for x in days.values()) + int((D.get('anchors') or {}).get(k) or 0) for k in ACTS_HE}
            pm = {m: [(d, days[d]['paper'][m]) for d in sorted(days) if (days[d].get('paper') or {}).get(m) is not None and days[d].get('ok')] for m in MODS}
            return dict(on=on, c1=dict(v, he=VERDICT_HE[v['verdict']], why=why, limits=dict(daily_bp=param('daily_bp'), day_share=param('day_share'), te_pts=param('te_pts'))), mods={m: dict(verdict(days, m), paper_days=len(pm[m]), paper_bp=round(sum(x for _, x in pm[m]), 2) if pm[m] else None) for m in MODS},
                        today=dict(d=D.get('d'), hours=round(_f(D.get('secs')) / 3600., 2), diff=round(sum(_f(x) for x in (D.get('real') or {}).values()) - sum(_f(x) for x in (D.get('twin') or {}).values()), 3) if D else None, errs=D.get('errs')) if D else None,
                        anchors=[dict(k=k, he=ACTS_HE[k], n=n) for k, n in ap.items() if n], last=[dict(d=d, diff=days[d]['diff'], ok=days[d]['ok']) for d in sorted(days)[-14:]], fills=self._fills(a), c2=p0c2(v['sd_bp'] if v['n'] >= v['need'] else None), err=a.m.err if a and a.m else None)

    @staticmethod
    def _fills(a):
        """the measured table of each module's own orders, for the page"""
        T = (a.rec.get('own') if a else None) or {}; use = own_through(T); need = param('dense_fills')
        return dict(need=need, through=list(THROUGH), rows=[dict(module=m, n=x['n'], fills=x['fills'], agree=[round(k / x['n'], 3) for k in x['ok']] if x['n'] else None, used=use.get(m)) for m, x in T.items()])

    def verdict(self, name):
        with self.lock: return verdict(self._days(name))

    def paper(self, name, m):
        """the daily paper results of a module in shadow (bp of equity), complete days only"""
        with self.lock: days = self._days(name); return [(d, days[d]['paper'][m]) for d in sorted(days) if days[d].get('ok') and (days[d].get('paper') or {}).get(m) is not None]

    def export(self):
        """what may be published (O15): for each account, by its place only, pass / fail and unitless numbers"""
        with self.lock:
            out = []
            for i, n in enumerate(sorted(self.accts, key=lambda x: (x != 'main', str(x)))):
                v = verdict(self._days(n)); out.append(dict(series=i + 1, need_days=v['need'], **{k: v[k] for k in ('verdict', 'n', 'share', 'sd_bp', 'te_pts', 'days_anchored', 'uncounted')}))
            return dict(id=P0C1, unit='bp of equity a day; points a month', limits=dict(daily_bp=param('daily_bp'), day_share=param('day_share'), te_pts=param('te_pts'), days=param('days')), series=out, equivalence='tests/test_v011_s2e.py (off and shadow, warn / entry / stop)')

    def publish(self):
        p = f'{self.root}/p0c1_public.json'; os.makedirs(self.root, exist_ok=True)
        with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(self.export(), f, ensure_ascii=False, indent=1)
        os.replace(p + '.tmp', p)
