"""V0.06 (the data research, package 5): what the recorder saw of each order book, kept for good in a small form.

The recorder's book files (data/record/<venue>/YYYY-MM-DD_book10s.csv.gz) are deleted oldest first when data/record passes its budget
(record_budget_gb, 20 GB by default), and the backup keeps only 14 days of them. A cost study, the quote policy's test and any later
study of the book need months. Each closed day is reduced here to one row per minute and venue: the mid, the spread (bp), the depth
within 0.5% on each side (BTC) and the imbalance, averaged over the minute's samples, with the number of samples. Written to
data/record_agg/<venue>/YYYY-MM.csv.gz (about 1,440 rows a day: some 2 MB a year per venue), never deleted, in the backup.

health_row: one line an hour in state/venue_health.jsonl: CEX.IO's mid against Bitstamp's and Binance's (bp), the age of each book, and
the executor's API record (calls, failures in a row, the last error)."""
import gzip, json, os, time

VENUES = ('cex', 'bitstamp', 'binance')
COLS = ('t', 'mid', 'spread_bp', 'bid_d50', 'ask_d50', 'imb50', 'n')


def _day_rows(path):
    out = {}
    try:
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            hd = f.readline().strip().split(','); ix = {c: hd.index(c) for c in ('t', 'bid', 'ask', 'spread_bp', 'bid_d50', 'ask_d50', 'imb50') if c in hd}
            if 't' not in ix or 'bid' not in ix or 'ask' not in ix: return out
            for x in f:
                r = x.rstrip('\n').split(',')
                try:
                    t = int(float(r[ix['t']])); b, a = float(r[ix['bid']]), float(r[ix['ask']])
                    if not (b > 0 and a >= b): continue
                    m = t // 60 * 60; o = out.setdefault(m, [0., 0., 0., 0., 0., 0])
                    o[0] += (a + b) / 2; o[1] += float(r[ix['spread_bp']]) if 'spread_bp' in ix and r[ix['spread_bp']] else (a - b) / ((a + b) / 2) * 1e4
                    o[2] += float(r[ix['bid_d50']] or 0) if 'bid_d50' in ix else 0.; o[3] += float(r[ix['ask_d50']] or 0) if 'ask_d50' in ix else 0.
                    o[4] += float(r[ix['imb50']] or 0) if 'imb50' in ix else 0.; o[5] += 1
                except Exception: pass
    except Exception: pass
    return out


def aggregate(home, today=None):
    """every closed day of every venue that is not in the aggregate yet; returns {venue: days added}"""
    today = today or time.strftime('%Y-%m-%d', time.gmtime()); done_p = os.path.join(home, 'data', 'record_agg', '_done.json')
    try: done = json.load(open(done_p, encoding='utf-8'))
    except Exception: done = {}
    added = {}
    for v in VENUES:
        d = os.path.join(home, 'data', 'record', v)
        if not os.path.isdir(d): continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith('_book10s.csv.gz'): continue
            day = fn[:10]
            if day >= today or day in (done.get(v) or []): continue
            rows = _day_rows(os.path.join(d, fn))
            od = os.path.join(home, 'data', 'record_agg', v); os.makedirs(od, exist_ok=True); op = os.path.join(od, f'{day[:7]}.csv.gz')
            new = not os.path.exists(op)
            with gzip.open(op, 'at', encoding='utf-8') as f:
                if new: f.write(','.join(COLS) + '\n')
                for m in sorted(rows):
                    o = rows[m]; n = o[5]
                    f.write(f'{m},{o[0] / n:.2f},{o[1] / n:.3f},{o[2] / n:.4f},{o[3] / n:.4f},{o[4] / n:.4f},{n}\n')
            done.setdefault(v, []).append(day); added[v] = added.get(v, 0) + 1
    if added:
        os.makedirs(os.path.dirname(done_p), exist_ok=True); json.dump(done, open(done_p + '.tmp', 'w', encoding='utf-8')); os.replace(done_p + '.tmp', done_p)
    return added


DAILY = ('day', 'rows', 'mid_first', 'mid_last', 'spread_bp', 'bid_d50', 'ask_d50', 'imb50', 'trades', 'volume', 'buy_share', 'high', 'low')


def _trades(path):
    """one closed day's one-second trade bars as (trades, volume, the buyers' share, high, low)"""
    n = 0; v = b = 0.; hi = lo = None
    with gzip.open(path, 'rt', encoding='utf-8') as f:
        hd = f.readline().strip().split(','); ix = {c: hd.index(c) for c in ('h', 'l', 'v', 'buy', 'n') if c in hd}
        for x in f:
            r = x.rstrip('\n').split(',')
            try: h, l, q = float(r[ix['h']]), float(r[ix['l']]), float(r[ix['v']]); b += float(r[ix['buy']] or 0); n += int(float(r[ix['n']] or 0))
            except (ValueError, IndexError, KeyError): continue
            v += q; hi = h if hi is None else max(hi, h); lo = l if lo is None else min(lo, l)
    return n, v, b / v if v > 0 else None, hi, lo


def daily(home, today=None):
    """V0.11 S2D (X5): one permanent line a day and venue (data/record_agg/<venue>/daily.csv) from the day's one-minute rows and its trades,
    written once, before the budget deletes the raw day; returns {venue: days added}"""
    today = today or time.strftime('%Y-%m-%d', time.gmtime()); added = {}
    for v in VENUES:
        d = os.path.join(home, 'data', 'record', v); ad = os.path.join(home, 'data', 'record_agg', v); op = os.path.join(ad, 'daily.csv'); have = set()
        if not os.path.isdir(d): continue
        if os.path.exists(op): have = {x.split(',', 1)[0] for x in open(op, encoding='utf-8')}
        for day in sorted({f[:10] for f in os.listdir(d) if f[:4].isdigit() and f.endswith('.csv.gz')}):
            if day >= today or day in have: continue
            bk = os.path.join(d, f'{day}_book10s.csv.gz'); tr = os.path.join(d, f'{day}_trades1s.csv.gz'); M = _day_rows(bk) if os.path.exists(bk) else {}; r = dict(day=day, rows=len(M))
            if M:
                k = sorted(M); avg = lambda i: sum(M[m][i] / M[m][5] for m in k) / len(k); r.update(mid_first=round(M[k[0]][0] / M[k[0]][5], 2), mid_last=round(M[k[-1]][0] / M[k[-1]][5], 2), spread_bp=round(avg(1), 3), bid_d50=round(avg(2), 4), ask_d50=round(avg(3), 4), imb50=round(avg(4), 4))
            if os.path.exists(tr): n, q, b, hi, lo = _trades(tr); r.update(trades=n, volume=round(q, 6), buy_share=None if b is None else round(b, 4), high=hi, low=lo)
            os.makedirs(ad, exist_ok=True); new = not os.path.exists(op)
            with open(op, 'a', encoding='utf-8') as f:
                if new: f.write(','.join(DAILY) + '\n')
                f.write(','.join('' if r.get(c) is None else str(r[c]) for c in DAILY) + '\n')
            added[v] = added.get(v, 0) + 1
    return added


def done(home, day):
    """V0.11 S2D (X5): every venue that recorded this day has its permanent rows (one minute and daily)"""
    try: D = json.load(open(os.path.join(home, 'data', 'record_agg', '_done.json'), encoding='utf-8'))
    except Exception: D = {}
    for v in VENUES:
        d = os.path.join(home, 'data', 'record', v)
        if not os.path.isdir(d) or not any(f.startswith(day) for f in os.listdir(d)): continue
        if os.path.exists(os.path.join(d, f'{day}_book10s.csv.gz')) and day not in (D.get(v) or []): return False
        try:
            if day not in {x.split(',', 1)[0] for x in open(os.path.join(home, 'data', 'record_agg', v, 'daily.csv'), encoding='utf-8')}: return False
        except OSError: return False
    return True


def health_row(home, book_now, api_health=None, now=None):
    """one hour's line of state/venue_health.jsonl (see the module's text)"""
    now = time.time() if now is None else now; mids = {}; ages = {}
    for v in VENUES:
        b = (book_now or {}).get(v)
        if b and b.get('bid') and b.get('ask'): mids[v] = (float(b['bid']) + float(b['ask'])) / 2; ages[v] = round(now - float(b.get('t') or now), 1)
    gap = lambda a, b: round((mids[a] / mids[b] - 1) * 1e4, 2) if a in mids and b in mids else None
    r = dict(t=round(now), ts=time.strftime('%Y-%m-%d %H:%M', time.gmtime(now)), cex_vs_bitstamp_bp=gap('cex', 'bitstamp'), cex_vs_binance_bp=gap('cex', 'binance'),
             age_s=ages, api={k: (api_health or {}).get(k) for k in ('calls', 'fails', 'consecutive_fails', 'last_error')} if api_health else None)
    try:
        os.makedirs(os.path.join(home, 'state'), exist_ok=True)
        with open(os.path.join(home, 'state', 'venue_health.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(r, ensure_ascii=False, default=str) + '\n')
    except Exception: pass
    return r
