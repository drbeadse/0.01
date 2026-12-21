"""Scratch harness: boots a LiveBot from one exported copy (audited a3240b0 or the current working tree) against that copy's
tests/mock_cex.py, with the helpers of tests/test_v008_safety.py part F (reset/new_bot/go_live/steps), a simulated clock offset for the
bot, and the local rate budget / 429 cool-down sleeps switched off (monkeypatched in this process only; nothing in a repository changes).
Usage: import harness as H; H.setup('audited', port)"""
import os, sys, time, json, tempfile, importlib, types

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'botcopy')   # D9 port: the bot copy of section 14
G = types.SimpleNamespace(OFF=0., MK=None, LB=None, HV=None, CX=None, tree=None, port=None, LOGS=[])
def _log(*a):
    G.LOGS.append(' '.join(str(x) for x in a)[:300])


def setup(tree='audited', port=9201, fee=None, fee_btc_sell=False):
    app = f'{ROOT}/{tree}/BTC_Bot_Live/app'; tests = f'{ROOT}/{tree}/BTC_Bot_Live/tests'
    os.environ['BOT_CEX_PUBLIC'] = f'http://127.0.0.1:{port}/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = f'http://127.0.0.1:{port}/api/spot/rest'
    os.environ.setdefault('BOT_NO_CONTINUE', '1')
    sys.path.insert(0, app); sys.path.insert(0, tests)
    import mock_cex as MK, livebot as LB, harvest as HV, cexapi as CX
    CX.Bucket.take = lambda self, n, wait=20.: True                       # the local budget: off (the harness runs many simulated minutes per second)
    CX.CexSpot._cool = lambda self: None                                  # no real sleep after a 429 (the retry logic itself is unchanged)
    G.MK, G.LB, G.HV, G.CX, G.tree, G.port = MK, LB, HV, CX, tree, port
    patch_mock_fees(fee, fee_btc_sell)
    MK.serve(port); time.sleep(.2)
    return G


def patch_mock_fees(fee=None, btc_sell=False):
    """the mock charges 0.25% per fill in USD; here: any rate, and optionally the fee of a SELL in BTC (audit E17)."""
    MK = G.MK; orig = MK.fill
    rate = .0025 if fee is None else float(fee)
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
    MK.fill = fill; MK._orig_fill = orig; MK.FEE = rate; MK.BTC_SELL = btc_sell


def clock(): return time.time() + G.OFF


def reset(extra=(), btc=0.00021111, usd=80., px=48500.):
    MK = G.MK
    with MK.LK:
        MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, only_spaced=False, strict_types=True, candle_422=0, type_refused=0, px_fix=px,
                     fail=0, orders_fail=0, fills=[])
        for o in extra: MK.ST['orders'][o['clientOrderId']] = o


def plan(b, target=None, day=None, px=None, extra=None):
    px = px or float(G.MK.ST.get('px_fix') or 48500.)
    p = dict(t='x', px=px, harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.))
    if target is not None: p['twin'] = dict(core_target=float(target), decision_day=day or time.strftime('%Y-%m-%d', time.gmtime(clock())), v7_target=float(target))
    if extra: p.update(extra)
    b.set_plan(p); b.px_live = (px, b.clock()); return p


def new_bot(cfg=None, home=None, keys=True):
    LB, MK = G.LB, G.MK
    home = home or tempfile.mkdtemp(prefix='inv_'); os.makedirs(f'{home}/state', exist_ok=True)
    b = LB.LiveBot(home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **(cfg or {})), notify=lambda m: None, log=_log, clock=clock)
    if keys: b.save_keys(MK.KEY, MK.SECRET, 'sub1')
    plan(b); return b


def go_live(b, min_btc=0.00026):
    r = b.set_mode('live', G.LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    if min_btc and b.venue is not None and hasattr(b.venue, 'learned'): b.venue.learned['baseMin'] = min_btc; b.venue._lim = None
    return r


def steps(b, n=3, dt=0., refresh=True, hook=None):
    """n executor steps; dt simulated seconds between steps (the bot's clock only); every step forces a balance read like part F's helper.
    refresh: the engine's plan and the live reference price are re-stamped each step (a running engine). hook(b, i) after each step."""
    out = []
    for i in range(n):
        if dt: G.OFF += dt
        if refresh and b.plan is not None: b.plan_at = b.clock(); b.px_live = (float(G.MK.ST.get('px_fix') or (b.plan or {}).get('px') or 48500.), b.clock())
        b._bal_t = 0
        err = None
        try: b.step()
        except Exception as e: err = e
        if hook: out.append(hook(b, i, err))
    return out
