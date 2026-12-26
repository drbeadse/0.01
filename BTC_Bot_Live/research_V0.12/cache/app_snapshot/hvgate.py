#!/usr/bin/env python3
"""V0.11 stage 1, batch H61 (the owner's decision, task 61): what the harvest's R3 test gate costs or saves, measured on live prices.

Since V0.08 (live.safety.hv_test_gate) the real harvest takes no new buy while its own pre-registered test (R3: registry.recheck at the
price now) fails; the open lots keep their sells. The V0.10 field run showed the gate closed for days while the page only said "no buy".
This module measures the gate. It is never the gate itself: nothing here sends, cancels or sizes a real order, and nothing here can deny
or delay one. The executor (livebot.LiveBot._hv_gate) calls it on paper state only; the engine judges and proposes.

H61-1  The gate ledger (live.safety.hv_gate_ledger, on by default: a record and a display). When the gate closes on the real ladder, a
       paper twin of that ladder (its lots, cash, anchor and number of lots at that moment) keeps buying on live prices with the
       measured fill model below. Each lot the twin buys is a buy the gate skipped. The executor writes it once to the block ledger as a
       what-would-have-happened record (code hv_test_would, with the dollars and the fill price), and the gap audit prices it like every
       gate. The panel shows how many buys were skipped, their dollars and what they are worth now (open lots at the price now less the
       maker fee, closed ones at their target), and the level the real ladder buys at when the test passes. The episode ends when the
       test passes again or the harvest leaves real money. The last 20 episodes are kept.
       Fix round (the verifier's findings): an episode ends only when the gate stayed open HOLD_S (dated when it opened) or the real
       ladder bought a lot (its seq moved), at once when the harvest or the account leaves real money or hv_test_gate is off; one the ledger
       did not watch (its switch off meanwhile, or the previous run went on STALE_S after the twin's last step) is closed as stale;
       closed_since is the start of the closure as the block ledger shows it; the twin stops (or holds its resting buy) where another gate
       of the real ladder would, keeps N as the real ladder does (n_sticky) and takes the promoted minimum target; repair() drops a
       damaged part of the paper state.
H61-2  The buying shadow (live.safety.hv_buy_shadow: off | shadow, default shadow). Two paper ladders start together with the shadow
       budget, on the same live prices and the same fill model. 'gated' stops new buys while R3 fails, as real money does; 'buy' keeps
       buying. Their daily values are loop families (hv_r3_gated, hv_r3_buy). On the loop's fixed evaluation dates (loop.RULES_L4:
       every 28 days from 2027-01-10) rule G1 below judges 'buy' against 'gated'. If the gate costs money, the engine writes a proposal
       for the owner and sends it. A proposal is never applied: only the owner changes the gate.
H61-3  The softened gate (live.safety.hv_soft_gate: off | shadow, default shadow). A third paper ladder, 'soft', buys a quarter of the
       lot while R3 fails and its t is not significantly negative (t > T_SIG), and stops only when it is. Family hv_r3_soft. G1 judges it
       against 'gated', and it is counted in the trial register. Real money only through an approved proposal: 'on' is not a value of the
       switch in this version.
A ladder started later than 'gated' (its switch turned on later) starts as a copy of 'gated' at that moment, so the two share their
history and differ only by the gate's rule from then on.

The measured fill model (fills()): a paper fill is what the real executor's order would have got.
  buy at the level      the real ladder rests a limit buy at the level once the level is under the ask (placed in one step, it can fill
                        from the next one; a level that moves by more than 0.5% is re-priced, as livebot does). It fills when the
                        lowest ask of a step is under level x (1 - through), at the level, paying the account's maker fee as its own
                        fills measured (livebot.fee_model: balance-checked fills; declared or 0.25% while nothing is measured)
  buy at the market     a level already above the ask when the buy is placed (a flat ladder's anchor is old, the ladder starts or the
                        gate opens under it; livebot hv_px_market): it buys at the ask, paying the taker fee as measured
  sell at the target    the lot's sale rests at its target. It fills when the highest bid of the step is above target x (1 + through),
                        at the target, paying the maker fee
  through               the trade-through a resting order needs: the frozen rule's 0.05% (harvest.EPS), widened to 0.10% when the
                        fill audit (fills.FillAudit: levels followed trade by trade on the live tape, 200 graded) confirms under 90% of
                        the bar rule's fills, and to 0.15% under 75% (the pessimistic model of scensim)
  quarter under the     the exchange's minimum (at the price, with 2% margin) is a physical limit. A quarter lot under it is raised to
  minimum               the minimum and never above the full lot (counted as min_raised). Without that, a softened gate could not
                        buy at a small budget at all (at 100$ the rule's lot is about one minimum).
The same paper rule as the harvest otherwise (harvest.Ladder: the level, the lot size, the target and its floor).

Rule G1 (written 2026-12-17, before any live result of it; RULE below):
  data          the daily values of the ladders in the loop ledger, on the days both compared ladders have one, strictly after the UTC
                day the later of the two (re)started (a ladder turned off and on again, or forked, starts a new comparison)
  when          only on a fixed evaluation date (loop.Loop.eval_due, rules L4). Between two dates the standing is provisional and does
                nothing
  evidence      at least min_closed_days days on which the R3 gate was closed (else the ladders are the same ladder: nothing to judge)
                and min_days days of both
  test          the daily excess return of the variant over 'gated': seqtest.judge (anytime-valid mixture SPRT, r = 0.1), alpha 0.05
                split over the two comparisons (Bonferroni: 0.025 each)
  verdict       'costs' (the gate costs money): the variant is ahead and the test passes; 'saves': the reversed test passes; else
                'undecided'. 'costs' writes a proposal with its evidence (days, closed days, the gap in points, the mean in basis points
                a day, the e-value, both drawdowns, the trial count of the family and the haircut t). It is never applied.
Nothing here places an order, reads a key or opens the network."""
import copy, json, math, time

import harvest as HV

WRITTEN = '2026-12-17'
T_SIG = -1.96                   # R3's t at or under this is significantly negative (two-sided 5%)
SOFT_SIZE = .25                 # the softened gate's lot while R3 fails with t > T_SIG
VARIANTS = ('gated', 'buy', 'soft')
FAM_KEY = dict(gated='hv_r3_gated', buy='hv_r3_buy', soft='hv_r3_soft')
RULE = dict(version='G1', written=WRITTEN, alpha=.05, n_compare=2, mix_r=.1, min_days=28, min_closed_days=7, t_sig=T_SIG, soft_size=SOFT_SIZE)
THROUGH = (HV.EPS, .001, .0015)         # the trade-through: the rule's, the audit says 75-90%, the audit says under 75%
AUDIT_NEED = 200
KEEP_EPISODES = 20
KEEP_SKIPPED = 400
HOLD_S = 1800.                  # fix round: the gate must stay open this long (or the real ladder buy) before an episode ends (R3 flaps near t=2.4)
STALE_S = 900.                  # fix round: the previous run went on this long after the twin's last step: the ledger was off (the episode is stale)
V_HE = dict(gated='עם השער (כמו בכסף אמיתי)', buy='קונה גם כשהמבחן נכשל', soft='שער מרוכך: רבע מנה כשהמבחן נכשל, עצירה רק כש-t שלילי מובהק')
CODE_HE = dict(r3_ok='המבחן עובר: מנה מלאה', r3_fail='המבחן נכשל: אין קנייה', buy='קונה תמיד', r3_soft='המבחן נכשל, t לא שלילי מובהק: רבע מנה',
               r3_sig_neg='t שלילי מובהק: אין קנייה', r3_no_t='המבחן נכשל ואין t: אין קנייה')
VERDICT_HE = dict(costs='השער עולה כסף', saves='השער חוסך כסף', undecided='לא הוכרע', no_evidence='אין ראיה: השער כמעט לא היה סגור', too_few='מעט מדי ימים')


def _f(x, d=None):
    try:
        v = float(x); return v if v == v else d
    except Exception: return d


# ---------------------------------------------------------------- the gate of each variant
def r3_of(test):
    """(passed, t) of a recheck answer (livebot._hv_test_now): passed True / False / None (None: no recheck, or the re-mark is not valid)"""
    if not isinstance(test, dict): return None, None
    return test.get('passed'), _f(test.get('t'))


def size_for(variant, test):
    """(the share of the rule's lot this variant buys now, the reason code). 'gated' is the real gate (V0.08): no buy only when the
    recheck says passed False. 'soft' (H61-3): a quarter while it fails with t > T_SIG, none at or under it or without a t."""
    p, t = r3_of(test)
    if variant == 'buy': return 1., 'buy'
    if p is not False: return 1., 'r3_ok'
    if variant == 'gated': return 0., 'r3_fail'
    if t is None: return 0., 'r3_no_t'
    if t <= T_SIG: return 0., 'r3_sig_neg'
    return SOFT_SIZE, 'r3_soft'


# ---------------------------------------------------------------- the measured fill model
def fills(fee_model=None, audit=None):
    """the fill model's numbers: maker and taker fee (the account's measured ones), the trade-through, and where each comes from"""
    fm = fee_model or {}
    mk = _f(fm.get('maker'), _f(fm.get('rate'), .0025)); tk = _f(fm.get('taker'), mk)
    th = THROUGH[0]; src = 'ה-0.05% של הכלל (harvest.EPS)'; agree = None
    a = audit or {}
    if (a.get('filled') or 0) >= AUDIT_NEED and a.get('agree_pct') is not None:
        agree = float(a['agree_pct'])
        if agree < 75: th = THROUGH[2]; src = f'בדיקת המילוי על הטייפ: {agree:.0f}% מהמילויים אושרו (מתחת ל-75%)'
        elif agree < 90: th = THROUGH[1]; src = f'בדיקת המילוי על הטייפ: {agree:.0f}% מהמילויים אושרו (75%-90%)'
        else: src = f'בדיקת המילוי על הטייפ: {agree:.0f}% מהמילויים אושרו'
    return dict(maker=mk, taker=tk, through=th, agree_pct=agree, src_maker=fm.get('source') or 'מוצהר', src_taker=fm.get('source_taker') or fm.get('source') or 'מוצהר', src_through=src,
                measured=bool(fm.get('observed') is not None or fm.get('taker_measured')))


# ---------------------------------------------------------------- one live step of a paper ladder
def step(L, t, q, lo, hi, vol, gate, k, m, w, n_allowed, size, F, min_usd=None, stop=False, rest=None, hold=False):
    """One step of a paper ladder (harvest.Ladder) on live prices with the fill model F (fills()). q: the quote (bid, ask, mid); lo: the
    lowest ask and hi: the highest bid of the step. size: the share of the rule's lot (1, SOFT_SIZE or 0). Returns the events:
    ('sell', id, price, q) and ('buy', id, price, q, usd, how) with how 'maker' / 'taker' (and 'min_raised' when a part lot was raised to
    the minimum). The order is the frozen rule's: the sells, the anchor, then at most one buy.
    rest: the paper ladder's dict, which keeps the level of its resting buy between steps ('rest'), so a buy that rested at its level fills
    there as the real one does; None (no memory): a level under the ask fills in the same step once the low trades through it.
    hold (fix round): the real executor sends nothing new but keeps its resting buy (a pause, a lost buy still unresolved, an order read
    that failed): the resting buy may fill at its level; no buy is placed or re-priced."""
    ev = []; th = float(F['through']); mk = float(F['maker']); tk = float(F['taker']); mid = float(q['mid'])
    ask = _f(q.get('ask'), mid); lo = _f(lo, ask); hi = _f(hi, _f(q.get('bid'), mid))
    for lot in list(L.lots):
        if hi > lot['tp'] * (1 + th):
            qq = lot['q']; L.close_lot(lot, t, lot['tp'], q=qq, proceeds=qq * lot['tp'] * (1 - mk)); ev.append(('sell', lot['id'], lot['tp'], qq))
    L.mark(mid)
    N = L.nmax if n_allowed is None else int(n_allowed)
    rp = _f((rest or {}).get('rest')) if rest is not None else None
    if hold:                                                       # fix round: the resting buy stays; it fills at its level or keeps resting
        if rest is None or rp is None or L.cash <= 1e-9 or len(L.lots) >= N or not _f(rest.get('rest_usd')): return ev
        if lo < rp * (1 - th):
            amt = min(float(rest['rest_usd']), L.cash); qq = amt / (rp * (1 + mk)); rest['rest'] = None
            lot = L.open_lot(t, rp, amt, _f(rest.get('rest_vol'), _f(vol, 0.)), m, q=qq, ent=rp, extra=dict(size=float(rest.get('rest_size') or size), how='maker'))
            ev.append(('buy', lot['id'], rp, qq, amt, 'maker'))
        return ev
    if rest is not None: rest['rest'] = None                       # no buy wanted this step: the real executor cancels its resting buy
    if stop or size <= 0 or vol is None or not (vol == vol) or not gate or len(L.lots) >= N or L.cash <= 1e-9: return ev
    lv = L.level(vol, k, w)
    if lv is None: return ev
    full = L.buy_size(mid, N); amt = full * float(size); how = None
    mn = _f(min_usd, 0.) * 1.02
    if size < 1 and mn > 0 and amt < mn: amt = min(full, mn); how = 'min_raised'
    if amt <= 1e-9 or (mn > 0 and amt < mn / 1.02): return ev
    if rp is not None and abs(rp / lv - 1) > .005: rp = None       # the level moved by more than 0.5%: re-priced (livebot), it rests anew
    if rp is not None:
        if lo < rp * (1 - th): px = rp; lv = rp; fee = mk; kind = 'maker'
        else: rest.update(rest=rp, rest_usd=amt, rest_vol=vol, rest_size=float(size)); return ev
    elif lv >= ask: px = ask; fee = tk; kind = 'taker'
    elif rest is not None: rest.update(rest=lv, rest_usd=amt, rest_vol=vol, rest_size=float(size)); return ev            # placed now: it can fill from the next step
    elif lo < lv * (1 - th): px = lv; fee = mk; kind = 'maker'
    else: return ev
    qq = amt / (px * (1 + fee))
    lot = L.open_lot(t, lv, amt, vol, m, q=qq, ent=px, extra=dict(size=float(size), how=kind))
    ev.append(('buy', lot['id'], px, qq, amt, how or kind)); return ev


def ladder_new(budget, fee, px, t, mfloor=None):
    L = HV.Ladder(cash=float(budget), fee=float(fee)); L.mfloor = mfloor
    if px: L.mark(float(px))
    return dict(L.dump(), started=t, budget=float(budget))


def load(D, mfloor=None, tmin=None):
    L = HV.Ladder(state=D); L.mfloor = mfloor; L.tmin = tmin; return L


def n_sticky(L, mid, min_usd, keep=None, band=.005, on=True):
    """fix round: the number of lots N as the real executor keeps it (livebot._hv_n, live.safety.hv_n_sticky): the stored N while it is
    still allowed somewhere within +-band of the price, else the rule's N. min_usd: the exchange minimum at a price (a function).
    Returns (N, the N to keep); read-only for the real ladder (the twin keeps its own)."""
    N = L.n_allowed(mid, min_usd(mid))
    if not on: return N, None
    if keep is not None:
        try:
            ns = [L.n_allowed(p_, min_usd(p_)) for p_ in (mid * (1 - band), mid * (1 + band))]
            if min(ns) <= int(keep) <= max(ns): N = int(keep)
        except Exception: pass
    return N, N


def ladder_view(D, px, fee=None):
    """a paper ladder for the page: value, profit against its budget, lots"""
    if not D: return None
    L = HV.Ladder(state=D); b = _f(D.get('budget'), 0.) or 0.; v = L.value(px) if px else None
    st = HV.stats(L.closed, L.lots, px, L.fee) if px else None
    return dict(value=None if v is None else round(v, 4), budget=round(b, 2), pnl_usd=None if v is None else round(v - b, 4), pnl_pct=None if (v is None or not b) else round((v / b - 1) * 100, 3),
                cash=round(L.cash, 4), open=len(L.lots), closed=len(L.closed), btc=round(sum(l['q'] for l in L.lots), 8), started=D.get('started'), forked=D.get('forked'),
                mean_closed_pct=(st or {}).get('mean_closed_pct'), t=(st or {}).get('t'))


# ---------------------------------------------------------------- H61-1: the gate ledger (a twin of the real ladder while the gate is closed)
def episode_start(R, t, px, test, n_keep=None, closed_since=None):
    """the twin of the real ladder R (its dump) at the moment the R3 gate closed: its open lots, cash, anchor and seq.
    closed_since (fix round): when the gate began to close the real ladder's buys, as the block ledger shows it (the first start of the
    ledger while the gate was already closed); the twin counts from t, so the buys skipped between closed_since and t are not in it."""
    L = HV.Ladder(state=R); lots = [{k_: l[k_] for k_ in ('id', 't', 'q', 'ent', 'lv', 'tp', 'amt', 'vol') if k_ in l} for l in L.lots]
    tw = dict(L.dump(), lots=lots, closed=[])
    p, tt = r3_of(test); cs = _f(closed_since)
    return dict(since=t, closed_since=min(cs, t) if cs is not None else t, px0=_f(px), seq0=int(L.seq), why=(test or {}).get('why'), t0=tt, n=n_keep, twin=tw, skipped=[], n_steps=0)


def episode_step(E, t, q, lo, hi, vol, gate, k, m, w, N, F, min_usd=None, stop=False, mfloor=None, tmin=None, hold=False):
    """one step of the twin (it buys as the real ladder would without the R3 gate). Returns the skipped buys of this step (dicts).
    Fix round: stop also when another gate of the real ladder holds its buys (the entry gate, the refusal's backoff...: the resting buy is
    cancelled), hold when the real executor keeps its resting buy but sends nothing (a pause, a lost buy, an order read that failed);
    tmin: the measured minimum target the real buy would be sent with (a promoted lesson)."""
    L = load(E['twin'], mfloor, tmin); seq0 = int(E.get('seq0') or 0)
    ev = step(L, t, q, lo, hi, vol, gate, k, m, w, N, 1., F, min_usd=min_usd, stop=stop, rest=E, hold=hold)
    out = []; S = E.setdefault('skipped', [])
    for e in ev:
        if e[0] == 'buy':
            lot = next((l for l in L.lots if l['id'] == e[1]), None)
            r = dict(id=int(e[1]), t=t, px=round(float(e[2]), 2), q=round(float(e[3]), 8), usd=round(float(e[4]), 4), how=e[5], lv=None if lot is None else round(float(lot['lv']), 2),
                     tp=None if lot is None else round(float(lot['tp']), 2), fee=float(F['taker'] if e[5] == 'taker' else F['maker']))
            S.append(r); out.append(r)
        elif e[0] == 'sell' and int(e[1]) > seq0:
            r = next((x for x in S if x['id'] == int(e[1])), None)
            if r is not None: r.update(t1=t, exit=round(float(e[2]), 2), got=round(float(e[3]) * float(e[2]) * (1 - float(F['maker'])), 4))
    if len(S) > KEEP_SKIPPED: del S[:len(S) - KEEP_SKIPPED]
    E['twin'] = dict(L.dump(), closed=[]); E['n_steps'] = int(E.get('n_steps') or 0) + 1; E['last'] = t
    return out


def worth(rows, px, maker):
    """the skipped buys' worth now: an open one at px less the maker fee, a closed one at what its sale got"""
    usd = sum(float(r['usd']) for r in rows); w_ = 0.; n_open = 0
    for r in rows:
        if r.get('got') is not None: w_ += float(r['got'])
        elif px: w_ += float(r['q']) * float(px) * (1 - float(maker)); n_open += 1
    return usd, w_, n_open


def episode_view(E, px, F=None, now=None, rows=12):
    if not E: return None
    mk = float((F or {}).get('maker', .0025)); S = E.get('skipped') or []; usd, w_, n_open = worth(S, px, mk)
    now = now or time.time(); cs = _f(E.get('closed_since'), _f(E.get('since')))
    return dict(since=E.get('since'), days=round((float(now) - float(cs)) / 86400., 2) if cs else None, px0=E.get('px0'), why=E.get('why'), t0=E.get('t0'),
                closed_since=cs, before=bool(cs and E.get('since') and float(E['since']) - cs > 60.), ledger_days=round((float(now) - float(E['since'])) / 86400., 2) if E.get('since') else None,
                open_at=E.get('open_at'), hold_s=HOLD_S, reopened=int(E.get('reopened') or 0), also=E.get('also'),
                n=len(S), usd=round(usd, 2), worth=round(w_, 2) if px else None, pnl_usd=round(w_ - usd, 2) if px else None, pnl_pct=round((w_ / usd - 1) * 100, 2) if (px and usd > 0) else None,
                open=n_open, closed=sum(1 for r in S if r.get('got') is not None),
                rows=[dict(r, now_pct=None if not px else round(((float(r['got']) if r.get('got') is not None else float(r['q']) * float(px) * (1 - mk)) / float(r['usd']) - 1) * 100, 2)) for r in S[-rows:]][::-1])


def episode_close(E, t, px, F=None, why=None):
    """the summary kept when the gate opens again (or the harvest leaves real money). t: when it ended (the moment the gate opened, when
    it then stayed open; the twin's last step for a stale episode); px: the price then"""
    v = episode_view(E, px, F, now=t, rows=0) or {}
    return dict(since=E.get('since'), closed_since=v.get('closed_since'), until=t, why=why, n=v.get('n'), usd=v.get('usd'), worth=v.get('worth'), pnl_usd=v.get('pnl_usd'), pnl_pct=v.get('pnl_pct'),
                t0=E.get('t0'), px0=E.get('px0'), px1=_f(px), reopened=int(E.get('reopened') or 0))


def repair(G):
    """fix round: the parts of the paper state h['gate'] that do not have their shape (a damaged file, a hand edit) are dropped, so one bad
    part never raises every step; the rest is kept. Returns the names dropped (the caller logs them once)."""
    bad = []
    if not isinstance(G, dict): return None, ['gate']
    E = G.get('episode')
    if E is not None and not (isinstance(E, dict) and isinstance(E.get('twin'), dict) and _f(E.get('since')) is not None and isinstance(E.get('skipped', []), list)
                              and isinstance(E['twin'].get('lots', []), list)):
        G.pop('episode', None); bad.append('episode')
    T = G.get('trio')
    if T is not None and not isinstance(T, dict): G.pop('trio', None); bad.append('trio')
    elif isinstance(T, dict):
        for v in list(T):
            if v not in VARIANTS or not isinstance(T[v], dict) or not isinstance(T[v].get('lots', []), list) or _f(T[v].get('cash')) is None: T.pop(v, None); bad.append('trio.' + str(v))
    for k_, ty in (('episodes', list), ('r3_days', list), ('counts', dict), ('fills', dict), ('r3', dict)):
        if k_ in G and not isinstance(G[k_], ty): G.pop(k_, None); bad.append(k_)
    return G, bad


# ---------------------------------------------------------------- H61-2 / H61-3: the paper ladders by variant
def trio_sync(T, want, budget, fee, px, t, mfloor=None):
    """the ladders that should run (want: a set of VARIANTS); a new one starts as a copy of 'gated' when 'gated' runs, else fresh
    with the budget; one no longer wanted is dropped. Returns the names started now."""
    started = []
    for v in VARIANTS:
        if v not in want: T.pop(v, None); continue
        if T.get(v): continue
        g = T.get('gated')
        if v != 'gated' and g:
            D = copy.deepcopy(g); D['started'] = t; D['forked'] = dict(at=t, from_='gated', started=g.get('started')); T[v] = D
        else: T[v] = ladder_new(budget, fee, px, t, mfloor)
        started.append(v)
    return started


def trio_step(T, t, q, lo, hi, vol, gate, k, m, w, min_usd, test, F, counts=None, mfloor=None):
    """one step of every paper ladder in T. counts: {variant: {code: buys}} kept by the caller. Returns {variant: events}."""
    out = {}
    for v in VARIANTS:
        D = T.get(v)
        if not D: continue
        L = load(D, mfloor); size, code = size_for(v, test)
        N = L.n_allowed(float(q['mid']), min_usd)
        ev = step(L, t, q, lo, hi, vol, gate, k, m, w, N, size, F, min_usd=min_usd, rest=D)
        D.update(L.dump()); D['closed'] = D['closed'][-200:]; D['last_code'] = code; out[v] = ev
        if counts is not None:
            c = counts.setdefault(v, {})
            for e in ev:
                if e[0] == 'buy':
                    c[code] = int(c.get(code) or 0) + 1
                    if e[5] == 'min_raised': c['min_raised'] = int(c.get('min_raised') or 0) + 1
    return out


def r3_log(G, day, test):
    """one row a day of the R3 gate as the ladders saw it: [day, steps, steps it failed, the lowest t, the highest t]"""
    p, t = r3_of(test); Lg = G.setdefault('r3_days', [])
    if not Lg or Lg[-1][0] != day: Lg.append([day, 0, 0, None, None])
    r = Lg[-1]; r[1] += 1
    if p is False: r[2] += 1
    if t is not None: r[3] = t if r[3] is None else min(r[3], t); r[4] = t if r[4] is None else max(r[4], t)
    if len(Lg) > 400: del Lg[:len(Lg) - 400]


# ---------------------------------------------------------------- rule G1: the judgement on the fixed evaluation dates (the engine)
def _series(loop, f):
    try: return loop.series(f)
    except Exception: return None


def _dd(s):
    if s is None or len(s) < 2: return None
    v = s.astype(float); return round(float((v / v.cummax() - 1).min() * 100), 2)


def _day(t):
    try: return time.strftime('%Y-%m-%d', time.gmtime(float(t)))
    except Exception: return None


def compare(a, g, alpha=None, r=None, min_n=None, since=None):
    """the variant a against 'gated' g (daily value series): G1's numbers. x = the daily excess return of a over g on the common days
    strictly after the day `since` (the later start of the two ladders: a restart is a new comparison, never a jump in one)."""
    import seqtest as SQ
    R = RULE; alpha = alpha or R['alpha'] / R['n_compare']; r = r or R['mix_r']; min_n = R['min_days'] if min_n is None else min_n
    if a is None or g is None or len(a) < 2 or len(g) < 2: return dict(n=0, verdict='too_few')
    j_ = a.index.intersection(g.index)
    if since: j_ = j_[[str(x)[:10] > str(since)[:10] for x in j_]]
    if len(j_) < 2: return dict(n=0, verdict='too_few')
    A = a.reindex(j_).astype(float); G_ = g.reindex(j_).astype(float); ra = A.pct_change().dropna(); rg = G_.pct_change().dropna()
    x = [float(p - q) for p, q in zip(ra.values, rg.values) if math.isfinite(p) and math.isfinite(q)]
    J = SQ.judge(x, alpha, r, 0., min_n); Jr = SQ.judge([-v for v in x], alpha, r, 0., min_n)
    gap = (A.iloc[-1] / A.iloc[0] - G_.iloc[-1] / G_.iloc[0]) * 100
    sd = (sum((v - sum(x) / len(x)) ** 2 for v in x) / (len(x) - 1)) ** .5 if len(x) > 1 else 0.
    tt = (sum(x) / len(x)) / sd * math.sqrt(len(x)) if sd > 0 else None
    out = dict(n=len(x), first=str(j_[0])[:10], last=str(j_[-1])[:10], gap_pts=round(float(gap), 3), mean_bp=J.get('mean_bp'), e=J.get('e'), e_rev=Jr.get('e'), bar=J.get('bar'),
               t=None if tt is None else round(tt, 2), dd_pct=_dd(A), dd_gated_pct=_dd(G_), alpha=alpha)
    if len(x) < min_n: out['verdict'] = 'too_few'
    elif J.get('passed'): out['verdict'] = 'costs'
    elif Jr.get('passed'): out['verdict'] = 'saves'
    else: out['verdict'] = 'undecided'
    return out


def closed_days(r3_days, first=None, last=None):
    """the days on which the R3 gate was closed at least once (between first and last, inclusive)"""
    return sum(1 for r in (r3_days or []) if (r[2] or 0) > 0 and (first is None or str(r[0]) >= str(first)) and (last is None or str(r[0]) <= str(last)))


def judge_day(loop, day, r3_days=None, want=('buy', 'soft'), trials=None, now=None, starts=None):
    """G1 on `day` (the engine's daily loop job): the standing every day (provisional), a verdict and its proposals only on a fixed
    evaluation date (once per date). Kept in loop.st['hv_gate']. starts: {variant: the epoch second the paper ladder started} (the
    comparison begins after the later of the two). Returns dict(due, next, standing, verdicts, new=[proposals made now])."""
    due, nxt = loop.eval_due(day)
    lk = getattr(loop, 'lock', None)
    G = loop.st.setdefault('hv_gate', dict(rule=dict(RULE), evals=[], proposals=[], standing={}))
    g = _series(loop, FAM_KEY['gated']); std = {}; new = []
    S0 = starts or {}
    for v in want:
        sn = max([d for d in (_day(S0.get('gated')), _day(S0.get(v))) if d] or [None]) if S0 else None
        c = compare(_series(loop, FAM_KEY[v]), g, since=sn); c['since'] = sn
        c['closed_days'] = closed_days(r3_days, c.get('first'), c.get('last'))
        if c.get('verdict') not in ('too_few',) and c['closed_days'] < RULE['min_closed_days']: c['verdict'] = 'no_evidence'
        c['verdict_he'] = VERDICT_HE.get(c['verdict']); std[v] = c
    G['standing'] = dict(day=str(day), rows=std, next_eval=nxt, note='מעמד זמני: לא פסק דין ולא הצעה. פסק דין רק בתאריך הערכה קבוע')
    if due and G.get('last_eval') != due and str(day) >= str(due):
        G['last_eval'] = due; ev = dict(day=due, at=str(day), rows=std)
        for v, c in std.items():
            n_tr = None; hc = None
            if trials is not None:
                try:
                    st_ = 'passed' if c['verdict'] == 'costs' else ('failed' if c['verdict'] in ('saves', 'undecided') else 'ran')
                    trials.add('variant', 'harvest_gate', f'{FAM_KEY[v]}: {V_HE[v]} (G1 {due})', 'loop', status=st_, sr=c.get('t'), n=c.get('n'), key=f'variant|harvest_gate|{FAM_KEY[v]}|{due}')
                    n_tr = trials.count('harvest_gate'); hc = trials.haircut(c.get('t'), n_tr) if c.get('t') is not None else None
                except Exception: pass
            c['trials'] = n_tr; c['haircut'] = hc
            if c['verdict'] == 'costs':
                for p_ in G['proposals']:
                    if p_.get('variant') == v and p_.get('state') == 'waiting': p_['state'] = 'superseded'; p_['superseded_at'] = due
                p = proposal(v, c, due); G['proposals'].append(p); new.append(p)
        G['evals'].append(ev); G['evals'] = G['evals'][-24:]; G['proposals'] = G['proposals'][-24:]
    try:
        if lk is not None:
            with lk: loop.save()
        else: loop.save()
    except Exception: pass
    return dict(due=due, next=nxt, standing=std, last_eval=G.get('last_eval'), new=new)


def proposal(v, c, due):
    """a proposal for the owner (never applied by the bot): what, why, the evidence, and what only the owner can do"""
    if v == 'buy':
        what = 'שער המבחן R3 של הקציר עולה כסף על הנייר: הסולם שממשיך לקנות כשהמבחן נכשל מקדים את הסולם עם השער'
        how = ('רק אתה מחליט: לכבות את live.safety.hv_test_gate בדף המתגים (עם סיבה; שינוי שמגדיל סיכון ממתין לפי הממשל), או להשאיר. '
               'הבוט לא משנה את השער לבד, וכסף אמיתי לא זז בגלל ההצעה')
    else:
        what = 'השער המרוכך (רבע מנה כשהמבחן נכשל, עצירה רק כש-t שלילי מובהק) מקדים את העצירה המלאה על הנייר'
        how = ('רק אתה מחליט. בגרסה הזו לשער המרוכך אין מצב "on" לכסף אמיתי: כסף אמיתי רק דרך הצעה שאישרת ובנייה של המצב הזה. '
               'הבוט לא משנה דבר לבד')
    e_ = c.get('e'); e_ = '—' if e_ is None else (f'{e_:.3g}' if e_ < 1e6 else 'מעל מיליון')
    ev = (f"{c.get('n')} ימים ({c.get('first')} עד {c.get('last')}), השער היה סגור {c.get('closed_days')} ימים; פער {c.get('gap_pts'):+.2f} נקודות; "
          f"ממוצע {c.get('mean_bp')} נ״ב ליום, e={e_} (הרף {c.get('bar')}); ירידה מרבית {c.get('dd_pct')}% מול {c.get('dd_gated_pct')}% עם השער")
    if c.get('haircut'): ev += f"; אחרי {c['trials']} ניסיונות במשפחה t={c['haircut'].get('t_adj')}"
    return dict(id=f"hvg_{v}_{due}", variant=v, family=FAM_KEY[v], day=due, state='waiting', what=what, evidence=ev, how=how, applied=False, rule=RULE['version'],
                numbers={k_: c.get(k_) for k_ in ('n', 'gap_pts', 'mean_bp', 'e', 'bar', 't', 'dd_pct', 'dd_gated_pct', 'closed_days', 'trials')},
                text=f"{what}. {ev}. {how}")


def view(loop_st):
    """the engine's part for the page: G1's standing, the last evaluation, the proposals"""
    G = (loop_st or {}).get('hv_gate') or {}
    return dict(rule=RULE, standing=G.get('standing'), last_eval=G.get('last_eval'), evals=(G.get('evals') or [])[-3:][::-1],
                proposals=[p for p in (G.get('proposals') or []) if p.get('state') == 'waiting'][::-1], v_he=V_HE, verdict_he=VERDICT_HE)


def gap_rows(gap):
    """the gap audit's rows of the R3 gate (its blocks, and the skipped buys' what-would-have-happened records), small"""
    rows = ((gap or {}).get('ledger') or {}).get('rows') or []
    keep = ('code', 'he', 'blocks', 'graded', 'pending', 'missed_usd', 'saved_usd', 'value_usd', 't', 't_req', 'verdict', 'usd_kept_back', 'mean_net_pct')
    return dict(at=(gap or {}).get('at'), days=(gap or {}).get('days'), rows=[{k_: r.get(k_) for k_ in keep} for r in rows if r.get('code') in ('hv_test_would', 'hv_test_fail')])
