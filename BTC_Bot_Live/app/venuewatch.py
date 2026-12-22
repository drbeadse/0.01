#!/usr/bin/env python3
"""V0.11 stage 2, batch S2B (X4 of the rule-enforcement design): the venue-health and counterparty ladder of CEX.IO, with the fee watchdog.

Thresholds are VEN Q5's, fixed from 801 days of the bot's own minutes (2024-09-30..2026-12-09) and reproduced exactly in GV Q3; they are
constants here, not tuned. Gaps are of the CEX.IO mid against Bitstamp (g_bs) and against Binance in USD (g_bn: Binance x the trailing
24-hour median of the hourly Bitstamp / Binance medians, as refprice computes it).
  L1a  stale-gap: CEX.IO's best bid and ask unchanged inside the minute and against the previous minute's close for at least 15 minutes in a
       row, and |g_bs| >= 40 bp at some minute of that stale run. (VEN Q3's own count, 12 runs, is against Bitstamp: the same rule with "both
       references, the same sign" gives 11 on the 801 days, 2026-05-04 dropping out; the exact reproduction the design asks for is the 12.)
  L1b  offset: an hour whose median g_bs and median g_bn are both above +50 bp or both below -50 bp; hours closer than 6 h are one episode
  L1c  spread: the hourly median spread above 25 bp for at least 3 hours in a row (6-hour merge)
  L2a  persistent gap: a UTC day whose median g_bs is beyond +-20 bp, or L1b's condition held 6 hours in a row
  L2b  withdrawals (keyless get_processing_info, hourly): BTC on 'bitcoin', or every cheap chain of USDC and USDT, not 'enabled' for more than
       6 hours (no maintenance announcements are read: every closure counts)
  L2c  notice: a change of a "Last update" line of the Terms or the Privacy Policy, or a withdrawal-only / wind-down text in them
  L2d  fee drift (the fee watchdog): a fill with feeAmount > 0 or tradingFeeBalanceAmount > 0, measured per {resting, taker} x {weekday,
       weekend} from fills only (get_my_current_fee gives one rate per pair, without that split)
  L3   suspected failure: L2a and L2b together for 24 hours, BTC-USD gone from get_pairs_info, or a wind-down notice
Actions (VEN Q5): L1a and L1b are a data-integrity REDUCING of scope 'quote' (risk-adding orders hold; the collar's G_STALE_QUOTE), L1c keeps
marketable orders inside the collar and logs a venue-quality incident, L2 freezes new buys (enforce.venue_freeze, 'shadow') and alerts in
Hebrew with the exit checklist, L3 asks the owner to withdraw and stop. Never: sell on an alarm, withdraw (the Spot API cannot), escalate L1
to L2 by repetition, mark from a stale CEX.IO price. Pure logic here (no network, no clock of its own); the engine's job calls the public
endpoints and hands the answers in."""
import math, re, time

V = 1
L1A_MIN, L1A_BP = 15, 40.
L1B_BP, MERGE_H = 50., 6
L1C_BP, L1C_H = 25., 3
L2A_DAY_BP, L2A_RUN_H = 20., 6
L2B_H, L3_H = 6., 24.
CHEAP = ('solana', 'polygon', 'base', 'arbitrum', 'avalanche', 'avalanche-c', 'avaxc', 'arbitrum-one')
HE = dict(l1a='L1a: המחיר של CEX.IO ישן 15 דקות ויותר עם פער של 40 נ״ב ויותר מ-Bitstamp', l1b='L1b: שעה שלמה עם פער חציוני של יותר מ-50 נ״ב מול שתי זירות הייחוס',
          l1c='L1c: מרווח חציוני של יותר מ-25 נ״ב שלוש שעות ברצף', l2a='L2a: פער מתמשך (חציון יומי מעבר ל-20 נ״ב, או 50 נ״ב שש שעות ברצף)',
          l2b='L2b: משיכת ביטקוין, או כל רשתות ה-USDC וה-USDT הזולות, סגורות יותר מ-6 שעות', l2c='L2c: התנאים או מדיניות הפרטיות השתנו, או הודעת משיכה בלבד / סגירה',
          l2d='L2d: עמלה נמדדה במילוי (העמלה של 0% בוטלה או השתנתה)', l3='L3: חשד לכשל של הזירה')
CHECKLIST = ('רשימת היציאה (לא מבוצעת לבד: ה-API לא יכול למשוך): 1) אל תפקיד עוד. 2) ביטקוין: משיכה לכתובת שלך שאושרה מראש (עמלה 0.000075 BTC, מינימום 0.00015). '
             '3) דולרים: המרה ל-USDC או USDT (מינימום 15) ומשיכה ברשת Solana או Polygon (עמלה 1$). 4) עקוב אחרי ההודעות של הזירה כל יום.')


def fresh():
    return dict(v=V, prev=None, run=None, hours=[], hr=None, h=None, hot_last=None, ep=dict(l1a=0, l1b=0, l1c=0, l2a=0, l2a6=0), c_run=0, c_hr=None, c_last=None,
                b_run=0, b_hr=None, b_last=None, day=None, dg=[], days=[], flags=dict(l1a=False, l1b=False, l1c=False, l2a=False), since={}, log=[], l1a_dates=[])


def valid(L): return isinstance(L, dict) and L.get('v') == V and isinstance(L.get('flags'), dict) and isinstance(L.get('ep'), dict)


def _med(a):
    a = sorted(x for x in a if x is not None and math.isfinite(x))
    if not a: return None
    n = len(a); return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2.


def _adj(L, hr):
    v = [h[1] for h in L['hours'] if hr - 24 <= h[0] < hr and h[1] is not None]
    return _med(v) if len(v) >= 6 else None


def _note(L, ev, t, **k):
    L['log'].append(dict(ev=ev, t=int(t), **k)); del L['log'][:-60]


def _close_hour(L, hr_new):
    """the hour L['hr'] ended: its medians, L1b / L1c / L2a's 6-hour run, and the hours with no minute in between (they break a run)"""
    h = L['h'] or {}; hr = L['hr']
    gb = _med(h.get('g') or []); gn = _med(h.get('gn') or []); sp = _med(h.get('sp') or [])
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
    d = L['day']; m = _med(L['dg'])
    L['days'].append([d, None if m is None else round(m, 2)]); del L['days'][:-14]
    bad = m is not None and abs(m) > L2A_DAY_BP
    if bad: L['ep']['l2a'] += 1; _note(L, 'l2a_day', (d + 1) * 86400, median_bp=round(m, 2))
    L['flags']['l2a_day'] = bool(bad)
    L['flags']['l2a'] = bool(bad or L['flags'].get('l2a_run'))
    L['day'] = day_new; L['dg'] = []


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
    if gn is not None: H['gn'].append(gn)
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
        if g is not None: R['mg'] = abs(g) if R['mg'] is None else max(R['mg'], abs(g))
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
    """the same counts computed over whole arrays (numpy), as the venue note's check and GV Q3 computed them: the reference the online ladder is
    tested against. Arrays on a full minute grid (NaN where a source has no minute)."""
    import numpy as np, warnings
    warnings.simplefilter('ignore', RuntimeWarning)
    n = len(em); nh = n // 60
    mid = (bc + ac) / 2.; g = (mid / bs - 1) * 1e4; spr = (ac - bc) / mid * 1e4
    rh = np.nanmedian((bs / bn)[:nh * 60].reshape(nh, 60), axis=1)
    rr = np.full(nh, np.nan)
    for i in range(nh):
        w = rh[max(0, i - 24):i]; w = w[np.isfinite(w)]
        if len(w) >= 6: rr[i] = np.median(w)
    gn = (mid[:nh * 60] / (bn[:nh * 60] * np.repeat(rr, 60)) - 1) * 1e4
    Hg = np.nanmedian(g[:nh * 60].reshape(nh, 60), axis=1); Hn = np.nanmedian(gn.reshape(nh, 60), axis=1); Hs = np.nanmedian(spr[:nh * 60].reshape(nh, 60), axis=1)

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
    nd = n // 1440; D = np.nanmedian(g[:nd * 1440].reshape(nd, 1440), axis=1)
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
    l1a = [a for a, b in runs if b - a + 1 >= L1A_MIN and np.isfinite(g[a:b + 1]).any() and np.nanmax(np.abs(g[a:b + 1])) >= L1A_BP]
    return dict(l1a=len(l1a), l1b=len(episodes(both)), l1c=len(episodes(consec(Hs > L1C_BP, L1C_H))), l2a=int((np.abs(D) > L2A_DAY_BP).sum()) + len(episodes(consec(both, L2A_RUN_H))),
                l1a_dates=[int(em[a]) * 60 for a in l1a], max_daily_median_bp=round(float(np.nanmax(np.abs(D))), 2), stale_share=round(float(st.mean()), 4))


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
    why = l2b_closed(st); W['l2b_fail'] = 0; W['l2b_why'] = why
    if why is None: W['l2b_since'] = None; W['l2b'] = False
    else:
        W['l2b_since'] = W.get('l2b_since') or float(now)
        W['l2b'] = float(now) - float(W['l2b_since']) > L2B_H * 3600
    return W['l2b']


LAST_RE = re.compile(r'last\s+update[d]?\s*[:\-]?\s*([^\n<]{4,40})', re.I)
NOTICE_RE = re.compile(r'withdrawal[- ]only|wind[- ]down|winding down|cease (?:all )?operations|suspend(?:ed|s)? all (?:trading|services)', re.I)


def last_updates(text):
    """the "Last update" dates of a legal page, in their order (one per entity section)"""
    return [re.sub(r'\s+', ' ', m.group(1)).strip(' .,') for m in LAST_RE.finditer(text or '')]


def l2c_step(W, name, text, now):
    """a change of a page's "Last update" lines (the first reading is the baseline), or a withdrawal-only / wind-down text: returns the change or None"""
    if text is None: return None
    lu = last_updates(text); key = 'l2c_' + name; old = W.get(key)
    notice = bool(NOTICE_RE.search(text or ''))
    W[key] = lu; W[key + '_t'] = float(now)
    ch = None
    if old is not None and lu and lu != old: ch = dict(page=name, old=old[:6], new=lu[:6])
    if notice and not W.get(key + '_notice'): ch = dict(ch or dict(page=name), notice=True)
    W[key + '_notice'] = notice
    return ch


def l3_step(W, l2a, l2b, pairs, now):
    """L3: L2a and L2b together for 24 hours, BTC-USD gone from get_pairs_info (pairs: the set of pair names, None when the read failed), or a
    wind-down notice"""
    both = bool(l2a and l2b)
    W['l3_both_since'] = (W.get('l3_both_since') or float(now)) if both else None
    why = []
    if both and float(now) - float(W['l3_both_since']) >= L3_H * 3600: why.append('L2a + L2b יממה')
    if pairs is not None and len(pairs) > 10 and 'BTC-USD' not in pairs: why.append('BTC-USD לא ברשימת הצמדים')
    if any(W.get(k) for k in W if str(k).endswith('_notice')): why.append('הודעת משיכה בלבד / סגירה')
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
