#!/usr/bin/env python3
"""V0.11 stage 2, batch S2B (X4 of the rule-enforcement design): the venue-health and counterparty ladder of CEX.IO, with the fee watchdog.

Thresholds are VEN Q5's, fixed from 801 days of the bot's own minutes (2024-09-30..2026-12-09); they are constants here, not tuned. Every gap
is measured against BOTH references with the same sign, as the design (M4, X4) writes it: the CEX.IO mid against Bitstamp (g_bs) and against
Binance in USD (g_bn: Binance x the trailing 24-hour median of the hourly Bitstamp / Binance medians, as refprice computes it). A minute, an
hour or a day without one of the two references is not evaluated by L1a, L1b and L2a: the ladder says so (ref_na), it never passes in silence.
  L1a  stale-gap: CEX.IO's best bid and ask unchanged inside the minute and against the previous minute's close for at least 15 minutes in a
       row, and at some minute of that stale run g_bs and g_bn both at least 40 bp away with the same sign. (On the 801 days this written rule
       gives 11 runs. The design's stated 12 counts the gap to Bitstamp alone and is not met as stated: tests/test_v011_s2b.py D4.)
  L1b  offset: an hour whose median g_bs and median g_bn are both above +50 bp or both below -50 bp; hours closer than 6 h are one episode
  L1c  spread: the hourly median spread above 25 bp for at least 3 hours in a row (6-hour merge)
  L2a  persistent gap: a UTC day whose median g_bs and median g_bn are both above +20 bp or both below -20 bp, or L1b's condition held 6 hours
       in a row
  L2b  withdrawals (keyless get_processing_info, hourly): BTC on 'bitcoin', or every cheap chain of USDC and USDT, not 'enabled' for more than
       6 hours (no maintenance announcements are read: every closure counts)
  L2c  legal pages (the Terms, the Privacy Policy), read once a day. A page holds several separate documents, one per legal entity of the
       venue, each with its own dated "Last update" line: every dated document is followed (by its title and first sentence: several can share a
       title), and a new date, an added or a removed document is said to the owner by its title, with the question whether it is theirs (which one applies to the account is the owner's private
       matter: nothing here knows or assumes it). A sentence about withdrawal-only or a wind-down is an ordinary clause of such pages; only
       one that was not there at the first reading is told, with its words
  L2d  fee drift (the fee watchdog): a fill with feeAmount > 0 or tradingFeeBalanceAmount > 0, measured per {resting, taker} x {weekday,
       weekend} from fills only (get_my_current_fee gives one rate per pair, without that split)
  L3   suspected failure, from measured facts only: L2a and L2b together for 24 hours, or BTC-USD gone from get_pairs_info. The text of a page
       alone is never L3 (a match cannot tell an official notice from a clause): a new sentence is an L2c message that says what to do if it is
       an official notice of suspension or wind-down
Actions (VEN Q5): L1a and L1b are a data-integrity REDUCING of scope 'quote' (risk-adding orders hold; the collar's G_STALE_QUOTE), L1c keeps
marketable orders inside the collar and logs a venue-quality incident, L2 freezes new buys (enforce.venue_freeze, 'shadow') and alerts in
Hebrew with the exit checklist, L3 asks the owner to withdraw and stop. Never: sell on an alarm, withdraw (the Spot API cannot), escalate L1
to L2 by repetition, mark from a stale CEX.IO price. Pure logic here (no network, no clock of its own); the engine's job calls the public
endpoints and hands the answers in."""
import hashlib, html, math, re, time

V = 1
L1A_MIN, L1A_BP = 15, 40.
L1B_BP, MERGE_H = 50., 6
L1C_BP, L1C_H = 25., 3
L2A_DAY_BP, L2A_RUN_H = 20., 6            # both references, the same sign
L2B_H, L3_H = 6., 24.
CHEAP = ('solana', 'polygon', 'base', 'arbitrum', 'avalanche', 'avalanche-c', 'avaxc', 'arbitrum-one')
HE = dict(l1a='L1a: המחיר של CEX.IO ישן 15 דקות ויותר עם פער של 40 נ״ב ויותר מול שתי זירות הייחוס, לאותו כיוון', l1b='L1b: שעה שלמה עם פער חציוני של יותר מ-50 נ״ב מול שתי זירות הייחוס',
          l1c='L1c: מרווח חציוני של יותר מ-25 נ״ב שלוש שעות ברצף', l2a='L2a: פער מתמשך מול שתי זירות הייחוס (חציון יומי מעבר ל-20 נ״ב, או 50 נ״ב שש שעות ברצף)',
          l2b='L2b: משיכת ביטקוין, או כל רשתות ה-USDC וה-USDT הזולות, סגורות יותר מ-6 שעות', l2c='L2c: מסמך משפטי של הזירה השתנה, או שנוסף בו משפט על משיכה בלבד / סגירה',
          l2d='L2d: עמלה נמדדה במילוי (העמלה של 0% בוטלה או השתנתה)', l3='L3: חשד לכשל של הזירה',
          na='סולם הזירה: אין מחיר טרי משתי זירות הייחוס (Bitstamp ו-Binance), ולכן L1a, L1b ו-L2a לא נבדקים (לא רלוונטי, לא עובר בשקט)')
CHECKLIST = ('רשימת היציאה (לא מבוצעת לבד: ה-API לא יכול למשוך): 1) אל תפקיד עוד. 2) ביטקוין: משיכה לכתובת שלך שאושרה מראש (עמלה 0.000075 BTC, מינימום 0.00015). '
             '3) דולרים: המרה ל-USDC או USDT (מינימום 15) ומשיכה ברשת Solana או Polygon (עמלה 1$). 4) עקוב אחרי ההודעות של הזירה כל יום.')


def fresh():
    return dict(v=V, prev=None, run=None, hours=[], hr=None, h=None, hot_last=None, ep=dict(l1a=0, l1b=0, l1c=0, l2a=0, l2a6=0), c_run=0, c_hr=None, c_last=None,
                b_run=0, b_hr=None, b_last=None, day=None, dg=[], dn=[], days=[], flags=dict(l1a=False, l1b=False, l1c=False, l2a=False), since={}, log=[], l1a_dates=[], ref_na=None)


def valid(L): return isinstance(L, dict) and L.get('v') == V and isinstance(L.get('flags'), dict) and isinstance(L.get('ep'), dict)


def _med(a):
    a = sorted(x for x in a if x is not None and math.isfinite(x))
    if not a: return None
    n = len(a); return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2.


def _adj(L, hr):
    v = [h[1] for h in L['hours'] if hr - 24 <= h[0] < hr and h[1] is not None]
    return _med(v) if len(v) >= 6 else None


def same_side(a, b):
    """how far CEX.IO is from both references on the same side (X4: 'against both references, the same sign'): the smaller of the two distances;
    None when one of them is missing or they disagree on the side"""
    if a is None or b is None or (a > 0) != (b > 0): return None
    return min(abs(a), abs(b))


def _note(L, ev, t, **k):
    L['log'].append(dict(ev=ev, t=int(t), **k)); del L['log'][:-60]


def _close_hour(L, hr_new):
    """the hour L['hr'] ended: its medians, L1b / L1c / L2a's 6-hour run, and the hours with no minute in between (they break a run)"""
    h = L['h'] or {}; hr = L['hr']
    gb = _med(h.get('g') or []); gn = _med(h.get('gn') or []); sp = _med(h.get('sp') or [])
    L['ref_na'] = bool(gb is None or gn is None)          # an hour without one of the two references: L1a, L1b and L2a were not evaluated in it
    L['hours'].append([hr, _med(h.get('ratio') or []), gb, gn, sp]); del L['hours'][:-48]
    t_end = (hr + 1) * 3600
    hot = gb is not None and gn is not None and ((gb > L1B_BP and gn > L1B_BP) or (gb < -L1B_BP and gn < -L1B_BP))
    if hot:
        if L['hot_last'] is None or hr - L['hot_last'] > MERGE_H: L['ep']['l1b'] += 1; _note(L, 'l1b', t_end, g_bs=round(gb, 1), g_bn=round(gn, 1))
        L['hot_last'] = hr
    L['flags']['l1b'] = bool(hot)
    wide = sp is not None and sp > L1C_BP
    L['c_run'] = (L['c_run'] + 1 if (wide and L['c_hr'] == hr - 1) else (1 if wide else 0)); L['c_hr'] = hr
    if L['c_run'] >= L1C_H:
        if L['c_last'] is None or hr - L['c_last'] > MERGE_H: L['ep']['l1c'] += 1; _note(L, 'l1c', t_end, spread_bp=round(sp, 1), hours=L['c_run'])
        L['c_last'] = hr
    L['flags']['l1c'] = L['c_run'] >= L1C_H
    L['b_run'] = (L['b_run'] + 1 if (hot and L['b_hr'] == hr - 1) else (1 if hot else 0)); L['b_hr'] = hr
    run6 = L['b_run'] >= L2A_RUN_H
    if run6:
        if L['b_last'] is None or hr - L['b_last'] > MERGE_H: L['ep']['l2a6'] += 1; _note(L, 'l2a6', t_end, hours=L['b_run'])
        L['b_last'] = hr
    L['flags']['l2a_run'] = run6
    L['flags']['l2a'] = bool(run6 or L['flags'].get('l2a_day'))
    L['hr'] = hr_new; L['h'] = dict(g=[], gn=[], sp=[], ratio=[])


def _close_day(L, day_new):
    d = L['day']; m = _med(L['dg']); mn = _med(L.get('dn') or [])
    L['days'].append([d, None if m is None else round(m, 2), None if mn is None else round(mn, 2)]); del L['days'][:-14]
    bad = m is not None and mn is not None and ((m > L2A_DAY_BP and mn > L2A_DAY_BP) or (m < -L2A_DAY_BP and mn < -L2A_DAY_BP))          # X4: both references, the same sign
    if bad: L['ep']['l2a'] += 1; _note(L, 'l2a_day', (d + 1) * 86400, median_bp=round(m, 2), median_bn_bp=round(mn, 2))
    L['flags']['l2a_day'] = bool(bad)
    L['flags']['l2a'] = bool(bad or L['flags'].get('l2a_run'))
    L['day'] = day_new; L['dg'] = []; L['dn'] = []


def on_minute(L, row):
    """one completed minute (refprice row: em, bo, bh, bl, bc, ao, ah, al, ac, bs, bn). Returns the flags now."""
    em = int(row['em']); bc = row['bc']; ac = row['ac']
    hr = em // 60; day = em // 1440
    if L['hr'] is None: L['hr'] = hr; L['h'] = dict(g=[], gn=[], sp=[], ratio=[])
    elif hr != L['hr']:
        _close_hour(L, hr)
    if L['day'] is None: L['day'] = day
    elif day != L['day']: _close_day(L, day)
    bs = row.get('bs'); bn = row.get('bn')
    mid = (bc + ac) / 2.
    g = (mid / bs - 1.) * 1e4 if bs else None
    k = _adj(L, hr)
    gn = (mid / (bn * k) - 1.) * 1e4 if (bn and k) else None
    H = L['h']
    if g is not None: H['g'].append(g); L['dg'].append(round(g, 2))
    if gn is not None: H['gn'].append(gn); L.setdefault('dn', []).append(round(gn, 2))
    if mid > 0: H['sp'].append((ac - bc) / mid * 1e4)          # a crossed minute counts with its negative spread, as the note's check counted it
    if bs and bn: H['ratio'].append(bs / bn)
    # L1a: the stale run (flat inside the minute and equal to the previous minute's close, minutes in a row)
    p = L['prev']
    flat = row['bo'] == row['bh'] == row['bl'] == bc and row['ao'] == row['ah'] == row['al'] == ac
    stale = bool(flat and p is not None and p[0] == em - 1 and p[1] == bc and p[2] == ac)
    R = L['run']
    if stale:
        if R is None or R['end'] != em - 1: R = L['run'] = dict(start=em, end=em, n=0, mg=None, on=False)
        R['end'] = em; R['n'] += 1
        mg = same_side(g, gn)                              # M4: against both references with the same sign (the smaller of the two distances)
        if mg is not None: R['mg'] = mg if R['mg'] is None else max(R['mg'], mg)
        if not R['on'] and R['n'] >= L1A_MIN and R['mg'] is not None and R['mg'] >= L1A_BP:
            R['on'] = True; L['ep']['l1a'] += 1; L['l1a_dates'].append(R['start'] * 60); del L['l1a_dates'][:-30]
            _note(L, 'l1a', (em + 1) * 60, minutes=R['n'], gap_bp=round(R['mg'], 1))
    else: L['run'] = None
    L['flags']['l1a'] = bool(L['run'] and L['run']['on'])
    L['stale_min'] = L['run']['n'] if L['run'] else 0
    L['prev'] = (em, bc, ac)
    L['last_g'] = None if g is None else round(g, 2); L['last_gn'] = None if gn is None else round(gn, 2)
    return L['flags']


def flush(L, em_end):
    """the hour and the day that ended by em_end (a replay's end): their medians are counted"""
    if L['hr'] is not None and em_end // 60 != L['hr']: _close_hour(L, em_end // 60)
    if L['day'] is not None and em_end // 1440 != L['day']: _close_day(L, em_end // 1440)


def counts(L):
    """the episode counts of a replay: L1a runs, L1b, L1c, L2a (the days beyond +-20 bp plus the 6-hour runs)"""
    e = L['ep']; return dict(l1a=e['l1a'], l1b=e['l1b'], l1c=e['l1c'], l2a=e['l2a'] + e['l2a6'], l2a_day=e['l2a'], l2a_run=e['l2a6'])


def counts_vec(em, bo, bh, bl, bc, ao, ah, al, ac, bs, bn):
    """the same counts computed over whole arrays (numpy): the reference the online ladder is tested against. Arrays on a full minute grid (NaN
    where a source has no minute). Every gap against both references with the same sign, as the design writes it; l1a_one_ref is a side figure:
    the count of the one-reference reading (the gap to Bitstamp alone) behind the design's stated 12."""
    import numpy as np, warnings
    warnings.simplefilter('ignore', RuntimeWarning)
    n = len(em); nh = n // 60
    mid = (bc + ac) / 2.; g = (mid / bs - 1) * 1e4; spr = (ac - bc) / mid * 1e4
    rh = np.nanmedian((bs / bn)[:nh * 60].reshape(nh, 60), axis=1)
    rr = np.full(nh, np.nan)
    for i in range(nh):
        w = rh[max(0, i - 24):i]; w = w[np.isfinite(w)]
        if len(w) >= 6: rr[i] = np.median(w)
    gn = np.full(n, np.nan); gn[:nh * 60] = (mid[:nh * 60] / (bn[:nh * 60] * np.repeat(rr, 60)) - 1) * 1e4
    Hg = np.nanmedian(g[:nh * 60].reshape(nh, 60), axis=1); Hn = np.nanmedian(gn[:nh * 60].reshape(nh, 60), axis=1); Hs = np.nanmedian(spr[:nh * 60].reshape(nh, 60), axis=1)
    near = np.where(np.isfinite(g) & np.isfinite(gn) & ((g > 0) == (gn > 0)), np.minimum(np.abs(g), np.abs(gn)), -1.)          # same_side(), minute by minute

    def episodes(cond, merge_h=MERGE_H):
        idx = np.where(np.nan_to_num(cond, nan=0).astype(bool))[0]; eps = []
        for i in idx:
            if eps and i - eps[-1][1] <= merge_h: eps[-1][1] = i
            else: eps.append([i, i])
        return eps

    def consec(cond, k):
        c = np.nan_to_num(cond, nan=0).astype(int); run = np.zeros(len(c), int)
        for i in range(len(c)): run[i] = run[i - 1] + 1 if (c[i] and i) else c[i]
        return run >= k
    both = ((Hg > L1B_BP) & (Hn > L1B_BP)) | ((Hg < -L1B_BP) & (Hn < -L1B_BP))
    nd = n // 1440; D = np.nanmedian(g[:nd * 1440].reshape(nd, 1440), axis=1); Dn = np.nanmedian(gn[:nd * 1440].reshape(nd, 1440), axis=1)
    day = ((D > L2A_DAY_BP) & (Dn > L2A_DAY_BP)) | ((D < -L2A_DAY_BP) & (Dn < -L2A_DAY_BP))
    flat = (bo == bh) & (bh == bl) & (bl == bc) & (ao == ah) & (ah == al) & (al == ac)
    prev_same = np.r_[False, (bc[1:] == bc[:-1]) & (ac[1:] == ac[:-1])]
    st = flat & prev_same & np.isfinite(bc) & np.isfinite(ac)
    runs = []; i = 0
    while i < n:
        if st[i]:
            j = i
            while j + 1 < n and st[j + 1]: j += 1
            runs.append((i, j)); i = j + 1
        else: i += 1
    long_ = [(a, b) for a, b in runs if b - a + 1 >= L1A_MIN]
    l1a = [a for a, b in long_ if near[a:b + 1].max() >= L1A_BP]
    one = [a for a, b in long_ if np.isfinite(g[a:b + 1]).any() and np.nanmax(np.abs(g[a:b + 1])) >= L1A_BP]
    return dict(l1a=len(l1a), l1b=len(episodes(both)), l1c=len(episodes(consec(Hs > L1C_BP, L1C_H))), l2a=int(day.sum()) + len(episodes(consec(both, L2A_RUN_H))),
                l1a_dates=[int(em[a]) * 60 for a in l1a], l1a_one_ref=len(one), max_daily_median_bp=round(float(np.nanmax(np.abs(D))), 2), stale_share=round(float(st.mean()), 4))


# ---------------------------------------------------------------- L2b, L2c, L3 (the engine's keyless job hands the answers in)
def processing(resp):
    """{(currency, chain): withdrawal status} of BTC and the USD stablecoins from get_processing_info's answer (dict data -> currency -> blockchains)"""
    d = resp.get('data', resp) if isinstance(resp, dict) else None
    out = {}
    if not isinstance(d, dict): return out
    for cur in ('BTC', 'USDC', 'USDT'):
        bc_ = ((d.get(cur) or {}).get('blockchains') or {}) if isinstance(d.get(cur), dict) else {}
        for ch, x in (bc_.items() if isinstance(bc_, dict) else ()):
            if isinstance(x, dict): out[(cur, str(ch).lower())] = str(x.get('withdrawal') or '').lower()
    return out


def l2b_closed(st):
    """why the exit routes are closed now, or None: BTC on bitcoin not 'enabled', or no cheap chain of USDC or USDT 'enabled'"""
    if not st: return 'לא נקרא'
    why = []
    if st.get(('BTC', 'bitcoin')) != 'enabled': why.append('BTC/bitcoin')
    cheap = [v for (c, ch), v in st.items() if c in ('USDC', 'USDT') and ch in CHEAP]
    if not any(v == 'enabled' for v in cheap): why.append('USDC/USDT (רשתות זולות)')
    return ', '.join(why) or None


def l2b_step(W, resp, now):
    """W: the job's state. A failed read (resp None) changes nothing but is counted; L2b once the closure held more than 6 hours"""
    if resp is None: W['l2b_fail'] = int(W.get('l2b_fail') or 0) + 1; return W.get('l2b', False)
    st = processing(resp)
    if not st: W['l2b_fail'] = int(W.get('l2b_fail') or 0) + 1; return W.get('l2b', False)
    why = l2b_closed(st); W['l2b_fail'] = 0; W['l2b_why'] = why; W['l2b_t'] = float(now)
    if why is None: W['l2b_since'] = None; W['l2b'] = False
    else:
        W['l2b_since'] = W.get('l2b_since') or float(now)
        W['l2b'] = float(now) - float(W['l2b_since']) > L2B_H * 3600
    return W['l2b']


# L2c reads what a visitor of a legal page sees. The page carries every document three times (its visible text and two copies inside scripts), so
# scripts are dropped and each paragraph is one line. A document starts with its title line and then its own dated line: "Last update: <date>".
LAST_RE = re.compile(r'^last\s+updated?\s*[:\-\u2013\u2014]?\s*(.{6,40})$', re.I)
NOTICE_RE = re.compile(r'withdrawal[- ]only|wind[- ]down|winding down|cease (?:all )?operations|suspend(?:ed|s)? all (?:trading|services)', re.I)
_DROP = re.compile(r'<!--.*?-->|<(script|style|noscript|template)\b.*?</\1\s*>', re.S | re.I)
_BLOCK = re.compile(r'<(?:/?(?:p|div|br|hr|h[1-6]|li|ul|ol|tr|td|th|table|section|article|header|footer|main|nav|aside|button|summary|details|dl|dt|dd|blockquote|title)\b)[^>]*>', re.I)
_MONTHS = {m: i + 1 for i, m in enumerate(('jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'))}
LEGAL_V = 2; NOTICES_MAX = 3000


def page_lines(text):
    """the visible paragraphs of a page, one a line (a page with no tags: its own lines)"""
    t = str(text or '')
    if re.search(r'<(?:html|body|div|p|br)\b', t, re.I):
        t = _DROP.sub(' ', t); t = _BLOCK.sub('\n', re.sub(r'\s+', ' ', t)); t = re.sub(r'<[^>]*>', '', t)
    t = html.unescape(t).replace('\xa0', ' ')
    return [x for x in (re.sub(r'\s+', ' ', y).strip() for y in t.split('\n')) if x]


def date_of(s):
    """an ISO date when the text is a date and nothing else ('March 4, 2026', '3rd of February, 2025', '2026-05-10'), else None"""
    x = re.sub(r'(\d)(?:st|nd|rd|th)\b', r'\1', str(s or '').lower()); x = re.sub(r'\s+', ' ', re.sub(r'\bof\b|[,.]', ' ', x)).strip()
    m = re.fullmatch(r'(\d{4})-(\d{1,2})-(\d{1,2})', x)
    if m: y, mo, d = (int(z) for z in m.groups())
    else:
        m = re.fullmatch(r'(\d{1,2}) ([a-z]{3,9}) (\d{4})', x); n = re.fullmatch(r'([a-z]{3,9}) (\d{1,2}) (\d{4})', x)
        if m: d, mo, y = int(m.group(1)), _MONTHS.get(m.group(2)[:3]), int(m.group(3))
        elif n: d, mo, y = int(n.group(2)), _MONTHS.get(n.group(1)[:3]), int(n.group(3))
        else: return None
    if not mo or not (1 <= mo <= 12 and 1 <= d <= 31 and 2000 <= y <= 2100): return None
    return f'{y:04d}-{mo:02d}-{d:02d}'


def legal_docs(text):
    """the dated documents of a legal page, in their order: [dict(key, title, date, intro)]. A document is a line that is "Last update" and a date
    and nothing else (a sentence that speaks of the "Last updated" date is prose); its title is the line before it, intro the first full
    sentence after it (it tells two documents of the same title apart, for the owner), searched only up to the title of the next document (last checks:
    a document without a long line took the first sentence of its neighbour). key = the title and its number among the same titles."""
    L = page_lines(text); out = []; n = {}; at = [(i, date_of(m.group(1))) for i, x in enumerate(L) for m in (LAST_RE.match(x),) if m]; at = [z for z in at if z[1] is not None]
    for k, (i, d) in enumerate(at):
        ttl = (L[i - 1] if i else '')[:90]; n[ttl] = n.get(ttl, 0) + 1; nx = L[i + 1:min([i + 13] + [j - 1 for j, _ in at[k + 1:k + 2]])]
        out.append(dict(key=f'{ttl}#{n[ttl]}', title=ttl, date=d, intro=next((y for y in nx if len(y) >= 60), nx[0] if nx else '')[:110]))
    return out


def notices(text):
    """the sentences of a page that speak of withdrawal-only, a wind-down or a suspension: {fingerprint: the sentence}. Such words are ordinary
    clauses of a legal page: only a sentence that was not there before says something (l2c_step)"""
    out = {}
    for x in page_lines(text):
        if not NOTICE_RE.search(x): continue
        for s in re.split(r'(?<=[.;!?])\s+', x):
            if NOTICE_RE.search(s): out[hashlib.sha1(re.sub(r'\W+', ' ', s.lower()).strip().encode('utf-8')).hexdigest()[:12]] = s[:400]
    return out


def _align(O, N):
    """documents nobody can tell apart by their words (the same title and first sentence, or none left to compare), old O against new N, by order: the
    ones whose date is still there are the same documents (the longest run of equal dates in both orders); between them, as many old as new are
    each other's update. Returns (pairs, only old, only new, clear): clear False when that is a guess (some left on both sides that do not sit
    at the same places)"""
    n, m = len(O), len(N); T = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1): T[i][j] = T[i + 1][j + 1] + 1 if O[i].get('date') == N[j].get('date') else max(T[i + 1][j], T[i][j + 1])
    i = j = 0; pairs = []; go = []; gn = []; a = []; b = []; clear = True

    def close():
        nonlocal clear
        if len(go) == len(gn): pairs.extend(zip(go, gn))
        else: a.extend(go); b.extend(gn); clear = clear and not (go and gn)
        go.clear(); gn.clear()
    while i < n or j < m:
        if i < n and j < m and O[i].get('date') == N[j].get('date') and T[i][j] == T[i + 1][j + 1] + 1: close(); pairs.append((O[i], N[j])); i += 1; j += 1
        elif j >= m or (i < n and T[i + 1][j] >= T[i][j + 1]): go.append(O[i]); i += 1
        else: gn.append(N[j]); j += 1
    close()
    return pairs, a, b, clear and not (a and b)


def match_docs(old, cur):
    """V0.11 S2B second fix round: which document of the last reading is which of this one. old, cur: {key: dict(title, date, intro)}, the key the title
    and its number on the page. Matched by title and first sentence, then by order among equals (_align: which of them is still there). A new date is
    claimed only of a document whose title and first sentence are the same on both sides and are its alone there (the last fix round after the third check: when both
    the first sentence and the date changed it may be another document, also when its title is alone on the page). Until this round the number on the page decided, so one document added or removed in
    the middle of a page whose documents share a title made every later one 'updated', some of them back to an older date. Returns (pairs [(old,
    new)], only old, only new, unclear [dict(title, was, now)]): unclear names a title whose documents cannot be told apart this time."""
    def by(D):
        out = {}
        for k, x in sorted(D.items(), key=lambda z: (str(z[1].get('title') or ''), int(z[0].rsplit('#', 1)[-1]) if z[0].rsplit('#', 1)[-1].isdigit() else 0)): out.setdefault(str(x.get('title') or ''), []).append(x)
        return out
    A, B = by(old), by(cur); pairs = []; gone = []; new = []; unclear = []
    for ttl in list(dict.fromkeys([str(x.get('title') or '') for x in list(old.values()) + list(cur.values())])):
        O, N = A.get(ttl) or [], B.get(ttl) or []; o_, n_ = [], []; bad = False
        both = {str(x.get('intro') or '') for x in O} & {str(x.get('intro') or '') for x in N}
        for t in dict.fromkeys(str(x.get('intro') or '') for x in O + N):
            Ot, Nt = [x for x in O if str(x.get('intro') or '') == t], [x for x in N if str(x.get('intro') or '') == t]
            if t not in both: o_ += Ot; n_ += Nt; continue
            p, a, b, ok = _align(Ot, Nt)
            # third fix round: among documents with the same title and the same first sentence a new date on one is no more an update than one removed and one added
            if ok and (len(Ot) == len(Nt) == 1 or all(x.get('date') == y.get('date') for x, y in p)): pairs += p; gone += a; new += b
            else: bad = True
        # the ones whose first sentence is on one side only: one removed and one added look the same as one rewritten, also when the title has only one
        # document: no date is claimed, the title is said to be unclear (a new first sentence under the same date says nothing)
        if o_ and n_:
            p, a, b, _ = _align(o_, n_); bad = bad or bool(a or b) or any(x.get('date') != y.get('date') for x, y in p)
        else: gone += o_; new += n_
        if bad: unclear.append(dict(title=ttl, was=len(O), now=len(N)))
    return pairs, gone, new, unclear


def l2c_step(W, name, text, now):
    """one reading of a legal page (name). The first reading that shows a dated document is the baseline and says nothing. After it: a document
    whose date changed, a document added or removed (match_docs says which is which; unclear: a title whose documents cannot be told apart this
    time, said without a date), and a notice sentence that was not there before. Returns dict(page, changed, added, removed, unclear, notices) or None. A page that could not be read, or that shows no dated document, changes nothing and is counted (fail): 'not read' is
    said to be so, it never passes as 'no change'."""
    P = W.setdefault('legal', {}).setdefault(name, {})
    docs = legal_docs(text) if text else []
    if not docs: P['fail'] = int(P.get('fail') or 0) + 1; return None
    cur = {x['key']: x for x in docs}; nt = notices(text); old = P.get('docs') if P.get('v') == LEGAL_V else None; seen = set(P.get('notices') or ()) if old is not None else None
    P.update(v=LEGAL_V, fail=0, t=float(now), docs={k: dict(title=x['title'], date=x['date'], intro=x['intro']) for k, x in cur.items()}, notices=sorted((seen or set()) | set(nt))[:NOTICES_MAX])
    if old is None: P['since'] = float(now); P.pop('chg', None); return None
    pub = lambda x, **k: dict(title=x.get('title'), intro=x.get('intro'), **k)
    pr, gone, new, unc = match_docs(old, cur)
    ch = dict(page=name, changed=[pub(x, old=o.get('date'), new=x['date']) for o, x in pr if o.get('date') != x['date']],
              added=[pub(x, new=x['date']) for x in new], removed=[pub(x, old=x.get('date')) for x in gone], unclear=unc,
              notices=[s for h, s in nt.items() if h not in seen])
    if any(ch[k] for k in ('changed', 'added', 'removed', 'unclear', 'notices')): P['chg'] = float(now); return ch          # chg: L2c is on until the next reading without a change
    P.pop('chg', None); return None


def l2c_na(W):
    """the legal pages that were not read at the last try (n/a: L2c says nothing about them)"""
    return sorted(k for k, P in (W.get('legal') or {}).items() if int(P.get('fail') or 0) > 0 or P.get('v') != LEGAL_V)


def view(W, now, stale_h=3.):
    """V0.11 S2B second fix round, for the control page's line of the ladder: what the engine's hourly watch knows: on [dict(k, why)] (L2b, L2c, L3 that are on
    now), na [dict(k, t)] (what the last try could not read, with the time of its last good reading, None = never), t the watch's last run and
    ran: it ran within stale_h hours (False = L2b, L2c and L3 are not checked: that is no 'OK')."""
    W = W if isinstance(W, dict) else {}; t = (W.get('last') or {}).get('t'); L = W.get('legal') or {}
    on = [dict(k=k.upper()[:1] + k[1:], why=W.get(k + '_why')) for k in ('l2b', 'l3') if W.get(k)] + [dict(k='L2c', why=n, t=P.get('chg')) for n, P in sorted(L.items()) if isinstance(P, dict) and P.get('chg')]
    na = [dict(k=k, t=W.get(f + '_t')) for k, f in (('L2b', 'l2b'), ('L3', 'pairs')) if int(W.get(f + '_fail') or 0) > 0] + [dict(k='L2c', page=n, t=(L.get(n) or {}).get('t')) for n in l2c_na(W)]
    return dict(t=t, ran=t is not None and float(now) - float(t) <= stale_h * 3600, on=sorted(on, key=lambda x: x['k']), na=na)


def l2c_text(ch, url=''):
    """what the owner is told of a change (Hebrew): which documents of the page changed, by their own titles, and the question whether one of them is
    theirs. The bot does not know which document applies to the account and does not say one."""
    nm = lambda x: f"«{x.get('title') or 'ללא כותרת'}»" + (f" ({x['intro'][:70]}…)" if x.get('intro') else '')
    P = [f"{nm(x)}: עודכן, {x.get('old')} ← {x.get('new')}" for x in ch.get('changed') or []] + [f"{nm(x)}: מסמך חדש ({x.get('new')})" for x in ch.get('added') or []] \
        + [f"{nm(x)}: הוסר מהעמוד" for x in ch.get('removed') or []] \
        + [f"{nm(x)}: " + ('המסמך בכותרת הזו השתנה, גם המשפט הראשון שלו וגם התאריך; אי אפשר לדעת אם הוא עודכן או הוחלף במסמך אחר' if x.get('was') == x.get('now') == 1
                              else 'מסמכים בכותרת הזו השתנו או החליפו מקום' + (f" (היו {x['was']}, עכשיו {x['now']})" if x.get('was') != x.get('now') else '') + '; אי אפשר לדעת אילו מהם') for x in ch.get('unclear') or []]
    out = ''
    if P: out = 'בעמוד של הזירה' + (f' ({url})' if url else '') + ': ' + ' · '.join(P[:8]) + ('' if len(P) <= 8 else f' · ועוד {len(P) - 8}') + \
        '. בעמוד כמה מסמכים נפרדים, אחד לכל ישות של הזירה: בדוק אם אחד מאלה הוא המסמך שחל על החשבון שלך. אם כן, קרא מה השתנה; אם לא, אין מה לעשות.'
    if ch.get('notices'):
        out += (' ' if out else '') + 'משפט שלא היה קודם בעמוד' + (f' ({url})' if url and not P else '') + ', על משיכה בלבד או סגירה: ' + ' · '.join(f'"{s[:220]}"' for s in ch['notices'][:3]) + \
            '. משפט כזה הוא לרוב סעיף רגיל. קרא אותו: רק אם זו הודעה רשמית של הזירה על השעיה או סגירה שחלה עליך, הפסק לסחור ומשוך הכול. ' + CHECKLIST
    return out


def l3_step(W, l2a, l2b, pairs, now):
    """L3, from measured facts only: L2a and L2b together for 24 hours, or BTC-USD gone from get_pairs_info (pairs: the set of pair names, None when
    the read failed: that changes nothing and is counted, as in l2b_step: the last answer stands until the next one). It clears when they do."""
    if pairs is None: W['pairs_fail'] = int(W.get('pairs_fail') or 0) + 1
    else: W.update(pairs_fail=0, pairs_t=float(now), pair_gone=len(pairs) > 10 and 'BTC-USD' not in pairs)
    both = bool(l2a and l2b)
    W['l3_both_since'] = (W.get('l3_both_since') or float(now)) if both else None
    why = []
    if both and float(now) - float(W['l3_both_since']) >= L3_H * 3600: why.append('L2a + L2b יממה')
    if W.get('pair_gone'): why.append('BTC-USD לא ברשימת הצמדים')
    W['l3'] = bool(why); W['l3_why'] = ', '.join(why) or None
    return W['l3']


# ---------------------------------------------------------------- L2d: the fee watchdog (fills only)
def fee_cell(rest, t):
    """the measured-fee cell of a fill: resting (maker) or taker, weekday or weekend (UTC)"""
    wd = time.gmtime(float(t)).tm_wday
    return ('rest' if rest else 'taker') + '|' + ('weekend' if wd >= 5 else 'weekday')


def fee_fill(F, fee_raw, fee_usd, notional, rest, t):
    """one fill seen by the executor: F (the watchdog's state) counts it in its cell; returns the reason when the measured fee is above 0 (L2d), else
    None. feeAmount > 0 or tradingFeeBalanceAmount > 0 in the fill's own fee fields (as the exchange sent them) is enough (a promotional balance
    paying the fee is a fee too); a fill with no fee fields (the paper venue) is counted and measures nothing."""
    raw = fee_raw if isinstance(fee_raw, dict) else {}
    def num(k):
        try: return float(raw.get(k) or 0.)
        except Exception: return 0.
    fa, tb = num('feeAmount'), num('tradingFeeBalanceAmount')
    c = fee_cell(rest, t); C = F.setdefault('cells', {}).setdefault(c, dict(n=0, fee=0., usd=0.))
    C['n'] += 1; C['fee'] = round(C['fee'] + max(float(fee_usd or 0.), 0.), 8); C['usd'] = round(C['usd'] + max(float(notional or 0.), 0.), 4)
    if not raw: return None                  # no fee fields from the exchange (the paper venue's modelled fee): nothing was measured
    why = []
    if fa > 0: why.append(f'feeAmount {fa:g}')
    if tb > 0: why.append(f'tradingFeeBalanceAmount {tb:g}')
    if why: F['last'] = dict(t=int(t), cell=c, why=', '.join(why))
    return ', '.join(why) or None


def fee_rates(F):
    """the measured effective rate per cell (fee / notional), for the page"""
    return {k: (round(v['fee'] / v['usd'], 6) if v.get('usd') else None) for k, v in (F.get('cells') or {}).items()}
