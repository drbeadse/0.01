"""V0.06 (the research, package 3): what happened to the price after each order of the bot, and what an order really cost.

markouts  For every fill (each piece) and every order that ended without a fill (cancelled, expired, rejected), the move of the CEX.IO mid
          after 1 s, 10 s, 1 m, 5 m, 1 h and 1 day, in basis points, signed so that a positive number is good for the order's side (a buy
          after which the price rose). The short horizons come from the recorder's CEX.IO book (sampled every 15 s, so 1 s and 10 s are the
          next sample: marked 'book15s'); the long ones from the engine's one-minute closes. A horizon whose price is not known yet is left
          for the next run; an order is final in markouts.jsonl once its 1-day horizon is known (or after 3 days without data).
report    The week's cost report: orders sent, fill rate, the maker share of the filled dollars, the fee paid per filled dollar, the average
          markout of fills per horizon, the cost of the cancelled orders' missed moves (what a filled order would have made), and the
          assumption V7 is judged with (maker 0.15% + slippage 0.05%) against the measured cost.

Reads <account>/orders_life.jsonl (livebot._life) and data/record/cex/YYYY-MM-DD_book10s.csv.gz. Writes <account>/markouts.jsonl and
<account>/cost_report.json. A record only: nothing here changes an order."""
import gzip, json, os, time

HORIZONS = (('1s', 1), ('10s', 10), ('1m', 60), ('5m', 300), ('1h', 3600), ('1d', 86400))
SHORT = ('1s', '10s')                     # from the book only
ASSUMED = dict(fee=.0015, slip=.0005)     # what the frozen V7 is charged on paper (cex fees in config)


def _jl(path):
    out = []
    try:
        with open(path, encoding='utf-8') as f:
            for x in f:
                x = x.strip()
                if not x: continue
                try: out.append(json.loads(x))
                except Exception: pass
    except Exception: pass
    return out


class Book:
    """the recorder's CEX.IO mids, read a day at a time and kept for the run"""
    def __init__(self, home, venue='cex'):
        self.d = os.path.join(home, 'data', 'record', venue); self.days = {}

    def _day(self, day):
        if day in self.days: return self.days[day]
        T, M = [], []
        p = os.path.join(self.d, f'{day}_book10s.csv.gz')
        try:
            with gzip.open(p, 'rt', encoding='utf-8') as f:
                hd = f.readline().strip().split(',')
                it, ib, ia = hd.index('t'), hd.index('bid'), hd.index('ask')
                for x in f:
                    r = x.rstrip('\n').split(',')
                    try:
                        b, a = float(r[ib]), float(r[ia])
                        if b > 0 and a > 0: T.append(int(float(r[it]))); M.append((b + a) / 2)
                    except Exception: pass
        except Exception: pass
        self.days[day] = (T, M); return self.days[day]

    def at_or_after(self, t, max_wait=60):
        """the first mid sampled at or after t (within max_wait seconds), and its time"""
        import bisect
        for day in sorted({time.strftime('%Y-%m-%d', time.gmtime(t)), time.strftime('%Y-%m-%d', time.gmtime(t + max_wait))}):
            T, M = self._day(day)
            i = bisect.bisect_left(T, int(t))
            if i < len(T) and T[i] - t <= max_wait: return M[i], T[i]
        return None, None


def _signed(side, p0, p1):
    if not p0 or not p1: return None
    r = (p1 / p0 - 1) * 1e4
    return round(r if side == 'buy' else -r, 2)


def events(life):
    """the rows to mark: every fill piece, and every order that ended with nothing filled; each with a key"""
    out = []; sent = {}
    for r in life:
        if r.get('ev') == 'sent': sent[r.get('cid')] = r
    for r in life:
        ev = r.get('ev')
        if ev == 'fill' and r.get('px'):
            out.append(dict(key=f"{r.get('cid')}|{r.get('t')}", kind='fill', cid=r.get('cid'), sleeve=r.get('sleeve'), side=r.get('side'), t=float(r['t']), px=float(r['px']),
                            qty=r.get('qty'), fee_usd=r.get('fee_usd'), maker=r.get('maker'), mid0=(sent.get(r.get('cid')) or {}).get('mid')))
        elif ev == 'final' and r.get('status') in ('cancelled', 'expired', 'rejected') and not float(r.get('filled') or 0):
            s = sent.get(r.get('cid')) or {}
            ref = r.get('price') or s.get('mid')
            if ref: out.append(dict(key=f"{r.get('cid')}|final", kind='unfilled', status=r.get('status'), cid=r.get('cid'), sleeve=r.get('sleeve'), side=r.get('side'), t=float(r['t']),
                                    px=float(ref), qty=r.get('qty'), placed=s.get('t')))
    return out


def mark(ev, book, px_at, now):
    """the markouts of one event that are known now"""
    m = {}; res = {}
    for name, h in HORIZONS:
        t1 = ev['t'] + h
        if t1 > now: continue
        p1 = src = None
        if book is not None:
            p1, tb = book.at_or_after(t1, max_wait=60 if h < 3600 else 900)
            if p1 is not None: src = 'book15s' if name in SHORT else 'book'
        if p1 is None and name not in SHORT and px_at is not None:
            try: p1 = px_at(t1); src = 'minute' if p1 else None
            except Exception: p1 = None
        if p1 is not None: m[name] = _signed(ev['side'], ev['px'], p1); res[name] = src
    return m, res


def run(acct_dir, home, px_at=None, now=None, book=None):
    """mark every event whose horizons came due; returns how many rows were written"""
    now = time.time() if now is None else float(now)
    life = _jl(os.path.join(acct_dir, 'orders_life.jsonl'))
    if not life: return dict(ok=True, written=0, why='אין עדיין רישום פקודות')
    path = os.path.join(acct_dir, 'markouts.jsonl'); done = {r.get('key'): r for r in _jl(path)}
    book = book if book is not None else Book(home); new = []
    for ev in events(life):
        old = done.get(ev['key'])
        if old and old.get('final'): continue
        m, src = mark(ev, book, px_at, now)
        final = '1d' in m or now - ev['t'] > 3 * 86400
        if old and len(old.get('m') or {}) >= len(m) and not final: continue
        new.append(dict(ev, m=m, src=src, final=bool(final), at=round(now)))
    if new:
        keep = {r['key']: r for r in done.values()}
        for r in new: keep[r['key']] = r
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            for r in sorted(keep.values(), key=lambda r: r.get('t') or 0): f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(tmp, path)
    return dict(ok=True, written=len(new))


def report(acct_dir, now=None, days=7):
    """the week's cost report (see the module's text)"""
    now = time.time() if now is None else float(now); t0 = now - days * 86400
    life = [r for r in _jl(os.path.join(acct_dir, 'orders_life.jsonl')) if float(r.get('t') or 0) >= t0]
    mk = [r for r in _jl(os.path.join(acct_dir, 'markouts.jsonl')) if float(r.get('t') or 0) >= t0]
    sent = [r for r in life if r.get('ev') == 'sent']; fills = [r for r in life if r.get('ev') == 'fill']
    finals = [r for r in life if r.get('ev') == 'final']
    filled_cids = {r.get('cid') for r in fills}
    usd = sum(float(r.get('qty') or 0) * float(r.get('px') or 0) for r in fills)
    usd_mk = sum(float(r.get('qty') or 0) * float(r.get('px') or 0) for r in fills if r.get('maker') is True)
    fee = sum(float(r.get('fee_usd') or 0) for r in fills)
    avg = {}
    for name, _ in HORIZONS:
        xs = [r['m'][name] for r in mk if r.get('kind') == 'fill' and (r.get('m') or {}).get(name) is not None]
        ys = [r['m'][name] for r in mk if r.get('kind') == 'unfilled' and (r.get('m') or {}).get(name) is not None]
        avg[name] = dict(fill_bps=round(sum(xs) / len(xs), 2) if xs else None, n_fill=len(xs), unfilled_bps=round(sum(ys) / len(ys), 2) if ys else None, n_unfilled=len(ys))
    # slippage against the mid at the decision: a buy filled above the mid (or a sell below) paid it
    sl = []
    for r in mk:
        if r.get('kind') == 'fill' and r.get('mid0'):
            s = (r['px'] / float(r['mid0']) - 1) * 1e4; sl.append(s if r['side'] == 'buy' else -s)
    rep = dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(now)), days=days, sent=len(sent), orders_filled=len(filled_cids),
               fill_rate=round(len(filled_cids) / len(sent), 3) if sent else None, cancelled=sum(1 for r in finals if r.get('status') in ('cancelled', 'expired')),
               rejected=sum(1 for r in finals if r.get('status') == 'rejected'), filled_usd=round(usd, 2), maker_share=round(usd_mk / usd, 3) if usd else None,
               fee_rate=round(fee / usd, 6) if usd else None, slip_bps=round(sum(sl) / len(sl), 2) if sl else None, markouts=avg,
               assumed=dict(ASSUMED, total=ASSUMED['fee'] + ASSUMED['slip']),
               measured_total=round((fee / usd if usd else 0) + (sum(sl) / len(sl) / 1e4 if sl else 0), 6) if usd else None)
    if rep['measured_total'] is not None: rep['vs_assumed_bps'] = round((rep['assumed']['total'] - rep['measured_total']) * 1e4, 2)
    try:
        tmp = os.path.join(acct_dir, 'cost_report.json.tmp'); json.dump(rep, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, os.path.join(acct_dir, 'cost_report.json'))
    except Exception: pass
    return rep


def text(rep, fee_hidden=False):
    """the report in one Hebrew message (Telegram and the risk page). V0.11 stage 1 (P58, engine_safety.fee_display_min_move): fee_hidden=True
    leaves the fee rates out (the fees stay in the ledger: journal.csv, the fills' cost records, cost_report.json); False = stage 0's text"""
    if not rep or not rep.get('sent'): return 'דוח עלויות שבועי: אין פקודות השבוע.'
    m1 = (rep.get('markouts') or {}).get('1m') or {}; m1h = (rep.get('markouts') or {}).get('1h') or {}
    f = lambda v, s='': '—' if v is None else f'{v}{s}'
    if fee_hidden:
        return (f"דוח עלויות שבועי: {rep['sent']} פקודות, מולאו {f(None if rep.get('fill_rate') is None else round(rep['fill_rate'] * 100), '%')}, "
                f"{f(rep.get('filled_usd'), '$')} בוצעו, maker {f(None if rep.get('maker_share') is None else round(rep['maker_share'] * 100), '%')}, "
                f"החלקה מול המחיר בהחלטה {f(rep.get('slip_bps'), ' נ״ב')}. "
                f"אחרי דקה המחיר זז {f(m1.get('fill_bps'), ' נ״ב')} לטובת המילוי, אחרי שעה {f(m1h.get('fill_bps'), ' נ״ב')}. העמלות בספרים בלבד.")
    return (f"דוח עלויות שבועי: {rep['sent']} פקודות, מולאו {f(None if rep.get('fill_rate') is None else round(rep['fill_rate'] * 100), '%')}, "
            f"{f(rep.get('filled_usd'), '$')} בוצעו, maker {f(None if rep.get('maker_share') is None else round(rep['maker_share'] * 100), '%')}, "
            f"עמלה {f(None if rep.get('fee_rate') is None else round(rep['fee_rate'] * 100, 3), '%')}, החלקה מול המחיר בהחלטה {f(rep.get('slip_bps'), ' נ״ב')}. "
            f"אחרי דקה המחיר זז {f(m1.get('fill_bps'), ' נ״ב')} לטובת המילוי, אחרי שעה {f(m1h.get('fill_bps'), ' נ״ב')}. "
            f"מול ההנחה של V7 (0.20% לצד): {f(rep.get('vs_assumed_bps'), ' נ״ב')} חיסכון לצד.")
