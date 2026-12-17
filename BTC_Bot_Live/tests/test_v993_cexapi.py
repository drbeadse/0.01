"""9.9.3 (audit K10, K11, A3-F4): the CEX.IO client against an in-process fake exchange (a post() function, no server).
K10: the clock offset was measured only at the start; a later drift gave 401 on every private call until a restart, and the message showed
'Incorrect signature' instead of the timestamp. K11: get_my_orders was never paged. A3-F4: an HTTP 200 {"ok":"error"} refusal and a
local rate-budget exhaustion (nothing sent) were 'unknown', so the order became 'lost' two minutes later.
Each finding is first reproduced with cexapi.SAFE off (the 9.9.2 behaviour), then shown fixed. The scenarios follow the audit's
audit_v991/evidence/deep/A3-cexapi/e1_clock.py, e3_page.py and e6_classify.py."""
import sys, os, json, time, hmac, hashlib, base64, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import cexapi as CX, livebot as LB
fails = []; HOMES = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:700]); (None if cond else fails.append(name))
KEY, SECRET = 'k' * 16, 's' * 24
SAFE0 = dict(CX.SAFE)
def safe(on):
    CX.SAFE.update(SAFE0 if on else {k: False for k in SAFE0})


class Fake:
    """The exchange. skew: server clock minus the PC clock (s). ts_text: the 401 text for a bad timestamp. orders: the archive.
    page: 'one' (pageNumber from 1), 'zero' (from 0), 'ignore' (pageSize honoured, pageNumber ignored), 'refuse' (pageSize -> HTTP 422), None (no paging, all rows)."""
    def __init__(s, skew=0., ts_text='Timestamp is out of range', sync_ok=True):
        s.skew = skew; s.ts_text = ts_text; s.sync_ok = sync_ok; s.calls = []; s.orders = []; s.page = None; s.order_mode = None; s.desc = False
    def now(s): return time.time() + s.skew
    def post(s, url, body, headers, timeout):
        act = url.rstrip('/').split('/')[-1]; p = json.loads(body or '{}'); s.calls.append((act, p, dict(headers)))
        if act == 'get_server_time':
            if not s.sync_ok: raise OSError('down')
            return 200, json.dumps({'ok': 'ok', 'data': {'timestamp': str(int(s.now() * 1000))}})
        ts = headers.get('X-AGGR-TIMESTAMP', ''); sig = base64.b64encode(hmac.new(SECRET.encode(), (act + ts + body).encode(), hashlib.sha256).digest()).decode()
        if headers.get('X-AGGR-KEY') != KEY or headers.get('X-AGGR-SIGNATURE') != sig: return 401, json.dumps({'error': 'Incorrect signature'})
        if abs(s.now() - float(ts)) > 30: return 401, json.dumps({'error': s.ts_text})
        if act == 'do_my_new_order':
            if abs(s.now() * 1000 - p['timestamp']) > 30000: return 200, json.dumps({'ok': 'ok', 'data': {'status': 'REJECTED', 'rejectReason': 'timestamp'}})
            if s.order_mode == 'ok_error': return 200, json.dumps({'ok': 'error', 'error': 'Insufficient funds'})
            if s.order_mode == 'ok_error_unsure': return 200, json.dumps({'ok': 'error', 'error': 'Internal error, please try again later'})
            if s.order_mode == 'ok_error_blank': return 200, json.dumps({'ok': 'error'})
            return 200, json.dumps({'ok': 'ok', 'data': {'clientOrderId': p['clientOrderId'], 'status': 'NEW'}})
        if act == 'get_my_orders':
            if p.get('clientOrderId'): return 200, json.dumps({'ok': 'ok', 'data': [o for o in s.orders if o['clientOrderId'] == p['clientOrderId']]})
            r = sorted(s.orders, key=lambda o: o['t'], reverse=s.desc)
            if p.get('serverCreateTimestampFrom') is not None: r = [o for o in r if o['serverCreateTimestamp'] >= p['serverCreateTimestampFrom']]
            if s.page == 'refuse' and 'pageSize' in p: return 422, json.dumps({'error': 'unknown parameter pageSize'})
            ps = int(p.get('pageSize') or 100) if s.page else len(r) or 1
            if s.page == 'one': n = int(p.get('pageNumber') or 1) - 1
            elif s.page == 'zero': n = int(p.get('pageNumber') or 0)
            else: n = 0
            return 200, json.dumps({'ok': 'ok', 'data': r[n * ps:(n + 1) * ps] if s.page not in (None, 'refuse') else (r[:100] if s.page is None else r)})
        return 200, json.dumps({'ok': 'ok', 'data': {}})
    def n(s, act): return sum(1 for c in s.calls if c[0] == act)


def client(f, synced=True):
    a = CX.CexSpot(KEY, SECRET, public='http://x/pub', private='http://x/prv', post=f.post); a.prv_bucket = CX.Bucket(10000)
    if synced: a.sync_time()
    return a

# ---------------- K10: the clock drifts after the start
safe(False); f = Fake(); a = client(f); f.skew = 45.
try: a.balances('sub1'); err = None
except CX.CexError as e: err = e
check('K10 reproduced (switches off): +45 s drift after the start -> 401, the message says signature, the clock is not measured again',
      err is not None and err.http == 401 and f.n('get_server_time') == 1 and 'Incorrect signature' in str(err) and 'timestamp' not in str(err).lower(), (err, f.n('get_server_time')))
n401 = sum(1 for c in f.calls if c[0] == 'get_my_account_status_v3')
check('K10 reproduced: and every call repeats it (two sends per call, both refused)', n401 == 2, n401)
safe(True); f = Fake(); a = client(f); a.synced_at -= 60; f.skew = 45.
try: d = a.balances('sub1'); err = None
except CX.CexError as e: err = e
check('K10 fixed: the 401 re-measures the clock and the call goes through', err is None and abs(a.offset - 45) < 2 and a.resyncs == 1, (err, a.offset))
check('K10 fixed: two sends of the request and one get_server_time', f.n('get_my_account_status_v3') == 2 and f.n('get_server_time') == 2, (f.n('get_my_account_status_v3'), f.n('get_server_time')))
f.skew = 120.; a.synced_at -= 60
r = a.new_order('sub1', 'cid1', 'BUY', 'Limit', amount_base='0.001', price='60000')
check('K10 an order after a new drift: re-synced and accepted, with a fresh body timestamp (not REJECTED)', r.get('status') == 'NEW', r)
f = Fake(sync_ok=False); a = client(f, synced=False); f.skew = 90.
try: a.balances('sub1'); err = None
except CX.CexError as e: err = e
check('K10 the clock cannot be measured: the error names the time, not the signature', err is not None and err.cause == 'timestamp' and 'time' in str(err).lower() and 'clock' in str(err).lower(), err)
f = Fake(); a = CX.CexSpot(KEY, 'wrongsecret12', public='http://x/pub', private='http://x/prv', post=f.post); a.prv_bucket = CX.Bucket(10000)
try: a.balances('sub1'); err = None
except CX.CexError as e: err = e
check('K10 a wrong secret: the error says signature (both encodings tried), cause signature, at most 3 sends', err is not None and err.cause == 'signature' and 'signature' in str(err).lower() and f.n('get_my_account_status_v3') <= 3, (err, f.n('get_my_account_status_v3')))
f = Fake(ts_text=''); a = client(f); a.synced_at -= 60; f.skew = -50.
try: a.balances('sub1'); err = None
except CX.CexError as e: err = e
check('K10 a 401 with no text at all: the clock is measured too, and the call goes through', err is None and abs(a.offset + 50) < 2, (err, a.offset))
f = Fake(ts_text='Incorrect signature'); a = client(f); a.synced_at -= 60; f.skew = 60.
try: a.balances('sub1'); err = None
except CX.CexError as e: err = e
check('K10 an exchange that reports a bad time as "Incorrect signature": still recovered (other encoding, then the clock)', err is None and abs(a.offset - 60) < 2, (err, a.offset))
f = Fake(); a = client(f); f.skew = 45.
try: a.balances('sub1'); err = None
except CX.CexError as e: err = e
check('K10 the clock is not measured twice within 30 s (a refusal right after a sync is reported, not looped)', err is not None and f.n('get_server_time') == 1, (err, f.n('get_server_time')))

# ---------------- K11: paging of get_my_orders
def arch(f, n=250):
    f.orders = [dict(clientOrderId=f'c{i}', orderId=str(i), status='DONE', t=i, serverCreateTimestamp=int((time.time() - 86400) * 1000) + i * 1000) for i in range(n)]
for mode in ('one', 'zero'):
    for desc in (False, True):
        safe(True); f = Fake(); a = client(f); arch(f); f.page = mode; f.desc = desc
        rows = a.orders('sub1', archived=True, since_ms=1)
        check(f'K11 fixed: 250 finished orders, pages of 100, pageNumber from {"1" if mode == "one" else "0"}, {"newest" if desc else "oldest"} first -> all 250 read',
              len(rows) == 250 and len({r['orderId'] for r in rows}) == 250 and not a.page_truncated, (len(rows), a.page_mode))
        rows2 = a.orders('sub1', archived=True, since_ms=1)
        check(f'K11 ... and again with the page numbering learned ({a.page_mode})', len(rows2) == 250, len(rows2))
safe(False); f = Fake(); a = client(f); arch(f); f.page = 'one'
rows = a.orders('sub1', archived=True, since_ms=1)
check('K11 reproduced (switches off): one answer only -> 100 of 250 orders', len(rows) == 100, len(rows))
safe(True); f = Fake(); a = client(f); arch(f); f.page = 'ignore'
rows = a.orders('sub1', archived=True, since_ms=1)
check('K11 an exchange that ignores pageNumber, oldest first, with the time filter: the window moves on, all 250 read', len(rows) == 250, len(rows))
f = Fake(); a = client(f); arch(f); f.page = 'ignore'; f.desc = True
rows = a.orders('sub1', archived=True, since_ms=1); nq = f.n('get_my_orders')
check('K11 an exchange that ignores pageNumber (newest first): the reading ends (no loop), 4 requests at most', len(rows) >= 100 and nq <= 4, (len(rows), nq))
f = Fake(); a = client(f); arch(f); f.page = 'refuse'
rows = a.orders('sub1', archived=True, since_ms=1)
check('K11 an exchange that refuses pageSize: the request goes without paging (and stays so)', len(rows) == 250 and a.page_mode == 'off', (len(rows), a.page_mode))
f = Fake(); a = client(f); arch(f, 2500); f.page = 'one'; rows = a.orders('sub1', archived=True, since_ms=1)
check('K11 more than max_pages x pageSize: stops at 10 pages and says so (page_truncated)', len(rows) == 1000 and a.page_truncated, (len(rows), a.page_truncated))
f = Fake(); a = client(f); arch(f, 100); f.page = 'zero'; rows = a.orders('sub1', archived=True, since_ms=1); arch(f, 250); rows2 = a.orders('sub1', archived=True, since_ms=1)
check('K11 exactly one full page on a 0-based exchange: the empty next page does not teach a wrong numbering', len(rows) == 100 and len(rows2) == 250 and a.page_mode != 'one', (len(rows), len(rows2), a.page_mode))
f = Fake(); a = client(f); arch(f, 30); f.page = 'one'; rows = a.orders('sub1', archived=True, since_ms=1)
check('K11 one short page: one request, as before', len(rows) == 30 and f.n('get_my_orders') == 1, (len(rows), f.n('get_my_orders')))
f = Fake(); a = client(f); arch(f); f.page = 'one'; rows = a.orders('sub1', client_id='c7')
check('K11 a lookup by clientOrderId is one request without paging', len(rows) == 1 and 'pageSize' not in f.calls[-1][1], f.calls[-1][1])

# ---------------- A3-F4: definite()
for on in (False, True):
    safe(on); f = Fake(); a = client(f); f.order_mode = 'ok_error'
    try: a.new_order('sub1', 'c1', 'BUY', 'Limit', amount_base='0.001', price='60000'); e1 = None
    except CX.CexError as e: e1 = e
    check(('F4 fixed' if on else 'F4 reproduced (switches off)') + ': HTTP 200 {"ok":"error","error":"Insufficient funds"} is ' + ('definite' if on else 'not definite'), e1 is not None and e1.definite() == on, e1)
safe(True)
for mode in ('ok_error_unsure', 'ok_error_blank'):
    f = Fake(); a = client(f); f.order_mode = mode
    try: a.new_order('sub1', 'c1', 'BUY', 'Limit', amount_base='0.001', price='60000'); e1 = None
    except CX.CexError as e: e1 = e
    check(f'F4 an unclear 200 error ({mode}) stays uncertain', e1 is not None and not e1.definite(), e1)
for on in (False, True):
    safe(on); f = Fake(); a = client(f); b_ = CX.Bucket(.0001); b_.tokens = 0.; a.prv_bucket = b_; b_.take = (lambda n, wait=20., b__=b_: CX.Bucket.take(b__, n, wait=.3))
    try: a.new_order('sub1', 'c1', 'BUY', 'Limit', amount_base='0.001', price='60000'); e2 = None
    except CX.CexError as e: e2 = e
    check(('F4 fixed' if on else 'F4 reproduced (switches off)') + ': the local budget ran out, nothing sent -> ' + ('not_sent and definite' if on else 'uncertain'),
          e2 is not None and f.n('do_my_new_order') == 0 and e2.definite() == on and bool(e2.not_sent) == on, (e2, f.n('do_my_new_order')))
safe(True)

# ---------------- _place: a request never sent is not recorded; a clear refusal is 'rejected' at once
T = [1_800_000_000.]
def mk():
    h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/state', exist_ok=True)
    b = LB.LiveBot(h, cfg=dict(poll_sec=1), clock=lambda: T[0], sim_quote=lambda: dict(bid=59999., ask=60001., last=60000.), log=lambda *a: None); b.set_mode('shadow', usd=1000.); b.step(); return b
b = mk(); d0 = dict(b.st['day']); n0 = len(b.st['orders'])
def ns(*a, **k): raise CX.CexError('rate budget exhausted (the request was not sent)', retry=True, not_sent=True)
b.venue.place = ns; r = b._place('manual', 'buy', .001, 59000., force=True)
check('_place: not sent (local budget) -> None, no order record, the day count unchanged', r is None and len(b.st['orders']) == n0 and sum(b.st['day'].values()) == sum(d0.values()), (r, len(b.st['orders']), b.st['day'], d0))
check('_place: ... and it says it was not sent', any('לא נשלחה' in e['text'] for e in b.st['events'][-3:]), [e['text'] for e in b.st['events'][-3:]])
def oe(*a, **k): raise CX.CexError('do_my_new_order: Insufficient funds', http=200, refused=True)
b.venue.place = oe; r = b._place('manual', 'buy', .001, 59000., force=True)
check('_place: a clear 200 refusal -> rejected and final at once (9.9.2: unknown, then lost)', r and r['status'] == 'rejected' and r['final'], r)

# ---------------- the switches from config.json ("cex_safety")
import subprocess
h = tempfile.mkdtemp(); HOMES.append(h); json.dump(dict(cex_safety=dict(page_orders=False, bogus=True)), open(h + '/config.json', 'w'))
o = subprocess.run([sys.executable, '-X', 'utf8', '-c', 'import sys, json; sys.path.insert(0, sys.argv[1]); import cexapi as C; print(json.dumps(C.SAFE))', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app')],
                   capture_output=True, text=True, env=dict(os.environ, BOT_HOME=h))
sv = json.loads(o.stdout.strip().splitlines()[-1]) if o.stdout.strip() else {}
check('config.json cex_safety turns a switch off; unknown keys are ignored; the rest stay on', sv.get('page_orders') is False and sv.get('resync_on_401') is True and 'bogus' not in sv, (sv, o.stderr[-300:]))

for h in HOMES: shutil.rmtree(h, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0')
sys.exit(1 if fails else 0)
