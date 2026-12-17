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
