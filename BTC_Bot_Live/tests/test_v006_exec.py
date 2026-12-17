"""V0.06 package 3 (execution): the lifecycle record of every order, the markouts and the week's cost report, the replay venue (a queue,
not a touch), the harvest's buy-and-cancel loop of 8-9.12 reproduced on it with the fix off and gone with it on, and the shadow quote."""
import os, sys, json, gzip, time, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
from hx993 import *
import markouts as MK, replayvenue as RV

# ---- 1. the lifecycle record
E1 = Env(usd=1000., btc=0., px=70000., core_target=.5); b = E1.bot; E1.plan.update(ref={'binance': 70003.}, usd_ils=3.6); E1.step(4)
L = [json.loads(x) for x in open(os.path.join(b.dir, 'orders_life.jsonl'), encoding='utf-8')]
sent = [r for r in L if r['ev'] == 'sent']
check('1a. every order sent is written with the book at that moment (bid, ask, spread, quote age) and the exchange\'s answer time', sent and all(k in sent[0] for k in ('bid', 'ask', 'spread_bps', 'quote_age_s', 'ack_ms', 'cid', 'sleeve')), sent[:1])
b.set_plan(dict(E1.plan)); b._life(dict(cid='blcoZ', sleeve='core', side='buy', qty=.001, price=70000.), 'sent'); z_ = json.loads(open(os.path.join(b.dir, 'orders_life.jsonl'), encoding='utf-8').read().splitlines()[-1])
check('1b. ...with the Bitstamp price and the Binance mid the engine gave, and the value in shekels when the rate is known', z_.get('bitstamp') == 70000. and z_.get('binance') == 70003. and z_.get('ils') == 252., z_)
check('1c. the core\'s resting order carries the shadow price of the inside_peg policy beside the one it sent', any(r.get('alt_px') for r in sent), sent)
E1.P[0] = 69000.; E1.LOW[0] = 68000.; E1.step(3)
L = [json.loads(x) for x in open(os.path.join(b.dir, 'orders_life.jsonl'), encoding='utf-8')]
check('1d. a fill: each piece with its price, fee and maker flag; then the final state', any(r['ev'] == 'fill' and r.get('px') and 'maker' in r for r in L) and any(r['ev'] == 'final' for r in L), [r['ev'] for r in L])
b.safe = (lambda f: (lambda k, d=None: False if k == 'orders_life' else f(k, d)))(b.safe); n0 = len(L); b._life(dict(cid='x'), 'sent')
check('1e. switch safety.orders_life off: nothing is written', len(open(os.path.join(b.dir, 'orders_life.jsonl'), encoding='utf-8').read().splitlines()) == n0)

# ---- 2. markouts and the cost report
d = tempfile.mkdtemp(); acct = os.path.join(d, 'state', 'live'); os.makedirs(acct); os.makedirs(os.path.join(d, 'data', 'record', 'cex'))
t0 = 1_900_000_000
life = [dict(t=t0, ev='sent', cid='blco1', sleeve='core', side='buy', qty=.001, price=60000., mid=60001.),
        dict(t=t0 + 5, ev='fill', cid='blco1', sleeve='core', side='buy', qty=.001, px=60000., fee_usd=0., maker=True),
        dict(t=t0 + 5, ev='final', cid='blco1', status='filled', filled=.001),
        dict(t=t0 + 10, ev='sent', cid='blco2', sleeve='core', side='buy', qty=.001, price=59900., mid=60001.),
        dict(t=t0 + 900, ev='final', cid='blco2', side='buy', sleeve='core', status='cancelled', filled=0., price=59900.)]
with open(os.path.join(acct, 'orders_life.jsonl'), 'w') as f:
    for r in life: f.write(json.dumps(r) + '\n')
day = time.strftime('%Y-%m-%d', time.gmtime(t0))
with gzip.open(os.path.join(d, 'data', 'record', 'cex', f'{day}_book10s.csv.gz'), 'wt') as f:
    f.write('t,bid,ask\n')
    for k in range(0, 90000, 15): f.write(f'{t0 + k},{60000 + k / 100:.2f},{60002 + k / 100:.2f}\n')     # the price rises 1$ every 100 s
r_ = MK.run(acct, d, px_at=lambda t: 60000 + (t - t0) / 100, now=t0 + 2 * 86400)
M = {x['key']: x for x in (json.loads(y) for y in open(os.path.join(acct, 'markouts.jsonl')))}
f1 = M['blco1|' + str(t0 + 5)]
check('2a. a buy after which the price rose has positive markouts at every horizon, signed for its side', all((f1['m'].get(h) or 0) > 0 for h in ('1m', '5m', '1h', '1d')), f1['m'])
check('2b. 1 s and 10 s come from the 15-second book (marked so)', f1['src'].get('1s') == 'book15s' and f1['src'].get('10s') == 'book15s', f1['src'])
check('2c. an order cancelled unfilled is marked too (what it would have made)', 'blco2|final' in M and M['blco2|final']['kind'] == 'unfilled', list(M))
check('2d. a row is final once its day is known; a second run writes nothing new', f1['final'] and MK.run(acct, d, px_at=lambda t: 60000., now=t0 + 2 * 86400)['written'] == 0)
rep = MK.report(acct, now=t0 + 2 * 86400)
check('2e. the week\'s report: orders, fill rate, maker share, fee, slippage against the decision mid, and the assumption V7 is charged with', rep['sent'] == 2 and rep['fill_rate'] == .5 and rep['maker_share'] == 1. and rep['fee_rate'] == 0. and rep['assumed']['total'] == .002 and rep.get('vs_assumed_bps') is not None, rep)
check('2f. its message reads in Hebrew with the numbers', 'דוח עלויות' in MK.text(rep) and 'maker' in MK.text(rep))

# ---- 3. the replay venue: a queue, not a touch
book = [(1000., 69999., 70001., .5, .5)]; trades = [(1010., 69998., 70001., 0., .3), (1020., 69998., 70001., 0., .4)]
v = RV.ReplayVenue(book, trades, limits=LB.Limits(None), bal={'USD': 100000., 'BTC': 0.}, t0=1000.)
o = v.place('blco1', 'buy', 'Limit', .3, 69999.)
check('3a. a buy at the best bid waits behind what stood there (0.5 BTC)', o['status'] == 'open' and abs(v.ords['blco1']['queue'] - .5) < 1e-9)
v.step(1012); a1 = v.ords['blco1']['filled']; v.step(1022); a2 = v.ords['blco1']['filled']
check('3b. seller volume eats the queue first, then fills it in pieces (0 after 0.3 BTC traded, 0.2 after 0.7)', a1 == 0. and abs(a2 - .2) < 1e-9, (a1, a2))
s = RV.SimVenue = LB.SimVenue
v2 = RV.ReplayVenue(book, [], limits=LB.Limits(None), bal={'USD': 100000., 'BTC': 0.}, t0=1000.)
o2 = v2.place('blco2', 'buy', 'Limit', .3, 70001., extra={'postOnly': True})
check('3c. post-only that would cross is refused in CEX.IO\'s words', o2['status'] == 'rejected' and 'post-only' in o2['reject'])
o3 = v2.place('blco3', 'buy', 'Limit', .00001, 69000.)
check('3d. under the minimum: the exchange\'s own refusal text (the bot learns the minimum from it)', o3['status'] == 'rejected' and 'minOrderAmountCcy1' in o3['reject'] and LB.RealVenue(None, 'a').learn_min is not None)
o4 = v2.place('blco4', 'buy', 'Limit', .8, 70001.)
check('3e. a crossing order fills at the touch up to the size shown, the rest one tick deeper', o4['status'] == 'filled' and v2.ords['blco4']['avg'] > 70001., v2.ords['blco4'])

# ---- 4. the harvest loop of 8-9.12, replayed: the fix off reproduces it, the fix on removes it
EXP = [47069.35, 47109.60, 47118.90, 47128.30, 47149.25, 47137.65, 47110.80, 47155.15, 47143.90, 47119.35, 47129.00, 47151.10,
       47162.45, 47200.95, 47117.65, 47134.00, 47161.35, 47159.10, 47139.70, 47112.55, 47147.30, 47166.20, 47295.55]
def replay_harvest(**safety):
    h = tempfile.mkdtemp(); os.makedirs(h + '/state', exist_ok=True); HOMES.append(h); t0_ = 1_800_000_000.
    bk = [(t0_ + 30 * i, p - 2., p + 2., .2, .2) for i, p in enumerate(EXP * 12)]
    lim = LB.Limits({'baseMin': '0.00026', 'quoteMin': '10', 'baseLotSize': '0.00000001', 'pricePrecision': 1, 'basePrecision': 8})
    v_ = RV.ReplayVenue(bk, [], limits=lim, fm=0., bal={'USD': 56., 'BTC': 0.}, t0=t0_)
    c = dict(poll_sec=1, sleeves=dict(core=False, bid=False, swing=False, lab=False)); c['safety'] = dict(safety, kill_switch=False)
    bot = LB.LiveBot(h, cfg=c, clock=lambda: v_.now, sim_quote=v_._quote, log=lambda *a: None); bot.curves = None; bot.venue = v_
    bot.st.update(mode='live', started_at=t0_, start_equity=56., start_price=EXP[0], flows_v80=True)
    pl = dict(t='x', px=EXP[0], harvest=dict(vol=.02, gate=True, k=1., m=2., widen=1.), short=dict(window=False)); bot.set_plan(pl)
    bot.step()                                           # a first step reads the balances (the harvest's budget is checked against free dollars)
    bot.set_harvest(depth=3); bot.set_harvest(budget=50.); r_ = bot.set_harvest(mode='real', confirm=LB.HV_CONFIRM); assert r_.get('ok'), r_
    while v_.now < bk[-1][0]:
        v_.step(v_.now + 30); pl['px'] = v_._quote()['last']; bot.set_plan(pl); bot.px_live = (pl['px'], v_.now); bot._bal_t = 0; bot.step()
    return [c_ for _, c_ in v_.cancels if c_.startswith('blha')], v_, bot
c_off, v_off, b_off = replay_harvest(hv_n_sticky=False, hv_cap_keep=False)
c_on, v_on, b_on = replay_harvest()
check('4a. on the replay venue the old rule cancels the harvest\'s buys again and again (as the real account on 8-9.12: 85 cancels)', len(c_off) >= 20, (len(c_off), len(v_off.placed), [e['text'] for e in b_off.st['events'][-6:]]))
check('4b. with the fix (sticky lot count, keep at the cap) not one is cancelled', len(c_on) == 0, len(c_on))

# ---- 5. the quote policy
E5 = Env(usd=1000., btc=0., px=70000., core_target=.5); b5 = E5.bot
ch = dict(side='buy', start=E5.T[0]); q = dict(bid=69990., ask=70010.); lim = LB.Limits(None)
p0 = b5._quote_alt(ch, q, lim); E5.T[0] += b5._wait_h() * 3600; p1 = b5._quote_alt(ch, q, lim)
check('5a. inside_peg: one tick inside at first, moving toward the far side as the wait runs out (half the spread at the end)', abs(p0 - 69990.1) < 1e-6 and p1 > p0 and p1 < 70010., (p0, p1))
b5.set_plan(dict(E5.plan, ref={'binance': 69995.}))
check('5b. never through the reference mid less 1 bp', b5._quote_alt(ch, q, lim) <= 69995. * (1 - 1e-4) + 1e-9)
check('5c. the default sends the current price (the policy is recorded only)', b5.safe('quote_policy', 'current') == 'current')
done()
