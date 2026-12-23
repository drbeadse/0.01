#!/usr/bin/env python3
"""V0.11 stage 2, batch S2B (M4 of the rule-enforcement design): the composite price reference, the collar's state, and the D13.2 jump sentinel.

Pure: no network, no clock of its own, no file access. The executor feeds the samples of every step (feed()); everything below is kept in
plain dicts that are persisted with the books (M7: a section of state.json), so a restart neither loses a band nor re-arms anything.
  minute bars   the CEX.IO best bid and ask of each minute from the step samples (open, high, low, close), and the last Bitstamp and Binance
                prices with the time the source itself had them (the recorder's time, or the time of Bitstamp's last trade: a dead stream
                looks stale, never fresh)
  Binance in USD  the trailing 24-hour median (hours h-24..h-1, at least 6 with data) of each hour's median Bitstamp / Binance ratio (the
                construction of research_V0.11 b_D3.py; on the 801 stored days it gives exactly the venue ladder's counts, as the 1440-minute
                median of the note's own check does); after a fresh start a provisional ratio from the first 30 minutes on (adj_ratio)
  the bands     for the prior M complete clock hours: each hour's maximum CEX.IO basis max(|log(bid/ref)|, |log(ask/ref)|) against the
                three-source median (band 2 of arm C) and against Bitstamp alone (the shadow variant the owner chose to log, O7), and each
                hour's maximum CEX.IO half-spread (band 1)
  velocity      the closes of the last vel_min minutes of the reference, the CEX.IO mid, Bitstamp and Binance: a CEX.IO move with a second venue
                moving too is a real jump (the sleeves wait a cool-off, the core does not), a CEX.IO move alone a glitch (M4)
context() is what check 11 (pretrade.collar) reads at an order: the three-source median now (Bitstamp, Binance in USD, the CEX.IO mid, each
within its own age; O7), Bitstamp alone, w1 = max(w1_floor, c x the prior 24 hours' largest half-spread), w2 = max(w2_floor, c x the prior M
hours' largest basis) (D10.4 arm C with M4's floors), the velocity of each, and the venue ladder's L1 flags (venuewatch.Ladder). Where a band
has no history yet its floor applies: the tightest band, never a neutral value (0.1-2). The reference needs at least one fresh outside source
(Bitstamp or Binance) besides the CEX.IO mid, else the context says so and a risk-adding order fails closed (check 3's rule for a deployed
provider).
Sentinel (D13.2, volatility_regimes-R4; records only): z = |r_5min| / (sigma_day x sqrt(the 5-minute slot's share of the daily variance)) per
venue at every 5-minute bar end; above the threshold on CEX.IO alone it is a venue or data glitch, on Bitstamp and Binance within 5 minutes a
real jump (the sleeves' resting buys would be pulled for a cool-off; the core is never held by a real jump). sigma_day (a HAR forecast of the
day's 5-minute realized volatility) and the 288 slot shares (Bitstamp, trailing 365 days) come from the plan (plan['ref_vol'], vol() below,
computed by the engine once a day); without them the sentinel is n/a. The threshold 11.5 is D13.2's shadow default (to be read as about
11-12); this sigma construction (a plain log-HAR, no bias correction) differs from D13.2's har5_cal_bc, so the threshold is uncalibrated here."""
import math

V = 1
P = dict(c=2., m_hours=24, w1_floor_bp=30., w2_floor_bp=40., vel_pct=2., vel_min=5, bs_max_age_s=60., bn_max_age_s=120., quote_max_age_s=60., cool_off_min=30.)


def _num(x):
    if x is None or isinstance(x, bool): return None
    try: v = float(x)
    except Exception: return None
    return v if math.isfinite(v) and v > 0 else None


def _med(a):
    a = sorted(x for x in a if x is not None and math.isfinite(x))
    if not a: return None
    n = len(a); return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2.


def fresh():
    return dict(v=V, m=None, cur=None, prev=None, bs=None, bn=None, hr=None, hcur=None, hours=[], last=[], s5=None, sent=[], sent_n=dict(glitch=0, jump=0), jump_until=None, cool_until=None)


def real_jump(R, row, p=None):
    """at a completed minute: did the CEX.IO mid and a second venue (Bitstamp, or Binance) each move more than vel_pct within the last vel_min
    minutes (M4: a move on two venues is a real jump)? Sets R['cool_until'] (the sleeves' buys wait cool_off_min after it); returns the move or
    None"""
    P_ = dict(P, **(p or {}))
    if row.get('bs') is None and row.get('bn') is None: return None
    mid = (row['bc'] + row['ac']) / 2.
    vr, vm, vo = velocity(R, int(row['em']), None, math.log(mid), P_, math.log(row['bs']) if row.get('bs') else None, math.log(row['bn']) if row.get('bn') else None)
    thr = math.log1p(float(P_['vel_pct']) / 100.)
    if vm > thr and vo > thr:
        R['cool_until'] = (int(row['em']) + 1) * 60 + float(P_['cool_off_min']) * 60; return min(vm, vo)
    return None


def valid(R):
    return isinstance(R, dict) and R.get('v') == V and isinstance(R.get('hours'), list) and isinstance(R.get('last'), list)


def _src(x, now, max_age):
    """a source (price, its own time) if it is a positive number no older than max_age seconds, else None"""
    try: p, t = x
    except Exception: return None
    p = _num(p); t = _num(t)
    if p is None or t is None or float(now) - t > float(max_age): return None
    return p


def hours_before(R, hour=None):
    """the hours' records that are complete before the clock hour `hour` (epoch hours; None: all filed ones). An hour is filed (R['hours']) when the
    first minute of the next one closes; until then, in the first minute of every hour, it is complete in R['hcur'] and belongs here too (fix
    round: the bands and the ratio used a window one hour behind for that minute)"""
    H = [h for h in R.get('hours') or [] if hour is None or h[0] < hour]; c = R.get('hcur'); r = R.get('hr')
    if hour is not None and c and r is not None and r < hour and not (H and H[-1][0] >= r): H = H + [_hour_row(R)]
    return H


def adj_ratio(R, hour=None):
    """Bitstamp / Binance: the median of the last 24 completed hours' medians (at least 6 with data). After a fresh start, before 6 such hours, a
    provisional ratio: the median of the completed hours' medians and the current hour's own median once there are at least 30 minutes with both
    prices (two sources alone make the median a mean: one source's glitch would move the reference by half of it); None before that"""
    hs = [h for h in hours_before(R, hour) if hour is None or hour - 24 <= h[0]][-24:]
    v = [h[1] for h in hs if h[1] is not None]
    if len(v) >= 6: return _med(v)
    cur = [x for x in ((R.get('hcur') or {}).get('ratio') or []) if x] if hour is None or R.get('hr') == hour else []
    if len(v) * 60 + len(cur) >= 30: return _med(v + ([_med(cur)] if cur else []))
    return None


def composite(bs, bna, mid):
    """O7: the median of the fresh sources (the CEX.IO mid is one of them); None without an outside source"""
    out = [x for x in (bs, bna) if x is not None]
    if not out or mid is None: return None
    return _med(out + [mid])


def _close_minute(R, P_):
    """the current minute's bar is complete: returns its row and updates the hour, the bands' history and the velocity buffer"""
    c = R['cur']; em = R['m']
    if not c or c.get('n', 0) <= 0: return None
    hr = em // 60
    bs = c.get('bs'); bn = c.get('bn')
    mid = (c['bc'] + c['ac']) / 2.
    if R.get('hr') is not None and R['hr'] != hr: _close_hour(R)
    if R.get('hr') != hr: R['hr'] = hr; R['hcur'] = dict(ratio=[], x=None, xbs=None, hs=None)
    H = R['hcur']
    if bs is not None and bn is not None: H['ratio'].append(round(bs / bn, 8))
    k = adj_ratio(R, hr)
    bna = bn * k if (bn is not None and k is not None) else None
    ref = composite(bs, bna, mid)
    if ref is not None and c['bc'] > 0 and c['ac'] > 0:
        x = max(abs(math.log(c['bc'] / ref)), abs(math.log(c['ac'] / ref))); H['x'] = x if H['x'] is None else max(H['x'], x)
    if bs is not None and c['bc'] > 0 and c['ac'] > 0:
        xb = max(abs(math.log(c['bc'] / bs)), abs(math.log(c['ac'] / bs))); H['xbs'] = xb if H['xbs'] is None else max(H['xbs'], xb)
    if c['ac'] >= c['bc'] > 0:
        hs = math.log(c['ac'] / c['bc']) / 2.; H['hs'] = hs if H['hs'] is None else max(H['hs'], hs)
    lg = lambda x: None if x is None else round(math.log(x), 10)          # each outside venue on its own (Binance as quoted: a move needs no USD ratio)
    L = R['last']; L.append([em, lg(ref), round(math.log(mid), 10), lg(bs), lg(bn)])
    keep = int(P_.get('vel_min', 5)) + 1
    del L[:-keep]
    row = dict(em=em, bo=c['bo'], bh=c['bh'], bl=c['bl'], bc=c['bc'], ao=c['ao'], ah=c['ah'], al=c['al'], ac=c['ac'], bs=bs, bn=bn, bna=bna, ref=ref)
    R['prev'] = dict(em=em, bc=c['bc'], ac=c['ac'])
    return row


def _hour_row(R):
    H = R.get('hcur') or {}
    return [R['hr'], _med(H.get('ratio') or []), H.get('x'), H.get('xbs'), H.get('hs')]


def _close_hour(R):
    R['hours'].append(_hour_row(R))
    del R['hours'][:-48]


def feed(R, now, bid, ask, bs=None, bn=None, p=None):
    """one step's samples: the CEX.IO bid and ask now, Bitstamp and Binance as (price, the source's own time). Returns the minute rows completed
    by this sample (usually none, one at a minute change; minutes with no sample are absent, never invented)."""
    P_ = dict(P, **(p or {})); out = []
    b = _num(bid); a = _num(ask)
    if b is None or a is None: return out
    em = int(float(now) // 60)
    if R.get('m') is not None and em != R['m']:
        r_ = _close_minute(R, P_)
        if r_ is not None: out.append(r_)
        R['cur'] = None
    R['m'] = em
    c = R.get('cur')
    if c is None: c = R['cur'] = dict(bo=b, bh=b, bl=b, bc=b, ao=a, ah=a, al=a, ac=a, n=0, bs=None, bn=None)
    c['bh'] = max(c['bh'], b); c['bl'] = min(c['bl'], b); c['bc'] = b; c['ah'] = max(c['ah'], a); c['al'] = min(c['al'], a); c['ac'] = a; c['n'] += 1
    sb = _src(bs, now, P_['bs_max_age_s']) if bs is not None else None
    sn = _src(bn, now, P_['bn_max_age_s']) if bn is not None else None
    c['bs'] = sb; c['bn'] = sn                      # the last fresh value of each source in this minute (a stale source is no value)
    R['bs'] = list(bs) if bs is not None else R.get('bs'); R['bn'] = list(bn) if bn is not None else R.get('bn')
    return out


def bar(R, em, b, a, bs=None, bn=None, p=None):
    """a whole minute bar at once (a replay of stored minutes): b and a = the CEX.IO bid and ask (open, high, low, close), bs and bn the Bitstamp
    and Binance closes of that minute (None: no value). The bar becomes the current minute; returns the minute rows it completed (the previous
    minute), as feed() does."""
    P_ = dict(P, **(p or {})); out = []
    em = int(em)
    if R.get('m') is not None and em != R['m']:
        r_ = _close_minute(R, P_)
        if r_ is not None: out.append(r_)
    R['m'] = em
    R['cur'] = dict(bo=float(b[0]), bh=float(b[1]), bl=float(b[2]), bc=float(b[3]), ao=float(a[0]), ah=float(a[1]), al=float(a[2]), ac=float(a[3]), n=1,
                    bs=_num(bs), bn=_num(bn))
    return out


def bands(R, p=None, now=None):
    """(w1, w2, w2_bs, n_hours) in log units from the prior complete hours (the current hour is not in them); the floors where they are wider
    or where there is no history. now: epoch seconds, so the hour that has just ended counts from its first second on; None: as of the last
    minute that closed"""
    P_ = dict(P, **(p or {})); M = int(P_['m_hours']); hr = R.get('hr') if now is None else int(float(now) // 3600)
    H = hours_before(R, hr)
    hM = [h for h in H if hr is None or h[0] >= hr - M]
    h24 = [h for h in H if hr is None or h[0] >= hr - 24]
    c = float(P_['c'])
    xm = [h[2] for h in hM if h[2] is not None]; xb = [h[3] for h in hM if h[3] is not None]; hs = [h[4] for h in h24 if h[4] is not None]
    f1 = math.log1p(float(P_['w1_floor_bp']) / 1e4); f2 = math.log1p(float(P_['w2_floor_bp']) / 1e4)
    w1 = max(f1, c * max(hs)) if hs else f1
    w2 = max(f2, c * max(xm)) if xm else f2
    w2b = max(f2, c * max(xb)) if xb else f2
    return w1, w2, w2b, len(xm)


def velocity(R, now_m, lref=None, lmid=None, p=None, lbs=None, lbn=None):
    """the largest |log move| between now and each minute close of the last vel_min minutes (0 where the window holds no earlier close: after a gap
    there is no move to see) of the reference (the three-source median), of the CEX.IO mid, of Bitstamp and of Binance (as quoted). Returns
    (v_ref, v_mid, v_out): v_out = the larger of Bitstamp's and Binance's own moves, the second venue that makes a CEX.IO move a real jump (M4:
    'on two venues'); 0 when neither has a close in the window."""
    P_ = dict(P, **(p or {})); L_ = int(P_['vel_min'])
    vr = vm = vb = vn = 0.
    for x in R.get('last') or []:
        em, lr, lm = x[0], x[1], x[2]; xb = x[3] if len(x) > 3 else None; xn = x[4] if len(x) > 4 else None
        if now_m - em > L_ or em > now_m: continue
        if lr is not None and lref is not None: vr = max(vr, abs(lref - lr))
        if lm is not None and lmid is not None: vm = max(vm, abs(lmid - lm))
        if xb is not None and lbs is not None: vb = max(vb, abs(lbs - xb))
        if xn is not None and lbn is not None: vn = max(vn, abs(lbn - xn))
    return vr, vm, max(vb, vn)


def context(R, now, bid, ask, q_t=None, bs=None, bn=None, l1=None, p=None, tick=.1):
    """what check 11 reads at an order (pretrade.collar). ok False with why when an input the collar needs is missing (the CEX.IO quote, a
    fresh outside source): a risk-adding order then fails closed; an exit never"""
    P_ = dict(P, **(p or {})); now = float(now)
    b = _num(bid); a = _num(ask)
    out = dict(ok=False, why=None, tick=float(tick or .1), l1=dict(l1 or {}), cool_until=R.get('cool_until'), now=now)
    if b is None or a is None: out['why'] = 'אין מחיר מ-CEX.IO'; return out
    qa = None if q_t is None else now - float(q_t)
    if qa is not None and qa > float(P_['quote_max_age_s']): out['why'] = f'המחיר מ-CEX.IO בן {qa:.0f} שניות'; return out
    mid = (a + b) / 2.
    sb = _src(bs, now, P_['bs_max_age_s']) if bs is not None else None
    sn = _src(bn, now, P_['bn_max_age_s']) if bn is not None else None
    k = adj_ratio(R, int(now // 3600))
    bna = sn * k if (sn is not None and k is not None) else None
    ref = composite(sb, bna, mid)
    w1, w2, w2b, nh = bands(R, P_, now)
    vr, vm, vo = velocity(R, int(now // 60), math.log(ref) if ref else None, math.log(mid), P_, math.log(sb) if sb else None, math.log(sn) if sn else None)
    # n_src: the sources in the median now. With one outside source (2) the median is a mean, so a CEX.IO-only offset shows at half its size: that
    # is arm C as it was tested ("of those present"); an order judged on it is marked (pretrade.collar, collar_weak), never tightened here
    out.update(bid=b, ask=a, mid=mid, q_age=qa, bs=sb, bn=sn, bna=bna, ref=ref, ref_bs=sb, n_src=sum(1 for x in (sb, bna) if x is not None) + 1, w1=w1, w2=w2, w2_bs=w2b,
               hours=nh, vel_ref3=vr, vel_ref=vo, vel_mid=vm, vel_thr=math.log1p(float(P_['vel_pct']) / 100.), stale_min=(l1 or {}).get('stale_min'))
    if ref is None: out['why'] = 'אין מקור ייחוס טרי מחוץ ל-CEX.IO (Bitstamp או Binance)'; return out
    out['ok'] = True
    return out


# ---------------------------------------------------------------- D13.2: the jump sentinel (volatility_regimes-R4), records only
def sentinel_step(R, row, vol, z_thr=11.5, cool_min=30.):
    """at a 5-minute bar end (the minute row whose next minute starts a 5-minute slot): z per venue and the alarm kind, or None. vol: dict(sigma_d,
    slots[288]) from the plan. A record only: R['sent'] keeps the last 50 alarms, R['jump_until'] the end of a real jump's cool-off."""
    em = int(row['em'])
    if (em + 1) % 5: return None
    S = R.get('s5')
    cl = dict(cex=(row['bc'] + row['ac']) / 2., bs=row.get('bs'), bn=row.get('bn'))
    R['s5'] = dict(em=em, cl=cl, prev=(S or {}).get('al'), al=None)
    if not S or em - int(S.get('em') or 0) != 5: return None
    sd = _num((vol or {}).get('sigma_d')); sl = (vol or {}).get('slots')
    if sd is None or not isinstance(sl, (list, tuple)) or len(sl) != 288: return dict(na=True)
    slot = ((em + 1) % 1440) // 5 - 1
    sh = _num(sl[slot % 288])
    if sh is None: return dict(na=True)
    s5 = sd * math.sqrt(sh)
    z = {}
    for k, v in cl.items():
        v0 = (S.get('cl') or {}).get(k)
        if v is not None and v0 is not None and v > 0 and v0 > 0: z[k] = abs(math.log(v / v0)) / s5
    al = {k for k, x in z.items() if x > float(z_thr)}
    prev = set(S.get('al') or [])
    R['s5']['al'] = sorted(al)
    kind = None
    if 'bs' in al and ('bn' in al or 'bn' in prev) or ('bn' in al and 'bs' in prev): kind = 'jump'
    elif 'cex' in al and not ({'bs', 'bn'} & (al | prev)): kind = 'glitch'
    if kind is None: return dict(z=z)
    rec = dict(t=(em + 1) * 60, kind=kind, z={k: round(x, 2) for k, x in z.items()}, thr=float(z_thr))
    R.setdefault('sent', []).append(rec); del R['sent'][:-50]
    R.setdefault('sent_n', dict(glitch=0, jump=0))[kind] = int(R['sent_n'].get(kind) or 0) + 1
    if kind == 'jump': R['jump_until'] = (em + 1) * 60 + float(cool_min) * 60
    return dict(rec, z=z)


def vol(close5, now_day=None, lookback_days=365):
    """the sentinel's inputs from Bitstamp 5-minute closes (a list of (epoch seconds of the bar end, close), oldest first): the 288 slot shares of
    the daily variance over the trailing lookback_days and sigma_day, a log-HAR (yesterday, the last week, the last month of daily 5-minute RV,
    least squares on the trailing 3 years) forecast of today's daily 5-minute realized volatility. None when there is too little history."""
    import numpy as np
    if not close5 or len(close5) < 288 * 60: return None
    t = np.array([x[0] for x in close5], dtype=np.int64); c = np.array([x[1] for x in close5], dtype=float)
    ok = np.isfinite(c) & (c > 0); t = t[ok]; c = c[ok]
    r = np.diff(np.log(c)); tt = t[1:]; gap = np.diff(t) == 300; r = r[gap]; tt = tt[gap]
    day = (tt - 1) // 86400; slot = ((tt - 300) % 86400) // 300
    d_end = int(day.max()) if now_day is None else int(now_day) - 1
    m = day > d_end - int(lookback_days)
    tot = np.bincount(slot[m], weights=r[m] ** 2, minlength=288)
    if tot.sum() <= 0: return None
    shares = (tot / tot.sum()).tolist()
    ud = np.unique(day); rv = np.array([np.sum(r[day == d] ** 2) for d in ud]); n = np.array([np.sum(day == d) for d in ud])
    keep = n >= 200; ud = ud[keep]; rv = rv[keep]
    if len(rv) < 60: return None
    l = np.log(np.sqrt(np.maximum(rv, 1e-14)))
    def roll(x, k): return np.array([np.mean(x[max(0, i - k + 1):i + 1]) for i in range(len(x))])
    lw = np.log(roll(np.exp(l), 7)); lm = np.log(roll(np.exp(l), 30))
    X = np.c_[np.ones(len(l) - 1), l[:-1], lw[:-1], lm[:-1]]; y = l[1:]
    w = slice(max(0, len(y) - 3 * 365), len(y))
    try: beta = np.linalg.lstsq(X[w], y[w], rcond=None)[0]
    except Exception: return None
    f = float(beta @ np.array([1., l[-1], lw[-1], lm[-1]]))
    return dict(sigma_d=float(math.exp(f)), slots=[round(float(x), 8) for x in shares], as_of=int(ud[-1]) + 1, n_days=int(len(rv)))
