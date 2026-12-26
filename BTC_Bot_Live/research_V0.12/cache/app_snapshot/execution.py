"""9.9: the execution and cost engine (capabilities ג and ד). Board items: rec 6 (the fee route: maker only, and your fee tier), rec 7 (the
protective cancel, judged on the recordings: F3), rec 35 (the smallest harvest step by the cost: tested as R61, not passed, so the ladder
keeps its rule and the page shows the cost of each step), the map's "liquidity and depth decide the size", "splitting and timing: in parts,
in the hours of liquidity", and "the real cost: fee and slippage measured on every fill".

  fee        what the exchange declares (maker / taker), what the fills really paid, and what each 0.1% less would open (research)
  depth      a pre-trade check: an order larger than a share of the book within 0.1% of the price is split (sizes from the recorder)
  slices     a split plan: parts, and the hours of the most movement and volume (the event clock, R23)
  guard      the protective cancel replayed on 7+ days of second recordings (F3, pre-registered in research_9.9/PREREG_b.md)
The live executor (livebot._place) calls plan_order() only when the account's "exec_split" setting is on (off by default, a checkbox on the
live page), and only for the core sleeve: the order is cut to the first slice and the core sends the rest of its gap on the next cycles.
Stops, harvest lots and swing exits are never cut (a cut stop would leave part of a lot unprotected). It can only make an order smaller,
never larger, and it never changes a target. Everything else here only measures."""
import gzip, io, json, math, os, glob, time
import numpy as np, pandas as pd

DEPTH_SHARE = .25; MIN_SLICE_USD = 12.5; F3 = dict(n=200, t=2.4, lead_drop=.003, lead_s=10, lag_move=.001, replace_s=60, horizon_s=3600)
SWINGS_BY_FEE = [  # research (9.2, the zigzag of the boards): swings a year that would pay the round trip at each fee, threshold 1% / 0.5%
    dict(fee_pct=.25, note='היום: בסף 1% רוב התנודות לא מכסות את העלות'), dict(fee_pct=.15, note='עוד תנודות נפתחות, אבל R49: אף שיטה מ-15 דקות עד 4 שעות לא עברה גם ב-0%'),
    dict(fee_pct=.10, note='בסף 1%: 1,145 תנודות בשנה'), dict(fee_pct=.05, note='בסף 0.5%: 4,062 תנודות בשנה')]


def fee_view(model, harvest_step_pct=None):
    """model: livebot.fee_model() (rate, declared [maker, taker], observed, fills, source)."""
    m = model or {}; dec = m.get('declared') or [None, None]; rate = .0025 if m.get('rate') is None else float(m['rate']); rt = 2 * (rate + .0005)
    out = dict(rate_pct=round(rate * 100, 3), maker_pct=None if dec[0] is None else round(dec[0] * 100, 3), taker_pct=None if dec[1] is None else round(dec[1] * 100, 3),
               observed_pct=None if m.get('observed') is None else round(m['observed'] * 100, 3), fills=m.get('fills'), source=m.get('source'), round_trip_pct=round(rt * 100, 2), by_fee=SWINGS_BY_FEE,
               step_rule=dict(floor_pct=1.0, tested='R61: רצפה של 3% עשתה טוב יותר מ-2022 ופחות ב-0.08% ב-2018-2021: לא עברה, הסולם נשאר כמו שהוא',
                              step_now_pct=harvest_step_pct, covers=None if harvest_step_pct is None else bool(harvest_step_pct / 100 > rt)))
    out['tier_note'] = ('עמלת המייקר שלך נקראת מהבורסה. מדרגה נמוכה יותר (נפח מסחר או בקשה מ-CEX.IO) מוזילה כל עסקה של הליבה והקציר; היא לא פותחת לבד מגמות קטנות (R49).')
    return out


def depth_from_book(book_row, side, band='d10'):
    """BTC available within 0.1% (d10), 0.5% (d50) or 1% (d100) on the side the order takes: asks for a buy, bids for a sell."""
    if not book_row: return None
    k = ('ask_' if side == 'buy' else 'bid_') + band; v = book_row.get(k)
    try: return float(v)
    except Exception: return None


def plan_order(side, usd, price, depth_btc=None, share=DEPTH_SHARE, min_slice=MIN_SLICE_USD):
    """Split an order whose size is above `share` of the depth within 0.1%. Returns slices (usd each, never more than the order)."""
    if usd <= 0 or not price: return [dict(usd=0., why='אין מה לשלוח')]
    if not depth_btc or depth_btc <= 0: return [dict(usd=round(usd, 2), why='אין נתוני עומק: פקודה אחת')]
    cap = depth_btc * price * share
    if usd <= cap: return [dict(usd=round(usd, 2), why=f'קטנה מ-{int(share * 100)}% מהעומק ב-0.1%')]
    n = int(math.ceil(usd / cap)); part = usd / n
    if part < min_slice: n = max(1, int(usd // min_slice)); part = usd / n
    return [dict(usd=round(part, 2), why=f'חלק {i + 1} מ-{n}: העומק ב-0.1% הוא {depth_btc:.4f} BTC') for i in range(n)]


def liquid_hours(clock=None):
    """The hours of the most movement from the event clock (R23): the US cash open 13:00-15:00 UTC on weekdays; the weekend is the quietest."""
    return dict(best='13:00-15:00 UTC בימי חול (פי 1.77 בתנועה השעתית)', worst='שבת וראשון (פי 0.60)', source='R23 (9.2)', clock=clock)


# ---------------- F3: the protective cancel on the recordings
def _read_1s(path):
    try:
        with gzip.open(path, 'rt') as f: d = pd.read_csv(f)
        d = d.dropna(subset=['t', 'c']); d['t'] = d['t'].astype(int); return d.set_index('t')['c'].astype(float)
    except Exception: return None


def recorded_days(rec_dir, lead='binance', lag='cex'):
    a = {os.path.basename(p)[:10] for p in glob.glob(os.path.join(rec_dir, lead, '*_trades1s.csv.gz'))}
    b = {os.path.basename(p)[:10] for p in glob.glob(os.path.join(rec_dir, lag, '*_trades1s.csv.gz'))}
    return sorted(a & b)


def guard_day(lead_s, lag_s, levels=(.005, .01, .02), cfg=F3):
    """One day: every hour, paper buy limits at `levels` below the lag exchange's price, alive for the hour. Without the guard they fill
    when the lag price reaches them; with it they are cancelled when the lead falls lead_drop within lead_s seconds while the lag moved
    less than lag_move, and placed again replace_s later. Per order: the gain one hour after the fill (or 0 when not filled)."""
    ix = lag_s.index.intersection(lead_s.index)
    if len(ix) < 3600: return []
    lag = lag_s.reindex(range(int(ix[0]), int(ix[-1]) + 1)).ffill(); lead = lead_s.reindex(lag.index).ffill(); t0 = int(lag.index[0]); out = []
    L = lag.values; D_ = lead.values; n = len(L)
    drop = np.full(n, False); k = cfg['lead_s']
    if n > k:
        ld = D_[k:] / D_[:-k] - 1; lg = L[k:] / L[:-k] - 1; drop[k:] = (ld <= -cfg['lead_drop']) & (lg > -cfg['lag_move'])
    for h0 in range(0, n - 2 * 3600, 3600):
        p0 = L[h0]
        if not (p0 == p0) or not drop[h0:h0 + 3600].any(): continue          # the guard only matters in an hour with a leading drop
        for lv in levels:
            px = p0 * (1 - lv); hz = cfg['horizon_s']
            # without the guard
            hit = np.flatnonzero(L[h0:h0 + 3600] <= px * (1 - .0005)); g0 = 0.
            if len(hit): j = h0 + int(hit[0]); g0 = L[min(n - 1, j + hz)] / px - 1
            # with the guard
            alive_from = h0; g1 = 0.; guarded = False; j = h0
            while j < h0 + 3600:
                if drop[j] and j >= alive_from: guarded = True; alive_from = j + cfg['replace_s']; j = alive_from; continue
                if j >= alive_from and L[j] <= px * (1 - .0005): g1 = L[min(n - 1, j + hz)] / px - 1; break
                j += 1
            if guarded: out.append(dict(t=t0 + h0, level=lv, without=g0, with_=g1, diff=g1 - g0))
    return out


def guard_test(rec_dir, lead='binance', lag='cex', min_days=7):
    days = recorded_days(rec_dir, lead, lag)
    if len(days) < min_days: return dict(state='אוסף', days=len(days), need=min_days, verdict=f'מחכה ל-{min_days} ימי הקלטה בשתי הבורסות ({len(days)} עכשיו)')
    rows = []
    for d in days[-30:]:
        a = _read_1s(os.path.join(rec_dir, lead, f'{d}_trades1s.csv.gz')); b = _read_1s(os.path.join(rec_dir, lag, f'{d}_trades1s.csv.gz'))
        if a is None or b is None: continue
        rows += guard_day(a, b)
    n = len(rows)
    if not n: return dict(state='אין מקרים', days=len(days), n=0, verdict='לא היו ירידות מובילות שעצרו פקודה')
    x = np.array([r['diff'] for r in rows]); m = float(x.mean()); t = float(m / x.std(ddof=1) * math.sqrt(n)) if n > 2 and x.std(ddof=1) > 0 else None
    verdict = ('עבר' if t is not None and t >= F3['t'] and m > 0 else 'לא עבר') if n >= F3['n'] else f'אוסף: {n} מתוך {F3["n"]} פקודות שנעצרו'
    return dict(state='נבדק', days=len(days), n=n, mean_gain_pct=round(m * 100, 4), t=round(t, 2) if t is not None else None, verdict=verdict, rule=F3)


def view(model=None, harvest_step_pct=None, rec_dir=None, book=None, fill=None, clock=None, journal=None, alt_fees=None):
    out = dict(ok=True, fee=fee_view(model, harvest_step_pct), hours=liquid_hours(clock), fill=fill, depth_rule=dict(share_pct=int(DEPTH_SHARE * 100), min_slice_usd=MIN_SLICE_USD))
    if journal:
        try: out['shortfall'] = shortfall(journal, clock=clock); out['cost_plan'] = cost_plan(journal, ((model or {}).get('maker') or (model or {}).get('rate')) if isinstance(model, dict) else None, alt_fees, clock=clock)
        except Exception as e: out['shortfall'] = dict(error=type(e).__name__)
    if book:
        d = depth_from_book(book, 'buy'); px = book.get('ask') or book.get('mid')
        out['depth_now'] = dict(ask_btc_0_1=d, example_1000=plan_order('buy', 1000., float(px), d) if px and d else None)
    out['guard'] = guard_test(rec_dir) if rec_dir else dict(state='אין הקלטות')
    return out


def _journal_rows(path):
    import csv
    if not path or not os.path.exists(path): return []
    try:
        with open(path, encoding='utf-8') as f: return list(csv.DictReader(f))
    except Exception: return []

def _mid_of(note):
    """The mid price when the order was decided, written by livebot._place into the journal note as 'mid=<price>' (9.9.1).
    9.9.3: 'arr=<price>' (the mid when the chase began) comes first when it is there, so a chase re-priced after the market moved away
    is measured from where it started, not from its last order."""
    ws = str(note or '').split()
    for key in ('arr=', 'mid='):
        for w in ws:
            if w.startswith(key):
                try: return float(w[len(key):])
                except Exception: return None
    return None

def shortfall(journal_path, days=90, clock=None):
    """9.9.1 (the map's "the real cost: fee and slippage measured on every fill"): every fill against the mid price when its order was
    decided (implementation shortfall), plus the fee it paid, by sleeve and by order type. Positive = cost. Orders placed before 9.9.1
    have no decided mid and are counted apart."""
    rows = _journal_rows(journal_path); now = pd.Timestamp(clock() if clock else time.time(), unit='s', tz='UTC'); cut = now - pd.Timedelta(days=days)
    place = {r['cid']: r for r in rows if r.get('kind') == 'place' and r.get('cid')}; g = {}; no_mid = 0; n = 0
    for r in rows:
        if r.get('kind') != 'fill': continue
        try:
            t = pd.Timestamp(r['t']); t = t.tz_localize('UTC') if t.tzinfo is None else t
            if t < cut: continue
            p = place.get(r.get('cid')); mid = _mid_of((p or {}).get('note')); px = float(r['price']); usd = abs(float(r.get('usd') or 0)); fee = float(r.get('fee') or 0)
        except Exception: continue
        n += 1
        if not mid or not p: no_mid += 1; continue
        side = 1 if r.get('side') == 'buy' else -1; slip = side * (px / mid - 1) * 100; fee_pct = fee / usd * 100 if usd else 0.
        k = (r.get('sleeve') or '?', (p.get('note') or '').split(' ')[0] or '?'); x = g.setdefault(k, dict(n=0, usd=0., slip_w=0., fee_w=0.))
        x['n'] += 1; x['usd'] += usd; x['slip_w'] += slip * usd; x['fee_w'] += fee_pct * usd
    out = [dict(sleeve=k[0], type=k[1], fills=v['n'], usd=round(v['usd'], 2), slip_pct=round(v['slip_w'] / v['usd'], 4) if v['usd'] else None,
                fee_pct=round(v['fee_w'] / v['usd'], 4) if v['usd'] else None, total_pct=round((v['slip_w'] + v['fee_w']) / v['usd'], 4) if v['usd'] else None) for k, v in sorted(g.items())]
    tu = sum(v['usd'] for v in g.values())
    # 9.9.3 (N10): chases that ended with a part unfilled (journal kind 'chase_end'): what that part would have cost against the start mid
    ab = []
    for r in rows:
        if r.get('kind') != 'chase_end': continue
        try:
            t = pd.Timestamp(r['t']); t = t.tz_localize('UTC') if t.tzinfo is None else t
            if t >= cut: ab.append(float(r.get('usd') or 0))
        except Exception: continue
    late = 0.
    for r in rows:
        if r.get('kind') == 'fee':
            try: late += float(r.get('fee') or 0)
            except Exception: pass
    return dict(days=days, fills=n, without_mid=no_mid, rows=out, all_pct=round(sum(v['slip_w'] + v['fee_w'] for v in g.values()) / tu, 4) if tu else None,
                unfilled=dict(chases=len(ab), missed_usd=round(sum(ab), 2), missed_pct=round(sum(ab) / tu * 100, 4) if tu else None), late_fees_usd=round(late, 4),
                note='לכל מילוי: המחיר מול האמצע של הספר ברגע שהפקודה הוחלטה (חיובי = עלות), ועוד העמלה. פקודות מלפני 9.9.1 בלי אמצע נספרות בנפרד.')

def cost_plan(journal_path, fee_now=None, alternatives=None, days=365, clock=None):
    """9.9.1 (capability ד, "the cost plan: fee tier, volume and the choice of exchange"): the turnover of the last 30 and 365 days from
    the fills, the fees paid, what each 0.05 points less a side would save at that turnover, the maker share, and the yearly cost at each
    fee the user typed for another exchange (config live.alt_fees: [{name, maker_pct, taker_pct}]; nothing is invented here)."""
    rows = _journal_rows(journal_path); now = pd.Timestamp(clock() if clock else time.time(), unit='s', tz='UTC'); u30 = u365 = f365 = 0.; mk = tk = 0
    place = {r['cid']: r for r in rows if r.get('kind') == 'place' and r.get('cid')}
    for r in rows:
        if r.get('kind') != 'fill': continue
        try:
            t = pd.Timestamp(r['t']); t = t.tz_localize('UTC') if t.tzinfo is None else t; usd = abs(float(r.get('usd') or 0)); fee = float(r.get('fee') or 0)
        except Exception: continue
        age = (now - t).days
        if age <= 365: u365 += usd; f365 += fee; typ = ((place.get(r.get('cid')) or {}).get('note') or '').split(' ')[0].lower(); mk += typ == 'limit'; tk += typ != 'limit'
        if age <= 30: u30 += usd
    span = min(365., max(1., (now - min([pd.Timestamp(r['t']).tz_localize('UTC') if pd.Timestamp(r['t']).tzinfo is None else pd.Timestamp(r['t']) for r in rows if r.get('kind') == 'fill'] or [now])).days or 1.))
    yearly = u365 / span * 365 if span else 0.; paid_pct = f365 / u365 * 100 if u365 else None
    alts = []
    for a in alternatives or []:
        try: alts.append(dict(name=str(a['name'])[:40], maker_pct=float(a['maker_pct']), taker_pct=float(a['taker_pct']), yearly_usd=round(yearly * float(a['maker_pct']) / 100, 2)))
        except Exception: continue
    return dict(turnover_30d_usd=round(u30, 2), turnover_365d_usd=round(u365, 2), turnover_yearly_usd=round(yearly, 2), fees_365d_usd=round(f365, 2), paid_pct=round(paid_pct, 4) if paid_pct else None,
                fee_now=fee_now, maker_share_pct=round(mk / (mk + tk) * 100, 1) if (mk + tk) else None,
                save_per_0_05_usd=round(yearly * .0005, 2), alternatives=alts,
                note='המדרגה של CEX.IO נקבעת לפי הנפח שלך ב-30 יום; הבוט קורא את העמלה מהבורסה ולא ממציא טבלת מדרגות. כדי להשוות בורסה אחרת, כתוב את העמלות שלה בהגדרות (live.alt_fees).')


def leadlag(rec_dir, pairs=(('binance', 'cex'), ('bitstamp', 'cex'), ('binance', 'bitstamp')), max_lag=10, min_days=7, move=.001):
    """9.9.1 (the map's "who leads: which exchange moves first, and by how many seconds"): from the second recordings of both
    exchanges on the same days. For each pair: the correlation of one-second returns at each lag from -max_lag to +max_lag seconds
    (positive lag = the first exchange moves first), the lag with the highest correlation, and of the 10-second moves larger than
    `move` on either side, the share where the first exchange's move came earlier. A verdict only after `min_days` days in common."""
    out = []
    for a, b in pairs:
        days = recorded_days(rec_dir, a, b); cc = np.zeros(2 * max_lag + 1); n = 0; first_a = first_b = 0
        for d in days[-30:]:
            sa = _read_1s(os.path.join(rec_dir, a, f'{d}_trades1s.csv.gz')); sb = _read_1s(os.path.join(rec_dir, b, f'{d}_trades1s.csv.gz'))
            if sa is None or sb is None or len(sa) < 600 or len(sb) < 600: continue
            lo, hi = max(sa.index.min(), sb.index.min()), min(sa.index.max(), sb.index.max())
            if hi - lo < 600: continue
            ix = np.arange(lo, hi + 1); pa = sa.reindex(ix).ffill().values; pb = sb.reindex(ix).ffill().values
            ra = np.diff(np.log(pa)); rb = np.diff(np.log(pb)); ok = np.isfinite(ra) & np.isfinite(rb); ra, rb = np.where(ok, ra, 0.), np.where(ok, rb, 0.)
            for k, L in enumerate(range(-max_lag, max_lag + 1)):
                x, y = (ra[:-L], rb[L:]) if L > 0 else ((ra[-L:], rb[:L]) if L < 0 else (ra, rb))
                if len(x) > 100 and x.std() > 0 and y.std() > 0: cc[k] += float(np.corrcoef(x, y)[0, 1])
            n += 1
            w = 10; ma = pa[w:] / pa[:-w] - 1; mb = pb[w:] / pb[:-w] - 1
            for i in np.where((np.abs(ma) > move) | (np.abs(mb) > move))[0][::w]:
                sg = np.sign(ma[i] if abs(ma[i]) >= abs(mb[i]) else mb[i]); L = (pa[i] + pb[i]) / 2 * (1 + sg * move / 2)      # the same price level for both
                ca = sg * (pa[i:i + w + 1] - L) >= 0; cb = sg * (pb[i:i + w + 1] - L) >= 0
                ta = int(np.argmax(ca)) if ca.any() else w + 1; tb = int(np.argmax(cb)) if cb.any() else w + 1     # no crossing = after the window
                if ta < tb: first_a += 1
                elif tb < ta: first_b += 1
        if not n: out.append(dict(first=a, second=b, days=len(days), ok=False, why='אין ימים משותפים בהקלטות')); continue
        cc /= n; best = int(np.argmax(cc)) - max_lag; tot = first_a + first_b
        out.append(dict(first=a, second=b, days=n, ok=n >= min_days, best_lag_s=best, corr_at_best=round(float(cc.max()), 3), corr_at_0=round(float(cc[max_lag]), 3),
                        leader=a if best > 0 else (b if best < 0 else 'יחד'), moves=tot, first_moved_first_pct=round(first_a / tot * 100, 1) if tot else None,
                        verdict=('פסק דין אחרי ' + str(min_days) + ' ימים' if n < min_days else ('מוביל: ' + (a if best > 0 else b) + f' ב-{abs(best)} שניות' if best else 'זזים יחד, בתוך שנייה'))))
    return dict(pairs=out, note='חיובי = הראשון זז קודם. מתאם של תשואות שנייה בכל השהיה מ-10- עד 10 שניות, ובתנועות של 0.1% ב-10 שניות: מי זז ראשון.')
