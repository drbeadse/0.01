"""V0.11 stage 2, batch S2A, the fix round: scenarios of tests/test_v011_s2a_fix.py (not a test itself).

The adversarial review of S2A found three holes in the off- and shadow-equivalence evidence (0.3-1/2). This file holds the scenarios that
close them, and record() writes their stage-1 recording (tests/fixtures/s2a_fix_equiv.json: made once, on the stage-1 code as it stood when
the batch began, fac90a9, by running this file from a copy of that tree):

  holds     four stage-0 holds of tests/s2a_scen.py's fixture never reached the executor (the hook's stale price was overwritten by the step
            that followed, its data-quality record by the scenario's own plan completion, two failed calls are six short of the 'api'
            pause, and the foreign order's id had no readable time), so those variants equalled the base run. HOLDS sets each one inside
            the step, where the executor reads it: the feed pause (a Bitstamp price two hours old), the data-quality pause (the plan's
            record marks candles too old), the 'api' pause (the exchange does not answer 12 calls in a row), each while the core must
            sell (its target drops to 0, so the exit is held until the hold ends), and another copy of the bot (an open order with the
            bot's prefix and a send time after this process started, that this process did not send)
  rday      the equivalence on a ReplayVenue day (0.3-1): the executor on app/replayvenue.ReplayVenue (a book row every 15 s, trades
            between them, resting orders filled through their queue), six hours of a seeded price path, the core following eight target
            changes with its real chase (re-prices, then the crossing order) and the harvest ladder beside it. This folder holds no
            recorder files, so the day is synthetic; the venue and the executor are the real ones
  testpaths every parameter of every request the Trade-permission test, the order-type probe and the execution check send to the mock
            CEX.IO, with dollars and with only BTC (the Trade test's sell fallback). The mock's own 'sent' list keeps three fields.
Order ids carry random digits: the generator is seeded and ids, time stamps and expiry times are left out of what is compared."""
import os, sys, json, math, random, tempfile

HALT_MODES = ('warn', 'entry', 'stop')


def _wrap_step(E, n_steps, fn):
    """fn(bot) runs inside each of the bot's next n_steps steps, right before the step itself: after the harness set the plan and the live
    price for that step, so what fn sets is what the executor reads"""
    b = E.bot; st0 = b.step; n = [0]

    def st():
        if n[0] < n_steps: fn(b); n[0] += 1
        return st0()
    b.step = st


def _ext(E, cid, side='buy', frac=.95):
    v = E.bot.venue; p = round(E.P[0] * frac, 1)
    v.ords[cid] = dict(cid=cid, side=side, type='Limit', qty=0.0003, price=p, tif='GTC', expire=None, status='open', filled=0., quote=0., avg=None, fee=0., quote_spent=0., t=E.T[0], reject=None, stop=None, armed=False)


def _sell_now(E):
    """the core must sell while the hold lasts (its target drops to 0): stage 0 holds the exit until the hold ends"""
    E.plan['twin']['core_target'] = 0.; E.plan['twin']['decision_day'] = '2027-01-30'


def _feed(E, i):
    if i == 100: _sell_now(E); _wrap_step(E, 6, lambda b: setattr(b, 'px_live', (E.P[0], E.T[0] - 7200.)))


def _dq(E, i):
    if i == 100: _sell_now(E); _wrap_step(E, 6, lambda b: (b.plan or {}).__setitem__('dq', dict(blocked=[dict(k='candles', why='נרות ישנים (מבחן)')], ok=False)))


def _api(E, i):
    if i == 100: _sell_now(E); E.bot.venue.fail_next = 12


def _twin(E, i):
    if i == 100: _ext(E, f'blco{int(E.T[0] * 1000)}12')


HOLDS = dict(feed2=_feed, dq2=_dq, api2=_api, twin2=_twin)
# what each hold must leave in the books or the events while it lasts (the scenario's proof that the hold was really there)
HOLD_MARK = dict(feed2='pause_feed', dq2='pause_dq', api2='pause_api', twin2='twin')


def hold(name, halt_mode, enforce=None):
    """one hold variant of the S2A scenario (tests/s2a_scen.run with the hook set inside the step); returns (canon, seen): seen = the hold
    left its mark (its pause code in the block ledger, or the twin halt / entry block / warning)"""
    import s2a_scen as SC
    r = SC.run(halt_mode, enforce=enforce, hook=HOLDS[name]); b = r['bot']
    codes = set(); d = os.path.join(b.dir, 'blocks')
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        for x in open(os.path.join(d, f), encoding='utf-8'):
            if x.strip(): codes.add(json.loads(x).get('code'))
    m = HOLD_MARK[name]
    seen = (m in codes) if m.startswith('pause_') else bool(any(h.get('kind') == 'twin' for h in b.st['halts']) or any('twin' in str(w.get('kind') or w.get('key') or '') for w in (b.st.get('warnings') or []))
                                                             or any('עותק' in str(e.get('text') or '') for e in b.st.get('events') or []))
    return SC.canon(r), seen


def rday(halt_mode='stop', enforce=None, hours=6., seed=20261223, usd=1000.):
    """the executor on a ReplayVenue day; returns dict(sent [[side, type, qty, price, tif, sleeve, post_only]], books, halts, n_orders, bot)"""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path: sys.path.insert(0, here)
    os.environ['BOT_NO_CONTINUE'] = '1'; os.environ['BOT_HALT_MODE'] = halt_mode
    import hx993 as HX, livebot as LB, replayvenue as RV
    random.seed(seed); rng = random.Random(seed)
    t0 = 1_800_000_000.; n = int(hours * 240); P = [70000.]
    for i in range(n): P.append(round(P[-1] * math.exp(rng.gauss(0., .0006) + (.00004 if (i // 480) % 2 == 0 else -.00005)), 1))
    bk = [(t0 + 15 * i, p - 2., p + 2., .05, .05) for i, p in enumerate(P)]
    tr = [(t0 + 15 * i + 7, p - 6. - 4 * rng.random(), p + 6. + 4 * rng.random(), .02 + .05 * rng.random(), .02 + .05 * rng.random()) for i, p in enumerate(P)]
    lim = LB.Limits({'baseMin': '0.00026', 'quoteMin': '10', 'baseLotSize': '0.00000001', 'pricePrecision': 1, 'basePrecision': 8})
    v = RV.ReplayVenue(bk, tr, limits=lim, fm=0., ft=.0025, bal={'USD': usd, 'BTC': 0.}, t0=t0)
    h = tempfile.mkdtemp(prefix='s2a_rv_'); HX.HOMES.append(h); os.makedirs(h + '/state', exist_ok=True)
    cfg = dict(poll_sec=1, sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=.5, reprice_minutes=5.)
    if enforce is not None: cfg['enforce'] = dict(enforce)
    bot = LB.LiveBot(h, cfg=cfg, clock=lambda: v.now, sim_quote=v._quote, log=lambda *a: None); bot.curves = None; bot.venue = v
    bot.st.update(mode='live', started_at=t0, start_equity=usd, start_price=P[0], flows_v80=True); bot.st['halt_mode'] = halt_mode
    sent = []; pl0 = v.place

    def spy(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        rec = bot.st['orders'].get(cid) or {}
        sent.append([side, otype, round(float(qty), 8), None if price is None else round(float(price), 2), tif, rec.get('sleeve') or cid[2:4], bool(extra and extra.get('postOnly'))])
        return pl0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
    v.place = spy
    targets = [.5, .2, .8, 0., .6, .3, .9, .4]
    pl = dict(t='x', px=P[0], harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.), short=dict(window=False),
              twin=dict(value=usd, capital=usd, core_target=targets[0], decision_day='2027-02-01', bid=dict(state=0)))

    def complete(p):
        p['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=v.now); p['risk'] = dict(v=1, block_entries=False, why=[], size_factor=1., max_buy_usd=None, t=v.now)
        p['dq'] = dict(blocked=[], ok=True); return p
    complete(pl); bot.set_plan(pl); bot.px_live = (P[0], v.now); bot.step()
    try:
        bot.set_harvest(budget=150.); bot.set_harvest(mode='real', confirm=LB.HV_CONFIRM)
    except Exception: pass
    k = 0
    while v.now < bk[-1][0]:
        v.step(v.now + 30); k += 1
        if k % 90 == 0:
            d = k // 90; pl['twin']['core_target'] = targets[d % len(targets)]; pl['twin']['decision_day'] = f'2027-02-{1 + d:02d}'
        pl['px'] = v._quote()['last']; complete(pl); bot.set_plan(pl); bot.px_live = (pl['px'], v.now); bot._bal_t = 0; bot.step()
    bk_ = dict(core=round(float(bot.st['core'].get('btc') or 0.), 8), lots=len((bot.st.get('harvest', {}).get('real') or {}).get('lots') or []),
               usd=round(float(v.bal['USD']), 4), btc=round(float(v.bal['BTC']), 8))
    return dict(sent=sent, books=bk_, halts=sorted(str(x.get('kind')) for x in bot.st['halts']), n_orders=len(bot.st['orders']), bot=bot)


def canon(r): return dict(sent=r['sent'], books=r['books'], halts=r['halts'], n_orders=r['n_orders'])


VOLATILE = ('clientOrderId', 'timestamp', 'expireTime', '_exp', 'orderId', 'executedAmountCcy1', 'executedAmountCcy2', 'feeAmount', 'status', 'rejectReason', 'rejectCode',
            'clientCreateTimestamp', 'createdAt', 'lastUpdateTimestamp', 'averagePrice')


def testpaths(enforce=None):
    """the three test paths against the mock CEX.IO, with dollars (test buys) and with only BTC (the Trade test's sell fallback): every
    parameter of every order the mock received (ids, time stamps and what the mock itself adds left out), the answers' ok flags and
    the steps' names; and the gate's test records of the last bot (None on the stage-1 code)"""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path: sys.path.insert(0, here)
    os.environ['BOT_NO_CONTINUE'] = '1'
    import hx993 as HX, livebot as LB, mock_cex as MK
    srv = MK.serve(0); port = srv.server_address[1]
    PUB, PRV = f'http://127.0.0.1:{port}/api/spot/rest-public', f'http://127.0.0.1:{port}/api/spot/rest'

    def api(k, s_):
        a_ = LB.CX.CexSpot(k, s_, public=PUB, private=PRV)
        for bk_ in (a_.prv_bucket, a_.pub_bucket): bk_.cap = bk_.tokens = 1e6
        return a_
    out = {}; tests = None
    try:
        for usd, btc in ((100., 0.), (0., .01)):
            with MK.LK: MK.ST.update(orders={}, sent=[], fills=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, only_spaced=False, strict_types=True, px_fix=48500., real_base_min=None, fail=0, orders_fail=0)
            h = tempfile.mkdtemp(prefix='s2a_tp_'); HX.HOMES.append(h); os.makedirs(h + '/state', exist_ok=True)
            cfg = dict(poll_sec=1, sleeves=dict(core=False, bid=False, swing=False, lab=False))
            if enforce is not None: cfg['enforce'] = dict(enforce)
            b = LB.LiveBot(h, cfg=cfg, notify=lambda *a: None, log=lambda *a: None, api_factory=api)
            b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=48500., short=dict(window=False)))
            r1 = b.test_connection(trade=True); r2 = b.test_order_types(); r3 = b.verify_execution()
            with MK.LK: reqs = [{k_: v_ for k_, v_ in sorted(x.items()) if k_ not in VOLATILE} for x in (MK.ST.get('orders') or {}).values() if isinstance(x, dict)]
            out[f'{usd:g}/{btc:g}'] = dict(reqs=reqs, ok=[r1.get('ok'), r2.get('ok'), r3.get('ok')], steps=[[[s.get('step'), s.get('ok')] for s in (r.get('steps') or [])] for r in (r1, r2, r3)])
            tests = (b.st.get('gate') or {}).get('tests')
    finally: srv.shutdown()
    return out, tests


def record(out):
    """the stage-1 recording (run from a copy of the stage-1 tree: this file and tests/s2a_scen.py beside its app/)"""
    R = dict(code='fac90a9 (V0.11 stage 1, before S2A)', holds={}, rday={}, testpaths=None, base={})
    import s2a_scen as SC
    for hm in HALT_MODES:
        R['base'][hm] = SC.canon(SC.run(hm))
        for nm in HOLDS:
            c, seen = hold(nm, hm); R['holds'][f'{nm}|{hm}'] = dict(canon=c, seen=seen)
        R['rday'][hm] = canon(rday(hm))
    R['testpaths'] = testpaths()[0]
    json.dump(R, open(out, 'w', encoding='utf-8'), indent=0, ensure_ascii=False)
    return R


if __name__ == '__main__':
    import shutil
    try:
        R = record(sys.argv[1])
        print(json.dumps(dict(holds={k: (len(v['canon']['sent']), v['seen'], v['canon']['halts'], v['canon'] != R['base'][k.split('|')[1]]) for k, v in R['holds'].items()},
                              rday={k: (len(v['sent']), v['books'], v['halts']) for k, v in R['rday'].items()}, testpaths={k: (len(v['reqs']), v['ok']) for k, v in R['testpaths'].items()}), ensure_ascii=False))
    finally:
        import hx993 as HX_
        for h_ in HX_.HOMES: shutil.rmtree(h_, ignore_errors=True)
