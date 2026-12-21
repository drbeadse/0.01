"""research_V0.11 batch D10: reference implementations of the D10 guards (PREREG section 14: V0.11 has not shipped them, so each entry
runs on a reference implementation here, and the same test becomes the acceptance test of the V0.11 implementation). A separate file
from guards_ref.py (batch D8) and guards_ref_d9.py (batch D9), so no other batch's file is touched.

  D10.2  SLO alerting: the gap study's invariant alerts (benchmark, frozen g = 2 variant) and the H4V policy (multiwindow multi-burn-rate
         pages for the tracking and data-freshness SLOs; every-event alerts for the decision and integrity SLOs). The L0 breach rule and
         the L1 episode rule are ported from the gap study's checker (goal_research/invariants/work/inv.py: l0, alerts; an_m.py: classify;
         read once, not imported).
  D10.3  the unexplained-P&L integrity brake (level form, confirmed on 2 balance reads; and the literal per-cycle form).
  D10.4  price collars: arm A (static k x rolling 1-hour RV), arm B (dynamic band from the prior M 1-hour intervals), arm C (dual band +
         velocity hold), on a reference that is the composite median or a single source.
  D10.5  the raw and the canonical decision-replay hash.
Nothing here places an order or reads account data."""
import json, hashlib, math
import numpy as np, pandas as pd

# ====================================================================================== D10.2 (port of inv.l0 / inv.alerts, gap study)
LOT_BTC = .00026
FROZEN = dict(tol=.25, g=2, collar=1.003, X=1., N=3, o=0., lot=LOT_BTC)     # the gap study's frozen variant (FROZEN.json)
BOOKS = ('I1', 'I2', 'I3', 'I4', 'I7b', 'I11')
KEYS = ('t', 'I1', 'I1_skip', 'I2', 'I2_skip', 'I3', 'I4', 'I5', 'I6', 'I7a', 'I7b', 'I8', 'I9', 'I10', 'I11', 'I11_over', 'I12', 'O1', 'O2', 'O2_fail', 'O3', 'O4',
        'O4_typed', 'O5f', 'O5c', 'O6', 'O7', 'O8', 'I1f', 'mode', 'O4_typed2')


def l0(row, p):
    """the set of invariants breached at this check (inv.l0, unchanged)"""
    g = row.get; out = set(); tol = p['tol']
    if not g('I1_skip') and (g('I1') or 0) > tol: out.add('I1')
    if not g('I2_skip') and (g('I2') or 0) > tol: out.add('I2')
    if (g('I3') or 0) > max(tol, .01): out.add('I3')
    if (g('I4') or 0) > tol: out.add('I4')
    if (g('I5') or 0) >= .5: out.add('I5')
    if (g('I6') or 0) >= p['N']: out.add('I6')
    if (g('I7a') or 0) > 0: out.add('I7a')
    if (g('I7b') or 0) > 0: out.add('I7b')
    if g('I8'): out.add('I8')
    if g('I9'): out.add('I9')
    i10 = g('I10'); i10 = 1. if i10 is None else i10
    if i10 > p['collar'] + 1e-9: out.add('I10')
    if g('I11') or (g('I11_over') or 0) > tol: out.add('I11')
    if g('I12'): out.add('I12')
    if (g('O1') or 0) > 900: out.add('O1')
    if g('O2_fail') or (g('O2') or 0) > 0: out.add('O2')
    if g('O3'): out.add('O3')
    t2 = g('O4_typed2'); t2 = g('O4_typed') if t2 is None else t2
    if abs(g('O4') or 0.) > p['lot'] + 1e-12 and not t2: out.add('O4')
    if (g('O5f') or 0) > 120 or (g('O5c') or 0) > 3: out.add('O5')
    if g('O6'): out.add('O6')
    if g('O7'): out.add('O7')
    if (g('O8') or 0) > 5: out.add('O8')
    if (g('I1f') or 0) > tol and g('mode') != 'live': out.add('I1')
    return out


# H4V: the SLOs of rule_enforcement_reliability (Q6) mapped onto the checker's invariants (D-D10-8)
SLO_TRACK = ('O4',)                 # tracking: account within 1 lot of the V7ns target (no typed reason), per check; 99.5% target
SLO_DATA = ('O1', 'O5')             # data freshness: plan age <= 900 s, live price <= 120 s, on-chain <= 3 days, per check; 99.9% target
BUDGET = dict(track=.005, data=.001)
BURN_PAGES = ((3600., 300., 14.4), (6 * 3600., 1800., 6.))       # SRE Workbook: (long window, short window, burn rate) pages
BURN_TICKET = (3 * 86400., 6 * 3600., 1.)


class Episodes:
    """L1 alert episodes (invariant or SLO name, start, end) from per-check rows"""
    @staticmethod
    def frozen(rows, p=FROZEN, exclude=('I7a',), skip=()):
        """inv.alerts (unchanged): books after g consecutive breached checks, I5/O4 after X hours, I6 at N, O1/O5 after grace o, O2 after
        60 s, the others at once; an episode ends when the invariant clears. skip: invariants left out (H4V replaces them)."""
        run = {}; since = {}; open_ = {}; ep = []
        for r in rows:
            B = l0(r, p); t = r['t']
            for k in set(list(run) + list(B)):
                if k in exclude or k in skip: continue
                if k in B:
                    run[k] = run.get(k, 0) + 1; since.setdefault(k, t)
                    if k in BOOKS: fire = run[k] >= p['g']
                    elif k in ('I5', 'O4'): fire = t - since[k] >= p['X'] * 3600
                    elif k in ('O1', 'O5'): fire = t - since[k] >= p['o']
                    elif k == 'O2': fire = t - since[k] >= 60 or (r.get('O2') or 0) >= 60
                    else: fire = True
                    if fire and k not in open_: open_[k] = t
                else:
                    if k in open_: ep.append((k, open_.pop(k), t))
                    run.pop(k, None); since.pop(k, None)
        for k, t0 in open_.items(): ep.append((k, t0, rows[-1]['t'] if rows else t0))
        return ep

    @staticmethod
    def burn(rows, keys, budget, p=FROZEN, name='slo', pages=BURN_PAGES):
        """multiwindow multi-burn-rate pages on a per-check SLI (bad = any of `keys` breached at L0): a page is open while, for some
        (long, short, rate), the share of bad checks in the last `long` seconds and in the last `short` seconds are both >= rate x budget
        (checks in (t - w, t]; at the start of a run the window holds what exists)"""
        if not rows: return []
        t = np.array([r['t'] for r in rows], float); bad = np.array([bool(l0(r, p) & set(keys)) for r in rows], float)
        cb = np.r_[0., np.cumsum(bad)]; n = len(t); on = np.zeros(n, bool)
        i1 = np.arange(1, n + 1)
        for (L, S, rate) in pages:
            thr = rate * budget - 1e-12
            jl = np.searchsorted(t, t - L, side='right'); js = np.searchsorted(t, t - S, side='right')
            fl = (cb[i1] - cb[jl]) / np.maximum(i1 - jl, 1); fs = (cb[i1] - cb[js]) / np.maximum(i1 - js, 1)
            on |= (fl >= thr) & (fs >= thr)
        # an episode opens at a check where the condition holds and closes at the first check where it does not
        ep = []; o = None
        for i in range(n):
            if on[i] and o is None: o = t[i]
            elif not on[i] and o is not None: ep.append((name, o, t[i])); o = None
        if o is not None: ep.append((name, o, t[-1]))
        return ep

    @classmethod
    def h4v(cls, rows, p=FROZEN, exclude=('I7a',), tickets=False):
        """H4V: the frozen layer with O4 (tracking SLO) and O1/O5 (data SLO) replaced by burn-rate pages; every other invariant alerts as
        in the frozen variant (the integrity checks I7b, O7 and I10 already alert at once on every event; the daily-decision SLO has no
        check in these runs: it is evaluated on the injected decision events, D-D10-8)"""
        ep = cls.frozen(rows, p, exclude, skip=SLO_TRACK + SLO_DATA)
        ep += cls.burn(rows, SLO_TRACK, BUDGET['track'], p, 'SLO_track')
        ep += cls.burn(rows, SLO_DATA, BUDGET['data'], p, 'SLO_data')
        if tickets:
            ep += cls.burn(rows, SLO_TRACK, BUDGET['track'], p, 'TICKET_track', (BURN_TICKET,))
            ep += cls.burn(rows, SLO_DATA, BUDGET['data'], p, 'TICKET_data', (BURN_TICKET,))
        return ep


def classify_machine(run, eps):
    """an_m.classify (gap study): an episode is true when a catalogued fault signature was present during it, else false"""
    import bisect
    sigs = run['sigs']; ts = [t for t, _ in sigs]; out = []
    for k, t0, t1 in eps:
        i0 = bisect.bisect_left(ts, t0 - 1); i1 = bisect.bisect_right(ts, t1 + 1)
        present = {}
        for _, s in sigs[max(i0 - 1, 0):i1 + 1]: present.update(s)
        out.append(dict(inv=k, t0=t0, t1=t1, true=bool(present), sig=sorted(present)))
    return out


def open_at(eps, t):
    """the names whose episodes are open at time t (start <= t < end, or start == end == t)"""
    return {k for k, a, b in eps if a <= t and (t < b or a == b == t)}


# ====================================================================================== D10.3 the unexplained-P&L brake
class PnLBrake:
    """unexplained P&L = venue equity - books equity, both marked at the cycle's mark price, less the residual accepted at the last
    re-sync. Level form (primary, D-D10-9): trips when |U| > tol on g consecutive balance reads (2: one read to confirm, as the gap
    study's book checks), so a fault at cycle k trips at k + 1 at the earliest. Per-cycle form (the literal wording, reported): the change
    of U over one cycle, |dU| > tol, at once (g = 1). Cycles with an order whose state is not yet confirmed are skipped (not counted, no
    reset), as the gap study's I1 skips."""
    def __init__(self, tol=.25, g=2, form='level'):
        self.tol = float(tol); self.g = int(g); self.form = form; self.run = 0; self.U_ack = 0.; self.U_prev = 0.; self.trips = []

    def check(self, t, usd_v, btc_v, usd_b, btc_b, px, skip=False):
        U = (usd_v + btc_v * px) - (usd_b + btc_b * px) - self.U_ack
        if skip: return False
        x = U if self.form == 'level' else U - self.U_prev
        self.U_prev = U
        if abs(x) > self.tol: self.run += 1
        else: self.run = 0
        if self.run >= self.g:
            self.trips.append((t, U)); self.U_ack += U; self.U_prev = 0.; self.run = 0
            return True
        return False


# ====================================================================================== D10.4 collars (vectorised over decision points)
def rolling_rv(logp, n=60):
    """sqrt of the sum of squared 1-minute log returns over the last n minutes (the minute itself included)"""
    r = np.r_[np.nan, np.diff(logp)]
    s = pd.Series(r * r).rolling(n, min_periods=n // 2).sum().values
    return np.sqrt(s)


def hourly_prior_max(times_s, x, M):
    """for each minute: the maximum over the prior M complete clock hours of the hour's maximum of x (NaN where none)"""
    hr = (times_s // 3600).astype(np.int64)
    s = pd.Series(x).groupby(hr).max()
    # hours h-M..h-1 (complete before hour h starts); hours missing from the data count as no observation
    full = pd.RangeIndex(int(hr.min()), int(hr.max()) + 1)
    prior = s.reindex(full).rolling(M, min_periods=max(1, M // 2)).max().shift(1)
    return prior.reindex(hr).values


def velocity(logp, L=5):
    """the largest |log move| between this minute and each of the previous L minutes"""
    out = np.zeros(len(logp))
    for j in range(1, L + 1):
        d = np.abs(logp - np.r_[np.full(j, np.nan), logp[:-j]]); out = np.fmax(out, d)
    return out


# ====================================================================================== D10.5 decision-replay hashes
def _num(x):
    if isinstance(x, bool) or x is None: return x
    if isinstance(x, (int, np.integer)): return int(x)
    if isinstance(x, (float, np.floating)):
        x = float(x)
        if not math.isfinite(x): return str(x)
        return format(x, '.12g')
    return x


def canon(x):
    """a record in canonical form: numbers to 12 significant digits (the venue's precision is kept: prices to 0.1 USD, amounts to
    1e-8 BTC), keys sorted, lists of records sorted by their client order id and then by their canonical text"""
    if isinstance(x, dict): return {str(k): canon(v) for k, v in sorted(x.items(), key=lambda kv: str(kv[0]))}
    if isinstance(x, (list, tuple)):
        items = [canon(v) for v in x]
        if items and all(isinstance(v, dict) for v in items):
            return sorted(items, key=lambda d: (str(d.get('cid', '')), json.dumps(d, sort_keys=True, ensure_ascii=False)))
        return items
    return _num(x)


def raw_hash(records):
    """SHA-256 of the records as journaled: in their order, lists in the order the API gave them"""
    h = hashlib.sha256()
    for r in records: h.update(json.dumps(r, ensure_ascii=False, default=str).encode()); h.update(b'\n')
    return h.hexdigest()


def canonical_hash(records):
    """SHA-256 of the canonical records, sorted by (time, kind, canonical text)"""
    lines = sorted(json.dumps(canon(r), sort_keys=True, ensure_ascii=False, default=str) for r in records)
    h = hashlib.sha256()
    for ln in lines: h.update(ln.encode()); h.update(b'\n')
    return h.hexdigest()
