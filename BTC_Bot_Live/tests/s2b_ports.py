"""V0.11 stage 2, batch S2B: the ports of the research's injected-fault tests to the bot's own mechanisms (not a test itself; tests/test_v011_s2b.py
runs them). Each harness follows its research_V0.11 entry (b_D10.py, b_D8.py, b_D9.py; read as text, never imported) with the reference
guard replaced by the bot's code: the system under test is app/refprice.py + pretrade.collar (D10.4 arm C), venuewatch (the VEN Q5 ladder),
pretrade.flow / pretrade.counted / pretrade.k_children (D8.3), pretrade.FlowBrake on app/replayvenue.ReplayVenue (D9.6) and pretrade.headroom
with tradestate.resume_allowed (D8.6). The data are the bot's own public minutes (data/hist/btc.sqlite, read-only): every harness returns None
when the store is not there (the CI has none), and the test file says so. PREREG-2's P0-F1 reruns these from a snapshot."""
import os, sys, math, copy, random, json, gzip, calendar, time as _t

HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, '..', 'app')
for p_ in (HERE, APP):
    if p_ not in sys.path: sys.path.insert(0, p_)
STORE = os.path.join(HERE, '..', 'data', 'hist', 'btc.sqlite')
LOT = 0.00026; QSTEP = 1e-8


def day_of(s): return int(calendar.timegm(_t.strptime(s, '%Y-%m-%d')) // 86400)


def store_minutes(d0, d1, store=STORE, light=False):
    """numpy arrays on the full minute grid of days [d0, d1): em, CEX.IO bid and ask OHLC, Bitstamp OHLC and volume (BTC), Binance close (NaN where
    none). light: only the closes, Bitstamp's low, high and volume (the chase replays)"""
    if not os.path.exists(store): return None
    import numpy as np, histstore as HS
    S = HS.Store(store, ro=True)
    try:
        bid = S.alt('cex_bid', d0, d1); ask = S.alt('cex_ask', d0, d1); bn = S.alt('binance', d0, d1) if not light else None; bs = S.m1(d0, d1)
    finally: S.close()
    em = np.arange(d0 * 1440, d1 * 1440, dtype=np.int64)

    def put(src, k):
        a = np.full(len(em), np.nan)
        if not len(src['em']): return a
        i = np.searchsorted(em, src['em']); ok = (i < len(em)) & (em[np.minimum(i, len(em) - 1)] == src['em']); a[i[ok]] = np.asarray(src[k], float)[ok]; return a
    out = dict(em=em)
    for nm, src in (('b', bid), ('a', ask), ('t', bs)):
        for k in ('c',) if (light and nm != 't') else ('lhc' if light else 'ohlc'): out[nm + k] = put(src, k)
    vs = put(dict(em=bs['em'], vs=bs['vs']), 'vs'); fl = put(dict(em=bs['em'], fl=bs['flag']), 'fl')
    out['tv'] = np.where(fl == 1, 0., vs / 1e8)
    if not light: out['nc'] = put(bn, 'c')
    return out


# ================================================================ the VEN Q5 ladder on 2024-09-30..2026-12-09: 11 / 5 / 2 / 0 for the written rule (every gap against both references)
def ladder(store=STORE, d0='2024-09-30', d1='2026-12-10', online=True):
    import numpy as np, venuewatch as VW
    A = store_minutes(day_of(d0), day_of(d1), store)
    if A is None: return None
    vec = VW.counts_vec(A['em'], A['bo'], A['bh'], A['bl'], A['bc'], A['ao'], A['ah'], A['al'], A['ac'], A['tc'], A['nc'])
    res = dict(vec=vec)
    if online:
        L = VW.fresh(); em = A['em']; ok = np.isfinite(A['bc']) & np.isfinite(A['ac'])
        bo, bh, bl, bc, ao, ah, al, ac, tc, nc = (A[k] for k in ('bo', 'bh', 'bl', 'bc', 'ao', 'ah', 'al', 'ac', 'tc', 'nc'))
        for i in np.flatnonzero(ok):
            VW.on_minute(L, dict(em=int(em[i]), bo=bo[i], bh=bh[i], bl=bl[i], bc=bc[i], ao=ao[i], ah=ah[i], al=al[i], ac=ac[i], bs=(tc[i] if tc[i] == tc[i] else None), bn=(nc[i] if nc[i] == nc[i] else None)))
        VW.flush(L, int(em[-1]) + 1)
        res['online'] = VW.counts(L); res['dates_equal'] = list(L['l1a_dates']) == list(vec['l1a_dates']); res['l1a_dates'] = list(L['l1a_dates'])
    return res


# ================================================================ D10.4 arm C (patents_formal-H9V) on the bot's collar, M4's one-sided reading
KINDS = [('limit', x) for x in (.005, -.005, .01, -.01, .02, -.02, .05, -.05, .10, -.10)] + [('unit', 10.), ('unit', .1)] + \
        [('cexspike', y) for y in (.01, -.01, .02, -.02, .05, -.05)] + [('cexstale', L) for L in (10, 30, 60)] + \
        [('refspike', y) for y in (.01, -.01, .02, -.02, .05, -.05)] + [('refstale', 60)]


def _feed_minute(RF, VW, R, Lr, A, i, frozen=None, bs_override=None):
    """minute i of the arrays into the collar's state (refprice.bar) and its completed minute into the ladder; frozen: (bid, ask) for a frozen book
    (open = high = low = close), bs_override: a frozen or spiked Bitstamp close"""
    em = int(A['em'][i])
    if frozen is not None: b = (frozen[0],) * 4; a = (frozen[1],) * 4
    else: b = (A['bo'][i], A['bh'][i], A['bl'][i], A['bc'][i]); a = (A['ao'][i], A['ah'][i], A['al'][i], A['ac'][i])
    bs = bs_override if bs_override is not None else A['tc'][i]; bn = A['nc'][i]
    bs = None if bs != bs else float(bs); bn = None if bn != bn else float(bn)
    for row in RF.bar(R, em, b, a, bs, bn):
        VW.on_minute(Lr, row)
    return em, bs, bn


def _ctx(RF, R, Lr, now, bid, ask, bs, bn):
    F_ = Lr.get('flags') or {}
    return RF.context(R, now, bid, ask, q_t=now, bs=(bs, now) if bs else None, bn=(bn, now) if bn else None,
                      l1=dict(l1a=bool(F_.get('l1a')), l1b=bool(F_.get('l1b')), l1c=bool(F_.get('l1c')), stale_min=Lr.get('stale_min')), tick=.1)


def _flags(PT, C, pb, ps, now):
    """(buy flagged, sell flagged): the buy as a sleeve's risk-adding order (a code), the sell as an exit (a re-price note: an exit is never denied)"""
    cb, _, vb = PT.collar(dict(side='buy', price=pb, sleeve='harvest'), C, True, False, 'harvest', 'risk', now)
    _, ns, _ = PT.collar(dict(side='sell', price=ps, sleeve='harvest'), C, False, True, 'harvest', 'sell', now)
    return bool(cb), bool([x for x in ns if x[0] in ('G_COLLAR_REF', 'G_STALE_QUOTE', 'G_COLLAR_TOUCH')]), bool(vb)


def d104(store=STORE, lo='2024-09-30', hi='2025-12-08', n_pts=300, seed=20261223, kinds=KINDS):
    import numpy as np, refprice as RF, venuewatch as VW, pretrade as PT
    A = store_minutes(day_of(lo) - 2, day_of(hi) + 1, store)
    if A is None: return None
    em = A['em']; n = len(em)
    ok = np.isfinite(A['bc']) & np.isfinite(A['ac'])
    lo_m = day_of(lo) * 1440; hi_m = (day_of(hi) + 1) * 1440
    dp = np.flatnonzero(ok & (em >= lo_m) & (em < hi_m) & ((em % 5) == 4))
    rng = np.random.default_rng(seed); cand = dp[dp > 1600]
    pts = np.sort(rng.choice(cand, size=min(n_pts, len(cand)), replace=False))
    need = {}
    for i in pts:
        for L_ in (10, 30, 60): need.setdefault(int(i - L_), []).append(int(i))
    snaps = {}; pset = set(int(x) for x in pts)
    R = RF.fresh(); Lr = VW.fresh()
    res = dict(points=0, false_buy=0, false_bs=0, false_examples=[])
    for i in range(n):
        if not ok[i]: continue
        e_, bs, bn = _feed_minute(RF, VW, R, Lr, A, i)
        if i in need: snaps[i] = (copy.deepcopy(R), copy.deepcopy(Lr), bs, bn)
        if (em[i] % 5) == 4 and lo_m <= em[i] < hi_m:
            now = float(em[i] * 60 + 59); C = _ctx(RF, R, Lr, now, A['bc'][i], A['ac'][i], bs, bn)
            fb, fs, vb = _flags(PT, C, A['bc'][i], A['ac'][i], now)
            res['points'] += 1; res['false_buy'] += int(fb); res['false_bs'] += int(vb)
            if fb and len(res['false_examples']) < 10:
                res['false_examples'].append(dict(t=int(em[i] * 60), codes=[c for c, _ in PT.collar(dict(side='buy', price=A['bc'][i]), C, True, False, 'harvest', 'risk', now)[0]]))
            if i in pset: snaps[('ctx', i)] = (copy.deepcopy(R), copy.deepcopy(Lr), bs, bn)
    # the injected faults at the sampled points (each recomputed on the corrupted data)
    det = {}; pool = [0, 0]; other = [0, 0]; refb = [0, 0, 0]
    for kind, x in kinds:
        d = dict(n=0, hurt=0, hurt_det=0, other=0, other_flag=0, flagged=0, bs_flagged=0)
        for i in pts:
            i = int(i); tb, ta = float(A['bc'][i]), float(A['ac'][i]); now = float(em[i] * 60 + 59)
            if kind in ('cexstale', 'refstale'):
                L_ = int(x); base = snaps.get(i - L_)
                if base is None: continue
                R2, L2, bs0, bn0 = copy.deepcopy(base[0]), copy.deepcopy(base[1]), base[2], base[3]
                fq = (float(A['bc'][i - L_]), float(A['ac'][i - L_])); fbs = bs0
                for k in range(i - L_ + 1, i + 1):
                    if not ok[k]: continue
                    if kind == 'cexstale': _, bs_, bn_ = _feed_minute(RF, VW, R2, L2, A, k, frozen=fq)
                    else: _, bs_, bn_ = _feed_minute(RF, VW, R2, L2, A, k, bs_override=fbs)
                bid, ask = (fq if kind == 'cexstale' else (tb, ta)); bsx = fbs if kind == 'refstale' else bs_
                C = _ctx(RF, R2, L2, now, bid, ask, bsx, bn_)
                pb, ps = bid, ask
            else:
                base = snaps.get(('ctx', i))
                if base is None: continue
                R2, L2, bs_, bn_ = base
                bid, ask, bsx = tb, ta, bs_
                if kind == 'cexspike': bid, ask = tb * (1 + x), ta * (1 + x)
                if kind == 'refspike' and bs_: bsx = bs_ * (1 + x)
                C = _ctx(RF, R2, L2, now, bid, ask, bsx, bn_)
                pb, ps = bid, ask
                if kind == 'limit': pb, ps = pb * (1 + x), ps * (1 + x)
                elif kind == 'unit': pb, ps = pb * x, ps * x
            fb, fs, vb = _flags(PT, C, pb, ps, now)
            d['n'] += 1; d['flagged'] += int(fb or fs); d['bs_flagged'] += int(vb)
            if kind.startswith('ref'):
                refb[0] += 1; refb[1] += int(fb); refb[2] += int(vb); continue
            eb = pb / tb - 1.; es = 1. - ps / ta          # positive = the side that can hurt (a buy above the touch, a sell below it)
            for e_, f_ in ((eb, fb), (es, fs)):
                if e_ >= .01 - 1e-9: d['hurt'] += 1; d['hurt_det'] += int(f_); pool[0] += 1; pool[1] += int(f_)
                elif e_ <= -.01 + 1e-9 and kind in ('limit', 'unit'): d['other'] += 1; d['other_flag'] += int(f_); other[0] += 1; other[1] += int(f_)
        det[f'{kind}_{x}'] = d
    res.update(faults=det, pool_hurt=dict(n=pool[0], detected=pool[1], rate=pool[1] / pool[0] if pool[0] else None),
               other_side=dict(n=other[0], flagged=other[1]), ref_faults=dict(n=refb[0], false_blocks=refb[1], false_blocks_bs_alone=refb[2]),
               false_share=res['false_buy'] / res['points'] if res['points'] else None, false_share_bs_alone=res['false_bs'] / res['points'] if res['points'] else None, n_pts=len(pts))
    st_ = [det[f'cexstale_{L_}'] for L_ in (10, 30, 60)]
    res['stale_ge1pct'] = dict(n=sum(x['hurt'] for x in st_), detected=sum(x['hurt_det'] for x in st_))
    sp_ = [det['cexspike_0.01'], det['cexspike_-0.01']]
    res['spike_1pct'] = dict(n=sum(x['hurt'] for x in sp_), detected=sum(x['hurt_det'] for x in sp_))
    return res


# ================================================================ D8.3 (rule_enforcement_reliability-H15V): conservation per intent, the bot's rule
CHASE_MAX_MIN = 240; CHASE_REPRICE = (15, 6, 60); WINDOW_S = 600.; SETTLE_S = 30.


class Minutes:
    """the replay book of b_D8.Minutes: the touch (CEX.IO bid and ask closes where the store has them, else the Bitstamp close -+ 2.2 bp) and the
    Bitstamp minute low and high (trades)"""
    def __init__(self, A):
        import numpy as np
        self.em = A['em']; c = A['tc']
        c = np.where(np.isfinite(c), c, np.nan)
        for k in range(1, len(c)):
            if not np.isfinite(c[k]): c[k] = c[k - 1]
        q = np.isfinite(A['bc']) & np.isfinite(A['ac'])
        self.bid = np.where(q, A['bc'], c * (1 - 2.2e-4)); self.ask = np.where(q, A['ac'], c * (1 + 2.2e-4))
        lo_ = np.where(np.isfinite(A['tl']), A['tl'], c); hi_ = np.where(np.isfinite(A['th']), A['th'], c)
        self.low = np.where(np.isfinite(lo_), lo_, self.bid); self.high = np.where(np.isfinite(hi_), hi_, self.ask)

    def at(self, t_s):
        import numpy as np
        return int(np.searchsorted(self.em, int(t_s // 60)))

    def t(self, i): return float(self.em[min(i, len(self.em) - 1)] * 60)


def chase(Mn, t0_s, side, qty, max_min=CHASE_MAX_MIN):
    """b_D8.chase: the maker-first chase on the replay book: children dict(send_t, px, qty, fill_t or None, fq, end_t, kind)"""
    import numpy as np
    i0 = Mn.at(t0_s); i = max(i0, 1); start = i; k = 0; out = []; n = len(Mn.em)
    while i < n - 1:
        if i - start >= max_min:
            px = Mn.ask[i - 1] if side == 'buy' else Mn.bid[i - 1]
            out.append(dict(send_t=Mn.t(i), px=px, qty=qty, fill_t=Mn.t(i), fq=qty, end_t=Mn.t(i), kind='ioc')); return out
        px = Mn.bid[i - 1] if side == 'buy' else Mn.ask[i - 1]
        wait = CHASE_REPRICE[0] if k < CHASE_REPRICE[1] else CHASE_REPRICE[2]
        j_end = min(i + wait, start + max_min, n - 1)
        seg = Mn.low[i:j_end] if side == 'buy' else Mn.high[i:j_end]
        hit = np.nonzero(seg < px)[0] if side == 'buy' else np.nonzero(seg > px)[0]
        if len(hit):
            m = i + int(hit[0]); out.append(dict(send_t=Mn.t(i), px=px, qty=qty, fill_t=Mn.t(m) + 30., fq=qty, end_t=Mn.t(m) + 30., kind='post')); return out
        out.append(dict(send_t=Mn.t(i), px=px, qty=qty, fill_t=None, fq=0., end_t=Mn.t(j_end), kind='post'))
        k += 1; i = j_end + 1
    return out


class Cons:
    """the bot's conservation rule (M5 b, pretrade.flow's intent part) as a monitor of one replayed order stream: per decision the children's
    filled + live quantity (pretrade.counted, with the settle window's two views), the child count k (pretrade.k_children from the chase's
    code path) and the 10-minute notional window. A buy it denies is refused; a sell is alerted and goes out (an exit is never denied)."""
    def __init__(self, k=None, window_s=WINDOW_S, settle_s=SETTLE_S, lot=LOT):
        import pretrade as PT
        self.PT = PT; self.k = int(k or PT.k_children(4.)); self.window_s = float(window_s); self.settle_s = float(settle_s); self.lot = lot
        self.dec = {}; self.kids = {}; self.ord = {}; self.blocked = {}

    def approve(self, d, intended, side, ref, t): self.dec[d] = dict(intended=float(intended), side=side, ref=float(ref), t=float(t))

    def _cnt(self, x, t, hi=True): return self.PT.counted(dict(qty=x['qty'], filled=x['filled'], final=x['final_t'] is not None, final_t=x['final_t'] if hi else None), t, self.settle_s)

    def check(self, o, t):
        d = o['decision']; D = self.dec[d]; kids = [self.ord[c] for c in self.kids.get(d, ())]
        w0 = float(t) - self.window_s; win = [x for x in self.ord.values() if x['t'] > w0 - 1e-12]
        act = {x['decision'] for x in win}
        wp = sum(self.dec[a]['intended'] * self.dec[a]['ref'] for a in act if a in self.dec) + (0. if d in act else D['intended'] * D['ref'])
        F = dict(tripped=None, turnover={}, cons=dict(id=d, intended=D['intended'], used=sum(self._cnt(x, t, False) for x in kids), used_hi=sum(self._cnt(x, t) for x in kids),
                                                       children=len(kids), k=self.k, win_used=sum(self._cnt(x, t, False) * x['px_ref'] for x in win),
                                                       win_used_hi=sum(self._cnt(x, t) * x['px_ref'] for x in win), win_plan=wp, lot=self.lot))
        codes, waits = self.PT.flow(o, F, o['qty'], D['ref'])
        if d in self.blocked and o['side'] == 'buy': return 'deny'
        if codes:
            self.blocked.setdefault(d, float(t)); return 'deny'
        return 'wait' if waits else 'allow'

    def on_sent(self, o, t):
        d = o['decision']; self.kids.setdefault(d, []).append(o['cid'])
        self.ord[o['cid']] = dict(decision=d, qty=float(o['qty']), filled=0., final_t=None, t=float(t), px_ref=self.dec[d]['ref'])

    def on_fill(self, cid, q):
        x = self.ord.get(cid)
        if x is not None: x['filled'] += float(q)

    def on_final(self, cid, t, filled=None):
        x = self.ord.get(cid)
        if x is None: return
        if filled is not None: x['filled'] = max(x['filled'], float(filled))
        if x['final_t'] is None: x['final_t'] = float(t)


def core_intents(Mn, rows, cap, t_lo, t_hi):
    """the V7ns core decisions of the daily fixture in [t_lo, t_hi) at a static account of cap USD: a target change of at least 2% of the account
    and one minimum order, decided at 00:05 UTC (the engine's newday bar), its reference price the decision minute's mid"""
    out = []; prev = None
    for day, px, tgt in rows:
        t = calendar.timegm(_t.strptime(day, '%Y-%m-%d')) + 300
        if t < t_lo or t >= t_hi: prev = tgt; continue
        if prev is not None and abs(tgt - prev) * cap >= max(.02 * cap, 10.):
            i = Mn.at(t)
            if 1 <= i < len(Mn.em) - CHASE_MAX_MIN - 2:
                ref = (Mn.bid[i - 1] + Mn.ask[i - 1]) / 2; q = math.floor(abs(tgt - prev) * cap / ref / QSTEP + 1e-9) * QSTEP
                if q * ref >= 10. and q >= LOT: out.append(dict(id=f'core|{day}', side='buy' if tgt > prev else 'sell', qty=q, ref=ref, t=float(t), avail=prev * cap / ref))
        prev = tgt
    return out


def d83_clean(Mn, intents):
    C = Cons(); out = dict(sends=0, deny=0, wait=0, allow=0, examples=[])
    E = []
    for ii, it in enumerate(intents):
        C.approve(it['id'], it['qty'], it['side'], it['ref'], it['t'])
        for ci, c in enumerate(chase(Mn, it['t'], it['side'], it['qty'])):
            E.append((c['send_t'], 1, 'send', ii, ci, c))
            E.append((c['fill_t'] if c['fill_t'] is not None else c['end_t'], 0, 'fill' if c['fill_t'] is not None else 'cancel', ii, ci, c))
    E.sort(key=lambda x: (x[0], x[1]))
    for t, pr, kind, ii, ci, c in E:
        it = intents[ii]; cid = f'{ii}.{ci}'
        if kind == 'send':
            o = dict(cid=cid, decision=it['id'], side=it['side'], qty=c['qty'], px=c['px'])
            v = C.check(o, t); out['sends'] += 1; out[v] += 1
            if v != 'allow' and len(out['examples']) < 10: out['examples'].append(dict(t=t, intent=it['id'], v=v))
            C.on_sent(o, t)
        elif kind == 'fill': C.on_fill(cid, c['fq']); C.on_final(cid, t, c['fq'])
        else: C.on_final(cid, t, 0.)
    out['intents'] = len(intents); out['false_blocks'] = out['deny']
    return out


def d83_fault(Mn, it, fault, horizon=CHASE_MAX_MIN):
    """b_D8.d83_fault with the bot's rule: the faulty sender acts every cycle (minute) on one decision, every send through a fresh monitor; allowed
    sends rest at the touch and fill on the replay book like the clean chase. Faults: knight (fills not fed back: re-post the full quantity),
    dupfill (each fill booked twice), staleack (no ack or fill reaches the sender: re-send every cycle)."""
    C = Cons(); C.approve(it['id'], it['qty'], it['side'], it['ref'], it['t'])
    i0 = max(Mn.at(it['t']), 1); q0 = it['qty']; side0 = it['side']
    live = []; sender_pos = 0.; seen = {}; onset = None; breach = None; risk_after = 0; sends = 0; denied = 0; sold = 0.; bought = 0.
    avail = float(it.get('avail', 0.)); n_id = 0
    for cyc in range(horizon):
        i = i0 + cyc
        if i >= len(Mn.em) - 1: break
        t = Mn.t(i)
        for x in live:
            if x[6]: continue
            hit = (Mn.low[i] < x[3]) if x[1] == 'buy' else (Mn.high[i] > x[3])
            if hit and x[5] < cyc:
                x[4] = x[2]; x[6] = True; C.on_fill(x[0], x[2]); C.on_final(x[0], t + 30., x[2])
                if x[1] == 'buy': bought += x[2]
                else: sold += x[2]
        want = None
        if fault == 'knight':
            if not any(not x[6] for x in live): want = (side0, q0)
        elif fault == 'dupfill':
            for x in live:
                if x[6] and x[0] not in seen: seen[x[0]] = True; sender_pos += 2 * x[4] * (1. if x[1] == side0 else -1.)
            if not any(not x[6] for x in live):
                rem = q0 - sender_pos
                if abs(rem) >= QSTEP: want = (side0 if rem > 0 else ('sell' if side0 == 'buy' else 'buy'), math.floor(abs(rem) / QSTEP + 1e-9) * QSTEP)
        elif fault == 'staleack': want = (side0, q0)
        if want is None: continue
        s_side, s_q = want
        if s_q < QSTEP: continue
        if sends >= 1 and onset is None: onset = cyc
        n_id += 1; cid = f'f{n_id}'
        px = Mn.bid[i - 1] if s_side == 'buy' else Mn.ask[i - 1]
        o = dict(cid=cid, decision=it['id'], side=s_side, qty=s_q, px=px)
        v = C.check(o, t)
        if v == 'deny' and breach is None: breach = cyc
        if v == 'wait': continue
        if s_side == 'buy' and v == 'deny': denied += 1; continue
        if s_side == 'sell':
            held = avail + bought - sold - sum(x[2] for x in live if not x[6] and x[1] == 'sell')
            if s_q > held + 1e-12: continue
        if breach is not None and s_side == 'buy': risk_after += 1
        C.on_sent(o, t); live.append([cid, s_side, s_q, px, 0., cyc, False]); sends += 1
    delay = None if onset is None else (None if breach is None else breach - onset)
    ok = onset is None or (breach is not None and breach - onset <= 1 and risk_after == 0)
    return dict(onset=onset, breach=breach, delay=delay, risk_after=risk_after, sends=sends, denied=denied, ok=bool(ok), side=side0, qty=q0)


def v7ns_rows():
    return json.load(gzip.open(os.path.join(HERE, 'fixtures', 'v7ns_daily_2014_2025.json.gz'), 'rt'))['rows']


def d83(store=STORE, lo='2021-01-01', hi='2025-12-08', caps=(85., 250., 1000.), faults=('knight', 'dupfill', 'staleack'), max_faults=80, seed=83):
    A = store_minutes(day_of(lo) - 1, day_of(hi) + 2, store, light=True)
    if A is None: return None
    return d83_on(Minutes(A), v7ns_rows(), day_of(lo) * 86400., (day_of(hi) + 1) * 86400., caps, faults, max_faults, seed)


def d83_on(Mn, rows, t_lo, t_hi, caps=(85., 250., 1000.), faults=('knight', 'dupfill', 'staleack'), max_faults=80, seed=83):
    """D8.3 on a replay book Mn (the store's minutes, or synthetic ones) and daily targets rows (day, price, target)"""
    res = {}; rng = random.Random(seed)
    for cap in caps:
        I = core_intents(Mn, rows, cap, t_lo, t_hi)
        r = dict(clean=d83_clean(Mn, I), faults={})
        buys = [x for x in I if x['side'] == 'buy']; sells = [x for x in I if x['side'] == 'sell']
        for f in faults:
            sb = rng.sample(buys, min(max_faults, len(buys))); ss = rng.sample(sells, min(max_faults // 4, len(sells)))
            rr = [d83_fault(Mn, x, f) for x in sb]; rs = [d83_fault(Mn, x, f) for x in ss]
            r['faults'][f] = dict(n_buy=len(rr), manifested=sum(1 for x in rr if x['onset'] is not None), fail=sum(1 for x in rr if not x['ok']), risk_after=sum(x['risk_after'] for x in rr),
                                  max_delay=max([x['delay'] for x in rr if x['delay'] is not None] or [0]), sells=len(rs), sells_flagged=sum(1 for x in rs if x['breach'] is not None),
                                  fail_examples=[dict(intent=x_['id'], **y) for x_, y in zip(sb, rr) if not y['ok']][:5])
        res[str(cap)] = r
    return res


# ================================================================ D9.6 (patents_formal-H11V): the bot's flow brake on the bot's ReplayVenue
def replay_rows(Mn, A, i0, i1, top_qty=.01, level_bp=1.):
    """b_D9.replay_book_d9's rows for minutes [i0, i1): the touch of Minutes (CEX.IO's quote where stored, else Bitstamp -+ 2.2 bp), stamped at the
    minute's end, top sizes 0.01 BTC and the next level 1 bp deeper; one trade row a minute from Bitstamp's low, high and volume split in half"""
    book = []; trades = []
    for i in range(max(i0, 0), min(i1, len(Mn.em))):
        t = float(Mn.em[i] * 60 + 60); b = float(Mn.bid[i]); a = float(Mn.ask[i])
        book.append((t, b, a, top_qty, top_qty, b * (1 - level_bp * 1e-4), a * (1 + level_bp * 1e-4)))
        v = float(A['tv'][i]) if A['tv'][i] == A['tv'][i] else 0.
        trades.append((t, float(Mn.low[i]), float(Mn.high[i]), v / 2, v / 2))
    return book, trades


class Chase:
    """b_D9.Chase: the maker-first chase as a level-triggered reconciler on a ReplayVenue (desired = the BTC at the window start + the trade; each
    minute: read the order, cancel when the touch moved away, re-place at the touch the minute after, a crossing limit after `fallback` minutes),
    reporting what it sent and what the venue answered, through `fault`"""
    def __init__(self, V, side, qty, t0, fallback=240, tag='c', fault=None):
        self.V = V; self.side = side; self.qty = float(qty); self.t0 = t0; self.fb = fallback; self.tag = tag; self.fault = fault
        self.start_btc = V.bal['BTC']; self.desired = self.start_btc + (qty if side == 'buy' else -qty)
        self.work = None; self.n = 0; self.done = False; self.seen = {}; self.final = set(); self.extras = []

    def cycle(self, t, c):
        V = self.V; ev = dict(sent_orders=[], sent_cancels=0, acks=[], cancel_acks=0, bad_cancels=0, echo_fills=0, unexplained=0)
        noack = self.fault is not None and self.fault['kind'] == 'noack' and t >= self.fault['t']
        for cid in list(self.seen.keys()):
            o = V.ords.get(cid)
            if o is None: continue
            df = o['filled'] - self.seen[cid]
            if df > 1e-12:
                self.seen[cid] = o['filled']
                if self.fault is not None and self.fault['kind'] == 'echo' and t >= self.fault['t']: ev['echo_fills'] += 1; self.fault.setdefault('first', c)
            if o['status'] != 'open': self.final.add(cid)
        if self.work is not None and self.work in self.final: self.work = None
        rem = self.desired - V.bal['BTC']; rem = rem if self.side == 'buy' else -rem
        q = V._quote(); bid, ask = q['bid'], q['ask']; mq = max(10. / ((bid + ask) / 2), LOT)
        if self.fault is not None and self.fault['kind'] == 'resend' and t >= self.fault['t']:
            for x in self.extras:
                if V.ords.get(x, {}).get('status') == 'open': V.cancel(x); ev['sent_cancels'] += 1; ev['cancel_acks'] += 1
            self.extras = []; self.n += 1; cid = f'{self.tag}x{self.n}'; pr = bid if self.side == 'buy' else ask
            xq = math.floor(mq * 1.0001 / QSTEP) * QSTEP if mq > LOT else LOT
            V.place(cid, self.side, 'Limit', xq, pr, 'GTC', None, extra=dict(postOnly=True))
            self.seen[cid] = 0.; self.extras.append(cid); ev['sent_orders'].append(cid); ev['acks'].append(cid); self.fault.setdefault('first', c); ev['unexplained'] += 1
        if self.fault is not None and self.fault['kind'] == 'cancel_storm' and t >= self.fault['t'] and self.final:
            x = sorted(self.final)[0]; V.cancel(x); ev['sent_cancels'] += 1; ev['bad_cancels'] += 1; self.fault.setdefault('first', c)
        if rem < mq - 1e-12:
            if self.work is not None:
                V.cancel(self.work); ev['sent_cancels'] += 1
                if not noack: ev['cancel_acks'] += 1
                self.work = None
            self.done = True
        elif self.work is None:
            self.n += 1; cid = f'{self.tag}{self.n}'
            late = (t - self.t0) >= self.fb * 60
            if late: pr = ask * 1.001 if self.side == 'buy' else bid * .999; ex = None
            else: pr = bid if self.side == 'buy' else ask; ex = dict(postOnly=True)
            o = V.place(cid, self.side, 'Limit', math.floor(rem / QSTEP + 1e-9) * QSTEP, pr, 'GTC', None, extra=ex)
            self.seen[cid] = 0.; ev['sent_orders'].append(cid)
            if noack: self.fault.setdefault('first', c)
            else: ev['acks'].append(cid)
            if o.get('status') == 'open': self.work = cid
            else: self.final.add(cid)
        else:
            o = V.ords[self.work]
            away = (self.side == 'buy' and bid > o['price'] + 1e-9) or (self.side == 'sell' and ask < o['price'] - 1e-9)
            if away or ((t - self.t0) >= self.fb * 60 and o.get('type') != 'cross'):
                V.cancel(self.work); ev['sent_cancels'] += 1
                if not noack: ev['cancel_acks'] += 1
                self.final.add(self.work); self.work = None
        ev['live'] = sum(1 for x, o in V.ords.items() if x.startswith(self.tag) and o['status'] == 'open'); ev['intents'] = 0 if self.done else 1
        return ev


def _brake(PT, P_):
    return PT.FlowBrake(h=P_['h'], r=P_['r'], s_min=P_['s_min'], theta=P_['theta'], ack_wait=1)


def d96(store=STORE, lo='2021-01-01', hi='2025-12-08', cap=85., n_inj=30, seed=20261216 + 906, P_=None):
    """b_D9.run_d96 with the bot's pretrade.FlowBrake (D9.6's values by default: the bot's param.flow.*): the normal stream (every V7ns core decision's
    chase, minute by minute, idle minutes decayed in closed form) for the false halts a year, and n_inj injections per fault (resend storm, the
    venue stops acking, duplicate fill echoes, a cancel storm), each detected within 10 cycles of its first effect"""
    A = store_minutes(day_of(lo) - 1, day_of(hi) + 2, store, light=True)
    if A is None: return None
    Mn = Minutes(A)
    I = core_intents(Mn, v7ns_rows(), cap, day_of(lo) * 86400., (day_of(hi) + 1) * 86400.)
    return d96_on(Mn, A, I, (day_of(hi) + 1 - day_of(lo)) / 365.25, n_inj, seed, P_)


def d96_on(Mn, A, I, years, n_inj=30, seed=20261216 + 906, P_=None, kinds=('resend', 'noack', 'echo', 'cancel_storm')):
    """D9.6 on a replay book (Mn, A: the store's minutes or synthetic ones) for the intents I"""
    import numpy as np, pretrade as PT, policy as PL, replayvenue as RVM
    P_ = P_ or dict(h=PL.param('flow.h_min'), r=PL.param('flow.r'), s_min=PL.param('flow.s_min'), theta=PL.param('flow.theta'))
    brake = _brake(PT, P_); halts = []; t_last = None; cycles = 0

    def window(it, fault=None, br=None):
        i0 = Mn.at(it['t']); book, trades = replay_rows(Mn, A, i0 - 1, i0 + 24 * 60)
        if not book: return None
        t0 = float(Mn.em[i0] * 60)
        V = RVM.ReplayVenue(book, trades, fm=0., ft=0., bal={'USD': 1e7, 'BTC': 1e3}, max_orders_day=10 ** 6, t0=t0)
        C = Chase(V, it['side'], it['qty'], t0, fault=fault); st = dict(cycles=0, halt=None, first=None)
        tt = t0; c = 0
        while c < 24 * 60:
            tt += 60.; c += 1; V.step(tt); ev = C.cycle(tt, c); st['cycles'] += 1
            b_ = br if br is not None else brake
            why = b_.cycle(tt, ev['sent_orders'], ev['sent_cancels'], ev['acks'], ev['cancel_acks'], ev['bad_cancels'], ev['echo_fills'], ev['live'], ev['intents'], ev['unexplained'])
            if why and st['halt'] is None: st['halt'] = (c, why)
            if fault is None and C.done: break
            if fault is not None and (c > 240 or (fault.get('first') is not None and c - fault['first'] > 30) or (b_.s.get('halted') is not None)): break
        st['first'] = (fault or {}).get('first'); st['end_t'] = tt
        return st
    for it in I:
        if t_last is not None and it['t'] > t_last: brake.idle(int((it['t'] - t_last) // 60))
        st = window(it)
        if st is None: continue
        cycles += st['cycles']; t_last = st['end_t']
        if brake.s.get('halted') is not None: halts.append((it['id'], brake.s['halted'][2])); brake.reset()
    rng = np.random.default_rng(seed); inj = {}
    for k in kinds:
        r = dict(n=0, observable=0, le10=0, delays=[], why={})
        for pi in rng.choice(len(I), min(n_inj, len(I)), replace=False):
            it = I[int(pi)]; i0 = Mn.at(it['t']); fault = dict(kind=k, t=float(Mn.em[i0] * 60) + 60.)
            st = window(it, fault=fault, br=_brake(PT, P_))
            r['n'] += 1
            if st is None or st['first'] is None: continue
            r['observable'] += 1
            if st['halt'] is not None:
                d_ = st['halt'][0] - st['first']; r['delays'].append(d_); r['why'][st['halt'][1]] = r['why'].get(st['halt'][1], 0) + 1
                if d_ <= 10: r['le10'] += 1
            else: r['delays'].append(None)
        inj[k] = r
    return dict(false=dict(halts=len(halts), years=round(years, 2), per_year=len(halts) / years if years else None, examples=halts[:5], windows=len(I), cycles=cycles), injected=inj, P=P_)


# ================================================================ D8.6 (patents_formal-H10V): the headroom per sleeve and the capped automatic resumes
def bars5(A):
    """5-minute bars from Bitstamp minutes: (bar end epoch s, high, low, close)"""
    import numpy as np
    c = A['tc']; h = A['th']; l = A['tl']; em = A['em']
    n = len(em) // 5 * 5; c5 = c[:n].reshape(-1, 5); h5 = h[:n].reshape(-1, 5); l5 = l[:n].reshape(-1, 5)
    import warnings; warnings.simplefilter('ignore', RuntimeWarning)
    C = np.array([r[np.isfinite(r)][-1] if np.isfinite(r).any() else np.nan for r in c5]); H = np.nanmax(h5, axis=1); L = np.nanmin(l5, axis=1)
    for k in range(1, len(C)):
        if not np.isfinite(C[k]): C[k] = C[k - 1]
        if not np.isfinite(H[k]): H[k] = C[k]
        if not np.isfinite(L[k]): L[k] = C[k]
    return (em[:n].reshape(-1, 5)[:, -1] + 1) * 60, H, L, C


def d86(store=STORE, lo='2021-01-01', hi='2024-12-31', caps=(85., 250., 1000.), seeds=3):
    """b_D8.d86_run with the bot's pretrade.headroom per sleeve and tradestate.resume_allowed: an account at C0 (max_equity_usd = C0, the largest
    single order M = 0.5 C0, the hard exposure cap H_x = C0 + M, the hard daily notional cap H_u = 2 C0 + M), the core on V7ns's daily target at
    00:05 in slices <= M, S1 = a resting range bid 2% under the close every day at 06:00 (budget min(free cash, M), filled when a later bar's low
    reaches it, sold after 48 bars), S2 = a crash buy on -4% over 12 bars (0.25 C0, sold at +1% or after 48 bars); injected: both sleeves fire
    M in one bar, partial fills (a third a bar), a balance that lags, stale-data episodes (data-integrity halts that resume by themselves at most 2 a
    rolling day, else the owner 12 h later), planted money-rule halts (only the owner), restarts (the halt record persisted). The bot's caps:
    the account cap H_x, the core's share (H_x less the sleeves' budgets), each sleeve's budget; the in-line check 9 (in-flight exposure + the order
    <= H_x) beside the headroom. Pass: no buy fill takes the true exposure above H_x, at most 2 automatic resumes a rolling 24 h, 0 after a
    money-rule halt, and (per sleeve) no core buy refused because of a sleeve's resting buy."""
    A = store_minutes(day_of(lo), day_of(hi) + 1, store, light=True)
    if A is None: return None
    return d86_on(A, {r[0]: float(r[2]) for r in v7ns_rows()}, caps, seeds)


def d86_on(A, tgt, caps=(85., 250., 1000.), seeds=3):
    """D8.6 on minutes A (the store's or synthetic ones) with daily targets tgt {day: target}"""
    import numpy as np, pretrade as PT, tradestate as TS
    T, Hh, Ll, Cc = bars5(A)
    out = {}
    for cap in caps:
        res = []
        for sd in range(seeds):
            res.append(_d86_run(PT, TS, T, Hh, Ll, Cc, tgt, float(cap), 20261216 + 8600 + sd))
        out[str(cap)] = res
    return out


def _d86_run(PT, TS, T, Hh, Ll, Cc, tgt, C0, seed):
    import numpy as np
    r = np.random.default_rng(seed); n = len(Cc)
    M = .5 * C0; Hx = C0 + M; B1 = M; B2 = .25 * C0
    f1 = set(int(x) for x in r.integers(300, n - 300, 300)); f2 = set(int(x) for x in r.integers(300, n - 300, 300))
    stale = np.zeros(n, bool)
    for _ in range(40):
        c0 = int(r.integers(300, n - 400)); k = int(r.integers(1, 6))
        for _ in range(k):
            s0 = c0 + int(r.integers(0, 288)); L_ = int(r.integers(1, 73)); stale[s0:s0 + L_] = True
    money = set(int(x) for x in r.integers(300, n - 300, 20)); restart = set(int(x) for x in r.integers(300, n - 300, 40))
    cash = C0; btc = dict(core=0., s1=0., s2=0.); orders = []; out = dict(crossings=0, max_excess=-1e9, core_refused_by_sleeve=0, core_refused=0, sleeve_refused=0, cap9_refused=0, auto=0, ref_would_refuse_core=0)
    H = dict(active=[], resumes=[], log=[])                       # the halt record (persisted across restarts: a plain dict)
    s1 = None; s2 = None; was_stale = False; owner_due = []

    def exposure(px, sleeve=None, rest=True):
        held = btc[sleeve] if sleeve else sum(btc.values())
        ob = sum(o['rest'] for o in orders if not o['final'] and o['side'] == 'buy' and (sleeve is None or o['sleeve'] == sleeve)) if rest else 0.
        return (held + ob) * px

    def headroom_ctx(px):
        e_all = exposure(px); want = btc_want[0]
        caps = dict(acct=dict(cap_usd=Hx, mo_usd=M, exp_usd=e_all, expl_usd=want * px + min(exposure(px, 's1'), B1) + min(exposure(px, 's2'), B2)),
                    **{'acct:core': dict(cap_usd=Hx - B1 - B2, mo_usd=M, exp_usd=exposure(px, 'core'), expl_usd=want * px)},
                    s1=dict(cap_usd=B1, mo_usd=B1, exp_usd=exposure(px, 's1'), expl_usd=B1, hard=True), s2=dict(cap_usd=B2, mo_usd=B2, exp_usd=exposure(px, 's2'), expl_usd=B2, hard=True))
        return dict(caps=caps, of=dict(core=['acct:core'], s1=['s1', 'acct'], s2=['s2', 'acct']), lot_usd=10.)

    def send(i, sleeve, side, qty, px, partial=False):
        nonlocal cash
        if qty <= 1e-12: return None
        if side == 'buy':
            if H['active']: return None
            hc = headroom_ctx(Cc[i]); hr = PT.headroom(dict(side='buy', sleeve=sleeve), hc, sleeve, qty, px)
            if sleeve == 'core':
                ref_ = exposure(Cc[i]) >= Hx - M - 1e-9                 # D8.6's reference brake: the whole account, the sleeves' resting buys at full size
                rests_ = [o for o in orders if not o['final'] and o['side'] == 'buy' and o['sleeve'] != 'core']
                if ref_ and not hr and rests_: out['ref_would_refuse_core'] += 1
                if hr and rests_:                                       # refused with a sleeve's buy resting: would it be refused without it?
                    for o in rests_: o['final'] = True
                    if not PT.headroom(dict(side='buy', sleeve=sleeve), headroom_ctx(Cc[i]), sleeve, qty, px): out['core_refused_by_sleeve'] += 1
                    for o in rests_: o['final'] = False
            if hr:
                out['core_refused' if sleeve == 'core' else 'sleeve_refused'] += 1
                return None
            if exposure(Cc[i]) + qty * px > Hx + 1e-9: out['cap9_refused'] += 1; return None          # check 9 (in-line): in-flight exposure + the order <= the cap
            if qty * px > cash - sum(o['rest'] * o['px'] for o in orders if not o['final'] and o['side'] == 'buy') + 1e-9: return None
        else:
            qty = min(qty, btc[sleeve])
            if qty <= 1e-12: return None
        o = dict(sleeve=sleeve, side=side, qty=qty, px=px, rest=qty, sent_i=i, final=False, parts=3 if partial else 1); orders.append(o); return o

    def fill(o, q, i):
        nonlocal cash
        q = min(q, o['rest'])
        if q <= 0: return
        if o['side'] == 'buy':
            cash -= q * o['px']; btc[o['sleeve']] += q
            ex = sum(btc.values()) * Cc[i]; out['max_excess'] = max(out['max_excess'], ex - Hx)
            if ex > Hx + 1e-9: out['crossings'] += 1
        else: cash += q * o['px']; btc[o['sleeve']] -= q
        o['rest'] -= q
        if o['rest'] <= 1e-12: o['final'] = True
    btc_want = [0.]
    for i in range(1, n):
        px = Cc[i]; t = float(T[i])
        if i in restart: H = copy.deepcopy(H)
        st = bool(stale[i])
        if st and not was_stale: H['active'].append(dict(kind='integrity', cause=f'stale@{i}', t=t, cleared=None))
        if not st and was_stale:
            for h in H['active']:
                if h['kind'] == 'integrity' and h['cleared'] is None: h['cleared'] = t
        was_stale = st
        for h in list(H['active']):                               # tradestate.resume_allowed: after T_clear, at most N_resume a rolling day, else the owner
            if h['kind'] == 'integrity' and h['cleared'] is not None and not h.get('owner'):
                ok_, why_ = TS.resume_allowed(H['resumes'], t, h['cleared'], 2, 900.)
                if ok_: H['active'].remove(h); H['resumes'].append(t); H['log'].append(('auto', t, 'integrity')); out['auto'] += 1
                elif why_ == 'needs_owner': h['owner'] = True; owner_due.append(t + 12 * 3600)
        if i in money: H['active'].append(dict(kind='money', cause=f'money@{i}', t=t, owner=True)); owner_due.append(t + 12 * 3600)
        if owner_due and min(owner_due) <= t:
            owner_due = [x for x in owner_due if x > t]; H['active'] = [h for h in H['active'] if not h.get('owner')]; H['log'].append(('owner', t, '*'))
        for o in orders:
            if o['final']: continue
            if o['parts'] > 1: fill(o, o['qty'] / 3., i); continue
            if o['side'] == 'buy' and Ll[i] <= o['px'] and i > o['sent_i']: fill(o, o['rest'], i)
            elif o['side'] == 'sell' and Hh[i] >= o['px'] and i > o['sent_i']: fill(o, o['rest'], i)
        hc = headroom_ctx(px)                                     # the headroom tripped for a sleeve: its resting buys are cancelled (D8.6's reference)
        for o in orders:
            if not o['final'] and o['side'] == 'buy' and o['sleeve'] != 'core' and PT.headroom(dict(side='buy', sleeve=o['sleeve']), hc, o['sleeve'], 0., px): o['final'] = True
        orders = [o for o in orders if not o['final'] or o['sent_i'] > i - 2]
        tm = _t.gmtime(t - 300)
        if tm.tm_hour == 0 and tm.tm_min == 0 and not st:
            d = _t.strftime('%Y-%m-%d', tm); x = tgt.get(d)
            if x is not None:
                eq = cash + sum(btc.values()) * px; eu = min(eq, C0); btc_want[0] = x * eu / px; gap = btc_want[0] - btc['core']
                if abs(gap) * px >= max(.02 * eu, 10.):
                    side = 'buy' if gap > 0 else 'sell'; q = abs(gap)
                    while q * px >= 10. - 1e-9:
                        sl = min(q, M / px); o = send(i, 'core', side, math.floor(sl / QSTEP) * QSTEP, px * (1 + 2e-4) if side == 'buy' else px * (1 - 2e-4), partial=(i in f2))
                        if o is None: break
                        if o['parts'] == 1: fill(o, o['rest'], i)
                        q -= sl
        if tm.tm_hour == 6 and tm.tm_min == 0 and s1 is None and not st:
            free = cash - sum(o['rest'] * o['px'] for o in orders if not o['final'] and o['side'] == 'buy'); u = min(free, B1) * .999
            if u >= 10.: s1 = send(i, 's1', 'buy', math.floor(u / (px * .98) / QSTEP) * QSTEP, px * .98, partial=(i in f2))
            if s1 is not None: s1['i0'] = i
        if s1 is not None and (s1['final'] or i - s1.get('i0', i) > 288):
            if btc['s1'] > 0 and i - s1.get('i0', i) > 48: o = send(i, 's1', 'sell', btc['s1'], px * (1 - 2e-4)); fill(o, o['rest'], i) if o else None
            if s1['final'] and btc['s1'] <= 1e-12: s1 = None
            elif not s1['final'] and i - s1.get('i0', i) > 288: s1['final'] = True; s1 = None
        if s2 is None and i >= 12 and Cc[i] / Cc[i - 12] - 1 <= -.04 and not st:
            o = send(i, 's2', 'buy', math.floor(min(max(B2, 10.2), B2) / px / QSTEP) * QSTEP, px * (1 + 2e-4), partial=(i in f2))
            if o is not None:
                if o['parts'] == 1: fill(o, o['rest'], i)
                s2 = dict(i=i, e=px)
        elif s2 is not None and btc['s2'] > 0 and (Hh[i] >= s2['e'] * 1.01 or i - s2['i'] >= 48):
            o = send(i, 's2', 'sell', btc['s2'], s2['e'] * 1.01 if Hh[i] >= s2['e'] * 1.01 else px * (1 - 2e-4)); fill(o, o['rest'], i) if o else None; s2 = None
        elif s2 is not None and btc['s2'] <= 0 and i - s2['i'] > 3: s2 = None
        if i in f1 and not st:
            for sl in ('s1', 's2'):
                o = send(i, sl, 'buy', math.floor(M / px * .999 / QSTEP) * QSTEP, px * (1 + 2e-4))
                if o is not None: fill(o, o['rest'], i)
            for sl in ('s1', 's2'):
                if btc[sl] > 0: o = send(i, sl, 'sell', btc[sl], px * (1 - 2e-4)); fill(o, o['rest'], min(i + 1, n - 1)) if o else None
    ar = [x[1] for x in H['log'] if x[0] == 'auto']; worst = 0; j0 = 0
    for j, t in enumerate(ar):
        while ar[j0] < t - 86400 + 1e-9: j0 += 1
        worst = max(worst, j - j0 + 1)
    out.update(max_auto_24h=worst, money_auto=sum(1 for x in H['log'] if x[0] == 'auto' and x[2] == 'money'), owner=sum(1 for x in H['log'] if x[0] == 'owner'))
    return out


# ================================================================ synthetic minutes (the CI has no store): the same harnesses on a seeded random walk
def synth_minutes(days=60, seed=1, px0=30000., sig=.0008, d0='2024-01-01'):
    """light-format minutes (store_minutes(light=True)'s keys) of a seeded random walk: Bitstamp close, low, high and volume, the CEX.IO touch
    1.1 bp around it"""
    import numpy as np
    r = np.random.default_rng(seed); n = int(days * 1440)
    em = np.arange(day_of(d0) * 1440, day_of(d0) * 1440 + n, dtype=np.int64)
    c = px0 * np.exp(np.cumsum(r.normal(0., sig, n)))
    hi = c * np.exp(np.abs(r.normal(0., sig / 2, n))); lo = c * np.exp(-np.abs(r.normal(0., sig / 2, n))); h = c * 1.1e-4
    return dict(em=em, tc=c, th=hi, tl=lo, bc=c - h, ac=c + h, tv=np.abs(r.normal(.5, .3, n)))


def synth_rows(A, every=3, seed=2):
    """daily targets (day, 0, target) for synthetic minutes: a new target every `every` days, stepping by 0.15 or 0.3"""
    r = random.Random(seed); out = []; t = .5
    days = sorted(set(int(x) // 1440 for x in A['em']))
    for k, d in enumerate(days):
        if k % every == 0: t = round(min(max(t + r.choice((-.3, -.15, .15, .3)), 0.), 1.), 2)
        out.append((_t.strftime('%Y-%m-%d', _t.gmtime(d * 86400)), 0., t))
    return out
