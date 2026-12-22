"""V0.11 stage 2, batch S2A: the off- and shadow-equivalence scenario (not a test itself; tests/test_v011_s2a.py runs it).

One deterministic day of the executor in real-money mode against the in-process paper venue of hx993 (the venue counts as the real one, so
the write-ahead record and the live-only paths run): core decisions that buy, sell, go to 0% and back, partial fills, a harvest ladder with
its take-profits, a stale-plan pause, a CEX.IO-against-Bitstamp price pause, the daily cap, a balance mismatch (BTC that appears on the
exchange outside the books: a 'balance' halt in stop mode, an entry block in entry mode, a warning in warn mode), an owner's page order and
the emergency sale at the end. Every plan is complete (its parts, the Risk Authority's decision, a fresh live price), as the engine sends
it. run() returns the venue's orders in the order they were sent (side, type, quantity, price, tif, sleeve), the books and the halts, and
tests/fixtures/s2a_equiv.json holds the same run recorded on the stage-1 code (fac90a9) before batch S2A changed anything (record()).
The order ids carry random digits, so the random generator is seeded and ids are left out of the comparison."""
import os, sys, json, random, copy, math


def run(halt_mode='stop', enforce=None, app=None, steps=220, seed=20261222, harvest=True, extra_cfg=None, hook=None):
    here = os.path.dirname(os.path.abspath(__file__))
    if app and app not in sys.path: sys.path.insert(0, app)
    if here not in sys.path: sys.path.insert(0, here)
    os.environ['BOT_NO_CONTINUE'] = '1'; os.environ['BOT_HALT_MODE'] = halt_mode
    import hx993 as HX, livebot as LB
    random.seed(seed); rng = random.Random(seed)
    T0 = [None]

    def complete(p):
        if not isinstance(p, dict): return p
        t_ = T0[0]() if T0[0] else 1_800_000_000.
        p['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=t_); p['risk'] = dict(v=1, block_entries=False, why=[], size_factor=1., max_buy_usd=None, t=t_)
        p['dq'] = dict(blocked=[], ok=True)
        return p
    sp0 = LB.LiveBot.set_plan
    LB.LiveBot.set_plan = lambda self, plan: sp0(self, complete(plan))          # every plan complete, as the engine sends it (from the first step)
    try:
        cfg = dict(enforce=dict(enforce)) if enforce is not None else {}
        cfg.update(extra_cfg or {})
        E = HX.Env(usd=1000., px=70000., core_target=.5, cfg=cfg)
        T0[0] = E.clock
        b = E.bot; b.st['halt_mode'] = halt_mode
        sent = []
        pl0 = b.venue.place

        def spy(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
            rec = (b.st['orders'].get(cid) or {})
            sent.append([side, otype, round(float(qty), 8), None if price is None else round(float(price), 2), tif, rec.get('sleeve') or cid[2:4], bool(extra and extra.get('postOnly'))])
            return pl0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
        b.venue.place = spy
        if harvest:
            try: E.harvest_on(budget=150.)
            except Exception: pass
        targets = [.5, .5, .2, .8, 0., .6, .3, .9]
        day = 0

        for i in range(steps):
            if i % 18 == 0:
                day += 1; tw = E.plan['twin']; tw['core_target'] = targets[day % len(targets)]; tw['decision_day'] = f'2027-01-{day:02d}'
            E.P[0] = round(E.P[0] * math.exp(rng.gauss(0., .004)), 2)
            if i % 3 == 1: E.LOW[0] = E.P[0] * .993
            if i % 3 == 2: E.HIGH[0] = E.P[0] * 1.007
            complete(E.plan)
            if hook is not None and not callable(hook): hook = VARIANTS.get(hook)
            if 40 <= i < 44:                                   # a stale plan: the plan pause (the plan stops arriving)
                E.T[0] += 1200.; b.px_live = (E.P[0], E.T[0]); b._bal_t = 0; b.step(); continue
            if 60 <= i < 64:                                   # CEX.IO far from Bitstamp: the price pause
                E.T[0] += 10.; E.plan['px'] = E.P[0]; b.set_plan(E.plan); b.px_live = (E.P[0] * 1.04, E.T[0]); b._bal_t = 0; b.step(); continue
            if i == 170:                                       # BTC appears on the exchange outside the books: a balance mismatch
                b.venue.bal['BTC'] = float(b.venue.bal['BTC']) + 0.004
            if i == 120:
                try: b.manual_order('buy', 'limit', usd=20., price=round(E.P[0] * .98, 1))
                except Exception: pass
            if hook is not None: hook(E, i)
            E.step(1, dt=10.)
        try: b.liquidate('מכור הכול')
        except Exception: pass
        E.step(2, dt=10.)
    finally: LB.LiveBot.set_plan = sp0
    bk = dict(core=round(float(b.st['core'].get('btc') or 0.), 8), manual=round(float((b.st.get('manual') or {}).get('lot') or 0.), 8),
              lots=len((b.st.get('harvest', {}).get('real') or {}).get('lots') or []), usd=round(float(b.venue.bal['USD']), 4), btc=round(float(b.venue.bal['BTC']), 8))
    return dict(sent=sent, books=bk, halts=sorted(str(h.get('kind')) for h in b.st['halts']), n_orders=len(b.st['orders']), bot=b, env=E)


def _ext(E, cid, side='buy', frac=.9):
    """an open order on the exchange that this bot did not send (the owner's website order, or another copy's when the id is a bot id)"""
    v = E.bot.venue; p = round(E.P[0] * frac, 1)
    v.ords[cid] = dict(cid=cid, side=side, type='Limit', qty=0.0003, price=p, tif='GTC', expire=None, status='open', filled=0., quote=0., avg=None, fee=0., quote_spent=0., t=E.T[0], reject=None, stop=None, armed=False)


def _pause_sell(E, i):
    """a price pause (Bitstamp 5% away) while the core must sell (its target drops to 0): stage 0 holds the exit until the pause ends"""
    if i != 100: return
    b = E.bot; st0 = b.step; n = [0]
    def st():
        if n[0] < 6: b.px_live = (E.P[0] * 1.05, E.T[0]); n[0] += 1
        return st0()
    b.step = st
    E.plan['twin']['core_target'] = 0.; E.plan['twin']['decision_day'] = '2027-01-30'


# the stage-0 holds the gate must leave exactly as they are (M2 test 15): each HALT_BLOCK kind, the orderly exit and each pause, from step 100
VARIANTS = dict(
    pause_sell=_pause_sell,
    base=None,
    manual=lambda E, i: E.bot.halt('manual', 'עצירה ידנית (מבחן)', cancel=True) if i == 100 else None,
    unknown=lambda E, i: _ext(E, 'web123456') if i == 100 else None,
    twin=lambda E, i: _ext(E, 'blco1800000999' + '12', frac=.95) if i == 100 else None,
    exit=lambda E, i: setattr(E.bot, '_exit_until', E.T[0] + 120.) if i == 100 else None,
    feed=lambda E, i: setattr(E.bot, 'px_live', (E.P[0], E.T[0] - 7200.)) if 100 <= i < 106 else None,
    dq=lambda E, i: E.plan.__setitem__('dq', dict(blocked=[dict(k='candles', why='נרות ישנים (מבחן)')], ok=False)) if 100 <= i < 106 else None,
    api=lambda E, i: setattr(E.bot.venue, 'fail_next', 2) if i in (100, 101) else None)


def canon(r):
    return dict(sent=r['sent'], books=r['books'], halts=r['halts'], n_orders=r['n_orders'])


def record(app, out):
    """the fixture: the scenario on the stage-1 code under each halt_mode (run once, before the batch changed anything)"""
    res = {}; var = {}
    for hm in ('warn', 'entry', 'stop'):
        res[hm] = canon(run(hm, app=app))
        for vn in VARIANTS:
            if VARIANTS[vn] is not None: var[f'{vn}|{hm}'] = canon(run(hm, app=app, hook=vn))
    json.dump(dict(code='fac90a9 (V0.11 stage 1, before S2A)', modes=res, variants=var), open(out, 'w', encoding='utf-8'), indent=0)
    return res


def cleanup():
    """the throwaway folders of the runs (the test file's own done() removes them; a stand-alone run calls this)"""
    import shutil, hx993 as HX
    for h in HX.HOMES: shutil.rmtree(h, ignore_errors=True)
    del HX.HOMES[:]


if __name__ == '__main__':
    try: print(json.dumps({k: (len(v['sent']), v['books'], v['halts']) for k, v in record(sys.argv[1], sys.argv[2]).items()}))
    finally: cleanup()
