"""8.1: range harvesting (the HARVEST lots of the frozen D engine) as its own sleeve with a budget the user sets, in shadow and in real money.

The rule is the frozen one, unchanged (frozen/reverse_bot_v2.py, function unified, the harvest part, run alone: core target 0, the whole
budget for lots):
  * a ladder of lots. With no lot open, the anchor is the highest price since the ladder was last flat; the next buy level is
        lv = ref * (1 - min(0.6, s0 * widen ** n)),  s0 = max(k * vol, 1%),  ref = anchor (no lot) or the last lot's entry,
    vol = the standard deviation of the last 30 daily log returns, known at the previous daily close;
  * a lot is bought when the price trades below lv * (1 - eps); its size is min(cash, equity / N);
  * each lot is sold only at its own target tp = lv * (1 + max(m * vol, 2 * fee + 0.3%)); there is no stop;
  * no new lot when the frozen quarterly gate (meta_gate) is closed for the day;
  * k, m, widen are re-chosen every January from earlier years only (harvest_walk, at the account's fee).
Pre-registered test 2026-11-14 (research/v21/PREREG.md, R3), 0.25% fee + 0.05% slippage, 2022-01-01 .. 2026-11-08: 246 closed lots,
+4.39% mean per closed lot; with the 20 lots still open marked to market +2.03% per lot, t 3.83; the sleeve +24.5% (hold +58%),
max drawdown -47.1%, years -41.2 / +92.0 / +18.3 / +3.9 / -12.6 %. Passed. It is a long-only, buy-the-dip method with no stop:
in a long fall it keeps buying and holds every lot until its target.

Deviation from the tested rule, needed for a small real budget: N = min(20, budget // exchange minimum), so every lot is at least the
exchange minimum (with 60$ that is 4 lots; the same rule with N=4 from 2022 gave +24.4%, t 1.67, drawdown -59%: reported, not a gate).

Ladder is the pure state machine (the same arithmetic as unified, bar by bar); tests/test_v81_harvest.py checks it lot for lot against
the frozen numba function on years of 5-minute bars. The executor in livebot.py turns its levels into resting limit orders."""
import math

EPS = .0005
NMAX = 20
DEFAULT_PARAMS = dict(k=1., m=2., vmax=99., widen=1.)     # harvest_walk's choice for 2024-2026 at 0.25% fee (research/v21/r3.json)


class Ladder:
    def __init__(self, cash=0., fee=.0025, nmax=NMAX, state=None):
        self.cash = float(cash); self.fee = float(fee); self.nmax = int(nmax); self.lots = []; self.anchor = None; self.closed = []; self.seq = 0
        self.tmin = None          # 9.9.24: a measured minimum target (a fraction, from measure.py through the executor); None = the tested rule exactly
        # V0.11 stage 1 (P58, move_policy): the floor of the target in place of the fee's 2 x fee + 0.3% when the minimum-move policy decides
        # (minmove.py: 'on' or 'measured'); None = the tested rule's own floor exactly (off, shadow, the research and the frozen walk)
        self.mfloor = None
        if state: self.load(state)

    # ---------- state
    def dump(self):
        return dict(cash=self.cash, fee=self.fee, nmax=self.nmax, lots=[dict(l) for l in self.lots], anchor=self.anchor, closed=self.closed[-500:], seq=self.seq)

    def load(self, s):
        self.cash = float(s.get('cash', self.cash)); self.fee = float(s.get('fee', self.fee)); self.nmax = int(s.get('nmax', self.nmax))
        self.lots = [dict(l) for l in s.get('lots') or []]; self.anchor = s.get('anchor'); self.closed = list(s.get('closed') or []); self.seq = int(s.get('seq') or 0)

    # ---------- the rule
    def value(self, px): return self.cash + sum(l['q'] for l in self.lots) * px

    def lots_value(self, px): return sum(l['q'] for l in self.lots) * px

    def n_allowed(self, px, min_usd):
        """N: up to 20 lots, each at least the exchange minimum."""
        if not min_usd: return self.nmax
        return max(0, min(self.nmax, int(self.value(px) / (min_usd * 1.02))))

    def level(self, vol, k, widen):
        """The next buy level, or None (no volatility yet, or no reference price)."""
        if vol is None or not (vol == vol): return None
        n = len(self.lots); ref = self.anchor if n == 0 else self.lots[-1]['ent']
        if not ref: return None
        s0 = max(k * vol, .01); return ref * (1 - min(.6, s0 * widen ** n))

    def floor(self):
        """the target's floor: the rule's 2 x fee + 0.3%, or the minimum-move policy's floor when it decides (V0.11 P58, mfloor)"""
        return 2 * self.fee + .003 if self.mfloor is None else float(self.mfloor)

    def target(self, lv, vol, m):
        return lv * (1 + max(m * vol, self.floor(), float(self.tmin or 0.)))        # 9.9.24: tmin can only raise the target; the rule's own floor stays

    def mark(self, px):
        """With no lot open the anchor follows the highest price (the frozen rule updates it on each bar's close)."""
        if not self.lots: self.anchor = px if self.anchor is None else max(self.anchor, px)

    def buy_size(self, px, n_allowed):
        if n_allowed <= 0 or len(self.lots) >= n_allowed: return 0.
        W = self.cash + self.lots_value(px); return min(self.cash, W / n_allowed)

    def open_lot(self, t, lv, amt, vol, m, q=None, ent=None, extra=None):
        """amt dollars spent at level lv (q = amt / (lv * (1 + fee)) as in the frozen code, unless the real fill says otherwise)."""
        ent = float(ent if ent is not None else lv); q = float(q if q is not None else amt / (lv * (1 + self.fee)))
        self.seq += 1; lot = dict(id=self.seq, t=t, q=q, ent=ent, lv=float(lv), tp=self.target(float(lv), vol, m), amt=float(amt), vol=vol)
        if extra: lot.update(extra)
        self.lots.append(lot); self.cash -= amt; return lot

    def close_lot(self, lot, t, px, q=None, proceeds=None, keep_partial=False):
        """keep_partial (9.9.3, the live executor): a lot sold in parts keeps every part, so its closed record has the whole lot's cost, proceeds,
        dollar result and average exit (without it, as in the frozen rule and the tests against it, the record has the last part only)."""
        q = float(q if q is not None else lot['q']); got = float(proceeds if proceeds is not None else q * px * (1 - self.fee)); self.cash += got
        share = q / lot['q'] if lot['q'] > 0 else 1.; cost = lot['amt'] * share
        lot['q'] -= q; lot['amt'] -= cost
        pnl = got / cost - 1 if cost > 0 else 0.
        if keep_partial:
            lot['part_got'] = lot.get('part_got', 0.) + got; lot['part_cost'] = lot.get('part_cost', 0.) + cost; lot['part_q'] = lot.get('part_q', 0.) + q; lot['part_pxq'] = lot.get('part_pxq', 0.) + q * px
        if lot['q'] <= 1e-12:
            self.lots = [l for l in self.lots if l['id'] != lot['id']]
            if keep_partial and lot.get('part_cost'):
                G, C = lot['part_got'], lot['part_cost']
                self.closed.append(dict(id=lot['id'], t0=lot['t'], t1=t, ent=lot['ent'], exit=lot['part_pxq'] / lot['part_q'] if lot.get('part_q') else px, pnl=G / C - 1 if C > 0 else 0.,
                                        usd=round(G - C, 6), amt=round(C, 6), parts=int(lot.get('parts', 0)) + 1))
            else: self.closed.append(dict(id=lot['id'], t0=lot['t'], t1=t, ent=lot['ent'], exit=px, pnl=pnl, usd=round(got - cost, 6), amt=round(cost, 6)))
        elif keep_partial: lot['parts'] = int(lot.get('parts', 0)) + 1
        return pnl

    def step_bar(self, t, H, L, C, V, vol, gate, k, m, widen, n_allowed=None, cap=.1):
        """One 5-minute bar exactly as the frozen unified() with E=0 and hshare=1 (exits, anchor, then at most one entry)."""
        ev = []
        for lot in list(self.lots):
            if H > lot['tp'] * (1 + EPS) and V > 0:
                q = min(lot['q'], cap * V); self.close_lot(lot, t, lot['tp'], q=q, proceeds=q * lot['tp'] * (1 - self.fee)); ev.append(('sell', lot['id'], lot['tp'], q))
        LV = self.lots_value(C)
        self.mark(C)
        N = self.nmax if n_allowed is None else n_allowed
        if vol == vol and len(self.lots) < N and self.cash > 1e-9 and gate:
            lv = self.level(vol, k, widen)
            if lv is not None and L < lv * (1 - EPS) and V > 0:
                W = self.cash + LV; target = min(self.cash, W / N, W - LV); mx = cap * V * lv
                if target >= 10 and mx >= .2 * target:
                    amt = min(target, mx); lot = self.open_lot(t, lv, amt, vol, m); ev.append(('buy', lot['id'], lv, lot['q']))
        return ev


def stats(closed, lots, px, fee=.0025):
    """Results of a ladder: closed lots, open lots marked to market, and the totals."""
    c = list(closed or []); o = list(lots or [])
    pn = [x['pnl'] for x in c]; mtm = [px * (1 - fee) / (l['ent'] * (1 + fee)) - 1 for l in o] if px else []
    allp = pn + mtm; n = len(allp)
    mean = sum(allp) / n if n else None
    sd = math.sqrt(sum((x - mean) ** 2 for x in allp) / (n - 1)) if n > 1 else None
    return dict(closed=len(c), open=len(o), wins=sum(1 for x in pn if x > 0), mean_closed_pct=round(sum(pn) / len(pn) * 100, 3) if pn else None,
                mean_all_pct=None if mean is None else round(mean * 100, 3), t=None if not sd else round(mean / sd * math.sqrt(n), 2),
                realized_usd=round(sum(x.get('usd', 0.) for x in c), 4), open_mtm_pct=[round(x * 100, 2) for x in mtm],
                open_usd=round(sum(l['q'] for l in o) * px, 2) if px else None)
