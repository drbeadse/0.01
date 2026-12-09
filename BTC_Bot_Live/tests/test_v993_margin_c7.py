"""9.9.3 batch C7 (review of 9.9.3, money-safety r2 and correctness-tests margin_restart_close / margin_failed_read_close): three faults of
the live margin path, each first reproduced with its switch off, then shown fixed.
  1. the daily/total loss caps were skipped whenever the plan was not fresh (stale, or its dq blocked), although the live price was fresh
     (margin_safety.caps_on_fresh_px);
  2. at every restart the live short was closed before the first plan arrived, because the plan-derived lock 'approved short rule'
     failed on the empty plan (margin_safety.plan_wait);
  3. one failed getPositions read closed the real short at once (margin_safety.read_fail_close_s / read_fail_close_n)."""
import sys, os, json, tempfile, shutil, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import margin as MG
T = [1_800_000_000.]; fails = []; HOMES = []
def clock(): return T[0]
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:700]); (None if cond else fails.append(name))
iso = lambda t: time.strftime('%Y-%m-%d %H:%M:%S+00:00', time.gmtime(t))


class FakeM:
    def __init__(s): s.pos = []; s.calls = []; s.fail = 0
    def positions(s):
        s.calls.append('positions')
        if s.fail: s.fail -= 1; raise RuntimeError('getPositions: timeout')
        return list(s.pos)
    def prv(s, action, params):
        s.calls.append(action)
        if action == 'open': s.pos.append(dict(positionId=f'p{len(s.pos)}', amount=params.get('amount'))); return {'ok': 1}
        if action == 'close': s.pos.pop(0); return {'ok': 1}


def PLAN(px=60000., **x): return dict(dict(t=iso(T[0]), px=px, window=True, core_target=.2, lab=[], lab_approved_short=True), **x)
def home():
    h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/secrets')
    json.dump(dict(margin_key='mkey12345678', margin_secret='msecret12345'), open(h + '/secrets/k.json', 'w')); return h
def mk(f, h, safety=None):
    cfg = dict(actions=dict(open='open', close='close'), deposit_usd=1000.)
    if safety is not None: cfg['safety'] = dict(safety)
    return MG.MarginBot(h, name='m1', cfg=cfg, clock=clock, api_factory=lambda k, s: f, keys_file=h + '/secrets/k.json')
def live_short(safety=None):
    """A live short opened through the real procedure (test position, locks), as in the reviewer's scripts."""
    f = FakeM(); h = home(); m = mk(f, h, safety); m.set_plan(PLAN())
    T[0] += 61; m.step(); m.test_position(MG.CONFIRM_MARGIN, px=60000.); m.st['confirmed'] = True; m.st['stage'] = 'live'
    for _ in range(4): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step()
    return f, h, m
closes = lambda f: f.calls.count('close') - 1            # call 1 is the test position
opens = lambda f: f.calls.count('open') - 1
evs = lambda m, n=8: [e['text'] for e in m.st['events'][-n:]]

# ---------------- 1. loss caps on a fresh live price while the plan is stale or dq-blocked (review r2)
DQ = dict(blocked=[dict(k='clock', why='שעון המחשב מאחר ב-31 שניות')])
def caps(variant, safety=None):
    f, h, m = live_short(safety); assert m.st['live'].get('pos'), m.st['live']
    c0 = closes(f); p0 = 60000.
    for i in range(40):                                  # the live price rises 7% in 20 minutes (half short: -3.5% > the 3% day cap)
        T[0] += 30; p = p0 * (1 + .07 * (i + 1) / 40); m.px_live = (p, T[0])
        if variant == 'dq': m.set_plan(PLAN(p, dq=DQ))     # plans keep coming, but their data quality is blocked (clock)
        m.step()                                         # 'stale': no plan for 20 minutes (the bar loop stalls) and its 't' ages
    if variant == 'stale': T[0] += 1200; m.px_live = (p0 * 1.07, T[0]); m.step()
    return f, m, closes(f) - c0
for v in ('dq', 'stale'):
    f, m, nc = caps(v, dict(caps_on_fresh_px=False))
    check(f'1 {v}: reproduced (caps_on_fresh_px off): -3.5% on the fresh live price, no halt, the short stays open', not m.st['live'].get('halted') and m.st['live'].get('pos') and nc == 0, (m.st['live'], nc))
    f, m, nc = caps(v)
    check(f'1 {v}: fixed: the day cap halts on the fresh live price and the short is closed on the exchange',
          'הפסד יומי' in str(m.st['live'].get('halted')) and not m.st['live'].get('pos') and f.pos == [] and nc == 1 and m.st['stage'] != 'live', (m.st['live'], f.pos, nc))
# the total cap too, with a dq-blocked plan
f, h, m = live_short(); m.cfg['max_loss_day_pct'] = 99.; m.st['live']['start_equity'] = 1200.
T[0] += 30; m.px_live = (60100., T[0]); m.set_plan(PLAN(60100., dq=DQ)); m.step()
check('1 the total cap is judged too on a dq-blocked plan with a fresh price', 'הפסד כולל' in str(m.st['live'].get('halted')) and f.pos == [], m.st['live'])
# kept from Z7: a stale price (live feed old, plan old) still gives no cap verdict
f, h, m = live_short(); T[0] += 2000; m.px_live = (70000., T[0] - 1500); m.step()
check('1 Z7 kept: stale live price and stale plan: no cap verdict on the old price', not m.st['live'].get('halted') and m.st['live'].get('pos'), m.st['live'])
# a dq-blocked plan still opens no new short, even with a fresh price
f, h, m = live_short(); m.st['live']['pos'] = None; f.pos = []; o0 = opens(f)
for _ in range(4): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN(dq=DQ)); m.step()
check('1 a dq-blocked plan opens no new short (plan and dq gate only the opening)', opens(f) == o0 and not m.st['live'].get('pos'), (opens(f), m.st['live']))
check('1 ... and says the caps are still judged on the live price', any('תקרות ההפסד נבדקות על המחיר החי' in t for t in evs(m)), evs(m))
for _ in range(3): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step()
check('1 ... a clean plan opens again', opens(f) == o0 + 1 and m.st['live'].get('pos'), (opens(f), m.st['live']))
# a plan with stale candles: its own price is not fresh for the caps (no px_live)
mb = mk(FakeM(), home()); mb.set_plan(PLAN(dq=dict(blocked=[dict(k='candles', why='x')])))
px_, pxok, planok, why = mb._freshness(); mb.set_plan(PLAN(dq=DQ)); px2, pxok2, planok2, _ = mb._freshness()
check('1 without px_live: a clock block keeps the plan price fresh for the caps, a candles block does not; neither may open',
      not pxok and not planok and pxok2 and not planok2, (pxok, planok, pxok2, planok2))
mb.set_plan(PLAN(dq=dict(blocked='broken'))); px3, pxok3, planok3, _ = mb._freshness()
check('1 a malformed but non-empty dq.blocked still blocks opening (defensive)', not planok3 and not pxok3, (pxok3, planok3))
mb.set_plan(PLAN(dq=dict(blocked=['clock']))); px4, pxok4, planok4, _ = mb._freshness()
check('1 ... a list of plain strings does not crash the step (it raised AttributeError before C7) and blocks opening', not planok4, planok4)

# ---------------- 2. restart before the first plan (review margin_restart_close)
def restart(safety=None, px_live=None):
    f, h, m = live_short(safety); m.save(); c0 = closes(f)
    m2 = mk(f, h, safety); T[0] += 30
    if px_live: m2.px_live = (px_live, T[0])
    m2.step(); return f, m2, closes(f) - c0
f, m2, nc = restart(dict(plan_wait=False))
check('2 reproduced (plan_wait off): the first step after a restart closes the short (lock "approved short rule" on an empty plan)',
      nc == 1 and m2.st['stage'] != 'live' and f.pos == [], (nc, m2.st['stage'], evs(m2)))
f, m2, nc = restart()
check('2 fixed: after a restart with no plan yet: still live, the short booked and open, no close sent',
      nc == 0 and m2.st['stage'] == 'live' and m2.st['live'].get('pos') and len(f.pos) == 1, (nc, m2.st['stage'], m2.st['live'], evs(m2)))
for _ in range(3): T[0] += 30; m2.px_live = (60000., T[0]); m2.step()
check('2 ... several steps with a fresh live price but no plan: nothing closed, nothing opened', closes(f) == 0 and opens(f) == 1 and m2.st['live'].get('pos'), (closes(f), opens(f)))
T[0] += 30; m2.set_plan(PLAN(window=False)); m2.px_live = (60000., T[0]); m2.step()
check('2 ... the first plan arrives and asks to leave the short: closed then', f.pos == [] and not m2.st['live'].get('pos'), (f.pos, m2.st['live']))
f, m2, nc = restart(px_live=66000.)
check('2 the loss caps need no plan: a restart with a fresh live price 10% up halts and closes',
      'הפסד' in str(m2.st['live'].get('halted')) and f.pos == [] and nc == 1, (m2.st['live'], f.pos, nc))
f, h, m = live_short(); m.save(); json.dump({}, open(h + '/secrets/k.json', 'w')); m2 = mk(f, h); T[0] += 30; m2.step()
check('2 a lock that needs no plan (the key removed) still acts at once after a restart', m2.st['stage'] != 'live' or m2.st['live'].get('close_fails'), (m2.st['stage'], m2.st['live']))

# ---------------- 3. one failed getPositions read (review margin_failed_read_close)
def failed_read(safety=None, n=1):
    f, h, m = live_short(safety); c0 = closes(f); f.fail = n
    T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step(); return f, m, c0
f, m, c0 = failed_read(dict(read_fail_close_s=0))
check('3 reproduced (read_fail_close_s 0): one failed read closes the real short and leaves live', closes(f) - c0 == 1 and m.st['stage'] != 'live', (m.st['stage'], evs(m)))
f, m, c0 = failed_read()
check('3 fixed: one failed read: still live, the short booked and open, no close', closes(f) - c0 == 0 and m.st['stage'] == 'live' and m.st['live'].get('pos') and len(f.pos) == 1, (m.st['stage'], evs(m)))
check('3 ... and it says so once', sum('קריאת החשבון נכשלה' in t for t in evs(m, 20)) == 1, evs(m))
for _ in range(3): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step()
check('3 ... the next reads succeed: managed as before (positions ok, no close)', m.st['positions'].get('ok') and closes(f) - c0 == 0 and m.st['live'].get('pos'), m.st['positions'])
f, m, c0 = failed_read(n=10 ** 6)
for i in range(6): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step()
st6 = (m.st['stage'], closes(f) - c0, m.st['positions'].get('fails'))
for i in range(8): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step()
check('3 reads failing for good: kept for 10 minutes, then closed and out of live (the 9.9.2 lock, later)',
      st6[0] == 'live' and st6[1] == 0 and closes(f) - c0 == 1 and m.st['stage'] != 'live' and f.pos == [], (st6, m.st['stage'], closes(f) - c0))
f, h, m = live_short(); m.st['live']['pos'] = None; f.pos = []; o0 = opens(f); f.fail = 3
for _ in range(3): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step()
check('3 a failed read with no short: stays live and opens nothing until a good read', m.st['stage'] == 'live' and opens(f) == o0, (m.st['stage'], opens(f)))
for _ in range(3): T[0] += 61; m.px_live = (60000., T[0]); m.set_plan(PLAN()); m.step()
check('3 ... then a good read opens', opens(f) == o0 + 1, opens(f))
mb = mk(FakeM(), home())
check('3 going live still needs a good read (the lock stays a precondition)', not mb.set_stage('live', MG.CONFIRM_MARGIN)['ok'])

for h in HOMES: shutil.rmtree(h, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0')
sys.exit(1 if fails else 0)
