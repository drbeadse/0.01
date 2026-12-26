"""research_V0.12 batch L2, item L2-7 (PREREG-2 2.1, section 3, O16): the venues' public API terms recorded, then the smoke page: at most
one logged request per host to trade.cex.io and www.okx.com with lib.dl's research-client identity (it names a research client, imitates
no browser, carries no personal or account detail and no key). One backoff on 403/429, then "refused"; a refused smoke page ends the
attempt for that host ("not run"), and nothing else is tried or substituted.

The terms were read from the venues' own pages on 2026-12-22 by the L2 session, before any request of the research client (TERMS below:
the pages read, what they state, what could not be read, and the decision per host; written to out/venue_api_terms.json first).
The two pages repeat requests V0.11 made (so their content can be compared with V0.11's cached copies as booleans): CEX.IO's public trade
history from 2024-10-01 (V0.11 batch L's smoke page; the CEX fit window, before S3) and one OKX lending-history page of 2024-12 (B6's
history, before S3). Only HTTP status, attempts, bytes, SHA-256, record counts and booleans are recorded; no price, rate or trade is
printed or written; the pages stay in the gitignored cache.

Run:  python3 -I l2_smoke.py --dev   (dry run: both requests go to a local fixture server, one accepted and one refused, every output path
      exercised; outputs in cache/dev/r3/smoke_dev; no registration)
      python3 -I l2_smoke.py         (the single final run: registered in out/trials.jsonl first; writes out/venue_api_terms.json,
      out/smoke_pages.json and their .sha256; lib.dl logs each request in out/downloads.jsonl; refuses to run twice). No git."""
import sys; sys.dont_write_bytecode = True
import hashlib, http.server, json, os, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

READ_DATE = '2026-12-22'
TERMS = {
    'trade.cex.io': dict(
        venue='CEX.IO (Spot Trading API)', terms_read=True, decision='send',
        pages_read=[
            dict(url='https://trade.cex.io/docs/', what='the venue\'s API documentation, read in full (412,215 characters)', read=True),
            dict(url='https://cex.io/terms', what='the general Terms of Use (CEX.IO Corp, US); sections 1 to 8.2 readable, the text served ended inside 8.2', read='partly'),
            dict(url='https://cex.io/legal/terms', what='the same Terms of Use text, ending at the same place', read='partly'),
            dict(url='https://cex.io/terms-of-use', what='HTTP 404', read=False)],
        public_api=['"For Public API connection no API keys are required." (API section)'],
        rate_limits=['"CEX.IO Spot Trading limits Public API calls to maximum of 100 points per minute" (REST > Public API Calls > API Rate Limit)',
                     '"Public requests are limited by the IP address from which public API requests are made."',
                     'a public request costs 1 point by default; over the limit the API answers HTTP 429',
                     'get_trade_history: public REST endpoint https://trade.cex.io/api/spot/rest-public, POST /get_trade_history, rate-limit cost 1; pair required, fromDateISO optional (ISO), pageSize default 1000, at most 10000'],
        client_identity='no rule on User-Agent or client identification, automated access, bots or scraping in the API documentation',
        terms_of_use=('no clause on the API, automated access, scraping, data mining or the use of public market data in the readable sections 1 to 8.2 '
                      '(1.1 defines the Site to include "application program interfaces"); sections after 8.2 were not served to the reader and are not read'),
        reason=('the venue\'s API documentation states that public calls need no API key and allows 100 points per minute per IP; the smoke page is one '
                'public call of cost 1 (two at most, with the one backoff on 403/429); the readable Terms of Use contain no restriction on it; the unread '
                'remainder of the general Terms of Use is recorded here for the owner')),
    'www.okx.com': dict(
        venue='OKX (API v5)', terms_read=True, decision='send',
        pages_read=[
            dict(url='https://www.okx.com/docs-v5/en/', what='the venue\'s API documentation (404,860 characters served; the Simple Earn section with the lending-rate-history endpoint was not in the served text)', read='partly'),
            dict(url='https://www.okx.com/help/okx-api-agreement', what='the OKX API Agreement (Last Updated 28 July 2026), linked from the documentation\'s notice', read=True)],
        public_api=['documentation, Rate Limits: "Public unauthenticated REST rate limits are based on IP address." (rejections return error code 50011)',
                    'API Agreement 3.2(a): "Public Market Data endpoints are accessible without an API Key but remain subject to this Agreement."',
                    'API Agreement 9.4, Non-OKX Users: "OKX acknowledges that certain Market Data endpoints are accessible without an OKX account or API Key"; such users are bound by 9.4',
                    'API Agreement 2.1: "Access to the API Services is available to all Users who hold a valid, verified OKX account." (9.4 above acknowledges public endpoints without an account)'],
        market_data_restrictions=['9.4 Market Data, Non-Commercial Use and Redistribution Restrictions: "You may access and use Market Data solely for your own personal, non-commercial trading and account management purposes."',
                                  '9.4 (a)-(d): no resale, redistribution, publication, display or making available to any third party without prior written consent; no competing data product; no training or evaluating of machine-learning or AI systems commercialized or offered to third parties; no use that competes with OKX\'s data licensing',
                                  '9.4: the same restrictions apply to data from unauthenticated public endpoints; no automated extraction beyond personal trading needs, to avoid licensing or burdening the infrastructure; no circumvention of rate limits or technical measures'],
        client_identity='no clause on client identification or User-Agent (the Agreement asks not to misrepresent an authorized AI agent, 8.2(c))',
        reason=('one unauthenticated request to a public endpoint (no key, no account), for the owner\'s own non-commercial research; only HTTP status, bytes, '
                'SHA-256 and booleans are recorded and published; the page stays in the gitignored cache and no OKX data is published or redistributed'),
        restriction_for_later_batches=('OKX market data may not be published, displayed or redistributed (9.4 (a)); the repository is public, so any later batch that would '
                                       'publish a number computed from OKX data needs the owner\'s review against 9.4 first')),
}
SMOKE = {
    'trade.cex.io': dict(url='https://trade.cex.io/api/spot/rest-public/get_trade_history', post={'pair': 'BTC-USD', 'fromDateISO': '2024-10-01T00:00:00Z', 'pageSize': 1000},
                         page='public trade history from 2024-10-01 (the CEX fit window, before S3): the page V0.11 batch L fetched on 2026-12-16 (B5 was refused the same day, D-B5-1)'),
    'www.okx.com': dict(url='https://www.okx.com/api/v5/finance/savings/lending-rate-history?ccy=USDT&limit=100&after=1735520400000', post=None,
                        page='public USDT lending-rate history, the 100 hours before 2024-12-30 01:00 UTC (S2, before S3): a page of B6\'s history (refused to urllib\'s identity on another page, D-B6-10)'),
}


def v011_logged(url, post):
    """V0.11's log line and cached file for the same request (read-only; for booleans only)"""
    rows = [json.loads(x) for x in open(os.path.join(lib.ROOT, 'research_V0.11', 'out', 'downloads.jsonl'), encoding='utf-8')]
    r = next((r for r in rows if r.get('url') == url and (r.get('post') or None) == post), None)
    if r is None: return None, None
    p = os.path.join(lib.V011_DLCACHE, r['file'])
    return r, (p if os.path.isfile(p) else None)


def describe(host, path, url, post):
    """booleans and counts of an accepted page (never its prices, rates or trades)"""
    b = open(path, 'rb').read(); out = dict(bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
    try: d = json.loads(b); out['parses_json'] = True
    except Exception: d = None; out['parses_json'] = False
    if isinstance(d, dict):
        out['top_level_keys'] = sorted(d)
        if host == 'trade.cex.io':
            tr = (d.get('data') or {}).get('trades') if isinstance(d.get('data'), dict) else None
            out['records'] = len(tr) if isinstance(tr, list) else None; out['ok_field'] = d.get('ok') if isinstance(d.get('ok'), str) else None
        else:
            dd = d.get('data'); out['records'] = len(dd) if isinstance(dd, list) else None; out['code_field'] = d.get('code') if isinstance(d.get('code'), str) else None
    r, p11 = v011_logged(url, post)
    out['v011_logged_sha256_equal'] = None if r is None else (r.get('sha256') == out['sha256'])
    out['v011_cached_bytes_equal'] = None if p11 is None else (open(p11, 'rb').read() == b)
    if host == 'www.okx.com' and isinstance(d, dict) and isinstance(d.get('data'), list):
        import pandas as pd
        ref = pd.read_csv(os.path.join(lib.ROOT, 'research_V0.11', 'cache', 'b6_okx_lending.csv')).set_index('ts')
        rows = [(int(x['ts']), float(x['rate']), float(x['lendingRate'])) for x in d['data'] if 'ts' in x]
        inref = [t for t, _, _ in rows if t in ref.index]
        same = all(ref.loc[t, 'rate'] == r_ and ref.loc[t, 'lendingRate'] == l_ for t, r_, l_ in rows if t in ref.index)
        out['b6_rows_in_page'] = len(rows); out['b6_rows_found_in_v011_csv'] = len(inref); out['b6_values_equal'] = bool(same) and len(inref) == len(rows)
        out['all_before_S3'] = all(t < lib.epoch_ms(lib.S3[0]) for t, _, _ in rows)
    return out


class _Fixture:
    """dev only: a local server on 127.0.0.1 that accepts one path and refuses another (every output path of the script runs)"""
    def __init__(self):
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def _go(self):
                n = int(self.headers.get('Content-Length') or 0); self.rfile.read(n) if n else None
                code = 403 if self.path.startswith('/refuse') else 200
                body = json.dumps({'ok': 'ok', 'data': {'trades': [{'id': 1}, {'id': 2}]}} if code == 200 else {'error': 'forbidden'}).encode()
                self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            do_GET = _go; do_POST = _go
        self.srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()


def write_json(path, obj, sha_path=None, rel=None):
    data = (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False, default=str) + '\n').encode('utf-8')
    with open(path + '.tmp', 'wb') as f: f.write(data)
    os.replace(path + '.tmp', path)
    if sha_path:
        with open(sha_path, 'w', encoding='utf-8') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  {rel}\n')


def main():
    dev = '--dev' in sys.argv[1:]
    lib.check_prereg(); lib.check_env(); lib.check_snapshot(); lib.check_register()
    utc = lambda: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    if dev:
        d = os.path.join(lib.CACHE, 'dev', 'r3', 'smoke_dev')
        import shutil; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        fx = _Fixture(); ctx = lib.dl_fixture(d); ctx.__enter__()
        smoke = {'trade.cex.io': dict(SMOKE['trade.cex.io'], url=f'http://127.0.0.1:{fx.port}/accept'), 'www.okx.com': dict(SMOKE['www.okx.com'], url=f'http://127.0.0.1:{fx.port}/refuse')}
        lib.DL_BACKOFF_S = 0.5
        terms_p, smoke_p = os.path.join(d, 'venue_api_terms.json'), os.path.join(d, 'smoke_pages.json'); sha_dir = None; run = None
    else:
        terms_p, smoke_p = os.path.join(lib.OUT, 'venue_api_terms.json'), os.path.join(lib.OUT, 'smoke_pages.json')
        if os.path.exists(terms_p) or os.path.exists(smoke_p): raise SystemExit('out/venue_api_terms.json or out/smoke_pages.json exists: the smoke page already ran (it runs once)')
        smoke = SMOKE; sha_dir = lib.OUT
    # (1) the terms, recorded before any request
    terms = dict(read_date=READ_DATE, read_by='the L2 session of research_V0.12, from the venues\' own pages, before any request of the research client',
                 recorded_utc=utc(), owner_permission='O16 (2026-12-22): the honest research-client identity; one logged smoke page per host after the API terms are checked',
                 identity=dict(profile=lib.DL_PROFILE, user_agent=lib.DL_USER_AGENT, headers_get=lib.dl_headers('www.okx.com'), headers_post=lib.dl_headers('trade.cex.io', True)),
                 hosts=TERMS)
    write_json(terms_p, terms, os.path.join(sha_dir, 'venue_api_terms.sha256') if sha_dir else None, 'out/venue_api_terms.json')
    for h, t in TERMS.items(): print(f"[L2-7] {h}: API terms read {t['terms_read']}; decision: {t['decision']} ({t['reason'][:150]}...)", flush=True)
    # (2) registration before the requests (final run only)
    if not dev:
        cfg = dict(item='L2-7', hosts=list(SMOKE), requests={h: dict(url=v['url'], post=v['post']) for h, v in SMOKE.items()}, profile=lib.DL_PROFILE,
                   user_agent=lib.DL_USER_AGENT, terms_sha256=lib.sha256_file(terms_p))
        run = lib.begin_run('infrastructure', 'L2-7: one logged smoke page per host (trade.cex.io, www.okx.com) with the research-client identity (O16; not a hypothesis test)',
                            cfg, None, [os.path.join(HERE, 'l2_smoke.py'), os.path.join(HERE, 'lib.py')], prereg=lib.prereg_id('L2.1'))
    # (3) one request per host
    res = {}
    for h in ('trade.cex.io', 'www.okx.com'):
        s = smoke[h]; t = TERMS[h]
        if t['decision'] != 'send' or not t['terms_read']:
            res[h] = dict(status='not sent', data='not run', why='the API terms could not be read or do not allow it'); print(f'[L2-7] {h}: not sent', flush=True); continue
        r = dict(page=s['page'], url=SMOKE[h]['url'], post=SMOKE[h]['post'], sent_utc=utc())
        try:
            p = lib.dl(s['url'], post=s['post'], retries=0, timeout=60)
            r.update(status='accepted', data='available (cache/dl, gitignored)', **describe(h, p, SMOKE[h]['url'], SMOKE[h]['post']))
        except lib.DownloadRefused as e: r.update(status='refused', data='not run', http=e.code, attempts=e.attempts)
        except FileNotFoundError: r.update(status='not found', data='not run', http=404)
        except Exception as e: r.update(status='error', data='not run', error=f'{type(e).__name__}: {e}'[:300])
        log = [json.loads(x) for x in open(lib.DL_LOG, encoding='utf-8')] if os.path.exists(lib.DL_LOG) else []
        mine = [x for x in log if x.get('url') == s['url']]
        r['logged_lines'] = len(mine); r['attempts'] = mine[-1].get('attempts') if mine else r.get('attempts')
        res[h] = r
        print(f"[L2-7] {h}: {r['status']} (HTTP attempts {r.get('attempts')}; bytes {r.get('bytes')}; records {r.get('records')}; JSON {r.get('parses_json')}; "
              f"same SHA-256 as V0.11's logged page {r.get('v011_logged_sha256_equal')}; same bytes as V0.11's cached page {r.get('v011_cached_bytes_equal')}"
              + (f"; B6 rows equal {r.get('b6_values_equal')} ({r.get('b6_rows_found_in_v011_csv')} of {r.get('b6_rows_in_page')}), all before S3 {r.get('all_before_S3')}" if h == 'www.okx.com' and r['status'] == 'accepted' else '')
              + f"); data: {r['data']}", flush=True)
    out = dict(item='L2-7 smoke page (O16)', identity=dict(profile=lib.DL_PROFILE, user_agent=lib.DL_USER_AGENT), terms_file='out/venue_api_terms.json',
               terms_sha256=lib.sha256_file(terms_p), hosts=res, utc=utc(), dev=dev,
               note='at most one logged request per host (one backoff on 403/429 inside it, then refused); a refused page ends the attempt: data not run, nothing substituted')
    write_json(smoke_p, out, os.path.join(sha_dir, 'smoke_pages.sha256') if sha_dir else None, 'out/smoke_pages.json')
    if run is not None:
        run.done('ran', n=sum(v['status'] == 'accepted' for v in res.values()), note='; '.join(f"{h} {v['status']}" for h, v in res.items()))
    if dev: ctx.__exit__(None, None, None); fx.srv.shutdown()
    print(f"[L2-7] wrote {os.path.relpath(terms_p, HERE)} and {os.path.relpath(smoke_p, HERE)}" + ('' if dev else ' with their .sha256; requests logged in out/downloads.jsonl'), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
