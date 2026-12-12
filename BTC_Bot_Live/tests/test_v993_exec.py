"""9.9.3 (audit v2 N10, v3 K11, batch C1): execution measurement and record keeping in the executor: the shortfall from the mid when a
chase began and the cost of chases that ended unfilled; maker/taker only against a real maker/taker pair; the decision cycle id on every
order, chase, journal row and cost row; the archive window of an order lookup (evidence/deep/A3-cexapi/e2_lost.py, e7_adopt.py)."""
import os, sys, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *
import execution as EXE

# ---- N10: the shortfall from the chase start
P[0] = 60000.; b = mk(); pl = plan(.5, '2027-04-01', cycle_id='cyc-1'); run(b, pl, 10); run(b, pl, 10)
ch = b._chase_of('core'); m0 = ch['mid0']; c1 = ch['cid']
P[0] = 60600.; run(b, pl, 60, 16)                       # the market moves 1% up; after 15 minutes the chase re-prices at the new best bid
c2 = b._chase_of('core')['cid']; check('N10 the chase re-priced to a new order', c2 != c1, (c1, c2))
P[0] = 60600. - 20; run(b, pl, 60, 2)
cost = [c for c in b.st['costs'] if c['sleeve'] == 'core']
check('N10 the fill keeps the chase start mid (arr) and the order mid', cost and abs(cost[-1]['arr'] - m0) < 1e-6 and abs(cost[-1]['mid'] - 60600.) < 1e-6, cost[-1:])
cr = b.cost_report()
check('N10 9.9.2\'s measure (vs the re-priced order\'s mid) shows almost no cost', abs(cr['slip_bp']) < 5, cr)
check('N10 the shortfall from the chase start shows the ~1% the chase paid', 90 < cr['shortfall_bp'] < 110, cr)
sf = EXE.shortfall(f'{b.dir}/journal.csv', clock=lambda: T[0])
check('N10 execution.shortfall reads the start mid (arr=) from the journal too', sf['rows'] and .9 < (sf['rows'][0]['slip_pct'] or 0) < 1.1, sf)
# a chase that ends with a part unfilled: what that part cost
b = mk(); pl = plan(.5, '2027-04-05'); run(b, pl, 10); run(b, pl, 10); P[0] = 61200.
pl2 = plan(.5, '2027-04-06'); run(b, pl2, 10); run(b, pl2, 10)
g = b.st.get('chase_log') or []
check('N10 an abandoned chase is recorded with the unfilled part\'s cost (price moved away +2%)', g and g[-1]['missed_usd'] > 0 and g[-1]['why'] == 'יעד חדש', g[-1:])
cr = b.cost_report(); check('N10 the cost report carries the unfilled chases', cr['unfilled']['chases'] >= 1 and cr['unfilled']['missed_usd'] > 0, cr)
sf = EXE.shortfall(f'{b.dir}/journal.csv', clock=lambda: T[0]); check('N10 execution.shortfall counts them', sf['unfilled']['chases'] >= 1, sf.get('unfilled'))
P[0] = 60000.

# ---- N10: maker / taker
class FApi:
    def __init__(s, d): s.d = d; s.n = 0
    def prv(s, action, params=None): s.n += 1; return s.d
    def fee(s, pair): return .0025
for d, want, known in (({'tradingFee': {'BTC-USD': {'percent': '0.25'}}}, (.0025, .0025), False),
                       ({'tradingFee': {'BTC-USD': {'makerPercent': '0.1', 'takerPercent': '0.25'}}}, (.001, .0025), True),
                       ({'tradingFee': {'BTC-USD': {'maker': '0.15', 'taker': '0.3', 'percent': '0.3'}}}, (.0015, .003), True)):
    rv = LB.RealVenue(FApi(d), 'a'); f = rv.fee()
    check(f'N10 RealVenue.fee reads {list(d["tradingFee"]["BTC-USD"])}: {f}, known={known}', all(abs(a - b_) < 1e-12 for a, b_ in zip(f, want)) and rv.fee_known is known and rv.api.n == 1, (f, rv.fee_known))
class OldApi:
    def fee(s, pair): return .0026
rv = LB.RealVenue(OldApi(), 'a'); check('N10 an API object without prv: the single rate, maker unknown', rv.fee() == (.0026, .0026) and rv.fee_known is False, (rv.fee(), rv.fee_known))
for flag in (False, True):
    E = Env(safety=dict(fee_pair_known=flag)); E.harvest_on(100.); E.step(2); E.LOW[0] = 68500.; E.step(2)
    mk_ = [c['maker'] for c in E.bot.st['costs']]
    if not flag: check('N10 9.9.2: with one declared rate every live fill is called maker', mk_ and all(m is True for m in mk_), mk_)
    else: check('N10 with one declared rate a live fill is maker-unknown (None)', mk_ and all(m is None for m in mk_) and E.bot.cost_report()['maker_pct'] is None, mk_)
E = Env(); E.bot.st.update(fees=[.001, .0025], fees_known=True)
check('N10 with a known pair: 0.1% = maker, 0.25% = taker', E.bot._maker_of(.001) is True and E.bot._maker_of(.0025) is False)
check('N10 the fee model\'s declared rate is unchanged (the first of the pair, as 9.9.2: the paper accounts keep their fee)', LB.fee_model_from(dict(fees=[.001, .0025]))['rate'] == .001 and LB.fee_model_from(dict(fees=[.0025, .0025]))['rate'] == .0025)

# ---- the decision cycle id (plan['cycle_id'])
b = mk(); pl = plan(.5, '2027-05-01', cycle_id='2027-05-01T00:05'); run(b, pl, 10); run(b, pl, 10); P[0] -= 20; run(b, pl, 60, 2); P[0] += 20
rec = next(r for r in b.st['orders'].values() if r['sleeve'] == 'core')
check('cycle: the order record carries the cycle id', rec.get('cycle') == '2027-05-01T00:05', rec.get('cycle'))
rows = list(csv.DictReader(open(f'{b.dir}/journal.csv', encoding='utf-8')))
check('cycle: the journal has a cycle column, on the place and fill rows', rows and all(r.get('cycle') == '2027-05-01T00:05' for r in rows if r['kind'] in ('place', 'fill')), [(r['kind'], r.get('cycle')) for r in rows])
check('cycle: the cost row carries it', [c.get('cycle') for c in b.st['costs']][-1:] == ['2027-05-01T00:05'], b.st['costs'][-1:])
b2 = mk(); pl2 = plan(.5, '2027-05-02'); run(b2, pl2, 10); run(b2, pl2, 10)
check('cycle: a plan without cycle_id (the engine before batch C3) works, empty cycle', all(not r.get('cycle') for r in b2.st['orders'].values()), [r.get('cycle') for r in b2.st['orders'].values()])
jp = f'{b2.dir}/journal.csv'; old_cols = ['t', 'mode', 'kind', 'sleeve', 'side', 'qty', 'price', 'usd', 'fee', 'cid', 'note']
with open(jp, 'w', encoding='utf-8', newline='') as f_:
    w_ = csv.DictWriter(f_, fieldnames=old_cols); w_.writeheader(); w_.writerow(dict(t='2027-01-01 00:00:00', mode='live', kind='fill', sleeve='core', side='buy', qty='0.001', price='60000', usd='60', fee='0.15', cid='x', note=''))
b2._journal(kind='test', note='after')
rows = list(csv.DictReader(open(jp, encoding='utf-8')))
check('cycle: an old journal gets the new column and keeps its rows', len(rows) == 2 and 'cycle' in rows[0] and rows[0]['cid'] == 'x' and rows[1]['kind'] == 'test', rows)

# ---- K11: the archive window of an order lookup
class AApi:
    offset = 180.
    def __init__(s): s.calls = []
    def orders(s, account, archived=False, pair=None, client_id=None, since_ms=None): s.calls.append(dict(archived=archived, client_id=client_id, since_ms=since_ms)); return []
a = AApi(); rv = LB.RealVenue(a, 'acc'); rv.order('x', since=1_900_000_000.)
check('K11 9.9.2 (lookup_fix off): the window starts at the bot\'s own clock - 120 s', a.calls[-1]['since_ms'] == int((1_900_000_000. - 120) * 1000), a.calls[-1])
rv.lookup_fix = True; rv.order('x', since=1_900_000_000.)
check('K11 the window is moved to the exchange clock by the measured offset', a.calls[-1]['since_ms'] == int((1_900_000_000. + 180 - 120) * 1000), a.calls[-1])
rv.order('x', since=1_900_000_000., created=1_899_990_000.)
check('K11 and never starts after the exchange\'s own create time', a.calls[-1]['since_ms'] == int((1_899_990_000. - 120) * 1000), a.calls[-1])
b = mk(); now = T[0]
r1 = dict(placed=now); r2 = dict(placed=now, adopted=True, first_seen=now); r3 = dict(placed=now, external=True, first_seen=now, created=now - 3600)
check('K11 a bot order: from when it was sent', b._lookup(r1) == dict(since=now), b._lookup(r1))
check('K11 an adopted, relinked or pre-start order: from 7 days before it was first seen', b._lookup(r2) == dict(since=now - 7 * 86400), b._lookup(r2))
check('K11 with the exchange create time when known', b._lookup(r3) == dict(since=now - 7 * 86400, created=now - 3600), b._lookup(r3))
b0 = mk(safety=dict(lookup_window=False)); check('K11 switch off: 9.9.2\'s window', b0._lookup(r2) == dict(since=now), b0._lookup(r2))
check('K11 the create time is read from an order answer', LB.RealVenue._o(dict(clientOrderId='c', status='NEW', serverCreateTimestamp='1800000000123'))['created'] == 1800000000.123)
check('K11 the paper venue takes the same arguments', b.venue.order('nope', since=1., created=2.) is None)

done()
