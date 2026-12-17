"""9.9.3 batch C6: a new order or chase id is unique (livebot safety.unique_cid). 9.9.2 built the id from the clock in milliseconds and
two random digits, so two orders of one step in the same millisecond got the same id 1 time in 90; the second record replaced the first
in the books. This was the flaky check of test_v993_harvest.py (a failure about 1 run in 15, a different check each time). The failure
is reproduced here first with the switch off, by making the two random digits repeat."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *

R0 = LB.random.randint


def same_digits(a, b): return 42                 # every draw gives the same two digits: the collision 9.9.2 met 1 time in 90


def two_orders(safety):
    b = mk(safety=safety); q = b.venue.quote()
    LB.random.randint = same_digits
    try:
        r1 = b._place('bid', 'buy', .001, round(q['bid'] * .9, 2)); r2 = b._place('bid', 'buy', .001, round(q['bid'] * .8, 2))
        c1 = b._new_chase('core', 'buy', .001); c2 = b._new_chase('core', 'buy', .002)
    finally:
        LB.random.randint = R0
    return b, r1, r2, c1, c2


b, r1, r2, c1, c2 = two_orders(dict(unique_cid=False))
check('1 9.9.2 (unique_cid off): two orders in the same millisecond with the same digits share one id', r1 and r2 and r1['cid'] == r2['cid'], (r1 and r1['cid'], r2 and r2['cid']))
check('1 9.9.2: the second record replaced the first in the books (one record for two orders sent)', len([o for o in b.st['orders'].values() if o['sleeve'] == 'bid']) == 1, list(b.st['orders']))
check('1 9.9.2: two chases started in the same millisecond share one id (the second replaces the first)', c1 == c2 and len(b.st['chases']) == 1, (c1, c2, list(b.st['chases'])))

b, r1, r2, c1, c2 = two_orders({})
check('2 the default: the second order gets its own id', r1 and r2 and r1['cid'] != r2['cid'], (r1 and r1['cid'], r2 and r2['cid']))
check('2 both orders are in the books and on the venue', len([o for o in b.st['orders'].values() if o['sleeve'] == 'bid']) == 2 and {r1['cid'], r2['cid']} <= set(b.venue.ords), (list(b.st['orders']), list(b.venue.ords)))
check('2 two chases started in the same millisecond keep two ids', c1 != c2 and len(b.st['chases']) == 2, (c1, c2))
check('2 the id keeps its 9.9.2 form (prefix, ms clock, digits)', r1['cid'].startswith('blbi' + str(int(T[0] * 1000))) and c1.startswith('ch' + str(int(T[0] * 1000))), (r1['cid'], c1))

# many orders in one millisecond with real random digits: every id distinct (9.9.2 collided with probability 1 - 90!/(90-n)!/90^n)
b = mk()
held = {}
for _ in range(150): c = b._new_id('blha', held); held[c] = 1
check('3 150 ids in one millisecond (more than the 90 two-digit values): all distinct', len(held) == 150, len(held))
done()
