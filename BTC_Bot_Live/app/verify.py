#!/usr/bin/env python3
"""7.6: first-run verification on this computer. Checks what can only be checked from here, writes state/verify.json, and the data page
shows every line. Nothing in this file can place an order; the order-type check (Stop Limit, post-only) is a separate button on the
live page because it sends orders that cannot fill and cancels them.

Groups:
  clock     this computer's clock against CEX.IO, Binance and Bitstamp (signing allows 30 s; the recorder's delays need it right)
  sources   every public source the bot reads, with the time it took (HTTP) or the first message (WebSocket)
  cex       CEX.IO public calls the recorder uses, and how far back its 1-minute quote candles go
  account   with saved keys: fee tier, balances, and the last connection / order-type tests from the live page
  margin    read-only: the new margin API (getPositions) with a margin key, and the old one with legacy keys
Each line: ok True (works), False (fails), None (not checked, with the reason)."""
import asyncio, json, os, time, traceback, urllib.request, urllib.error
import tlsfix
from email.utils import parsedate_to_datetime

TB = os.environ.get('BOT_TEST_BASE')
HTTP = [  # name, url, what it is for
    ('Bitstamp REST', 'https://www.bitstamp.net/api/v2/ticker/btcusd/', 'השלמת פערי דקות'),
    ('Binance חוזים REST', 'https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT', 'מימון ועניין פתוח'),
    ('Binance ספוט REST', 'https://api.binance.com/api/v3/time', 'שעון ונרות'),
    ('data.binance.vision', 'https://data.binance.vision/?prefix=data/spot/daily/klines/BTCUSDT/1m/', 'נרות דקה של Binance עם נפח קונים'),
    ('Bybit', 'https://api.bybit.com/v5/market/time', 'מימון'),
    ('OKX', 'https://www.okx.com/api/v5/public/time', 'מימון'),
    ('Deribit', 'https://www.deribit.com/api/v2/public/get_time', 'מימון, תנודתיות, אופציות'),
    ('FRED', 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTB3', 'ריבית ומאקרו'),
    ('ETF (TFTC)', 'https://www.tftc.io/bitcoin-etf-flows/latest.json', 'זרימות ETF'),
    ('Fear & Greed', 'https://api.alternative.me/fng/?limit=1&format=json', 'מדד פחד ותאוות בצע'),
    ('mempool.space', 'https://mempool.space/api/v1/fees/recommended', 'עמלות וממפול'),
    ('blockchain.info', 'https://api.blockchain.info/stats', 'קצב האש, מקור שני'),
    ('Coin Metrics', 'https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets=btc&metrics=PriceUSD&frequency=1d&page_size=1', 'נתוני שרשרת יומיים'),
    ('fedratecalc', 'https://fedratecalc.com/data/files/fomc-meetings-2026-2027.csv', 'תאריכי ריבית ו-CPI'),
    ('GitHub raw', 'https://raw.githubusercontent.com/ff137/bitstamp-btcusd-minute-data/main/README.md', 'היסטוריית הדקות'),
    ('Telegram', 'https://api.telegram.org/', 'הודעות'),
]
INFO_ONLY = ('mempool.space', 'blockchain.info', 'ETF (TFTC)')   # 8.0: shown, but no decision depends on them
WS = [  # name, url, subscribe message or None, wait for a message?
    ('Bitstamp WebSocket', os.environ.get('BOT_WS_URL', 'wss://ws.bitstamp.net'), {'event': 'bts:subscribe', 'data': {'channel': 'live_trades_btcusd'}}, True),
    ('Binance ספוט WebSocket', os.environ.get('BOT_BIN_WS', 'wss://stream.binance.com:9443/stream?streams=btcusdt@aggTrade/btcusdt@depth20'), None, True),
    ('Binance חיסולים WebSocket', os.environ.get('BOT_LIQ_WS', 'wss://fstream.binance.com/ws/btcusdt@forceOrder'), None, False),
]


def _u(u):
    if not TB: return u
    from urllib.parse import urlparse
    x = urlparse(u); return f'{TB}/{x.netloc}{x.path}' + (f'?{x.query}' if x.query else '')


def _get(u, timeout=15):
    t0 = time.time(); r = urllib.request.urlopen(urllib.request.Request(_u(u), headers={'User-Agent': 'btc-bot-verify', 'Accept': '*/*'}), timeout=timeout)
    b = r.read(200000); return r.status, b, r.headers, (time.time() - t0) * 1000


async def _ws(url, sub, need_msg, timeout):
    import websockets
    t0 = time.time()
    async with websockets.connect(url, open_timeout=timeout, ping_interval=None) as w:
        tc = (time.time() - t0) * 1000
        if sub: await w.send(json.dumps(sub))
        if not need_msg: return tc, None
        while True:
            m = await asyncio.wait_for(w.recv(), timeout=timeout); j = json.loads(m)
            if j.get('event') in ('bts:subscription_succeeded',): continue
            return tc, (time.time() - t0) * 1000


def cex_public(cx, act, par, quick=False, waits=(5., 15.)):
    """One CEX.IO public call of the check. Returns (ok, detail, ms). 9.9.7: HTTP 429 (too many requests) is CEX.IO limiting how
    often this computer asks, not a broken call: the check waits and asks again (5 and 15 s); still limited, the line is "not checked"
    (None) with the reason; the recorder slows down by itself. Before, one 429 made the line "failed" ("not JSON (HTTP 429)")."""
    for k in range(len(waits) + 1):
        try:
            t0 = time.time(); d = cx.pub(act, par); ms = (time.time() - t0) * 1000
            n = len((d or {}).get('trades') or []) if act == 'get_trade_history' else (len((d or {}).get('bids') or []) if act == 'get_order_book' else len(d or {}))
            return bool(d), (f'{n} שורות' if act != 'get_ticker' else 'תקין') + (f' · ניסיון {k + 1} (אחרי הגבלת קצב)' if k else ''), ms
        except Exception as e:
            if getattr(e, 'http', None) == 429:
                if k < len(waits) and not quick: time.sleep(waits[k]); continue
                return None, ('לא נבדק: CEX.IO הגבילה את קצב הבקשות מהמחשב הזה (HTTP 429, יותר מדי בקשות בבת אחת). זו לא תקלה בחשבון; '
                              'הבוט מאט ומנסה שוב לבד. אם זה חוזר בכל בדיקה: אולי עוד עותק של הבוט או תוכנה אחרת פונים ל-CEX.IO מאותו מחשב.'), None
            return False, f'{str(e)[:140]}', None


def run(home, live=None, ws_timeout=10., http_timeout=15., cex=None, quick=False, log=None):
    log = log or (lambda *a: None); out = []; t_start = time.time()
    def add(group, name, ok, detail, ms=None, **k): out.append(dict(group=group, name=name, ok=ok, detail=detail, ms=None if ms is None else round(ms), **k))
    # ---- clock
    offs = []
    try:
        from cexapi import CexSpot
        cx = cex or CexSpot(); t0 = time.time(); off = cx.sync_time(); ms = (time.time() - t0) * 1000; offs.append(off)
        add('clock', 'שעון מול CEX.IO', abs(off) < 2 + ms / 2000, f'הפרש {off:+.2f} שניות (חתימה מותרת עד 30)', ms)
    except Exception as e: cx = None; add('clock', 'שעון מול CEX.IO', False, f'{type(e).__name__}: {str(e)[:120]}')
    try:
        t0 = time.time(); st, b, h, ms = _get('https://api.binance.com/api/v3/time', http_timeout); off = json.loads(b)['serverTime'] / 1000. - (t0 + ms / 2000); offs.append(off)
        add('clock', 'שעון מול Binance', abs(off) < 2 + ms / 2000, f'הפרש {off:+.2f} שניות', ms)
    except Exception as e: add('clock', 'שעון מול Binance', None, f'לא נבדק: {type(e).__name__}')
    try:
        t0 = time.time(); st, b, h, ms = _get('https://www.bitstamp.net/api/v2/ticker/btcusd/', http_timeout); dh = h.get('Date')
        off = parsedate_to_datetime(dh).timestamp() - (t0 + ms / 2000) if dh else None
        add('clock', 'שעון מול Bitstamp (דיוק של שנייה)', None if off is None else abs(off) < 3, 'אין כותרת Date' if off is None else f'הפרש {off:+.1f} שניות', ms)
    except Exception as e: add('clock', 'שעון מול Bitstamp (דיוק של שנייה)', None, f'לא נבדק: {type(e).__name__}')
    if offs and max(abs(x) for x in offs) > 2: add('clock', 'סיכום שעון', False, 'שעון המחשב לא מדויק. ב-Windows: הגדרות > זמן ושפה > סנכרן עכשיו. השהיות ההקלטה יוצגו מוטות והחתימה עלולה להיכשל מעל 30 שניות.')
    elif offs: add('clock', 'סיכום שעון', True, f'הפרש מרבי {max(abs(x) for x in offs):.2f} שניות')
    # ---- HTTP sources
    tv = tlsfix.view()            # 9.9.7: how this computer checks the certificates of the sites (see tlsfix.py)
    add('sources', 'בדיקת אישורי האבטחה (HTTPS)', True,            # information: a check is always on; this says which one
        (f"{tv.get('mode')}" if tv.get('installed') else 'ברירת המחדל של Python (הבדיקה של מערכת ההפעלה כבויה, engine_safety.tls_os_check)') + (f" · אם נכשל: {' ואז '.join(tv['chain'][1:])}" if len(tv.get('chain') or []) > 1 else '')
        + (f" · ניסיונות חוזרים עד עכשיו: {tv['retries']}" if tv.get('retries') else ''))
    for name, url, why in HTTP:
        if quick and name not in ('Bitstamp REST', 'Binance חוזים REST', 'Fear & Greed', 'mempool.space', 'Coin Metrics', 'fedratecalc'): continue
        info = name in INFO_ONLY                     # 8.0: a source that no decision uses: a failure is "for information", not a failure
        for k in range(2 if not quick else 1):        # 8.0: one retry after 5 s: 7.9's first run after install met timeouts of busy sites
            try: st, b, h, ms = _get(url, http_timeout); add('sources', name, (200 <= st < 300) or (None if info else False), f'HTTP {st} · {why}' + (f' · ניסיון {k + 1}' if k else ''), ms, info_only=info); break
            except urllib.error.HTTPError as e: add('sources', name, e.code in (401, 403, 404) and name == 'Telegram', f'HTTP {e.code} · {why}', info_only=info); break
            except Exception as e:
                if k == 0 and not quick: time.sleep(5); continue
                ex = tlsfix.explain(e)                   # 9.9.7: a failed certificate check in words, not the raw OpenSSL line
                add('sources', name, None if info else False, (ex or f'{type(e).__name__}: {str(e)[:100]}') + f' · {why}' + (' · לידיעה בלבד: אף החלטה לא משתמשת במקור הזה' if info else ''),
                    info_only=info, tls=bool(ex))
    # ---- WebSockets (8.0: up to three tries with 10, 20 s waits: at start the engine opens its own streams at the same moment)
    for name, url, sub, need in WS:
        last = None
        for k in range(3):
            try:
                tc, tm = asyncio.run(asyncio.wait_for(_ws(url, sub, need, ws_timeout * (1 + k)), ws_timeout * 2 * (1 + k)))
                add('sources', name, True, f'מחובר תוך {tc:.0f}ms' + (f', הודעה ראשונה תוך {tm:.0f}ms' if tm else ' (הודעות מגיעות רק כשיש חיסול)') + (f' · ניסיון {k + 1}' if k else ''), tc); last = None; break
            except Exception as e:
                last = e
                if k < 2: time.sleep(10 * (k + 1))
        if last is not None: add('sources', name, False, f'{type(last).__name__}: {str(last)[:100]} · 3 ניסיונות')
    # ---- CEX.IO public
    if cx is not None:
        for name, act, par in (('מחיר (get_ticker)', 'get_ticker', {'pairs': ['BTC-USD']}), ('ספר פקודות (get_order_book)', 'get_order_book', {'pair': 'BTC-USD'}), ('עסקאות (get_trade_history)', 'get_trade_history', {'pair': 'BTC-USD', 'pageSize': 10})):
            ok_, det_, ms_ = cex_public(cx, act, par, quick); add('cex', name, ok_, det_, ms_)
        depth = None; tried = []
        for days in (1, 7, 30, 90, 180, 365, 730, 1460, 2920):
            a = int((time.time() - days * 86400) // 60 * 60)
            try: r = cx.candles('BTC-USD', 'bestBid', a * 1000, (a + 600) * 1000, limit=10)
            except Exception as e: tried.append(f'{days}d: {type(e).__name__}'); break
            tried.append(f'{days}d: {len(r)}')
            if r: depth = days
            else: break
        add('cex', 'עומק נרות הדקה של CEX.IO (bestBid)', depth is not None, (f'יש נתונים לפחות {depth} ימים אחורה' if depth else 'אין נרות') + ' · ' + ', '.join(tried), depth_days=depth)
    # ---- account (keys) and margin
    if live is None: add('account', 'חשבון', None, 'המבצע לא עלה')
    else:
        k = live.keys(); has = bool(k.get('key') and k.get('secret') and live.account())
        if not has: add('account', 'מפתחות CEX.IO', None, 'לא הוזנו מפתחות (לא חובה: בלי מפתחות הבוט רץ על נייר)')
        else:
            try:
                api = live.api_factory(k['key'], k['secret']); t0 = time.time(); f = api.fee('BTC-USD'); ms = (time.time() - t0) * 1000
                add('account', 'דרגת עמלה בחשבון', f is not None, f'{f * 100:.3f}% לכל צד' if f is not None else 'לא התקבלה', ms, fee=f)
            except Exception as e: add('account', 'דרגת עמלה בחשבון', False, str(e)[:160])
            try: b = api.balances(live.account()); add('account', 'יתרות תת-החשבון (Read)', True, ', '.join(f"{c}: {float((b.get(c) or {}).get('balance') or 0):g}" for c in ('USD', 'BTC')))
            except Exception as e: add('account', 'יתרות תת-החשבון (Read)', False, str(e)[:160])
        t = (live.st or {}).get('test'); add('account', 'בדיקת חיבור ומסחר (מדף החשבון האמיתי)', None if not t else bool(t.get('ok')), 'לא הורצה עדיין' if not t else f"{t.get('t')} · {'עברה' if t.get('ok') else t.get('error')}")
        ot = (live.st or {}).get('order_types')
        add('account', 'Stop Limit', None if not ot else ot.get('stop_limit'), 'לא נבדק (כפתור "בדיקת סוגי פקודות" בדף החשבון האמיתי)' if not ot else next((x['detail'] for x in ot['steps'] if x['step'].startswith('Stop')), ''))
        add('account', 'Post-only', None if not ot or ot.get('post_only') == 'accepted_unproven' else ot.get('post_only'), 'לא נבדק' if not ot else next((x['detail'] for x in ot['steps'] if x['step'].startswith('Post')), '') + (' · התקבל אך לא הוכח: הבוט לא יסתמך עליו עד שמילוי אמיתי יראה עמלת מייקר' if ot.get('post_only') == 'accepted_unproven' else ''))
        try: r = live.test_margin_api(); add('margin', 'ממשק המרג\'ין החדש (getPositions, קריאה בלבד)', r.get('ok'), r.get('detail'))
        except Exception as e: add('margin', 'ממשק המרג\'ין החדש', False, str(e)[:160])
        if k.get('legacy_uid') and k.get('legacy_key'):
            try: r = live.test_margin(); add('margin', 'ממשק המרג\'ין הישן (open_positions, קריאה בלבד)', r.get('ok'), r.get('detail'))
            except Exception as e: add('margin', 'ממשק המרג\'ין הישן', False, str(e)[:160])
        else: add('margin', 'ממשק המרג\'ין הישן', None, 'לא הוזנו מפתחות ישנים (לא חובה)')
    res = dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), sec=round(time.time() - t_start, 1), lines=out,
               summary=dict(ok=sum(1 for x in out if x['ok'] is True), fail=sum(1 for x in out if x['ok'] is False), not_checked=sum(1 for x in out if x['ok'] is None)),
               cex_candle_depth_days=next((x.get('depth_days') for x in out if x.get('depth_days') is not None), None))
    try:
        os.makedirs(f'{home}/state', exist_ok=True); p = f'{home}/state/verify.json'
        import atomicio as _AIO; _AIO.write_json(p, res)                 # 9.9.3 (audit I4): atomic and fsync'ed
    except Exception: log('verify save', traceback.format_exc()[-200:])
    log(f"verification: {res['summary']['ok']} ok, {res['summary']['fail']} failed, {res['summary']['not_checked']} not checked, {res['sec']}s")
    return res


def load(home):
    try: return json.load(open(f'{home}/state/verify.json', encoding='utf-8'))
    except Exception: return None
