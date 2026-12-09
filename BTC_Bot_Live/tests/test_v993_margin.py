"""9.9.3 (audit Z3-Z8): the live margin path against a fake margin API, with the REAL locks (the test position is opened and closed
through the real procedure, as in the audit's audit_v991/evidence/deep/A1-stage0-review/scripts/s_margin.py and s_margin_leave.py, and
A3-cexapi/e5_margin.py). Each finding is first reproduced with cfg['safety'] off (the 9.9.2 behaviour), then shown fixed."""
import sys, os, json, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import margin as MG, cexapi as CX
T = [1_800_000_000.]; fails = []; HOMES = []
def clock(): return T[0]
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:700]); (None if cond else fails.append(name))
OFF = dict(strict_parse=False, gone_reads=0, open_confirm=False, close_wait_read=False, leave_retry=False, halted_reconcile=False, fresh_checks=False)


class FakeM:
    """A margin API. shape: how getPositions answers ('list', 'wrapped' = {'data': [...]}, 'odd' = a shape nobody knows).
    late_open: the open times out on the client although the exchange takes it `late_open` seconds later (None = at once, 'never' = never).
    lose_close: the close reaches the exchange (the position goes) but the answer is lost. close_gone: every close fails (no such position)."""
    def __init__(s, shape='list'):
        s.pos = []; s.calls = []; s.params = []; s.shape = shape; s.late_open = None; s.pending = []; s.close_gone = False; s.lose_close = 0
        s.blank = 0; s.fail_close = 0; s.refuse_close = False; s.not_sent_open = 0
    def _tick(s):
        for t_, a in list(s.pending):
            if T[0] >= t_: s.pos.append(dict(positionId=f'p{len(s.pos)}', amount=a)); s.pending.remove((t_, a))
    def positions(s):
        s._tick(); s.calls.append('positions')
        if s.blank > 0: s.blank -= 1; return []
        if s.shape == 'list': return list(s.pos)
        if s.shape == 'wrapped': return {'data': list(s.pos)}
        return {'result': 'ok', 'count': len(s.pos)}
    def prv(s, action, params):
        s._tick(); s.calls.append(action); s.params.append((action, dict(params)))
        if action == 'open':
            if s.not_sent_open > 0: s.not_sent_open -= 1; raise CX.CexError('rate budget exhausted (the request was not sent)', not_sent=True)
            if s.late_open is not None and s.calls.count('open') >= 2:     # call 1 is the test position
                if s.late_open != 'never': s.pending.append((T[0] + s.late_open, params.get('amount')))
                raise RuntimeError('open: timeout')
            s.pos.append(dict(positionId=f'p{len(s.pos)}', amount=params.get('amount'))); return {'ok': 1}
        if action == 'close':
            if s.refuse_close: raise CX.CexError('close: position not found', http=400)
            if s.close_gone or not s.pos: raise RuntimeError('close: no such position')
            if s.fail_close > 0: s.fail_close -= 1; raise RuntimeError('close: timeout')
            s.pos.pop(0)
            if s.lose_close > 0: s.lose_close -= 1; raise RuntimeError('close: timed out (answer lost after the exchange acted)')
            return {'ok': 1}


def mkm(f, safety=None, params=None):
    h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/secrets')
    json.dump(dict(margin_key='mkey12345678', margin_secret='msecret12345'), open(h + '/secrets/k.json', 'w'))
    cfg = dict(actions=dict(open='open', close='close'), deposit_usd=1000.)
    if safety is not None: cfg['safety'] = dict(safety)
    if params: cfg['action_params'] = params
    m = MG.MarginBot(h, name='m1', cfg=cfg, clock=clock, api_factory=lambda k, s: f, keys_file=h + '/secrets/k.json')
    m.set_plan(dict(px=60000., window=True, core_target=.2, lab=[], lab_approved_short=True))
    T[0] += 61; m.step()                                          # first read
    r = m.test_position(MG.CONFIRM_MARGIN, px=60000.)             # the lock 'test position' through the real procedure
    m.st['confirmed'] = True; m.st['stage'] = 'live'
    return m, r

def steps(m, n, sec=30, plan=True):
    for _ in range(n):
        T[0] += sec
        if plan: m.set_plan(dict(m.plan))                           # the engine sends a plan every bar
        m.step()
def opens(f): return f.calls.count('open') - 1
def closes(f): return f.calls.count('close') - 1
def evs(m, n=12): return [e['text'] for e in m.st['events'][-n:]]

# ---------------- Z3: a short is never forgotten on one empty / unparsed read
f = FakeM(shape='wrapped'); m, r = mkm(f, OFF); steps(m, 5)
check('Z3 reproduced (switches off): a {"data": [...]} answer is read as 0 positions; the real short is dropped and the bot halts',
      m.st['live'].get('pos') is None and len(f.pos) == 1 and m.st['live'].get('halted'), (m.st['live'], f.pos))
m.plan['window'] = False; steps(m, 20)
check('Z3 reproduced: ... and the short is never closed (orphaned)', len(f.pos) == 1 and closes(f) == 0, (len(f.pos), closes(f)))
f = FakeM(shape='wrapped'); m, r = mkm(f); steps(m, 5)
check('Z3 fixed: the {"data": [...]} shape is read; the short stays in the books, no halt', m.st['live'].get('pos') and len(f.pos) == 1 and not m.st['live'].get('halted'), (m.st['live'], f.pos))
m.plan['window'] = False; steps(m, 4); check('Z3 fixed: the window closes -> the short is closed on the exchange', f.pos == [] and not m.st['live'].get('pos'), (f.pos, m.st['live']))

f = FakeM(); m, r = mkm(f); steps(m, 3); f.blank = 1; m._read_t = 0; steps(m, 2)
check('Z3 one empty read: the short stays in the books and on the exchange, no halt', m.st['live'].get('pos') and len(f.pos) == 1 and not m.st['live'].get('halted') and m.st['stage'] == 'live', (m.st['live'], m.st['stage']))
check('Z3 ... and it says so (kept until 3 such reads)', any('נשאר ברשומות' in t for t in evs(m)), evs(m))
f.blank = 2; steps(m, 6); check('Z3 two more empty reads, then a normal one: still managed, the counter starts again', m.st['live'].get('pos') and m.st['live'].get('zero_reads') == 0, m.st['live'])
m.plan['window'] = False; steps(m, 4); check('Z3 ... and the window close closes it on the exchange', f.pos == [], f.pos)
f = FakeM(); m, r = mkm(f, OFF); steps(m, 3); f.blank = 1; m._read_t = 0; steps(m, 1)
check('Z3 reproduced (switches off): one empty read drops the short and halts', m.st['live'].get('pos') is None and len(f.pos) == 1 and m.st['live'].get('halted'), m.st['live'])

f = FakeM(); m, r = mkm(f); steps(m, 3); f.pos = []                   # closed on the website: every read from now on is empty
T[0] += 61; m.step(); st1 = (bool(m.st['live'].get('pos')), m.st['live'].get('halted'))
steps(m, 6)
check('Z3 gone for real: after the first empty read still booked; after 3 reads in a row removed, halted, out of live',
      st1 == (True, None) and m.st['live'].get('pos') is None and m.st['live'].get('halted') and m.st['stage'] != 'live', (st1, m.st['live'], m.st['stage']))
check('Z3 ... the halt names the 3 reads', '3 קריאות' in str(m.st['live'].get('halted')), m.st['live'].get('halted'))

f = FakeM(shape='odd'); m, r = mkm(f)
check('Z3 an answer in an unknown shape fails the test position (9.9.2 passed it)', not r.get('ok') and not m.st['actions_verified'], r)
f = FakeM(); m, r = mkm(f); steps(m, 3); f.shape = 'odd'; steps(m, 4)
# 9.9.3 batch C7 (review): changed on purpose. Before C7 one failed read closed the short at once; now the read lock waits for
# read_fail_close_n (3) failed reads in a row over read_fail_close_s (600 s) before it closes (see test_v993_margin_c7.py)
check('Z3 an unknown shape while short: a failed read (lock closed); the short stays booked and on the exchange for now (C7)', m.st['positions'].get('ok') is False and len(f.pos) == 1 and m.st['live'].get('pos'), (m.st['positions'], f.pos, m.st['live']))
steps(m, 24, sec=30)
check('Z3 ... after 10 minutes of such reads the short is closed, never forgotten', m.st['positions'].get('ok') is False and f.pos == [] and not m.st['live'].get('pos'), (m.st['positions'], f.pos, m.st['live']))
check('Z3 rows: list, {"positions"}, {"data"}, one position, by id, closed rows skipped, null/{} = none, unknown = None',
      m.rows([1]) == [1] and m.rows({'positions': [1]}) == [1] and m.rows({'data': [1, 2]}) == [1, 2] and m.rows({'positionId': 'a', 'amount': 1}) == [{'positionId': 'a', 'amount': 1}]
      and len(m.rows({'a': {'amount': 1}, 'b': {'amount': 2}})) == 2 and m.rows([{'status': 'closed'}, {'status': 'open'}]) == [{'status': 'open'}]
      and m.rows(None) == [] and m.rows({}) == [] and m.rows({'result': 'ok'}) is None and m.rows('x') is None)

# ---------------- Z4: no second open while one is unconfirmed
f = FakeM(); f.late_open = 45; m, r = mkm(f, OFF); steps(m, 8)
check('Z4 reproduced (switches off): the exchange shows the open 45 s late -> 2 opens, 2 positions', opens(f) == 2 and len(f.pos) == 2, (opens(f), f.pos))
f = FakeM(); f.late_open = 45; m, r = mkm(f); steps(m, 8)
check('Z4 fixed: 45 s late -> one open, one position, taken into the books', opens(f) == 1 and len(f.pos) == 1 and m.st['live'].get('pos'), (opens(f), f.pos, m.st['live']))
f = FakeM(); f.late_open = 300; m, r = mkm(f); steps(m, 16)
check('Z4 fixed: 5 minutes late -> still one open', opens(f) == 1 and len(f.pos) == 1 and m.st['live'].get('pos'), (opens(f), f.pos))
f = FakeM(); f.late_open = 'never'; m, r = mkm(f); steps(m, 18)
o9 = opens(f); steps(m, 8); o14 = opens(f)
check('Z4 an open that never happened: no second open within 10 minutes, then one after reads confirm none', o9 == 1 and o14 == 2, (o9, o14))
f = FakeM(); m, r = mkm(f, params=dict(open=dict(pair='{pair}', amount='{amount}', clientOrderId='{cid}'), close=dict(pair='{pair}', clientOrderId='{cid}'))); steps(m, 2)
oc = [p for a, p in f.params if a == 'open'][-1].get('clientOrderId')
check('Z4 an idempotency id {cid} goes into the template and is kept with the position', oc and oc.startswith('mgm1o') and (m.st['live'].get('pos') or {}).get('cid') == oc, (oc, m.st['live'].get('pos')))
f = FakeM(); m, r = mkm(f); f.not_sent_open = 1; steps(m, 1); a1 = m.st['live'].get('open_attempt'); steps(m, 3)
check('Z4 an open that was never sent (local budget) leaves no unconfirmed attempt; the next try opens', a1 is None and opens(f) == 2 and len(f.pos) == 1, (a1, opens(f), f.pos))

# ---------------- Z5: leaving live with a failed close keeps closing, and says so truthfully
f = FakeM(); m, r = mkm(f, OFF); steps(m, 3); f.fail_close = 1; r5 = m.set_stage('read'); steps(m, 60, 60)
check('Z5 reproduced (switches off): leaving refused, "keeps trying", but no close in the next hour while the window is open',
      not r5['ok'] and m.st['stage'] == 'live' and m.st['live'].get('pos') and closes(f) == 1, (r5, m.st['stage'], closes(f)))
f = FakeM(); m, r = mkm(f); steps(m, 3); f.fail_close = 1; r5 = m.set_stage('read'); o0 = opens(f)
check('Z5 leaving while the close fails: refused for now, marked pending, the message says it will close and leave', not r5['ok'] and r5.get('pending') and 'ינסה לסגור שוב' in r5['error'], r5)
steps(m, 6)
check('Z5 fixed: the close is retried (after a fresh read), the short is closed and the stage is read', f.pos == [] and not m.st['live'].get('pos') and m.st['stage'] == 'read' and closes(f) == 2, (f.pos, m.st['stage'], closes(f)))
check('Z5 no new short was opened while leaving, though the window is open', opens(f) == o0, (o0, opens(f)))
check('Z5 the leave is announced', any('עבר לשלב' in t for t in evs(m)), evs(m))
f = FakeM(); m, r = mkm(f); steps(m, 3); f.fail_close = 1; m.set_stage('read'); r6 = m.set_stage('live', MG.CONFIRM_MARGIN)
check('Z5 choosing live again cancels the pending leave', r6['ok'] and not m.st['live'].get('leaving'), (r6, m.st['live'].get('leaving')))

# ---------------- Z6: a halted bot whose short was closed on the website
f = FakeM(); m, r = mkm(f, OFF); steps(m, 3); f.pos = []; f.close_gone = True; m.halt('stop from the page'); steps(m, 2880)
check('Z6 reproduced (switches off): 24 h later still live, 2,881 close attempts', m.st['stage'] == 'live' and closes(f) >= 2880, (m.st['stage'], closes(f)))
f = FakeM(); m, r = mkm(f); steps(m, 3); f.pos = []; f.close_gone = True; m.halt('stop from the page'); steps(m, 2880)
check('Z6 fixed: the reads show the short is gone; the bot leaves live', m.st['stage'] != 'live' and not m.st['live'].get('pos'), (m.st['stage'], m.st['live']))
check('Z6 fixed: at most a few close attempts in 24 h (no resend before a read shows the short)', closes(f) <= 2, closes(f))
f = FakeM(); m, r = mkm(f); steps(m, 3); f.pos = []; f.refuse_close = True; m.halt('stop'); steps(m, 12)
check('Z6 a close the exchange refused, then the short is gone: "closed outside the bot", result not booked', m.st['stage'] != 'live' and any('נסגר מחוץ לבוט' in t for t in evs(m)) and not m.st['live'].get('realized'), (m.st['stage'], evs(m)))

# ---------------- Z8: a close whose answer was lost is not sent again before a read
f = FakeM(); m, r = mkm(f, OFF); steps(m, 3); f.lose_close = 1; m.plan['window'] = False; steps(m, 1); c1 = closes(f); steps(m, 1); c2 = closes(f)
check('Z8 reproduced (switches off): the close is sent again at the next step, before any read', c1 == 1 and c2 == 2, (c1, c2))
f = FakeM(); m, r = mkm(f); steps(m, 3); f.lose_close = 1; m.plan['window'] = False; steps(m, 1); c1 = closes(f); steps(m, 8); c2 = closes(f)
check('Z8 fixed: one close only; after 3 empty reads it is booked as closed', c1 == 1 and c2 == 1 and not m.st['live'].get('pos') and m.st['stage'] == 'live' and not m.st['live'].get('halted'), (c1, c2, m.st['live']))
check('Z8 the event says the close was not confirmed and the price is an estimate', any('משוער' in t for t in evs(m)), evs(m))
check('Z8 the result is booked at the attempt price (0 here: same price)', abs(float(m.st['live'].get('realized') or 0)) < 1e-9, m.st['live'].get('realized'))
f = FakeM(); m, r = mkm(f); steps(m, 3); f.fail_close = 1; m.plan['window'] = False; steps(m, 1); c1 = closes(f); steps(m, 4); c2 = closes(f)
check('Z8 a failed close with the short still there: sent again once a fresh read shows it, and closed', c1 == 1 and c2 == 2 and f.pos == [] and not m.st['live'].get('pos'), (c1, c2, f.pos))

# ---------------- Z7: plan age and price age
f = FakeM(); m, r = mkm(f); T[0] += 1000; m.step()
check('Z7 a plan older than 15 minutes opens nothing and says so', opens(f) == 0 and any('ישנה' in t for t in evs(m)), (opens(f), evs(m)))
n_ = sum(1 for e in m.st['events'] if 'מושהה' in e['text']); [m.step() for _ in range(3) if not T.__setitem__(0, T[0] + 120)]
check('Z7 the pause message is sent once, not again as the plan ages', sum(1 for e in m.st['events'] if 'מושהה' in e['text']) == n_ == 1, n_)
m.set_plan(dict(m.plan)); steps(m, 2, plan=False); check('Z7 a fresh plan opens', opens(f) == 1, opens(f))
f = FakeM(); m, r = mkm(f); m.plan['t'] = '2027-01-01 00:00:00+00:00'; T[0] += 30; m.step()
check("Z7 a plan whose data time ('t') is old opens nothing, even if it just arrived", opens(f) == 0, opens(f))
f = FakeM(); m, r = mkm(f); m.px_live = (60000., T[0] - 600); steps(m, 2)
check('Z7 a live price (px_live) older than 2 minutes opens nothing', opens(f) == 0 and any('Bitstamp' in t for t in evs(m)), (opens(f), evs(m)))
f = FakeM(); m, r = mkm(f); steps(m, 2); m.px_live = (66000., T[0] - 600); steps(m, 2)
check('Z7 loss caps are not judged on a stale price (a 10% rise on a stale feed: no halt)', not m.st['live'].get('halted') and m.st['live'].get('pos'), m.st['live'])
m.px_live = (66000., T[0]); steps(m, 1)
check('Z7 ... on the fresh live price (+10%, half short = -5%) the daily cap closes and halts', m.st['live'].get('halted') and f.pos == [] and m.st['stage'] != 'live', (m.st['live'], f.pos))
f = FakeM(); m, r = mkm(f, OFF); steps(m, 2); m.px_live = (66000., T[0]); steps(m, 1)
check('Z7 reproduced (switches off): the cap uses the plan price only; the +10% live price is not seen', not m.st['live'].get('halted'), m.st['live'])
f = FakeM(); m, r = mkm(f); steps(m, 2); T[0] += 2000; m.plan['window'] = False; m.step()
check('Z7 a close the plan asked for still goes on a stale plan (it only lowers risk)', f.pos == [] and not m.st['live'].get('pos'), (f.pos, m.st['live']))

# ---------------- the switches from config.json ("margin_safety"); the account's own settings win
h = tempfile.mkdtemp(); HOMES.append(h); json.dump(dict(margin_safety=dict(gone_reads=1, fresh_checks=False)), open(h + '/config.json', 'w'))
mc = MG.MarginBot(h, name='mc', cfg=dict(safety=dict(fresh_checks=True)), clock=clock)
check('config.json margin_safety is read; the account setting wins; the rest keep their defaults', mc.safe('gone_reads') == 1 and mc.safe('fresh_checks') is True and mc.safe('open_confirm') is True, mc.cfg['safety'])

for h in HOMES: shutil.rmtree(h, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0')
sys.exit(1 if fails else 0)
