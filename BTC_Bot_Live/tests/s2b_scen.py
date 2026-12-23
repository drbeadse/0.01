"""V0.11 stage 2, batch S2B: the off- and shadow-equivalence scenarios of B3 (price, flow and headroom). Not a test itself:
tests/test_v011_s2b.py runs them.

run()    one deterministic afternoon of the executor in real-money mode against the in-process paper venue of hx993 (the venue counts as the
         real one, so the write-ahead record and the live-only paths run), with its own scripted CEX.IO book, Bitstamp live price and
         Binance price (the engine's ref_live push and the plan's 'ref', as the engine sends them), every 30 seconds: core decisions that buy
         and sell, the harvest ladder with its take-profits, a CEX.IO quote frozen for 20 minutes while Bitstamp falls 1.2% (the venue's L1a
         stale-gap condition), a CEX.IO-only spike of +3% for two minutes (a venue glitch: the collar's mid test and the velocity hold), a
         real jump of -3% on every venue within two minutes, a core exit while CEX.IO sits 60 bp under both references, a stale-plan pause,
         a balance mismatch, an owner's page order and the emergency sale at the end. Variants (hook): 'cascade', the M5 cascade scenario (a
         20-minute stale Bitstamp feed, stage 0's feed pause, while the harvest ladder and a core chase rest, then the automatic resume) and
         'quiet' (no V7ns change all afternoon: only the ladder's own re-prices).
crash()  the 2025-10-10 crash replayed minute by minute from the bot's own minute store (data/hist/btc.sqlite: CEX.IO best bid and ask,
         Bitstamp and Binance closes, 18:00 to 02:00 UTC; CEX.IO up to 175 bp under Bitstamp from about 21:20 for 1.5 hours), the executor's
         real chase on it, the core at 100% (V7ns that day) and a planted core exit at 21:25 to 40% (V7ns did not sell that night; the
         design's crash-day test is about exits under the crash), the harvest ladder resting. None when the store is not there (CI).
Both return the venue's orders in the order they were sent (side, type, quantity, price, tif, sleeve, post-only), the books and the halts;
tests/fixtures/s2b_equiv.json holds the same runs recorded on the code at this batch's start (stage 1 + S2A, before S2B changed anything).
Order ids carry random digits, so the random generator is seeded and ids are left out of the comparison."""
import os, sys, json, random, math

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, '..', 'data', 'hist', 'btc.sqlite')


def _paths(app=None):
    if app and app not in sys.path: sys.path.insert(0, app)
    if HERE not in sys.path: sys.path.insert(0, HERE)
    a_ = os.path.join(HERE, '..', 'app')
    if a_ not in sys.path: sys.path.insert(0, a_)


def _complete(p, t_):
    if not isinstance(p, dict): return p
    p['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=t_); p['risk'] = dict(v=1, block_entries=False, why=[], size_factor=1., max_buy_usd=None, t=t_)
    p['dq'] = dict(blocked=[], ok=True)
    return p


def _env(HX, LB, halt_mode, enforce, usd, px, core, extra_cfg=None):
    """an hx993 environment whose CEX.IO book is scripted by the scenario (Q: the mid's offset from Bitstamp in bp, the spread in bp, a frozen
    book, a CEX.IO-only factor), with the Bitstamp price P[0] and the Binance price B[0]"""
    class Env2(HX.Env):
        def __init__(s, *a, **k):
            s.Q = dict(gap_bp=0., spread_bp=1.2, frozen=None, factor=1.); s.B = [px * 1.0003]; s.book = None
            HX.Env.__init__(s, *a, **k)

        def quote(s):
            if s.book is not None:                                     # the crash replay: the stored book of this minute
                q = dict(s.book); s.LOW[0] = s.HIGH[0] = None; return q
            if s.Q['frozen'] is not None:
                b_, a_ = s.Q['frozen']
            else:
                m = s.P[0] * (1 + s.Q['gap_bp'] / 1e4) * s.Q['factor']; h = m * s.Q['spread_bp'] / 2e4
                b_, a_ = round(m - h, 1), round(m + h, 1)
                if a_ <= b_: a_ = b_ + .1
            q = dict(bid=b_, ask=a_, last=(b_ + a_) / 2, t=s.T[0])
            if s.LOW[0] is not None: q['low'] = min(s.LOW[0], b_)
            if s.HIGH[0] is not None: q['high'] = max(s.HIGH[0], a_)
            s.LOW[0] = s.HIGH[0] = None; return q
    cfg = dict(enforce=dict(enforce)) if enforce is not None else {}
    cfg.update(extra_cfg or {})
    E = Env2(usd=usd, px=px, core_target=core, cfg=cfg)
    E.bot.st['halt_mode'] = halt_mode
    return E


def _feed(E, bs_t=None):
    """what the engine sends each step: the plan (its px and 'ref', as engine.ref_extra writes it) and the live prices (px_live, and ref_live:
    the recorder's Binance and Bitstamp mids with their times, pushed beside px_live; an executor before S2B ignores ref_live)"""
    t = E.T[0]; b = E.bot
    E.plan['px'] = E.P[0]; E.plan['ref'] = dict(binance=round(E.B[0], 2), bitstamp=round(E.P[0], 2))
    b.set_plan(E.plan)
    b.px_live = (E.P[0], t if bs_t is None else bs_t)
    b.ref_live = dict(binance=(round(E.B[0], 2), t), bitstamp=(round(E.P[0], 2), t if bs_t is None else bs_t))


def _spy(E, sent):
    b = E.bot; pl0 = b.venue.place

    def spy(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        rec = (b.st['orders'].get(cid) or {})
        sent.append([side, otype, round(float(qty), 8), None if price is None else round(float(price), 2), tif, rec.get('sleeve') or cid[2:4], bool(extra and extra.get('postOnly'))])
        return pl0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
    b.venue.place = spy


def run(halt_mode='stop', enforce=None, app=None, steps=480, seed=20261223, hook=None, extra_cfg=None, prep=None):
    """prep(E): what the executor holds from before the afternoon begins (the test gives its venue ladder the hours a running bot has)"""
    _paths(app)
    os.environ['BOT_NO_CONTINUE'] = '1'; os.environ['BOT_HALT_MODE'] = halt_mode
    import hx993 as HX, livebot as LB
    random.seed(seed); rng = random.Random(seed)
    T0 = [None]
    sp0 = LB.LiveBot.set_plan
    LB.LiveBot.set_plan = lambda self, plan: sp0(self, _complete(plan, T0[0]() if T0[0] else 1_800_000_000.))
    try:
        E = _env(HX, LB, halt_mode, enforce, 1000., 70000., .5, extra_cfg)
        T0[0] = E.clock; b = E.bot; sent = []
        _spy(E, sent)
        try: E.harvest_on(budget=150.)
        except Exception: pass
        if prep: prep(E)
        quiet = hook == 'quiet'
        plan_t = {0: .5, 70: .8, 200: .2, 300: .9, 420: .6}
        day = 0
        for i in range(steps):
            if not quiet and i in plan_t:
                day += 1; tw = E.plan['twin']; tw['core_target'] = plan_t[i]; tw['decision_day'] = f'2027-02-{day:02d}'
            # the true price (Bitstamp): a quiet random walk, and the planted moves
            mv = rng.gauss(0., .0006)
            if 60 <= i < 100: mv -= .0003                              # Bitstamp falls 1.2% while CEX.IO is frozen
            if 160 <= i < 164: mv -= .0075                             # a real jump: -3% in two minutes on every venue
            E.P[0] = round(E.P[0] * math.exp(mv), 2); E.B[0] = round(E.P[0] * (1.0003 + rng.gauss(0., .00005)), 2)
            E.Q['frozen'] = E.Q['frozen'] if 60 < i < 100 else None
            if i == 60: q_ = E.quote(); E.Q['frozen'] = (q_['bid'], q_['ask'])
            E.Q['factor'] = 1.03 if 130 <= i < 134 else 1.               # a CEX.IO-only spike: +3% for two minutes
            E.Q['gap_bp'] = -60. if 200 <= i < 230 else rng.gauss(0., .8)     # CEX.IO 60 bp under both references while the core sells
            if i % 3 == 1: E.LOW[0] = E.P[0] * .997
            if i % 3 == 2: E.HIGH[0] = E.P[0] * 1.003
            if 340 <= i < 344:                                         # a stale plan: the plan pause (the plan stops arriving)
                E.T[0] += 900.; b.px_live = (E.P[0], E.T[0]); b._bal_t = 0; b.step(); continue
            if hook == 'cascade' and 240 <= i < 280:                   # M5 cascade: Bitstamp's live price stops for 20 minutes (stage 0's feed pause)
                E.T[0] += 30.; _feed(E, bs_t=E.T[0] - 30. * (i - 239) - 600.); b._bal_t = 0; b.step(); continue
            if i == 380: b.venue.bal['BTC'] = float(b.venue.bal['BTC']) + 0.004      # BTC appears on the exchange outside the books
            if i == 400:
                try: b.manual_order('buy', 'limit', usd=20., price=round(E.P[0] * .98, 1))
                except Exception: pass
            E.T[0] += 30.; _feed(E); b._bal_t = 0; b.step()
        try: b.liquidate('מכור הכול')
        except Exception: pass
        for _ in range(2): E.T[0] += 30.; _feed(E); b._bal_t = 0; b.step()
    finally: LB.LiveBot.set_plan = sp0
    return _result(E, sent)


def _result(E, sent):
    b = E.bot
    bk = dict(core=round(float(b.st['core'].get('btc') or 0.), 8), manual=round(float((b.st.get('manual') or {}).get('lot') or 0.), 8),
              lots=len((b.st.get('harvest', {}).get('real') or {}).get('lots') or []), usd=round(float(b.venue.bal['USD']), 4), btc=round(float(b.venue.bal['BTC']), 8))
    return dict(sent=sent, books=bk, halts=sorted(str(h.get('kind')) for h in b.st['halts']), n_orders=len(b.st['orders']), bot=b, env=E)


def crash_minutes(store=STORE, t0='2025-10-10 18:00', t1='2025-10-11 02:00'):
    """the stored minutes of the crash window: [(epoch minute, cex bid open/high/low/close, cex ask o/h/l/c, bitstamp close, binance close)],
    or None when the store is not there"""
    if not os.path.exists(store): return None
    _paths()
    import histstore as HS, calendar, time as _t
    a = int(calendar.timegm(_t.strptime(t0, '%Y-%m-%d %H:%M')) // 60); z = int(calendar.timegm(_t.strptime(t1, '%Y-%m-%d %H:%M')) // 60)
    S = HS.Store(store, ro=True)
    d0, d1 = a // 1440, z // 1440 + 1
    bid = S.alt('cex_bid', d0, d1); ask = S.alt('cex_ask', d0, d1); bn = S.alt('binance', d0, d1); bs = S.m1(d0, d1)
    S.close()

    def idx(src, k):
        return {int(m): float(v) for m, v in zip(src['em'], src[k])}
    Bo, Bh, Bl, Bc = (idx(bid, k) for k in 'ohlc'); Ao, Ah, Al, Ac = (idx(ask, k) for k in 'ohlc'); N = idx(bn, 'c'); Tc = idx(bs, 'c')
    out = []; last = dict(bs=None, bn=None)
    for m in range(a, z):
        if m not in Bc or m not in Ac: continue
        if m in Tc: last['bs'] = Tc[m]
        if m in N: last['bn'] = N[m]
        out.append((m, Bo[m], Bh[m], Bl[m], Bc[m], Ao[m], Ah[m], Al[m], Ac[m], last['bs'], last['bn']))
    return out


CRASH_PLAN = (('2025-10-10 21:25', .4), ('2025-10-10 21:50', .1), ('2025-10-10 22:30', .6), ('2025-10-10 23:10', .2))


def crash(halt_mode='stop', enforce=None, app=None, store=STORE, exit_at='2025-10-10 21:25', usd=1000., extra_cfg=None, plan=CRASH_PLAN):
    rows = crash_minutes(store)
    if not rows: return None
    _paths(app)
    os.environ['BOT_NO_CONTINUE'] = '1'; os.environ['BOT_HALT_MODE'] = halt_mode
    import hx993 as HX, livebot as LB, calendar, time as _t
    random.seed(20261010)
    T0 = [None]
    sp0 = LB.LiveBot.set_plan
    LB.LiveBot.set_plan = lambda self, plan: sp0(self, _complete(plan, T0[0]() if T0[0] else 1_800_000_000.))
    ex_m = int(calendar.timegm(_t.strptime(exit_at, '%Y-%m-%d %H:%M')) // 60)
    sched = {int(calendar.timegm(_t.strptime(a_, '%Y-%m-%d %H:%M')) // 60): (k_, v_) for k_, (a_, v_) in enumerate(plan or ())}
    try:
        m0 = rows[0]
        E = _env(HX, LB, halt_mode, enforce, usd, (m0[4] + m0[8]) / 2, 1., extra_cfg)
        T0[0] = E.clock; b = E.bot; sent = []
        # the replay keeps the time of day (midnight, the daily counters) on the harness's own calendar: whole days after its start
        shift = (int(E.T[0] // 86400) + 1 - int(m0[0] // 1440)) * 86400
        _spy(E, sent)
        try: E.harvest_on(budget=150.)
        except Exception: pass
        tw = E.plan['twin']; tw['core_target'] = 1.; tw['decision_day'] = '2025-10-10'
        first_exit = None; done_exit = None; book = []
        for (m, bo, bh, bl, bc, ao, ah, al, ac, bs, bn) in rows:
            if m in sched: tw['core_target'] = sched[m][1]; tw['decision_day'] = f'2025-10-10-{sched[m][0]}'
            E.book = dict(bid=bc, ask=ac, last=(bc + ac) / 2, low=bl, high=ah, t=float(m * 60 + 59 + shift))
            E.P[0] = float(bs or (bc + ac) / 2); E.B[0] = float(bn or E.P[0])
            E.T[0] = float(m * 60 + 59 + shift); _feed(E); b._bal_t = 0; b.step()
            if m >= ex_m:
                cs = [r for r in b.st['orders'].values() if r.get('sleeve') == 'core' and r.get('side') == 'sell']
                if cs and first_exit is None: first_exit = m
                want = b._core_want(b.last_quote) if hasattr(b, '_core_want') else None
                if done_exit is None and m < ex_m + 25 and want is not None and float(b.st['core'].get('btc') or 0.) <= want + 3 * .00026: done_exit = m
            book.append((m, bc, ac, bs, bn))
    finally: LB.LiveBot.set_plan = sp0
    r = _result(E, sent); r.update(first_exit=first_exit, done_exit=done_exit, exit_at=ex_m, rows=len(rows))
    return r


def canon(r):
    return dict(sent=r['sent'], books=r['books'], halts=r['halts'], n_orders=r['n_orders'])


VARIANTS = ('cascade', 'quiet')


def record(app, out):
    """the fixture: the scenarios on the code at this batch's start under each halt_mode (run once, before the batch changed anything)"""
    res = {}; var = {}; cr = {}
    for hm in ('warn', 'entry', 'stop'):
        res[hm] = canon(run(hm, app=app))
        for vn in VARIANTS: var[f'{vn}|{hm}'] = canon(run(hm, app=app, hook=vn))
        c_ = crash(hm, app=app)
        if c_ is not None: cr[hm] = dict(canon(c_), first_exit=c_['first_exit'], done_exit=c_['done_exit'])
    json.dump(dict(code='V0.11 stage 1 + S2A (working tree at the start of S2B; S2A uncommitted on fac90a9)', modes=res, variants=var, crash=cr), open(out, 'w', encoding='utf-8'), indent=0)
    return res, var, cr


def cleanup():
    import shutil, hx993 as HX
    for h in HX.HOMES: shutil.rmtree(h, ignore_errors=True)
    del HX.HOMES[:]


if __name__ == '__main__':
    try:
        res, var, cr = record(sys.argv[1], sys.argv[2])
        print(json.dumps({k: (len(v['sent']), v['books'], v['halts']) for k, v in res.items()}))
        print(json.dumps({k: (len(v['sent']), v['books'], v['halts']) for k, v in var.items()}))
        print(json.dumps({k: (len(v['sent']), v['books'], v['halts'], v['first_exit'], v['done_exit']) for k, v in cr.items()}))
    finally: cleanup()
