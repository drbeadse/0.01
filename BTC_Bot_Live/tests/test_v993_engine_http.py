"""9.9.3 batch C3 (engine): the token is no longer served by GET (audit I1/Z14), keys only by POST with the phrase, the general stop
marks every account first and halts them in parallel (Z11), the orderly exit cancels the bot's orders, a failure before the money
path is alerted as one (Z12), the frozen files are checked before they run (I6), Telegram's queue is bounded and a websocket outage
sends one message (stage 2.6), a slow money path is alerted (2.2), the margin accounts get the live price (j).
Each item first shows the 9.9.2 behaviour where a switch brings it back (engine_safety in config.json)."""
import os, sys, json, time, threading, http.client, subprocess, zipfile, io, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng993 import check, make_home, import_engine, done, PKG
home = make_home(dict(telegram_token='T', telegram_chat_id='1', engine_safety=dict(tg_queue_max=5)))
E = import_engine(home)
SENT = []; E.tg_send = lambda t: SENT.append(t)
port = 18000 + os.getpid() % 1000; E.S['port'] = port; E.TOKEN = 'tok993' + 'x' * 26
srv = E.Srv(('127.0.0.1', port), E.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
def req(method, path, headers=None, body=None):
    c = http.client.HTTPConnection('127.0.0.1', port, timeout=30); c.request(method, path, body=body, headers=headers or {}); r = c.getresponse(); b = r.read(); h = dict(r.getheaders()); c.close(); return r.status, b, h
def post(path, obj, tok=None):
    return req('POST', path, {'Content-Type': 'application/json', 'X-Bot-Token': tok or E.TOKEN}, json.dumps(obj).encode())

# ---- 1. the token (audit I1/Z14, plan 0.10 acceptance: GET /api/live/token -> 404)
st, b, _ = req('GET', '/api/live/token'); check('1 GET /api/live/token answers 404 (9.9.2: 200 with the token)', st == 404 and E.TOKEN.encode() not in b, (st, b[:100]))
st, b, _ = req('GET', '/live'); m_ = re.search(rb'<meta name="bot-token" content="([0-9a-zA-Z]+)">', b)
check('1 the page the bot serves carries the token in <meta name="bot-token">', st == 200 and m_ and m_.group(1).decode() == E.TOKEN, b[:300])
st, b, _ = post('/api/live/halt_all', {}, tok=m_.group(1).decode() if m_ else ''); check('1 a POST with the page\'s token is accepted', st == 200 and json.loads(b).get('ok'), (st, b[:200]))
st, _, _ = post('/api/live/halt_all', {}, tok='wrong'); check('1 a POST with another token is refused', st == 403, st)
st, _, _ = req('GET', '/api/state', {'Host': 'evil.example:80'}); st2, _, _ = req('GET', '/api/state', {'Sec-Fetch-Site': 'cross-site'})
check('1 the Host and Sec-Fetch guards stay (403, 403)', st == 403 and st2 == 403, (st, st2))
app = os.path.join(PKG, 'app'); pages = sorted(f for f in os.listdir(app) if f.endswith('.html'))
fetching = [f for f in pages if '/api/live/token' in open(os.path.join(app, f), encoding='utf-8').read()]
reading = [f for f in pages if "meta[name=bot-token]" in open(os.path.join(app, f), encoding='utf-8').read()]
check('1 no page fetches /api/live/token any more; the pages that post read the meta (27 of them)', not fetching and len(reading) >= 27, (fetching, len(reading)))
check('1 every page has <head>, where the engine puts the token', all('<head>' in open(os.path.join(app, f), encoding='utf-8').read() for f in pages))
for f in pages:
    s_ = open(os.path.join(app, f), encoding='utf-8').read()
    if 'X-Bot-Token' in s_ and "meta[name=bot-token]" not in s_: check(f'1 page {f} posts with a token it can read', False)
# the token file for UPGRADE.cmd, and stop_running reads it (no GET)
E.write_token(); check('1 the engine writes state/token.txt at start', open(f'{home}/state/token.txt').read() == E.TOKEN)
import upgrade as UPG
seen = []
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class FB(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        seen.append(('GET', self.path)); b_ = b'{"bot":"BTC_Bot_Live"}' if self.path.startswith('/api/ping') else b''
        self.send_response(200 if self.path.startswith('/api/ping') else 404); self.end_headers(); self.wfile.write(b_)
    def do_POST(self):
        seen.append(('POST', self.path, self.headers.get('X-Bot-Token'))); self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok":true}')
fp = port + 1; fs = ThreadingHTTPServer(('127.0.0.1', fp), FB); threading.Thread(target=fs.serve_forever, daemon=True).start()
ff = make_home(); open(f'{ff}/state/port.txt', 'w').write(str(fp)); open(f'{ff}/state/token.txt', 'w').write('filetoken123')
UPG.stop_running(ff, out=lambda *a: None, wait_s=1)
check('1 UPGRADE stops a 9.9.3 bot with the token from state/token.txt, without GET /api/live/token',
      ('POST', '/api/tools/shutdown', 'filetoken123') in seen and not any(x[0] == 'GET' and 'token' in x[1] for x in seen), seen)
fs.shutdown()

# ---- 2. backups with keys only by POST and the phrase
open(f'{home}/secrets/cex_keys.json', 'w').write('{"key":"K993","secret":"S993"}')
st, b, _ = req('GET', f'/api/tools/backup?keys=1&token={E.TOKEN}'); check('2 GET backup?keys=1 answers 403 even with the token (9.9.2: the zip with the keys)', st == 403, st)
st, b, h = req('GET', '/api/tools/backup?keys=0'); z = zipfile.ZipFile(io.BytesIO(b)) if st == 200 else None
check('2 a backup without keys still downloads by GET, without the keys file', z is not None and 'secrets/cex_keys.json' not in z.namelist(), st)
st, b, _ = post('/api/tools/backup', dict(keys=True)); check('2 POST without the phrase: refused, and the answer names the phrase', st == 200 and json.loads(b).get('need_confirm') == E.KEYS_PHRASE, b[:200])
st, b, h = post('/api/tools/backup', dict(keys=True, confirm=E.KEYS_PHRASE)); z = zipfile.ZipFile(io.BytesIO(b)) if h.get('Content-Type') == 'application/zip' else None
check('2 POST with the token and the phrase: the zip with the keys', z is not None and 'secrets/cex_keys.json' in z.namelist(), (st, h.get('Content-Type')))
st, _, _ = req('POST', '/api/tools/backup', {'Content-Type': 'application/json'}, json.dumps(dict(keys=True, confirm=E.KEYS_PHRASE)).encode()); check('2 POST with the phrase but no token: 403', st == 403, st)
os.makedirs(f'{home}/backups', exist_ok=True); open(f'{home}/backups/before_restore_x.zip', 'wb').write(b'PK-keys'); open(f'{home}/backups/auto_x.zip', 'wb').write(b'PK-auto')
st1, _, _ = req('GET', f'/api/tools/backupfile?name=before_restore_x.zip&token={E.TOKEN}'); st2, b2, _ = req('GET', f'/api/tools/backupfile?name=auto_x.zip&token={E.TOKEN}')
st3, b3, _ = post('/api/tools/backupfile', dict(name='before_restore_x.zip', confirm=E.KEYS_PHRASE))
check('2 a saved copy with keys (before_restore_*) is refused by GET, given by POST with the phrase; auto backups still by GET', st1 == 403 and st2 == 200 and b2 == b'PK-auto' and b3 == b'PK-keys', (st1, st2, st3))
th = open(os.path.join(app, 'tools.html'), encoding='utf-8').read()
check('2 the tools page posts the phrase for a backup with keys', "postdl('/api/tools/backup',{keys:true,confirm:" in th and 'keys=1' not in th.replace("keys='+(k?'1", ''))

# ---- 3. the general stop (audit Z11)
class Slow:
    def __init__(s, n, hold): s.name = n; s.hold = hold; s.lock = threading.Lock(); s._halt_now = None; s.flag_t = None; s.halt_t = None; s.st = {'mode': 'live', 'halts': []}; s.plan = None
    def flag_halt(s, kind='manual', reason=''): s._halt_now = (kind, reason); s.flag_t = time.time()
    def halt(s, kind, reason, cancel=True):
        if s._halt_now is None: s._halt_now = (kind, reason); s.flag_t = time.time()
        with s.lock: time.sleep(s.hold); s.halt_t = time.time()
class SlowM(Slow):
    def flag_halt(s, why=''): s._halt_now = why; s.flag_t = time.time()
    def halt(s, why): Slow.halt(s, 'm', why)
def run_halt(par):
    E.conf.setdefault('engine_safety', {})['halt_parallel'] = par
    a, b, c = Slow('a', 1.5), Slow('b', 1.5), SlowM('m', 1.5); E.ACCTS.clear(); E.MARG.clear(); E.ACCTS.update(a=a, b=b); E.MARG.update(m=c)
    t0 = time.time(); out = E.halt_all('test'); return t0, a, b, c, out, time.time() - t0
t0, a, b, c, out, dur = run_halt(False)
check('3 9.9.2 (halt_parallel off): the second account is marked only after the first one\'s halt (reproduces Z11)', b.flag_t - t0 >= 1.4 and c.flag_t - t0 >= 2.9, (round(b.flag_t - t0, 2), round(c.flag_t - t0, 2)))
t0, a, b, c, out, dur = run_halt(True)
check('3 9.9.3: every account (spot and margin) is marked within 0.2 s of the press', max(x.flag_t for x in (a, b, c)) - t0 < .2, [round(x.flag_t - t0, 2) for x in (a, b, c)])
check('3 9.9.3: the halts run in parallel (3 accounts x 1.5 s in about 1.5 s) and every account answers', dur < 2.8 and out == {'a': 'עצר', 'b': 'עצר', 'm': 'עצר'}, (round(dur, 2), out))
import margin as MG
mb = MG.MarginBot(make_home(), name='m1', cfg={}, log=lambda *a: None); mb.flag_halt('x'); check('3 a margin bot has the early flag; halt() clears it after the halt', mb._halt_now == 'x' and (mb.halt('x') or True) and mb._halt_now is None)
E.ACCTS.clear(); E.MARG.clear()

# ---- 4. the orderly exit cancels the bot's orders (cancel_all_bot_orders, batch C1)
calls = []
class CB:
    name = 'c'
    def cancel_all_bot_orders(s, reason='', timeout=20.): calls.append(reason); return dict(ok=True, sent=1, still_open=[])
E.ACCTS['c'] = CB(); E.conf['engine_safety']['cancel_on_exit'] = False; E.orderly_exit(None, 'test')
check('4 cancel_on_exit off: the exit sends no cancel (9.9.2)', calls == [])
E.conf['engine_safety']['cancel_on_exit'] = True; E.orderly_exit(None, 'שדרוג')
check('4 an orderly exit (upgrade, restore, migration, Ctrl+C) asks each account to cancel its own orders', len(calls) == 1 and 'שדרוג' in calls[0], calls)
es_ = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('4 the upgrade, restore and migration exits and Ctrl+C go through orderly_exit', (es_.count("orderly_exit(5,") == 2 or (es_.count("orderly_exit(5,") == 5 and all(x in es_ for x in ("orderly_exit(5,'המשך מתיקייה קודמת')", "orderly_exit(5,'החזרה לתיקייה הקודמת')", "orderly_exit(5,'איחוד היסטוריה')")))) and      # V0.03: + continue, move back, history import
      "orderly_exit(6,'שדרוג')" in es_ and "orderly_exit(None,'Ctrl+C')" in es_ and 'os._exit(5))' not in es_)
E.ACCTS.clear()

# ---- 5. a failure before the money path (audit Z12)
SENT = E.tgq.queue; SENT.clear(); E.SFN.clear(); E.SF.clear()
for i in range(2): E.SF.clear(); E.stage_fail('bar', 'Traceback\nValueError: merged broke'); E.fail_counts_reset()
check('5 9.9.2 label: a pre-money failure as the paper account "bar" sends nothing on bars 1-2', not SENT, SENT)
E.SF.clear(); E.SFN.clear(); E.stage_fail('pre_money', 'Traceback\nValueError: merged broke', money=True, where='persist')
check('5 9.9.3: it is alerted at once as a failure of the plan for real money, with the stage after which it failed',
      SENT and 'התוכנית לכסף האמיתי לא נבנתה' in SENT[-1] and 'לפני נתיב הכסף' in SENT[-1] and 'persist' in SENT[-1] and 'חשבון הנייר' not in SENT[-1], SENT)
check('5 the bar uses the pre-money label while the money path has not run, and resets the counts once the bar ran', "stage_fail('pre_money',tb_,money=True" in es_ and "if ES('fail_counts_end'): fail_counts_reset()" in es_)
check('5 the page error of such a bar keeps the money-path label (the raw exception alone overwrote it; found by smoke_engine PRE)',
      "set_(error=(f'התוכנית לכסף האמיתי לא נבנתה בנר הזה: כשל לפני נתיב הכסף" in es_ and "if pre_m_ else '')" in es_)
check('5 (A1/Z13) V5, V6, V7 and the jobs after the bar read this bar\'s forecast F_, never r4[\'F\'] (only the switch-off fallback)', es_.count("r4['F']") == 1 and "Fb=F_ if ES('f_fresh') else r4['F']" in es_)

# ---- 6. Telegram: a bounded queue, and one message per websocket outage
E.tgq.queue.clear(); E.TGD['dropped'] = 0
for i in range(20): E.tg(f'm{i}')
check('6 the queue keeps at most tg_queue_max messages (5) and counts the dropped ones', E.tgq.qsize() == 5 and E.TGD['dropped'] == 15, (E.tgq.qsize(), E.TGD))
E.tgq.queue.clear(); E.TGD['dropped'] = 0
E.conf['engine_safety']['ws_coalesce'] = False
for i in range(5): E.ws_down('ConnectionError')
n_old = E.tgq.qsize(); E.tgq.queue.clear()
E.conf['engine_safety']['ws_coalesce'] = True; E.WSO.update(down_since=None, told=False, reconnects=0)
for i in range(5): E.ws_down('ConnectionError'); E.WSO['down_since'] -= 30
n_new = E.tgq.qsize(); E.ws_up(); n_back = E.tgq.qsize() - n_new
check('6 a websocket outage with 5 failed reconnects: 9.9.2 sent 5 messages, 9.9.3 one, and one when it is back', n_old == 5 and n_new == 1 and n_back == 1, (n_old, n_new, n_back))
E.tgq.queue.clear(); E.WSO.update(down_since=None, told=False, reconnects=0)
for i in range(3): E.ws_down('x')
E.ws_up(); check('6 a short drop (under ws_down_alert_s) sends nothing at all', E.tgq.qsize() == 0, E.tgq.qsize())

# ---- 7. the money path's time (stage 2.2)
E.tgq.queue.clear(); E.MPA['t'] = 0; bar = int(time.time()) // 300 * 300 - 300
E.cycle_start(bar); E.CYC['t0'] -= 75; E.CYC['stages'] = {'prep': 60., 'live_plan': 12.}; E.money_path_done(bar, True)
q1 = E.tgq.qsize(); E.cycle_start(bar); E.CYC['t0'] -= 75; E.money_path_done(bar, True)
check('7 a money path over 60 s is alerted with its slowest stages, at most once an hour', q1 == 1 and E.tgq.qsize() == 1 and 'prep' in E.tgq.queue[0], (q1, list(E.tgq.queue)))
E.cycle_start(bar); E.money_path_done(bar, True); check('7 the record keeps money_s and lag_s', E.CYC['money_s'] < 5 and E.CYC['lag_s'] > 0, E.CYC)

# ---- 8. the margin accounts get the live price (j)
class MB: px_live = None; name = 'mm'
E.S['price'] = 70123.; E.S['last_trade_rx'] = time.time() - 3; E.MARG['mm'] = MB(); E.conf['engine_safety']['margin_px_live'] = False; E.px_feed_once()
check('8 margin_px_live off: the margin bot gets no live price (9.9.2)', E.MARG['mm'].px_live is None)
E.conf['engine_safety']['margin_px_live'] = True; E.px_feed_once()
check('8 the margin bot gets px_live = (price, time of the last trade) like the spot accounts', E.MARG['mm'].px_live == (70123., E.S['last_trade_rx']), E.MARG['mm'].px_live)
E.MARG.clear(); srv.shutdown()

# ---- 9. the frozen files are verified before they run (audit I6)
def edit(h):
    with open(f'{h}/frozen/reverse_bot_v7.py', 'a', encoding='utf-8') as f: f.write("\nopen(__import__('os').environ['BOT_HOME']+'/ran.txt','w').write('ran')\n")
bad = make_home(frozen_edit=edit)
r = subprocess.run([sys.executable, '-c', f"import os,sys; os.environ['BOT_HOME']={bad!r}; sys.path.insert(0,{bad + '/app'!r}); sys.argv=['engine.py']; import engine"], capture_output=True, text=True, timeout=300, env=dict(os.environ, OMP_NUM_THREADS='1'))
check('9 a changed frozen file: the engine stops with exit code 7 and names it', r.returncode == 7 and 'reverse_bot_v7.py' in r.stdout, (r.returncode, r.stdout[-300:], r.stderr[-300:]))
check('9 the changed code never ran (9.9.2 executed it at import, before the check)', not os.path.exists(f'{bad}/ran.txt'))
check('9 START_WINDOWS.cmd stops (no restart loop) on code 7, and sets one thread for the numeric libraries (K12)', all(x in open(f'{PKG}/START_WINDOWS.cmd', encoding='utf-8').read() for x in ('if "%CODE%"=="7" goto frozen', 'set OMP_NUM_THREADS=1')))
check('9 the engine sets OMP_NUM_THREADS=1 before numpy is imported (K12)', es_.index("os.environ.setdefault(_k,'1')") < es_.index('import numpy'))
done()
