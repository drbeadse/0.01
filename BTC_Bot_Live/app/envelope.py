#!/usr/bin/env python3
"""V0.11 stage 2, batch S2C (M9 of the rule-enforcement design): the Simplex envelope around the core's target, and the approvals of every
real-money route that is not V7ns itself.

The learning and complex parts PROPOSE (the AI brain's authority, the loop's champion, the one decision, an experiment, the sleeves); the
safe controller DECIDES: the V7ns target, which is what the frozen V7 code gives after stage 0's start wait (wait_oc) and on-chain hold
(oc_hold). Leaving the envelope needs the owner's approval; breach or doubt falls back.

  F (the floor target) = min(V7ns, every active reduce-only constraint). A constraint is never dropped and never needs a new approval.
      Constraints the executor applies AFTER the plan (V8's conservative scale, the risk dial, the loss stop's cap) stay there: they are
      passed here for the record only (ctx['later']) and are not multiplied in twice.
  a proposal P moves the core only when
      1  its route has a valid owner approval for this account (a T4 record, not expired, not revoked), or stands on T3's renewal list
         (a route the owner turned on before V0.11) and the list's deadline has not passed
      2  it is within the route's approved deviation delta from V7ns: a larger one is cut to it. A renewal has no delta of its own (it
         keeps what the owner approved then, with the route's own limits); then min with the hard caps and every constraint
      3  its inputs are fresh and complete
      4  the running code and settings are the approved manifest
      5  the route is not demoted for harm (T5) and its loss budget is not spent (T1)
      6  its turnover of the day is within the route's throttle (the number the owner approved, or the setting when that is lower)
  The first valid proposal in the given order moves the core (stage 0 lets one route move it at a time); every other one is ignored. With no
  proposal at all T = V7ns: bit for bit the plan of stage 1, the executor's own multipliers after it.

  The envelope never raises the target by itself. When it refuses a route that had held the target more than one lot under F (its approval
  expired, it was demoted, the envelope was turned on over it), the target comes back to F by at most one lot a day, or at once with the
  owner's approval of the step (route 'envelope_step'). V7ns's own moves pass through that gap unchanged; a route that ends by its own
  rule or by the owner's click is not a step of the envelope.

  An experiment (budgeted()) is the one controller whose proposal is not a deviation of one lot: the owner's click that starts it is its approval, and that
  record carries its own limit, the budget in dollars. It passes as it is while the approval stands, names this idea, its inputs are fresh, its
  loss cap is not spent and its target stays inside the budget; anything else is the V7ns target, on the experiment's own dollars.

decide(), evaluate() and budgeted() are pure: no clock, no file, no network. The engine's plan builder (live_plan_one) calls them and publishes
plan['envelope']; the pre-trade gate's check 15 reads it (G_ENVELOPE, G_NO_APPROVAL: risk-adding orders only, never an exit)."""
import math

LOT = .00026                       # CEX.IO's minimum order in BTC: "one lot"
DAY = 86400.
TOL = 1e-9
# the routes that can move real money away from V7ns. kind: a T3 / consent kind; where: 'core' (it moves the core's target) or the sleeve whose
# buys it allows. The range buy is V7's own track and needs none.
ROUTES = {
    'ai_authority': dict(kind='ai_authority', where='core', he='מוח AI על יעד הליבה'),
    'champion': dict(kind='autonomy', where='core', he='האלוף של הלולאה (בסמכות) על יעד הליבה'),
    'one_real': dict(kind='one_real', where='core', he='ההחלטה האחת על יעד הליבה'),
    'experiment': dict(kind='experiment', where='experiment', he='ניסוי בכסף קטן'),
    'harvest_real': dict(kind='harvest_real', where='harvest', he='קציר הטווח בכסף אמיתי'),
    'swing': dict(kind='swing', where='swing', he='תנודה קצרה בכסף אמיתי'),
    'lab_rule': dict(kind='lab_rule', where='lab', he='כללי מעבדה בכסף אמיתי'),
}
LIMITS = ('delta_lots', 'turn_max', 'budget_usd', 'loss_cap_pct')          # what an approval's record may limit; a larger number in a renewal waits like a new approval
SLEEVE_ROUTE = dict(harvest='harvest_real', swing='swing', lab='lab_rule', experiment='experiment')
WHY_HE = dict(no_approval='אין אישור שלך למסלול הזה', expired='האישור שלך פג', revoked='האישור בוטל', stale='הקלט של ההצעה ישן או חסר', manifest='הקוד או ההגדרות שרצים לא אושרו',
              harm='המסלול הורד בגלל נזק', loss_budget='תקציב ההפסד של המסלול נגמר', throttle='המסלול מעבר לתקרת השינויים היומית', bad_target='היעד המוצע לא מספר חוקי', rule_error='החישוב של הכלל שלו נכשל, ולכן אין הצעה',
              budget='היעד גדול מהתקציב שאישרת', clipped='היעד המוצע נחתך לסטייה שאישרת', capped='היעד המוצע נחתך לתקרה או לאילוץ', no_target='אין יעד של V7 בנר הזה', step='עולה חזרה ליעד של V7 עד מנה ביום', error='החישוב של המעטפת נכשל')


def _num(x):
    if x is None or isinstance(x, bool): return None
    try: v = float(x)
    except (TypeError, ValueError): return None
    return v if math.isfinite(v) else None


def lot_frac(px, equity, base_min=LOT):
    """one lot as a fraction of the account (what a target is measured in); None when unknown"""
    p, e = _num(px), _num(equity)
    return float(base_min) * p / e if p and e and e > 0 else None


def floor_target(v7ns, constraints=None):
    """F: the lowest of V7ns and every active reduce-only constraint; None when V7 gives no target"""
    v = _num(v7ns)
    if v is None: return None
    for c in (constraints or {}).values():
        c = _num(c)
        if c is not None: v = min(v, c)
    return v


# ---------------------------------------------------------------- the approvals
def approvals_of(records, renewals, now, acct=None):
    """{route: dict(expires, delta_lots, src, id, t, state)} of the approvals in force now for one account: the T4 records of kind 'route' (the newest per
    route decides; a revocation is a record too), then T3's renewal list (enforced here only as "still approved until the deadline"). A
    record that is not the owner's is no approval."""
    out = {}; last = {}
    for r in records or ():
        if not isinstance(r, dict) or r.get('kind') != 'route_approve' or r.get('by') != 'user': continue
        L = r.get('limits') or {}
        if acct is not None and L.get('acct') not in (None, acct): continue
        k = str(r.get('route') or '')
        if k and (_num(r.get('t')) or 0.) >= (_num((last.get(k) or {}).get('t')) or -1.): last[k] = r
    R = renewals if isinstance(renewals, dict) else {}; dl = _num(R.get('deadline'))
    for x in R.get('listed') or ():
        k = str(x.get('kind') or '')
        if acct is not None and x.get('acct') not in (None, acct): continue
        for n, v in ROUTES.items():
            if v['kind'] == k and n not in last: out[n] = dict(expires=dl, delta_lots=None, src='renewal', id=None, state='expired' if dl is None or now >= dl else 'ok')
    for k, r in last.items():
        L = r.get('limits') or {}; ex = _num(r.get('expires'))
        st = 'revoked' if L.get('revoke') else ('expired' if ex is None or now >= ex else 'ok')      # a record without an expiry is no standing approval
        out[k] = dict(expires=ex, delta_lots=_num(L.get('delta_lots')), src='approval', id=r.get('id'), t=_num(r.get('t')), state=st, **{q: L[q] for q in ('turn_max', 'budget_usd', 'loss_cap_pct', 'idea') if L.get(q) is not None})
    return out


def larger(new, old):
    """the limits (LIMITS) in which a new approval of a route asks for more than the one in force: such a renewal is a new approval (V0.11 S2C fix round). A
    limit the one in force does not name (a renewal of the old list, a record written before the limit was) is no smaller than any"""
    out = []
    for k in LIMITS:
        n, o = _num((new or {}).get(k)), _num((old or {}).get(k))
        if o is not None and (n is None or n > o + 1e-9): out.append(k)
    return out


def _valid(route, A, now):
    """None when the route is approved now, else why not"""
    a = (A or {}).get(route)
    if not isinstance(a, dict): return 'no_approval'
    if a.get('state') == 'revoked': return 'revoked'
    ex = _num(a.get('expires'))
    if a.get('state') == 'expired' or ex is None or now >= ex: return 'expired'
    return None


# ---------------------------------------------------------------- the decision
def evaluate(v7ns_target, proposals, approvals, ctx):
    """the core's target. proposals: [dict(route, target, as_of, max_age_s, ok)] in stage 0's order; approvals: approvals_of(). ctx: now, lot (one lot
    as a fraction of the account), constraints {name: cap}, hard_max, manifest_ok (True / False), harmed (routes), spent (routes),
    turned {route: how far the route moved the target today}, turn_max, prev (the 'state' this returned for the last bar), step_ok (the owner
    approved the step up). Returns dict(target, F, v7, accepted [route], codes [(route, why)], gap, state)."""
    c = ctx or {}; now = float(c.get('now') or 0.); lot = _num(c.get('lot')); K = dict(c.get('constraints') or {}); prev = c.get('prev') if isinstance(c.get('prev'), dict) else {}
    v7 = _num(v7ns_target); F = floor_target(v7, K); codes = []; acc = []; T = None; props = [p for p in proposals or () if isinstance(p, dict) and p.get('route')]
    if F is None: return dict(target=None, F=None, v7=None, accepted=[], codes=[('v7ns', 'no_target')], gap=0., state=dict(prev, t=now))
    for p in props:
        r = str(p['route']); x = _num(p.get('target')); why = _valid(r, approvals, now)
        if why is None and x is None: why = 'bad_target'
        if why is None and (p.get('ok') is False or _num(p.get('as_of')) is None or _num(p.get('max_age_s')) is None or now - float(p['as_of']) > float(p['max_age_s'])): why = 'stale'
        if why is None and c.get('manifest_ok') is False: why = 'manifest'
        if why is None and r in (c.get('harmed') or ()): why = 'harm'
        if why is None and r in (c.get('spent') or ()): why = 'loss_budget'
        tm = [v for v in (_num(c.get('turn_max')), _num(((approvals or {}).get(r) or {}).get('turn_max'))) if v is not None]
        if why is None and tm and (_num((c.get('turned') or {}).get(r)) or 0.) > min(tm) + TOL: why = 'throttle'
        if why is not None: codes.append((r, why)); continue
        if acc: continue                                                # one route moves the core at a time: the first valid one
        d = (approvals[r] or {}).get('delta_lots'); y = x
        if d is not None:
            dl = float(d) * lot if lot is not None else 0.               # the deviation the owner approved, in lots of this account
            y = min(max(x, v7 - dl), v7 + dl)
            if abs(y - x) > TOL: codes.append((r, 'clipped'))
        z = min([y] + [v for v in (_num(k_) for k_ in K.values()) if v is not None] + ([float(c['hard_max'])] if _num(c.get('hard_max')) is not None else []))
        z = max(z, 0.)
        if z < y - TOL: codes.append((r, 'capped'))
        T = z; acc.append(r)
    gap = 0.; st = dict(t=now, F=F, route=acc[0] if acc else None)
    if T is None:
        T = F; g0, gt = _num(prev.get('gap0')) or 0., _num(prev.get('gap_t'))
        pr = prev.get('route'); pT, pF = _num(prev.get('T')), _num(prev.get('F')); gr = prev.get('gap_route')
        refused = {r for r, w in codes if w not in ('clipped', 'capped')}
        if g0 > 0 and gr not in refused: g0, gt = 0., None                # the route that made the gap no longer proposes (it ended by its own rule, or the owner turned it off): not the envelope's step
        # the envelope's own act: the route that held the target under F is still proposing and was refused now
        if pr and pr in refused and pT is not None and pF is not None and lot is not None and pF - pT > lot + TOL and pF - pT > g0: g0, gt, gr = pF - pT, now, pr
        if g0 > 0 and gt is not None and not c.get('step_ok'):
            gap = min(max(g0 - lot * (1 + math.floor((now - gt) / DAY + 1e-9)), 0.), F) if lot is not None else min(g0, F)
            if gap > TOL: T = F - gap; codes.append(('envelope', 'step')); st.update(gap0=g0, gap_t=gt, gap_route=gr)
            else: gap = 0.
    st['T'] = T
    return dict(target=T, F=F, v7=v7, accepted=acc, codes=codes, gap=gap, state=st)


def decide(v7ns_target, proposals, approvals, ctx):
    """(target, accepted_routes, fallback_codes): evaluate() in the design's form. Never raises: an error is doubt, and doubt is F."""
    try:
        r = evaluate(v7ns_target, proposals, approvals, ctx); return r['target'], r['accepted'], r['codes']
    except Exception as e:
        try: F = floor_target(v7ns_target, (ctx or {}).get('constraints'))
        except Exception: F = _num(v7ns_target)
        return F, [], [('envelope', f'error:{type(e).__name__}')]


def budgeted(p, approvals, ctx):
    """the experiment's proposal: (ok, why). p: dict(target 0..1 of the experiment's dollars, as_of, max_age_s, ok, idea, budget_usd: the dollars it runs on
    (the smaller of its budget and the account), lost_usd: what it has lost, error: its rule failed). Its approval names the idea and the budget; one with no numbers of
    its own (the renewal list: an experiment that ran before V0.11) keeps the experiment's own. ctx: now, manifest_ok, harmed, spent."""
    c = ctx or {}; p = p or {}; now = float(c.get('now') or 0.); r = str(p.get('route') or 'experiment'); a = (approvals or {}).get(r) or {}; x = _num(p.get('target')); why = _valid(r, approvals, now)
    if why is None and a.get('idea') is not None and str(a['idea']) != str(p.get('idea')): why = 'no_approval'          # the approval of another experiment
    if why is None and p.get('error'): why = 'harm' if r in (c.get('harmed') or ()) else 'rule_error'          # its rule raised: no input (V0.11 S2C second fix round)
    if why is None and x is None: why = 'bad_target'
    if why is None and (p.get('ok') is False or _num(p.get('as_of')) is None or _num(p.get('max_age_s')) is None or now - float(p['as_of']) > float(p['max_age_s'])): why = 'stale'
    if why is None and c.get('manifest_ok') is False: why = 'manifest'
    if why is None and r in (c.get('harmed') or ()): why = 'harm'
    bud = _num(a.get('budget_usd')); cap = _num(a.get('loss_cap_pct')); lost = _num(p.get('lost_usd'))
    if why is None and (r in (c.get('spent') or ()) or (bud is not None and cap is not None and lost is not None and lost > bud * cap / 100. + 1e-9)): why = 'loss_budget'
    if why is None and (x < -TOL or x > 1. + TOL): why = 'budget'                    # more than all of its dollars (or a short) is beyond any budget
    use = _num(p.get('budget_usd'))
    if why is None and bud is not None and (use is None or x * use > bud + .01): why = 'budget'
    return why is None, why


def sleeves(active, approvals, ctx):
    """the approval of every sleeve route that is in real money now: {sleeve: dict(ok, route, why, expires, src)}. active: the sleeve names. The
    core at F and the range buy need none. An exit is never asked."""
    c = ctx or {}; now = float(c.get('now') or 0.); out = {}
    for s in active or ():
        r = SLEEVE_ROUTE.get(s)
        if r is None: continue
        why = _valid(r, approvals, now)
        if why is None and c.get('manifest_ok') is False: why = 'manifest'
        if why is None and r in (c.get('harmed') or ()): why = 'harm'
        if why is None and r in (c.get('spent') or ()): why = 'loss_budget'
        a = (approvals or {}).get(r) or {}
        out[s] = dict(ok=why is None, route=r, why=why, expires=a.get('expires'), src=a.get('src'))
    return out


def turned(st, route, target, day):
    """how far a route has moved the target today (the throttle's count), kept in the engine's record of the account: {day, last, sum} by route"""
    if route is None or _num(target) is None: return 0.
    T = st.setdefault('turn', {}); x = T.get(route)
    if not isinstance(x, dict) or x.get('day') != day: x = T[route] = dict(day=day, last=(x or {}).get('last') if isinstance(x, dict) else None, sum=0.)
    if _num(x.get('last')) is not None: x['sum'] = round(float(x['sum']) + abs(float(target) - float(x['last'])), 6)
    x['last'] = round(float(target), 6); return float(x['sum'])


def why_he(codes):
    out = []
    for r, w in codes or ():
        h = ROUTES.get(r, {}).get('he') or ('המעטפת' if r == 'envelope' else 'V7' if r == 'v7ns' else r)
        out.append(f"{h}: {WHY_HE.get(w, WHY_HE['error'] if str(w).startswith('error') else w)}")
    return ' · '.join(out)
