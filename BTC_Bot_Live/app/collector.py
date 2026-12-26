#!/usr/bin/env python3
"""Collects public market data that only exists going forward or is not in the price history: funding, open interest, ETF flows, macro.
Each source fails on its own; its status and age are reported. No keys are used and no orders can be sent from here."""
import numpy as np
import gzip, io, json, os, threading, time, urllib.error, urllib.request, zipfile
import pandas as pd
from carry import carry_backtest, summary
import forward as FWD

TB = os.environ.get('BOT_TEST_BASE')
U = {'binance': 'https://fapi.binance.com', 'bybit': 'https://api.bybit.com', 'okx': 'https://www.okx.com', 'deribit': 'https://www.deribit.com', 'tftc': 'https://www.tftc.io', 'fred': 'https://fred.stlouisfed.org', 'vision': 'https://data.binance.vision',
     'kraken': 'https://futures.kraken.com', 'hl': 'https://api.hyperliquid.xyz', 'bstamp': 'https://www.bitstamp.net', 'bapi': 'https://data-api.binance.vision',      # V0.11 S2D (X5, X1)
     'fng': 'https://api.alternative.me', 'mempool': 'https://mempool.space', 'bcinfo': 'https://api.blockchain.info', 'cm': 'https://community-api.coinmetrics.io', 'frc': 'https://fedratecalc.com'}
if TB: U = {k: f'{TB}/{k}' for k in U}
FRED = {'DTWEXBGS': 'דולר רחב', 'VIXCLS': 'VIX', 'DGS10': 'תשואה 10 שנים', 'SP500': 'S&P 500', 'DTB3': 'ריבית 3 חודשים'}
HIST_START = {'binance': 1567296000000, 'bybit': 1585699200000}  # 2019-09-01, 2020-04-01


def get_bytes(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'btc-paper-bot'}), timeout=40).read()


LAST = threading.local()


def post(u, o):
    """V0.11 S2D (X5): a public question that is asked by POST (Hyperliquid's info address); no key, no account"""
    r = urllib.request.Request(u, data=json.dumps(o).encode(), headers={'User-Agent': 'btc-paper-bot', 'Content-Type': 'application/json'})
    with urllib.request.urlopen(r, timeout=20) as f: b = f.read(); LAST.raw = b; LAST.url = u; LAST.srv = FWD.server_time(f.headers)
    return json.loads(b)


def get(u, as_text=False):
    r = urllib.request.Request(u, headers={'User-Agent': 'btc-paper-bot', 'Accept': 'application/json, text/csv, */*'})
    with urllib.request.urlopen(r, timeout=20) as f: b = f.read(); LAST.raw = b; LAST.url = u; LAST.srv = FWD.server_time(f.headers)      # V0.11 S2D (X5): the answer as it came, for the point-in-time store
    return b.decode('utf-8', 'replace') if as_text else json.loads(b)


SEEN_MAX_BYTES = 8 * 1024 * 1024
# V0.11 stage 1 (FB-10; config data.collect_lanes, data.collect_seen_s; the engine sets them). lanes: the minute sources (FAST) run in their own
# thread, the long ones (history downloads, daily files) in another, so a download of many files no longer holds the minute sources behind it
# (the owner's /ready: binance_now, okx, bybit_oi, carry and onchain_now stale), and the point-in-time scan (seen_scan) runs every seen_s in the
# slow lane instead of after every job that succeeded (it re-hashed the minute-appended oi_1min.csv each time). A late row says why. Off = stage 0.
# V0.11 S2D (X5, enforce.collect): forward = the point-in-time store and its new streams; alt1m = Binance's last minutes in memory (X1's reference)
SAFE = dict(lanes=True, seen_s=600, forward=False, alt1m=False)
FAST = ('binance_now', 'okx', 'bybit_oi', 'carry', 'onchain_now', 'deribit', 'binance_1m')
NON_PIT = ('metrics_daily.csv',)          # V0.06: series re-fetched for every day each time (Binance's daily metrics): their past rows may change


def seen_scan(d, now=None):
    """V0.06 (point in time, the research): for every series file in data/collect, the first time each row's key was seen and a hash of the
    row as it was then (data/collect/_seen/<file>.jsonl: t_seen, key, sha). A row whose content changes later is written again with
    revised=True, so a study can use only what was known on its date and can count the revisions. Small files only; never raises."""
    import hashlib
    now = time.time() if now is None else now; sd = os.path.join(d, '_seen'); os.makedirs(sd, exist_ok=True)
    stp = os.path.join(sd, '_state.json')
    try: S = json.load(open(stp, encoding='utf-8'))
    except Exception: S = {}
    changed = False
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.csv'): continue
        p = os.path.join(d, fn)
        try:
            mt = os.path.getmtime(p)
            if os.path.getsize(p) > SEEN_MAX_BYTES or S.get(fn, {}).get('mt') == mt: continue
            known_p = os.path.join(sd, fn + '.keys.json')
            try: K = json.load(open(known_p, encoding='utf-8'))
            except Exception: K = {}
            out = []
            with open(p, encoding='utf-8', errors='replace') as f:
                f.readline()
                for line in f:
                    if SAFE.get('lanes') and not line.endswith('\n'): break       # V0.11 stage 1 (FB-10): a row another lane is still writing: next scan
                    line = line.rstrip('\n')
                    if not line: continue
                    k = line.split(',', 1)[0]; h = hashlib.sha256(line.encode('utf-8')).hexdigest()[:16]
                    if k not in K: K[k] = h; out.append(dict(t_seen=round(now), key=k, sha=h))
                    elif K[k] != h: K[k] = h; out.append(dict(t_seen=round(now), key=k, sha=h, revised=True))
            if out:
                with open(os.path.join(sd, fn + '.jsonl'), 'a', encoding='utf-8') as f_:
                    for r in out: f_.write(json.dumps(r) + '\n')
                json.dump(K, open(known_p + '.tmp', 'w', encoding='utf-8')); os.replace(known_p + '.tmp', known_p)
            S[fn] = dict(mt=mt, rows=len(K), revised=int(S.get(fn, {}).get('revised') or 0) + sum(1 for r in out if r.get('revised')), non_pit=fn in NON_PIT); changed = True
        except Exception: continue
    if changed:
        json.dump(S, open(stp + '.tmp', 'w', encoding='utf-8')); os.replace(stp + '.tmp', stp)
    return S


class Collector(threading.Thread):
    def __init__(self, home, run_cfg=None):
        super().__init__(daemon=True)
        self.dir = f'{home}/data/collect'; os.makedirs(self.dir, exist_ok=True); self.home = home; self.run_cfg = run_cfg or {}
        self.L = threading.Lock(); self.status = {}; self.live = {'funding_now': {}, 'oi': {}, 'macro': {}, 'etf': None, 'carry': None, 'oi_1h_pct': None, 'dvol_now': None}
        self.F = {k: self._load_f(k) for k in ('binance', 'bybit', 'okx', 'deribit')}
        self.oi1 = []; self.vmiss = set()
        self.jobs = [('binance_now', self.j_binance_now, 60), ('binance_funding', lambda: self.j_funding_binance(), 3600), ('bybit_funding', self.j_funding_bybit, 3600),
                     ('okx', self.j_okx, 300), ('deribit', self.j_deribit, 900), ('bybit_oi', self.j_bybit_oi, 300), ('binance_oi_hist', self.j_oi_hist, 3600),
                     ('etf', self.j_etf, 21600), ('fred', self.j_fred, 43200), ('carry', self.j_carry, 600), ('dvol', self.j_dvol, 3600), ('vision_metrics', self.j_vision, 21600), ('options_chain', self.j_chain, 21600), ('vision_klines', self.j_vklines, 43200),
                     # 7.6
                     ('cex_quotes', self.j_cex_quotes, 1800), ('fear_greed', self.j_fng, 21600), ('macro_dates', self.j_macro, 86400), ('onchain_now', self.j_onchain_now, 600), ('coinmetrics', self.j_cm, 43200)]
        self.cex = None; self.cm_ok = None
        # V0.11 S2D: the forward streams (X5) and Binance's minutes (X1); run only while their switch is on (all_jobs)
        self.fwd = FWD.Store(home); self.alt = {}; self.fjobs = [('dvol_1m', self.j_dvol1m, 21600), ('okx_putcall', self.j_putcall, 43200), ('kraken_funding', self.j_kraken, 7 * 86400), ('venue_shadow', self.j_vshadow, 60),
                                                    ('ubtc_peg', self.j_peg, 3600), ('forward_probe', self.j_probe, 86400)]; self.ajobs = [('binance_1m', self.j_alt1m, 240)]
        A_ = self.jobs + self.fjobs + self.ajobs; self.next = {n: 0 for n, _, _ in A_}; self.period = {n: p for n, _, p in A_}

    def all_jobs(self): return self.jobs + (self.fjobs if SAFE.get('forward') else []) + (self.ajobs if SAFE.get('alt1m') else [])

    # ---------- V0.11 S2D (X5): the point-in-time store beside the existing files ----------
    def _pit(self, name, parse, schema=None, bf=None):
        """the answer just read, into the forward store: its values with when they were first seen. Never raises (the job it follows goes on)"""
        if not SAFE.get('forward'): return
        raw = getattr(LAST, 'raw', b'')
        try: rows = parse()
        except Exception as e:
            try: self.fwd.parser_failed(name, raw, f'{type(e).__name__}: {e}')
            except Exception: pass
            return
        try: self.fwd.pit_append(name, rows, getattr(LAST, 'url', ''), raw, getattr(LAST, 'srv', None), None if schema is None else FWD.shape(schema), bf=bf)
        except Exception as e: self.fwd.failed(name, f'{type(e).__name__}: {e}')

    def _ask(self, name, fn):
        try: return fn()
        except Exception as e: self.fwd.failed(name, f'{type(e).__name__}: {e}'); raise

    def j_dvol1m(self, max_calls=40):
        """DVOL minute by minute (Deribit deletes it after about 186 days): whole hours from the last one kept, or from the oldest it still has"""
        now = int(time.time()); K = self.fwd._known('dvol_1m') if not os.path.exists(os.path.join(self.fwd.d, 'dvol_1m.known.json')) else FWD._load(os.path.join(self.fwd.d, 'dvol_1m.known.json'), {})
        s = max([int(k) for k in K] + [now // 3600 * 3600 - 186 * 86400 - 3600]) + 3600; n = 0
        while s + 3600 <= now and n < max_calls:
            e = min(s + 16 * 3600, now // 3600 * 3600); u = f"{U['deribit']}/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={s * 1000}&end_timestamp={e * 1000 - 1}&resolution=60"
            j = self._ask('dvol_1m', lambda: get(u)); self._pit('dvol_1m', lambda: FWD.p_dvol_1m(j), schema=j, bf=lambda k: now - int(k) > 14 * 3600); s = e; n += 1; time.sleep(.2)
        if s + 3600 <= now: self.next['dvol_1m'] = time.time() + 30              # still filling the past
        return n

    def j_putcall(self):
        j = self._ask('okx_putcall', lambda: get(f"{U['okx']}/api/v5/rubik/stat/option/open-interest-volume-ratio?ccy=BTC&period=1D")); self._pit('okx_putcall', lambda: FWD.p_okx_putcall(j), schema=j); return len(j.get('data') or [])

    def j_kraken(self):
        j = self._ask('kraken_funding', lambda: get(f"{U['kraken']}/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD")); self._pit('kraken_funding', lambda: FWD.p_kraken_funding(j), schema=j); return len(j.get('rates') or [])

    def _hl_ubtc(self): return FWD.hl_spot_name(post(f"{U['hl']}/info", dict(type='spotMeta')))

    def j_vshadow(self, now=None):
        """once a day at the decision's minute (00:05-00:30 UTC): the books of the venues the bot might one day trade on, their funding and the UBTC
        peg. Public, keyless; a record for the venue study only"""
        now = time.time() if now is None else now; day = time.strftime('%Y-%m-%d', time.gmtime(now)); s = self.fwd._s('venue_shadow')
        if not 300 <= now % 86400 < 1800 or day in s['days']: return None
        def ask():
            nm = self._hl_ubtc(); o = dict(t=round(now, 1), hl_spot=FWD.p_hl_book(post(f"{U['hl']}/info", dict(type='l2Book', coin=nm))), hl_perp=FWD.p_hl_book(post(f"{U['hl']}/info", dict(type='l2Book', coin='BTC'))))
            m = post(f"{U['hl']}/info", dict(type='metaAndAssetCtxs')); o['hl_funding'] = float(m[1][[x['name'] for x in m[0]['universe']].index('BTC')]['funding'])
            o['okx_funding'] = float(get(f"{U['okx']}/api/v5/public/funding-rate?instId=BTC-USDT-SWAP")['data'][0]['fundingRate']); b = get(f"{U['okx']}/api/v5/market/books?instId=BTC-USDT&sz=50"); o['okx_spot'] = FWD.p_okx_book(b); return o, b
        o, b = self._ask('venue_shadow', ask); self._pit('venue_shadow', lambda: [(day, o)], schema=o, bf=lambda k: False); return 1

    def j_peg(self):
        """hourly: UBTC (Hyperliquid's bridged bitcoin) against bitcoin, the dollar coin's own basis removed"""
        def ask():
            mid = lambda p: (lambda j: (float(j['bid']) + float(j['ask'])) / 2)(get(f"{U['bstamp']}/api/v2/ticker/{p}/"))
            btc, usdc = mid('btcusd'), mid('usdcusd'); b = FWD.p_hl_book(post(f"{U['hl']}/info", dict(type='l2Book', coin=self._hl_ubtc()))); return dict(ubtc=b['mid'], btc=btc, usdc=usdc, bp=FWD.peg_bp(b['mid'], btc, usdc))
        o = self._ask('ubtc_peg', ask); self._pit('ubtc_peg', lambda: [(int(time.time() // 3600 * 3600), o)], schema=o, bf=lambda k: False); return 1

    def j_probe(self):
        """once a week per stream: the oldest record its vendor still serves"""
        now = time.time(); n = 0
        def dvol(d): e = int((now - d * 86400) * 1000); return bool((get(f"{U['deribit']}/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={e - 3600000}&end_timestamp={e}&resolution=60").get('result') or {}).get('data'))
        def okx():
            a = ''; old = now
            for _ in range(12):
                L = get(f"{U['okx']}/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=100" + (f'&after={a}' if a else '')).get('data') or []
                if not L: break
                a = min(int(x['fundingTime']) for x in L); old = a / 1000.; time.sleep(.3)
            return (now - old) / 86400.
        def pc(): return (now - min(int(x[0]) for x in get(f"{U['okx']}/api/v5/rubik/stat/option/open-interest-volume-ratio?ccy=BTC&period=1D")['data']) / 1000.) / 86400.
        def kr():
            import datetime as dt_
            return (now - dt_.datetime.fromisoformat(get(f"{U['kraken']}/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD")['rates'][0]['timestamp'].replace('Z', '+00:00')).timestamp()) / 86400.
        for name, fn in (('dvol_1m', lambda: FWD.oldest_by_halving(dvol)), ('okx_funding', okx), ('okx_putcall', pc), ('kraken_funding', kr)):
            if not self.fwd.probe_due(name): continue
            try: self.fwd.probe(name, fn()); n += 1
            except Exception as e: self.fwd.failed(name, f'probe {type(e).__name__}')
        return n

    def j_alt1m(self):
        """V0.11 S2D (X1): Binance's last four days of BTCUSDT minute closes, in memory: the reference of the price check, and the second price of the
        shadow decision feed. Its address answers public market data only"""
        now = int(time.time()); A = self.alt; s = max(A) - 600 if A else now - 4 * 86400
        for _ in range(8):
            L = get(f"{U['bapi']}/api/v3/klines?symbol=BTCUSDT&interval=1m&limit=1000&startTime={s * 1000}")
            for x in L:
                if int(x[6]) < now * 1000: A[int(x[0]) // 1000] = float(x[4])
            if len(L) < 1000: break
            s = int(L[-1][0]) // 1000 + 60; time.sleep(.2)
        for k in [k for k in A if k < now - 4 * 86400 - 3600]: A.pop(k)
        return len(A)

    def alt_minutes(self):
        """(times, closes) of Binance's minutes held in memory, or None"""
        A = dict(self.alt); t = sorted(A); return (np.array(t, dtype=np.int64), np.array([A[x] for x in t])) if t else None

    # ---------- storage ----------
    def _ff(self, k): return f'{self.dir}/funding_{k}.csv'

    def _load_f(self, k):
        try:
            d = pd.read_csv(self._ff(k)); return dict(zip(d.t.astype('int64'), d.rate.astype(float)))
        except Exception:
            return {}

    def _save_f(self, k):
        d = pd.DataFrame(sorted(self.F[k].items()), columns=['t', 'rate']); tmp = self._ff(k) + '.tmp'; d.to_csv(tmp, index=False); os.replace(tmp, self._ff(k))

    def _append(self, name, row, header):
        p = f'{self.dir}/{name}'; new = not os.path.exists(p)
        with open(p, 'a', encoding='utf-8') as f:
            if new: f.write(header + '\n')
            f.write(row + '\n')

    def _oi(self, ex, val):
        with self.L: self.live['oi'][ex] = val
        self._append('oi_1min.csv', f'{int(time.time())},{ex},{val}', 't,ex,oi')

    # ---------- sources ----------
    def j_binance_now(self):
        j = get(f"{U['binance']}/fapi/v1/premiumIndex?symbol=BTCUSDT"); o = get(f"{U['binance']}/fapi/v1/openInterest?symbol=BTCUSDT"); oi = float(o['openInterest']); self._oi('binance', oi)
        rate = float(j['lastFundingRate'])
        self.oi1.append((time.time(), oi)); self.oi1 = [x for x in self.oi1 if time.time() - x[0] <= 3700]
        pct = None
        if time.time() - self.oi1[0][0] >= 3000: pct = (oi / self.oi1[0][1] - 1) * 100
        with self.L: self.live['funding_now']['binance'] = rate * 3 * 365 * 100; self.live['mark'] = float(j['markPrice']); self.live['oi_1h_pct'] = pct

    def j_funding_binance(self):
        d = self.F['binance']; start = (max(d) + 1) if d else HIST_START['binance']; n = 0
        for _ in range(40):
            j = get(f"{U['binance']}/fapi/v1/fundingRate?symbol=BTCUSDT&startTime={start}&limit=1000")
            if not j: break
            for x in j: d[int(x['fundingTime'])] = float(x['fundingRate'])
            n += len(j); start = int(j[-1]['fundingTime']) + 1
            if len(j) < 1000: break
            time.sleep(.3)
        if n: self._save_f('binance')
        return len(d)

    def j_funding_bybit(self):
        d = self.F['bybit']; s = (max(d) + 1) if d else HIST_START['bybit']; end = int(time.time() * 1000); n = 0
        for _ in range(60):
            j = get(f"{U['bybit']}/v5/market/funding/history?category=linear&symbol=BTCUSDT&limit=200&startTime={s}&endTime={end}")
            if j.get('retCode') not in (0, None): raise RuntimeError(f"bybit {j.get('retCode')}")
            li = (j.get('result') or {}).get('list') or []
            if not li: break
            for x in li: d[int(x['fundingRateTimestamp'])] = float(x['fundingRate'])
            n += len(li); end = min(int(x['fundingRateTimestamp']) for x in li) - 1
            if len(li) < 200 or end < s: break
            time.sleep(.3)
        if n: self._save_f('bybit')
        if d:
            with self.L: self.live['funding_now']['bybit'] = d[max(d)] * 3 * 365 * 100
        return len(d)

    def j_okx(self):
        d = self.F['okx']; have = max(d) if d else 0; after = ''; n = 0
        for _ in range(12):
            j = get(f"{U['okx']}/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=100" + (f'&after={after}' if after else ''))
            li = j.get('data') or []
            if not li: break
            for x in li: d[int(x['fundingTime'])] = float(x['fundingRate'])
            self._pit('okx_funding', lambda: FWD.p_okx_funding(j), schema=j, bf=lambda k: time.time() - int(k) / 1000. > 2 * 86400)
            n += len(li); old = min(int(x['fundingTime']) for x in li)
            if old <= have or len(li) < 100: break
            after = old; time.sleep(.3)
        if n: self._save_f('okx')
        fr = get(f"{U['okx']}/api/v5/public/funding-rate?instId=BTC-USDT-SWAP"); oi = get(f"{U['okx']}/api/v5/public/open-interest?instType=SWAP&instId=BTC-USDT-SWAP")
        with self.L: self.live['funding_now']['okx'] = float(fr['data'][0]['fundingRate']) * 3 * 365 * 100
        self._oi('okx', float(oi['data'][0]['oiCcy']))
        return len(d)

    def j_deribit(self):
        d = self.F['deribit']; now = int(time.time() * 1000); DAY = 86400000; s = (max(d) + 1) if d else now - 360 * DAY; last8 = None
        while s < now:
            e = min(now, s + 30 * DAY); j = get(f"{U['deribit']}/api/v2/public/get_funding_rate_history?instrument_name=BTC-PERPETUAL&start_timestamp={s}&end_timestamp={e}")
            for x in j.get('result') or []:
                d[int(x['timestamp'])] = float(x['interest_1h']); last8 = float(x['interest_8h'])
            s = e + 1; time.sleep(.2)
        if d: self._save_f('deribit')
        if last8 is not None:
            with self.L: self.live['funding_now']['deribit'] = last8 * 3 * 365 * 100
        return len(d)

    def j_bybit_oi(self):
        j = get(f"{U['bybit']}/v5/market/open-interest?category=linear&symbol=BTCUSDT&intervalTime=5min&limit=1"); self._oi('bybit', float(j['result']['list'][0]['openInterest']))

    def j_oi_hist(self):
        p = f'{self.dir}/oi_hist_binance.csv'; j = get(f"{U['binance']}/futures/data/openInterestHist?symbol=BTCUSDT&period=5m&limit=500")
        new = pd.DataFrame([(int(x['timestamp']), float(x['sumOpenInterest'])) for x in j], columns=['t', 'oi'])
        if os.path.exists(p): new = pd.concat([pd.read_csv(p), new]).drop_duplicates('t', keep='last').sort_values('t')
        new.to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p); return len(new)

    def j_etf(self):
        a = get(f"{U['tftc']}/bitcoin-etf-flows/latest.json"); raw = get(f"{U['tftc']}/bitcoin-etf-flows/data.json", as_text=True)
        with open(f'{self.dir}/etf_flows.json', 'w', encoding='utf-8') as f: f.write(raw)
        self._pit('etf_flows', lambda: FWD.p_etf(json.loads(raw)))
        with self.L: self.live['etf'] = {'net_usd': a.get('netFlowUsd'), 'through': a.get('updatedThrough'), 'credit': 'The Commoner Bitcoin ETF Tracker by TFTC (CC BY 4.0)'}

    def j_fred(self):
        for k in FRED:
            t = get(f"{U['fred']}/graph/fredgraph.csv?id={k}", as_text=True)
            with open(f'{self.dir}/fred_{k}.csv', 'w', encoding='utf-8') as f: f.write(t)
            self._pit('fred', lambda: FWD.p_fred(k, t))
            rows = [l.split(',') for l in t.strip().splitlines()[1:]]; rows = [r for r in rows if len(r) == 2 and r[1] not in ('.', '')]
            if rows:
                with self.L: self.live['macro'][FRED[k]] = {'date': rows[-1][0], 'value': float(rows[-1][1])}

    def j_dvol(self):
        p = f'{self.dir}/dvol.csv'; d = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=['t', 'close']); now = int(time.time() * 1000); DAY = 86400000; s = int(d.t.max()) if len(d) else 1616544000000; rows = []
        while s < now:
            e = min(now, s + 300 * DAY); j = get(f"{U['deribit']}/api/v2/public/get_volatility_index_data?currency=BTC&start_timestamp={s}&end_timestamp={e}&resolution=86400")
            rows += [(int(x[0]), float(x[4])) for x in (j.get('result') or {}).get('data') or []]; s = e + 1; time.sleep(.2)
        if rows:
            d = pd.concat([d, pd.DataFrame(rows, columns=['t', 'close'])]).drop_duplicates('t', keep='last').sort_values('t'); d.to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p)
        if len(d):
            with self.L: self.live['dvol_now'] = float(d.close.iloc[-1])
        return len(d)

    def j_vision(self):
        """Daily Binance metric files: open interest, top-trader and taker ratios. Resumable; a missing day is remembered for this session."""
        p = f'{self.dir}/metrics_daily.csv'; d = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=['t', 'oi', 'oiv', 'top', 'taker', 'n', 'crowd'])
        if 'crowd' not in d.columns: d['crowd'] = np.nan          # V0.05: the long/short ratio of all accounts (the crowd); older days are fetched again for it
        have = set(d.t[d.crowd.notna()].astype('int64')); end = pd.Timestamp.now(tz='UTC').floor('D') - pd.Timedelta(days=2); rows = []
        miss = [x for x in pd.date_range(pd.Timestamp('2021-12-01', tz='UTC'), end) if int(x.timestamp() * 1000) not in have and x not in self.vmiss]
        for x in miss[:150]:
            try: b = get_bytes(f"{U['vision']}/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-{x:%Y-%m-%d}.zip")
            except urllib.error.HTTPError as e:
                if e.code == 404: self.vmiss.add(x); continue
                raise
            z = zipfile.ZipFile(io.BytesIO(b)); m = pd.read_csv(z.open(z.namelist()[0])); rows.append((int(x.timestamp() * 1000), float(m.sum_open_interest.iloc[-1]), float(m.sum_open_interest_value.iloc[-1]), float(m.sum_toptrader_long_short_ratio.mean()), float(m.sum_taker_long_short_vol_ratio.mean()), int(len(m)), float(m.count_long_short_ratio.mean()) if 'count_long_short_ratio' in m else np.nan)); time.sleep(.12)
        if rows:
            d = pd.concat([d, pd.DataFrame(rows, columns=d.columns)]).drop_duplicates('t', keep='last').sort_values('t'); d.to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p)
        if len(miss) > 150: self.next['vision_metrics'] = time.time() + 15
        return len(d)

    def j_vklines(self):
        """Binance spot BTCUSDT 1-minute candles for the last ~13 months from data.binance.vision. Each candle carries the taker-buy volume,
        so the buy/sell flow can be studied on history right away instead of waiting 30 days of live collection. Monthly files, then daily for
        the current month; resumable; about 3MB a month."""
        p = f'{self.dir}/vision_klines_1m.csv.gz'; d = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=['t', 'c', 'v', 'tb'])
        have = set(pd.to_datetime(d.t, unit='s', utc=True).dt.strftime('%Y-%m-%d')) if len(d) else set(); now = pd.Timestamp.now(tz='UTC'); rows = []
        def parse(b):
            z = zipfile.ZipFile(io.BytesIO(b)); m = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4, 5, 9])
            if not str(m.iloc[0, 0]).lstrip('-').isdigit(): m = m.iloc[1:]
            t = pd.to_numeric(m[0]).astype('int64'); t = np.where(t > 10 ** 14, t // 1000, t) // 1000     # spot files moved to microseconds in 2025
            return pd.DataFrame({'t': t, 'c': pd.to_numeric(m[4]), 'v': pd.to_numeric(m[5]), 'tb': pd.to_numeric(m[9])})
        months = pd.period_range((now - pd.Timedelta(days=395)).strftime('%Y-%m'), (now - pd.Timedelta(days=35)).strftime('%Y-%m'), freq='M'); n = 0
        for mo in months:
            if f'{mo}-15' in have or n >= 6: continue
            try: rows.append(parse(get_bytes(f"{U['vision']}/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{mo}.zip"))); n += 1
            except urllib.error.HTTPError as e:
                if e.code != 404: raise
        last_m = months[-1].end_time.tz_localize('UTC') if len(months) else now - pd.Timedelta(days=35)
        for x in pd.date_range(last_m.floor('D') + pd.Timedelta(days=1), now.floor('D') - pd.Timedelta(days=2)):
            if x.strftime('%Y-%m-%d') in have or n >= 40: continue
            try: rows.append(parse(get_bytes(f"{U['vision']}/data/spot/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{x:%Y-%m-%d}.zip"))); n += 1
            except urllib.error.HTTPError as e:
                if e.code != 404: raise
        if rows:
            d = pd.concat([d] + rows).drop_duplicates('t', keep='last').sort_values('t'); d = d[d.t >= (now - pd.Timedelta(days=400)).timestamp()]
            d.to_csv(p + '.tmp', index=False, compression='gzip'); os.replace(p + '.tmp', p)
        if n >= 6: self.next['vision_klines'] = time.time() + 30
        return len(d)

    def j_chain(self):
        """One real option-chain snapshot a day, so option ideas can later be tested on real quotes instead of a model."""
        day = time.strftime('%Y-%m-%d', time.gmtime()); os.makedirs(f'{self.dir}/options', exist_ok=True); p = f'{self.dir}/options/{day}.json.gz'
        if not os.path.exists(p):
            j = get(f"{U['deribit']}/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option")
            with gzip.open(p + '.tmp', 'wt', encoding='utf-8') as f: json.dump(j.get('result') or [], f)
            os.replace(p + '.tmp', p)
        return len([x for x in os.listdir(f'{self.dir}/options') if x.endswith('.gz')])

    def j_carry(self):
        d = dict(self.F['binance']) if SAFE.get('lanes') else self.F['binance']        # V0.11 stage 1 (FB-10): the funding job (slow lane) adds to it
        if len(d) < 30: return None
        s = pd.Series(d); s.index = pd.to_datetime(s.index, unit='ms', utc=True); s = s.sort_index()
        e, x = carry_backtest(s); hist = {**summary(e, 1000.), **x, 'from': str(s.index[0].date()), 'to': str(s.index[-1].date()), 'cost_side_pct': .15}
        st = pd.Timestamp(self.run_cfg.get('carry_start') or pd.Timestamp.now(tz='UTC'))
        e2, x2 = carry_backtest(s, start=st); v2 = e2.value[e2.index >= st]
        live = {'start': str(st)[:16], 'value': round(float(v2.iloc[-1]), 2) if len(v2) else 1000., 'in_position': x2['in_position'], 'signal_ann_pct': x2['signal_ann_pct'], 'trades': x2['trades'], 'earned': x2['earned'], 'costs': x2['costs'], 'periods': int(len(v2))}
        with self.L: self.live['carry'] = {'history': hist, 'paper': live}
        return len(d)

    # ---------- 7.6 sources ----------
    def _cexpub(self):
        if self.cex is None:
            from cexapi import CexSpot
            self.cex = CexSpot()
        return self.cex

    def j_cex_quotes(self, max_calls=24, chunk=1000):
        """CEX.IO's own 1-minute quote candles (best bid and best ask), so the history of the exchange the money is on can be studied:
        its spread and how far its price strays from Bitstamp. Forward from the last saved minute, then backward until the exchange
        returns nothing (the depth it keeps is measured and shown). Resumable; at most max_calls calls a run, inside the public budget."""
        p = f'{self.dir}/cex_quotes_1m.csv.gz'; sp = f'{self.dir}/cex_quotes_state.json'; cols = ['t', 'bid_o', 'bid_h', 'bid_l', 'bid_c', 'ask_o', 'ask_h', 'ask_l', 'ask_c']
        d = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=cols)
        try: st = json.load(open(sp, encoding='utf-8'))
        except Exception: st = {}
        cx = self._cexpub(); now = int(time.time() // 60 * 60) - 60; calls = 0; got = []
        def window(a, b):
            nonlocal calls
            bid = {r[0]: r[1:] for r in cx.candles('BTC-USD', 'bestBid', a * 1000, b * 1000, limit=chunk)}; calls += 1
            ask = {r[0]: r[1:] for r in cx.candles('BTC-USD', 'bestAsk', a * 1000, b * 1000, limit=chunk)}; calls += 1
            return [[t] + list(bid[t]) + list(ask[t]) for t in sorted(set(bid) & set(ask)) if a <= t <= b]
        hi = int(d.t.max()) if len(d) else now - chunk * 60
        while calls + 2 <= max_calls and hi < now:                              # forward
            b = min(now, hi + chunk * 60); r = window(hi + 60, b); got += r; hi = b
            st['per_call'] = max(st.get('per_call') or 0, len(r))
        lo = int(d.t.min()) if len(d) else (min(x[0] for x in got) if got else now)
        while calls + 2 <= max_calls and not st.get('floor') and lo > 1262304000:  # backward until empty twice
            a = lo - chunk * 60; r = window(a, lo - 60); got += r
            if not r:
                st['empty'] = st.get('empty', 0) + 1
                if st['empty'] >= 2: st['floor'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(lo))
            else: st['empty'] = 0
            lo = a
        if got:
            d = pd.concat([d, pd.DataFrame(got, columns=cols)]).drop_duplicates('t', keep='last').sort_values('t')
            d.to_csv(p + '.tmp', index=False, compression='gzip'); os.replace(p + '.tmp', p)
        if len(d):
            st.update(first=time.strftime('%Y-%m-%d %H:%M', time.gmtime(int(d.t.min()))), last=time.strftime('%Y-%m-%d %H:%M', time.gmtime(int(d.t.max()))), days=round((d.t.max() - d.t.min()) / 86400, 1),
                      spread_bp_median_7d=round(float(((d.ask_c - d.bid_c) / ((d.ask_c + d.bid_c) / 2) * 1e4)[d.t >= d.t.max() - 7 * 86400].median()), 2))
        json.dump(st, open(sp, 'w', encoding='utf-8'))
        with self.L: self.live['cex_quotes'] = st
        if not st.get('floor') and calls >= max_calls - 1: self.next['cex_quotes'] = time.time() + 90       # still filling the past
        return len(d)

    def j_fng(self):
        """Crypto Fear & Greed index (alternative.me), daily since 2018, for round 13. Saved whole each time (a few thousand rows)."""
        j = get(f"{U['fng']}/fng/?limit=0&format=json"); rows = [(int(x['timestamp']), int(x['value']), x.get('value_classification', '')) for x in j.get('data') or []]
        if not rows: raise RuntimeError('empty')
        self._pit('fear_greed', lambda: FWD.p_fear_greed(j), schema=j)
        d = pd.DataFrame(rows, columns=['t', 'value', 'cls']).drop_duplicates('t').sort_values('t'); p = f'{self.dir}/fear_greed.csv'; d.to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p)
        with self.L: self.live['fear_greed'] = dict(value=int(d.value.iloc[-1]), cls=d.cls.iloc[-1], date=time.strftime('%Y-%m-%d', time.gmtime(int(d.t.iloc[-1]))), since=time.strftime('%Y-%m-%d', time.gmtime(int(d.t.iloc[0]))))
        return len(d)

    def j_macro(self):
        """Later FOMC and CPI dates from fedratecalc.com open data (CC BY 4.0). A date in neither list is never guessed."""
        import macro as MC
        fo = rel = None; errs = []
        for u in MC.frc_urls()['fomc']:
            try: fo = get(u.replace('https://fedratecalc.com', U['frc']), as_text=True); break
            except Exception as e: errs.append(type(e).__name__)
        for u in MC.frc_urls()['release']:
            try: t_ = get(u.replace('https://fedratecalc.com', U['frc']), as_text=True); rel = t_ if rel is None else rel + '\n' + '\n'.join(t_.splitlines()[1:])
            except Exception as e: errs.append(type(e).__name__)
        if fo is None and rel is None: raise RuntimeError('fedratecalc not reachable: ' + ','.join(errs))
        got = MC.parse_fedratecalc(fo, rel); n = MC.merge_extra(self.home, got)
        with self.L: self.live['macro_dates'] = dict(new=n, last=MC.last_known(self.home), upcoming=MC.upcoming(self.home, days=30))
        return n

    def j_onchain_now(self):
        """Mempool fees and size, hash rate and the next difficulty change (mempool.space; blockchain.info as a second source).
        One row every 10 minutes in onchain_now.csv, for the on-chain rules of the lab."""
        row = dict(t=int(time.time())); errs = []
        try:
            f = get(f"{U['mempool']}/api/v1/fees/recommended"); row.update(fee_fast=f.get('fastestFee'), fee_hour=f.get('hourFee'), fee_min=f.get('minimumFee'))
            m = get(f"{U['mempool']}/api/mempool"); row.update(mempool_tx=m.get('count'), mempool_vmb=round((m.get('vsize') or 0) / 1e6, 3))
            a = get(f"{U['mempool']}/api/v1/difficulty-adjustment"); row.update(retarget_pct=round(a.get('progressPercent') or 0, 2), diff_change_pct=round(a.get('difficultyChange') or 0, 3), blocks_left=a.get('remainingBlocks'))
            h = get(f"{U['mempool']}/api/v1/mining/hashrate/1w"); row.update(hash_ehs=round((h.get('currentHashrate') or 0) / 1e18, 2))
        except Exception as e: errs.append(f'mempool {type(e).__name__}')
        try:
            b = get(f"{U['bcinfo']}/stats"); row.update(bc_hash_ehs=round((b.get('hash_rate') or 0) / 1e9, 2), bc_min_between_blocks=b.get('minutes_between_blocks'), bc_tx_24h=b.get('n_tx'))
        except Exception as e: errs.append(f'blockchain.info {type(e).__name__}')
        if len(row) == 1: raise RuntimeError('; '.join(errs))
        cols = ['t', 'fee_fast', 'fee_hour', 'fee_min', 'mempool_tx', 'mempool_vmb', 'retarget_pct', 'diff_change_pct', 'blocks_left', 'hash_ehs', 'bc_hash_ehs', 'bc_min_between_blocks', 'bc_tx_24h']
        self._append('onchain_now.csv', ','.join('' if row.get(c) is None else str(row.get(c)) for c in cols), ','.join(cols))
        with self.L: self.live['onchain_now'] = dict(row, errors=errs or None)
        return len(row)

    # 9.9.3 (stage 1.1): also every column the frozen core's features read (TxTfrCnt and the exchange flows), so that cm_live can pass the
    # consistency check against the frozen file (without them, cm_live made of the frozen file's own values matched only 79-91% of the
    # days). A metric the free tier refuses is dropped and listed, as before.
    CM_METRICS = ['PriceUSD', 'CapMVRVCur', 'HashRate', 'AdrActCnt', 'TxCnt', 'CapMrktCurUSD', 'SplyCur', 'FeeTotNtv', 'IssTotNtv', 'BlkCnt', 'TxTfrCnt', 'FlowInExNtv', 'FlowOutExNtv']

    def j_cm(self):
        """Coin Metrics community API (free, no key): the daily on-chain metrics of frozen/cm_btc.csv, kept current in cm_live.csv
        (the frozen file never changes; it ends 2026-05-23). A metric the free tier refuses is dropped and listed."""
        p = f'{self.dir}/cm_live.csv'; d = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=['time'])
        start = (pd.Timestamp(d.time.max()) - pd.Timedelta(days=3)).strftime('%Y-%m-%d') if len(d) else '2010-07-18'
        mets = self.cm_ok or list(self.CM_METRICS); refused = []
        if len(d) and [m_ for m_ in mets if m_ not in d.columns]: start = '2010-07-18'      # 9.9.3: a metric added later is fetched for the whole history once
        def fetch(ms):
            u = f"{U['cm']}/v4/timeseries/asset-metrics?assets=btc&metrics={','.join(ms)}&frequency=1d&start_time={start}&page_size=10000"; out = []
            for _ in range(10):
                j = get(u); out += j.get('data') or []; u = j.get('next_page_url')
                if not u: break
                if TB: u = u.replace('https://community-api.coinmetrics.io', U['cm'])
            return out
        try: rows = fetch(mets)
        except urllib.error.HTTPError as e:
            if e.code not in (400, 403): raise
            ok = []
            for m_ in mets:
                try: get(f"{U['cm']}/v4/timeseries/asset-metrics?assets=btc&metrics={m_}&frequency=1d&start_time=2024-01-01&end_time=2024-01-02"); ok.append(m_)
                except urllib.error.HTTPError: refused.append(m_)
            if not ok: raise
            self.cm_ok = ok; mets = ok; rows = fetch(ok)
        if not rows: return len(d)
        self._pit('coinmetrics', lambda: FWD.p_coinmetrics(rows))
        n = pd.DataFrame(rows); n['time'] = n['time'].str[:10]; n = n[['time'] + [c for c in mets if c in n.columns]]
        for c in n.columns[1:]: n[c] = pd.to_numeric(n[c], errors='coerce')
        d = pd.concat([d, n]).drop_duplicates('time', keep='last').sort_values('time'); d.to_csv(p + '.tmp', index=False); os.replace(p + '.tmp', p)
        last_full = d.dropna(subset=[c for c in ('CapMVRVCur', 'HashRate') if c in d.columns]).time.max() if len(d) else None
        with self.L: self.live['coinmetrics'] = dict(last=d.time.max(), last_full=last_full, metrics=mets, refused=refused or None, age_days=None if last_full is None else (pd.Timestamp.now().normalize() - pd.Timestamp(last_full)).days)
        return len(d)

    # ---------- loop ----------
    def lane_of(self, n): return 'fast' if n in FAST else 'slow'

    def _lane(self, lane):
        """V0.11 stage 1 (FB-10, SAFE['lanes']): one lane's jobs in turn, each with its status as in stage 0; what it runs now is kept for the page"""
        while True:
            now = time.time()
            for n, fn, per in self.all_jobs():
                if self.lane_of(n) != lane or now < self.next[n]: continue
                self.next[n] = now + per; st = self.status.get(n, {}); self.running[lane] = (n, time.time())
                try:
                    r = fn(); st = {'ok': True, 'last_ok': time.time(), 'rows': r if isinstance(r, int) else st.get('rows'), 'err': None}
                except Exception as e:
                    st = {**st, 'ok': False, 'err': f'{type(e).__name__}: {str(e)[:120]}', 'last_err': time.time()}; self.next[n] = now + min(per, 300)
                finally: self.running.pop(lane, None)
                with self.L: self.status[n] = st
            if lane == 'slow' and time.time() - self._seen_t >= float(SAFE.get('seen_s') or 600):
                self._seen_t = time.time(); self.running[lane] = ('seen_scan', time.time())
                try: seen_scan(self.dir)
                except Exception: pass
                finally: self.running.pop(lane, None)
            time.sleep(1)

    def run(self):
        if SAFE.get('lanes'):
            self.running = {}; self._seen_t = 0.; self.lanes = {'fast': threading.current_thread()}
            t_ = threading.Thread(target=self._lane, args=('slow',), name='collector_slow', daemon=True); self.lanes['slow'] = t_; t_.start()
            return self._lane('fast')
        while True:
            now = time.time()
            for n, fn, per in self.all_jobs():
                if now < self.next[n]: continue
                self.next[n] = now + per
                st = self.status.get(n, {})
                try:
                    r = fn(); st = {'ok': True, 'last_ok': time.time(), 'rows': r if isinstance(r, int) else st.get('rows'), 'err': None}
                except Exception as e:
                    st = {**st, 'ok': False, 'err': f'{type(e).__name__}: {str(e)[:120]}'}; self.next[n] = now + min(per, 300)
                with self.L: self.status[n] = st
                if st.get('ok'):
                    try: seen_scan(self.dir)
                    except Exception: pass
            time.sleep(1)

    def why(self, n, per, now=None):
        """V0.11 stage 1 (FB-10): why a source is late or waiting, in words: it runs now (for how long), its lane is busy with another job (which,
        for how long), its lane's thread is gone, or its last error (a network error is kept, not swallowed)"""
        now = time.time() if now is None else now; ln = self.lane_of(n); r = (getattr(self, 'running', None) or {}).get(ln); th = (getattr(self, 'lanes', None) or {}).get(ln)
        if th is not None and not th.is_alive(): return 'החוט של האוסף לא רץ (יופעל מחדש עם הבוט)'
        if r and r[0] == n: return f'רץ עכשיו, כבר {now - r[1]:.0f} שניות'
        if r and now - r[1] > 60: return f'ממתין מאחורי {r[0]}, שרץ כבר {now - r[1]:.0f} שניות'
        st = self.status.get(n) or {}
        if st.get('err'): return 'הניסיון האחרון נכשל: ' + str(st['err'])[:120]
        nx = self.next.get(n, 0)
        return f'הריצה הבאה בעוד {max(0, nx - now):.0f} שניות' if nx > now else 'ממתין לתורו'

    def snapshot(self):
        with self.L:
            o = {**self.live, 'funding_now': {k: round(v, 2) for k, v in self.live['funding_now'].items()}, 'oi': dict(self.live['oi'])}; st = dict(self.status)
        now = time.time(); rows = []
        for n, _, per in self.all_jobs():
            s = st.get(n)
            if s is None: rows.append(dict(name=n, state='ממתין')); continue
            age = now - s['last_ok'] if s.get('last_ok') else None
            rows.append(dict(name=n, state='תקין' if s.get('ok') and age is not None and age <= 3 * per else ('מיושן' if s.get('ok') else 'כשל'), age_min=None if age is None else round(age / 60, 1), rows=s.get('rows'), err=s.get('err')))
            if SAFE.get('lanes') and getattr(self, 'lanes', None) is not None and rows[-1]['state'] != 'תקין': rows[-1]['why'] = self.why(n, per, now)
        if SAFE.get('lanes') and getattr(self, 'lanes', None) is not None:
            for r_ in rows:
                if r_['state'] == 'ממתין': r_['why'] = self.why(r_['name'], self.period.get(r_['name'], 0), now)
        o['sources'] = rows; o['saved_to'] = 'data/collect'
        return o
