#!/usr/bin/env python3
"""9.9.24: the order every percentage is computed in, and the only place a percentage for a trade may come from.

  1. GROSS    what the market did, measured, before any cost: for each of the 28 frames, from the open to the high, to the low, the
              range, open to close and the three real legs, as full distributions: all history, by year, by how volatile the market
              was just before (three levels, known before the candle opened).
  2. NET      the same after the cost of a round trip for an order of a given size (costs.py), and the share of candles whose move was
              larger than that cost at all.
  3. REAL     what a pair of mechanical orders with no knowledge of the future would have taken:
                open    bought at the candle's open (decided at the close before it), a sell limit p above the entry; if it is not
                        reached, sold at the candle's close
                pull    a buy limit d under the open, filled in the first minute that trades under it; from a LATER minute only, a
                        sell limit p above the entry; else sold at the close. No fill = no trade.
              No p and no d is ever given from outside: the candidates are the quantiles of what the market did in the FIT period,
              the one kept is the one whose mean net profit has the highest lower bound there (mean - t_required(candidates) * se),
              and it is then judged once on the HOLD period it never saw. Verdicts and the bar are the super engine's:
              'חי' (alive), 'מעניין' (interesting), 'מת' (dead), 'לא הוכרע' (not decided). A percentage is "realizable" only when the
              verdict is alive; otherwise the answer is None, and "there is no realizable percentage here" is a valid, expected answer.
  The last 365 days (the vault) are never read here; they are scored once, through replay.Replay's register (vault_once).
Also: hit_table / recurring (which percentages were reached how often, with no target forced), big_moves (a census of every leg the
size of the cost and up, 5%-10% and above 10% among them), sweep (does the result survive another fee, more slippage, a calmer or a
wilder market, each year, a late entry), grade (what happened after a proposal was written).
Long frames have few calendar candles, so from one week up everything is also measured on rolling windows of the frame's length that
start every day, with the honest sample size (windows that do not overlap). Nothing here places an order."""
import json, math, os, sys, time
import numpy as np
from numba import njit
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tf28 as TF, candlex as CX, costs as CO

P0 = dict(vault_days=365, hold_days=365, hold_min=40, min_n=30, vol_k=20, sizes=(10., 100., 1000., 10000.), ref_usd=100., venue=True, venue_cover=.9)
QP = (1, 2.5, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 92.5, 95, 97.5, 99, 99.5)      # the candidates: quantiles of open -> high in the fit period
QD = (10, 20, 30, 40, 50, 60, 70, 80, 90)                                                                           # and of open -> low, for the pull-back entry
QS = (1, 5, 10, 25, 50, 75, 90, 95, 99)
REACH = (50, 80, 90, 95)
SWEEP_FEES = (0., .001, .0015, .0025, .004); SWEEP_SLIP = (0., 1., 3.); SWEEP_DELAY = (1, 3)
ZZ_MULT = (1, 2, 4, 10, 20)                                                     # zigzag reversal sizes, in round-trip costs (0.5% -> 0.5, 1, 2, 5, 10%)
BINS = ((0, .01, 'עד 1%'), (.01, .02, '1%-2%'), (.02, .05, '2%-5%'), (.05, .10, '5%-10%'), (.10, 9e9, 'מעל 10%'))
VERDICTS = ('חי', 'מעניין', 'מת', 'לא הוכרע')


def t_required(n): return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)      # the super engine's bar for n things tried (superaudit.t_required)


def _r(x, d=4): return None if x is None or not np.isfinite(x) else round(float(x), d)
def _pct(x, d=4): return None if x is None or not np.isfinite(x) else round(float(x) * 100, d)


def dist(x):
    x = np.asarray(x, np.float64); x = x[np.isfinite(x)]
    if not len(x): return None
    return dict(n=int(len(x)), mean=_pct(x.mean()), **{f'p{q}': _pct(v) for q, v in zip(QS, np.percentile(x, QS))})


def _st(x, n_eff=None):
    x = np.asarray(x, np.float64); n = len(x)
    if n < 2: return dict(n=n, mean=0., se=float('inf'), t=0.)
    ne = float(n if n_eff is None else max(1., min(n, n_eff))); sd = float(x.std(ddof=1)); se = sd / math.sqrt(ne) if sd > 0 else 0.; m = float(x.mean())
    return dict(n=n, n_eff=ne, mean=m, se=se, t=(m / se) if se > 0 else 0.)


# ---------------------------------------------------------------- the periods
def splits(t1, last_min, P=None, width=1):
    """t1: the end minute of each candle (sorted). Returns (fit_end, hold_end): candles [0, fit_end) are the fit period, [fit_end,
    hold_end) the hold period, everything from hold_end on is inside the vault and is not read. width: how many rows one independent
    sample spans (rolling windows overlap: a window of 7 days that starts every day has width 7)."""
    P = dict(P0, **(P or {})); t1 = np.asarray(t1, np.int64); hold_end = int(np.searchsorted(t1, int(last_min) + 1 - P['vault_days'] * 1440, side='right'))
    in_year = hold_end - int(np.searchsorted(t1, int(last_min) + 1 - (P['vault_days'] + P['hold_days']) * 1440, side='right'))
    n_hold = min(max(in_year, P['hold_min'] * int(width)), hold_end // 2); return hold_end - n_hold, hold_end


def vol_level(rng, fit_end, k=20):
    """how volatile the market was just before each candle: the mean range of the k candles before it against the two tercile borders
    of that number in the fit period. 0 calm, 1 middle, 2 wild, -1 not yet known. Nothing of the candle itself enters."""
    rng = np.asarray(rng, np.float64); n = len(rng); lv = np.full(n, -1, np.int8)
    if n <= k + 3: return lv, None
    cs = np.cumsum(np.r_[0., rng]); tv = (cs[k:-1] - cs[:-k - 1]) / k; f = tv[:max(0, fit_end - k)]
    if len(f) < 30: return lv, None
    a, b = np.percentile(f, [100 / 3, 200 / 3]); lv[k:] = np.where(tv <= a, 0, np.where(tv <= b, 1, 2)); return lv, (float(a), float(b))


# ---------------------------------------------------------------- 1 and 2: gross, then net
def gross(A, lv=None, upto=None):
    """step 1. A: candlex.arrays of a frame; upto: only the first `upto` candles (the vault is left out by the caller)"""
    s = slice(0, upto); out = dict(n=int(len(A['o'][s])), up=dist(A['up'][s]), down=dist(A['down'][s]), range=dist(A['rng'][s]), body=dist(A['body'][s]), abs_body=dist(np.abs(A['body'][s])))
    if 'leg1' in A: out.update(leg1=dist(np.abs(A['leg1'][s])), leg2=dist(np.abs(A['leg2'][s])), leg3=dist(np.abs(A['leg3'][s])), high_first_pct=_r(float((A['first'][s] == 1).sum()) / max(1, int((A['first'][s] != 0).sum())) * 100, 2), order_unknown_pct=_r(float((A['first'][s] == 0).mean()) * 100, 2))
    if 't0' in A:
        yr = (np.asarray(A['t0'][s], np.int64) * 60).astype('datetime64[s]').astype('datetime64[Y]').astype(np.int64) + 1970; out['by_year'] = {}
        for y in np.unique(yr):
            m = yr == y; out['by_year'][str(int(y))] = dict(n=int(m.sum()), up_p50=_pct(np.median(A['up'][s][m])), down_p50=_pct(np.median(A['down'][s][m])), range_p50=_pct(np.median(A['rng'][s][m])), range_p90=_pct(np.percentile(A['rng'][s][m], 90)), body_mean=_pct(A['body'][s][m].mean()))
    if lv is not None:
        out['by_vol'] = {}
        for k, he in ((0, 'רגוע'), (1, 'בינוני'), (2, 'סוער')):
            m = lv[s] == k
            if m.sum() >= 10: out['by_vol'][he] = dict(n=int(m.sum()), up=dist(A['up'][s][m]), down=dist(A['down'][s][m]), range=dist(A['rng'][s][m]))
    return out


def net(A, C, usd, upto=None):
    """step 2. the same moves after the cost of a round trip for an order of `usd` dollars, and how many candles moved more than it"""
    s = slice(0, upto); cl = C.limit_exit(usd); cm = C.market_exit(usd); up = A['up'][s]; body = A['body'][s]; rng = A['rng'][s]
    return dict(usd=usd, cost_limit_exit_pct=_pct(cl), cost_market_exit_pct=_pct(cm), assumed=not C.measured, up_after_cost=dist(up - cl), body_after_cost=dist(body - cm), range_after_cost=dist(rng - C.rest_both(usd)),
                up_beats_cost_pct=_r(float((up > cl).mean()) * 100, 2), body_beats_cost_pct=_r(float((body > cm).mean()) * 100, 2), range_beats_cost_pct=_r(float((rng > C.rest_both(usd)).mean()) * 100, 2), up_median_to_cost=_r(float(np.median(up)) / cl, 3) if cl > 0 else None)


def recurring(A, C, usd, upto=None):
    """the percentages the market reached again and again, with no target forced: the rise from the open that 50 / 80 / 90 / 95% of
    the candles reached (and the same for the fall and for the range), each beside what is left of it after the cost"""
    s = slice(0, upto); cl = C.limit_exit(usd); out = []
    for q in REACH:
        u = float(np.percentile(A['up'][s], 100 - q)); d = float(np.percentile(-A['down'][s], 100 - q)); r = float(np.percentile(A['rng'][s], 100 - q))
        out.append(dict(reached_by_pct=q, up=_pct(u), up_net=_pct(u - cl), down=_pct(d), range=_pct(r), range_net=_pct(r - C.rest_both(usd)), up_pays=bool(u > cl)))
    return out


def hit_table(A, C, usd, upto=None, qs=QP):
    """for each candidate rise p (a quantile of what was measured): how often a candle reached it, and the mean net result of selling
    there or else at the close. A description of the whole period given; the choice is made in real()."""
    s = slice(0, upto); up = A['up'][s]; body = A['body'][s]; cl = C.limit_exit(usd); cm = C.market_exit(usd); rows = []
    for q, p in zip(qs, np.percentile(up, qs)):
        if not p > 0: continue
        hit = up > p; x = np.where(hit, p - cl, body - cm); rows.append(dict(q=q, p=_pct(p), hit_pct=_r(float(hit.mean()) * 100, 2), net_if_hit=_pct(p - cl), mean_net=_pct(x.mean()), miss_mean=_pct((body - cm)[~hit].mean()) if (~hit).any() else None))
    return rows


# ---------------------------------------------------------------- 3: what could really be taken
def _verdict(f, h, bar, min_n):
    if f['n'] < min_n or h['n'] < min_n or f.get('n_eff', f['n']) < min_n or h.get('n_eff', h['n']) < min_n: return 'לא הוכרע'
    n = f['n'] + h['n']; pooled = (f['mean'] * f['n'] + h['mean'] * h['n']) / n; se = min(f['se'], h['se'])
    if h['t'] >= bar and f['mean'] > 0: return 'חי'
    if pooled + 2 * se < 0: return 'מת'
    if f['t'] >= 2 and h['mean'] > 0: return 'מעניין'
    return 'לא הוכרע'


def _pack_real(kind, p, d, f, h, lb, bar, min_n, n_cand, base_h, extra=None):
    v = _verdict(f, h, bar, min_n); ok = bool(v == 'חי' and lb > 0 and h['mean'] > 0)
    out = dict(kind=kind, p=_pct(p), d=_pct(d) if d is not None else None, candidates=n_cand, t_candidates=t_required(n_cand), bar=bar, verdict=v, realizable=_pct(p) if ok else None,
               fit=dict(n=f['n'], n_eff=_r(f.get('n_eff'), 1), mean_net=_pct(f['mean']), se=_pct(f['se']), t=_r(f['t'], 2), lower_bound=_pct(lb)),
               hold=dict(n=h['n'], n_eff=_r(h.get('n_eff'), 1), mean_net=_pct(h['mean']), se=_pct(h['se']), t=_r(h['t'], 2)), hold_no_target_mean=_pct(base_h),
               why=('הרף עבר בתקופת המבחן' if ok else 'אין אחוז בר-מימוש: ' + ('מעט מדי נרות' if v == 'לא הוכרע' and (f['n'] < min_n or h['n'] < min_n or f.get('n_eff', f['n']) < min_n or h.get('n_eff', h['n']) < min_n) else
                    'הממוצע נטו שלילי גם בגבול העליון' if v == 'מת' else f"t בתקופת המבחן {h['t']:.2f} מתחת לרף {bar}" if h['mean'] > 0 else 'הממוצע נטו בתקופת המבחן לא חיובי')))
    if extra: out.update(extra)
    return out


def real_open(up, body, fe, he, C, usd, bar, P=None, width=1, lbh_rel=None):
    """bought at the open, sold by a limit p above it or at the close. up, body: open -> high and open -> close of every candle before
    the vault; [0, fe) the fit period, [fe, he) the hold period. width > 1: rolling windows (the sample size is n / width)."""
    P = dict(P0, **(P or {})); cl = C.limit_exit(usd); cm = C.market_exit(usd); uf, bf = up[:fe], body[:fe]; uh, bh = up[fe:he], body[fe:he]
    if len(uf) < 3 or len(uh) < 2: return _pack_real('open', float('nan'), None, _st(uf), _st(uh), float('-inf'), bar, P['min_n'], 0, float('nan'))
    cand = np.unique(np.percentile(uf, QP)); cand = cand[cand > 0]; tq = t_required(max(2, len(cand))); best = None
    for p in cand:
        s = _st(np.where(uf > p, p - cl, bf - cm), len(uf) / width); lb = s['mean'] - tq * s['se']
        if best is None or lb > best[0]: best = (lb, float(p), s)
    if best is None: return _pack_real('open', float('nan'), None, _st(uf), _st(uh), float('-inf'), bar, P['min_n'], 0, float('nan'))
    lb, p, f = best; hit = uh > p; x = np.where(hit, p - cl, bh - cm); h = _st(x, len(uh) / width)
    extra = dict(hit_pct=_r(float(hit.mean()) * 100, 2), hit_pct_fit=_r(float((uf > p).mean()) * 100, 2), cost_pct=_pct(cl), cost_if_timeout_pct=_pct(cm), usd=usd, assumed=not C.measured,
                 gross_mean_hold=_pct(np.where(hit, p, bh).mean()), fee_breakeven_side=_pct((float(np.where(hit, p, bh).mean()) - float(np.where(hit, C.slippage(usd), 2 * C.slippage(usd)).mean())) / 2))
    if lbh_rel is not None and hit.any(): extra['bear_p50'] = _pct(np.percentile(lbh_rel[fe:he][hit], 50)); extra['bear_p90'] = _pct(np.percentile(lbh_rel[fe:he][hit], 10)); extra['bear_note'] = 'הנסיגה מתחת לכניסה לפני שהיעד הושג: לכל היותר כך (השפל שלפני שיא הנר)'
    return _pack_real('open', p, None, f, h, lb, bar, P['min_n'], len(cand), float((bh - cm).mean()), extra)


@njit(cache=True)
def _pull(cst, cen, mo, mh, ml, ds):
    """per candle and per depth d (ascending): was a buy limit d under the candle's open filled (a minute traded strictly under it),
    and the highest price of the minutes strictly AFTER the fill minute (nan when it was the last). The fill minute's own high is
    never counted: inside one minute the order is not known, so it is taken against the trade."""
    nc = len(cst); nd = len(ds); fill = np.zeros((nc, nd), np.bool_); mx = np.full((nc, nd), np.nan); pos = np.empty(nd, np.int64)
    for q in range(nc):
        a = cst[q]; b = cen[q]
        if b <= a: continue
        o = mo[a]; kd = 0; rm = 1e300
        for j in range(nd): pos[j] = -1
        for i in range(a, b):
            if ml[i] < rm: rm = ml[i]
            while kd < nd and rm < o * (1. - ds[kd]): pos[kd] = i; kd += 1
            if kd >= nd: break
        if kd == 0: continue
        hi = -1.; j = kd - 1
        for i in range(b - 1, a - 1, -1):
            while j >= 0 and pos[j] == i:
                fill[q, j] = True
                if hi > 0: mx[q, j] = hi
                j -= 1
            if j < 0: break
            if mh[i] > hi: hi = mh[i]
    return fill, mx


def real_pull(o, c, down, fill, mx, ds, fe, he, C, usd, bar, cand_p, P=None):
    """the pull-back entry. fill, mx: _pull's result for the depths ds. cand_p: the candidate rises (from the fit period)."""
    P = dict(P0, **(P or {})); cb = C.rest_both(usd); cmx = C.rest_in_market_out(usd); n_c = len(ds) * len(cand_p); tq = t_required(max(2, n_c)); best = None
    if fe < 3 or he - fe < 2 or not n_c: return _pack_real('pull', float('nan'), float('nan'), _st(o[:0]), _st(o[:0]), float('-inf'), bar, P['min_n'], 0, float('nan'))
    for j, d in enumerate(ds):
        e = o * (1. - d); f_ = fill[:, j]; m_ = np.nan_to_num(mx[:, j], nan=-1.); tmo = c / e - 1. - cmx
        for p in cand_p:
            x = np.where(f_, np.where(m_ > e * (1. + p), p - cb, tmo), 0.); s = _st(x[:fe]); lb = s['mean'] - tq * s['se']
            if best is None or lb > best[0]: best = (lb, float(p), float(d), s, j)
    lb, p, d, f, j = best; e = o * (1. - d); f_ = fill[:, j]; m_ = np.nan_to_num(mx[:, j], nan=-1.); hit = f_ & (m_ > e * (1. + p)); x = np.where(f_, np.where(hit, p - cb, c / e - 1. - cmx), 0.); h = _st(x[fe:he])
    extra = dict(fill_pct=_r(float(f_[fe:he].mean()) * 100, 2), hit_of_filled_pct=_r(float(hit[fe:he].sum()) / max(1, int(f_[fe:he].sum())) * 100, 2), trades_hold=int(f_[fe:he].sum()), cost_pct=_pct(cb), cost_if_timeout_pct=_pct(cmx), usd=usd, assumed=not C.measured,
                 mean_net_per_trade_hold=_pct(x[fe:he][f_[fe:he]].mean()) if f_[fe:he].any() else None, note='הממוצע הוא לכל נר (נר בלי מילוי = 0); "לכל עסקה" מוצג בנפרד')
    return _pack_real('pull', p, d, f, h, lb, bar, P['min_n'], n_c, 0., extra)


@njit(cache=True)
def _hit_scan(cst, cen, mo, mh, ml, p, delay):
    """entry at the open of minute number `delay` of each candle (0 = the candle's open). Per candle: the entry price (nan = no such
    minute), minutes until a high strictly above entry * (1 + p) (-1 = never inside the candle), the lowest low until then."""
    nc = len(cst); e = np.full(nc, np.nan); tt = np.full(nc, -1, np.int64); lo = np.full(nc, np.nan)
    for q in range(nc):
        a = cst[q] + delay; b = cen[q]
        if a >= b: continue
        e[q] = mo[a]; tg = mo[a] * (1. + p); m = 1e300
        for i in range(a, b):
            if ml[i] < m: m = ml[i]
            if mh[i] > tg: tt[q] = i - a; break
        lo[q] = m
    return e, tt, lo


@njit(cache=True)
def _zigzag(mh, ml, th):
    """alternating lows and highs at least th apart, from minute highs and lows (missed.swings' rule). Returns per leg: start index,
    end index, start price, end price (the last, still running leg is left out)."""
    n = len(mh); cap = 1024; a0 = np.empty(cap, np.int64); a1 = np.empty(cap, np.int64); p0 = np.empty(cap); p1 = np.empty(cap); g = 0
    if n < 2: return a0[:0], a1[:0], p0[:0], p1[:0]
    mode = 0; ehi = mh[0]; ehi_i = 0; elo = ml[0]; elo_i = 0; piv_i = 0; piv_p = 0.; ext_i = 0; ext_p = 0.
    for i in range(1, n):
        if mode == 0:
            if mh[i] > ehi: ehi = mh[i]; ehi_i = i
            if ml[i] < elo: elo = ml[i]; elo_i = i
            if ehi / elo - 1. >= th:
                if elo_i < ehi_i: mode = 1; piv_i = elo_i; piv_p = elo; ext_i = ehi_i; ext_p = ehi
                else: mode = -1; piv_i = ehi_i; piv_p = ehi; ext_i = elo_i; ext_p = elo
            continue
        done = False
        if mode == 1:
            if mh[i] > ext_p: ext_i = i; ext_p = mh[i]
            elif 1. - ml[i] / ext_p >= th: done = True
        else:
            if ml[i] < ext_p: ext_i = i; ext_p = ml[i]
            elif mh[i] / ext_p - 1. >= th: done = True
        if done:
            if g == cap:
                cap *= 2; b0 = np.empty(cap, np.int64); b1 = np.empty(cap, np.int64); q0 = np.empty(cap); q1 = np.empty(cap); b0[:g] = a0[:g]; b1[:g] = a1[:g]; q0[:g] = p0[:g]; q1[:g] = p1[:g]; a0 = b0; a1 = b1; p0 = q0; p1 = q1
            a0[g] = piv_i; a1[g] = ext_i; p0[g] = piv_p; p1[g] = ext_p; g += 1; piv_i = ext_i; piv_p = ext_p
            if mode == 1: mode = -1; ext_i = i; ext_p = ml[i]
            else: mode = 1; ext_i = i; ext_p = mh[i]
    return a0[:g], a1[:g], p0[:g], p1[:g]


def big_moves(M, C, usd=100., upto_min=None):
    """a census of every leg of the market, at five reversal sizes that are multiples of the measured round-trip cost: how many rises
    and falls of each size there were (5%-10% and above 10% among them), how long they took, and how many a year. A leg at reversal
    size r has no counter-move of r inside it: that is the pull-back one had to sit through to take the whole leg."""
    em = np.asarray(M['em'], np.int64); n = len(em) if upto_min is None else int(np.searchsorted(em, upto_min)); mh = np.ascontiguousarray(M['h'][:n], np.float64); ml = np.ascontiguousarray(M['l'][:n], np.float64); rt = C.limit_exit(usd); out = []
    years = max(1e-9, (int(em[n - 1]) - int(em[0])) / 525960.) if n > 1 else 0.
    for k in ZZ_MULT:
        th = rt * k; a0, a1, p0, p1 = _zigzag(mh, ml, th); mv = p1 / p0 - 1.; up = mv > 0; dur = (em[a1] - em[a0]).astype(np.float64); row = dict(reversal_pct=_pct(th), costs=k, legs=int(len(mv)), rises=int(up.sum()), falls=int((~up).sum()), per_year=_r(len(mv) / years, 1) if years else None, bins=[])
        for lo, hi, he in BINS:
            m = up & (mv >= lo) & (mv < hi); f = (~up) & (-mv >= lo) & (-mv < hi)
            row['bins'].append(dict(size=he, rises=int(m.sum()), falls=int(f.sum()), rises_per_year=_r(m.sum() / years, 2) if years else None, rise_median_hours=_r(np.median(dur[m]) / 60, 2) if m.any() else None, fall_median_hours=_r(np.median(dur[f]) / 60, 2) if f.any() else None,
                                    rise_net_sum_pct=_pct(float((mv[m] - rt).sum())) if m.any() else 0.))
        row['rise'] = dist(mv[up]) if up.any() else None; row['fall'] = dist(mv[~up]) if (~up).any() else None; row['net_of_all_rises_pct'] = _pct(float((mv[up] - rt).sum())) if up.any() else 0.
        out.append(row)
    return dict(ok=True, usd=usd, round_trip_pct=_pct(rt), years=_r(years, 2), rows=out,
                note='כל רגל נמדדת משפל לשיא (או משיא לשפל) בדיעבד: זה מה שהשוק עשה, לא מה שאפשר היה לקחת. מה שאפשר היה לקחת בלי לדעת את העתיד נמדד בשלב 3.')


def legs(M, th, t_from=None, t_to=None):
    """the zigzag legs at reversal size th as rows (for the gap audit): t0, t1 (epoch minutes), a, b (prices), pct"""
    em = np.asarray(M['em'], np.int64); i0 = 0 if t_from is None else int(np.searchsorted(em, t_from)); i1 = len(em) if t_to is None else int(np.searchsorted(em, t_to))
    a0, a1, p0, p1 = _zigzag(np.ascontiguousarray(M['h'][i0:i1], np.float64), np.ascontiguousarray(M['l'][i0:i1], np.float64), float(th))
    return [dict(t0=int(em[i0 + a]), t1=int(em[i0 + b]), a=float(x), b=float(y), pct=round((y / x - 1) * 100, 4)) for a, b, x, y in zip(a0.tolist(), a1.tolist(), p0.tolist(), p1.tolist())]


def sweep(A, fe, he, C, usd, p, lv=None, M=None, cst=None, cen=None):
    """does the open-entry result at the chosen p survive: another fee, more slippage, each volatility level, each year, a late entry.
    Hold period only. Returns the cells, how many are positive, the worst one, and the fee and slippage at which the mean is zero."""
    up, body = A['up'][fe:he], A['body'][fe:he]; hit = up > p; g = np.where(hit, p, body); cells = []
    if not len(up): return dict(ok=False)
    for f in SWEEP_FEES:
        for sm in SWEEP_SLIP:
            c2 = C.with_(fee_side=f, slip_mult=sm); x = np.where(hit, p - c2.limit_exit(usd), body - c2.market_exit(usd)); cells.append(dict(kind='cost', fee_side_pct=_pct(f), slip_x=sm, mean_net=_pct(x.mean()), ok=bool(x.mean() > 0)))
    base = np.where(hit, p - C.limit_exit(usd), body - C.market_exit(usd))
    for usd2 in P0['sizes']:
        x = np.where(hit, p - C.limit_exit(usd2), body - C.market_exit(usd2)); cells.append(dict(kind='size', usd=usd2, mean_net=_pct(x.mean()), ok=bool(x.mean() > 0)))
    if lv is not None:
        for k, he_ in ((0, 'רגוע'), (1, 'בינוני'), (2, 'סוער')):
            m = lv[fe:he] == k
            if m.sum() >= 10: cells.append(dict(kind='vol', level=he_, n=int(m.sum()), mean_net=_pct(base[m].mean()), ok=bool(base[m].mean() > 0)))
    if 't0' in A:
        yr = (np.asarray(A['t0'], np.int64) * 60).astype('datetime64[s]').astype('datetime64[Y]').astype(np.int64) + 1970; allx = np.where(A['up'][:he] > p, p - C.limit_exit(usd), A['body'][:he] - C.market_exit(usd))
        for y in np.unique(yr[:he]):
            m = yr[:he] == y
            if m.sum() >= 10: cells.append(dict(kind='year', year=int(y), n=int(m.sum()), mean_net=_pct(allx[m].mean()), ok=bool(allx[m].mean() > 0)))
    if M is not None and cst is not None:
        for dl in SWEEP_DELAY:
            e, tt, lo = _hit_scan(cst[fe:he], cen[fe:he], M['o'], M['h'], M['l'], float(p), int(dl)); ok = np.isfinite(e)
            if ok.sum() >= 10: x = np.where(tt[ok] >= 0, p - C.limit_exit(usd), A['c'][fe:he][ok] / e[ok] - 1. - C.market_exit(usd)); cells.append(dict(kind='delay', minutes=dl, n=int(ok.sum()), mean_net=_pct(x.mean()), ok=bool(x.mean() > 0)))
    gm = float(g.mean()); sl = float(np.where(hit, C.slippage(usd), 2 * C.slippage(usd)).mean()); nh = float(np.where(hit, 1., 2.).mean())
    return dict(ok=True, cells=cells, passed=sum(1 for c in cells if c['ok']), of=len(cells), worst_net=min(c['mean_net'] for c in cells), fee_breakeven_side_pct=_pct((gm - sl) / 2), slip_breakeven_side_pct=_pct((gm - C.fee_in - C.fee_out) / nh),
                years_positive=sum(1 for c in cells if c['kind'] == 'year' and c['ok']), years=sum(1 for c in cells if c['kind'] == 'year'))


# ---------------------------------------------------------------- one frame, all frames
def venue_load(store, t_from, t_to):
    """the venue's own recorded minutes (CEX.IO best bid and best ask, kept apart from the Bitstamp prices) in [t_from, t_to), on the
    minutes both sides have. None when the store holds none."""
    try:
        d0, d1 = int(t_from) // 1440, int(t_to) // 1440 + 1; bid = store.alt('cex_bid', d0, d1); ask = store.alt('cex_ask', d0, d1)
        if not len(bid['em']) or not len(ask['em']): return None
        em, ib, ia = np.intersect1d(bid['em'], ask['em'], assume_unique=True, return_indices=True); k = (em >= t_from) & (em < t_to); em, ib, ia = em[k], ib[k], ia[k]
        if len(em) < 100: return None
        return dict(em=em, bo=bid['o'][ib], bh=bid['h'][ib], bc=bid['c'][ib], ao=ask['o'][ia], al=ask['l'][ia], t_from=int(t_from), t_to=int(t_to))
    except Exception: return None


def venue_check(V, name, kind, p, d, usd, C, t_from, t_to, P=None):
    """The same mechanical pair of orders on the venue the bot trades on. Only candles of the HOLD period (after the percent was chosen,
    before the vault). 'open': bought at the ASK at the candle's open, sold by a limit p above it when the BID reaches it, else at the
    BID at the candle's close. 'pull': a resting buy d under the ask at the open, filled in the first minute the ask trades there;
    the target counts only from a LATER minute. The spread is in the prices, so only the fees are charged, plus what the cost
    function's slippage has beyond half the measured spread. A candle counts only when its first minute is recorded and at least
    venue_cover of its minutes are. p, d: fractions."""
    P = dict(P0, **(P or {}))
    if V is None: return dict(ok=False, why='אין במאגר דקות bid/ask של CEX.IO לתקופת המבחן')
    em = V['em']; k = (em >= t_from) & (em < t_to)
    if int(k.sum()) < 10: return dict(ok=False, why='אין דקות bid/ask של CEX.IO בתקופת המבחן של הטווח הזה')
    em = em[k]; bo, bh, bc, ao, al = (V[x][k] for x in ('bo', 'bh', 'bc', 'ao', 'al')); cid = TF.cid(em, name); st = np.r_[0, np.flatnonzero(cid[1:] != cid[:-1]) + 1]; en = np.r_[st[1:], len(em)]; t0b, t1b = TF.bounds(name, cid[st])
    sp = float(np.median(ao / bo - 1.)); extra = max(0., C.slippage(usd) - max(0., sp) / 2.); nets = []; hits = 0; fills = 0
    for a, b, t0_, t1_ in zip(st.tolist(), en.tolist(), np.asarray(t0b).tolist(), np.asarray(t1b).tolist()):
        if em[a] != t0_ or t1_ > t_to or (b - a) < P['venue_cover'] * (t1_ - t0_): continue
        if kind == 'pull':
            e = ao[a] * (1. - d); f = np.flatnonzero(al[a:b] <= e)
            if not len(f): nets.append(0.); continue
            i = a + int(f[0]); fills += 1; hit = (b > i + 1) and float(bh[i + 1:b].max()) >= e * (1. + p); c_in = C.fee_in
        else:
            e = ao[a]; fills += 1; hit = float(bh[a:b].max()) >= e * (1. + p); c_in = C.fee_in + extra
        if hit: hits += 1; nets.append(p - c_in - C.fee_out)
        else: nets.append(float(bc[b - 1]) / e - 1. - c_in - C.fee_out - extra)
    x = np.asarray(nets, float); n = len(x)
    if n < 2: return dict(ok=False, why='פחות משני נרות שלמים של CEX.IO בתקופת המבחן', n=n)
    m = float(x.mean()); se = float(x.std(ddof=1) / math.sqrt(n)); t = m / se if se > 0 else (float('inf') if m > 0 else float('-inf') if m < 0 else 0.)
    return dict(ok=True, n=n, fills=fills, hit_pct=_r(hits / max(1, fills) * 100, 2), mean_net=_pct(m), se=_pct(se), t=_r(max(-999., min(999., t)), 2), spread_p50_pct=_pct(sp), extra_slip_pct=_pct(extra), enough=bool(n >= P['hold_min']),
                frm=CX._iso(int(t_from)), to=CX._iso(int(t_to)), source='CEX.IO: דקות bid ו-ask שהוקלטו', note='קנייה ב-ask, מכירה ב-bid; המרווח בתוך המחירים, ולכן רק העמלות נגבות')


def venue_apply(x, v):
    """The lower of the two decides. A proposal that passed on the long history keeps its percent only when, on the venue's own prices
    in the hold period, it has enough candles and a positive mean. With enough candles and a mean that is not positive the percent is
    withdrawn (the proposal goes back to 'interesting': paper only). Too few candles: said, and the percent stays as it was judged."""
    x['venue'] = v
    if not v.get('ok') or not v.get('enough'):
        x['venue_note'] = 'לא נבדק מול מחירי CEX.IO: ' + (v.get('why') or f"רק {v.get('n')} נרות שלמים בתקופת המבחן"); return x
    h = x.get('hold') or {}; x['edge_min'] = min(v['mean_net'], h.get('mean_net') if h.get('mean_net') is not None else v['mean_net'])
    if v['mean_net'] <= 0:
        x['realizable_before_venue'] = x.get('realizable'); x['realizable'] = None; x['verdict'] = 'מעניין'
        x['why'] = f"אין אחוז בר-מימוש: עבר על ההיסטוריה הארוכה, אבל במחירי ה-bid וה-ask של CEX.IO הממוצע נטו בתקופת המבחן {v['mean_net']}% ({v['n']} נרות)"
    else: x['venue_note'] = f"נבדק גם במחירי CEX.IO: ממוצע נטו {v['mean_net']}% ב-{v['n']} נרות; היתרון שנרשם הוא הנמוך מהשניים ({x['edge_min']}%)"
    return x


def frame_report(store, name, C, M=None, last_min=None, P=None, bar=None, rec_dir=None, V=None):
    """everything about one frame, before the vault. M: the minutes (em, o, h, l, c) when the caller holds them (the pull-back entry,
    the time to a hit and the late entry need them); without them those parts are left out and said to be."""
    P = dict(P0, **(P or {})); name = TF.name_of(name); last_min = store.last_min() if last_min is None else int(last_min); bar = bar or t_required(28 * 2 * len(P['sizes']))
    cols = ('t0', 't1', 'o', 'h', 'l', 'c', 'n', 'n_exp') + (() if name == '1m' else ('ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in')); R = store.frame(name, cols=cols); A = CX.arrays(R); n = len(A['o'])
    out = dict(tf=name, he=TF.HE[name], candles=n, at=int(time.time()), bar=bar)
    if n < 8: out.update(ok=False, why='פחות מ-8 נרות', verdict=TF.sample_verdict(n)); return out
    t1 = np.asarray(R['t1'])[A['keep']]; fe, he = splits(t1, last_min, P); lv, borders = vol_level(A['rng'], fe, P['vol_k'])
    out.update(ok=True, n_fit=fe, n_hold=he - fe, n_vault_unread=n - he, fit_until=CX._iso(int(t1[fe - 1])) if fe else None, hold_until=CX._iso(int(t1[he - 1])) if he else None, sample=TF.sample_verdict(he), vol_borders=[_pct(x) for x in borders] if borders else None)
    out['gross'] = gross(A, lv, he); out['net'] = {str(int(u)): net(A, C, u, he) for u in P['sizes']}; out['recurring'] = recurring(A, C, P['ref_usd'], he); out['hit_table'] = hit_table(A, C, P['ref_usd'], he)
    lbh_rel = (A['lbh'] / A['o'] - 1.) if 'lbh' in A else None; out['real'] = {'open': {}, 'pull': {}}
    for u in P['sizes']: out['real']['open'][str(int(u))] = real_open(A['up'], A['body'], fe, he, C, u, bar, P, lbh_rel=lbh_rel)
    cst = cen = None
    if M is not None and name != '1m' and he - fe >= 2 and fe >= 3:
        em = np.asarray(M['em'], np.int64); t0 = np.asarray(R['t0'])[A['keep']]; cst = np.searchsorted(em, t0).astype(np.int64); cen = np.searchsorted(em, t1).astype(np.int64)
        ds = np.unique(np.percentile(-A['down'][:fe], QD)); ds = ds[ds > 0]; cand = np.unique(np.percentile(A['up'][:fe], QP)); cand = cand[cand > 0]
        if len(ds) and len(cand):
            fill, mx = _pull(cst[:he], cen[:he], M['o'], M['h'], M['l'], np.ascontiguousarray(ds))
            for u in P['sizes']: out['real']['pull'][str(int(u))] = real_pull(A['o'][:he], A['c'][:he], A['down'][:he], fill, mx, ds, fe, he, C, u, bar, cand, P)
    elif name != '1m': out['real']['pull_note'] = 'כניסה בנסיגה דורשת את הדקות: לא חושבה כאן'
    else: out['real']['pull_note'] = 'בתוך דקה אחת אין סדר ידוע בין מילוי ליעד: כניסה בנסיגה לא נמדדת בנר של דקה'
    ref = out['real']['open'][str(int(P['ref_usd']))]
    if ref.get('p') is not None:
        p = ref['p'] / 100.; out['robust'] = sweep(A, fe, he, C, P['ref_usd'], p, lv, M if name != '1m' else None, cst, cen)
        if cst is not None:
            e, tt, lo = _hit_scan(cst[fe:he], cen[fe:he], M['o'], M['h'], M['l'], float(p), 0); hit = tt >= 0
            if hit.any(): ref['minutes_to_hit_p50'] = int(np.median(tt[hit])); ref['minutes_to_hit_p90'] = int(np.percentile(tt[hit], 90)); ref['bear_exact_p50'] = _pct(np.median(lo[hit] / e[hit] - 1.)); ref['bear_exact_p90'] = _pct(np.percentile(lo[hit] / e[hit] - 1., 10))
    if TF.LEN_MIN[name] >= 10080: out['rolling'] = rolling_report(store, name, C, last_min, P, bar)
    if P.get('venue') and he > fe:                           # 9.9.24: the proposals that passed are run again on the venue's own bid and ask
        t_h0 = int(np.asarray(R['t0'])[A['keep']][fe]); t_v = int(last_min) + 1 - int(P['vault_days']) * 1440; Vx = V
        for kind in ('open', 'pull'):
            for u_, x in out['real'][kind].items():
                if isinstance(x, dict) and x.get('realizable') is not None:
                    if Vx is None: Vx = venue_load(store, t_h0, t_v)
                    venue_apply(x, venue_check(Vx, name, kind, x['p'] / 100., (x.get('d') or 0.) / 100., float(u_), C, t_h0, t_v, P))
        for u_, x in ((out.get('rolling') or {}).get('real') or {}).items():
            if isinstance(x, dict) and x.get('realizable') is not None: x['venue_note'] = 'חלונות מתגלגלים לא נבדקים מול מחירי CEX.IO (ההקלטה קצרה מהחלונות)'
    best = [x for k in ('open', 'pull') for x in out['real'][k].values() if isinstance(x, dict)]
    out['alive'] = sum(1 for x in best if x['verdict'] == 'חי'); out['realizable'] = any(x.get('realizable') is not None for x in best) or any(x.get('realizable') is not None for x in (out.get('rolling') or {}).get('real', {}).values()); return out


def rolling_report(store, name, C, last_min, P=None, bar=None):
    """a frame of a week or more on windows of its length that start every day (built from the day candles). The sample size is the
    number of windows that do not overlap; standard errors are computed with it, so a thousand overlapping windows are not a thousand."""
    P = dict(P0, **(P or {})); w = max(1, int(round(TF.LEN_MIN[name] / 1440))); D = store.frame('1d', cols=('t0', 't1', 'o', 'h', 'l', 'c', 'n', 'ih', 'il', 'lbh', 'hbl', 'dd_in', 'ru_in', 'vs', 'n_trade', 'tie'))
    W = TF.rolling(D, w, 1); k = (W['n'] > 0) & np.isfinite(W['o']) & (W['o'] > 0); o, h, l, c = W['o'][k], W['h'][k], W['l'][k], W['c'][k]; t1 = W['t1'][k]; n = len(o)
    if n < 3 * w: return dict(ok=False, windows=n, width_days=w, n_eff=_r(n / w, 1), verdict='לא הוכרע', why='ההיסטוריה קצרה משלושה חלונות שאינם חופפים')
    fe, he = splits(t1, last_min, P, width=w); up = h / o - 1; body = c / o - 1; A = dict(o=o, h=h, l=l, c=c, up=up, down=l / o - 1, rng=h / l - 1, body=body)
    out = dict(ok=True, width_days=w, windows=n, n_eff=_r(he / w, 1), n_eff_fit=_r(fe / w, 1), n_eff_hold=_r((he - fe) / w, 1), sample=TF.sample_verdict(he / w), gross=dict(up=dist(up[:he]), down=dist(A['down'][:he]), range=dist(A['rng'][:he]), body=dist(body[:he])),
               net=net(A, C, P['ref_usd'], he), recurring=recurring(A, C, P['ref_usd'], he), real={})
    for u in P['sizes']: out['real'][str(int(u))] = real_open(up, body, fe, he, C, u, bar or t_required(28 * 2 * len(P['sizes'])), P, width=w)
    return out


def run(store, C=None, out_dir=None, frames=None, P=None, log=None, with_minutes=True, census=True):
    """all 28 frames -> one small file per frame under out_dir (safe names) and the summary the engine, the stamp and the pages read.
    The minutes before the vault are loaded once (about 60 MB a column for 15 years)."""
    import atomicio
    P = dict(P0, **(P or {})); log = log or (lambda *a: None); C = C or CO.Costs(); t0 = time.time(); last = store.last_min(); names = [TF.name_of(f) for f in (frames or TF.NAMES)]
    if last is None: return dict(ok=False, why='אין דקות במאגר')
    n_cells = 28 * 2 * len(P['sizes']) + 13 * len(P['sizes']); bar = t_required(n_cells); M = None
    if with_minutes:
        m = store.m1(None, (last + 1 - P['vault_days'] * 1440) // 1440 + 1, check=False); cut = int(np.searchsorted(m['em'], last + 1 - P['vault_days'] * 1440)); M = {k: np.ascontiguousarray(m[k][:cut]) for k in ('em', 'o', 'h', 'l', 'c')}; del m
    summ = dict(ok=True, at=int(time.time()), last_min=int(last), vault_from=CX._iso(last + 1 - P['vault_days'] * 1440), cells=n_cells, bar=bar, costs=C.view(), frames={}, rules=dict(P, sizes=list(P['sizes'])),
                order=['1. ברוטו: מה שהשוק עשה', '2. נטו: אחרי עמלה והחלקה לפי גודל הפקודה', '3. בר-מימוש: מה שזוג פקודות מכני בלי ידיעת העתיד היה לוקח'])
    VV = venue_load(store, 0, last + 1 - int(P['vault_days']) * 1440) if P.get('venue') else None; summ['venue'] = dict(on=bool(P.get('venue')), minutes=0 if VV is None else int(len(VV['em'])), rule='אחוז שעבר על ההיסטוריה הארוכה נבדק שוב במחירי ה-bid וה-ask של CEX.IO בתקופת המבחן; הנמוך מהשניים קובע')
    for name in names:
        _checkpoint()                                            # V0.11 F3 (FB-13): one frame at a time, never beside the money step
        try:
            r = frame_report(store, name, C, M, last, P, bar, V=VV)
            if out_dir: os.makedirs(out_dir, exist_ok=True); atomicio.write_json(os.path.join(out_dir, f'{TF.SAFE[name]}.json'), r, fsync=False)
            summ['frames'][name] = brief(r); log(f'measure {name}: {r.get("candles", 0):,} נרות, בר-מימוש: {"כן" if r.get("realizable") else "אין"}')
        except Exception as e: summ['frames'][name] = dict(ok=False, he=TF.HE[name], error=f'{type(e).__name__}: {e}'[:200])
    if census and M is not None and len(M['em']) > 1000:
        try: summ['moves'] = big_moves(M, C, P['ref_usd'])
        except Exception as e: summ['moves'] = dict(ok=False, error=f'{type(e).__name__}: {e}'[:200])
    fr = [v for v in summ['frames'].values() if v.get('ok')]
    summ.update(realizable_frames=[k for k, v in summ['frames'].items() if v.get('realizable')], n_alive=sum(v.get('alive', 0) for v in fr), secs=round(time.time() - t0, 1),
                headline='אין אחוז בר-מימוש באף טווח: בכל טווח, אחרי עמלה והחלקה, התוצאה לא עברה את הרף בתקופת המבחן.' if not any(v.get('realizable') for v in fr) else 'יש טווחים עם אחוז בר-מימוש שעבר את הרף: ' + ', '.join(TF.HE[k] for k, v in summ['frames'].items() if v.get('realizable')))
    if out_dir: atomicio.write_json(os.path.join(out_dir, 'summary.json'), summ, fsync=False)
    return summ


def brief(r):
    """what the summary keeps of a frame's report: the three steps in one line each, and the proposals"""
    if not r.get('ok'): return dict(ok=False, he=r.get('he'), candles=r.get('candles'), why=r.get('why'))
    g = r['gross']; ref = str(int(P0['ref_usd'])); nt = r['net'][ref]; keep = ('kind', 'p', 'd', 'verdict', 'realizable', 'why', 'usd', 'hit_pct', 'cost_pct', 'assumed', 'minutes_to_hit_p50', 'bear_p90', 'bear_exact_p90', 'fee_breakeven_side', 'hold_no_target_mean', 'fill_pct')
    real = {k: {u: dict({a: x.get(a) for a in keep if a in x}, fit=x['fit'], hold=x['hold']) for u, x in v.items()} for k, v in r['real'].items() if isinstance(v, dict)}
    rb = r.get('robust') or {}; ro = r.get('rolling') or {}
    return dict(ok=True, he=r['he'], candles=r['candles'], n_fit=r['n_fit'], n_hold=r['n_hold'], sample=r['sample'], gross=dict(up_p50=g['up']['p50'], up_p90=g['up']['p90'], down_p50=g['down']['p50'], down_p10=g['down']['p10'], range_p50=g['range']['p50'], body_mean=g['body']['mean'], high_first_pct=g.get('high_first_pct')),
                net=dict(cost_pct=nt['cost_limit_exit_pct'], up_beats_cost_pct=nt['up_beats_cost_pct'], up_net_p50=nt['up_after_cost']['p50'], body_net_mean=nt['body_after_cost']['mean'], up_median_to_cost=nt['up_median_to_cost'], assumed=nt['assumed']),
                real=real, robust=dict(passed=rb.get('passed'), of=rb.get('of'), worst_net=rb.get('worst_net'), fee_breakeven_side_pct=rb.get('fee_breakeven_side_pct'), years_positive=rb.get('years_positive'), years=rb.get('years')) if rb.get('ok') else None,
                rolling=dict(n_eff=ro.get('n_eff'), sample=ro.get('sample'), up_p50=((ro.get('gross') or {}).get('up') or {}).get('p50'), real={u: dict(p=x.get('p'), verdict=x.get('verdict'), realizable=x.get('realizable'), hold=x.get('hold'), fit=x.get('fit')) for u, x in (ro.get('real') or {}).items()}) if ro.get('ok') else (dict(ok=False, why=ro.get('why')) if ro else None),
                alive=r.get('alive', 0), realizable=bool(r.get('realizable')))


def load(home):
    try: return json.load(open(os.path.join(home, 'state', 'measure', 'summary.json'), encoding='utf-8'))
    except Exception: return None


def size_key(summ_or_sizes, usd):
    """the measured order size a real order of `usd` dollars is read at: the smallest one that is not smaller (a larger order costs more)"""
    sizes = sorted(float(s) for s in (summ_or_sizes if isinstance(summ_or_sizes, (list, tuple)) else P0['sizes'])); return str(int(next((s for s in sizes if s >= float(usd or 0)), sizes[-1])))


def realizable(summ, tf, usd=100., kind=None):
    """what the engine and the stamp ask: for this frame and this order size, the proposals (open, pull, rolling) and the best one that
    is alive, or None. Never a number when the verdict is not alive."""
    f = ((summ or {}).get('frames') or {}).get(TF.name_of(tf) or '') or {}
    if not f.get('ok'): return dict(ok=False, tf=tf, best=None, why=f.get('why') or 'אין מדידה לטווח הזה')
    u = size_key(None, usd); items = []
    for k in ('open', 'pull'):
        x = ((f.get('real') or {}).get(k) or {}).get(u)
        if x and (kind is None or kind == k): items.append(dict(x, source=k))
    x = (((f.get('rolling') or {}).get('real')) or {}).get(u)
    if x and (kind is None or kind == 'rolling'): items.append(dict(x, source='rolling', kind='open'))
    live = [x for x in items if x.get('realizable') is not None]; best = max(live, key=lambda x: (x['hold'] or {}).get('t') or 0) if live else None
    return dict(ok=True, tf=TF.name_of(tf), usd=float(usd), size_read_at=float(u), best=best, items=items, gross=f.get('gross'), net=f.get('net'), robust=f.get('robust'),
                why=None if best else 'אין אחוז בר-מימוש בטווח הזה לגודל הזה: ' + '; '.join(sorted({x.get('why') or '' for x in items}))[:300])


def grade(store, prev, C=None, min_n=10):
    """what happened AFTER a summary was written: for every proposal it called alive, the candles that closed since then, at the
    same p, net of the same cost. Feeds the lessons loop (a proposal that does not hold is an error like any other)."""
    C = C or CO.from_view((prev or {}).get('costs')); out = []; t_w = (prev or {}).get('last_min')
    if not prev or t_w is None: return dict(ok=False, rows=[])
    for name, f in (prev.get('frames') or {}).items():
        for u, x in (((f or {}).get('real') or {}).get('open') or {}).items():
            if x.get('realizable') is None: continue
            R = store.frame(name, cols=('t0', 't1', 'o', 'h', 'l', 'c', 'n')); m = (R['t0'] > t_w) & (R['n'] > 0)
            if m.sum() < 1: continue
            up = R['h'][m] / R['o'][m] - 1; body = R['c'][m] / R['o'][m] - 1; p = x['p'] / 100.; xs = np.where(up > p, p - C.limit_exit(float(u)), body - C.market_exit(float(u))); s = _st(xs)
            out.append(dict(tf=name, usd=float(u), p=x['p'], n=int(m.sum()), mean_net=_pct(s['mean']), t=_r(s['t'], 2), promised=x['hold']['mean_net'], hit_pct=_r(float((up > p).mean()) * 100, 2), promised_hit_pct=x.get('hit_pct'),
                            holds=None if m.sum() < min_n else bool(s['mean'] > 0), verdict='מעט מדי נרות מאז' if m.sum() < min_n else ('מחזיק' if s['mean'] > 0 else 'לא מחזיק')))
    return dict(ok=True, since=CX._iso(int(t_w)), rows=out, failing=[r for r in out if r['holds'] is False])


def vault_once(store, summ, replay, C=None, P=None):
    """the vault (the last 365 days before the summary was written), scored once per version through the one register the bot has
    (replay.Replay: can_open / st['opens']). Only proposals that were alive before the vault are scored; nothing is re-chosen."""
    P = dict(P0, **(P or {})); C = C or CO.from_view((summ or {}).get('costs'))
    if not summ or not summ.get('ok'): return dict(ok=False, why='אין מדידה')
    if replay is None or not replay.can_open(): return dict(ok=False, why='הכספת כבר נפתחה בגרסה הזאת: היא נפתחת פעם אחת לגרסה')
    tr_ = getattr(replay, 'trials', None)            # V0.06: counted in the one register of trials
    if tr_ is not None:
        try: tr_.add('vault_open', 'vault_2025', f'vault opened by the measured-percent study, version {getattr(replay, "version", "?")}', 'measure', status='ran', key=f'measure|{getattr(replay, "version", "?")}')
        except Exception: pass
    last = int(summ['last_min']); v0 = last + 1 - P['vault_days'] * 1440; rows = []
    for name, f in (summ.get('frames') or {}).items():
        for u, x in (((f or {}).get('real') or {}).get('open') or {}).items():
            if x.get('realizable') is None: continue
            R = store.frame(name, cols=('t0', 't1', 'o', 'h', 'l', 'c', 'n')); m = (R['t0'] >= v0) & (R['t1'] <= last + 1) & (R['n'] > 0)
            if m.sum() < 2: continue
            up = R['h'][m] / R['o'][m] - 1; body = R['c'][m] / R['o'][m] - 1; p = x['p'] / 100.; s = _st(np.where(up > p, p - C.limit_exit(float(u)), body - C.market_exit(float(u))))
            rows.append(dict(tf=name, usd=float(u), p=x['p'], n=s['n'], mean_net=_pct(s['mean']), t=_r(s['t'], 2), passed=bool(s['t'] >= t_required(len(replay.st['opens']) + 1 + summ.get('cells', 1)) and s['mean'] > 0)))
    res = dict(version=replay.version, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(replay.clock())), n=len(replay.st['opens']) + 1, kind='measure28', scored=len(rows), passed=sum(1 for r in rows if r['passed']), rows=rows[:60])
    replay.st['opens'].append(res); replay.save(); return dict(ok=True, result=res)


def _checkpoint():
    """V0.11 stage 1, batch F3 (FB-13): between two units of this research work, wait while the engine's money step runs (health.checkpoint;
    jobs.research_gate). Outside the engine (tests, research scripts) it returns at once."""
    try:
        import health as _H
        _H.checkpoint()
    except Exception: pass
