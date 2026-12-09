"""9.9.23: from the backup of the real account (4.12): the exchange published a minimum of 0.0002 BTC and enforced 0.00023, so the
core's minimum-size buy (0.000204) was refused every hour, eleven times in a row. The bot now takes the minimum the exchange names
in its refusal, and reads the published limits again every 6 hours (they were read once per run).
Mock exchange only: no internet, no keys, no real orders."""
import os, sys, time, json, tempfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9223/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9223/api/spot/rest'
import mock_cex as MK, livebot as LB
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
MK.serve(9223); time.sleep(.3)
with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': 25., 'BTC': 0.}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0, real_base_min=0.)
home = tempfile.mkdtemp(); os.makedirs(f'{home}/state'); pushed = []
b = LB.LiveBot(home, cfg=dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), notify=lambda m: pushed.append(m), log=lambda *a: None)
b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
def steps(n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day): return dict(t='x', px=64000., twin=dict(value=25., capital=25., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False))
def core_orders(): return [o for o in b.st['orders'].values() if o.get('sleeve') == 'core']

# ---------------------------------------------------------------- 1. the parser and the limits
L0 = LB.Limits(dict(baseMin='0.0002', quoteMin='10')); L1 = LB.Limits(dict(baseMin='0.0002', quoteMin='10'), dict(baseMin=.00023)); L2 = LB.Limits(dict(baseMin='0.0003', quoteMin='10'), dict(baseMin=.00023))
check('1a. a learned minimum counts when it is above the published one, and only then', L0.base_min == .0002 and L1.base_min == .00023 and L2.base_min == .0003 and not L1.ok(.000204, 51000.) and L0.ok(.000204, 51000.) and L1.raw['learned'] == dict(baseMin=.00023))
check('1b. the smallest order in dollars follows it', abs(L1.min_usd(51000.) - 11.73) < .01 and abs(L0.min_usd(51000.) - 10.2) < 1e-9)

# ---------------------------------------------------------------- 2. the real case: published 0.0001 (10$), enforced 0.00023
with MK.LK: MK.ST['real_base_min'] = .00023
b.set_plan(plan(.5, '2026-12-04')); steps(3); co = core_orders(); rej = [o for o in co if o['status'] == 'rejected']
check('2a. the first buy at the published minimum is refused by the exchange, as on the real account', len(rej) == 1 and float(rej[0]['qty']) < .00023 and 'minOrderAmountCcy1' in str(rej[0].get('note')), [(o['qty'], o['status']) for o in co])
ev = [e for e in b.st['events'] if 'המינימום של הבורסה בפועל' in str(e)]
check('2b. the bot takes the minimum the exchange named, says so once, and keeps it in its state', b.st.get('limits_learned', {}).get('baseMin') == .00023 and len(ev) == 1 and any('0.00023' in m for m in pushed) and b.venue.limits().base_min == .00023, b.st.get('limits_learned'))
b.st['core']['recheck_at'] = 0; b.st['core']['pending'] = True; steps(4); co = core_orders(); later = [o for o in co if o not in rej]
check('2c. the next order is not below it: no second refusal for the same reason', all(float(o['qty']) >= .00023 for o in later) and len([o for o in co if o['status'] == 'rejected']) == 1, [(o['qty'], o['status']) for o in co])
check('2d. ... and the core buys at the real minimum instead of staying empty', len(later) >= 1 and any(o['status'] in ('filled', 'open', 'new', 'partial', 'canceled', 'cancelled', 'expired') for o in later), [(o['qty'], o['status']) for o in later])
n_sent = len(MK.ST['sent']); b.st['core']['recheck_at'] = 0; steps(3)
check('2e. a refusal for another reason teaches nothing', b.venue.learn_min('Insufficient funds') is None and b.venue.learn_min('minOrderAmountCcy1 check failed. amountCcy1 0.1 is less than minOrderAmountCcy1 9.0') is None and b.venue.learn_min('minOrderAmountCcy1 check failed. amountCcy1 0.0001 is less than minOrderAmountCcy1 0.0002') is None and b.st['limits_learned']['baseMin'] == .00023)

# ---------------------------------------------------------------- 3. after a restart, and over time
b.save() if hasattr(b, 'save') else None; b.stop = True
st = json.load(open(f'{home}/state/live/state.json', encoding='utf-8'))
check('3a. the learned minimum is in the saved state', st.get('limits_learned', {}).get('baseMin') == .00023)
v = b.venue; calls0 = MK.ST['calls'].count('get_pairs_info'); v.limits(); c1 = MK.ST['calls'].count('get_pairs_info'); v._lim_t -= LB.LIMITS_REFRESH_S + 1; l6 = v.limits(); c2 = MK.ST['calls'].count('get_pairs_info')
check('3b. the published limits are read again after 6 hours, not once per run', c1 == calls0 and c2 == calls0 + 1 and l6.base_min == .00023)
v.learned['baseMin_t'] = time.time() - LB.LEARNED_KEEP_S - 1; v._lim_t -= LB.LIMITS_REFRESH_S + 1; l30 = v.limits()
check('3c. a learned minimum is dropped after 30 days; if it still holds, one refusal teaches it again', l30.base_min == .0001 and 'baseMin' not in v.learned)
check('3d. the paper venues are not touched', 'learn_min' not in open(os.path.join(APP, 'livebot.py'), encoding='utf-8').read().split('class RealVenue')[0])
print('FAILED: ' + str(len(fails)) + ': ' + ' | '.join(fails) if fails else 'ALL PASS'); os._exit(1 if fails else 0)
