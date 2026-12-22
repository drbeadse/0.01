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
                payload = json.dumps(dict(path=k, n=c)).encode()
                self.send_response(code)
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
            same_ts = len(ts) == len(ref) and np.array_equal(ts, ref.ts.values.astype(np.int64))
            same_v = same_ts and np.array_equal(x.rate.values, ref.rate.values) and np.array_equal(x.lendingRate.values, ref.lendingRate.values)
            mx = float(max(np.abs(x.rate.values - ref.rate.values).max(), np.abs(x.lendingRate.values - ref.lendingRate.values).max())) if same_ts else None
            ok = hash_ok and same_ts and same_v and not hits
            return ok, (f"B6's {len(pages)} cached OKX lending pages (V0.11's download cache, hashes as logged {hash_ok}) parsed by V0.12's lib.okx_lending through lib.dl "
                        f"with no socket ({len(hits)} opened): {len(ts):,} hourly rows, time stamps equal to cache/b6_okx_lending.csv {same_ts}, both rate columns equal {same_v} (max |difference| {mx})")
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
    finally:
        fx.close()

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
            ok = ok1 and hosts_ok and before and consistent
            return ok, (f"out/venue_api_terms.json hashed {ok1}; for {sorted(terms['hosts'])}: terms read {read}, decision {dec} (send only where read: {consistent}); "
                        f"recorded at {terms['recorded_utc']}, before every smoke request {before}")
        R.run('L2-7-terms', "the venues' API terms checked and recorded before any request", g)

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
        good = ok and k5['ok'] and st == ['registered', 'passed'] and all(r.get('prereg', '').startswith('research_V0.12/PREREG.md#L2.1@') for r in reg)
        return good, f"the registered K5 run (l2_register.py): out/app_snapshot_k5.json hashed {ok}, ok {k5['ok']}; register lines {st} under {reg[0].get('prereg') if reg else None}"
    R.run('L2-16f', 'K5: the snapshot check registered and passed in its single final run (out/app_snapshot_k5.json)', f)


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
        ours = all(r.get('prereg', '').startswith('research_V0.12/PREREG.md#') or r.get('label') == 'exploratory' for r in rows)
        good = ok and k3['ok'] and ours
        T = TR.Trials(lib.OUT); T.path = lib.REGISTER; T._rows = None
        return good, (f"out/register_k3.json hashed {ok}, ok {k3['ok']} (keys {k3['keys']} on {k3['lines']:,} lines); {len(rows)} lines appended after the copy, every one a V0.12 "
                      f"registration under research_V0.12/PREREG.md {ours}; the register now holds {T.count()} distinct keys")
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
        st = lib.store(); d0, d1 = lib._day('2019-01-17'), lib._day('2019-03-18'); out = {}
        for nm in ('1m', '5m', '1h', '10h', '1d', '3d', '1w'):
            f = lib.frame28(nm, d0, d1, log=None)
            k_ = int(TF.cid(np.array([d1 * 1440 - 1]), nm)[0]); b0, b1 = TF.bounds(nm, np.array([k_])); e = int(b1[0]) if int(b1[0]) <= d1 * 1440 else int(b0[0])
            s = st.frame(nm, d0, e // 1440) if nm in ('1d', '1w') else st.frame(nm, d0, d1)       # the bar-table frames end at their last whole candle
            ks = (np.asarray(s['t0']) >= d0 * 1440) & (np.asarray(s['t1']) <= e); kf = (f['t1'] <= e)
            out[nm] = (int(kf.sum()), not rows_equal({x: f[x][kf] for x in f}, {x: np.asarray(s[x])[ks] for x in s}, lib.FRAME_COLS))
        ex, ok, k8 = out_file_ok('frame28_k8.json')
        full = ex and ok and k8['frame28_equals_Store_frame'] and len(k8['frames']) == 28 and k8['window'] == ['2011-08-18', '2025-12-08']
        good = all(v[1] for v in out.values()) and full
        return good, (f"a 60-day window of the real store (2019-01-17 .. 2019-03-17, unaligned; booleans only): bit-equal to Store.frame {{{', '.join(f'{k}: {v[1]} ({v[0]})' for k, v in out.items())}}}; "
                      f"the single final run over all 28 frames, 2011-08-18 .. 2025-12-08 (out/frame28_k8.json, hashed {ok}): equal {k8['frame28_equals_Store_frame'] if k8 else None} "
                      f"on {k8['candles_compared_frame28'] if k8 else 0:,} candles")
    R.run('L2-20c', 'bit equality with Store.frame on stored frames', c)

    def d():
        ex, ok, k8 = out_file_ok('frame28_k8.json')
        if not ex: return False, 'out/frame28_k8.json missing'
        reg = [json.loads(x) for x in open(lib.REGISTER) if 'L2-20 K8' in x]
        per = {nm: (r['phase0_vs_stored']['equal'], r['phase0_vs_stored']['candles']) for nm, r in k8['frames'].items()}
        good = ok and k8['phase0_equals_stored'] and all(v[0] for v in per.values()) and [r['status'] for r in reg] == ['registered', 'passed']
        return good, (f"out/frame28_k8.json hashed {ok}: the phase grids at offset 0 (tf28.group under lib.phase_key) equal the stored candles field by field on all 28 frames "
                      f"{k8['phase0_equals_stored']} ({k8['candles_compared_phase0']:,} candles; per frame {per}); registered {[r['status'] for r in reg]}")
    R.run('L2-20-K8', 'K8: the phase grids at offset 0 equal the stored candles field by field', d)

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

    res = l2t.run_four(['lib.frame28', 'lib.phase_grid', 'lib.frame28_windows', 'lib._window_days'])
    for fn, tests in res.items():
        for tname, per, eq in tests:
            R.check(f'L2-19:{fn}', eq, f'{fn}: equal outputs and checked stamps at s, ms, us, ns ({tname})', str(per))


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


def main():
    R = Results('R3')
    t_l2_16(R)
    t_l2_18(R)
    t_l2_17(R)
    t_l2_20(R)
    t_l2_7(R)
    R.save('test_r3')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main())
