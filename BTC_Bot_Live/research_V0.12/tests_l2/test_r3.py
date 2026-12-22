"""Batch L2, sub-batch R3 (PREREG-2 section 3): data access, provenance, snapshot, register and the frame loader. The acceptance tests of
L2-7 (lib.dl: the research-client identity, allow-list, cache, budget and log; a local fixture server; the venues' API terms and the O16
smoke page), L2-16 (the snapshot by the import-graph walk and its A8 analogue, K5), L2-17 (begin_run with committed= the pinned-hash
check; subprocess patched to raise; the K4 record), L2-18 (the register byte copy and its counts, K3) and L2-20 (lib.frame28 and the
phase grids: the merge identity on synthetic minutes, bit equality with Store.frame, K8), each as the L2.1 table writes it.

Run: python3 -I tests_l2/test_r3.py   (from research_V0.12; no network: the fixture server listens on 127.0.0.1, every socket elsewhere is
patched to raise where a check needs it). The checks of the single final runs (out/app_snapshot_k5.json, out/register_k3.json,
out/frame28_k8.json, out/l2_k4.json, out/venue_api_terms.json, out/smoke_pages.json) read those files and their .sha256; a final run
that has not happened yet is reported DEFERRED. Identity checks on stored data print booleans, counts and maximum differences only.
Development results go to cache/dev/tests_l2/test_r3.json; temporary files to cache/tmp/tests_l2/r3/."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, contextlib, csv, datetime as dt, glob, hashlib, http.server, io, json, os, re, shutil, socket, subprocess, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, four_units, FakeStore, use_store, ...)
import l2t
import lib

UTC = dt.timezone.utc
TMP3 = os.path.join(l2t.TMPD, 'r3')
SMOKE_HOSTS = ('trade.cex.io', 'www.okx.com')
SECTION3_MODULES = ('minmove', 'hvgate', 'harvest', 'registry', 'learn28', 'seqtest', 'candlex', 'costs', 'measure', 'rangemodel', 'livebot', 'tf28', 'histstore', 'trials')
R16 = {'F-CRASH': 31, 'F-SLEEVE': 36, 'F-RISK': 75, 'F-FALLBACK': 68, 'F-CORECLAIM': 12, 'F-EXEC': 17, 'F-SHORT': 2, 'F-VOL': 49, 'F-DIST': 63,
       'F-MULTI': 11, 'descriptive': 6, 'deterministic': 250, 'vault_2025': 29, 'infrastructure': 29}

def epoch(*a): return int(dt.datetime(*a, tzinfo=UTC).timestamp())
def emin(*a): return epoch(*a) // 60

def TS(x, unit, tz='UTC'):
    t = pd.Timestamp(x).as_unit(unit)
    return t.tz_localize(tz) if tz else t

def fresh(name):
    d = os.path.join(TMP3, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d

def out_file_ok(name):
    """(exists, its .sha256 matches, the parsed JSON or None) of a final-run output in out/"""
    p = os.path.join(lib.OUT, name); h = os.path.join(lib.OUT, name.rsplit('.', 1)[0] + '.sha256')
    if not os.path.exists(p): return False, False, None
    ok = os.path.exists(h) and open(h).read().split()[0] == lib.sha256_file(p)
    return True, ok, json.load(open(p, encoding='utf-8'))


@contextlib.contextmanager
def patched(obj, name, value):
    old = getattr(obj, name); setattr(obj, name, value)
    try: yield
    finally: setattr(obj, name, old)


@contextlib.contextmanager
def no_sockets():
    """every new socket, connection or name lookup raises (and is counted): proves that a code path opens none"""
    hits = []
    def trip(*a, **k): hits.append(a[:1]); raise AssertionError('a socket was opened')
    olds = (socket.socket, socket.create_connection, socket.getaddrinfo)
    socket.socket = trip; socket.create_connection = trip; socket.getaddrinfo = trip
    try: yield hits
    finally: socket.socket, socket.create_connection, socket.getaddrinfo = olds


@contextlib.contextmanager
def only_local_sockets():
    """a connection or name lookup for any host other than 127.0.0.1 raises (and is counted): the fixture server stays reachable"""
    hits = []; old_gai, old_cc = socket.getaddrinfo, socket.create_connection
    def gai(host, *a, **k):
        if host not in ('127.0.0.1',): hits.append(('getaddrinfo', host)); raise AssertionError(f'name lookup for {host}')
        return old_gai(host, *a, **k)
    def cc(address, *a, **k):
        if address[0] not in ('127.0.0.1',): hits.append(('connect', address[0])); raise AssertionError(f'connection to {address[0]}')
        return old_cc(address, *a, **k)
    socket.getaddrinfo = gai; socket.create_connection = cc
    try: yield hits
    finally: socket.getaddrinfo, socket.create_connection = old_gai, old_cc


@contextlib.contextmanager
def no_processes():
    """every way to start a process raises (and is counted): subprocess.*, os.system, os.popen, os.exec*, os.spawn*, os.posix_spawn*"""
    hits = []
    def trip(*a, **k): hits.append(a[:1]); raise AssertionError('a process was started')
    targets = [(subprocess, n) for n in ('run', 'Popen', 'call', 'check_call', 'check_output', 'getoutput', 'getstatusoutput')] + \
              [(os, n) for n in ('system', 'popen', 'execv', 'execve', 'execvp', 'execvpe', 'spawnv', 'spawnvp', 'posix_spawn', 'posix_spawnp', 'fork') if hasattr(os, n)]
    olds = [(m, n, getattr(m, n)) for m, n in targets]
    for m, n in targets: setattr(m, n, trip)
    try: yield hits
    finally:
        for m, n, f in olds: setattr(m, n, f)


# ===================================================================================================================== L2-7 lib.dl
class Fixture:
    """a local HTTP fixture server on 127.0.0.1: records every request (method, path, headers, body) and answers by path:
    /ok, /json 200; /403 always 403; /429once 429 (Retry-After 1) then 200; /404 404; /500once 500 then 200; /500 always 500"""
    def __init__(self):
        self.log = []; self.count = {}; fx = self
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def _go(self):
                n = int(self.headers.get('Content-Length') or 0); body = self.rfile.read(n) if n else b''
                fx.log.append(dict(method=self.command, path=self.path, headers={k: v for k, v in self.headers.items()}, body=body))
                k = self.path.split('?')[0]; fx.count[k] = fx.count.get(k, 0) + 1; c = fx.count[k]
                code = {'/403': 403, '/404': 404, '/500': 500}.get(k, 200)
                if k == '/429once' and c == 1: code = 429
                if k == '/500once' and c == 1: code = 500
                # redirects (L2 fix round of R3): to a host outside the fixture list, to the fixture host itself, to an https host
                # outside the allow-list, in an endless chain, and of a POST
                loc = {'/redir-out': f'http://localhost:{fx.port}/landed', '/redir-in': f'http://127.0.0.1:{fx.port}/ok?via=redirect',
                       '/redir-https-out': 'https://example.com/landed', '/redir-loop': f'http://127.0.0.1:{fx.port}/redir-loop?n={c}',
                       '/redir-post': f'http://127.0.0.1:{fx.port}/ok?via=post'}.get(k)
                if loc: code = 302
                payload = json.dumps(dict(path=k, n=c)).encode()
                self.send_response(code)
                if loc: self.send_header('Location', loc)
                if code == 429: self.send_header('Retry-After', '1')
                self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(payload))); self.end_headers(); self.wfile.write(payload)
            do_GET = _go; do_POST = _go
        self.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); self.port = self.srv.server_address[1]
        self.th = threading.Thread(target=self.srv.serve_forever, daemon=True); self.th.start()
    def url(self, path): return f'http://127.0.0.1:{self.port}{path}'
    def close(self): self.srv.shutdown(); self.srv.server_close()


BROWSER_TOKENS = ('mozilla', 'chrome', 'safari', 'gecko', 'applewebkit', 'firefox', 'edge/', 'opera', 'msie', 'trident', 'python-urllib')

def identity_ok(ua):
    """the research-client identity rule of O16: names a research client, imitates no browser, carries no personal or account detail"""
    u = ua.lower()
    return ('research' in u and not any(t in u for t in BROWSER_TOKENS) and '@' not in u and not re.search(r'https?://', u)
            and not re.search(r'btc_bot|bot_live|0\.01|/home/|user', u))


def t_l2_7(R):
    fx = Fixture()
    try:
        def a():
            root = fresh('dl_headers'); slept = []
            with lib.dl_fixture(root):
                pg = lib.dl(fx.url('/ok?x=1'), sleep=slept.append); pp = lib.dl(fx.url('/json'), post=dict(pair='BTC-USD', pageSize=1), sleep=slept.append)
                log = [json.loads(x) for x in open(lib.DL_LOG)]
            g, p = fx.log[-2], fx.log[-1]
            gh, ph = {k.lower(): v for k, v in g['headers'].items()}, {k.lower(): v for k, v in p['headers'].items()}
            ua_ok = gh.get('user-agent') == lib.DL_USER_AGENT == ph.get('user-agent') and identity_ok(lib.DL_USER_AGENT)
            no_cookie = 'cookie' not in gh and 'cookie' not in ph and 'authorization' not in gh and 'authorization' not in ph
            no_key = not any(k.startswith('x-') for k in list(gh) + list(ph))
            ctype = 'content-type' not in gh and ph.get('content-type') == 'application/json' and g['method'] == 'GET' and p['method'] == 'POST'
            body_ok = json.loads(p['body']) == dict(pair='BTC-USD', pageSize=1)
            acc = gh.get('accept') == '*/*' and lib.dl_headers('trade.cex.io')['Accept'] == 'application/json' and lib.dl_headers('www.okx.com')['Accept'] == 'application/json' \
                and lib.dl_headers('data.binance.vision')['Accept'] == '*/*' and 'Content-Type' not in lib.dl_headers('www.okx.com')
            logged = len(log) == 2 and all(r['status'] == 'ok' and r['profile'] == lib.DL_PROFILE and r['user_agent'] == lib.DL_USER_AGENT and r['http'] == 200
                                           and r['sha256'] == lib.sha256_file(os.path.join(root, 'dl', r['file'])) and r['attempts'] == [200] for r in log)
            cached = os.path.exists(pg) and os.path.exists(pp) and pg.startswith(os.path.join(root, 'dl')) and not slept
            ok = ua_ok and no_cookie and no_key and ctype and body_ok and acc and logged and cached
            return ok, (f"the fixture server saw User-Agent {gh.get('user-agent')!r} on GET and POST (the identity rule of O16: a research client, no browser token, "
                        f"no personal or account detail: {identity_ok(lib.DL_USER_AGENT)}); no Cookie, Authorization or X- key header {no_cookie and no_key}; "
                        f"a JSON content type only on POST {ctype}, the POST body as sent {body_ok}; Accept per host (JSON APIs application/json, files */*) {acc}; "
                        f"one log line a download with profile {lib.DL_PROFILE}, HTTP status, attempts and the file's SHA-256 {logged}; files cached under the fixture cache {cached}")
        R.run('L2-7a', 'local fixture server checks headers (the research-client identity; no cookie or key; JSON content type only on POST) and the log line', a)

        def b():
            root = fresh('dl_disallowed'); errs = {}
            with lib.dl_fixture(root), no_sockets() as hits:
                for u in ('https://example.com/a', 'https://trade.cex.io.example.net/x', 'https://user@example.org/x', 'http://trade.cex.io/api/x', 'ftp://www.okx.com/x'):
                    try: lib.dl(u); errs[u] = None
                    except RuntimeError as e: errs[u] = str(e)
            ok = all(errs[u] and ('host not allowed' in errs[u] or 'only https' in errs[u]) for u in errs) and not hits and not os.path.exists(os.path.join(root, 'downloads.jsonl'))
            return ok, (f"5 URLs (3 hosts outside the allow-list, 1 plain-http and 1 ftp URL to allowed hosts) refused: {sum(bool(v) for v in errs.values())}; "
                        f"sockets opened {len(hits)} (socket.socket, create_connection and getaddrinfo patched to raise); nothing logged {not os.path.exists(os.path.join(root, 'downloads.jsonl'))}")
        R.run('L2-7b', 'a disallowed host raises before any socket', b)

        def c():
            root = fresh('dl_cached'); u = 'https://www.okx.com/api/v5/public/time'
            with lib.dl_fixture(root):
                p = lib.dl_cache_path(u); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b'{"code":"0","data":[]}')
                with no_sockets() as hits: q = lib.dl(u)
            ok = q == p and not hits and not os.path.exists(os.path.join(root, 'downloads.jsonl'))
            return ok, f'a file already in the cache is returned ({q == p}) with sockets opened {len(hits)} and no log line {not os.path.exists(os.path.join(root, "downloads.jsonl"))}'
        R.run('L2-7c', 'a cached file makes no request', c)

        def d():
            v11log = os.path.join(l2t.V011, 'out', 'downloads.jsonl')
            pages = [json.loads(x) for x in open(v11log) if 'lending-rate-history' in x]
            src = os.path.join(lib.V011_DLCACHE)
            have = [r for r in pages if os.path.isfile(os.path.join(src, r['file']))]
            if len(have) != len(pages): return False, f'V0.11 cached lending pages present {len(have)} of {len(pages)} (read-only, {src})'
            root = fresh('okx_b6')
            for r in pages:
                dst = os.path.join(root, 'dl', r['file']); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(os.path.join(src, r['file']), dst)
            hash_ok = all(lib.sha256_file(os.path.join(root, 'dl', r['file'])) == r['sha256'] for r in pages)
            with lib.dl_fixture(root), no_sockets() as hits: x = lib.okx_lending('USDT')
            ts = lib.epoch_ms(x.index); ref = pd.read_csv(os.path.join(l2t.V011, 'cache', 'b6_okx_lending.csv'))
            # S3 (D-V12-L2-1 item 4; L2 fix round of R3): B6's history runs past 2025-12-08. Without an open vault lib.okx_lending cuts its
            # rows at 2025-12-08 and the stored csv is cut the same way here before anything is compared; under an open vault (the
            # acceptance run) both sides are whole.
            closed = lib.s3_batch() is None
            if closed: ref = ref[ref.ts.values.astype(np.int64) < lib.epoch_ms(lib.S3[0])]
            pre = bool(len(ts) and (not closed or ts.max() < lib.epoch_ms(lib.S3[0])))
            same_ts = len(ts) == len(ref) and np.array_equal(ts, ref.ts.values.astype(np.int64))
            same_v = same_ts and np.array_equal(x.rate.values, ref.rate.values) and np.array_equal(x.lendingRate.values, ref.lendingRate.values)
            mx = float(max(np.abs(x.rate.values - ref.rate.values).max(), np.abs(x.lendingRate.values - ref.lendingRate.values).max())) if same_ts else None
            ok = hash_ok and same_ts and same_v and not hits and pre
            span = 'the rows before 2025-12-09 only (no vault open: both sides cut before the comparison)' if closed else f'every row (vault open: {lib.s3_batch()})'
            return ok, (f"B6's {len(pages)} cached OKX lending pages (V0.11's download cache, hashes as logged {hash_ok}) parsed by V0.12's lib.okx_lending through lib.dl "
                        f"with no socket ({len(hits)} opened), compared on {span}: {len(ts):,} hourly rows, time stamps equal to cache/b6_okx_lending.csv {same_ts}, "
                        f"both rate columns equal {same_v} (max |difference| {mx}); no row of S3 on either side {pre}")
        R.run('L2-7d', "B6's OKX lending parses identically (equality with research_V0.11/cache/b6_okx_lending.csv)", d)

        def e():
            root = fresh('dl_refused'); slept = []; res = {}
            with lib.dl_fixture(root):
                n0 = fx.count.get('/403', 0)
                try: lib.dl(fx.url('/403'), sleep=slept.append); res['403'] = 'returned'
                except lib.DownloadRefused as ex: res['403'] = (ex.code, ex.attempts)
                n403 = fx.count.get('/403', 0) - n0
                p = lib.dl(fx.url('/429once'), sleep=slept.append); res['429once'] = json.loads(open(p).read())
                try: lib.dl(fx.url('/404'), sleep=slept.append); res['404'] = 'returned'
                except FileNotFoundError: res['404'] = 'FileNotFoundError'
                p = lib.dl(fx.url('/500once'), retries=1, sleep=slept.append); res['500once'] = json.loads(open(p).read())
                n5 = fx.count.get('/500', 0)
                try: lib.dl(fx.url('/500'), retries=0, sleep=slept.append); res['500'] = 'returned'
                except RuntimeError as ex: res['500'] = 'error'
                n500 = fx.count.get('/500', 0) - n5
                log = [json.loads(x) for x in open(lib.DL_LOG)]
            st = [(r['url'].split(str(fx.port))[1], r['status'], r.get('attempts')) for r in log]
            ok = (res['403'] == (403, [403, 403]) and n403 == 2 and res['429once'] == dict(path='/429once', n=2) and res['404'] == 'FileNotFoundError'
                  and res['500once'] == dict(path='/500once', n=2) and res['500'] == 'error' and n500 == 1
                  and st == [('/403', 'refused', [403, 403]), ('/429once', 'ok', [429, 200]), ('/404', 'not_found', [404]), ('/500once', 'ok', [500, 200]), ('/500', 'error', [500])]
                  and slept[:2] == [lib.DL_BACKOFF_S, 1.0])
            return ok, (f"403: one backoff ({slept[0] if slept else None} s) and one more attempt, then refused (DownloadRefused, attempts {res['403'][1] if isinstance(res['403'], tuple) else res['403']}, "
                        f"{n403} requests); 429 then 200: the backoff honours Retry-After ({slept[1] if len(slept) > 1 else None} s) and the second attempt is kept; 404 raises at once; "
                        f"500 then 200 with retries=1 kept; 500 with retries=0 (the smoke page's setting) fails after {n500} request; log statuses {st}")
        R.run('L2-7e', 'one backoff on 403/429, then "refused" (logged, nothing substituted); 404 and transient errors as written', e)

        def g_redirect():
            # L2 fix round of R3 (the verifier's serious finding): the allow-list and the https rule hold for every redirect hop
            root = fresh('dl_redirect'); res = {}; seen0 = len(fx.log)
            with lib.dl_fixture(root), only_local_sockets() as outside:
                for nm, kw in (('out', dict(url=fx.url('/redir-out'))), ('https_out', dict(url=fx.url('/redir-https-out'))), ('loop', dict(url=fx.url('/redir-loop'))),
                               ('post', dict(url=fx.url('/redir-post'), post=dict(a=1))), ('in', dict(url=fx.url('/redir-in')))):
                    try: pth = lib.dl(sleep=lambda s_: None, retries=0, **kw); res[nm] = ('returned', json.loads(open(pth).read()))
                    except Exception as ex: res[nm] = (type(ex).__name__, str(ex)[:160])
                log = [json.loads(x) for x in open(lib.DL_LOG)] if os.path.exists(lib.DL_LOG) else []
                cached = sorted(os.listdir(os.path.join(root, 'dl', '127.0.0.1'))) if os.path.isdir(os.path.join(root, 'dl', '127.0.0.1')) else []
            paths = [x['path'] for x in fx.log[seen0:]]
            landed = [p_ for p_ in paths if p_.startswith('/landed')]
            refused = all(res[k][0] == 'DownloadRedirectRefused' for k in ('out', 'https_out', 'loop', 'post'))
            why = 'host not allowed: localhost' in res['out'][1] and 'host not allowed: example.com' in res['https_out'][1] and 'redirects' in res['loop'][1] and 'POST' in res['post'][1]
            followed = res['in'][0] == 'returned' and res['in'][1].get('path') == '/ok' and '/ok?via=redirect' in paths and '/ok?via=post' not in paths
            n_loop = sum(p_.startswith('/redir-loop') for p_ in paths)
            st = {r['url'].split(str(fx.port))[1]: r for r in log}
            log_ok = (len(log) == 5 and all(st[k]['status'] == 'redirect_refused' and st[k]['http'] == 302 for k in ('/redir-out', '/redir-https-out', '/redir-loop', '/redir-post'))
                      and st['/redir-out']['refused_target'].endswith('/landed') and st['/redir-out']['hosts'] == ['127.0.0.1'] and st['/redir-out']['final_url'] is None
                      and st['/redir-in']['status'] == 'ok' and st['/redir-in']['redirects'] == [[302, fx.url('/ok?via=redirect')]] and st['/redir-in']['final_url'] == fx.url('/ok?via=redirect')
                      and st['/redir-in']['hosts'] == ['127.0.0.1'] and len(st['/redir-loop']['redirects']) == lib.DL_MAX_REDIRECTS + 1)
            ok = refused and why and not landed and not outside and followed and n_loop == lib.DL_MAX_REDIRECTS + 1 and log_ok and len(cached) == 1
            return ok, (f"a 302 to a host outside the list (http://localhost/landed): {res['out'][0]} ({res['out'][1][:70]}); the server saw {len(landed)} request(s) for /landed; "
                        f"a 302 to https://example.com: {res['https_out'][0]}; sockets or name lookups for a host other than 127.0.0.1: {len(outside)}; an endless chain ends after "
                        f"{n_loop - 1} followed hops ({res['loop'][0]}); a redirected POST is not sent again ({res['post'][0]}); a 302 to the fixture host itself is followed "
                        f"{followed}; log lines (status, redirects, final_url, hosts, refused_target) as written {log_ok}; files cached {len(cached)} (the followed one only)")
        R.run('L2-7g', 'a redirect is checked like a first URL on every hop: a disallowed host raises before any socket to it; the log names the hops', g_redirect)

        def h_handler():
            hd = lib._DlRedirect(False, []); rq = lambda u, m='GET': __import__('urllib.request').request.Request(u, method=m, headers=lib.dl_headers('www.okx.com'))
            out = {}
            for nm, src, tgt in (('http', 'https://www.okx.com/a', 'http://trade.cex.io/x'), ('host', 'https://www.okx.com/a', 'https://okx.com.example.net/x'),
                                 ('ftp', 'https://www.okx.com/a', 'ftp://www.okx.com/x'), ('ok', 'https://www.okx.com/a', 'https://trade.cex.io/y')):
                hd.chain[:] = []
                try: q = hd.redirect_request(rq(src), None, 301, 'Moved', {}, tgt); out[nm] = (q.full_url, q.get_method(), dict(q.header_items()))
                except lib.DownloadRedirectRefused as ex: out[nm] = ('refused', ex.why)
            okq = out['ok']; hdr = {k.lower(): v for k, v in okq[2].items()} if okq[0] != 'refused' else {}
            good = (all(out[k][0] == 'refused' for k in ('http', 'host', 'ftp')) and okq[0] == 'https://trade.cex.io/y' and okq[1] == 'GET' and hdr.get('user-agent') == lib.DL_USER_AGENT
                    and 'cookie' not in hdr and 'authorization' not in hdr and 'content-type' not in hdr)
            chk = {}
            for u in ('https://www.okx.com/x', 'http://www.okx.com/x', 'https://example.com/x'):
                try: lib._dl_check_url(u); chk[u] = 'allowed'
                except RuntimeError as ex: chk[u] = str(ex)[:40]
            good = good and chk['https://www.okx.com/x'] == 'allowed' and 'only https' in chk['http://www.okx.com/x'] and 'host not allowed' in chk['https://example.com/x']
            return good, (f"outside the tests' fixture mode a hop to plain http, to a host outside the allow-list or to ftp is refused {[out[k][0] for k in ('http', 'host', 'ftp')]}; "
                          f"a hop to an allowed https host becomes a GET with the research identity and no cookie, key or content type ({okq[0]}); lib._dl_check_url: {chk}")
        R.run('L2-7h', "the redirect rule outside the fixture: https and the allow-list on every hop; the followed hop carries the research client's headers only", h_handler)
    finally:
        fx.close()

    def i_identity():
        st = lib.dl_identity_status(); root = fresh('dl_identity'); lg = os.path.join(root, 'log.jsonl')
        open(lg, 'w').write('\n'.join(json.dumps(x) for x in (
            dict(url='https://fred.stlouisfed.org/graph/fredgraph.csv?id=X', profile=lib.DL_PROFILE, status='refused', http=403, attempts=[403, 403]),
            dict(url='https://www.deribit.com/api/v2/public/x', profile='another-profile', status='ok', http=200))) + '\n')
        syn = lib.dl_identity_status(lg)
        src = open(os.path.join(l2t.R12, 'lib.py'), encoding='utf-8').read()
        ok = (all(st[h]['status'] == 'accepted' for h in SMOKE_HOSTS) and st['fred.stlouisfed.org']['status'] == 'not requested yet' and 'FRED refuses unknown ones' in st['fred.stlouisfed.org']['v011_note']
              and sorted(st) == sorted(lib.ALLOWED_HOSTS) and syn['fred.stlouisfed.org']['status'] == 'refused' and syn['www.deribit.com']['status'] == 'not requested yet'
              and 'FRED refuses unknown ones' in src)
        return ok, (f"lib.dl_identity_status() from out/downloads.jsonl: {{{', '.join(f'{h}: {v['status']}' for h, v in st.items())}}}; FRED carries V0.11's note "
                    f"({st['fred.stlouisfed.org']['v011_note'][:60]}...); on a synthetic log a refused host reads 'refused' and another profile's request does not count: "
                    f"{syn['fred.stlouisfed.org']['status']}, {syn['www.deribit.com']['status']}")
    R.run('L2-7i', "which hosts have been seen to accept the research identity (the smoke hosts only); FRED's V0.11 note is kept and reported", i_identity)

    def f():
        src = open(os.path.join(l2t.R12, 'lib.py'), encoding='utf-8').read()
        seg = src[src.index('# ------------------------------------------------------------------ the logged download helper'):src.index('# ------------------------------------------------------------------ 2. loaders of 2.1')]
        ok = all(t in seg for t in ('D-B6-10', 'D-B5-1', 'L2-7', 'O16'))
        return ok, 'the dl section names the V0.11 deviations that found the defect (D-B6-10, D-B5-1, B10 U2), the item L2-7 and the owner decision O16: ' + str(ok)
    R.run('L2-7-comments', 'the fix carries comments naming the V0.11 deviations', f)

    ex1, ok1, terms = out_file_ok('venue_api_terms.json'); ex2, ok2, smoke = out_file_ok('smoke_pages.json')
    if not (ex1 and ex2):
        R.deferred('L2-7-terms', "the venues' API terms checked and recorded before any request", 'l2_smoke.py has not run yet (out/venue_api_terms.json)')
        R.deferred('L2-7-smoke', 'one logged smoke page per host (trade.cex.io, www.okx.com); a refused smoke page ends the attempt ("not run")', 'l2_smoke.py has not run yet (out/smoke_pages.json)')
    else:
        def g():
            hosts_ok = sorted(terms['hosts']) == sorted(SMOKE_HOSTS)
            read = {h: terms['hosts'][h]['terms_read'] for h in SMOKE_HOSTS}; dec = {h: terms['hosts'][h]['decision'] for h in SMOKE_HOSTS}
            before = all(terms['recorded_utc'] <= smoke['hosts'][h].get('sent_utc', '9999') for h in SMOKE_HOSTS)
            consistent = all((dec[h] == 'send') == bool(read[h]) for h in SMOKE_HOSTS)
            first = ok1 and hosts_ok and before and consistent
            # L2 fix round of R3 (the verifier's finding): terms_read was written by hand and three pages were read on cex.io, outside the
            # allowed hosts. The addendum (l2_terms_fix1.py; the first record is unchanged) lists every page with its host; this check
            # recomputes from the page URLs which pages are on the allowed hosts and whether the venue's API terms were read in full there.
            ex3, ok3, add = out_file_ok('venue_api_terms_fix1.json')
            if not ex3: return False, f"the first record holds {first} (terms read {read}, set by hand); out/venue_api_terms_fix1.json (the pages by host) is missing"
            per = {}; same_pages = True
            for h in SMOKE_HOSTS:
                A = add['hosts'][h]; pg = A['pages']
                same_pages = same_pages and [(x['url'], x['read']) for x in pg] == [(x['url'], x['read']) for x in terms['hosts'][h]['pages_read']]
                on = [urllib_host(x['url']) in lib.ALLOWED_HOSTS for x in pg]
                outside = [x['url'] for x, o in zip(pg, on) if not o]; full = [x['url'] for x, o in zip(pg, on) if o and x['read'] is True]
                api = any(o and x['read'] is True and x['kind'] == 'api_terms' for x, o in zip(pg, on))
                per[h] = dict(flags=[x['on_allowed_host'] for x in pg] == on and all(x['kind'] in ('api_terms', 'general_terms', 'api_documentation') for x in pg),
                              outside=A['pages_outside_the_allowed_hosts'] == outside, full=A['pages_on_the_allowed_hosts_read_in_full'] == full,
                              derived=A['api_terms_read_in_full_from_the_allowed_hosts'] == api, send_supported=(dec[h] == 'send') == api, n_outside=len(outside), n_full=len(full),
                              gaps=len(A['not_read']) > 0 or all(x['read'] is True for x in pg))
            own = open(os.path.join(l2t.R12, 'L2_OWNER_SESSION.md'), encoding='utf-8').read()
            dev = add['deviation'] == 'D-V12-L2-8' and f"**{add['deviation']}" in own and add['first_record']['sha256'] == lib.sha256_file(os.path.join(lib.OUT, 'venue_api_terms.json'))
            log = [json.loads(x) for x in open(os.path.join(lib.OUT, 'downloads.jsonl'))]
            no_more = all(sum(urllib_host(r['url']) == h for r in log) == 1 for h in SMOKE_HOSTS) and 'none' in add['requests_in_the_fix_round']
            good = first and ok3 and same_pages and all(all(v[k] for k in ('flags', 'outside', 'full', 'derived', 'send_supported', 'gaps')) for v in per.values()) and dev and no_more
            return good, (f"out/venue_api_terms.json hashed {ok1}, recorded at {terms['recorded_utc']}, before every smoke request {before} (terms read {read}, decision {dec}); the addendum "
                          f"out/venue_api_terms_fix1.json hashed {ok3} lists the same pages {same_pages} by host; recomputed from the URLs: pages outside the allowed hosts "
                          f"{ {h: v['n_outside'] for h, v in per.items()} }, pages on the allowed hosts read in full { {h: v['n_full'] for h, v in per.items()} }; the venue's API terms read in full "
                          f"from the allowed hosts equals the addendum's value { {h: v['derived'] for h, v in per.items()} } and supports each 'send' { {h: v['send_supported'] for h, v in per.items()} }; "
                          f"what stayed unread is listed; the departure is deviation {add['deviation']} in L2_OWNER_SESSION.md {dev}; no request since the two smoke pages {no_more}")
        R.run('L2-7-terms', "the venues' API terms checked and recorded before any request; the pages by host, and what was read outside the allowed hosts (addendum)", g)

        def h():
            log = [json.loads(x) for x in open(os.path.join(lib.OUT, 'downloads.jsonl'))] if os.path.exists(os.path.join(lib.OUT, 'downloads.jsonl')) else []
            per = {hh: [r for r in log if urllib_host(r['url']) == hh] for hh in SMOKE_HOSTS}
            other = [r for r in log if urllib_host(r['url']) not in SMOKE_HOSTS]
            one = all(len(per[hh]) == (1 if smoke['hosts'][hh]['status'] != 'not sent' else 0) for hh in SMOKE_HOSTS)
            prof = all(r['profile'] == lib.DL_PROFILE and r['user_agent'] == lib.DL_USER_AGENT for v in per.values() for r in v)
            attempts = all(len(r.get('attempts', [])) <= 2 for v in per.values() for r in v)
            notrun = all((smoke['hosts'][hh]['status'] == 'accepted') or smoke['hosts'][hh]['data'] == 'not run' for hh in SMOKE_HOSTS)
            ok = ok2 and one and prof and attempts and not other and notrun
            return ok, (f"out/smoke_pages.json hashed {ok2}; outcome per host {{{', '.join(f'{hh}: {smoke['hosts'][hh]['status']}' for hh in SMOKE_HOSTS)}}}; "
                        f"exactly one logged request per host in out/downloads.jsonl {one} (at most one backoff retry inside it {attempts}), the research profile {prof}; "
                        f"no other host logged by L2 {not other}; a refused or failed page is recorded 'not run' {notrun}")
        R.run('L2-7-smoke', 'one logged smoke page per host (trade.cex.io, www.okx.com); a refused smoke page ends the attempt ("not run")', h)


def urllib_host(u):
    import urllib.parse
    return urllib.parse.urlparse(u).hostname


# ===================================================================================================================== L2-16 the snapshot
def t_l2_16(R):
    def a():
        r = lib.snapshot_check(import_all=True)
        return r['ok'], (f"hashes match out/app_snapshot.sha256 {not r['hash_mismatch']} ({r['hash_files']} files, none missing or extra); PROVENANCE.json names commit "
                         f"{r['commit']} {r['commit_ok']}; every module a byte copy of cache/app_src_fac90a9 {r['source_copy_ok']}; the research code's snap() literals "
                         f"{r['snap_literals']} all in the snapshot {not r['snap_literals_outside']}; {len(r['imported'])} bot modules in sys.modules, all from the snapshot "
                         f"{not r['imported_outside_snapshot']}; app/ on sys.path {r['app_on_sys_path']}; the walk over the snapshot reaches exactly its {len(lib.snapshot_modules())} "
                         f"modules {r['closure_equal']} (edges outside {r['edges_outside']}), reproduced from the source tree {r['walk_reproduced_from_source']}; "
                         f"computed dynamic imports listed {[(d[0], d[1]) for d in r['dynamic_unresolved']]}")
    R.run('L2-16a', 'A8 analogue: hashes match; every lib import of a bot module resolves to the snapshot; the walk finds no import outside it', a)

    def b():
        P = json.load(open(lib.SNAP_PROV, encoding='utf-8')); mods = set(P['modules'])
        need = set(SECTION3_MODULES); roots = set(P['roots'])
        today = set(lib.snapshot_roots())                       # the roots the research code has today (snap() literals included)
        ok = need <= mods and need <= roots and today <= mods and set(lib.SNAP_ROOTS) <= roots and P['source_commit'] == 'fac90a9837f3150b071358ae8dbf613756a8b36f' \
            and P['source_txt_sha256'] == lib.sha256_file(os.path.join(lib.SNAP_SRC, 'SOURCE.txt')) and 'engine' not in mods
        return ok, (f"roots ({len(roots)}): {sorted(roots)}; closure ({len(mods)}): {sorted(mods)}; the 14 modules section 3 names all in it {need <= mods}; "
                    f"every root of today's research code (lib.snapshot_roots(), snap() literals included) in the snapshot {today <= mods}; provenance names commit {P['source_commit']} and SOURCE.txt's hash; "
                    f"app/engine.py not a root ({P['not_roots'].get('engine', '')[:60]}...)")
    R.run('L2-16b', 'the list printed: every V0.12 entry import as a root, at least the modules section 3 names; the source commit recorded', b)

    def c():
        d = fresh('walk'); files = {
            'a.py': 'import os\nimport b\nfrom c import x as y\n',
            'b.py': 'def f():\n    import d\n    return d\n',
            'c.py': 'import importlib\ntry:\n    import e\nexcept ImportError:\n    e = None\nx = importlib.import_module("f")\n',
            'd.py': 'class K:\n    def m(self):\n        from g import h\n        return h\n',
            'e.py': 'import numpy\n', 'f.py': '', 'g.py': 'h = 1\n', 'z.py': 'import a\n',
            'w.py': 'import importlib\nfor m in ("q",):\n    importlib.import_module(m)\n', 'q.py': ''}
        for k, v in files.items(): open(os.path.join(d, k), 'w').write(v)
        g = lib.import_graph(d, ['a', 'w'])
        ok = g['modules'] == ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'w'] and g['external'].get('a') == ['os'] and g['external'].get('e') == ['numpy'] \
            and [x[0] for x in g['dynamic']] == ['w'] and g['missing_roots'] == [] and lib.import_graph(d, ['nope'])['missing_roots'] == ['nope']
        scopes = {(m, t): sc for m, v in g['edges'].items() for t, _, sc, _ in v}
        ok = ok and scopes[('b', 'd')] == 'nested' and scopes[('d', 'g')] == 'nested' and scopes[('c', 'e')] == 'module' and scopes[('c', 'f')] == 'module'
        return ok, (f"a synthetic tree: from roots a and w the walk reaches {g['modules']} (a module-level import, an import inside a function, one inside a method, one "
                    f"inside try/except and importlib.import_module with a literal name are all followed; z, which only imports a, and q, reached only by a computed name, "
                    f"are not); the computed import in w is listed {g['dynamic']}; a missing root is reported")
    R.run('L2-16c', 'the import-graph walk follows every import at any depth and lists computed dynamic imports', c)

    def d():
        app = {f[:-3] for f in os.listdir(lib.SNAP_SRC) if f.endswith('.py')}; bad = []
        for p in lib.research_files():
            tree = ast.parse(open(p, encoding='utf-8').read())
            for n in ast.walk(tree):
                names = [a.name.split('.')[0] for a in n.names] if isinstance(n, ast.Import) else ([n.module.split('.')[0]] if isinstance(n, ast.ImportFrom) and n.module and not n.level else [])
                bad += [(os.path.relpath(p, l2t.R12), n.lineno, x) for x in names if x in app]
        import l2scan
        audit = [p for p in lib.research_files() if re.search(r'\.\s*audit\s*\(', l2scan.blank_strings_comments(open(p, encoding='utf-8').read()))]
        ok = not bad and not audit
        return ok, (f"{len(lib.research_files())} research files import no bot module except through lib.snap(): direct imports of app module names {bad}; "
                    f"none calls costs.audit (the one computed dynamic import of the snapshot) {not audit}")
    R.run('L2-16d', 'every lib import of a bot module goes through lib.snap (no direct import statement in the research code)', d)

    def e():
        old = os.environ.get('BOT_HOME'); os.environ['BOT_HOME'] = l2t.ROOT
        try:
            try: lib._snap_path(); raised = False
            except RuntimeError: raised = True
        finally:
            if old is None: os.environ.pop('BOT_HOME', None)
            else: os.environ['BOT_HOME'] = old
        cfg = os.path.exists(os.path.join(lib.CACHE, 'config.json'))
        CX = lib.snap('cexapi'); RG = lib.snap('registry')
        home_ok = os.path.abspath(RG._home()) == os.path.abspath(lib.CACHE) and not cfg
        return raised and home_ok, (f"with BOT_HOME set, lib refuses to import a bot module {raised}; without it registry._home() and cexapi's config lookup resolve to "
                                    f"research_V0.12/cache {home_ok}, which holds no config.json {not cfg}")
    R.run('L2-16e', "the bot home stays invisible to the snapshot (BOT_HOME refused; config.json never read)", e)

    def f():
        ex, ok, k5 = out_file_ok('app_snapshot_k5.json')
        if not ex: return False, 'out/app_snapshot_k5.json missing'
        reg = [json.loads(x) for x in open(lib.REGISTER) if 'L2-16 K5' in x]
        st = [r['status'] for r in reg]
        first = ok and k5['ok'] and st[:2] == ['registered', 'passed'] and all(r.get('prereg', '').startswith('research_V0.12/PREREG.md#L2.1@') for r in reg)
        # L2 fix round of R3: the snapshot gained its data file (guard_curve.json) in a registered fix run, and K5 was run again on it; the
        # first build's hash list is kept (out/app_snapshot_build1.sha256) and the first K5 record still describes it
        ex2, ok2, k5b = out_file_ok('app_snapshot_k5_fix1.json')
        if not ex2: return False, f"the first K5 record holds {first}; out/app_snapshot_k5_fix1.json (K5 on the snapshot with its data file) is missing"
        b1 = os.path.join(lib.OUT, 'app_snapshot_build1.sha256')
        kept = os.path.exists(b1) and lib.sha256_file(b1) == k5['app_snapshot_sha256_file_sha256'] and len(lib.read_hash_file(b1)) == k5['hash_files']
        now = (ok2 and k5b['ok'] and k5b['app_snapshot_sha256_file_sha256'] == lib.sha256_file(lib.SNAP_HASHES) and k5b['data_files'] == sorted(lib.SNAP_DATA)
               and not k5b['module_folder_reads_unresolved'] and k5b['hash_files'] == len(lib.read_hash_file(lib.SNAP_HASHES)))
        fix = [json.loads(x) for x in open(lib.REGISTER) if 'L2-16 fix (R3 fix round)' in x]
        reg_ok = st == ['registered', 'passed', 'registered', 'passed'] and [r['status'] for r in fix] == ['registered', 'ran']
        # the first build stays verifiable in full: every file of its hash list is unchanged today, except PROVENANCE.json, whose first-build
        # bytes are reproduced from the amended file (the keys the amendment added and the note it appended dropped) with the hash that list holds
        P = json.load(open(lib.SNAP_PROV, encoding='utf-8')); A = (P.get('amendments') or [{}])[0]
        h1 = lib.read_hash_file(b1) if os.path.exists(b1) else {}; h2 = lib.read_hash_file(lib.SNAP_HASHES); prov = os.path.relpath(lib.SNAP_PROV, lib.HERE).replace(os.sep, '/')
        Q = {k: v for k, v in P.items() if k not in A.get('added', {}).get('provenance_keys', [])}; Q['notes'] = list(Q.get('notes', []))[:-1]
        first_prov = hashlib.sha256((json.dumps(Q, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')).hexdigest()
        added = sorted(os.path.basename(k) for k in set(h2) - set(h1))
        intact = (len(h1) > 0 and sorted(k for k in h1 if h1[k] != h2.get(k)) == [prov] and added == sorted(lib.SNAP_DATA)
                  and first_prov == h1.get(prov) == A.get('first_build', {}).get('provenance_sha256') and A.get('first_build', {}).get('hash_list_sha256') == lib.sha256_file(b1))
        return first and kept and now and reg_ok and intact, (
            f"the first K5 run (l2_register.py): out/app_snapshot_k5.json hashed {ok}, ok {k5['ok']} on {k5['hash_files']} files; the first build's hash list kept in "
            f"out/app_snapshot_build1.sha256 with the hash that record names {kept}; every file of that list is unchanged today except PROVENANCE.json, whose first-build bytes "
            f"are reproduced from the amended file (added keys and the appended note dropped) with the hash the list holds; files added since: {added} {intact}; "
            f"the fix run (l2_snapshot.py --fix1) registered before it changed the snapshot "
            f"{[r['status'] for r in fix]}; K5 again on the snapshot with its data file: out/app_snapshot_k5_fix1.json hashed {ok2}, ok {k5b['ok']} on {k5b['hash_files']} files, "
            f"data files {k5b['data_files']}, unresolved module-folder reads {k5b['module_folder_reads_unresolved']}; K5 register lines {st}")
    R.run('L2-16f', 'K5: the snapshot check registered and passed, on the first build and again on the snapshot with its data file (fix round of R3)', f)

    def g():
        # L2 fix round of R3 (verifier: LiveBot.__init__ reads guard_curve.json from the snapshot folder and runs without its guard when it is missing)
        P = json.load(open(lib.SNAP_PROV, encoding='utf-8')); D = P.get('data_files') or {}
        LB = lib.snap('livebot'); pth = os.path.join(os.path.dirname(os.path.abspath(LB.__file__)), 'guard_curve.json')      # the path LiveBot.__init__ builds
        cur = LB.load_curve(pth)
        src = os.path.join(lib.SNAP_SRC, 'guard_curve.json')
        copy = os.path.isfile(pth) and (not os.path.isfile(src) or lib.sha256_file(src) == lib.sha256_file(pth)) and D.get('guard_curve.json', {}).get('sha256') == (lib.sha256_file(pth) if os.path.isfile(pth) else None)
        usable = isinstance(cur, dict) and all(k in cur and isinstance(cur[k].get('curve'), list) and len(cur[k]['curve']) > 0 for k in ('halt', 'warn'))
        floor = usable and LB.floor_at(cur['halt']['curve'], 30.) is not None
        # the scan that finds such reads, on a synthetic module
        d = fresh('reads'); m = os.path.join(d, 'm.py')
        open(m, 'w').write("import os, sys, json\nHERE = os.path.dirname(os.path.abspath(__file__))\nHOME = os.path.dirname(HERE)\nsys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))\n"
                           "def a(): return json.load(open(os.path.join(HERE, 'data.json')))\n"
                           "def b(): return open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sub', 'x.csv'))\n"
                           "def c(n): return os.path.join(HOME, 'state', n)\n"
                           "def e(): return os.path.join(os.environ.get('BOT_HOME') or os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'config.json')\n"
                           "def f(x): return os.path.join(x, 'not_module_relative.json')\n")
        got = [(x[1], x[2]) for x in lib.module_file_reads(m)]
        scan = got == [(1, 'data.json'), (1, 'sub/x.csv'), (2, None), (2, 'config.json')]
        real = sorted({(mm, x[1], x[2]) for mm in P['modules'] for x in lib.module_file_reads(os.path.join(lib.SNAP, mm + '.py'))})
        own = [(mm, f_) for mm, dep, f_ in real if dep == 1]
        covered = all(f_ in D or f_ in (P.get('data_reads_not_copied') or {}) for _, f_ in own)
        ok = copy and usable and floor and scan and covered and own == [('livebot', 'guard_curve.json'), ('policy', 'engine.py')] and 'engine.py' not in os.listdir(lib.SNAP)
        return ok, (f"guard_curve.json is in the snapshot as a hashed byte copy of the source tree's file {copy}; livebot.load_curve on the path LiveBot.__init__ builds returns the "
                    f"halt and warn curves {usable} (floor_at works on them {floor}); lib.module_file_reads on a synthetic module finds own-folder reads (depth 1), bot-home reads (depth 2) and "
                    f"no other join {scan}; on the snapshot's modules the own-folder reads are {own}, each copied or listed as not copied with its reason {covered} "
                    f"(engine.py is not copied: a .py file there would be importable)")
    R.run('L2-16g', 'the snapshot holds the data file its livebot module loads from its own folder (guard_curve.json); such reads are found by a scan', g)

    def h():
        # L2 fix round of R3 (verifier: snapshot_check needs the gitignored cache/app_src_fac90a9, so K5 cannot be re-verified from a clean checkout)
        with patched(lib, 'SNAP_SRC', os.path.join(lib.CACHE, 'no_such_source_tree')): r = lib.snapshot_check(import_all=False)
        full = lib.snapshot_check(import_all=False)
        # a tampered copy without the source tree: one module changed and the hash list changed with it, so only PROVENANCE.json's record of the source can tell
        d = fresh('snap_tamper'); sn = os.path.join(d, 'app_snapshot'); shutil.copytree(lib.SNAP, sn, ignore=shutil.ignore_patterns('__pycache__'))
        open(os.path.join(sn, 'seqtest.py'), 'a').write('\n# changed\n')
        hf = os.path.join(d, 'app_snapshot.sha256')
        open(hf, 'w').write(''.join(f'{lib.sha256_file(os.path.join(sn, f_))}  {os.path.relpath(os.path.join(sn, f_), l2t.R12)}\n' for f_ in sorted(os.listdir(sn)) if os.path.isfile(os.path.join(sn, f_))))
        with patched(lib, 'SNAP', sn), patched(lib, 'SNAP_PROV', os.path.join(sn, 'PROVENANCE.json')), patched(lib, 'SNAP_HASHES', hf), patched(lib, 'SNAP_SRC', os.path.join(d, 'none')):
            t = lib.snapshot_check(import_all=False)
        ok = (r['ok'] and r['source_tree_present'] is False and r['source_copy_ok'] and r['walk_reproduced_from_source'] and full['ok'] and full['source_tree_present'] is True
              and not t['ok'] and not t['hash_mismatch'] and t['source_copy_ok'] is False)
        return ok, (f"without cache/app_src_fac90a9 (a clean checkout) lib.snapshot_check holds {r['ok']}: the modules against the source hashes PROVENANCE.json recorded {r['source_copy_ok']}, "
                    f"the walk against its recorded edges {r['walk_reproduced_from_source']} ({r['source_checked_against'][:50]}...); with the source tree it holds {full['ok']}; a copy "
                    f"with one module changed and the hash list changed to match fails without the source tree too (hash list clean {not t['hash_mismatch']}, source hashes {t['source_copy_ok']})")
    R.run('L2-16h', 'K5 can be verified from a clean checkout: without the gitignored source tree the check runs against PROVENANCE.json\'s record of it', h)


# ===================================================================================================================== L2-17 begin_run
def t_l2_17(R):
    TR = lib.snap('trials'); pid = lib.prereg_id('L2.1')

    def a():
        d = fresh('l2_17a'); T = TR.Trials(d); T.path = os.path.join(d, 'r.jsonl'); T._rows = None; git = []
        def nogit(p): git.append(p); raise AssertionError('git check called')
        with no_processes() as hits, patched(TR, '_git_committed', nogit):
            run = lib.begin_run('deterministic', 'L2-17 check', dict(x=1), ('2018-01-01', '2025-12-08'), [lib.PREREG_FILE], prereg=pid, kind='test', T=T)
            run.done('passed', n=1)
            run2 = lib.begin_run('deterministic', 'L2-17 check', dict(x=1), ('2018-01-01', '2025-12-08'), [lib.PREREG_FILE], prereg=pid, kind='test', T=T)
        rows = [json.loads(x) for x in open(T.path)]
        ok = not hits and not git and run.label == 'confirmatory' and run2.key.endswith('|rerun1') and [r['status'] for r in rows] == ['registered', 'passed', 'registered']
        return ok, (f"subprocess.run, Popen, call, check_call, check_output, os.system, os.popen, os.exec*, os.spawn*, os.posix_spawn* and os.fork patched to raise, and "
                    f"trials._git_committed too: registration under {pid} called them {len(hits) + len(git)} times; label {run.label}; a rerun registered again as {run2.key[-8:]} (kind {run2.kind})")
    R.run('L2-17a', 'a test that patches subprocess.run to raise shows that registration never calls it', a)

    def b():
        d = fresh('l2_17b'); A = TR.Trials(d); A.path = os.path.join(d, 'a.jsonl'); A._rows = None; B = TR.Trials(d); B.path = os.path.join(d, 'b.jsonl'); B._rows = None
        with patched(TR, '_now', lambda: '2026-12-22 00:00:00'):
            for i in range(2):
                ra = lib.begin_run('F-SLEEVE', 'HV1 (synthetic registration)', dict(a=1, i=0), ('2018-01-01', '2025-12-08'), [lib.PREREG_FILE], prereg=pid, kind='test', retest_of='B4.2-off', seen=True, T=A)
                rb = TR.begin_run(B, 'F-SLEEVE', 'HV1 (synthetic registration)', 'research', dict(a=1, i=0), ('2018-01-01', '2025-12-08'), [lib.PREREG_FILE], prereg=pid, kind='test', root=lib.ROOT, committed=lib.prereg_committed)
                ra.done('failed', sr=-1.2, n=2899, note='synthetic'); rb.done('failed', sr=-1.2, n=2899, note='synthetic')
            re_ = lib.begin_run('deterministic', 'exploratory dev', dict(b=2), None, (), label='exploratory', T=A); rf = TR.begin_run(B, 'deterministic', 'exploratory dev', 'research', dict(b=2), None, (), label='exploratory', root=lib.ROOT)
        la = open(A.path).read().splitlines(); lb = open(B.path).read().splitlines()
        strip = lambda s: json.dumps({k: v for k, v in json.loads(s).items() if k not in ('retest_of', 'seen')}, ensure_ascii=False)
        eq = len(la) == len(lb) and all(strip(x) == y for x, y in zip(la, lb))
        extra = [(json.loads(x)['status'], json.loads(x).get('retest_of'), json.loads(x).get('seen')) for x in la]
        only_reg = all((s == 'registered' and r == 'B4.2-off' and sn is True) or (s != 'registered' and r is None) or (s == 'registered' and r is None and i >= 4) for i, (s, r, sn) in enumerate(extra))
        cnt = A.count() == B.count() and A.count('F-SLEEVE') == B.count('F-SLEEVE') == 2 and A.count('deterministic') == B.count('deterministic') == 1
        return eq and only_reg and cnt, (f"{len(la)} lines (a first run, a rerun, their outcome lines, an exploratory run): lib.begin_run's lines equal the snapshot's begin_run lines "
                                         f"(committed= the pinned-hash check) byte for byte once retest_of and seen are removed {eq}; the two fields on registration lines only {only_reg}; "
                                         f"count() equal on both registers {cnt} (F-SLEEVE 2 keys: the run and its rerun)")
    R.run('L2-17b', "its lines equal begin_run's except for the fields retest_of and seen; count() unchanged", b)

    def c():
        TRp = TR._pinned_ok(lib.PREREG_FILE); mine = lib.prereg_committed(lib.PREREG_FILE)
        fake = fresh('fake_root'); fd = os.path.join(fake, 'research_X'); os.makedirs(os.path.join(fd, 'out'))
        txt = '# x\n\n## L2.1 Library repairs\n\nsynthetic\n'; open(os.path.join(fd, 'PREREG.md'), 'w').write(txt)
        open(os.path.join(fd, 'out', 'prereg.sha256'), 'w').write('0' * 64 + '  PREREG.md\n')
        b = next(x for x in TR.prereg_blocks(txt) if 'L2.1' in x['names']); fid = f"research_X/PREREG.md#L2.1@{b['sha'][:16]}"
        bad = TR.check_prereg(fid, fake, lib.prereg_committed)
        open(os.path.join(fd, 'out', 'prereg.sha256'), 'w').write(hashlib.sha256(txt.encode()).hexdigest() + '  PREREG.md\n')
        good = TR.check_prereg(fid, fake, lib.prereg_committed)
        codes = {}
        for k, kw in (('changed', dict(prereg=pid[:-16] + '0' * 16)), ('no_prereg', dict()), ('bad_id', dict(prereg='PREREG.md'))):
            try: lib.begin_run('deterministic', 'x', {}, None, (), T=TR.Trials(fake), **kw); codes[k] = 'accepted'
            except TR.PreregRefused as e: codes[k] = e.code
        ok = mine is True and TRp is True and bad['code'] == 'uncommitted' and bad['committed'] is False and good['ok'] and codes == dict(changed='changed', no_prereg='no_prereg', bad_id='bad_id')
        return ok, (f"lib.prereg_committed(research_V0.12/PREREG.md) {mine} (= the snapshot's _pinned_ok {TRp}); on a synthetic research folder whose pin does not match: "
                    f"{bad['code']} with committed {bad['committed']} (False, never None, so no git fallback); with the right pin {good['code']}; refusals {codes}")
    R.run('L2-17c', 'committed= the pinned-hash check: True for the pinned PREREG, False (never None) otherwise; refusals as begin_run', c)

    def d():
        import importlib.util
        spec = importlib.util.spec_from_file_location('l2_k4_scan', os.path.join(l2t.R12, 'l2_k4.py')); K = importlib.util.module_from_spec(spec); spec.loader.exec_module(K)
        files = K.research_python_files(); hits = K.spawn_calls(files)
        probe = fresh('spawn_probe'); pp = os.path.join(probe, 'p.py')
        open(pp, 'w').write('import subprocess as sp\nfrom os import system\nsp.run(["git", "status"])\nsystem("git log")\n')
        found = K.spawn_calls([pp])
        ok = not hits and len(found) == 2
        return ok, (f"{len(files)} research Python files (lib*.py, l2_*.py, tests_l2/*.py, design/*.py) contain no call that starts a process {not hits} {hits}; "
                    f"the scan finds both calls in a probe file that has them ({len(found)})")
    R.run('L2-17d', 'no git command by any research script (syntax-tree scan of every research Python file)', d)

    def e():
        ex, ok, k4 = out_file_ok('l2_k4.json')
        if not ex: return False, 'out/l2_k4.json missing (l2_k4.py writes it once)'
        good = ok and k4['ok'] and k4['prereg_matches'] and k4['no_git_call_by_research_scripts'] and 'prereg_order.py' in k4['owner_prereg_order_line'] and '[prereg] passed' in k4['owner_prereg_order_line']
        return good, (f"out/l2_k4.json hashed {ok}: out/prereg.sha256 matches PREREG.md {k4['prereg_matches']}; no git call by research scripts {k4['no_git_call_by_research_scripts']}; "
                      f"the owner's prereg_order.py line recorded verbatim: {k4['owner_prereg_order_line']!r}")
    if os.path.exists(os.path.join(lib.OUT, 'l2_k4.json')): R.run('L2-17-K4', 'K4: the pinned hash, no git call, and the owner\'s prereg_order.py pass line recorded', e)
    else: R.deferred('L2-17-K4', "K4: the pinned hash, no git call, and the owner's prereg_order.py pass line recorded", 'l2_k4.py has not run yet')


# ===================================================================================================================== L2-18 the register
def t_l2_18(R):
    TR = lib.snap('trials')

    def a():
        h = open(lib.V011_REGISTER_SHA).read().split()[0]; v = open(lib.V011_REGISTER, 'rb').read()
        n, tot = lib.check_register()
        ok = h == hashlib.sha256(v).hexdigest() == 'a2b52dd906319d105473317a043bdce20691ec7680d699a4fe0c5ce80750b53a' and n == len(v) and tot >= n
        return ok, f"out/v011_register.sha256 {h[:16]}... = SHA-256 of research_V0.11/out/trials.jsonl ({len(v):,} bytes); out/trials.jsonl starts with those bytes exactly ({n:,} of {tot:,} bytes): {n == len(v)}"
    R.run('L2-18a', 'the register byte copy: its hash recorded (out/v011_register.sha256), V0.12 only appends', a)

    def b():
        rows = lib.register_prefix_rows(); T = TR.Trials(lib.OUT); T.path = lib.REGISTER; T._rows = rows
        fam = {f: T.count(f) for f in sorted({r.get('family') for r in rows})}
        ok = len(rows) == 1493 and T.count() == 678 and fam == R16
        return ok, f"trials.Trials.count() over the copy: {T.count()} distinct keys on {len(rows):,} lines; per family {fam} == R 1.6 {fam == R16}"
    R.run('L2-18b', '678 distinct keys on 1,493 lines and the per-family keys of R 1.6 exactly as listed', b)

    def c():
        ex, ok, k3 = out_file_ok('register_k3.json')
        if not ex: return False, 'out/register_k3.json missing'
        v = open(lib.V011_REGISTER, 'rb').read(); tail = open(lib.REGISTER, 'rb').read()[len(v):].decode('utf-8').splitlines()
        rows = [json.loads(x) for x in tail if x.strip()]
        # a vault_open line is written as PREREG-2 2.9 gives it (T.add('vault_open', 'vault_2025', 'vault opened: research_V0.12 <batch>',
        # 'research', status='ran')): it carries no PREREG id by 2.9's own form (L2 fix round of R3: the first version of this check
        # failed on the line the owner's session registered for D-V12-L2-1)
        vault = [r for r in rows if r.get('kind') == 'vault_open']
        vault_ok = all(r.get('family') == 'vault_2025' and str(r.get('name', '')).startswith('vault opened: research_V0.12 ') and r.get('status') == 'ran'
                       and r.get('key') == f"vault_open|vault_2025|{r.get('name')}" for r in vault)
        ours = all(r.get('prereg', '').startswith('research_V0.12/PREREG.md#') or r.get('label') == 'exploratory' for r in rows if r.get('kind') != 'vault_open')
        good = ok and k3['ok'] and ours and vault_ok
        T = TR.Trials(lib.OUT); T.path = lib.REGISTER; T._rows = None
        return good, (f"out/register_k3.json hashed {ok}, ok {k3['ok']} (keys {k3['keys']} on {k3['lines']:,} lines); {len(rows)} lines appended after the copy: "
                      f"{len(rows) - len(vault)} V0.12 registration and outcome lines under research_V0.12/PREREG.md {ours} and {len(vault)} vault_open line(s) in 2.9's form {vault_ok} "
                      f"({sorted({r['name'] for r in vault})}); the register now holds {T.count()} distinct keys")
    R.run('L2-18c', "K3: the registered count check passed in its single final run (out/register_k3.json); only V0.12 appends follow the copy", c)

    def d():
        d_ = fresh('l2_18d'); p = os.path.join(d_, 'trials.jsonl')
        v = open(lib.V011_REGISTER, 'rb').read(); open(p, 'wb').write(v[:-200] + b'{"x": 1}\n')
        try: lib.check_register(p); r1 = 'accepted'
        except RuntimeError: r1 = 'refused'
        open(p, 'wb').write(v + b'{"t": "x", "key": "k", "kind": "test", "family": "deterministic", "name": "n", "by": "research", "status": "registered"}\n')
        try: lib.check_register(p); r2 = 'accepted'
        except RuntimeError: r2 = 'refused'
        return r1 == 'refused' and r2 == 'accepted', f'a register whose start differs from the V0.11 bytes is {r1}; the byte copy plus an appended line is {r2} (Register() checks this before it writes)'
    R.run('L2-18d', 'lib.Register refuses a register that is not the byte copy plus appends', d)

    def e():
        # L2 fix round of R3 (the verifier's finding; owner-session decision: the rerun-key guard must not accept an unregistered rerun key)
        d_ = fresh('l2_18e'); REG = lib.Register(os.path.join(d_, 'trials.jsonl')); cf = [lib.PREREG_FILE]
        k = REG.register('deterministic', 'rerun-key check (synthetic)', dict(t=1), ('2018-01-01', '2025-12-08'), cf, kind='test', label='exploratory')
        fake = k + '|rerun99'; n0 = REG.T.count()
        known_fake = REG.known(fake)
        try: REG.require(fake); req = 'accepted'
        except lib.UnregisteredTrial: req = 'refused'
        try: REG.update(fake, 'passed', n=1); upd = 'written'
        except lib.UnregisteredTrial: upd = 'refused'
        n1 = REG.T.count(); lines1 = sum(1 for x in open(REG.T.path) if x.strip())
        k1 = REG.register('deterministic', 'rerun-key check (synthetic)', dict(t=1), ('2018-01-01', '2025-12-08'), cf, kind='test', label='exploratory')
        real_rerun = k1 == k + '|rerun1' and REG.known(k1) and REG.require(k1) == k1
        REG.update(k1, 'passed', n=1); REG.update(k, 'passed', n=1); n2 = REG.T.count()
        tail8 = lambda key: key[-7:] if '|rerun' in key else key[-8:]
        rows = [(tail8(json.loads(x)['key']), json.loads(x)['kind'], json.loads(x)['status']) for x in open(REG.T.path)]
        other = REG.known(k[:-1] + ('0' if k[-1] != '0' else '1')) or REG.known(None) or REG.known(k + '|rerun2')
        ok = (not known_fake and req == 'refused' and upd == 'refused' and n0 == n1 == 1 and lines1 == 1 and real_rerun and n2 == 2 and REG.known(k) and not other
              and rows == [(k[-8:], 'test', 'registered'), ('|rerun1', 'variant', 'registered'), ('|rerun1', 'variant', 'passed'), (k[-8:], 'test', 'passed')])
        return ok, (f"only k is registered: known(k|rerun99) {known_fake}, require {req}, update {upd}; count() stays {n1} on {lines1} line; registering the same run again gives "
                    f"k|rerun1 (kind variant), which is known and takes its own status line: count() {n2}; lines {rows}; an unregistered key, None and k|rerun2 are unknown {not other}")
    R.run('L2-18e', 'the rerun-key guard: a rerun key is known only by its own registration line; an unregistered one is refused and never counted', e)

    def f():
        v = open(lib.V011_REGISTER, 'rb').read(); tail = [json.loads(x) for x in open(lib.REGISTER, 'rb').read()[len(v):].decode('utf-8').splitlines() if x.strip()]
        ran = {r['name'][:5]: r.get('note', '') for r in tail if r.get('family') == 'infrastructure' and r.get('status') == 'ran'
               and (r['name'].startswith('L2-16: the V0.12 app snapshot') or r['name'].startswith('L2-18: the V0.12 register'))}
        said = 'before the register existed' in ran.get('L2-16', '') and 'registered as its first appended line after the copy' in ran.get('L2-18', '')
        own = open(os.path.join(l2t.R12, 'L2_OWNER_SESSION.md'), encoding='utf-8').read()
        rec = '## D-V12-L2-3: two infrastructure runs were registered after they ran' in own
        return said and rec, (f"the L2-16 build and the L2-18 copy were registered after they ran (the register did not exist before them): their 'ran' lines say so {said}; "
                              f"the departure from 2.9 is recorded as deviation D-V12-L2-3 in L2_OWNER_SESSION.md {rec}")
    R.run('L2-18f', 'the two runs registered after they ran are a logged deviation (D-V12-L2-3, PREREG-2 2.14)', f)


# ===================================================================================================================== L2-20 frame28, phase grids
def synth_long_minutes(seed_k=0):
    """synthetic minutes over 2015-06-01 .. 2026-08-01 (seed table): every minute of 36 three-day blocks (one around each New Year, one
    around a Monday each year, one at a random date each year) and one minute in 60 elsewhere; prices on a 0.5 USD grid (exact ties of
    highs and lows), 5% of minutes without a trade (flag 1, volume 0)"""
    g = rngs(3 + seed_k)[2 + seed_k]
    a, b = emin(2015, 6, 1), emin(2026, 8, 1); keep = np.zeros(b - a, bool); keep[g.random(b - a) < 1 / 60] = True
    for y in range(2015, 2027):
        for start in (emin(y, 1, 1) - 1440, emin(y, 3, 2) + int(g.integers(0, 6)) * 1440, emin(y, 1, 1) + int(g.integers(30, 330)) * 1440):
            s = start - a
            if 0 <= s < b - a - 4320: keep[s:s + 4320] = True
    em = a + np.flatnonzero(keep).astype(np.int64); n = len(em)
    c = np.round(30000 * np.exp(np.cumsum(g.normal(0, 4e-4, n))) * 2) / 2; o = np.r_[c[0], c[:-1]]
    h = np.round(np.maximum(o, c) * (1 + np.abs(g.normal(0, 2e-4, n))) * 2) / 2; l = np.round(np.minimum(o, c) * (1 - np.abs(g.normal(0, 2e-4, n))) * 2) / 2
    h = np.maximum(h, np.maximum(o, c)); l = np.minimum(l, np.minimum(o, c))
    flat = g.random(n) < .02; o[flat] = h[flat] = l[flat] = c[flat]
    flag = (g.random(n) < .05).astype(np.int8); vs = np.where(flag == 1, 0, g.integers(1, 10 ** 8, n)).astype(np.int64)
    return dict(em=em, o=o, h=h, l=l, c=c, vs=vs, flag=flag)

FIELDS = ('cid', 't0', 't1', 'o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'n_exp', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in')

def guarded(pth):
    """a store file behind lib's S3 guard (lib.guarded_store); the snapshot's plain Store where the lib has no guard yet (the 'before' run)"""
    gs = getattr(lib, 'guarded_store', None)
    return gs(pth) if gs else lib.snap('histstore').Store(pth, ro=True)

_S3S = {}
S3_SPAN = ('2025-11-20', 31)                    # the synthetic S3 store: 2025-11-20 .. 2025-12-20, across the start of S3 (2025-12-09)

def s3_store():
    """a synthetic store file in the bot's own format whose minutes run from 2025-11-20 to 2025-12-20, across the start of S3, with
    synthetic CEX.IO quotes and Binance minutes beside them (no real data); built once per run. _S3S['M'] holds its minutes."""
    if 'p' not in _S3S:
        M = l2t.synth_minutes(S3_SPAN[0], S3_SPAN[1], missing=(100, 101), flag1=(5, 6)); b, a, _ = l2t.synth_quotes(S3_SPAN[0], S3_SPAN[1], changes={10: 'bid', 500: 'ask', 30000: 'both'})
        A = {k: v for k, v in M.items() if k != 'flag'}
        _S3S['p'] = l2t.sqlite_store('s3span', M, alt={'cex_bid': b, 'cex_ask': a, 'binance': A}); _S3S['M'] = M
    return _S3S['p']

def refusals(calls):
    """{name: 'read' or the exception's class name} of each call"""
    out = {}
    for nm, call in calls:
        try: call(); out[nm] = 'read'
        except Exception as ex: out[nm] = type(ex).__name__
    return out

def arrays_equal(x, y):
    return sorted(x) == sorted(y) and all(np.asarray(x[k]).dtype == np.asarray(y[k]).dtype and np.asarray(x[k]).tobytes() == np.asarray(y[k]).tobytes() for k in x)

def rows_equal(x, y, fields=FIELDS):
    bad = []
    for f in fields:
        dt_ = np.int64 if f in lib.FRAME_INTS else np.float64
        if np.ascontiguousarray(x[f], dt_).tobytes() != np.ascontiguousarray(y[f], dt_).tobytes(): bad.append(f)
    return bad


def t_l2_20(R):
    TF = lib.snap('tf28')

    def a():
        M = synth_long_minutes(); t0 = time.time()
        direct = {nm: TF.resample(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], nm, M['flag']) for nm in TF.NAMES}
        pairs = [(p, c) for p in TF.NAMES for c in TF.NAMES if TF.nests(p, c)]; bad = {}
        for p, c in pairs:
            m = TF.merge(direct[c], p); b_ = rows_equal(m, direct[p])
            if b_: bad[f'{c}->{p}'] = b_
        nontriv = sum(1 for p, c in pairs if c != '1m')
        cand = {nm: len(direct[nm]['cid']) for nm in ('1m', '1h', '1d', '1w', '1M', '1Y', '8Y')}
        return not bad, (f"{len(M['em']):,} synthetic minutes (2015-06 .. 2026-07, dense blocks and sparse minutes, 0.5 USD grid for exact ties, 5% without a trade): "
                         f"merge(resample(m, child), parent) == resample(m, parent) on every field, bit for bit, for all {len(pairs)} nesting pairs of tf28.nests "
                         f"({nontriv} with a child above 1m); pairs that differ {bad}; candles {cand} ({time.time() - t0:.1f} s)")
    R.run('L2-20a', 'merge(resample(m, child), parent) == resample(m, parent) for every nesting pair on synthetic minutes', a)

    def b():
        M = l2t.synth_minutes('2024-09-25', 40, missing=(100, 101, 3000, 7000, 7001, 7002), flag1=(5, 6, 777))
        res = {}
        with use_store(FakeStore(m1=M)):
            for nm in TF.NAMES[:21]:
                f = lib.frame28(nm, '2024-09-25', '2024-11-04', log=None)
                r = TF.resample(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], nm, M['flag'])
                if nm != '1m':
                    r = TF.fill_empty(r, nm)
                k = (r['t1'] <= lib.epoch_min(lib.T('2024-11-04'))) if len(r['cid']) else np.zeros(0, bool)
                rr = {x: np.asarray(v)[k] for x, v in r.items()}
                g = lib.phase_grid(nm, 0, '2024-09-25', '2024-11-04')
                res[nm] = (len(f['cid']), not rows_equal(f, rr), not rows_equal(g, {x: v for x, v in f.items()}) if nm == '1m' or not np.any(f['n'] == 0) else 'n/a')
        bad = {k: v for k, v in res.items() if not v[1] or v[2] is False}
        return not bad, (f"on a 40-day synthetic store with missing minutes and minutes without a trade: lib.frame28 equals tf28.resample + fill_empty on the complete candles "
                         f"for {sum(v[1] for v in res.values())} of {len(res)} frames (1m .. 6M); lib.phase_grid at offset 0 equals lib.frame28 where no candle is empty; "
                         f"frames that differ {bad}")
    R.run('L2-20b-synthetic', 'lib.frame28 and lib.phase_grid(offset 0) reproduce tf28 on a synthetic store (gaps included)', b)

    def c():
        st = lib.store(); H = lib.snap('histstore'); d0, d1 = lib._day('2019-01-17'), lib._day('2019-03-18'); out = {}
        # L2 fix round of R3 (the verifier's finding on Store.frame's last_min; D-V12-L2-1 item 4): every request that reaches the
        # snapshot's Store is recorded; none may reach S3, and the store's last minute (a day block of 2026-12-09) may not be unpacked
        with l2t.counted(H.Store, 'm1', 'last_min', 'bars') as calls:
            for nm in ('1m', '5m', '1h', '10h', '1d', '3d', '1w'):
                f = lib.frame28(nm, d0, d1, log=None)
                k_ = int(TF.cid(np.array([d1 * 1440 - 1]), nm)[0]); b0, b1 = TF.bounds(nm, np.array([k_])); e = int(b1[0]) if int(b1[0]) <= d1 * 1440 else int(b0[0])
                s = st.frame(nm, d0, e // 1440) if nm in ('1d', '1w') else st.frame(nm, d0, d1)       # the bar-table frames end at their last whole candle
                ks = (np.asarray(s['t0']) >= d0 * 1440) & (np.asarray(s['t1']) <= e); kf = (f['t1'] <= e)
                out[nm] = (int(kf.sum()), not rows_equal({x: f[x][kf] for x in f}, {x: np.asarray(s[x])[ks] for x in s}, lib.FRAME_COLS))
        m1_days = [a[1] for n, a in calls if n == 'm1']; bars_to = [a[2] for n, a in calls if n == 'bars']; n_last = sum(n == 'last_min' for n, _ in calls)
        guard = (getattr(st, 's3_guard', False) is True and n_last == 0 and all(d is not None and d <= l2t.S3_DAY for d in m1_days)
                 and all(t is not None and t <= l2t.S3_DAY * 1440 for t in bars_to) and len(m1_days) > 0)
        ex, ok, k8 = out_file_ok('frame28_k8.json')
        full = ex and ok and k8['frame28_equals_Store_frame'] and len(k8['frames']) == 28 and k8['window'] == ['2011-08-18', '2025-12-08']
        good = all(v[1] for v in out.values()) and full and guard
        return good, (f"a 60-day window of the real store (2019-01-17 .. 2019-03-17, unaligned; booleans only): bit-equal to Store.frame {{{', '.join(f'{k}: {v[1]} ({v[0]})' for k, v in out.items())}}}; "
                      f"requests that reached the snapshot's Store under lib's guard: {len(m1_days)} m1 (largest end day {max(m1_days) if m1_days else None} <= {l2t.S3_DAY}), {len(bars_to)} bars, "
                      f"last_min {n_last} (Store.frame's question is answered from the day index: no block of 2026-12-09 is unpacked) {guard}; "
                      f"the first final run over all 28 frames, 2011-08-18 .. 2025-12-08 (out/frame28_k8.json, hashed {ok}): equal {k8['frame28_equals_Store_frame'] if k8 else None} "
                      f"on {k8['candles_compared_frame28'] if k8 else 0:,} candles")
    R.run('L2-20c', 'bit equality with Store.frame on stored frames (no S3 row and not the store\'s last minute read)', c)

    def d():
        ex, ok, k8 = out_file_ok('frame28_k8.json')
        if not ex: return False, 'out/frame28_k8.json missing'
        reg = [json.loads(x) for x in open(lib.REGISTER) if 'L2-20 K8' in x]
        per = {nm: (r['phase0_vs_stored']['equal'], r['phase0_vs_stored']['candles']) for nm, r in k8['frames'].items()}
        first = ok and k8['phase0_equals_stored'] and all(v[0] for v in per.values()) and [r['status'] for r in reg][:2] == ['registered', 'passed']
        # L2 fix round of R3 (the verifier's two findings on the K8 record): K8 reads 'the frame loader and the phase grids at offset 0
        # equal to the stored candles'; the first record compared lib.frame28 with Store.frame only, which for the 14 frames built from
        # minutes is the same tf28 code, never the bar table; and it ran through Store.frame's last_min. The fix-round run
        # (l2_frame28.py --fix1, registered) repeats K8 on the repaired loader behind the S3 guard and adds lib.frame28 against the bar table.
        ex2, ok2, k8b = out_file_ok('frame28_k8_fix1.json')
        if not ex2: return False, f'the first K8 record holds {first}; out/frame28_k8_fix1.json (lib.frame28 against the bar table; the guarded store) is missing'
        TFn = list(lib.snap('tf28').NAMES); bt = {nm: r.get('frame28_vs_bar_table') for nm, r in k8b['frames'].items()}
        bar = sorted(bt) == sorted(TFn) and all(bt[nm] is not None and bt[nm]['equal'] and bt[nm]['candles'] > 0 for nm in TFn if nm != '1m') and bt['1m'] is None
        sc = k8b['store_requests']
        clean = sc['last_min_calls'] == 0 and sc['max_m1_end_day'] <= l2t.S3_DAY and sc['max_bars_end_minute'] <= l2t.S3_DAY * 1440 and sc['guarded_store'] is True
        now = (ok2 and k8b['frame28_equals_Store_frame'] and k8b['phase0_equals_stored'] and k8b['frame28_equals_bar_table'] and bar and clean
               and k8b['window'] == ['2011-08-18', '2025-12-08'] and len(k8b['frames']) == 28)
        regst = [r['status'] for r in reg]
        return first and now and regst == ['registered', 'passed', 'registered', 'passed'], (
            f"the first run, out/frame28_k8.json hashed {ok}: the phase grids at offset 0 (tf28.group under lib.phase_key) equal the stored candles field by field on all 28 frames "
            f"{k8['phase0_equals_stored']} ({k8['candles_compared_phase0']:,} candles). The fix-round run, out/frame28_k8_fix1.json hashed {ok2}: lib.frame28 == Store.frame "
            f"{k8b['frame28_equals_Store_frame']} ({k8b['candles_compared_frame28']:,} candles), phase grids at offset 0 == the stored candles {k8b['phase0_equals_stored']} "
            f"({k8b['candles_compared_phase0']:,}), lib.frame28 == the bar table itself on the 27 frames that have one {k8b['frame28_equals_bar_table']} ({k8b['candles_compared_bar_table']:,} candles; "
            f"1m has no bar table: its phase grid is checked against the stored minutes); requests to the snapshot's Store: largest m1 end day {sc['max_m1_end_day']}, largest bars end minute "
            f"{sc['max_bars_end_minute']}, last_min calls {sc['last_min_calls']}, through lib's guarded store {sc['guarded_store']}: no row dated 2025-12-09 or later {clean}; registered {regst}")
    R.run('L2-20-K8', 'K8: the frame loader and the phase grids at offset 0 equal the stored candles field by field (first run, and the fix-round run against the bar table)', d)

    def e():
        M = l2t.synth_minutes('2024-09-23', 42); res = {}; d0, d1 = '2024-09-30', '2024-11-03'
        with use_store(FakeStore(m1=M)):
            for nm in ('5m', '15m', '1h', '2h', '4h', '10h', '12h', '1d', '2d', '3d', '1w'):
                offs = lib.phase_offsets(nm); nbad = 0; ncand = 0
                for off in offs:
                    G = lib.phase_grid(nm, off, d0, d1)
                    ch = [c for c in TF.children(nm) if off % int(TF.LEN_MIN[c]) == 0 and (TF.kind(c) != 'week')]
                    C = ch[0] if ch else '1m'
                    Cg = lib.phase_grid(C, 0, d0, d1, done_only=False)
                    k = lib.phase_key(Cg['t0'], nm, off); mg = TF.group(Cg, k)
                    keep = np.isin(mg['k'], G['cid']); mm = {x: mg[x][keep] for x in mg}; mm['cid'] = mm['k']
                    bad = rows_equal(mm, G, ('cid', 'o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in'))
                    nbad += bool(bad) or len(mm['cid']) != len(G['cid']); ncand += len(G['cid'])
                    ok_t = np.all((G['t0'] - off) % (int(TF.LEN_MIN[nm])) == (0 if TF.kind(nm) != 'week' else (-3 * 1440) % int(TF.LEN_MIN[nm])))
                    nbad += not ok_t
                res[nm] = (len(offs), ncand, nbad)
        bad = {k: v for k, v in res.items() if v[2]}
        return not bad, (f"every offset of the phase grid of 11 frames on synthetic minutes: the grid equals its nested child's offset-0 candles grouped under lib.phase_key "
                         f"(the merge rule at other offsets, tf28.md TF-0.7), and every candle opens on its offset: (offsets, candles, failures) {res}")
    R.run('L2-20e', 'phase grids at other offsets satisfy the same merge rule on synthetic minutes (TF-0.7, beside K8)', e)

    def f():
        M = l2t.synth_minutes('2017-12-31', 3); lines = []
        with use_store(FakeStore(m1=M)):
            rows = lib.frame28('1h', '2018-01-01', '2018-01-03', log=lines.append)
        w = lib.frame28.windows
        want = [x for x in ('S1', 'S1i') if True]
        arith = all(abs(x['n_eff'] - TF.n_eff(x['span_min'], '1h')) < 1e-12 and x['verdict'] == TF.sample_verdict(x['n_eff']) and x['verdict_en'] == lib.VERDICT_EN[x['verdict']] for x in w)
        ok = [x['window'] for x in w] == want and len(lines) == 2 and all('n_eff' in s and 'complete candles' in s for s in lines) and arith and w[0]['candles'] == 48 and w[0]['verdict_en'] == 'measured'
        return ok, (f"lib.frame28 prints one line per window that meets the request ({len(lines)} lines; windows {[x['window'] for x in w]}): {lines[0] if lines else ''}; "
                    f"n_eff = tf28.n_eff(span) and the verdict = tf28.sample_verdict(n_eff) {arith}")
    R.run('L2-20f', 'lib.frame28 prints n_eff and sample_verdict per window', f)

    def g():
        src = open(os.path.join(l2t.R12, 'lib.py'), encoding='utf-8').read()
        ok = 'V0.12 (L2-20; carry.md 2.3' in src and 'Store.frame' in src
        return ok, 'the frame loader section names its item (L2-20) and the gap it closes (carry.md 2.3: no lib loader built frames through tf28.resample) ' + str(ok)
    R.run('L2-20-comments', 'the new loader carries a comment naming its item and the gap it closes', g)

    def gap():
        # L2 fix round of R3 (the verifier's finding): a window that starts inside a minute gap. A store file in the bot's own format with
        # three gaps: two hours around 2024-09-20 00:00, three whole days (2024-10-05..07) and sixteen whole days (2024-11-04..19, two
        # whole Monday weeks). lib.frame28 against the snapshot's own Store.frame and against its bar table (built by its derive()).
        H = lib.snap('histstore'); e0 = lib.epoch_min(lib.T('2024-08-01')); day = lambda x: int(lib._day(x))
        miss = list(range((day('2024-09-19') * 1440 + 23 * 60) - e0, (day('2024-09-20') * 1440 + 60) - e0)) \
            + list(range(day('2024-10-05') * 1440 - e0, day('2024-10-08') * 1440 - e0)) + list(range(day('2024-11-04') * 1440 - e0, day('2024-11-20') * 1440 - e0))
        M = l2t.synth_minutes('2024-08-01', 132, missing=miss, flag1=(7, 8, 5000)); pth = l2t.sqlite_store('gaps', M); plain = H.Store(pth, ro=True)
        cases = (('2h gap', '2024-09-20', '2024-10-01', ('5m', '1h', '4h', '10h')), ('3 empty days', '2024-10-06', '2024-10-17', ('5m', '1h', '1d', '2d', '3d')),
                 ('2 empty weeks', '2024-11-11', '2024-12-02', ('1h', '1d', '1w', '2w')))
        res = {}; lead = {}
        def inside(r, a, b): return (np.asarray(r['t0']) >= a * 1440) & (np.asarray(r['t1']) <= b * 1440)
        with use_store(guarded(pth)):
            for tag, d0, d1, frames in cases:
                a, b = day(d0), day(d1)
                for nm in frames:
                    f = lib.frame28(nm, a, b, log=None); sf = plain.frame(nm, a, b); sb = plain.bars(nm, a * 1440, b * 1440, limit=None)
                    kf, ks, kb = inside(f, a, b), inside(sf, a, b), inside(sb, a, b)
                    res[(tag, nm)] = (int(kf.sum()), int(ks.sum()), not rows_equal({x: f[x][kf] for x in f}, {x: np.asarray(sf[x])[ks] for x in sf}, lib.FRAME_COLS) and int(kf.sum()) == int(ks.sum()),
                                      not rows_equal({x: f[x][kf] for x in f}, {x: np.asarray(sb[x])[kb] for x in sb}, lib.FRAME_COLS) and int(kf.sum()) == int(kb.sum()))
                    lead[(tag, nm)] = int(f['n'][0]) == 0 if len(f['n']) else None
            # where Store.frame itself leaves the bar table: a window that starts after a 30-day block start that lies inside the gap
            # (Store.frame's first block then has no close before it); lib.frame28 follows the bar table there
            q0 = (day('2024-11-11') // H.STEP_DAYS + 1) * H.STEP_DAYS; qa, qb = q0 + 1, day('2024-12-02')
            in_gap = day('2024-11-04') <= q0 < qa < day('2024-11-20')
            f = lib.frame28('1h', qa, qb, log=None); sf = plain.frame('1h', qa, qb); sb = plain.bars('1h', qa * 1440, qb * 1440, limit=None)
            kf, ks, kb = inside(f, qa, qb), inside(sf, qa, qb), inside(sb, qa, qb)
            quirk = (int(kf.sum()), int(ks.sum()), int(kb.sum()), not rows_equal({x: f[x][kf] for x in f}, {x: np.asarray(sb[x])[kb] for x in sb}, lib.FRAME_COLS) and int(kf.sum()) == int(kb.sum()))
        plain.close()
        bad = {k: v for k, v in res.items() if not (v[2] and v[3])}
        leading = all(lead[k] for k in (('2h gap', '5m'), ('2h gap', '1h'), ('3 empty days', '1h'), ('3 empty days', '1d'), ('2 empty weeks', '1d'), ('2 empty weeks', '1w')))
        ok = not bad and leading and in_gap and quirk[3] and quirk[0] == quirk[2] > quirk[1]
        return ok, (f"a synthetic store in the bot's format with three gaps; windows that start inside each: lib.frame28 equals Store.frame and the bar table on the candles inside "
                    f"the window for {sum(v[2] and v[3] for v in res.values())} of {len(res)} (gap, frame) cases, (frame28, Store.frame) candles {{{', '.join(f'{k[0]} {k[1]}: {v[0]}/{v[1]}' for k, v in res.items())}}}; "
                    f"the window's first candles are the empty ones, filled with the close before the gap {leading}; differing {sorted(bad)}. Where the window starts after a 30-day block "
                    f"start inside the gap {in_gap}, Store.frame itself drops them ({quirk[1]} candles against the bar table's {quirk[2]}); lib.frame28 follows the bar table there {quirk[3]} ({quirk[0]})")
    R.run('L2-20g', 'a window that starts inside a minute gap: lib.frame28 keeps the empty candles, as Store.frame and the bar table do', gap)

    def nowindow():
        # L2 fix round of R3 (the verifier's finding; D-V12-L2-1 item 4): a loader called without a window must not read S3 silently.
        # A synthetic store in the bot's format that runs from 2025-11-20 into S3 (to 2025-12-20), behind lib's guard.
        H = lib.snap('histstore'); pth = s3_store(); res = {}
        with use_store(guarded(pth)), l2t.counted(H.Store, 'm1', 'alt', 'bars', 'last_min', 'frame') as calls:
            for nm, call in (("frame28('1h')", lambda: lib.frame28('1h', log=None)), ("phase_grid('1h')", lambda: lib.phase_grid('1h')),
                             ("frame28('1h', '2025-12-01')", lambda: lib.frame28('1h', '2025-12-01', log=None)),
                             ("frame28('1h', '2025-12-01', '2025-12-12')", lambda: lib.frame28('1h', '2025-12-01', '2025-12-12', log=None)),
                             ("phase_grid('4h', 60, '2025-12-01', '2025-12-10')", lambda: lib.phase_grid('4h', 60, '2025-12-01', '2025-12-10')),
                             ("frame28('1w')", lambda: lib.frame28('1w', log=None))):
                try: call(); res[nm] = 'read'
                except Exception as ex: res[nm] = type(ex).__name__
            reached = len(calls)
            if any(v == 'read' for v in res.values()):
                return False, f"on a store that runs into S3, without an open vault, the loaders read it: {res} ({reached} requests reached the snapshot's Store)"
            f = lib.frame28('1h', '2025-12-01', '2025-12-09', log=None); g_ = lib.phase_grid('4h', 60, '2025-12-01', '2025-12-09'); w = lib.frame28('1w', '2025-11-24', '2025-12-09', log=None)
            m1_days = [a[1] for n, a in calls if n == 'm1']
            try: lib.s3_open('a batch without a register line'); opened = 'opened'
            except Exception as ex: opened = type(ex).__name__
            finally: lib.s3_close()
            with l2t.temp_vault('L2 test on a synthetic store'):
                full = lib.frame28('1h', log=None); wins = [x['window'] for x in lib.frame28.windows]; pg = lib.phase_grid('1h')
            again = None
            try: lib.frame28('1h', log=None); again = 'read'
            except Exception as ex: again = type(ex).__name__
        lim = l2t.S3_DAY * 1440
        pre = (len(f['cid']) == 8 * 24 and int(f['t1'].max()) == lim and len(g_['cid']) > 0 and int(g_['t1'].max()) <= lim and len(w['cid']) == 2 and int(w['t1'].max()) <= lim
               and all(d is not None and d <= l2t.S3_DAY for d in m1_days))
        vault = len(full['cid']) == 31 * 24 and int(full['t1'].max()) > lim and 'S3' in wins and len(pg['cid']) == 31 * 24
        ok = all(v == 'S3Refused' for v in res.values()) and reached == 0 and pre and opened == 'S3Refused' and vault and again == 'S3Refused' and lib.s3_batch() is None
        return ok, (f"on a store that runs into S3, without an open vault: {res}; requests that reached the snapshot's Store before the refusal: {reached}; with an end at 2025-12-09 the "
                    f"loaders work and return no candle that ends after 2025-12-09 00:00 {pre} (frame28 1h {len(f['cid'])} candles, 1w {len(w['cid'])}: the week that holds S3 days is not complete "
                    f"and is dropped); s3_open for a batch whose vault_open line is not in the register: {opened}; under a registered vault opening (a throw-away register, synthetic data) "
                    f"frame28('1h') returns every stored candle, S3's included {vault}, and prints the S3 window; after the block the call is refused again ({again})")
    R.run('L2-20h', 'lib.frame28 and lib.phase_grid without a window, or with one into S3, are refused before any query unless a registered vault is open', nowindow)

    res = l2t.run_four(['lib.frame28', 'lib.phase_grid', 'lib.frame28_windows', 'lib._window_days'])
    for fn, tests in res.items():
        for tname, per, eq in tests:
            R.check(f'L2-19:{fn}', eq, f'{fn}: equal outputs and checked stamps at s, ms, us, ns ({tname})', str(per))


# ===================================================================================================================== the S3 guard
# L2 fix round of R3 (owner-session decision D-V12-L2-1 items 3 and 4): no lib loader of real data reads S3 silently. Every check below
# runs on synthetic data: a store file in the bot's own format that runs across the start of S3 (s3_store), synthetic files and fake
# downloads, and throw-away registers for the vault line. The only real data touched are the engine-input cache (S3-engine: loaded, cut
# at the end of S2 before anything is computed, booleans and counts printed) and nothing dated after 2025-12-08.
def zip_csv(path, header, rows):
    import zipfile
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, 'w') as z: z.writestr('x.csv', '\n'.join(([','.join(header)] if header else []) + [','.join(str(v) for v in r) for r in rows]) + '\n')
    return path

def ms(*a): return epoch(*a) * 1000


def t_s3(R):
    H = lib.snap('histstore'); LIM = l2t.S3_DAY * 1440; S3T = lib.S3[0]
    d0 = int(lib._day(S3_SPAN[0])); dN = d0 + S3_SPAN[1]

    def state():
        import lib_engine as LE
        # (1) the real register (read only): a batch without its vault_open line is refused; nothing is opened here
        r_real = refusals([('a batch without a line (the real register)', lambda: lib.s3_open('no such batch')), ('s3_open(None)', lambda: lib.s3_open(None))])
        before = (lib.s3_batch(), lib.s3_batch(real=True))
        # (2) a throw-away register: s3_open is refused even with the line in it; s3_open_synthetic opens for synthetic fixtures only
        with lib.temp_register() as REG:
            REG.vault_open('batch X'); line = [json.loads(x) for x in open(REG.T.path)][-1]
            has = lib.vault_registered('batch X') and not lib.vault_registered('batch Y') and not lib.vault_registered('batch')
            r_tmp = refusals([('s3_open under a throw-away register', lambda: lib.s3_open('batch X')), ('s3_reads under it', lambda: lib.s3_reads('batch X').__enter__()),
                              ('a synthetic opening without the line', lambda: lib.s3_open_synthetic('batch Y', REG))])
            try:
                nm = lib.s3_open_synthetic('batch X', REG); inside = (lib.s3_batch(), lib.s3_batch(real=True), LE._vault())
                real_closed = refusals([('the real minute store, m1()', lambda: lib.store().m1()), ("the real minute store's last minute", lambda: lib.store().last_min()),
                                        ("lib.frame28('1h') on the real store", lambda: lib.frame28('1h', log=None))])
            finally: lib.s3_close()
            after = lib.s3_batch()
            with lib.s3_reads('batch X', synthetic_reg=REG): a1 = (lib.s3_batch(), lib.s3_batch(real=True))
            a2 = lib.s3_batch()
        # (3) the real path, on a copy of the register that lib is told is the real one, with a line appended to the copy; no loader is called while it is open
        d = fresh('s3_state'); cp = os.path.join(d, 'trials.jsonl'); shutil.copyfile(lib.REGISTER, cp)
        with patched(lib, 'REGISTER', cp), patched(lib, '_REG', lib.Register(cp)):
            lib.register().vault_open('copy batch')
            try: nm2 = lib.s3_open('copy batch'); st2 = (lib.s3_batch(), lib.s3_batch(real=True))
            finally: lib.s3_close()
            try:
                with lib.s3_reads('copy batch'): st3 = lib.s3_batch(real=True)
            finally: lib.s3_close()
            other = refusals([("another batch's name", lambda: lib.s3_open('copy batch 2'))])
        untouched = 'copy batch' not in open(lib.REGISTER, encoding='utf-8').read() and lib.s3_batch() is None
        ends = (lib.s3_end() == lib.S2[1], lib.s3_end(exclusive=True) == S3T, lib.s3_end('2025-12-08 23:59') == lib.T('2025-12-08 23:59'),
                refusals([('end in S3', lambda: lib.s3_end('2025-12-09')), ('exclusive end in S3', lambda: lib.s3_end('2025-12-09 00:01', exclusive=True)),
                          ('days no end', lambda: lib.s3_days('x', '2025-01-01')), ('days into S3', lambda: lib.s3_days('x', '2025-01-01', '2025-12-10'))]),
                lib.s3_end('2025-12-09', exclusive=True) == S3T, lib.s3_days('x', '2025-12-01', '2025-12-09') == (l2t.S3_DAY - 8, l2t.S3_DAY))
        ok = (all(v == 'S3Refused' for v in r_real.values()) and before == (None, None) and has and line['kind'] == 'vault_open' and line['family'] == 'vault_2025'
              and line['name'] == 'vault opened: research_V0.12 batch X' and line['status'] == 'ran' and all(v == 'S3Refused' for v in r_tmp.values()) and nm == line['name']
              and inside == ('batch X', None, None) and all(v == 'S3Refused' for v in real_closed.values()) and after is None and a1 == ('batch X', None) and a2 is None
              and nm2 == 'vault opened: research_V0.12 copy batch' and st2 == ('copy batch', 'copy batch') and st3 == 'copy batch' and other == {"another batch's name": 'S3Refused'}
              and untouched and ends[0] and ends[1] and ends[2] and all(v == 'S3Refused' for v in ends[3].values()) and ends[4] and ends[5] and lib.S3_DAY == l2t.S3_DAY == int(lib._day('2025-12-09')))
        return ok, (f"closed by default {before == (None, None)}; the real register without the batch's line: {r_real}; Register.vault_open writes 2.9's line ({line['name']!r}, kind {line['kind']}, "
                    f"family {line['family']}); under a throw-away register s3_open is refused even with the line in it: {r_tmp}; a synthetic opening (tests' fixtures) is open for fixtures "
                    f"and closed for the real store and the real engine cache {inside == ('batch X', None, None)}: {real_closed}; on a copy of the register taken as the real one, with the "
                    f"line appended to the copy, s3_open opens for the named batch {st2 == ('copy batch', 'copy batch')}, `with s3_reads` restores the state, another batch stays refused {other}; "
                    f"the real register is unchanged and the state closed {untouched}; closed defaults: last day 2025-12-08 {ends[0]}, exclusive end 2025-12-09 00:00 {ends[1]}; an explicit end "
                    f"or window in S3: {ends[3]}")
    R.run('S3-state', 'S3 reads need a named batch whose vault_open line is in the real register (PREREG-2 2.9); the default is closed; a dry run or a test cannot open the real store', state)

    def store_guard():
        pth = s3_store(); G = guarded(pth); P = H.Store(pth, ro=True); exp = fresh('s3_export'); mon = int(lib._day('2025-12-08'))
        if not getattr(G, 's3_guard', False):
            return False, f"lib.store() hands out the snapshot's plain Store, which has no S3 guard: {refusals([('m1()', lambda: G.m1()), ('last_min()', lambda: G.last_min()), ('frame(1h)', lambda: G.frame('1h'))])}"
        with l2t.counted(H.Store, 'm1', 'alt', 'bars', 'one', 'last_min', 'frame', 'verify', 'stats', 'export') as calls:
            ref = refusals([('m1()', lambda: G.m1()), ('m1(d0, S3+1)', lambda: G.m1(d0, l2t.S3_DAY + 1)), ('alt()', lambda: G.alt('cex_bid')), ('alt into S3', lambda: G.alt('binance', d0, l2t.S3_DAY + 2)),
                            ('bars no end', lambda: G.bars('1h', d0 * 1440)), ('bars 1h into S3', lambda: G.bars('1h', d0 * 1440, LIM + 60, limit=None)),
                            ('bars: the week that holds S3 days', lambda: G.bars('1w', d0 * 1440, LIM, limit=None)), ('one: the first S3 day', lambda: G.one('1d', l2t.S3_DAY)),
                            ('last_min', lambda: G.last_min()), ('frame no end', lambda: G.frame('1h', d0)), ('frame into S3', lambda: G.frame('1h', d0, l2t.S3_DAY + 1)),
                            ('frame 1w to 2025-12-09', lambda: G.frame('1w', d0, l2t.S3_DAY)), ('verify', lambda: G.verify(1)), ('stats', lambda: G.stats()),
                            ('export', lambda: G.export(exp)), ('m1_minute after the boundary', lambda: G.m1_minute(LIM + 1))])
            reached = [c for c in calls if not (c[0] == 'frame')]          # Store.frame('1w') itself is entered; its bars request is what is refused
            n0 = len(calls)
            same = dict(m1=arrays_equal(G.m1(d0, l2t.S3_DAY), P.m1(d0, l2t.S3_DAY)), alt=arrays_equal(G.alt('cex_bid', d0, l2t.S3_DAY), P.alt('cex_bid', d0, l2t.S3_DAY)),
                        bars=arrays_equal(G.bars('1h', d0 * 1440, LIM, limit=None), P.bars('1h', d0 * 1440, LIM, limit=None)),
                        week=arrays_equal(G.bars('1w', d0 * 1440, mon * 1440, limit=None), P.bars('1w', d0 * 1440, mon * 1440, limit=None)),
                        one=G.one('1d', l2t.S3_DAY - 1) == P.one('1d', l2t.S3_DAY - 1), meta=G.span() == P.span() and G.first_min() == P.first_min() and G.alt_span() == P.alt_span())
            bm = G.m1_minute(LIM); same['boundary minute'] = len(bm['em']) == 1 and int(bm['em'][0]) == LIM
            k0 = len(calls); fr = {nm: G.frame(nm, d0 + 3, l2t.S3_DAY) for nm in ('1m', '5m', '1h', '10h', '3d', '1d')}; wk = G.frame('1w', d0, mon)
            guarded_calls = calls[k0:]
        fp = {nm: P.frame(nm, d0 + 3, l2t.S3_DAY) for nm in fr}
        frames_equal = {nm: arrays_equal(fr[nm], fp[nm]) for nm in fr}; frames_equal['1w'] = arrays_equal(wk, P.frame('1w', d0, mon))
        no_last = not any(c[0] == 'last_min' for c in guarded_calls) and all(c[1][1] <= l2t.S3_DAY for c in guarded_calls if c[0] == 'm1')
        # a window too close to a last stored day inside S3: Store.frame's answer would depend on the store's last minute
        M2 = l2t.synth_minutes('2025-12-01', 10); p2 = l2t.sqlite_store('s3edge', M2); G2 = lib.guarded_store(p2)
        edge = refusals([('frame 1h ending 2025-12-09 on a store that ends 2025-12-10', lambda: G2.frame('1h', int(lib._day('2025-12-01')), l2t.S3_DAY))])
        with l2t.temp_vault('L2 test on a synthetic store'):
            opened = dict(m1=arrays_equal(G.m1(), P.m1()), last_min=G.last_min() == P.last_min(), frame=arrays_equal(G.frame('1h'), P.frame('1h')), verify=G.verify(1)['ok'] is True,
                          stats=G.stats()['ok'] is True, week=arrays_equal(G.bars('1w', limit=None), P.bars('1w', limit=None)))
        closed_again = refusals([('m1() after the block', lambda: G.m1())])
        P.close(); G.close(); G2.close()
        ok = (all(v == 'S3Refused' for v in ref.values()) and not reached and all(same.values()) and all(frames_equal.values()) and no_last
              and all(v == 'S3Refused' for v in edge.values()) and all(opened.values()) and closed_again == {'m1() after the block': 'S3Refused'})
        return ok, (f"a synthetic store that runs into S3, behind lib's guard, no vault open: {len(ref)} requests refused ({sorted(set(ref.values()))}) with {len(reached)} reaching the snapshot's "
                    f"Store ({n0} calls recorded: Store.frame('1w') is entered and its bars request refused); ranges that end by 2025-12-09 equal the plain Store's {same}; Store.frame behind "
                    f"the guard equals the plain Store.frame {frames_equal} without a last_min call and with every m1 request ending by day {l2t.S3_DAY} {no_last}; a window within three "
                    f"days of a last stored day inside S3 is refused {edge}; with a registered vault opening everything is the snapshot's own {opened}; closed again after it {closed_again}")
    R.run('S3-store', "the guarded store: every method that reads rows refuses an S3 request before the snapshot's Store is asked; allowed ranges are bit-identical", store_guard)

    def window_loaders():
        import lib_engine as LE
        pth = s3_store()
        with use_store(guarded(pth)), l2t.counted(H.Store, 'm1', 'alt', 'bars', 'last_min', 'frame') as calls:
            ref = refusals([('minutes()', lambda: lib.minutes()), ("minutes('2025-12-01')", lambda: lib.minutes('2025-12-01')), ("minutes('2025-12-01', '2025-12-10')", lambda: lib.minutes('2025-12-01', '2025-12-10')),
                            ('binance_minutes()', lambda: lib.binance_minutes()), ('cex_quotes()', lambda: lib.cex_quotes()), ("cex_quotes('2025-12-08', '2025-12-11')", lambda: lib.cex_quotes('2025-12-08', '2025-12-11')),
                            ("frame('h1')", lambda: lib.frame('h1')), ("replay_book('2025-12-07', '2025-12-10')", lambda: lib.replay_book('2025-12-07', '2025-12-10', rows=False)),
                            ('MinuteData()', lambda: LE.MinuteData()), ("MinuteData('2025-12-01', '2025-12-12')", lambda: LE.MinuteData('2025-12-01', '2025-12-12'))])
            reached = len(calls)
            if any(v == 'read' for v in ref.values()): return False, f"through lib on a store that runs into S3, no vault open, the loaders read it: {ref} ({reached} requests reached the snapshot's Store)"
            m = lib.minutes('2025-12-01', '2025-12-09'); q = lib.cex_quotes('2025-12-07', '2025-12-09'); bn = lib.binance_minutes('2025-12-01', '2025-12-09')
            _, _, B, Tr = lib.replay_book('2025-12-07', '2025-12-09', rows=False); D = LE.MinuteData('2025-12-01', '2025-12-09'); fh = lib.frame('h1', '2025-12-01', '2025-12-09')
            with l2t.temp_vault('L2 test on a synthetic store'): allm = lib.minutes(); allq = lib.cex_quotes()
        pre = (len(m) == 8 * 1440 and m.index.max() < S3T and len(q) == 2 * 1440 and q.index.max() < S3T and len(bn) == 8 * 1440 and B.index.max() < S3T and Tr.index.max() < S3T
               and int(D.em.max()) < LIM and int(np.asarray(fh['t1']).max()) <= LIM)
        vault = len(allm) == 31 * 1440 - 2 and allm.index.max() >= S3T and len(allq) == 31 * 1440
        ok = all(v == 'S3Refused' for v in ref.values()) and reached == 0 and pre and vault
        return ok, (f"through lib on the guarded synthetic store, no vault open: {ref}; requests that reached the snapshot's Store: {reached}; with an end at 2025-12-09 the loaders "
                    f"return rows before 2025-12-09 00:00 only {pre} (minutes {len(m):,}, quotes {len(q):,}); under a registered vault opening minutes() and cex_quotes() return every stored row {vault}")
    R.run('S3-windows', 'minutes, binance_minutes, cex_quotes, frame, replay_book and MinuteData: no window, or a window into S3, is refused before any query', window_loaders)

    def series_loaders():
        pth = s3_store(); M = _S3S['M']; c = np.asarray(M['c']); em = np.asarray(M['em']); cdir = fresh('s3_cache')
        pos = lambda minute: int(np.searchsorted(em, minute))
        with use_store(guarded(pth)), patched(lib, 'CACHE', cdir):
            with l2t.counted(H.Store, 'm1', 'last_min') as calls:
                e = lib.daily_close('engine'); u = lib.daily_close('utc0'); e7 = lib.daily_close('engine', '2025-12-07 15:00')
                r5 = lib.rv5_daily(); r5b = lib.rv5_daily()
                if max(e.index[-1], u.index[-1], r5.index[-1]) > lib.S2[1]:
                    return False, (f"on a store that runs into S3, no vault open, the whole-series loaders return S3 days: last day of daily_close('engine') {e.index[-1].date()}, "
                                   f"daily_close('utc0') {u.index[-1].date()}, rv5_daily {r5.index[-1].date()}; m1 requests {sorted({str(a[:2]) for n, a in calls if n == 'm1'})}")
                r1 = lib.rv1_daily()
            ref = refusals([("daily_close('engine', '2025-12-09')", lambda: lib.daily_close('engine', '2025-12-09')), ("daily_close('utc0', '2025-12-12')", lambda: lib.daily_close('utc0', '2025-12-12')),
                            ("rv5_daily('2025-12-09')", lambda: lib.rv5_daily('2025-12-09'))])
            files_closed = sorted(os.listdir(cdir))
            m1_ends = sorted({a[1] for n, a in calls if n == 'm1'})
            with l2t.temp_vault('L2 test on a synthetic store'):
                eo = lib.daily_close('engine'); r5o = lib.rv5_daily(); r1o = lib.rv1_daily()
            files_open = sorted(os.listdir(cdir))
            again = lib.rv5_daily()
        last = lib.S2[1]
        eng = (e.index[-1] == last and len(e) == 20 and e.iloc[-1] == c[pos(LIM)] and e.iloc[-2] == c[pos(LIM - 1440)] and e7.index[-1] == lib.T('2025-12-07') and e7.iloc[-1] == e.iloc[-2])
        utc = u.index[-1] == last and len(u) == 19 and u.iloc[-1] == c[pos(LIM) - 1]
        rv = (r5.index[-1] == last and r5.equals(r5b) and r1.index[-1] == last and files_closed == ['rv1_s2.csv', 'rv5_s2.csv']
              and int(pd.read_csv(os.path.join(cdir, 'rv5_s2.csv')).day.max()) == l2t.S3_DAY - 1 and int(pd.read_csv(os.path.join(cdir, 'rv1_s2.csv')).day.max()) == l2t.S3_DAY - 1)
        reads = m1_ends[-1] == l2t.S3_DAY + 1 and m1_ends[-2] <= l2t.S3_DAY and not any(n == 'last_min' for n, _ in calls)      # only m1_minute's read of the boundary block goes past day S3
        opened = (eo.index[-1] == lib.T('2025-12-20') and r5o.index[-1] == lib.T('2025-12-20') and r1o.index[-1] == lib.T('2025-12-20') and files_open == ['rv1.csv', 'rv1_s2.csv', 'rv5.csv', 'rv5_s2.csv']
                  and again.index[-1] == last and eo[eo.index <= last].equals(e) and r5o[r5o.index <= last].equals(r5))
        ok = eng and utc and rv and reads and all(v == 'S3Refused' for v in ref.values()) and opened
        return ok, (f"on the guarded synthetic store, no vault open: daily_close('engine') ends on 2025-12-08 with the close of the minute stamped 2025-12-09 00:00, the one row of that "
                    f"day it takes (the engine's clock) {eng}; daily_close('utc0') ends on 2025-12-08 with that day's last minute {utc}; rv5_daily and rv1_daily end on 2025-12-08 and cache "
                    f"under their own names {files_closed} {rv}; m1 requests end by day {l2t.S3_DAY} except the boundary minute's {reads}; an end inside S3: {ref}; under a registered vault "
                    f"opening they run to the store's last day, cached apart ({files_open}), and agree on the days before S3 {opened}")
    R.run('S3-series', 'daily_close, rv5_daily and rv1_daily end on 2025-12-08 without an open vault; the engine close takes the one minute that closes that day', series_loaders)

    def file_loaders():
        root = fresh('s3_files'); fro = os.path.join(root, 'frozen'); os.makedirs(fro); opened_files = []
        days = pd.date_range('2025-12-01', '2025-12-15', freq='D')
        pd.DataFrame(dict(time=[str(d.date()) for d in days], PriceUSD=np.arange(15.) + 90000, AssetCompletionTime=1, CapMrktCurUSD=np.arange(15.))).to_csv(os.path.join(fro, 'cm_btc.csv'), index=False)
        pd.DataFrame(dict(date=[str(d.date()) for d in days], rate=np.linspace(.04, .05, 15))).to_csv(os.path.join(fro, 'rf_daily.csv'), index=False)
        rc = os.path.join(root, 'data', 'research_cache')
        for mth, y, mo in (('2025-11', 2025, 11), ('2025-12', 2025, 12), ('2026-01', 2026, 1)):
            zip_csv(os.path.join(rc, 'funding', f'BTCUSDT-fundingRate-{mth}.zip'), ['calc_time', 'funding_interval_hours', 'last_funding_rate'],
                    [(ms(y, mo, d, h), 8, 1e-4) for d in range(1, 29) for h in (0, 8, 16)])
            zip_csv(os.path.join(rc, 'premium', f'BTCUSDT-1d-{mth}.zip'), None,
                    [(ms(y, mo, d), 1e-4, 2e-4, 0., 1e-4, 0, ms(y, mo, d) + 86399999, 0, 0, 0, 0, 0) for d in range(1, 29)])
        for d in range(6, 12):
            zip_csv(os.path.join(rc, 'metrics', f'BTCUSDT-metrics-2025-12-{d:02d}.zip'), ['create_time', 'symbol', 'sum_open_interest'],
                    [(f'2025-12-{d:02d} {h:02d}:00:00', 'BTCUSDT', 1000 + h) for h in range(24)])
        real_zip = lib._zip_rows
        def zip_rec(path, header=True): opened_files.append(os.path.basename(path)); return real_zip(path, header)
        with patched(lib, 'FROZEN', fro), patched(lib, 'ROOT', root), patched(lib, '_zip_rows', zip_rec):
            cm = lib.cm(1); cm0 = lib.cm(0, os.path.join(fro, 'cm_btc.csv')); rf = lib.rf(); fu = lib.funding(); fd = lib.funding_daily(); me = lib.metrics(); pr = lib.premium()
            closed_files = sorted(opened_files); del opened_files[:]
            if max(cm.index.max(), rf.index.max(), fu.index.max(), me.index.max(), pr.index.max()) >= S3T:
                return False, (f"synthetic files that run into S3, no vault open: the loaders return S3 rows (last rows: cm {cm.index.max().date()}, rf {rf.index.max().date()}, funding "
                               f"{fu.index.max().date()}, metrics {me.index.max().date()}, premium {pr.index.max().date()}); files opened {len(closed_files)}, of S3 months or days "
                               f"{sum(('2026-01' in f) or f.endswith(('2025-12-09.zip', '2025-12-10.zip', '2025-12-11.zip')) for f in closed_files)}")
            with l2t.temp_vault('L2 test on synthetic files'):
                cmo = lib.cm(1); rfo = lib.rf(); fuo = lib.funding(); meo = lib.metrics(); pro = lib.premium()
            open_files = sorted(set(opened_files))
        last = lib.S2[1]
        cut = (cm.index.max() == last and cm0.index.max() == last and float(cm.PriceUSD.iloc[-1]) == 90006. and rf.index.max() == last and fu.index.max() == lib.T('2025-12-08 16:00') and fd.index.max() == last
               and me.index.max() == lib.T('2025-12-08 23:00') and pr.index.max() == last)
        skipped = (not any('2026-01' in f for f in closed_files) and not any(f.endswith(('2025-12-09.zip', '2025-12-10.zip', '2025-12-11.zip')) for f in closed_files)
                   and sum('2025-12.zip' in f for f in closed_files) == 3 and sum('metrics-2025-12-08' in f for f in closed_files) == 1)
        whole = (cmo.index.max() == lib.T('2025-12-16') and rfo.index.max() == lib.T('2025-12-15') and fuo.index.max() == lib.T('2026-01-28 16:00') and meo.index.max() == lib.T('2025-12-11 23:00')
                 and pro.index.max() == lib.T('2026-01-28') and any('2026-01' in f for f in open_files) and fuo[fuo.index < S3T].equals(fu))
        names = lib._files_before_s3(['a-2025-12.zip', 'a-2026-01.zip', 'b-2025-12-08.zip', 'b-2025-12-09.zip', 'no_date.csv', 'c-2024-01-31.zip']) == ['a-2025-12.zip', 'b-2025-12-08.zip', 'c-2024-01-31.zip', 'no_date.csv']
        return cut and skipped and whole and names, (
            f"synthetic files (a Coin Metrics csv, a risk-free csv, monthly funding and premium zips, daily metrics zips) that run into S3, no vault open: cm, rf, funding, funding_daily, metrics "
            f"and premium end on 2025-12-08 {cut}; the files of S3 months and days are not opened ({len(closed_files)} opened: the 2025-12 files are, and their S3 rows cut) {skipped}; "
            f"lib._files_before_s3 on names {names}; under a registered vault opening every row is returned and the rows before S3 are unchanged {whole}")
    R.run('S3-files', 'cm, rf, funding, metrics and premium: the files of S3 periods are not opened and the rows from 2025-12-09 are cut before anything is computed', file_loaders)

    def download_loaders():
        d = fresh('s3_dl'); seen = []
        def month_zip(m):
            t0 = pd.Timestamp(m + '-01', tz='UTC'); n = (t0 + pd.offsets.MonthEnd(0)).day
            return zip_csv(os.path.join(d, f'k_{m}.zip'), None, [(lib.epoch_ms(t0 + pd.Timedelta(days=k)), 100 + k, 101 + k, 99 + k, 100.5 + k, 10, 0, 1000, 5, 4, 400, 0) for k in range(n)])
        def fake_dl(url, name=None, post=None, **k):
            seen.append((url, name, post)); p_ = os.path.join(d, f'f{len(seen)}')
            if name and name.endswith('.zip') and name.startswith('spot_'): return month_zip(name.rsplit('_', 1)[1][:7])
            if name and name.startswith('bvol_'): raise FileNotFoundError(url)
            if 'deribit' in url: json.dump(dict(result=dict(data=[[ms(2025, 12, 8, 22) + 3600000 * i, 50, 51, 49, 50.5] for i in range(4)], continuation=None)), open(p_, 'w')); return p_
            if 'fred' in url: pd.DataFrame(dict(DATE=[f'2025-12-{x:02d}' for x in range(1, 16)], X=np.arange(15.))).to_csv(p_, index=False); return p_
            if 'trade.cex.io' in url:
                tr = [] if sum('trade.cex.io' in u for u, _, _ in seen) > 1 else [dict(tradeId=i, dateISO=f'2025-12-08T23:5{i}:00Z', price='1', amount='1') for i in range(3)] + [dict(tradeId=9, dateISO='2025-12-09T00:00:01Z', price='1', amount='1')]
                json.dump(dict(data=dict(trades=tr)), open(p_, 'w')); return p_
            if 'hyperliquid' in url: json.dump([] if sum('hyperliquid' in u for u, _, _ in seen) > 1 else [dict(time=ms(2025, 12, 8, 22) + 3600000 * i, fundingRate='0.0001') for i in range(5)], open(p_, 'w')); return p_
            if 'kraken' in url: json.dump(dict(rates=[dict(timestamp=f'2025-12-{x:02d}T00:00:00Z', relativeFundingRate=1e-5) for x in range(5, 13)]), open(p_, 'w')); return p_
            if 'funding-rate-history' in url: json.dump(dict(data=[] if 'after=' in url else [dict(fundingTime=str(ms(2025, 12, x)), fundingRate='0.0001') for x in range(5, 13)]), open(p_, 'w')); return p_
            if 'lending-rate-history' in url: json.dump(dict(data=[] if 'after=' in url else [dict(ts=str(ms(2025, 12, x)), rate='0.01', lendingRate='0.01') for x in range(5, 13)]), open(p_, 'w')); return p_
            raise AssertionError(url)
        with patched(lib, 'dl', fake_dl):
            k = lib.binance_klines('TESTUSDT', '1d', 'spot', '2025-10-15'); months = [n_.rsplit('_', 1)[1][:7] for _, n_, _ in seen]; del seen[:]
            if k.index.max() >= S3T:
                return False, f"fake downloads, no vault open: binance_klines without an end asks for the months {months} and returns rows to {k.index.max().date()} (S3 rows, no guard)"
            ref = refusals([("binance_klines(end='2025-12-31')", lambda: lib.binance_klines('TESTUSDT', '1d', 'spot', '2025-10-15', '2025-12-31')), ("bvol(end='2025-12-09')", lambda: lib.bvol('B', '2025-12-01', '2025-12-09')),
                            ("deribit_dvol(end='2026-01-01')", lambda: lib.deribit_dvol('3600', '2025-12-01', '2026-01-01')), ("cex_trades('2025-12-08', '2025-12-10')", lambda: lib.cex_trades('2025-12-08', '2025-12-10')),
                            ("hl_funding(end='2025-12-31')", lambda: lib.hl_funding('2025-12-01', '2025-12-31')), ("quarterly_klines(end='2025-12-31')", lambda: lib.quarterly_klines('cm', '1d', '2025-01-01', '2025-12-31'))])
            asked = len(seen)
            lib.bvol('B', '2025-12-06'); bv = [n_ for _, n_, _ in seen]; del seen[:]
            dv = lib.deribit_dvol('3600', '2025-12-07'); dv_url = seen[0][0]; del seen[:]
            ct = lib.cex_trades('2025-12-08', '2025-12-09'); del seen[:]
            hl = lib.hl_funding('2025-12-07'); fr = lib.fred('X'); kr = lib.kraken_funding(); of = lib.okx_funding(); ol = lib.okx_lending(); del seen[:]
            with l2t.temp_vault('L2 test on fake downloads'):
                ko = lib.binance_klines('TESTUSDT', '1d', 'spot', '2025-10-15'); fro_ = lib.fred('X'); olo = lib.okx_lending()
        last = lib.S2[1]
        cut = (months == ['2025-10', '2025-11', '2025-12'] and k.index.max() == last and k.asset_id.nunique() == 1 and bv == [f'bvol_B_2025-12-0{x}.zip' for x in (6, 7, 8)]
               and f'end_timestamp={ms(2025, 12, 9)}&' in dv_url and dv.index.max() == lib.T('2025-12-08 23:00') and len(ct) == 3 and ct.index.max() < S3T and hl.index.max() == lib.T('2025-12-08 23:00')
               and fr.index.max() == last and kr.index.max() == last and of.index.max() == last and ol.index.max() == last)
        whole = ko.index.max() == lib.T('2025-12-31') and fro_.index.max() == lib.T('2025-12-15') and olo.index.max() == lib.T('2025-12-12')
        ok = cut and all(v == 'S3Refused' for v in ref.values()) and asked == 0 and whole
        return ok, (f"fake downloads that run into S3, no vault open: binance_klines without an end asks for the months {months} and returns rows to 2025-12-08; bvol asks for the daily "
                    f"files to 2025-12-08 only; deribit_dvol's range ends at 2025-12-09 00:00 and a row stamped there is cut; cex_trades, hl_funding, fred, kraken_funding, okx_funding and "
                    f"okx_lending return rows before 2025-12-09 only {cut}; an explicit end inside S3: {ref} with {asked} downloads asked for; under a registered vault opening the rows of "
                    f"S3 come back (klines to 2025-12-31, V0.11's default end) {whole}")
    R.run('S3-downloads', 'the download loaders end on 2025-12-08 by default, refuse an end inside S3 before any download, and cut whole-history files', download_loaders)

    def engine_inputs():
        import lib_engine as LE
        # (1) the cut on synthetic inputs
        I, F, trips, n, nd = synth_inputs('s'); Ic, Fc, Tc = LE.cut_inputs(I, F, trips, '2025-12-08')
        syn = (len(Ic['idx']) == 4 and len(Ic['b5']) == 4 * 288 and Ic['b5'].index[-1] == S3T and Ic['idx'][-1] == lib.S2[1] and len(Ic['day']) == len(Ic['Vd']) == len(Ic['newday']) == len(Ic['quarter']) == 4 * 288
               and int(Ic['day'][-1]) == 3 and len(Ic['d']) == len(Ic['E0']) == len(Ic['size']) == len(Ic['vol']) == len(Ic['dt']) == 4 and len(Fc) == 4 and int(Fc.t0.iloc[-1]) == 3 * 288
               and int(Fc.t1.iloc[-1]) == 4 * 288 - 1 and Fc[['hi', 'lo', 'up', 'dn', 'R', 'rc']].iloc[-1].isna().all() and Fc[['hi', 'lo', 'up', 'dn', 'R', 'rc']].iloc[:-1].notna().all().all()
               and Fc[['Rhat', 'kd_50', 'ku_50']].equals(F[['Rhat', 'kd_50', 'ku_50']].iloc[:4]) and [len(x) for x in Tc['cex0'].values()] == [2] and Tc['cex0'][(20, 1, 1.2)].t.max() == S3T
               and len(I['b5']) == n and len(F) == nd and LE.cut_inputs(Ic, Fc, Tc, '2025-12-08')[0] is Ic)
        # (2) the real cache: loaded, cut before Prep; booleans and counts only (no price, return or statistic)
        with patched(LE, '_IN', {}):
            B = LE.inputs(); I_ = B['I']; P = B['P']; F_ = B['F']
            real = dict(last_day=I_['idx'][-1] == lib.S2[1], last_bar=I_['b5'].index[-1] == S3T, bars_days_meet=int(np.asarray(I_['day'])[-1]) == len(I_['idx']) - 1,
                        arrays=len(I_['day']) == len(I_['Vd']) == len(I_['newday']) == len(I_['quarter']) == len(I_['b5']) == P.n, days=len(I_['d']) == len(I_['E0']) == len(I_['size']) == len(I_['vol']) == len(I_['dt']) == len(I_['idx']),
                        F_rows=len(F_) == len(I_['idx']) and int(F_.t0.max()) < P.n and int(F_.t1.max()) == P.n - 1, F_last_open=bool(F_[['hi', 'lo', 'up', 'dn', 'R', 'rc']].iloc[-1].isna().all()),
                        trips=all(len(x) == 0 or x.t.max() <= S3T for tt in B['trips'].values() for x in tt.values()), funding=B['FUND'].index.max() < S3T, rf=B['RF'].index.max() < S3T,
                        state=B.get('s3_state', 'missing') is None)
            counts = (len(I_['b5']), len(I_['idx']))
            ec = LE.engine_close(); close_ok = ec.index[-1] == lib.S2[1] and len(ec) == len(I_['idx'])
            ref = refusals([("engine_close('2025-12-09')", lambda: LE.engine_close('2025-12-09')), ('build_inputs(force=True)', lambda: LE.build_inputs(force=True)),
                            ("reduced_inputs: a build", lambda: LE.reduced_inputs('no_such_cached_name')), ("bench_run(end='2026-01-01')", lambda: LE.bench_run('hold', 85., 'cex0', '2022-01-01', '2026-01-01', key=None, save=False))])
            # (3) the engine on the cut inputs: it stops with engine day 2025-12-08 whatever the caller passes, and equals the end-hook run
            r = LE._run('cex0', short=0., no_rf=True, capital=85., start='2022-01-01'); r2 = LE._run('cex0', X=dict(end='2025-12-08'), short=0., no_rf=True, capital=85., start='2022-01-01')
            run_ok = (r['days'].index[-1] == lib.S2[1] and r['days'].value.equals(r2['days'].value) and int((r['days'].index >= lib.S2[0]).sum()) == 1438 and len(r['days']) == 1439
                      and r['days'].index[0] == lib.T('2021-12-31') and r['close'] == float(I_['b5'].close.iloc[-1])
                      and all(c_['quarter'] <= '2025-10-01' for c_ in r['choices']) and (not len(r['L']) or r['L'].time.max() <= S3T))
        # (4) the cache files: pinned hashes; a missing file is copied byte for byte from V0.11's cache, never rebuilt
        d = fresh('s3_cachefiles'); open(os.path.join(d, 'F.pkl'), 'wb').write(b'not the pinned file')
        with patched(lib, 'CACHE', d):
            tam = refusals([('a changed F.pkl', lambda: LE._input_file('F.pkl'))]); p_ = LE._input_file('trips.pkl')
        copied = lib.sha256_file(p_) == LE.ENGINE_INPUT_SHA['trips.pkl'] == lib.sha256_file(os.path.join(LE.V011_CACHE, 'trips.pkl'))
        pins = all(lib.sha256_file(os.path.join(lib.CACHE, f_)) == h_ for f_, h_ in LE.ENGINE_INPUT_SHA.items())
        ok = syn and all(real.values()) and close_ok and all(v == 'S3Refused' for v in ref.values()) and run_ok and tam == {'a changed F.pkl': 'RuntimeError'} and copied and pins
        return ok, (f"lib_engine.cut_inputs on synthetic inputs: the bars to the one stamped 2025-12-09 00:00, the days to 2025-12-08, the last window's outcome columns blanked, its forecast "
                    f"kept, the trips to the last bar {syn}; the real cache (pinned SHA-256 {pins}) loaded without a vault: {counts[0]:,} bars and {counts[1]:,} days kept, {real}; "
                    f"engine_close ends 2025-12-08 {close_ok}; refused: {ref}; an engine run from 2022-01-01 without an end hook stops on 2025-12-08 after S2's 1,438 days (and the "
                    f"engine's start-day row), equals the end-hook run, and its 'close', choices and ledger hold nothing after the cut {run_ok}; a changed cache file is not loaded {tam}; a missing one is copied byte for byte from V0.11's cache {copied}")
    R.run('S3-engine', 'the engine inputs: pinned cache files, never rebuilt; cut at the end of S2 on the engine clock before anything is computed; the engine never steps into S3', engine_inputs)

    def fixtures_only():
        # a test's synthetic vault opening (l2t.temp_vault) reaches no real data: the real store and the real engine-input cache stay closed
        # (lib), and lib's folders of real files and its download function are out of reach (the helper), so a loader that a test forgot to
        # point at fixtures fails loudly. Nothing real is read here: every call fails before a real file is opened.
        import lib_engine as LE
        real = {n: getattr(lib, n) for n in ('ROOT', 'FROZEN', 'DLCACHE')}; real_dl = lib.dl; got = {}; where = {}
        real_store = lib.store()                                                         # the real store behind lib's guard (opening it reads no row)
        calls = [('cm', lambda: lib.cm()), ('rf', lambda: lib.rf()), ('funding', lambda: lib.funding()), ('funding_daily', lambda: lib.funding_daily()), ('metrics', lambda: lib.metrics()),
                 ('premium', lambda: lib.premium()), ('binance_klines', lambda: lib.binance_klines('BTCUSDT', '1d', 'spot', '2025-11-01')), ('quarterly_klines', lambda: lib.quarterly_klines('cm', '1d', '2025-01-01')),
                 ('bvol', lambda: lib.bvol('BTCBVOLUSDT', '2025-12-01')), ('deribit_dvol', lambda: lib.deribit_dvol('3600', '2025-12-01')), ('fred', lambda: lib.fred('DGS3MO')),
                 ('cex_trades', lambda: lib.cex_trades('2025-12-01', '2025-12-20')), ('hl_funding', lambda: lib.hl_funding('2025-12-01')), ('kraken_funding', lambda: lib.kraken_funding()),
                 ('okx_funding', lambda: lib.okx_funding()), ('okx_lending', lambda: lib.okx_lending()),
                 ('the real minute store, m1()', lambda: lib.store().m1()), ("lib.daily_close('engine') on the real store", lambda: lib.daily_close('engine')),
                 ('lib.minutes() on the real store', lambda: lib.minutes()), ('lib.cex_quotes() on the real store', lambda: lib.cex_quotes())]
        with no_sockets() as hits, l2t.counted(H.Store, 'm1', 'alt', 'bars', 'last_min') as store_calls:
            with l2t.temp_vault('L2 test that forgot its fixtures'):
                inside = {n: getattr(lib, n) for n in real}; inside_dl = lib.dl; empty = os.path.dirname(inside['ROOT'])
                for nm, fn in calls:
                    try: fn(); got[nm] = 'read'
                    except lib.S3Refused: got[nm] = 'S3Refused'
                    except FileNotFoundError as ex: got[nm] = 'FileNotFoundError'; where[nm] = str(ex.filename or '').startswith(empty)
                    except Exception as ex: got[nm] = type(ex).__name__
                n_store = len(store_calls)                                               # requests that reached the snapshot's Store from the real store: none
                eng = LE.inputs()['I']                                                   # the real engine-input cache under the synthetic opening: cut at the end of S2
                eng_cut = (len(eng['idx']), eng['idx'][-1] == lib.S2[1], LE._vault())
                with patched(lib, '_STORE', None):                                       # a process that had not opened the store yet: lib.store() looks under the empty folder
                    try: lib.store().m1(); unopened = 'read'
                    except Exception as ex: unopened = type(ex).__name__
                    looked = os.path.abspath(lib.store().path).startswith(empty)
            n_sock = len(hits)
        restored = all(getattr(lib, n) == v for n, v in real.items()) and lib.dl is real_dl and lib.s3_batch() is None and not os.path.exists(empty) and lib.store() is real_store
        moved = all(inside[n] != real[n] and inside[n].startswith(os.path.join(l2t.TMPD, 'no_real_files')) for n in real) and inside_dl is not real_dl
        ok = (moved and restored and 'read' not in got.values() and set(got.values()) <= {'S3Refused', 'FileNotFoundError'} and all(where.values()) and n_sock == 0 and n_store == 0
              and eng_cut[1] and eng_cut[2] is None and unopened == 'OperationalError' and looked)
        return ok, (f"inside a test's synthetic vault opening, with nothing pointed at fixtures: lib.ROOT, lib.FROZEN and lib.DLCACHE point at an empty fixture folder and lib.dl is not the "
                    f"real one {moved}; {len(got)} loaders of real files, cached downloads and the real store called without fixtures: {sorted(set(got.values()))} (none read; every "
                    f"FileNotFoundError names a path in the empty folder {all(where.values())}); sockets tried {n_sock}; requests that reached the snapshot's Store {n_store}; the real "
                    f"engine-input cache is still cut at 2025-12-08 ({eng_cut[0]:,} days) {eng_cut[1]}; a process that had not opened the store yet looks for it under the empty folder "
                    f"{looked} and gets {unopened} (no file there); everything restored after the block {restored}")
    R.run('S3-fixtures', "a test's synthetic vault opening reaches no real data: real files, cached downloads, the real store and the real engine inputs stay out of reach", fixtures_only)

    def real_cut():
        # the cut on the real store and the real engine inputs, rows before S3 only (booleans and counts): the bounded daily loaders against
        # each other and against V0.11's stored RV5; the one row stamped 2025-12-09 that is read is the minute that closes engine day
        # 2025-12-08 (the engine's clock, D-V12-L2-9)
        import lib_engine as LE
        st = lib.store(); cdir = fresh('s3_real_cache')
        with l2t.counted(H.Store, 'm1', 'last_min', 'alt', 'bars') as calls:
            e = lib.daily_close('engine'); u = lib.daily_close('utc0')
            with patched(lib, 'CACHE', cdir): r5 = lib.rv5_daily()
        ends = sorted({a[1] for n, a in calls if n == 'm1'}); n_other = sum(n != 'm1' for n, _ in calls)
        with patched(LE, '_IN', {}): ec = LE.engine_close()
        j = e.reindex(ec.index); eng = bool(j.notna().all() and np.array_equal(j.values, ec.values)) and len(e) == len(ec) and e.index[-1] == lib.S2[1]
        v = pd.read_csv(os.path.join(l2t.V011, 'cache', 'rv5.csv'), float_precision='round_trip'); v = v[v.day < l2t.S3_DAY]      # V0.11's stored file: cut before S3 before anything is compared
        v.index = pd.to_datetime(v.day * 86400, unit='s', utc=True)
        rv = len(v) == len(r5) and v.index.equals(r5.index) and all(np.array_equal(v[c_].values, r5[c_].values) for c_ in ('rv5', 'c', 'n5')) and r5.index[-1] == lib.S2[1]
        reads = getattr(st, 's3_guard', False) and ends == [l2t.S3_DAY, l2t.S3_DAY + 1] and n_other == 0 and u.index[-1] == lib.S2[1] and sorted(os.listdir(cdir)) == ['rv5_s2.csv']
        return eng and rv and reads, (
            f"the real store behind the guard, no vault open: daily_close('engine') ends on 2025-12-08 and equals lib_engine.engine_close() from the cut engine inputs on all {len(ec):,} "
            f"days {eng}; rv5_daily ends on 2025-12-08 and equals V0.11's stored rv5.csv cut at 2025-12-08 bit for bit on {len(r5):,} days {rv}; the minute requests that reached the "
            f"store end at day {l2t.S3_DAY} (2025-12-09, exclusive), plus the one for the minute stamped 2025-12-09 00:00 that closes engine day 2025-12-08; no last_min, bars or quote "
            f"request; daily_close('utc0') ends on 2025-12-08 {reads}")
    R.run('S3-real', 'on the real store and engine inputs, rows before S3 only: the bounded daily loaders agree with each other and with V0.11 to 2025-12-08', real_cut)

    def registry():
        import s3_registry as SR
        r = SR.check(); cand = SR.candidates()
        # the check itself: a function that reads the store without a guard is found, and a wrong class is caught
        d = fresh('s3_registry'); pth = os.path.join(d, 'lib_probe.py')
        open(pth, 'w').write("import pandas as pd\ndef leak(path):\n    return pd.read_csv(path)\ndef fine(path):\n    return s3_cut(pd.read_csv(path))\ndef claims(path):\n    return pd.read_csv(path)\n")
        probe = SR.check([pth], {'lib_probe.fine': ('guard', 'cuts'), 'lib_probe.claims': ('guard', 'says it cuts')})
        self_ok = probe['unclassified'] == ['lib_probe.leak'] and probe['guard_without_call'] == ['lib_probe.claims'] and not probe['stale']
        by = {}
        for v in SR.REGISTRY.values(): by[v[0]] = by.get(v[0], 0) + 1
        ok = not any(r.values()) and self_ok
        return ok, (f"{len(cand)} lib functions call a data source (the store, a file, a download); every one is classified in tests_l2/s3_registry.py ({by}): unclassified {r['unclassified']}, "
                    f"stale {r['stale']}, 'guard' without a guard call {r['guard_without_call']}, 'store' that reads a file {r['store_with_file']}, 'via' problems {r['via_bad']}; "
                    f"the check finds an unguarded reader and a wrong class in a probe file {self_ok}")
    R.run('S3-registry', 'every lib function that reads stored or downloaded data is classified: it applies the guard, reads through the guarded store, or reads no market data', registry)

    res = l2t.run_four(['lib.s3_days', 'lib.s3_end', 'lib.s3_cut', 'lib_engine.cut_inputs', 'lib_engine._cut_bench', 'lib_engine._bench_file'])
    for fn, tests in res.items():
        for tname, per, eq in tests:
            R.check(f'L2-19:{fn}', eq, f'{fn}: equal outputs and checked stamps at s, ms, us, ns ({tname})', str(per))


def synth_inputs(unit):
    """synthetic engine inputs in the frozen build's shape (I: d, idx, dt, E0, size, b5, day, Vd, quarter, newday, vol; F: the daily range
    windows; trips), six engine days 2025-12-05 .. 2025-12-10 of 288 five-minute bars each, at one index resolution"""
    nd = 6; n = nd * 288
    idx = pd.date_range('2025-12-05', periods=nd, freq='D', tz='UTC').as_unit(unit); bars = pd.date_range('2025-12-05 00:05', periods=n, freq='5min', tz='UTC').as_unit(unit)
    px = 90000. + np.arange(n, dtype=float); day = np.repeat(np.arange(nd), 288)
    b5 = pd.DataFrame(dict(open=px, high=px + 5, low=px - 5, close=px + 1, volume=np.full(n, 2.), fill=px), index=bars)
    daily = pd.DataFrame(dict(open=px[::288], high=px[::288] + 300, low=px[::288] - 5, close=px[287::288], volume=np.full(nd, 576.), fill=px[287::288]), index=idx)
    I = dict(d=daily, idx=idx, dt=idx + pd.Timedelta(days=1), E0=pd.Series(np.linspace(.5, 1., nd), index=idx), size=pd.Series(np.full(nd, .02), index=idx), b5=b5, day=day,
             Vd=np.full(n, 576.), P={}, bars={}, quarter=np.zeros(n, bool), newday=np.r_[True, day[1:] != day[:-1]], vol=pd.Series(np.full(nd, .03), index=idx, name='close'))
    t0 = np.arange(nd) * 288; t1 = np.r_[t0[1:], n - 1]
    F = pd.DataFrame(dict(t0=t0, t1=t1, ref=px[t0], hi=px[t0] + 300., lo=px[t0] - 5., up=.003, dn=.0001, R=.0031, rc=.003, Rhat=np.linspace(.02, .03, nd), kd_50=.5, ku_50=.6), index=bars[t0])
    F.iloc[-1, [F.columns.get_loc(c) for c in ('hi', 'lo', 'up', 'dn', 'R', 'rc')]] = np.nan          # the frozen windows(): the forming last window has no outcome yet
    tt = pd.DataFrame(dict(ret=[.01, .02, .03], t=pd.DatetimeIndex([bars[100], bars[4 * 288 - 1], bars[4 * 288]]).as_unit('s')))   # the second closes on the bar stamped 2025-12-09 00:00
    return I, F, {'cex0': {(20, 1, 1.2): tt}}, n, nd


# ---- four-resolution tests of R3's time-indexed functions (L2-19; registered on import, run by test_l2_19's meta-check and by main)
@four_units('lib.frame28')
def fu_frame28(unit):
    M = l2t.synth_minutes('2024-09-28', 4)
    with use_store(FakeStore(m1=M)):
        r = lib.frame28('1h', TS('2024-09-29', unit), TS('2024-10-01 09:00', unit, 'Asia/Tokyo'), log=None)   # Tokyo 09:00 = 00:00 UTC: day 2024-10-01 excluded
        w = lib.frame28('4h', TS('2024-09-29 03:00', unit, None), TS('2024-09-30', unit), log=None)          # tz-naive = UTC; a time of day floors to its day
    assert len(r['cid']) == 48 and int(r['t0'][0]) == emin(2024, 9, 29) and np.all(np.diff(r['t0']) == 60) and np.all(r['t1'] - r['t0'] == 60) and np.all(r['done'] == 1)
    assert len(w['cid']) == 6 and int(w['t0'][0]) == emin(2024, 9, 29)
    return [r, w]

@four_units('lib.phase_grid')
def fu_phase_grid(unit):
    M = l2t.synth_minutes('2024-09-28', 4)
    with use_store(FakeStore(m1=M)):
        g = lib.phase_grid('4h', 60, TS('2024-09-29', unit), TS('2024-10-01', unit))
        z = lib.phase_grid('1d', 0, TS('2024-09-29 05:00', unit, 'Europe/London'), TS('2024-10-01', unit))
    assert len(g['cid']) == 11 and int(g['t0'][0]) == emin(2024, 9, 29, 1) and np.all((g['t0'] - 60) % 240 == 0) and np.all(g['t1'] - g['t0'] == 240)
    assert len(z['cid']) == 2 and int(z['t0'][0]) == emin(2024, 9, 29)
    return [g, z]

@four_units('lib.frame28_windows', 'lib._window_days')
def fu_windows(unit):
    M = l2t.synth_minutes('2021-12-30', 4)
    with use_store(FakeStore(m1=M)):
        a = lib._window_days(TS('2021-12-31', unit), TS('2022-01-02 23:00', unit, 'America/New_York'), lib.store())
        rows = lib.frame28('1d', TS('2021-12-30', unit), TS('2022-01-03', unit), log=None)
        w = lib.frame28_windows('1d', rows, TS('2021-12-30', unit), TS('2022-01-03', unit))
    assert a[:2] == (lib._day('2021-12-31'), lib._day('2022-01-03')) and [x['window'] for x in w] == ['S1', 'S1i', 'S2'] and [x['candles'] for x in w] == [2, 2, 2]
    return [list(a), w]


@four_units('lib.s3_days', 'lib.s3_end', 'lib.s3_cut')
def fu_s3(unit):
    a = lib.s3_days('x', TS('2025-12-01 10:00', unit), TS('2025-12-09 09:00', unit, 'Asia/Tokyo'))        # Tokyo 09:00 = 2025-12-09 00:00 UTC: the exclusive end day
    assert a == (l2t.S3_DAY - 8, l2t.S3_DAY), a
    bad = refusals([('no end', lambda: lib.s3_days('x', TS('2025-12-01', unit))), ('into S3', lambda: lib.s3_days('x', None, TS('2025-12-10', unit, None))),
                    ('end in S3', lambda: lib.s3_end(TS('2025-12-09', unit))), ('end in S3, Tokyo', lambda: lib.s3_end(TS('2025-12-09 09:00', unit, 'Asia/Tokyo'))),
                    ('exclusive end in S3', lambda: lib.s3_end(TS('2025-12-09 00:00:01', unit), exclusive=True))])
    assert all(v == 'S3Refused' for v in bad.values()), bad
    e = [lib.s3_end(TS('2025-12-08 23:00', unit)), lib.s3_end(TS('2025-12-09 08:59', unit, 'Asia/Tokyo')), lib.s3_end(TS('2025-12-09', unit, None), exclusive=True), lib.s3_end(), lib.s3_end(exclusive=True)]
    assert [lib.epoch_s(x) for x in e] == [epoch(2025, 12, 8, 23), epoch(2025, 12, 8, 23, 59), epoch(2025, 12, 9), epoch(2025, 12, 8), epoch(2025, 12, 9)]
    idx = pd.date_range('2025-12-08 23:58', periods=5, freq='min', tz='UTC').as_unit(unit); s_ = pd.Series(np.arange(5.), index=idx); df = pd.DataFrame(dict(v=np.arange(5.)), index=idx.tz_localize(None))
    c1 = lib.s3_cut(s_); c2 = lib.s3_cut(s_, engine_bars=True); c3 = lib.s3_cut(df); c4 = lib.s3_cut(s_.tz_convert('Asia/Tokyo'))
    assert len(c1) == 2 and len(c2) == 3 and len(c3) == 2 and len(c4) == 2 and lib.epoch_s(c2.index)[-1] == epoch(2025, 12, 9) and lib.epoch_s(c3.index)[-1] == epoch(2025, 12, 8, 23, 59)
    with l2t.temp_vault('four-unit test (synthetic)'):
        o = [len(lib.s3_cut(s_)), lib.s3_days('x'), lib.epoch_s(lib.s3_end()), lib.epoch_s(lib.s3_end(TS('2026-03-01', unit)))]
    assert o == [5, (None, None), epoch(2026, 12, 8), epoch(2026, 3, 1)] and lib.s3_batch() is None
    return [list(a), [lib.epoch_s(x) for x in e], c1, c2, c3, o]

@four_units('lib_engine.cut_inputs', 'lib_engine._cut_bench', 'lib_engine._bench_file')
def fu_cut_inputs(unit):
    import lib_engine as LE
    I, F, trips, n, nd = synth_inputs(unit); out = []
    for end in (TS('2025-12-08', unit), TS('2025-12-08 20:00', unit), TS('2025-12-09 08:00', unit, 'Asia/Tokyo'), TS('2025-12-08', unit, None), '2025-12-08'):
        Ic, Fc, Tc = LE.cut_inputs(I, F, trips, end)
        assert len(Ic['idx']) == 4 and len(Ic['b5']) == 4 * 288 and lib.epoch_s(Ic['b5'].index)[-1] == epoch(2025, 12, 9) and lib.epoch_s(Ic['idx'])[-1] == epoch(2025, 12, 8)
        assert len(Fc) == 4 and int(Fc.t1.iloc[-1]) == 4 * 288 - 1 and len(Tc['cex0'][(20, 1, 1.2)]) == 2 and int(Ic['day'][-1]) == 3
        out.append([lib.epoch_s(Ic['idx']), lib.epoch_s(Ic['b5'].index)[[0, -1]], Fc.t0.values, lib.epoch_s(pd.DatetimeIndex(Tc['cex0'][(20, 1, 1.2)].t))])
    assert all(canon(x) == canon(out[0]) for x in out)
    d = dict(days=pd.DataFrame(dict(value=np.arange(6.)), index=I['idx']), name='x',
             L=pd.DataFrame(dict(time=pd.DatetimeIndex([I['b5'].index[0], I['b5'].index[4 * 288 - 1], I['b5'].index[4 * 288]]), usd=[1., 2., 3.])))
    cb = LE._cut_bench(d); assert len(cb['days']) == 4 and len(cb['L']) == 2 and len(d['days']) == 6 and len(d['L']) == 3
    names = [os.path.basename(LE._bench_file('V7', 85., 'cex0', s0)) for s0 in (TS('2014-01-01', unit), TS('2014-01-01 09:00', unit, 'Asia/Tokyo'), '2014-01-01')]
    assert names == ['bench_V7_85_cex0_2014-01-01_s2.pkl'] * 3, names
    return [out[0], cb['days'], list(lib.epoch_s(pd.DatetimeIndex(cb['L'].time))), names]


GROUPS = (('L2-16', 't_l2_16'), ('L2-18', 't_l2_18'), ('L2-17', 't_l2_17'), ('L2-20', 't_l2_20'), ('L2-7', 't_l2_7'), ('S3', 't_s3'))

def main(argv=()):
    """every group, or the groups named on the command line (L2-16 L2-18 L2-17 L2-20 L2-7 S3); a partial run is a development run and
    is saved under another name"""
    want = [a for a in argv if not a.startswith('-')]
    only = [x for a in argv if a.startswith('-k=') for x in a[3:].split(',') if x]; skip = [x for a in argv if a.startswith('-x=') for x in a[3:].split(',') if x]
    R = Results('R3', only=only, skip=skip)
    for name, fn in GROUPS:
        if not want or name in want: globals()[fn](R)
    R.save('test_r3' if not (want or only or skip) else 'test_r3_partial')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
