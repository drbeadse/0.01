"""9.9.7: the HTTPS certificate check of the bot (tlsfix.py: the operating system checks first, then the computer's certificates with
certifi; a second way only after a certificate failure, so nothing was sent; never without a check), its readiness lines, and CEX.IO's
HTTP 429 handled as a rate limit (before: "not JSON (HTTP 429)", failed). Local servers only: no internet, no keys, no real orders."""
import os, sys, ssl, json, time, shutil, socket, tempfile, threading, subprocess, http.server, urllib.request, urllib.error
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9197/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9197/api/spot/rest'
import tlsfix as T, cexapi as CX, verify as VF, mock_cex as MK
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()

# ---------------------------------------------------------------- 1. the ways to check a certificate
ch = T.contexts()
check('1a. there is always a way to check certificates, and every way checks them (no way switches the check off)',
      ch and all(c.verify_mode == ssl.CERT_REQUIRED and c.check_hostname for _, c in ch), [n for n, _ in ch])
chw = [n for n, _ in T.contexts(platform='win32')]
has_ts = T._truststore()[0] is not None
check('1b. on Windows the operating system checks first (truststore: the way the browser checks, missing certificates are downloaded), then the computer\'s certificates with certifi',
      (('truststore' in chw[0] and len(chw) == 2) if has_ts else len(chw) == 1) and 'certifi' in chw[-1], chw)
check('1c. off (engine_safety.tls_os_check false or BOT_TLS=default): Python\'s own check, as in 9.9.6', [n for n, _ in T.contexts('default')] == ['ברירת המחדל של Python'])

# ---------------------------------------------------------------- 2. a local HTTPS site with its own certificate
d = tempfile.mkdtemp(prefix='tls_')
ok_cert = subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', f'{d}/k.pem', '-out', f'{d}/c.pem', '-days', '2', '-subj', '/CN=localhost',
                          '-addext', 'subjectAltName=DNS:localhost,IP:127.0.0.1'], capture_output=True).returncode == 0 if shutil.which('openssl') else False
if not ok_cert:
    check('2. (the local HTTPS tests need openssl on this computer: skipped)', True)
else:
    seen = []
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): seen.append(('GET', self.path)); self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
        def do_POST(self):
            n = int(self.headers.get('Content-Length') or 0); seen.append(('POST', self.rfile.read(n))); self.send_response(200); self.end_headers(); self.wfile.write(b'{"ok":"ok"}')
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); sctx.load_cert_chain(f'{d}/c.pem', f'{d}/k.pem')
    srv.socket = sctx.wrap_socket(srv.socket, server_side=True); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start()
    U = f'https://127.0.0.1:{port}/x'
    empty = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)                       # checks, but knows no certificate authority at all
    trusting = ssl.create_default_context(); trusting.load_verify_locations(f'{d}/c.pem')
    op = urllib.request.build_opener(T.Handler([('empty', empty), ('trusting', trusting)])); r0 = T.view()['retries']
    st = op.open(U, timeout=10).status
    check('2a. the first way does not accept the site\'s certificate, the next one does: the call succeeds, and the retry is counted with the site and the reason',
          st == 200 and T.view()['retries'] == r0 + 1 and T.view()['last_retry']['failed'] == 'empty' and 'CERTIFICATE_VERIFY_FAILED' in T.view()['last_retry']['err'], T.view()['last_retry'])
    seen.clear(); body = b'{"order":"x"}'
    op.open(urllib.request.Request(U, data=body, method='POST', headers={'Content-Type': 'application/json'}), timeout=10).read()
    check('2b. a POST (an order) whose first way failed the certificate check reaches the site exactly once: the check fails before anything is sent',
          seen == [('POST', body)], seen)
    try: urllib.request.build_opener(T.Handler([('empty', empty)])).open(U, timeout=10); refused = False; why = None
    except urllib.error.URLError as e: refused = True; why = T.explain(e)
    check('2c. a certificate no way accepts is refused, never used; the data page explains it in words (not the OpenSSL line)', refused and why and 'CERTIFICATE_VERIFY_FAILED' in why and 'אנטי-וירוס' in why, why)
    s_ = socket.socket(); s_.bind(('127.0.0.1', 0)); free = s_.getsockname()[1]; s_.close(); r0 = T.view()['retries']
    try: op.open(f'https://127.0.0.1:{free}/', timeout=5); e_ = None
    except Exception as e: e_ = e
    check('2d. another failure (nothing listening) is not retried with another way and is not called a certificate problem', e_ is not None and T.view()['retries'] == r0 and T.explain(e_) is None, type(e_).__name__)
    T.install(); m_ = T.view()
    check('2e. install() puts the check under every urllib call of the process (the collector, the data page, CEX.IO), and says which way is in use',
          m_['installed'] and m_['mode'] and isinstance(urllib.request._opener.handlers, list) and any(isinstance(h_, T.Handler) for h_ in urllib.request._opener.handlers), m_)

# ---------------------------------------------------------------- 3. in the bot
es = src('engine.py'); i_t = es.find("TLS_MODE=TLSF.install(bool(ES('tls_os_check')))"); i_c = es.find('Collector(HOME'); i_c = i_c if i_c > 0 else es.find('Collector(')
check('3a. the engine installs it at its start, before any source or exchange is read (its own switch: engine_safety.tls_os_check)', 0 < i_t < i_c, (i_t, i_c))
vs = src('verify.py')
check('3b. the data page shows how this computer checks certificates, and a certificate failure in words', "'בדיקת אישורי האבטחה (HTTPS)'" in vs and 'tlsfix.explain(e)' in vs)
cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
check('3c. the switch is in config.example.json, on, and explained', cx['engine_safety'].get('tls_os_check') is True and 'engine_safety.tls_os_check' in cx.get('_doc_9.9.7', {}))

# ---------------------------------------------------------------- 4. CEX.IO HTTP 429
try: CX.CexSpot()._parse('get_trade_history', 429, '<html><body>429 Too Many Requests</body></html>'); e4 = None
except CX.CexError as e: e4 = e
check('4a. a 429 page that is not JSON is "too many requests", retryable (before: "not JSON (HTTP 429)", not retryable)', e4 is not None and e4.http == 429 and 'too many requests' in str(e4) and getattr(e4, 'retry', False), str(e4))
MK.serve(9197); time.sleep(.3)
with MK.LK: MK.ST['trades429'] = 3
t0 = time.time(); ok, det, ms = VF.cex_public(CX.CexSpot(), 'get_trade_history', {'pair': 'BTC-USD'}, waits=(.2, .2))
check('4b. the data page: CEX.IO limits three times, then answers: the line passes and says it was asked again', ok is True and 'ניסיון' in det, (ok, det, round(time.time() - t0, 1)))
with MK.LK: MK.ST['trades429'] = 50
ok, det, ms = VF.cex_public(CX.CexSpot(), 'get_trade_history', {'pair': 'BTC-USD'}, waits=(.2, .2))
with MK.LK: MK.ST['trades429'] = 0
check('4c. still limited after every retry: "not checked" with the reason (a rate limit, not a broken account), not "failed"', ok is None and 'HTTP 429' in det and 'לא נבדק' in det, (ok, det))
ok, det, ms = VF.cex_public(CX.CexSpot(), 'get_ticker', {'pairs': ['BTC-USD']}, waits=(.2, .2))
check('4d. a call that works is unchanged', ok is True and det == 'תקין', (ok, det))
print('ALL PASS' if not fails else f'FAILED: {len(fails)}: ' + ' | '.join(fails))
sys.exit(1 if fails else 0)
