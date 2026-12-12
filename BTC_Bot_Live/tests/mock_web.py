"""Mock of the public web sources for tests (BOT_TEST_BASE): the collector's sources under /<source key>/..., and the verification's
URLs under /<host>/<path>. Formats follow each source's documentation (alternative.me, mempool.space, blockchain.info, Coin Metrics v4,
fedratecalc open data)."""
import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
ST = dict(calls=[], cm_refuse={'FeeTotNtv'}, down=set())
FOMC = 'meeting_id,year,meeting_start_date,meeting_end_date,statement_time_et,statement_time_zone,statement_utc_offset,statement_datetime_utc,sep,status,source_url\n2026-12-09,2026,2026-12-08,2026-12-09,14:00,America/New_York,-05:00,2026-12-09T19:00:00Z,yes,scheduled,x\n2027-01-27,2027,2027-01-26,2027-01-27,14:00,America/New_York,-05:00,2027-01-27T19:00:00Z,no,tentative,x\n'
REL = 'release_id,release_name,release_type,release_date,time_et,time_et_24h,datetime_utc,reference_period,agency,source_url\ncpi-2026-12-10-november-2026,Consumer Price Index (CPI),cpi,2026-12-10,8:30 AM,08:30,2026-12-10T13:30:00Z,November 2026,BLS,x\n'
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, body, ct='application/json'):
        b = body if isinstance(body, bytes) else (body.encode() if isinstance(body, str) else json.dumps(body).encode())
        self.send_response(code); self.send_header('Content-Type', ct); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); p = u.path; ST['calls'].append(p); now = int(time.time())
        top = p.strip('/').split('/')[0]
        if top in ST['down']: return self.out(503, {'error': 'down'})
        if p.startswith('/fng/fng'): return self.out(200, {'name': 'Fear and Greed Index', 'data': [{'value': str(20 + i), 'value_classification': 'Fear', 'timestamp': str(now - now % 86400 - i * 86400), 'time_until_update': '100'} for i in range(10)]})
        if p == '/mempool/api/v1/fees/recommended': return self.out(200, {'fastestFee': 12, 'halfHourFee': 10, 'hourFee': 8, 'economyFee': 4, 'minimumFee': 2})
        if p == '/mempool/api/mempool': return self.out(200, {'count': 12345, 'vsize': 5200000, 'total_fee': 1e7, 'fee_histogram': []})
        if p == '/mempool/api/v1/difficulty-adjustment': return self.out(200, {'progressPercent': 45.21, 'difficultyChange': 1.234, 'remainingBlocks': 1100, 'estimatedRetargetDate': now * 1000 + 8e8})
        if p == '/mempool/api/v1/mining/hashrate/1w': return self.out(200, {'hashrates': [], 'difficulty': [], 'currentHashrate': 9.5e20, 'currentDifficulty': 1.4e14})
        if p == '/bcinfo/stats': return self.out(200, {'hash_rate': 9.4e11, 'minutes_between_blocks': 9.8, 'n_tx': 400000})
        if p == '/cm/v4/timeseries/asset-metrics':
            ms = q.get('metrics', [''])[0].split(',')
            if set(ms) & ST['cm_refuse']: return self.out(403, {'error': {'type': 'forbidden', 'message': 'Requested metric(s) are not available with supplied credentials: FeeTotNtv.'}})
            days = [time.strftime('%Y-%m-%d', time.gmtime(now - i * 86400)) for i in range(6, 0, -1)]; page = int(q.get('page', ['1'])[0])
            sel = days[:3] if page == 1 else days[3:]
            rows = [dict(asset='btc', time=d + 'T00:00:00.000000000Z', **{m: (str(1.5 + i / 10) if m == 'CapMVRVCur' else str(1000 + i)) for m in ms}) for i, d in enumerate(sel)]
            o = {'data': rows}
            if page == 1 and 'end_time' not in q: o['next_page_url'] = f'https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?{u.query}&page=2'
            return self.out(200, o)
        if p.startswith('/frc/data/files/fomc-meetings-2026-2027'): return self.out(200, FOMC, 'text/csv')
        if p.startswith('/frc/data/files/us-economic-release-calendar-2026'): return self.out(200, REL, 'text/csv')
        if p.startswith('/frc/'): return self.out(404, 'not found', 'text/plain')
        # verification: /<host>/<path>
        if p.startswith('/api.binance.com/api/v3/time'): return self.out(200, {'serverTime': int(time.time() * 1000)})
        if p.startswith('/api.telegram.org'): return self.out(404, {'ok': False})
        return self.out(200, {'ok': True})
def serve(port):
    s = ThreadingHTTPServer(('127.0.0.1', port), H); threading.Thread(target=s.serve_forever, daemon=True).start(); return s
