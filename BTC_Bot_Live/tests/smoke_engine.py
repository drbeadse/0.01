"""9.9.2: a smoke run of the real engine (app/engine.py) on synthetic minute data, against local mock servers only (Bitstamp REST,
CEX.IO, the public web sources; no internet, no keys, no real orders). Not part of run_all: it waits for real 5-minute bars (about 8-15
minutes). Run: python tests/smoke_engine.py [fail_stage]   fail_stage = V3 makes the frozen V3 call raise on every bar.
Checks: the engine decides bars, the real-money plan reaches a shadow account, a failing paper account does not stop that plan and is
reported, decision_time follows the money path, the HTTP guards (Host, cross-site) and the general stop. 9.9.3: the token by the page
(not by GET), the decision record, and fail_stage = PRE (a failure before the money path, alerted as one)."""
import sys, os, json, time, math, shutil, tempfile, subprocess, threading, gzip, urllib.request, textwrap
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE)
FAIL = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != '-' else None
PORT = int(os.environ.get('SMOKE_PORT', {None: 8781, 'V3': 8782, 'PLAN': 8784, 'PRE': 8786}.get(FAIL, 8785))); RP = PORT + 100; CP = PORT + 200; WP = PORT + 300
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600], flush=True); (None if cond else fails.append(name))
def price(ts):          # the same path as mock_cex with MOCK_CEX_LIKE_BITSTAMP, plus a slow walk for the history
    return 75000 + 800 * math.sin(ts / 3000) + 150 * math.sin(ts / 200) + 9000 * math.sin(ts / 9e6) * (1 - math.exp(-max(0., T_NOW - ts) / 2e6))
T_NOW = time.time()
def candle(t): p0 = price(t); p1 = price(t + 59); return (t, p0, max(p0, p1) * 1.0003, min(p0, p1) * .9997, p1, 1.5 + (t % 7) / 10)
# ---- the folder
home = tempfile.mkdtemp(prefix='smoke_'); print('home', home, flush=True)
shutil.copytree(f'{PKG}/app', f'{home}/app'); shutil.copytree(f'{PKG}/frozen', f'{home}/frozen')
for d in ('data/historical', 'data/updates', 'state', 'secrets'): os.makedirs(f'{home}/{d}', exist_ok=True)
cfg = json.load(open(f'{PKG}/config.example.json', encoding='utf-8'))
cfg.update(port=PORT, record=False, record_binance=False, record_cex=False, record_liq=False, verify_on_start=False, lab_on=False, eth=False, reconcile=False)
cfg['news'] = dict(cfg.get('news') or {}, on=False)                  # V0.06: no outside RSS from a test run
cfg.setdefault('engine_safety', {})['onchain_wait_start'] = False   # 9.9.10: a fresh home has no cm_live; the smoke checks the twin, not the 2-hour wait
json.dump(cfg, open(f'{home}/config.json', 'w'), indent=1)
now = int(time.time()) // 60 * 60; t0 = now - 400 * 86400; cut = now - 2 * 86400
with gzip.open(f'{home}/data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz', 'wt') as f:
    f.write('timestamp,open,high,low,close,volume\n')
    for t in range(t0, cut, 60): f.write('%d,%.2f,%.2f,%.2f,%.2f,%.3f\n' % candle(t))
with open(f'{home}/data/updates/btcusd_bitstamp_1min_latest.csv', 'w') as f:
    f.write('timestamp,open,high,low,close,volume\n')
    for t in range(cut, now - 3 * 3600, 60): f.write('%d,%.2f,%.2f,%.2f,%.2f,%.3f\n' % candle(t))
# ---- mock Bitstamp REST
class R(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query); lim = int(q.get('limit', ['1000'])[0]); end = int(time.time()) // 60 * 60
        st = int(q.get('start', [str(end - lim * 60)])[0]); st = st // 60 * 60
        rows = [dict(zip(('timestamp', 'open', 'high', 'low', 'close', 'volume'), map(str, candle(t)))) for t in range(st, min(end, st + lim * 60), 60)]
        b = json.dumps(dict(data=dict(pair='BTC/USD', ohlc=rows))).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(('127.0.0.1', RP), R); threading.Thread(target=srv.serve_forever, daemon=True).start()
# ---- mock CEX.IO and the web sources run in their own processes (their modules keep global state)
env = dict(os.environ, BOT_HOME=home, BOT_PORT=str(PORT), PYTHONUTF8='1', BOT_WS_URL='ws://127.0.0.1:9', BOT_REST_URL=f'http://127.0.0.1:{RP}/ohlc', MOCK_CEX_LIKE_BITSTAMP='1',
           BOT_CEX_PUBLIC=f'http://127.0.0.1:{CP}/api/spot/rest-public', BOT_CEX_PRIVATE=f'http://127.0.0.1:{CP}/api/spot/rest', BOT_TEST_BASE=f'http://127.0.0.1:{WP}',
           BOT_TG_BASE=f'http://127.0.0.1:{WP}/tg', BOT_OFFICIAL_URL=f'http://127.0.0.1:{WP}/none', BOT_GH_BASE=f'http://127.0.0.1:{WP}/gh')
mocks = [subprocess.Popen([sys.executable, '-c', f"import sys,time; sys.path.insert(0,{HERE!r}); import {m} as M; M.serve({p}); time.sleep(10**6)"], env=env) for m, p in (('mock_cex', CP), ('mock_web', WP))]
# ---- the engine, through a wrapper that can make one stage fail
wrap = f'''import sys, textwrap
sys.path.insert(0, {home + "/app"!r}); sys.argv = ["engine.py"]
import engine as E
def boom(*a, **k): raise RuntimeError("injected failure (smoke test)")
if {FAIL!r} == "V3": E.decide_v3 = boom
if {FAIL!r} == "PLAN": E.live_plan_one = boom
if {FAIL!r} == "PRE": E.light_I = boom
src = open({home + "/app/engine.py"!r}, encoding="utf-8").read().split("\\nif __name__=='__main__':\\n", 1)[1]
exec(textwrap.dedent(src), E.__dict__)
'''
open(f'{home}/wrap.py', 'w').write(wrap)
logf = open(f'{home}/engine_stdout.txt', 'w'); eng = subprocess.Popen([sys.executable, '-X', 'utf8', f'{home}/wrap.py'], env=env, stdout=logf, stderr=subprocess.STDOUT, cwd=home)
B = f'http://127.0.0.1:{PORT}'
def get(path, headers=None):
    rq = urllib.request.Request(B + path, headers=headers or {})
    try:
        with urllib.request.urlopen(rq, timeout=30) as r: return r.status, json.loads(r.read() or b'null')
    except urllib.error.HTTPError as e: return e.code, None
def post(path, body, tok):
    rq = urllib.request.Request(B + path, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json', 'X-Bot-Token': tok}, method='POST')
    with urllib.request.urlopen(rq, timeout=60) as r: return json.loads(r.read())
def logtxt(): return open(f'{home}/engine_stdout.txt', encoding='utf-8', errors='replace').read()
try:
    t_ = time.time()
    while time.time() - t_ < 300:
        try:
            if get('/api/ping')[0] == 200: break
        except Exception: pass
        time.sleep(2)
    check('the engine answers', get('/api/ping')[0] == 200, logtxt()[-2000:])
    # 9.9.3: the token is not served by GET any more; the page carries it (and state/token.txt for local tools)
    check('GET /api/live/token answers 404', get('/api/live/token')[0] == 404)
    with urllib.request.urlopen(B + '/live', timeout=30) as r_: pg = r_.read().decode('utf-8')
    import re as _re; mt = _re.search(r'<meta name="bot-token" content="([0-9a-f]+)">', pg); tok = mt.group(1) if mt else ''
    check('the page carries the token, the same as state/token.txt', bool(tok) and open(f'{home}/state/token.txt').read().strip() == tok, tok)
    check('a request that names another host is refused (DNS rebinding)', get('/api/state', {'Host': 'evil.example:80'})[0] == 403)
    check('an API read started by another site is refused', get('/api/state', {'Sec-Fetch-Site': 'cross-site'})[0] == 403)
    check('the bot\'s own page may read', get('/api/state', {'Sec-Fetch-Site': 'same-origin'})[0] == 200)
    r = post('/api/live/mode', dict(mode='shadow', usd=1000), tok); check('the main account goes to shadow (paper on mock CEX.IO prices)', r.get('ok'), r)
    # wait for two decided bars
    t_ = time.time(); n0 = None
    while time.time() - t_ < 1500:
        bars = logtxt().count('\nbar ') + logtxt().count(' bar 20')
        st = get('/api/state')[1] or {}; lv = get('/api/live')[1] or {}
        if st.get('decision_time') and lv.get('twin') and (n0 is None): n0 = time.time()
        if n0 and lv.get('twin') and time.time() - n0 > 330: break
        if FAIL == 'PLAN' and logtxt().count('bar part failed live_plan') >= 2: break
        if FAIL == 'PRE' and logtxt().count('bar part failed pre_money') >= 2: break
        time.sleep(10)
    SOAK = float(os.environ.get('SMOKE_SOAK_S') or 0)
    if SOAK > 0:
        # V0.06 (tests/soak_engine.py): keep the engine running, sample its memory and the decision record, and fail over the memory cap
        cap_mb = float(os.environ.get('SOAK_CAP_MB') or 3072); samples = []; t_s = time.time()
        while time.time() - t_s < SOAK and eng.poll() is None:
            try:
                rss = next(int(x.split()[1]) for x in open(f'/proc/{eng.pid}/status') if x.startswith('VmRSS')) / 1024.
            except Exception: rss = None
            samples.append(dict(t=round(time.time() - t_s), rss_mb=None if rss is None else round(rss, 1))); time.sleep(30)
        dr = sorted(os.listdir(f'{home}/state/decisions')) if os.path.isdir(f'{home}/state/decisions') else []
        rr = [json.loads(x) for f_ in dr for x in open(f'{home}/state/decisions/{f_}', encoding='utf-8') if x.strip()]
        ms = sorted(float(x['money_s']) for x in rr if x.get('money_s') is not None); q = lambda p: ms[min(len(ms) - 1, int(p * (len(ms) - 1) + .5))] if ms else None
        mx = max([s_['rss_mb'] for s_ in samples if s_['rss_mb'] is not None] or [0])
        rep = dict(seconds=SOAK, bars=len(rr), ok_bars=sum(1 for x in rr if x.get('status') in ('ok', 'partial')), money_p50_s=q(.5), money_p95_s=q(.95), rss_max_mb=mx, rss_first_mb=(samples[0]['rss_mb'] if samples else None),
                   rss_last_mb=(samples[-1]['rss_mb'] if samples else None), failed_parts=sorted(set(l.split('bar part failed ')[1].split()[0] for l in logtxt().splitlines() if 'bar part failed ' in l)), alive=eng.poll() is None)
        json.dump(dict(rep, samples=samples), open(os.environ.get('SOAK_OUT') or os.path.join(HERE, 'soak_report.json'), 'w'), indent=1)
        print('SOAK', json.dumps(rep), flush=True)
        check('soak: the engine is alive at the end', rep['alive'], rep)
        check(f'soak: memory under {cap_mb:.0f} MB', mx < cap_mb, rep)
        check('soak: bars kept being decided', rep['ok_bars'] >= max(1, int(SOAK / 300) - 2), rep)
    st = get('/api/state')[1] or {}; lv = get('/api/live')[1] or {}; L = logtxt()
    cn = get('/api/consensus')[1] or {}; lp = get('/api/loop')[1] or {}
    check('9.9.13: the board of what every part thinks is built by the real engine (V7 at least), and the loop page gets the autonomy rung (0 with no envelope)',
          (FAIL == 'PRE' or any(r.get('src') == 'v7' for r in ((cn.get('board') or {}).get('rows') or []))) and 'board' in cn and (lp.get('autonomy') or {}).get('now') == 0, ([r.get('src') for r in ((cn.get('board') or {}).get('rows') or [])], lp.get('autonomy')))
    lr = get('/api/learning')[1] or {}
    check('9.9.18: the REAL engine hands the learning page its sections (liveness, the board, the fixed numbers, the arena, the pace): until 9.9.17 they were computed and dropped on the way',
          all(k in lr for k in ('super', 'replay', 'multi', 'liveness', 'consensus', 'constants', 'arena', 'pace', 'fails', 'research', 'one', 'diversity')) and (lr.get('constants') or {}).get('n', 0) >= 14 and (lr.get('liveness') or {}).get('rows') is not None, sorted(lr)[:30])
    check('9.9.12: the engine runs on the one minute buffer (merge view on), and no bar had to go the old way', 'merge view on' in L and 'went the old way' not in L, [x for x in L.splitlines() if 'merge view' in x][:2])
    if FAIL == 'PRE':
        check('a failure before the money path is reported as a money-path failure (pre_money), not as the paper account "bar"', 'bar part failed pre_money' in L and 'bar part failed bar' not in L and 'התוכנית לכסף' in str(st.get('error')), (st.get('error'), L[-1500:]))
        check('such a bar is not marked decided', not st.get('decision_time'), st.get('decision_time'))
        dr = sorted(os.listdir(f'{home}/state/decisions')) if os.path.isdir(f'{home}/state/decisions') else []
        rr = [json.loads(x) for f_ in dr for x in open(f'{home}/state/decisions/{f_}', encoding='utf-8') if x.strip()]
        check('the decision record has the failed bars with status failed_pre_money', rr and all(x['status'] == 'failed_pre_money' for x in rr), [x.get('status') for x in rr][:5])
    elif FAIL == 'PLAN':
        check('a failed real-money plan is reported as such', 'bar part failed live_plan' in L and 'התוכנית לכסף' in str(st.get('error')), (st.get('error'), L[-1500:]))
        check('a bar whose real-money plan failed is not marked decided (the stall guard sees it)', not st.get('decision_time'), st.get('decision_time'))
        check('the paper accounts still ran', 'V7 ' in L and (st.get('v7') or {}).get('cash') is not None, L[-1200:])
    else:
        check('a bar was decided (decision_time set)', bool(st.get('decision_time')), (st.get('phase'), st.get('error'), L[-3000:]))
        check('the real-money plan reached the shadow account (twin with a core target)', (lv.get('twin') or {}).get('core_target') is not None, (lv.get('twin'), lv.get('plan_t'), L[-2000:]))
        check('the plan is fresh (no plan pause)', 'plan' not in (lv.get('pauses') or {}), lv.get('pauses'))
        dr = sorted(os.listdir(f'{home}/state/decisions')) if os.path.isdir(f'{home}/state/decisions') else []
        rr = [json.loads(x) for f_ in dr for x in open(f'{home}/state/decisions/{f_}', encoding='utf-8') if x.strip()]
        ok_ = [x for x in rr if x['status'] in ('ok', 'partial')]
        check('9.9.3: every decided bar is in the decision record with its cycle id, stage times and the main account\'s plan', ok_ and all(x.get('cycle_id') and x.get('stages') and x.get('money_s') is not None for x in ok_) and any('main' in (x.get('plans') or {}) for x in ok_), rr[-1:] if rr else None)
        dv = get('/api/data')[1] or {}
        check('9.9.3: the plan the account holds carries this cycle id; the bar\'s data-quality record and surprise flag are kept', any((x.get('plans') or {}).get('main', {}).get('cycle_id') == x['cycle_id'] for x in ok_) and isinstance((dv.get('dq') or {}).get('blocked'), list) and all('surprise' in x for x in ok_), dv.get('dq'))
        sys.path.insert(0, f'{home}/app'); import decisions as _D; check('9.9.3: the hash chain of the record verifies', _D.verify(home)['ok'], _D.verify(home))
        # 9.9.3 batch C5: the Risk Authority, the market state and the allocator on a real bar
        sv = get('/api/safety')[1] or {}; ra_ = ((sv.get('risk') or {}).get('last') or {}).get('accounts') or {}
        check('9.9.3 C5: the Risk Authority decided for the shadow account on the bar (no block with the defaults)', 'main' in ra_ and ra_['main'].get('block_entries') is False and ra_['main'].get('size_factor') == 1., ra_)
        check('9.9.3 C5: the record carries the risk decision of each account and the market state', any(isinstance(((x.get('plans') or {}).get('main') or {}).get('risk'), dict) for x in ok_) and any((x.get('state') or {}).get('state') for x in ok_), (rr[-1].get('state'), (rr[-1].get('plans') or {}).get('main')) if rr else None)
        check('9.9.3 C5: the market state is recorded only (not enforced) and the allocator is in shadow', ((sv.get('state') or {}).get('last') or {}).get('enforce') is False and (sv.get('flags') or {}).get('alloc_enforce') is False, sv.get('flags'))
        check('9.9.3 C5: no failure of the new modules in the log', not any(k in L for k in ('risk authority', 'market state', 'surprise monitor', 'allocator')), [l for l in L.splitlines() if any(k in l for k in ('risk authority', 'market state', 'surprise monitor', 'allocator'))][:3])
    if FAIL == 'V3':
        check('the injected V3 failure is reported as a failed part of the bar', 'bar part failed V3' in L, L[-2000:])
        check('the page shows it', 'V3' in str(st.get('error')) or 'חלק מהנר' in str(st.get('error')), st.get('error'))
        check('V7 still ran (its paper account has a value)', (st.get('v7') or {}).get('cash') is not None, st.get('v7'))
    elif FAIL is None:
        check('no part of the bar failed', 'bar part failed' not in L, [l for l in L.splitlines() if 'bar part failed' in l][:3])
        check('V7 paper ran', 'V7 ' in L and (st.get('v7') or {}).get('cash') is not None, L[-1500:])
    r = post('/api/live/halt_all', {}, tok); check('the general stop answers for every account', r.get('ok') and r.get('accounts'), r)
    lv = get('/api/live')[1] or {}; check('the main account is halted', any(h['kind'] == 'manual' for h in lv.get('halts') or []), lv.get('halts'))
finally:
    eng.terminate(); [m.terminate() for m in mocks]; srv.shutdown()
    try: eng.wait(10)
    except Exception: eng.kill()
    keep = os.environ.get('SMOKE_KEEP')
    print('engine log kept in', home) if keep else shutil.rmtree(home, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0')
sys.exit(1 if fails else 0)
