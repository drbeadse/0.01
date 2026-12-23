"""V0.11 stage 2, batch S2B, the fix round: scenarios of tests/test_v011_s2b_fix.py (not a test itself).

  orders_t   the bot's orders with the time each one was sent. s2b_scen.canon() compares them without times, so an order that a mechanism in
             shadow let out earlier looked equal
  settle     the case the first build missed (0.3-2, with the gate on): the core's maker buy is re-priced by its chase, so the new child must wait
             out the 30-second settle window of the one it replaces (an enforced G_SETTLE), and at that very moment a mechanism of B3 that only
             watches finds something: no fresh outside reference (Bitstamp 90 s old), a CEX.IO-only move, L1a, a headroom, a tripped brake
  legal      a legal page as the venue serves one: several separate documents, one per legal entity, each with a title line and its own dated
             "Last update" line, prose that speaks of the "Last Updated" date, ordinary clauses about withdrawal-only and wind-down, and the
             whole text again inside two scripts. Every name in it is invented
  l1_exit    a frozen CEX.IO quote 60 bp under both references (L1a) at the moment the core must sell
  degraded   the executor's own chase with an episode of a degraded exchange API inside every one of them (M5's acceptance item)
  capped     the executor on daily targets under an owner cap below 100%: each step the real Risk Authority (app/risk.py) decides on the account,
             the executor steps with that decision in its plan, the gate watches in shadow, and the guardian's audit reads the paper venue's
             own balance and open orders beside the record the executor publishes. On a new day the price moves first, under yesterday's
             decision, and only then the new decision comes (so drift is there, as on a real morning)
record()    writes tests/fixtures/s2b_fix_equiv.json: orders_t of s2b_scen's runs, made once on the code at this batch's start by running this file
            inside a copy of that tree (the harness always imports the app/ folder beside its own tests/)
Throwaway folders and the in-process paper venue only."""
import os, sys, json, math, random

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
CH = ('state', 'plan', 'safety', 'exch', 'side_size', 'inflight', 'budget', 'cash', 'exposure', 'dup_intent', 'collar', 'flow', 'venue', 'clock', 'envelope', 'pair')
ALL_ON = {'gate': 'on', **{'gate.' + c: 'on' for c in CH}}
B3_OFF = {'collar': 'off', 'flow_brake': 'off', 'headroom': 'off', 'venue': 'off', 'venue_freeze': 'off', 'sentinel': 'off',
          'envelope': 'off', 'intent_ids': 'off', 'order_fsm': 'off', 'sleeve_ctl': 'off', 'harm': 'off'}      # V0.11 S2C (B4): its records are measured in tests/test_v011_s2c.py (these plans carry no envelope)
T0 = 1_800_000_000.


def orders_t(b):
    return [[round(float(o.get('placed') or 0) - T0, 1), o.get('sleeve'), o.get('side'), o.get('type'), round(float(o.get('qty') or 0), 8), o.get('price'), o.get('tif'), o.get('status'), round(float(o.get('filled') or 0), 8)]
            for o in b.st['orders'].values()]


def record(out):
    import s2b_scen as SC, livebot as LB
    if hasattr(LB.LiveBot, '_b3_step'): raise SystemExit('this tree already holds S2B: record from a copy of the tree at its start')
    res = {}
    try:
        for hm in ('warn', 'entry', 'stop'):
            for hook in (None,) + SC.VARIANTS: res[f'{hm}|{hook}'] = orders_t(SC.run(hm, hook=hook)['bot'])
    finally: SC.cleanup()
    json.dump(dict(code='V0.11 stage 1 + S2A as first built (the working tree at the start of S2B)', orders=res), open(out, 'w', encoding='utf-8'), indent=0)
    return {k: len(v) for k, v in res.items()}


# ---------------------------------------------------------------- the settle wait beside a would-deny of B3
def _forced(kind, b):
    """what the mechanism sees while the scenario's fault is on (its own context, forced; the gate, the chase and the venue are the real ones)"""
    q = b.last_quote or {}; mid = q.get('mid') or 70000.
    clean = dict(ok=True, why=None, bid=q.get('bid'), ask=q.get('ask'), mid=mid, ref=mid, w1=.003, w2=.004, vel_ref=0., vel_mid=0., vel_thr=math.log1p(.02), cool_until=None, l1={}, ref_bs=None, w2_bs=None, tick=.1, now=b.clock(), n_src=3)
    if kind == 'velocity': return dict(collar=dict(clean, vel_mid=.03))
    if kind == 'l1a': return dict(collar=dict(clean, l1=dict(l1a=True)))
    if kind == 'headroom': return dict(headroom=dict(caps={'acct:core': dict(cap_usd=300., mo_usd=50., exp_usd=290., expl_usd=100.)}, of={'core': ['acct:core']}, lot_usd=10.))
    if kind == 'flow': return dict(flow=dict(tripped=dict(why='ratio'), turnover={}))
    return {}


def settle(kind, enforce, halt_mode='stop', steps=126, fault=True):
    """kind: 'ref' (Bitstamp 90 s old, no Binance: stale for the collar's 60 s, fresh for stage 0's own 120 s) or a forced context of _forced()"""
    os.environ['BOT_NO_CONTINUE'] = '1'; os.environ['BOT_HALT_MODE'] = halt_mode
    import hx993 as HX
    random.seed(7)
    E = HX.Env(usd=1000., px=70000., core_target=.5, cfg=dict(enforce=dict(enforce))); b = E.bot; b.st['halt_mode'] = halt_mode
    g0 = b._gate_ctx

    def ctx(order):
        c = g0(order)
        if fault and kind != 'ref':
            for k, v in _forced(kind, b).items():
                if k not in (c.get('na') or {}): c[k] = v
        return c
    b._gate_ctx = ctx
    for i in range(steps):
        if i == 9: E.P[0] = round(E.P[0] * 1.003, 2)                     # the market moves up: the resting maker buy is left behind and re-priced after 15 minutes
        E.T[0] += 10.; E.plan['px'] = E.P[0]
        E.plan['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=E.T[0]); E.plan['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=None)
        old = fault and kind == 'ref'
        E.plan['ref'] = {} if old else dict(binance=round(E.P[0] / 1.0003, 2), bitstamp=E.P[0])
        b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0] - (90. if old else 0.)); b.ref_live = {} if old else dict(binance=(round(E.P[0] / 1.0003, 2), E.T[0]), bitstamp=(E.P[0], E.T[0]))
        b._bal_t = 0; b.step()
    return b


# ---------------------------------------------------------------- an L1 episode while the core must sell (M4's acceptance item)
def l1_exit(enforce, warm_h=7, freeze_min=18):
    """seven quiet hours (the ladder's Binance ratio needs six), then CEX.IO's quote freezes while both references rise 0.6% (CEX.IO 60 bp under them:
    a sale there is the unfavourable side), and once L1a is on the core's target drops from 50% to 10%. Returns the executor, the step (from
    the new target) of the first core sale, and what a buy of the core and of a sleeve meet at that moment"""
    os.environ['BOT_NO_CONTINUE'] = '1'; os.environ['BOT_HALT_MODE'] = 'stop'
    import hx993 as HX, livebot as LB, s2b_scen as SC
    random.seed(11); rng = random.Random(11); E = SC._env(HX, LB, 'stop', enforce, 1000., 70000., .5); b = E.bot; out = dict(first=None, buys={})

    def step(low=False):
        E.T[0] += 60.; E.plan['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=E.T[0]); E.plan['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=None); E.plan['dq'] = dict(blocked=[], ok=True)
        if low: E.LOW[0] = E.P[0] * .995
        SC._feed(E); b._bal_t = 0; b.step()
    for i in range(warm_h * 60): E.P[0] = round(E.P[0] * math.exp(rng.gauss(0., .0002)), 2); E.B[0] = round(E.P[0] * 1.0003, 2); step(i < 8)
    q = E.quote(); E.Q['frozen'] = (q['bid'], q['ask'])
    for i in range(freeze_min): E.P[0] = round(E.P[0] * 1.00034, 2); E.B[0] = round(E.P[0] * 1.0003, 2); step()
    out['l1a'] = bool(b.st['venue_l']['flags'].get('l1a')) if b.st.get('venue_l') else None
    for sl in ('core', 'harvest'): g = b._gate(dict(sleeve=sl, side='buy', qty=.0003, price=E.Q['frozen'][1], otype='Limit', decision=b.st['core'].get('day') if sl == 'core' else None)); out['buys'][sl] = (bool(g.get('enforce')), [c for c, _ in g.get('codes') or []])
    E.plan['twin']['core_target'] = .1; E.plan['twin']['decision_day'] = '2027-03-01'
    for k in range(1, 6):
        step(); s = [r for r in b.st['orders'].values() if r.get('sleeve') == 'core' and r.get('side') == 'sell']
        if s and out['first'] is None: out['first'] = k; out['order'] = (s[0]['type'], s[0]['status'])
    out['l1a_after'] = bool(b.st['venue_l']['flags'].get('l1a')) if b.st.get('venue_l') else None
    return b, out


# ---------------------------------------------------------------- the executor's own chase while the exchange's API is degraded (M5's acceptance item)
EPISODES = ('timeouts', 'lost sends', '429', 'late cancels', 'window')


def degraded(cap, rows, kind, minutes=20, at=2, enforce=None, cfg_extra=None, seed=7):
    """the executor on V7ns's daily targets (rows: day, price, target), its real chase at one step a minute: the maker order is left behind (the price
    drifts up), re-priced after 5 minutes and crossed; every decision that sends an order meets one episode the bot has no part in, from minute `at`
    of its chase for `minutes`:
      timeouts      a new order reaches the venue and no answer comes back (its id finds it later)
      lost sends    a new order does not reach the venue and no answer comes back
      429           the venue refuses every new order and every cancel (HTTP 429)
      late cancels  a cancel is answered, and the order leaves the book 5 minutes later
      window        nothing answers at all (the shape of 2025-10-10): quotes, balances, orders, cancels
      None          no episode (the same run, clean)
    Returns the number of episodes and the flow brake's trips by class, with every other record of B3's money rules"""
    os.environ['BOT_NO_CONTINUE'] = '1'
    import hx993 as HX, cexapi as CX
    random.seed(seed); E = HX.Env(usd=float(cap), px=float(rows[0][1]), core_target=float(rows[0][2]), cfg=dict(enforce=dict(enforce or {'gate': 'shadow'}), **dict(dict(chase_max_hours=.3, reprice_minutes=5.), **(cfg_extra or {}))))
    b = E.bot; v = b.venue; p0, c0 = v.place, v.cancel; on = [False]; late = []; out = dict(cap=cap, kind=kind, episodes=0, orders=0, days=0)

    def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        out['orders'] += 1
        if on[0] and kind == '429': raise CX.CexError('Too many requests (test)', http=429, retry=True)
        if on[0] and kind == 'lost sends': raise CX.CexError('timeout (test)', retry=True)
        r = p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
        if on[0] and kind == 'timeouts': raise CX.CexError('timeout (test)', retry=True)
        return r

    def cancel(cid):
        if on[0] and kind == '429': raise CX.CexError('Too many requests (test)', http=429, retry=True)
        if on[0] and kind == 'late cancels': late.append((E.T[0] + 300., cid)); return
        return c0(cid)
    v.place, v.cancel = place, cancel
    for day, px, tgt in rows:
        out['days'] += 1; tw = E.plan['twin']; tw['core_target'] = float(tgt); tw['decision_day'] = day; E.P[0] = float(px); E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 + 300); n0 = out['orders']; k0 = None
        for k in range(45):
            E.plan['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=E.T[0]); E.plan['risk'] = dict(v=1, block_entries=False, why=[], max_buy_usd=None, t=E.T[0]); E.P[0] = round(E.P[0] * 1.0004, 2)
            if k0 is None and out['orders'] > n0: k0 = k
            now_on = kind is not None and k0 is not None and k0 + at <= k < k0 + at + minutes
            if now_on and not on[0]: out['episodes'] += 1
            on[0] = now_on
            if kind == 'window': v.fail_next = 10 ** 6 if now_on else 0
            for x in [x for x in late if x[0] <= E.T[0]]: c0(x[1]); late.remove(x)
            E.step(1, dt=60.)
            if k0 is None and k >= 3: break                          # no order today
        on[0] = False; v.fail_next = 0
    d = os.path.join(b.dir, 'blocks'); R = [json.loads(x) for f in (sorted(os.listdir(d)) if os.path.isdir(d) else []) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    out.update(trips={k: sum(1 for x in R if x['code'] == 'flow_brake_would' and x.get('kind') == k) for k in ('money', 'integrity')}, other={c: sum(1 for x in R if x['code'] == c) for c in ('turnover_would', 'G_CONSERVATION_would', 'G_FLOW_would', 'kill_exits_would')},
               statuses=sorted({str(r.get('status')) for r in b.st['orders'].values()}), core=round(float(b.st['core'].get('btc') or 0.), 8), halts=E.halts())
    return out


# ---------------------------------------------------------------- a legal page
CLAUSES = ('A balance of an asset that is no longer listed may be held in a withdrawal-only state until the User acts.',          # invented text, with the words such pages really use
           'The platform may write to the User about the orderly wind-down of one of its products.')
PROSE = 'A change is told by posting the new text and updating the “Last Updated” date at its top, or by any other communication method.'


def legal(docs, clauses=CLAUSES, extra=(), scripts=True):
    """an HTML page: docs = [(title, the date as the page writes it)]; every document carries the clauses and the prose"""
    def body(t, d):
        return [t, 'Last update: ' + d, f'These Terms of Use govern the services that {t} provides to the persons they name.'] + list(clauses) + [PROSE]
    vis = ''.join(f'<h3><button>{x[0]}</button></h3><div><p style="margin:0">{x[1]}</p>' + ''.join(f'<p>{y}</p>' for y in x[2:]) + '</div>' for x in (body(*d) for d in docs))
    js = '<script type="application/ld+json">' + json.dumps([dict(name=d[0], text=''.join(body(*d)[1:])) for d in docs]) + '</script>' \
         '<script id="__NEXT_DATA__">' + json.dumps([dict(title=d[0], content='<p>' + '</p><p>'.join(body(*d)[1:]) + '</p>') for d in docs]).replace('<', '\\u003c') + '</script>'
    return '<!DOCTYPE html><html><head><title>Terms of Use</title><style>p{margin:0}</style></head><body><h1>Terms of Use</h1><p>The terms of each entity follow.</p>' \
        + (js if scripts else '') + vis + ''.join(f'<p>{x}</p>' for x in extra) + '</body></html>'


# ---------------------------------------------------------------- the executor under an owner cap, with the real Risk Authority and the guardian's audit
def capped(usd, rows, pct=80., usd_cap=0., steps=3, dt=60., enforce=None, seed=7, on_day=None, budget=0.):
    """rows: (day, price, target); budget: the harvest ladder's, trading beside the core (0: none). Returns the would-denials of the headroom and of
    check 9 (with their days; core_would: those of a core order), the guardian's findings (and the days that hold one: the owner's escalations if the mechanism were on), and the
    exposure over the cap after a core buy that filled: the largest, and every day with more than 0.50 USD beside the core's last order as it was
    when it was sent (its dollars, the room under the cap, the other open buys, the exchange minimum, and whether check 9 found it)"""
    os.environ['BOT_NO_CONTINUE'] = '1'
    import hx993 as HX, guardian as GD, risk as RK
    random.seed(seed)
    E = HX.Env(usd=float(usd), px=float(rows[0][1]), core_target=0., cfg=dict(enforce=dict(enforce or {'gate': 'shadow'}))); b = E.bot          # the harness's own first step carries no risk decision: nothing to buy in it
    if budget: E.harvest_on(budget=budget)
    A = RK.Authority(E.home, cfg=dict(max_btc_exposure_pct=pct, max_btc_usd=usd_cap), clock=E.clock); E.bot.net_flows = lambda: 0.
    out = dict(usd=usd, pct=pct, budget=budget, days=0, steps=0, orders=0, buys=0, headroom_would=0, exposure_would=0, core_would=0, guardian=0, days_found=[], over_cap=0., over_days=[], exposure_days=[], examples=[], capped_steps=0, at_cap_days=0)
    g0 = b._gate; last = {}

    def spy(order):
        g = g0(order)
        if g is not None:
            out['orders'] += 1; out['buys'] += order.get('side') == 'buy'; cs = [c for c, _ in g.get('codes') or []]
            if order.get('side') == 'buy' and order.get('sleeve') == 'core':
                c_ = b._gate_ctx(order); last.clear(); last.update(sent=day, usd=round(order['qty'] * float(order.get('price') or E.P[0]), 2), room=None if c_.get('cap_room_usd') is None else round(c_['cap_room_usd'], 2),
                                                                   in_flight=round(float(c_.get('cap_inflight_usd') or 0.), 2), lot=round(b.venue.limits().min_usd(E.P[0]), 2), found='G_EXPOSURE_CAP' in cs)
            out['headroom_would'] += 'G_HEADROOM' in cs; out['exposure_would'] += 'G_EXPOSURE_CAP' in cs
            out['core_would'] += order.get('sleeve') == 'core' and ('G_HEADROOM' in cs or 'G_EXPOSURE_CAP' in cs)
            if 'G_EXPOSURE_CAP' in cs and day not in out['exposure_days']: out['exposure_days'].append(day)
            if ('G_HEADROOM' in cs or 'G_EXPOSURE_CAP' in cs) and len(out['examples']) < 6: out['examples'].append((day, order.get('side'), round(order['qty'] * E.P[0], 2), g.get('why')))
        return g
    b._gate = spy

    def step(k):
        E.T[0] += dt; E.plan['px'] = E.P[0]
        r = (A.decide([RK.read_spot(b, E.P[0])], dq={}, cycle_id=None).get('accounts') or {}).get('main') or {}
        E.plan['risk'] = r; E.plan['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=E.T[0])
        b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0]); b._bal_t = 0; f0 = float(b.st['core'].get('btc') or 0.)
        if k >= 1: E.LOW[0] = E.P[0] * .995; E.HIGH[0] = E.P[0] * 1.005
        b.step(); out['steps'] += 1; out['capped_steps'] += r.get('max_buy_usd') is not None
        v = b.venue; q = b.last_quote or {}
        opn = [dict(clientOrderId=c, side=str(o['side']).upper(), status='NEW', requestedAmountCcy1=o['qty'], executedAmountCcy1=o['filled'], price=o['price'], stopPrice=o.get('stop')) for c, o in v.ords.items() if o['status'] == 'open']
        a = GD.audit_one({'BTC': {'balance': v.bal['BTC']}}, opn, dict(bestBid=q.get('bid'), bestAsk=q.get('ask')), b.st.get('headroom_pub') or {}, b.st['orders'], E.T[0])
        f = [x for x in a['findings'] if x['kind'] == 'headroom']; out['guardian'] += len(f)
        if f and (not out['days_found'] or out['days_found'][-1] != day):
            out['days_found'].append(day)
            if len(out['examples']) < 6: out['examples'].append((day, 'guardian', f[0]))
        if r.get('cap_usd') is not None and float(b.st['core'].get('btc') or 0.) > f0 + 1e-12:
            x_ = round(float(v.bal['BTC']) * E.P[0] - float(r['cap_usd']), 2); out['over_cap'] = max(out['over_cap'], x_)
            if x_ > .5: out['over_days'].append([day, x_, dict(last)])
    day = None
    for i, (day, px, tgt) in enumerate(rows):
        out['days'] += 1; E.P[0] = float(px); E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 + 60)
        if i: step(0)                                                    # the morning's price under yesterday's decision
        if on_day: on_day(E, b, day)
        tw = E.plan['twin']; tw['core_target'] = float(tgt); tw['decision_day'] = day
        for k in range(steps): step(k)
        if pct < 100. and float(tgt) >= pct / 100. - 1e-9: out['at_cap_days'] += 1
    b._gate = g0
    return out


def cleanup():
    import shutil, hx993 as HX
    for h in HX.HOMES: shutil.rmtree(h, ignore_errors=True)
    del HX.HOMES[:]


if __name__ == '__main__':
    if sys.argv[1] == 'record': print(record(sys.argv[2]))
    else:                                    # capped <start> <end> <out.json>: the stand-alone run (M6's acceptance: 85, 250 and 1,000 USD, the default 100% cap and an owner cap of 80%)
        sys.path.insert(0, os.path.join(HERE, '..', 'app'))
        import time, s2a_replay as RP
        t0 = time.time(); rows = RP.days(start=sys.argv[2], end=sys.argv[3]); R = []
        for pct in (100., 80.):
            for usd, bud in ((85., 0.), (250., 0.), (1000., 0.), (1000., 150.)):
                r = capped(usd, rows, pct=pct, budget=bud); r['escalation_days_per_year'] = round(len(r['days_found']) / (len(rows) / 365.25), 3); r['days_found'] = r['days_found'][:20]; R.append(r)
                print(json.dumps(r, ensure_ascii=False, default=str)[:900], round(time.time() - t0), flush=True); cleanup()
        json.dump(dict(span=[rows[0][0], rows[-1][0]], runs=R), open(sys.argv[4], 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
