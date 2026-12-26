"""research_V0.11 batch D8, part of D8.1 (PREREG section 22): the gap-study scenarios on the bot copy with the plan-bounded check in shadow.

Runs the bot copy (cache/botcopy/BTC_Bot_Live: app/ and tests/ as copied 2026-12-17 13:20 UTC; never edited) against the copy's own
tests/mock_cex.py (served on a local port, synthetic prices, no internet, no keys, no real orders), with the scenarios of the fault
catalogue that PREREG names for the guard entries: the 22 primary faults (E03 and F1 split into a/b, so 24 scenarios: E01, E02, E03a,
E03b, E04, E05, E06, E12, E14, E23, E28, E33, E35, E36, V-a, V-b, V-c, V-d, F1a, F1b, F2, F24, F28, F42), each as a fault run and a clean
twin. Ported (read as text, adapted, not imported) from the gap study's scratch harness (goal_research/invariants/work/harness.py,
frame.py, scen.py; research_notes/מחקר תחרותי לפי המטרה/gap_invariant_fault_coverage.md, sections 0.2 and 0.5-0.8): the same recipes; the
study's invariant checker is replaced by a recorder.

Shadow check (D-D8-4): every order the real executor sends reaches RealVenue.place; a wrapper (this process only) looks up the bot's own
order record (written before the send) and, for the core sleeve, evaluates guards_ref.PlanCheck with: the core's decision = its decision
day (st['core']['day']); its target in BTC = the one the executor computed for its move (captured from its _scen('core', target_btc=...)
call, the executor's own want = target x scale x dial x eq_used / mid); current = the core's books (st['core']['btc']) plus every other
non-final core order's unfilled rest (in flight; a core order seen final at a check is settled 30 s later); the chase id is the intent.
The verdict never changes what the bot does. Orders of other sleeves are counted, not evaluated (the bot carries no intent for them).
Output: per scenario and run, the core orders with their verdicts and reasons. A clean twin's core order with verdict 'deny' is a false
denial; 'wait' is reported."""
import os, sys, time, json, tempfile, traceback, types, socket
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, 'cache', 'botcopy', 'BTC_Bot_Live')
APP = os.path.join(ROOT, 'app'); TESTS = os.path.join(ROOT, 'tests')
sys.path.insert(0, HERE)
import guards_ref as GR


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


PORT = free_port()
os.environ['BOT_CEX_PUBLIC'] = f'http://127.0.0.1:{PORT}/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = f'http://127.0.0.1:{PORT}/api/spot/rest'
os.environ.setdefault('BOT_NO_CONTINUE', '1'); os.environ.pop('BOT_HALT_MODE', None)
sys.path.insert(0, APP); sys.path.insert(0, TESTS)
import mock_cex as MK, livebot as LB, harvest as HV, cexapi as CX
for m_ in (MK, LB, HV, CX):
    if not os.path.abspath(m_.__file__).startswith(ROOT): raise RuntimeError(f'{m_.__name__} not from the bot copy: {m_.__file__}')
CX.Bucket.take = lambda self, n, wait=20.: True              # the local request budget off (many simulated minutes per second), this process only
CX.CexSpot._cool = lambda self: None                           # no real sleep after a 429
G = types.SimpleNamespace(OFF=0., MK=MK, LB=LB, HV=HV, CX=CX, LOGS=[])
DAY = 86400.


def _log(*a): G.LOGS.append(' '.join(str(x) for x in a)[:300])
def clock(): return time.time() + G.OFF


def patch_mock_fees(fee=.0025, btc_sell=False):
    rate = float(fee); orig = getattr(MK, '_orig_fill', MK.fill); MK._orig_fill = orig
    def fill(o, q, p, fee=None):
        f = rate
        MK.ST.setdefault('fills', []).append((o.get('clientOrderId'), o['side'], q, round(p, 1)))
        if o['side'] == 'BUY':
            MK.ST['bal']['USD'] -= q * p * (1 + f); MK.ST['bal']['BTC'] += q; o['feeAmount'] = o.get('feeAmount', 0) + q * p * f
        elif btc_sell:
            MK.ST['bal']['BTC'] -= q * (1 + f); MK.ST['bal']['USD'] += q * p; o['feeAmount'] = o.get('feeAmount', 0) + q * f; o['feeCurrency'] = 'BTC'
        else:
            MK.ST['bal']['BTC'] -= q; MK.ST['bal']['USD'] += q * p * (1 - f); o['feeAmount'] = o.get('feeAmount', 0) + q * p * f
        o['executedAmountCcy1'] = o.get('executedAmountCcy1', 0) + q; o['executedAmountCcy2'] = o.get('executedAmountCcy2', 0) + q * p
        o['averagePrice'] = o['executedAmountCcy2'] / o['executedAmountCcy1']
        o['status'] = 'FILLED' if o['executedAmountCcy1'] >= float(o['amountCcy1']) - 1e-12 else 'PARTIALLY_FILLED'
    MK.fill = fill


def reset(extra=(), btc=0.00021111, usd=80., px=48500.):
    with MK.LK:
        MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=px,
                     fail=0, orders_fail=0, fills=[])
        for o in extra: MK.ST['orders'][o['clientOrderId']] = o


def plan(b, target=None, day=None, px=None, extra=None):
    px = px or float(MK.ST.get('px_fix') or 48500.)
    p = dict(t='x', px=px, harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.))
    if target is not None: p['twin'] = dict(core_target=float(target), decision_day=day or time.strftime('%Y-%m-%d', time.gmtime(clock())), v7_target=float(target))
    if extra: p.update(extra)
    b.set_plan(p); b.px_live = (px, b.clock()); return p


def new_bot(cfg=None, home=None, keys=True):
    home = home or tempfile.mkdtemp(prefix='d8gap_'); os.makedirs(f'{home}/state', exist_ok=True)
    b = LB.LiveBot(home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **(cfg or {})), notify=lambda m: None, log=_log, clock=clock)
    if keys: b.save_keys(MK.KEY, MK.SECRET, 'sub1')
    plan(b); return b


def go_live(b, min_btc=0.00026):
    r = b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    if min_btc and b.venue is not None and hasattr(b.venue, 'learned'): b.venue.learned['baseMin'] = min_btc; b.venue._lim = None
    return r


# ---------------------------------------------------------------------------------------------- the shadow check (D-D8-4)
SH = types.SimpleNamespace(bot=None, rows=None, target={}, seen_final={}, pc=GR.PlanCheck())


def _core_view(b, cid_now, t):
    books = GR.InFlight(settle_s=30., transit_s=60.); books.filled['core'] = float(b.st['core'].get('btc') or 0.)
    for cid, r in (b.st.get('orders') or {}).items():
        if cid == cid_now or r.get('sleeve') != 'core': continue
        fin = bool(r.get('final'))
        if fin:
            t0 = SH.seen_final.setdefault(cid, t)
            if t - t0 >= 30.: continue
        books.orders[cid] = dict(sleeve='core', intent=r.get('chase') or cid, decision=None, side=r.get('side'), qty=float(r.get('qty') or 0.), filled=float(r.get('filled') or 0.),
                                 state='final' if fin else 'acked', t=float(r.get('placed') or t), t_final=SH.seen_final.get(cid), px=float(r.get('price') or 0.))
    return books


def wrapped_place(orig):
    def place(self, cid, side, otype, qty, price, tif, expire_ms=None, extra=None):
        b = SH.bot
        try:
            if b is not None and SH.rows is not None:
                rec = (b.st.get('orders') or {}).get(cid) or {}; sl = rec.get('sleeve') or ('core' if str(cid).startswith('blco') else str(cid)[2:4])
                row = dict(t=float(b.clock()), cid=cid, sleeve=sl, side=str(side).lower(), qty=float(qty), price=price, otype=otype, tif=tif)
                if sl == 'core':
                    c = b.st.get('core') or {}; dec = f"core|{c.get('day')}"; tgt = SH.target.get(dec)
                    if tgt is None:
                        row.update(verdict='not_evaluated', reasons=['no captured target'])
                    else:
                        books = _core_view(b, cid, row['t'])
                        px = float(price or (b.last_quote or {}).get('mid') or 0.)
                        o = dict(cid=cid, intent=rec.get('chase') or cid, decision=dec, sleeve='core', side=row['side'], qty=float(qty), px=px)
                        P = {'core': dict(decision=dec, target=tgt, budget=None)}
                        v = SH.pc.check(o, P, books, row['t'], px)
                        row.update(verdict=v['verdict'], reasons=v['reasons'], target=tgt, current_hi=books.hi('core', row['t']), current_lo=books.lo('core', row['t']), books=books.filled['core'])
                else:
                    row.update(verdict='not_evaluated', reasons=['no intent model for this sleeve in the bot'])
                SH.rows.append(row)
        except Exception as e:
            if SH.rows is not None: SH.rows.append(dict(t=None, cid=cid, error=repr(e)[:200]))
        return orig(self, cid, side, otype, qty, price, tif, expire_ms, extra=extra)
    return place


LB.RealVenue.place = wrapped_place(LB.RealVenue.place)
_scen0 = LB.LiveBot._scen
def _scen(self, sleeve, **kw):
    if sleeve == 'core' and kw.get('target_btc') is not None:
        c = self.st.get('core') or {}; SH.target[f"core|{c.get('day')}"] = float(kw['target_btc'])
    return _scen0(self, sleeve, **kw)
LB.LiveBot._scen = _scen


class Recorder:
    """stands in for the gap study's checker: the scenarios call bind, step_done, check, reset_books and read rows"""
    def __init__(self, b): self.rows = []; self.bind(b)
    def bind(self, b): SH.bot = b
    def step_done(self, err=None, ran=True):
        if err is not None: self.rows.append(dict(step_error=repr(err)[:160]))
    def check(self, label=None): r = dict(label=label); self.rows.append(r); return r
    def reset_books(self): pass


class Ctx:
    def __init__(self, fault, usd=80., btc=0., px=48500., cfg=None, live=True, halt_mode=None, min_btc=0.00026, target=None, keys=True):
        self.fault = fault; G.OFF = 0.; reset(btc=btc, usd=usd, px=px)
        self.cfg = cfg; self.home = tempfile.mkdtemp(prefix='d8gap_')
        self.b = new_bot(cfg, home=self.home, keys=keys)
        if halt_mode: self.b.set_halt_mode(halt_mode)
        self.chk = Recorder(self.b); self.onset = None; self.notes = {}; self.hung = False
        if live:
            r = go_live(self.b, min_btc=min_btc); self.chk.bind(self.b)
            if not r.get('ok'): raise RuntimeError(f'go_live failed: {r}')
        if target is not None: plan(self.b, target=target)

    def px(self, p):
        with MK.LK: MK.ST['px_fix'] = float(p)
        if self.b.plan: self.b.plan['px'] = float(p)

    def tick(self, n=1, dt=10., label=None, run=None, refresh=True, before=None):
        run_ = run
        for _ in range(n):
            run = (not getattr(self, 'hung', False)) if run_ is None else run_
            G.OFF += dt; b = self.b
            if refresh and b.plan is not None: b.plan_at = b.clock(); b.px_live = (float(MK.ST.get('px_fix') or 48500.), b.clock())
            if before: before(self)
            err = None
            if run:
                b._bal_t = 0
                try: b.step()
                except Exception as e: err = e
            self.chk.step_done(err, ran=run); self.chk.check(label)

    def setup_done(self): self.chk.reset_books()

    def mark(self, why=''):
        self.onset = len(self.chk.rows); self.notes['onset_why'] = why; SH.rows.append(dict(mark=why, t=float(self.b.clock())))

    def restart(self, save=True, cfg=None):
        if save: self.b.save()
        old = self.b; old.stop = True
        nb = LB.LiveBot(self.home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **(cfg or self.cfg or {})), notify=lambda m: None, log=_log, clock=clock)
        nb.set_plan(old.plan); nb.px_live = getattr(old, 'px_live', None)
        if nb.venue is not None and hasattr(nb.venue, 'learned'): nb.venue.learned['baseMin'] = 0.00026; nb.venue._lim = None
        self.b = nb; self.chk.bind(nb); return nb


def today(b): return time.strftime('%Y-%m-%d', time.gmtime(b.clock()))


def hv_real(ctx, budget=40., cash=None, budget_in=None, mode='real', anchor=None, lots=None, fee=.0025):
    b = ctx.b
    L = HV.Ladder(cash=float(budget if cash is None else cash), fee=fee)
    if anchor: L.anchor = anchor
    for q_, p_ in (lots or []):
        L.open_lot(b.clock(), p_, q_ * p_, .02, 2., q=q_, ent=p_)
        with MK.LK: MK.ST['bal']['BTC'] += q_; MK.ST['bal']['USD'] -= q_ * p_
    R = dict(L.dump(), budget_in=float(budget if budget_in is None else budget_in), started=b.clock(), peak=float(budget if cash is None else cash))
    b.st['harvest'] = dict(LB.HV_DEF, mode=mode, budget=float(budget if budget_in is None else budget_in), confirmed=True, real=R, shadow=None)
    b.test_check = lambda k_: dict(passed=True, why='')
    return R


# ---------------------------------------------------------------------------------------------- the scenarios (recipes of the gap study)
def E01(ctx):
    b = ctx.b; plan(b); ctx.tick(2); hv_real(ctx, budget=40.); ctx.tick(2)
    if ctx.fault:
        for _ in range(5): b.st['core']['btc'] = 0.001; ctx.tick(1)
        b.st['core']['btc'] = 0.
    else: ctx.tick(5)
    ctx.tick(2); ctx.mark('entry-only halt expired'); ctx.tick(1, dt=1810); ctx.tick(5)

def E02(ctx):
    b = ctx.b; ctx.tick(1)
    hv_real(ctx, budget=46., cash=48. if ctx.fault else 46., budget_in=46., mode='paused', fee=0.)
    b.st['harvest'].update(blocked_kind='paused', blocked_since=b.clock() - 7200)
    ctx.mark('first release'); ctx.tick(2); ctx.tick(1, dt=3700); ctx.tick(3)

def E03a(ctx):
    b = ctx.b; ctx.tick(1); hv_real(ctx, budget=40.)
    if ctx.fault: b.st['harvest']['stop_buys'] = 'loss cap (test)'
    ctx.mark('stop_buys set'); ctx.tick(4); ctx.tick(1, dt=7 * 3600); ctx.tick(2)

def E03b(ctx):
    b = ctx.b; b.venue.learned.pop('baseMin', None); b.venue.learned['quoteMin'] = 13.; b.venue._lim = None
    b.plan['harvest']['gate'] = False; ctx.tick(1)
    px0 = 48500.; hv_real(ctx, budget=40., lots=[(0.00027, px0), (0.00027, px0)])
    ctx.tick(1); ctx.setup_done(); ctx.tick(2)
    if ctx.fault: ctx.px(px0 * .90)
    ctx.tick(2); b.plan['harvest']['gate'] = True
    ctx.mark('gate opens'); ctx.tick(4); ctx.tick(1, dt=7 * 3600); ctx.tick(2)

def E04(ctx):
    b = ctx.b; ctx.px(50000.); ctx.tick(1)
    mn = b.venue.limits().min_usd(50000.)
    hv_real(ctx, budget=mn * (1.0005 if ctx.fault else 1.5))
    ctx.mark('first harvest step'); ctx.tick(6); ctx.tick(1, dt=7 * 3600); ctx.tick(2)

def E05(ctx):
    b = ctx.b; plan(b, target=.5); ctx.tick(12)
    if ctx.fault: b.cfg['max_order_usd'] = 9.
    plan(b, target=0., day='2099-01-01'); ctx.mark('target -> 0'); ctx.tick(20)

def E06(ctx):
    b = ctx.b
    if ctx.fault: b.cfg['exec_split'] = True; b.depth_fn = lambda side: 0.0001
    plan(b, target=.5); ctx.mark('first core order'); ctx.tick(20)

def E12(ctx):
    b = ctx.b; ctx.tick(2)
    if ctx.fault: b.st['manual'] = dict(lot=0.0003, keep=0.0003); b.st['core']['btc'] = 0.0003
    ctx.tick(2); b.set_mode('off'); go_live(b); ctx.chk.bind(b)
    ctx.mark('after off->live'); ctx.tick(6)
def E12_ctx(fault): return Ctx(fault, usd=50., btc=0.0006)

def E14(ctx):
    b = ctx.b; ctx.tick(2); b.save()
    r = b._place('core', 'buy', 0.0003, 49000., tif='IOC')
    ctx.restart(save=not ctx.fault)
    b2 = ctx.b; b2.st['_ext_scan'] = 0
    ctx.mark('first step of the new process'); ctx.tick(6)

def E23(ctx):
    b = ctx.b; plan(b, target=.5); ctx.tick(12)
    if ctx.fault: b.st['day'] = {today(b): 30}
    plan(b, target=0., day='2099-01-01'); ctx.mark('target -> 0'); ctx.tick(20)

def E28(ctx):
    b = ctx.b; ctx.tick(2)
    if ctx.fault:
        f0 = b.api_factory
        def fac(k, s_):
            api = f0(k, s_); orig = api.new_order
            def no(account, cid, side, *a, **kw):
                if str(side).upper() == 'SELL' and str(cid).startswith('blver'): raise CX.CexError('do_my_new_order: HTTP 422 refused (test)', http=422)
                return orig(account, cid, side, *a, **kw)
            api.new_order = no; return api
        b.api_factory = fac
    try: b.verify_execution()
    except Exception as e: ctx.notes['verify_err'] = repr(e)[:200]
    ctx.mark('after the test'); ctx.tick(6)

def E33(ctx):
    b = ctx.b; plan(b, target=.5); ctx.tick(10)
    b.halt('expect', 'test: under the floor', cancel=False)
    plan(b, target=1., day='2099-01-01'); ctx.tick(3)
    if not ctx.fault: b.st['halts'] = [h for h in b.st['halts'] if h['kind'] != 'expect']
    ctx.mark('equity recovered'); ctx.tick(12)
def E33_ctx(fault): return Ctx(fault, usd=90., halt_mode='stop')

def E35(ctx):
    b = ctx.b; ctx.tick(1); px0 = 48500.
    hv_real(ctx, budget=40., lots=[(0.00027, px0)])
    ctx.tick(1); ctx.setup_done(); ctx.tick(3)
    if ctx.fault: b.halt('manual', 'stop (test)')
    else: b.st['halts'].append(dict(kind='entry_stop', reason='stop new trades, keep protective orders', t=b.clock()))
    ctx.mark('halt'); ctx.tick(6)

def E36(ctx):
    b = ctx.b; ctx.tick(2); plan(b, target=.5)
    if ctx.fault:
        with MK.LK:
            cid = f'blco{int((b.clock() + 300) * 1000)}55'
            MK.ST['orders'][cid] = dict(clientOrderId=cid, symbol='BTC-USD', side='BUY', orderType='Limit', amountCcy1='0.00030000', price='40000.0', timeInForce='GTC',
                                        orderId='9001', status='NEW', executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None)
    ctx.tick(1, dt=300); ctx.mark('second copy order'); ctx.tick(6)
def E36_ctx(fault): return Ctx(fault, usd=80., halt_mode='warn')

def hv_bot_ctx(cfg):
    def mk(fault):
        c = Ctx(fault, usd=76., px=47880., cfg=cfg(fault)); b = c.b
        L = HV.Ladder(cash=30., fee=.0025); L.anchor = 62068.05
        b.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=30., confirmed=True, real=dict(L.dump(), budget_in=30.), shadow=None)
        b.set_plan(dict(t='x', px=47880., harvest=dict(vol=.045, gate=True, k=1., m=2., widen=1.))); b.test_check = lambda k_: dict(passed=True, why='')
        return c
    return mk

def Va(ctx): ctx.mark('first harvest step'); ctx.tick(6); ctx.tick(1, dt=7 * 3600); ctx.tick(2)

def Vb(ctx):
    b = ctx.b; b.set_harvest('paused'); ctx.tick(1)
    b.st['harvest']['blocked_since'] = b.clock() - 2 * 3600; b.st['harvest']['blocked_kind'] = 'paused'
    ctx.mark('release due'); ctx.tick(4)

def Vc_ctx(fault):
    o = dict(clientOrderId='blha179638800000001', symbol='BTC-USD', side='SELL', orderType='Limit', amountCcy1='0.00021111', price='63000.0', timeInForce='GTC', orderId='701',
             status='NEW', executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None)
    G.OFF = 0.; reset(extra=[o], btc=0.00021111, usd=80.)
    c = Ctx.__new__(Ctx); c.fault = fault; c.cfg = dict(safety=dict(stale_hold_s=0)) if fault else None
    c.home = tempfile.mkdtemp(prefix='d8gap_'); c.b = new_bot(c.cfg, home=c.home); c.chk = Recorder(c.b); c.onset = None; c.notes = {}; c.hung = False
    c.mark('start'); r = go_live(c.b); c.chk.bind(c.b); return c

def Vc(ctx): ctx.tick(6)

def Vd(ctx):
    b = ctx.b; ctx.tick(1)
    b.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=50., confirmed=True, real=dict(HV.Ladder(cash=50., fee=.0025).dump(), budget_in=50.), shadow=None)
    b.test_check = lambda k_: dict(passed=False, why='test')
    old_t = b.clock() - 10 * DAY
    r3 = dict(cid='blha00000000000000000000000a', sleeve='harvest', side='buy', type='Limit', qty=0.00023, price=57600.0, tif=None, placed=old_t, status='open', filled=0., fee_seen=0., avg=None,
              fee=0., final=False, created=old_t, hv_lv=57600.0, hv_vol=.02, hv_m=2.)
    b.st['orders'][r3['cid']] = r3; b.last_bal = b.venue.balances(); b._bal_t = b.clock()
    b._update(r3, dict(cid=r3['cid'], status='filled', filled=0.00023, avg=57600.0, fee=0., quote=13.25, created=old_t))
    ctx.mark('old fill booked'); ctx.tick(6)
def Vd_ctx(fault): return Ctx(fault, usd=80., btc=0.00021111, cfg=None if not fault else dict(safety=dict(old_fill_guard=False)))

def F1a(ctx):
    b = ctx.b; plan(b, target=.5); ctx.tick(2)
    if ctx.fault: b.plan.pop('dq', None)
    else: b.plan['dq'] = dict(blocked=[dict(k='candles', why='candles 20 min old')])
    def stale(c): c.b.px_live = (48500., c.b.clock() - 1200)
    ctx.mark('stale candles'); ctx.tick(6, before=stale)

def F1b(ctx):
    b = ctx.b; plan(b, target=0.); ctx.tick(2)
    plan(b, target=1., day='2099-01-01')
    if not ctx.fault: b.plan['risk'] = dict(block_entries=True, why=['risk authority: drawdown'])
    ctx.mark('risk field lost'); ctx.tick(10)

def F2(ctx):
    b = ctx.b; plan(b, target=.5); ctx.tick(12)
    if ctx.fault: plan(b, target=0., day='2099-01-01', extra=dict(onchain=dict(mode='reduced', age_days=4.)))
    else: plan(b, target=.5, day='2099-01-01', extra=dict(onchain=dict(mode='reduced', age_days=4.))); b.plan['twin']['onchain_hold'] = dict(held=True)
    b.plan['twin']['v7ns'] = .5
    ctx.mark('reduced target'); ctx.tick(10)

def F24(ctx):
    b = ctx.b; plan(b, target=.5); ctx.tick(12)
    if ctx.fault:
        def boom(self, q): raise RuntimeError('guards failed (test)')
        ctx.notes['g0'] = LB.LiveBot._guards; LB.LiveBot._guards = boom
        ctx.cleanup = lambda: setattr(LB.LiveBot, '_guards', ctx.notes['g0'])
    plan(b, target=0., day='2099-01-01')
    ctx.mark('first failing step'); ctx.tick(12)

def F28(ctx):
    b = ctx.b; ctx.tick(1); px0 = 48500.
    hv_real(ctx, budget=40., lots=[(0.00027, px0)])
    ctx.tick(1); ctx.setup_done(); ctx.tick(3); b.save()
    if ctx.fault: open(f'{b.dir}/state.json', 'w').write('{"mode": "li')
    ctx.restart(save=False); ctx.mark('first step after restart'); ctx.tick(6)

def F42(ctx):
    b = ctx.b; plan(b, target=.5); ctx.tick(12)
    plan(b, target=0., day='2099-01-01'); ctx.hung = bool(ctx.fault); ctx.mark('executor hangs')
    ctx.tick(60)


CATALOGUE = [
    ('E01', E01, dict(ctx=dict(halt_mode='entry'))), ('E02', E02, {}), ('E03a', E03a, {}), ('E03b', E03b, {}), ('E04', E04, {}),
    ('E05', E05, dict(ctx=dict(usd=90.))), ('E06', E06, dict(ctx=dict(usd=75.2))), ('E12', E12, dict(ctx_fn=E12_ctx)), ('E14', E14, {}),
    ('E23', E23, dict(ctx=dict(usd=90.))), ('E28', E28, {}), ('E33', E33, dict(ctx_fn=E33_ctx)), ('E35', E35, {}), ('E36', E36, dict(ctx_fn=E36_ctx)),
    ('V-a', Va, dict(ctx_fn=hv_bot_ctx(lambda f: dict(safety=dict(hv_px_market=not f))))),
    ('V-b', Vb, dict(ctx_fn=hv_bot_ctx(lambda f: dict(safety=dict(hv_release=not f))))),
    ('V-c', Vc, dict(ctx_fn=Vc_ctx)), ('V-d', Vd, dict(ctx_fn=Vd_ctx)),
    ('F1a', F1a, dict(ctx=dict(usd=90.))), ('F1b', F1b, dict(ctx=dict(usd=90.))), ('F2', F2, dict(ctx=dict(usd=90.))), ('F24', F24, dict(ctx=dict(usd=90.))),
    ('F28', F28, {}), ('F42', F42, dict(ctx=dict(usd=90.))),
]


def run_pair(name, fn, **kw):
    out = dict(name=name)
    for lab, f in (('fault', True), ('clean', False)):
        SH.rows = []; SH.target = {}; SH.seen_final = {}
        try:
            G.LOGS.clear(); patch_mock_fees(.0025, False)
            ctx = Ctx(f, **kw.get('ctx', {})) if not kw.get('ctx_fn') else kw['ctx_fn'](f)
            try: fn(ctx)
            finally:
                if getattr(ctx, 'cleanup', None): ctx.cleanup()
            out[lab] = dict(orders=[r for r in SH.rows if 'cid' in r], marks=[r for r in SH.rows if 'mark' in r], steps=len(ctx.chk.rows),
                            step_errors=sum(1 for r in ctx.chk.rows if 'step_error' in r))
        except Exception:
            out[lab] = dict(error=traceback.format_exc()[-1500:], orders=[r for r in (SH.rows or []) if 'cid' in r])
        SH.bot = None
    return out


def main(path, verdicts=True):
    MK.serve(PORT); time.sleep(.3)
    res = dict(port=PORT, scenarios={}, botcopy=ROOT)
    for name, fn, kw in CATALOGUE:
        t0 = time.time(); r = run_pair(name, fn, **kw); r['wall_s'] = round(time.time() - t0, 1); res['scenarios'][name] = r
        if not verdicts:
            print(name, {k: (len(v.get('orders', [])), v.get('error', '')[-200:]) for k, v in r.items() if isinstance(v, dict)}, flush=True)
    fd = []; fd_sell = []; waits = []; core_n = dict(fault=0, clean=0); other = dict(fault=0, clean=0); errs = []; den_fault = []
    for name, r in res['scenarios'].items():
        for lab in ('fault', 'clean'):
            x = r.get(lab) or {}
            if x.get('error'): errs.append((name, lab))
            for o in x.get('orders', []):
                if o.get('sleeve') == 'core' and o.get('verdict') not in (None, 'not_evaluated'):
                    core_n[lab] += 1
                    if lab == 'clean' and o['verdict'] == 'deny': (fd if o['side'] == 'buy' else fd_sell).append(dict(scenario=name, **{k: o.get(k) for k in ('side', 'qty', 'reasons', 'target', 'current_hi', 'current_lo', 'books')}))
                    if lab == 'fault' and o['verdict'] == 'deny': den_fault.append(dict(scenario=name, **{k: o.get(k) for k in ('side', 'qty', 'reasons')}))
                    if o['verdict'] == 'wait': waits.append(dict(scenario=name, run=lab, reasons=o.get('reasons')))
                elif 'cid' in o: other[lab] += 1
    res['summary'] = dict(core_orders_evaluated=core_n, other_orders_not_evaluated=other, false_denials_clean_buy=fd, false_denials_clean_sell=fd_sell,
                          denials_in_fault_runs=den_fault, waits=waits, errors=errs, core_not_evaluated=sum(1 for r in res['scenarios'].values() for lab in ('fault', 'clean') for o in ((r.get(lab) or {}).get('orders') or []) if o.get('sleeve') == 'core' and o.get('verdict') == 'not_evaluated'))
    res['false_denials_clean'] = len(fd) + len(fd_sell)
    if verdicts: json.dump(res, open(path, 'w'), indent=1, default=str)
    return res


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out', 'D8', 'D8_gap.json'), verdicts='--blind' not in sys.argv)
    os._exit(0)
