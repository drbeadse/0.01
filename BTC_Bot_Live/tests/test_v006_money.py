"""V0.06 package 1 (the research: the money path first). Each check names the bug or the rule it holds:
1 the margin module is not shadowed by the magnitude module; 2 the one-decision's route merges its settings in one dict and moves real money
only on a choice made on V0.06, 24 hours later; 3 the last full on-chain target is held through a feed failure, at most 3 days; 4 the
funding fallback; 5 halt mode 'entry' blocks buys and lets sells go; 6 the core trades like the frozen V7 (a 2% band, an effective minimum,
no unsellable remainder); 7 the spot benchmark v7ns and the short in the attribution; 8 the time-weighted real index; 9 the depth split
reads the recorder; 10 each piece of a partial fill at its own price; 11 a family without a route can be the champion; 12 GTD on the
core's resting orders, the raw fee fields, the stated fee once a day; 13 the deliberate execution check; 14 the kill switch."""
import os, sys, json, time, tempfile
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done
import livebot as LB, consensus as CNS, loop as LP, attrib as ATR, cexapi as CX
from hx993 import Env

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); E.tg = lambda *a, **k: SENT.append(a[0] if a else ''); SENT = []
src = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()

# ---- 1. the margin module
check('1. margin and magnitude have their own names: MGN.MarginBot exists, MGT is magnitude', hasattr(E.MGN, 'MarginBot') and hasattr(E.MGT, 'Magnitude') and 'magnitude as MGN' not in src)

# ---- 2. the one-decision route
P_ = E.one_paper(); E.conf.setdefault('one', {})['mode'] = 'real'; P_.st['route'] = dict(mode='real', max_stake=.5)
try: r_ = E.one_route(.5); ok_ = True
except TypeError as e: r_ = e; ok_ = False
check('2a. the same key in config.json and in the saved route no longer raises TypeError (9.9.16-V0.05: the route died in silence)', ok_, r_)
check('2b. a real route saved before V0.06 moves no money (no choice made on V0.06)', r_ is None, r_)
P_.set_route('real'); t0 = P_.st['route'].get('real_since_v006')
check('2c. choosing real on V0.06 stamps the time', t0 and abs(t0 - time.time()) < 5, P_.st['route'])
P_.set_route('real'); check('2d. choosing real again keeps the first time (the 24 hours are not restarted, and cannot be skipped)', P_.st['route'].get('real_since_v006') == t0)
check('2e. inside the 24 hours: still no money', E.one_route(.5) is None)
P_.set_route('paper'); check('2f. paper drops the stamp', 'real_since_v006' not in P_.st['route'])

# ---- 3. the on-chain hold
full = dict(mode='full', age_days=1); red = dict(mode='reduced', age_days=4); now = time.time()
t1, h1 = E.oc_hold('main', full, .5, '2026-12-01', now)
t2, h2 = E.oc_hold('main', red, 0., '2026-12-02', now + 86400)
t3, h3 = E.oc_hold('main', red, 0., '2026-12-05', now + 4.2 * 86400)
check('3a. full mode: the target is the frozen one and is kept', t1 == .5)
check('3b. reduced mode the next day: the last full target (50%) is held, not the reduced 0% (25.11 and 1.12.2026: everything sold)', t2 == .5 and h2 and h2.get('held'), (t2, h2))
check('3c. after the hold days: the reduced target, with a message', t3 == 0. and h3 and h3.get('released'), (t3, h3))
check('3d. the age alert from 2 days', any('on-chain' in str(s) or 'Coin Metrics' in str(s) for s in SENT), SENT[-3:])

# ---- 4. the funding fallback
d = pd.Timestamp('2026-12-10', tz='UTC')
def wf(name, rows):
    pd.DataFrame(rows, columns=['t', 'rate']).to_csv(f'{home}/data/collect/funding_{name}.csv', index=False)
wf('bybit', [(int((d + pd.Timedelta(hours=h)).timestamp() * 1000), .0001) for h in (0, 8, 16)])
wf('okx', [(int((d + pd.Timedelta(hours=h)).timestamp() * 1000), .0002) for h in (0, 8, 16)])
wf('deribit', [(int((d + pd.Timedelta(hours=h)).timestamp() * 1000), .00001) for h in range(24)])
fb = E.funding_fallback_day('2026-12-10')
check('4a. the day\'s funding from the other venues: the median of their daily sums (bybit .0003, okx .0006, deribit .00024)', fb and abs(fb['value'] - .0003) < 1e-9 and fb['n'] == 3, fb)
wf('okx', []); wf('deribit', [])
check('4b. fewer than 2 venues: no fallback (the gate stays closed as before)', E.funding_fallback_day('2026-12-10') is None)

# ---- 5. halt mode 'entry'
Ev = Env(usd=1000., btc=.01, px=70000.); b = Ev.bot; b.set_halt_mode('entry')
b.venue.place('blcoTEST', 'sell', 'Limit', .005, 75000.); b.st['orders']['blcoTEST'] = dict(cid='blcoTEST', sleeve='core', side='sell', qty=.005, price=75000., status='open', final=False, placed=Ev.T[0], filled=0.)
b._place('core', 'buy', .002, 69000.)
b.halt('balance', 'test: books and exchange disagree')
H = [h for h in b.st['halts'] if h['kind'] == 'balance']
check('5a. in entry mode a balance halt is entry-only', H and H[0].get('entry_only'), b.st['halts'])
check('5b. new buys are blocked', b.blocked(entry=True))
check('5c. exits are not blocked', not b.blocked(entry=False))
ops = {c: o['status'] for c, o in b.venue.ords.items()}
check('5d. the bot\'s resting buys are cancelled; its sells stay', ops.get('blcoTEST') == 'open' and all(s != 'open' for c, s in ops.items() if c != 'blcoTEST'), ops)
check('5e. the block ends 30 minutes after the cause was last seen', LB.ENTRY_HALT_S == 1800)

# ---- 6. the core like the frozen V7
Ev = Env(usd=1000., btc=0., px=70000., core_target=.5); b = Ev.bot
L = b.venue.limits(); eq = 1000.
check('6a. the band: a change under 2% of the account (or under $10) is not traded, as reverse_bot_v7.py line 53', 'abs(d_) >= .02 * Wc and abs(d_) >= 10' in open(os.path.join(here, '..', 'frozen', 'reverse_bot_v7.py'), encoding='utf-8').read()
      and b.safe('core_band', .02) == .02 and "band = max(float(self.safe('core_band', .02)) * eq, float(self.safe('core_band_min_usd', 10.)))" in open(os.path.join(APP, 'livebot.py'), encoding='utf-8').read())
Ev.step(6); c_ = b.st['core']
check('6b. a real gap (50% of an empty account) is traded', any(o.get('sleeve') == 'core' for o in b.st['orders'].values()), b.st['orders'])
b2 = Env(usd=1000., btc=0., px=70000., core_target=.005).bot
check('6c. a 0.5% target ($5) stays inside the band: no order', not any(o.get('sleeve') == 'core' for o in b2.st['orders'].values()) and 'רצועה' in str(b2.st['core'].get('gap_why') or ''), b2.st['core'])
check('6d. the effective minimum is 1.1 x the learned one; a sell that would leave under 1.5 x the minimum sells all', b.safe('min_buffer', 1.1) == 1.1 and "qty = c['btc']        # V0.06" in open(os.path.join(APP, 'livebot.py'), encoding='utf-8').read())
b3 = Env(usd=50., btc=0., px=70000.).bot; b3._cliff_check(50.)
check('6e. under $60 a message a day about the cliff (about $52)', any('52' in e['text'] for e in b3.st['events']), [e['text'] for e in b3.st['events'][-3:]])

# ---- 7. the spot benchmark and the short in the attribution
check('7a. v7ns is V7 with no interest and no short; v7q the same with a quarter of the range buy', E.CTRL['v7ns'][1] == dict(no_rf=True, short=0.) and E.CTRL['v7q'][1] == dict(no_rf=True, short=0., share=.25))
check('7b. the real account is judged against v7ns by default (profit.bench v7n reads v7ns; v7n kept V7\'s short, which a spot account cannot hold)', E.LOOP.real_bench == 'v7ns')
idx = pd.date_range('2026-11-01', periods=40, freq='D', tz='UTC')
g = lambda r: pd.Series(np.cumprod(1 + np.full(40, r)), index=idx) * 100
sp_ = os.path.join(home, 'state', 'attrib_test.jsonl')
for i in idx: ATR.snapshot(sp_, str(i.date()), 100., .0007, 70000., v7_exposure=.5, v7ns_exposure=.5)
snaps = ATR.read(sp_)
A = ATR.build(snaps, g(.001), g(.0012), g(.0011), (7, 28), v7ns=g(.0009))
w = (A or {}).get('windows') or {}; w7 = w.get('7') or w.get(7) or next(iter(w.values()), {})
check('7c. the attribution has a short component (V7 without interest minus V7 without interest and short)', 'short' in ATR.KEYS and isinstance(w7, dict) and 'short' in w7, w7)

# ---- 8. the time-weighted real index
class FB:      # V0.10: with its start value (200$): a plain value / start ratio would count the deposit below as a gain (the mutation of 8 is caught)
    name = 'main'; st = dict(flows=[], start_equity=200.); status = dict(equity=200.)
    def perf_ratio(self, eq): return 1.10
E.LOOP.st.pop('real_twr_anchor', None); E.LOOP.st.setdefault('ledger', {})['real'] = [['2026-12-01', 100.]]
v1 = E.real_index(FB()); FB.status = dict(equity=400.)                    # a deposit doubled the money; perf_ratio is unchanged
check('8. the real index follows the time-weighted ratio, anchored to the ledger\'s last value (no jump on the switch day): a deposit that doubles the money is not a gain', abs(v1 - 100.) < 1e-6 and abs(E.real_index(FB()) - 100.) < 1e-6, (v1, E.real_index(FB())))

# ---- 9. the depth split reads the recorder
class R0: book_now = {'cex': dict(t=time.time(), bid=70000., ask=70001., bid_d50=1.2, ask_d50=.9)}
E.REC[0] = R0()
check('9. cex_book_now reads the recorder\'s book (Recorder.view(t) took no argument: the split never ran)', (E.cex_book_now() or {}).get('bid_d50') == 1.2 and 'REC[0].view(time' not in src and 'REC[0].view(t' not in src)
E.REC[0] = None

# ---- 10. a partial fill
Ev = Env(usd=1000., btc=0., px=60000.); b = Ev.bot
rec = dict(cid='blcoP', sleeve='core', side='buy', qty=.002, price=60000., status='open', final=False, placed=Ev.T[0], filled=0., fee=0.)
b.st['orders']['blcoP'] = rec; got = []
b._apply_fill = lambda r, q, px, fee: got.append((round(q, 8), round(px, 2)))
b._update(rec, dict(status='open', filled=.001, quote=59., avg=59000., fee=0.))
b._update(rec, dict(status='filled', filled=.002, quote=120., avg=60000., fee=0.))
check('10. each piece at its own price: 0.001 at 59,000 then 0.001 at 61,000 (not both at the running average 60,000)', got == [(.001, 59000.), (.001, 61000.)], got)

# ---- 11. the champion without a route
check('11. a family with no route can be a candidate (the core can follow it under the authority)', LP.SAFE_DEF.get('follow_candidates') is True and 'v7ns' in LP.Loop.FOLLOW_NOT and 'v7q' in LP.Loop.FOLLOW_NOT)

# ---- 12. GTD, the raw fee fields, the stated fee
Ev = Env(usd=1000., btc=0., px=70000., core_target=.5); b = Ev.bot; Ev.step(3)
co = [o for o in b.venue.ords.values() if o['cid'].startswith('blco') and o['status'] == 'open']
check('12a. the core\'s resting order is GTD, ending about 2 hours later (the exchange ends it if the bot is down)', co and co[0]['tif'] == 'GTD' and abs(co[0]['expire'] / 1000 - Ev.T[0] - 7200) < 120, [(o['tif'], o.get('expire')) for o in co])
class FakeApi:
    expire_mode = None
    def __init__(self): self.calls = []
    def order_status(self, *a, **k): return None
rv = LB.RealVenue(FakeApi(), 'acc')
o_ = rv._o(dict(clientOrderId='x', side='BUY', status='FILLED', executedAmountCcy1='0.0002', executedAmountCcy2='14', feeAmount='0', feeCurrency='USD', tradingFeeBalanceAmount='3.2'))
check('12b. every raw fee field of a fill is kept (a promotional fee balance shows there)', (o_.get('fee_raw') or {}).get('tradingFeeBalanceAmount') == '3.2', o_.get('fee_raw'))
class FA2:
    def __init__(self, pct): self.pct = pct
    def prv(self, action, p): return {'tradingFee': {'BTC-USD': {'percent': self.pct}}}
class V2: pass
v2 = V2(); v2.api = FA2('0.25'); b._fee_daily(v2); b.st['fee_daily'][-1]['day'] = '2000-01-01'; v2.api = FA2('0.1'); n0 = len(b.st['events']); b._fee_daily(v2)
check('12c. the stated fee is read once a day; a change is told at once', len(b.st['fee_daily']) == 2 and any('השתנתה' in e['text'] for e in b.st['events'][n0:]), b.st.get('fee_daily'))

# ---- 13. the deliberate execution check
class VA:
    def __init__(self, post_cross='rejected', fee_rate=.0025):
        self.post_cross = post_cross; self.fee = fee_rate; self.o = {}; self.cancelled = []
    def pairs(self): return {'BTC-USD': {'baseMin': '0.0002', 'quoteMin': '10', 'baseLotSize': '0.00000001', 'pricePrecision': 1, 'basePrecision': 8}}
    def ticker(self, *a, **k): return {'BTC-USD': {'bestBid': '69990', 'bestAsk': '70000', 'last': '70000'}}
    def prv(self, action, p): return {'tradingFee': {'BTC-USD': {'percent': '0.25'}}} if action == 'get_my_current_fee' else {}
    def balances(self, acct): return {'USD': {'balance': '500', 'balanceOnHold': '0'}, 'BTC': {'balance': '0', 'balanceOnHold': '0'}}
    def new_order(self, acct, cid, side, otype, amount_base=None, price=None, tif=None, extra=None, **k):
        q = float(amount_base); p = float(price)
        if extra and extra.get('postOnly') and side == 'BUY' and p >= 70000:
            if self.post_cross == 'rejected': return {'status': 'REJECTED', 'rejectReason': 'Post only order would immediately match'}
            if self.post_cross == 'rejected_plain': return {'status': 'REJECTED', 'rejectReason': 'Order rejected'}
            if self.post_cross == 'filled': self.o[cid] = dict(clientOrderId=cid, executedAmountCcy1=str(q), executedAmountCcy2=str(q * 70000), feeAmount=str(q * 70000 * self.fee), feeCurrency='USD'); return {'status': 'FILLED'}
        if tif == 'IOC': self.o[cid] = dict(clientOrderId=cid, executedAmountCcy1=str(q), executedAmountCcy2=str(q * p), feeAmount=str(q * p * self.fee), feeCurrency='USD'); return {'status': 'FILLED'}
        self.o[cid] = dict(clientOrderId=cid, executedAmountCcy1='0'); return {'status': 'NEW'}
    def orders(self, acct, client_id=None, **k): return [self.o.get(client_id, {})]
    def cancel(self, cid, *a): self.cancelled.append(cid)
def vb(post_cross, prior):
    h = tempfile.mkdtemp(); os.makedirs(h + '/state', exist_ok=True)
    api = VA(post_cross); bot = LB.LiveBot(h, cfg=dict(poll_sec=1), api_factory=lambda k, s: api, log=lambda *a: None); bot.save_keys('k', 's', 'acc')
    bot.st['order_types'] = dict(post_only=prior)
    import unittest.mock as um
    with um.patch.object(LB.RealVenue, 'quote', lambda self: dict(bid=69990., ask=70000., mid=69995., last=69995., t=time.time())), \
         um.patch.object(LB.RealVenue, 'balances', lambda self: {'USD': dict(total=500., hold=0.), 'BTC': dict(total=0., hold=0.)}), \
         um.patch.object(LB.RealVenue, 'fee', lambda self: (0., .0025)), um.patch.object(LB.time, 'sleep', lambda s: None):
        return bot, bot.verify_execution()
bot, r = vb('rejected', 'accepted_unproven')
check('13a. a post-only buy at the ask that the exchange refuses proves the flag (after the flag was accepted on an order that could not cross)', r['post_only'] == 'proven' and bot.st['order_types']['post_only'] == 'proven', r)
check('13b. then one buy and one sell at the minimum measure the taker fee as the exchange reports it (0.25%)', r['taker_rate'] == .0025 and len([s for s in r['steps'] if s.get('status') == 'filled']) == 2, r)
bot, r = vb('filled', 'accepted_unproven')
check('13c. a post-only buy that fills shows the exchange ignores the flag: the router stops sending it', r['post_only'] == 'ignored' and bot.st['order_types']['post_only'] is False, r)
bot, r = vb('rejected_plain', None)
check('13d. a refusal without the earlier proof that the flag itself is known is not called proof', r['post_only'] == 'refused_unclear', r)
check('13e. it needs the critical window (two real orders) and is on the control page', CNS is not None and 'verify_exec' in __import__('consent').KINDS and __import__('consent').KINDS['verify_exec'][2] is True
      and "verify_exec:{run:c=>lp('verify_execution'" in open(os.path.join(APP, 'control.html'), encoding='utf-8').read())

# ---- 14. the kill switch
Ev = Env(usd=5000., btc=.05, px=70000.); b = Ev.bot
for i in range(13): b.st['orders'][f'blcoK{i}'] = dict(cid=f'blcoK{i}', sleeve='core', side='buy', qty=.0002, price=60000., status='cancelled', final=True, placed=Ev.T[0] - 60 * i, filled=0.)
b._kill_check()
K = [h for h in b.st['halts'] if h['kind'] == 'kill']
check('14a. more than 12 orders of the bot in an hour: buys are blocked for 30 minutes, with a message', K and K[0].get('entry_only') and b.blocked(entry=True) and not b.blocked(entry=False), b.st['halts'])
Ev.T[0] += 3 * 3600; b._kill_check()
check('14b. when the activity is back to normal the block lifts by itself', not [h for h in b.st['halts'] if h['kind'] == 'kill'], b.st['halts'])
done()
