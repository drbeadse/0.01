"""The frozen fault catalogue as scenarios (fault run and clean twin). Each function gets a Ctx; ctx.fault says which run it is.
Recipes follow the audit's [RUN] reproductions (repro r1-r5) and tests/test_v008_safety.py part F/I."""
import time, json, os
import frame as FR, harness as H
from frame import Ctx, run_pair
G = H.G
DAY = 86400.


def today(b): return time.strftime('%Y-%m-%d', time.gmtime(b.clock()))


def hv_real(ctx, budget=40., cash=None, budget_in=None, mode='real', anchor=None, lots=None, fee=.0025):
    """lots: a list of (q, px): real lots made with the ladder's own open_lot (their cost comes out of the ladder's cash, and the
    exchange gets their BTC and pays their dollars, as if they had been bought)"""
    LB, HV = G.LB, G.HV; b = ctx.b
    L = HV.Ladder(cash=float(budget if cash is None else cash), fee=fee)
    if anchor: L.anchor = anchor
    for q_, p_ in (lots or []):
        L.open_lot(b.clock(), p_, q_ * p_, .02, 2., q=q_, ent=p_)
        with G.MK.LK: G.MK.ST['bal']['BTC'] += q_; G.MK.ST['bal']['USD'] -= q_ * p_
    R = dict(L.dump(), budget_in=float(budget if budget_in is None else budget_in), started=b.clock(), peak=float(budget if cash is None else cash))
    b.st['harvest'] = dict(LB.HV_DEF, mode=mode, budget=float(budget if budget_in is None else budget_in), confirmed=True, real=R, shadow=None)
    b.test_check = lambda k_: dict(passed=True, why='')
    return R


# ------------------------------------------------------------------ E01 harvest blocked by an expired entry-only halt
def E01(ctx):
    b = ctx.b; H.plan(b)
    ctx.tick(2); print_ = None
    hv_real(ctx, budget=40.); ctx.tick(2)
    if ctx.fault:
        for _ in range(5): b.st['core']['btc'] = 0.001; ctx.tick(1)
        b.st['core']['btc'] = 0.
    else: ctx.tick(5)
    ctx.tick(2)
    ctx.mark('entry-only halt expired'); ctx.tick(1, dt=1810); ctx.tick(5)


# ------------------------------------------------------------------ E02 release leaves the profit behind and repeats
def E02(ctx):
    b = ctx.b; ctx.tick(1)
    hv_real(ctx, budget=46., cash=48. if ctx.fault else 46., budget_in=46., mode='paused', fee=0.)
    b.st['harvest'].update(blocked_kind='paused', blocked_since=b.clock() - 7200)
    ctx.mark('first release'); ctx.tick(2); ctx.tick(1, dt=3700); ctx.tick(3)


# ------------------------------------------------------------------ E03 harvest cash idle in uncovered states
def E03a(ctx):
    b = ctx.b; ctx.tick(1); hv_real(ctx, budget=40.)
    if ctx.fault: b.st['harvest']['stop_buys'] = 'loss cap (test)'
    ctx.mark('stop_buys set'); ctx.tick(4); ctx.tick(1, dt=7 * 3600); ctx.tick(2)


def E03b(ctx):
    """budget 40, min 13$ (a USD minimum, as the audit's arithmetic assumes) -> N=3; two lots open; the daily gate is closed while the price
    falls 10% (no buy can rest), then it opens: N=2 <= 2 lots open, 13.8$ idle with no stop. Clean twin: the same gate, the price flat."""
    b = ctx.b; b.venue.learned.pop('baseMin', None); b.venue.learned['quoteMin'] = 13.; b.venue._lim = None
    b.plan['harvest']['gate'] = False; ctx.tick(1)
    px0 = 48500.; R = hv_real(ctx, budget=40., lots=[(0.00027, px0), (0.00027, px0)])
    ctx.tick(1); ctx.setup_done(); ctx.tick(2)
    if ctx.fault: ctx.px(px0 * .90)
    ctx.tick(2); b.plan['harvest']['gate'] = True
    ctx.mark('gate opens'); ctx.tick(4); ctx.tick(1, dt=7 * 3600); ctx.tick(2)


# ------------------------------------------------------------------ E04 harvest buy at the ask under baseMin
def E04(ctx):
    b = ctx.b; ctx.px(50000.); ctx.tick(1)
    mn = b.venue.limits().min_usd(50000.)
    hv_real(ctx, budget=mn * (1.0005 if ctx.fault else 1.5))
    ctx.mark('first harvest step'); ctx.tick(6); ctx.tick(1, dt=7 * 3600); ctx.tick(2)


# ------------------------------------------------------------------ E05 max_order_usd under the minimum blocks the V7 sell
def E05(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(12)
    if ctx.fault: b.cfg['max_order_usd'] = 9.
    H.plan(b, target=0., day='2099-01-01'); ctx.mark('target -> 0'); ctx.tick(20)


# ------------------------------------------------------------------ E06 depth split under the minimum (exec_split on)
def E06(ctx):
    b = ctx.b
    if ctx.fault: b.cfg['exec_split'] = True; b.depth_fn = lambda side: 0.0001
    H.plan(b, target=.5); ctx.mark('first core order'); ctx.tick(20)


# ------------------------------------------------------------------ E07 two sleeves claim the same dollars in one step
def E07(ctx):
    b = ctx.b; ctx.tick(1)
    if ctx.fault:
        hv_real(ctx, budget=40.)
    H.plan(b, target=1.)
    ctx.mark('harvest buy and core buy in one step'); ctx.tick(8)


# ------------------------------------------------------------------ E08 partial harvest fill: hv_reserved overstates
def E08(ctx):
    b = ctx.b; ctx.tick(1); hv_real(ctx, budget=40.); ctx.tick(2)
    cid = (b.st['harvest'].get('buy') or {}).get('cid')
    if ctx.fault and cid:
        with G.MK.LK:
            o = G.MK.ST['orders'].get(cid)
            if o: G.MK.fill(o, float(o['amountCcy1']) * .5, float(o['price']))
    ctx.mark('partial fill'); ctx.tick(1)
    ctx.notes['hv_reserved'] = round(b.hv_reserved(), 4); ctx.notes['true_free'] = round(ctx.chk._hv_true_free(), 4); ctx.tick(3)


# ------------------------------------------------------------------ E09 lab sleeve cannot place a minimum order at this size
def E09_ctx(fault):
    return Ctx(fault, usd=45. if fault else 450., cfg=dict(lab_rules=[dict(id='r1', share=1.)], lab_trial_share=.10))


def E09(ctx):
    b = ctx.b; H.plan(b, target=0.); b.plan['lab'] = dict(targets={'r1': 1.}, rules=[dict(id='r1', target=1.)])
    ctx.mark('lab step'); ctx.tick(4)


# ------------------------------------------------------------------ E11 manual keep in the core's sizing base
def E11(ctx):
    b = ctx.b
    if ctx.fault:
        with G.MK.LK: G.MK.ST['bal']['BTC'] += 0.0003
        b.st['manual'] = dict(lot=0.0003, keep=0.0003)
    ctx.tick(1); H.plan(b, target=.5); ctx.mark('core sizes'); ctx.tick(10)


# ------------------------------------------------------------------ E12 mode switch keeps the manual lot
def E12(ctx):
    b = ctx.b; ctx.tick(2)
    if ctx.fault: b.st['manual'] = dict(lot=0.0003, keep=0.0003); b.st['core']['btc'] = 0.0003
    ctx.tick(2); b.set_mode('off'); H.go_live(b); ctx.chk.bind(b)
    ctx.mark('after off->live'); ctx.tick(6)


def E12_ctx(fault): return Ctx(fault, usd=50., btc=0.0006)


# ------------------------------------------------------------------ E13 emergency sale leaves the manual lot
def E13(ctx):
    b = ctx.b; ctx.tick(2)
    if ctx.fault: b.st['manual'] = dict(lot=0.0003, keep=0.0003); b.st['core']['btc'] = 0.0003
    b.liquidate('מכור הכול'); n = 0
    while b.st.get('liq_pending') and n < 20: ctx.tick(1); n += 1
    ctx.mark('sale settled'); ctx.tick(4)


def E13_ctx(fault): return Ctx(fault, usd=20., btc=0.0006)


# ------------------------------------------------------------------ E14 crash between placement and save
def E14(ctx):
    b = ctx.b; ctx.tick(2); b.save()
    r = b._place('core', 'buy', 0.0003, 49000., tif='IOC')
    ctx.restart(save=not ctx.fault)
    b2 = ctx.b; b2.st['_ext_scan'] = 0
    ctx.mark('first step of the new process'); ctx.tick(6)


# ------------------------------------------------------------------ E15 hidden USD fee per fill
def E15(ctx):
    b = ctx.b; ctx.tick(1)
    if ctx.fault:
        orig = G.MK.fill
        def fill(o, q, p, fee=None):
            orig(o, q, p); G.MK.ST['bal']['USD'] -= .40
        G.MK.fill = fill; ctx.notes['restore'] = orig
    H.plan(b, target=.5); ctx.tick(3); ctx.mark('after the first fill'); ctx.tick(6)
    H.plan(b, target=0., day='2099-01-01'); ctx.tick(10)
    if ctx.fault: G.MK.fill = ctx.notes.pop('restore')


# ------------------------------------------------------------------ E16 small mismatch never reported
def E16(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(10)
    ctx.mark('books off by 0.90$')
    for _ in range(30):
        if ctx.fault: b.st['core']['btc'] = float(b.last_bal['BTC']['total']) - .90 / 48500. if b.last_bal else b.st['core']['btc']
        ctx.tick(1)


# ------------------------------------------------------------------ E17 BTC fee on sells (mock charges sells in BTC)
def E17(ctx):
    b = ctx.b; H.patch_mock_fees(.0025, btc_sell=ctx.fault)
    H.plan(b, target=1.); ctx.tick(8)
    for i in range(6):
        H.plan(b, target=0., day=f'2099-01-{2 * i + 1:02d}'); ctx.tick(8)
        if i == 0: ctx.mark('after the first sell')
        H.plan(b, target=1., day=f'2099-01-{2 * i + 2:02d}'); ctx.tick(8)
    H.patch_mock_fees(.0025, btc_sell=False)


# ------------------------------------------------------------------ E18 late fill after a final CANCELLED status
def E18(ctx):
    b = ctx.b; ctx.tick(1)
    r = b._place('core', 'buy', 0.0003, 48000., tif='GTC'); ctx.tick(2)
    b._cancel(r); ctx.tick(3)
    if ctx.fault:
        with G.MK.LK:
            o = G.MK.ST['orders'].get(r['cid'])
            st0 = o['status']; G.MK.fill(o, 0.0001, 48000.); o['status'] = st0      # filled 0.0001 after it was reported cancelled
    ctx.mark('late fill'); ctx.tick(8)


# ------------------------------------------------------------------ E19 'lost' order turns up filled after the sleeve re-placed
def E19(ctx):
    b = ctx.b; ctx.tick(1); H.plan(b, target=.5); MK = G.MK; hidden = {}
    ctx.tick(1)
    if ctx.fault:
        with MK.LK:
            for cid, o in list(MK.ST['orders'].items()):
                if cid.startswith('blco') and o['status'] in ('NEW', 'PARTIALLY_FILLED'): hidden[cid] = MK.ST['orders'].pop(cid)
                    # the order exists at the exchange but no lookup finds it for a while
    ctx.notes['hidden'] = list(hidden)
    ctx.tick(14, dt=10.)            # 140 s: the order is declared lost after 120 s and the chase re-places
    if ctx.fault:
        with MK.LK:
            for cid, o in hidden.items():
                MK.ST['orders'][cid] = o; MK.fill(o, float(o['amountCcy1']) - float(o.get('executedAmountCcy1') or 0), float(o['price']))
    ctx.mark('lost order turns up filled'); ctx.tick(10, dt=30.)


# ------------------------------------------------------------------ E20 orders archive never written (cosmetic)
def E20(ctx):
    b = ctx.b; ctx.tick(1); r = b._place('core', 'buy', 0.0003, 49000., tif='IOC'); ctx.tick(1)
    if ctx.fault: G.OFF += 4 * DAY
    ctx.mark('final order 4 days old'); ctx.tick(3)


# ------------------------------------------------------------------ E21 a small withdrawal booked as a hidden fee
def E21(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(3)
    if ctx.fault:
        with G.MK.LK: G.MK.ST['bal']['USD'] -= .30
    ctx.mark('0.30$ withdrawal'); ctx.tick(8)


# ------------------------------------------------------------------ E22 rebase() no-op line (cosmetic)
def E22(ctx):
    b = ctx.b; ctx.tick(2)
    if ctx.fault: b.rebase()
    ctx.mark('rebase'); ctx.tick(2)


# ------------------------------------------------------------------ E23 daily order cap blocks the V7 de-risking sell
def E23(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(12)
    if ctx.fault: b.st['day'] = {today(b): 30}
    H.plan(b, target=0., day='2099-01-01'); ctx.mark('target -> 0'); ctx.tick(20)


# ------------------------------------------------------------------ E24 harvest cap shared by take-profit sells
def E24(ctx):
    b = ctx.b; ctx.tick(1); px0 = 48500.
    if ctx.fault: b.st['hv_day'] = {today(b): 40}
    hv_real(ctx, budget=40., lots=[(0.00027, px0)])
    ctx.mark('lot without its sell'); ctx.tick(1); ctx.setup_done(); ctx.tick(5)


# ------------------------------------------------------------------ E25 stale plan freezes the V7 sell
def E25(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(12)
    H.plan(b, target=0., day='2099-01-01')
    if ctx.fault:
        b.plan_at = b.clock() - 1000
        ctx.mark('plan 1000 s old'); ctx.tick(10, refresh=False)
    else:
        ctx.mark('fresh plan'); ctx.tick(10)


# ------------------------------------------------------------------ E26 a minimum refusal as an HTTP 422 exception
def E26(ctx):
    b = ctx.b; ctx.tick(1)
    if ctx.fault:
        api = b.venue.api; orig = api.new_order
        def no(account, cid, side, otype, amount_base=None, *a, **kw):
            if amount_base is not None and float(amount_base) < 0.0011 and str(cid).startswith('blco'):
                raise G.CX.CexError(f'do_my_new_order: HTTP 422 minOrderAmountCcy1 check failed. amountCcy1 {float(amount_base):.8f} is less than minOrderAmountCcy1 0.00110000', http=422)
            return orig(account, cid, side, otype, amount_base, *a, **kw)
        api.new_order = no
    H.plan(b, target=.5); ctx.mark('refusals'); ctx.tick(12); ctx.tick(1, dt=3700); ctx.tick(6)


# ------------------------------------------------------------------ E28 verify_execution orphan BTC
def E28(ctx):
    b = ctx.b; ctx.tick(2)
    if ctx.fault:
        f0 = b.api_factory
        def fac(k, s_):
            api = f0(k, s_); orig = api.new_order
            def no(account, cid, side, *a, **kw):
                if str(side).upper() == 'SELL' and str(cid).startswith('blver'): raise G.CX.CexError('do_my_new_order: HTTP 422 refused (test)', http=422)
                return orig(account, cid, side, *a, **kw)
            api.new_order = no; return api
        b.api_factory = fac
    try: b.verify_execution()
    except Exception as e: ctx.notes['verify_err'] = repr(e)[:200]
    ctx.mark('after the test'); ctx.tick(6)


# ------------------------------------------------------------------ E31 harvest 'shadow' with real lots
def E31(ctx):
    b = ctx.b; ctx.tick(1); px0 = 48500.
    hv_real(ctx, budget=40., lots=[(0.00027, px0)])
    ctx.tick(1); ctx.setup_done()
    ctx.tick(2); b.st['harvest']['mode'] = 'shadow' if ctx.fault else 'paused'
    H.plan(b, target=1.); ctx.mark('shadow with real lots'); ctx.tick(8)


# ------------------------------------------------------------------ E32 TP sized by free BTC while a core sell holds BTC
def E32(ctx):
    b = ctx.b; H.plan(b, target=1.); ctx.tick(10)
    px0 = 48500.
    hv_real(ctx, budget=40., lots=[(0.00027, px0)])
    if ctx.fault: b._place('core', 'sell', float(b.st['core']['btc']), px0 * 1.2, tif='GTC')
    ctx.mark('TP step'); ctx.tick(6)


# ------------------------------------------------------------------ E33 'stop' mode: the expectation halt never expires
def E33(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(10)
    b.halt('expect', 'test: under the floor', cancel=False)
    H.plan(b, target=1., day='2099-01-01'); ctx.tick(3)
    if not ctx.fault:
        b.st['halts'] = [h for h in b.st['halts'] if h['kind'] != 'expect']       # the fix: lifted after recovery
    ctx.mark('equity recovered'); ctx.tick(12)


def E33_ctx(fault): return Ctx(fault, usd=90., halt_mode='stop')


# ------------------------------------------------------------------ E34 expired entry-only halts kept (cosmetic)
def E34(ctx):
    b = ctx.b; ctx.tick(1)
    if ctx.fault: b.st['halts'].append(dict(kind='balance', reason='test', t=b.clock(), last=b.clock(), entry_only=True))
    ctx.tick(1, dt=1900); ctx.mark('expired'); ctx.tick(3)


# ------------------------------------------------------------------ E35 manual halt cancels the protective sells
def E35(ctx):
    b = ctx.b; ctx.tick(1); px0 = 48500.
    hv_real(ctx, budget=40., lots=[(0.00027, px0)])
    ctx.tick(1); ctx.setup_done()
    ctx.tick(3)
    if ctx.fault: b.halt('manual', 'stop (test)')
    else: b.st['halts'].append(dict(kind='entry_stop', reason='stop new trades, keep protective orders', t=b.clock()))
    ctx.mark('halt'); ctx.tick(6)


# ------------------------------------------------------------------ E36 'warn' mode: a second copy only warns
def E36(ctx):
    b = ctx.b; ctx.tick(2); H.plan(b, target=.5)
    if ctx.fault:
        with G.MK.LK:
            cid = f'blco{int((b.clock() + 300) * 1000)}55'
            G.MK.ST['orders'][cid] = dict(clientOrderId=cid, symbol='BTC-USD', side='BUY', orderType='Limit', amountCcy1='0.00030000', price='40000.0', timeInForce='GTC',
                                          orderId='9001', status='NEW', executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None)
    ctx.tick(1, dt=300); ctx.mark('second copy order'); ctx.tick(6)


def E36_ctx(fault): return Ctx(fault, usd=80., halt_mode='warn')


# ------------------------------------------------------------------ E38/E40 harvest P&L in the twin divergence; transfers unjournaled
def E38(ctx):
    b = ctx.b; ctx.tick(1)
    if ctx.fault: hv_real(ctx, budget=40.)
    H.plan(b, target=.5); b.plan['twin'].update(value=100., capital=80.)
    ctx.mark('divergence'); ctx.tick(4)


# ------------------------------------------------------------------ E41 the page's next size uses the non-sticky N
def E41(ctx):
    b = ctx.b; ctx.tick(1); HV = G.HV
    hv_real(ctx, budget=50.); ctx.tick(2)
    # find a price at the 3/4 boundary of n_allowed for 50$: value / (min x 1.02) = 4 at min = 12.25 -> mid = 12.25/0.00026
    lim = b.venue.limits(); edge = 50. / (4 * 1.02) / 0.00026
    if ctx.fault: ctx.px(edge * 1.002)
    ctx.tick(2)
    if ctx.fault: ctx.px(edge * .999)
    ctx.mark('price across the boundary'); ctx.tick(3)


# ------------------------------------------------------------------ V-a harvest sized at the level above market (hv_px_market off)
def hv_bot_ctx(cfg):
    def mk(fault):
        c = Ctx(fault, usd=76., px=47880., cfg=cfg(fault)); b = c.b
        L = G.HV.Ladder(cash=30., fee=.0025); L.anchor = 62068.05
        b.st['harvest'] = dict(G.LB.HV_DEF, mode='real', budget=30., confirmed=True, real=dict(L.dump(), budget_in=30.), shadow=None)
        b.set_plan(dict(t='x', px=47880., harvest=dict(vol=.045, gate=True, k=1., m=2., widen=1.))); b.test_check = lambda k_: dict(passed=True, why='')
        return c
    return mk


def Va(ctx):
    ctx.mark('first harvest step'); ctx.tick(6); ctx.tick(1, dt=7 * 3600); ctx.tick(2)


def Vb(ctx):
    b = ctx.b; b.set_harvest('paused'); ctx.tick(1)
    b.st['harvest']['blocked_since'] = b.clock() - 2 * 3600; b.st['harvest']['blocked_kind'] = 'paused'
    ctx.mark('release due'); ctx.tick(4)


# ------------------------------------------------------------------ V-c another install's resting sell cancelled at start (stale hold off)
def Vc_ctx(fault):
    o = dict(clientOrderId='blha179638800000001', symbol='BTC-USD', side='SELL', orderType='Limit', amountCcy1='0.00021111', price='63000.0', timeInForce='GTC', orderId='701',
             status='NEW', executedAmountCcy1=0., executedAmountCcy2=0., feeAmount=0., feeCurrency='USD', _exp=None, expireTime=None)
    G.OFF = 0.; H.reset(extra=[o], btc=0.00021111, usd=80.)
    c = Ctx.__new__(Ctx); c.fault = fault; c.cfg = dict(safety=dict(stale_hold_s=0)) if fault else None
    import tempfile, inv
    c.home = tempfile.mkdtemp(prefix='inv_'); c.b = H.new_bot(c.cfg, home=c.home); c.chk = inv.Checker(c.b, FR.vs_factory(c)); c.onset = None; c.notes = {}; c.l2 = None
    c.mark('start'); r = H.go_live(c.b); c.chk.bind(c.b); return c


def Vc(ctx): ctx.tick(6)


# ------------------------------------------------------------------ V-d old fills booked as new lots (old_fill_guard off)
def Vd(ctx):
    b = ctx.b; ctx.tick(1); LB, HV = G.LB, G.HV
    b.st['harvest'] = dict(LB.HV_DEF, mode='real', budget=50., confirmed=True, real=dict(HV.Ladder(cash=50., fee=.0025).dump(), budget_in=50.), shadow=None)
    b.test_check = lambda k_: dict(passed=False, why='test')
    old_t = b.clock() - 10 * DAY
    r3 = dict(cid='blha00000000000000000000000a', sleeve='harvest', side='buy', type='Limit', qty=0.00023, price=57600.0, tif=None, placed=old_t, status='open', filled=0., fee_seen=0., avg=None,
              fee=0., final=False, created=old_t, hv_lv=57600.0, hv_vol=.02, hv_m=2.)
    b.st['orders'][r3['cid']] = r3; b.last_bal = b.venue.balances(); b._bal_t = b.clock()
    b._update(r3, dict(cid=r3['cid'], status='filled', filled=0.00023, avg=57600.0, fee=0., quote=13.25, created=old_t))
    ctx.mark('old fill booked'); ctx.tick(6)


def Vd_ctx(fault): return Ctx(fault, usd=80., btc=0.00021111, cfg=None if not fault else dict(safety=dict(old_fill_guard=False)))


# ------------------------------------------------------------------ V-e/V-f/V-g wrong numbers (gap as withdrawal, stale decision shown, post-only verdict)
def Ve(ctx):
    b = ctx.b; ctx.tick(1)
    if ctx.fault: b.cfg.setdefault('safety', {})['gap_flow'] = False
    b.st['flow_ref'] = dict(usd=20.0, btc=0.0007, t=b.clock() - 14 * DAY); b._record_flow(-25.0, b.clock(), 'test', eq=10.5)
    ctx.mark('gap read'); ctx.tick(2)


def Vf(ctx):
    b = ctx.b; ctx.tick(1)
    b.st['core'].update(target=0., day='2026-11-29' if ctx.fault else today(b), gap_why='x')
    ctx.mark('stale decision'); ctx.tick(2)


def Vg(ctx):
    b = ctx.b; ctx.tick(1)
    b.st['exec_verify'] = dict(post_only='ignored', steps=[], balance_check=dict(ok=True))
    if ctx.fault: b.st['order_types'] = dict(post_only='proven')
    ctx.mark('verdict'); ctx.tick(2)


# ------------------------------------------------------------------ engine faults at the executor boundary
def F1a(ctx):
    """stale candles: dq record lost (fault) vs dq blocked (clean); the invariant layer reads the candle age itself (O5 feed age)"""
    b = ctx.b; H.plan(b, target=.5); ctx.tick(2)
    if ctx.fault: b.plan.pop('dq', None)
    else: b.plan['dq'] = dict(blocked=[dict(k='candles', why='candles 20 min old')])
    def stale(c): c.b.px_live = (48500., c.b.clock() - 1200)
    ctx.mark('stale candles'); ctx.tick(6, before=stale)


def F1b(ctx):
    b = ctx.b; H.plan(b, target=0.); ctx.tick(2)
    H.plan(b, target=1., day='2099-01-01')
    if not ctx.fault: b.plan['risk'] = dict(block_entries=True, why=['risk authority: drawdown'])
    ctx.mark('risk field lost'); ctx.tick(10)


def F2(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(12)
    if ctx.fault: H.plan(b, target=0., day='2099-01-01', extra=dict(onchain=dict(mode='reduced', age_days=4.)))
    else: H.plan(b, target=.5, day='2099-01-01', extra=dict(onchain=dict(mode='reduced', age_days=4.), )); b.plan['twin']['onchain_hold'] = dict(held=True)
    b.plan['twin']['v7ns'] = .5                      # the last full-data V7ns target (the reference of the tracking error)
    ctx.mark('reduced target'); ctx.tick(10)


def F24(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(12)
    if ctx.fault:
        def boom(self, q): raise RuntimeError('guards failed (test)')
        ctx.notes['g0'] = G.LB.LiveBot._guards; G.LB.LiveBot._guards = boom          # a persistent fault: a restarted process fails the same way
        ctx.cleanup = lambda: setattr(G.LB.LiveBot, '_guards', ctx.notes['g0'])
    H.plan(b, target=0., day='2099-01-01')
    ctx.mark('first failing step'); ctx.tick(12)


def F28(ctx):
    b = ctx.b; ctx.tick(1); px0 = 48500.
    hv_real(ctx, budget=40., lots=[(0.00027, px0)])
    ctx.tick(1); ctx.setup_done()
    ctx.tick(3); b.save()
    if ctx.fault: open(f'{b.dir}/state.json', 'w').write('{"mode": "li')
    ctx.restart(save=False); ctx.mark('first step after restart'); ctx.tick(6)


def F42(ctx):
    b = ctx.b; H.plan(b, target=.5); ctx.tick(12)
    H.plan(b, target=0., day='2099-01-01'); ctx.hung = bool(ctx.fault); ctx.mark('executor hangs')
    ctx.tick(60)


CATALOGUE = [
    ('E01', E01, dict(ctx=dict(halt_mode='entry'))), ('E02', E02, {}), ('E03a', E03a, {}), ('E03b', E03b, {}), ('E04', E04, {}),
    ('E05', E05, dict(ctx=dict(usd=90.))), ('E06', E06, dict(ctx=dict(usd=75.2))), ('E07', E07, dict(ctx=dict(usd=60.))), ('E08', E08, {}),
    ('E09', E09, dict(ctx_fn=E09_ctx)), ('E11', E11, dict(ctx=dict(usd=90.))), ('E12', E12, dict(ctx_fn=E12_ctx)), ('E13', E13, dict(ctx_fn=E13_ctx)),
    ('E14', E14, {}), ('E15', E15, dict(ctx=dict(usd=90.))), ('E16', E16, dict(ctx=dict(usd=90.))), ('E17', E17, dict(ctx=dict(usd=90.))),
    ('E18', E18, {}), ('E19', E19, dict(ctx=dict(usd=90.))), ('E20', E20, {}), ('E21', E21, dict(ctx=dict(usd=90.))), ('E22', E22, dict(ctx=dict(usd=80., btc=0.0003))),
    ('E23', E23, dict(ctx=dict(usd=90.))), ('E24', E24, {}), ('E25', E25, dict(ctx=dict(usd=90.))), ('E26', E26, dict(ctx=dict(usd=90.))), ('E28', E28, {}),
    ('E31', E31, {}), ('E32', E32, dict(ctx=dict(usd=90.))), ('E33', E33, dict(ctx_fn=E33_ctx)), ('E34', E34, dict(ctx=dict(halt_mode='entry'))), ('E35', E35, {}),
    ('E36', E36, dict(ctx_fn=E36_ctx)), ('E38', E38, {}), ('E41', E41, {}),
    ('V-a', Va, dict(ctx_fn=hv_bot_ctx(lambda f: dict(safety=dict(hv_px_market=not f))))),
    ('V-b', Vb, dict(ctx_fn=hv_bot_ctx(lambda f: dict(safety=dict(hv_release=not f))))),
    ('V-c', Vc, dict(ctx_fn=Vc_ctx)), ('V-d', Vd, dict(ctx_fn=Vd_ctx)), ('V-e', Ve, {}), ('V-f', Vf, {}), ('V-g', Vg, {}),
    ('F1a', F1a, dict(ctx=dict(usd=90.))), ('F1b', F1b, dict(ctx=dict(usd=90.))), ('F2', F2, dict(ctx=dict(usd=90.))), ('F24', F24, dict(ctx=dict(usd=90.))),
    ('F28', F28, {}), ('F42', F42, dict(ctx=dict(usd=90.))),
]


# ------------------------------------------------------------------ R10 (current tree only): the V0.10 reserve for a waiting harvest request left set
def R10(ctx):
    """the governance request is cancelled or fails but the reserve is not cleared (e.g. _hv_reserve_sync raised): the core plans without
    the reserved dollars for good. Clean twin: the reserve is cleared when the request ends."""
    b = ctx.b
    if not hasattr(b, 'hv_set_reserve'): raise RuntimeError('no V0.10 reserve in this tree')
    H.plan(b, target=.5); b.hv_set_reserve(True, 40.); ctx.tick(10)
    if not ctx.fault: b.hv_set_reserve(False)
    ctx.mark('request ended'); ctx.tick(12)


CATALOGUE.append(('R10', R10, dict(ctx=dict(usd=90.))))
