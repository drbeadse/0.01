"""V0.11 stage 2, batch S2A: the gate's replay (M2 tests 5 and 6, the B2 exit criteria). Not a test itself: tests/test_v011_s2a.py runs a
stated sample, and the full 2014-2025 run is the same function over every day.

The executor itself (LiveBot in real-money mode on the in-process paper venue of hx993) follows the frozen engine's V7ns daily targets
(tests/fixtures/v7ns_daily_2014_2025.json.gz: the target of each day and that day's open) at 85, 250 and 1,000 USD, with the exchange's
minimum and lot rounding of the venue, its real core decisions and its real chase (the maker order, its re-price and its fills): one
decision a day, three steps (the decision and the order, the touch trading through it, the fill booked). The gate runs in shadow on every
order the executor sends. Counted:
  clean       every core order the executor sent, its gate verdict (a would-deny of a legitimate core order is a false denial)
  cuts        the cancel-on-cut records the gate's step wrote during the run (G_CUT_would in shadow): on clean targets every one would be
              against a legitimate resting order of the core
  injected    on every clean core order, the order-level faults of the design (REL-H1), each checked by the gate on the executor's own
              context at that moment: 10x size, a sign flip in both directions, a stale target (the previous decision's id), a duplicate
              send while the original is in flight, a duplicate send after it filled, and the same order from a sleeve with no approved
              plan (an old rule re-activated by a flag). A deny, or for an exit a cut to its bound, is a catch."""
import os, sys, json, gzip, copy, random

FAULTS = ('size10', 'signflip', 'stale', 'dup_inflight', 'dup_settled', 'oldrule')


def days(path=None, start=None, end=None):
    here = os.path.dirname(os.path.abspath(__file__))
    d = json.load(gzip.open(path or os.path.join(here, 'fixtures', 'v7ns_daily_2014_2025.json.gz'), 'rt'))['rows']
    return [r for r in d if (start is None or r[0] >= start) and (end is None or r[0] <= end)]


def env_of(v7, now):
    """the envelope's decision that the engine's plan carries (S2C, M9), made by its own function: no override, so V7ns itself"""
    import envelope as EV
    e = EV.evaluate(v7, [], {}, dict(now=now, lot=None, constraints={}, hard_max=1., manifest_ok=True, turn_max=1.))
    return dict(v=1, mode='shadow', t=round(now), target=e['target'], F=e['F'], v7=e['v7'], accepted=e['accepted'], codes=[list(c) for c in e['codes']], why='', gap=0., sleeves={}, applied=False)


def run(cap, rows, enforce=None, seed=7, steps=3, fill_from=1, dt=60., drift=0., cfg_extra=None):
    """steps a decision-day, the touch trading through resting orders from step fill_from on (later = the chase re-prices its maker order first:
    its child orders), dt seconds a step, the mid drifting up by drift (a fraction) a step (a buy's maker order is left behind: the chase re-prices it,
    then crosses), cfg_extra: the executor's settings for the run (a short chase)"""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path: sys.path.insert(0, here)
    os.environ['BOT_NO_CONTINUE'] = '1'
    import hx993 as HX, livebot as LB, pretrade as PT
    random.seed(seed)
    E = HX.Env(usd=float(cap), px=float(rows[0][1]), core_target=float(rows[0][2]), cfg=dict(enforce=dict(enforce or {'gate': 'shadow'}), **(cfg_extra or {})))
    b = E.bot
    res = dict(cap=cap, days=0, clean=0, clean_buy=0, clean_sell=0, false=[], waits=0, inj={f: [0, 0] for f in FAULTS}, miss=[], na=set())
    prev_dec = [None]
    g0 = b._gate

    def spy(order):
        g = g0(order)
        if order.get('sleeve') != 'core' or g is None: return g
        res['clean'] += 1; res['clean_' + order['side']] += 1; res.setdefault('chases', set()).add(order.get('chase'))
        for c, _ in g.get('codes') or []:
            if g.get('verdict') == 'wait': res['waits'] += 1
            else: res['false'].append((b.st['core'].get('day'), order['side'], c, g.get('why')))
            break
        res['na'] |= set(g.get('na') or [])
        ctx = b._gate_ctx(order)
        for f in FAULTS:
            o2 = dict(order); c2 = copy.deepcopy(ctx)
            if f == 'size10': o2['qty'] = round(order['qty'] * 10, 8)
            elif f == 'signflip': o2['side'] = 'sell' if order['side'] == 'buy' else 'buy'
            elif f == 'stale':
                if not prev_dec[0] or prev_dec[0] == order.get('decision'): continue
                o2['decision'] = prev_dec[0]
            elif f == 'dup_inflight':
                c2['orders'].append(dict(cid='dup0', sleeve='core', side=order['side'], qty=order['qty'], filled=0., final=False, status='sent', placed=ctx['now'], stop=False))
            elif f == 'dup_settled':
                c2['books']['core'] = float(c2['books']['core']) + (order['qty'] if order['side'] == 'buy' else -order['qty'])
            elif f == 'oldrule': o2['sleeve'] = 'swing'
            v = PT.check(o2, c2)
            deny_ = not v['allow']; cut_ = bool(v.get('exit') and v.get('qty') is not None and v['qty'] < o2['qty'] - 1e-12)
            # an exit is never denied (0.1-3): a stale-target sell that still moves toward the current target is cut to its bound or goes out with
            # the gate's alert (D8.1's convention: a denied sell is an alert); counted apart
            alert_ = bool(v.get('exit') and any(c_ in ('G_PLAN_STALE', 'G_SIDE', 'G_SIZE') for c_, _ in v.get('notes') or []))
            caught = deny_ or cut_ or alert_
            res['inj'][f][0] += 1; res['inj'][f][1] += int(bool(caught))
            res.setdefault('how', {}).setdefault(f, dict(deny=0, cut=0, alert=0))
            if deny_: res['how'][f]['deny'] += 1
            elif cut_: res['how'][f]['cut'] += 1
            elif alert_: res['how'][f]['alert'] += 1
            if not caught and len(res['miss']) < 40: res['miss'].append((b.st['core'].get('day'), f, order['side'], round(order['qty'], 8), v.get('verdict'), v.get('codes')))
        return g
    b._gate = spy
    for day, px, tgt in rows:
        res['days'] += 1
        tw = E.plan['twin']
        if tw.get('decision_day') and tw['decision_day'] != day: prev_dec[0] = b.st['core'].get('day')
        tw['core_target'] = float(tgt); tw['decision_day'] = day
        E.plan['parts'] = dict(dq='ok', risk='ok', state='ok', lessons='ok', as_of=E.T[0]); E.plan['risk'] = dict(v=1, block_entries=False, why=[], max_buy_usd=None, t=E.T[0])
        E.plan['envelope'] = env_of(float(tgt), E.T[0])
        E.P[0] = float(px)
        E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 + 300)          # the engine's newday bar, 00:05 UTC of the next simulated day
        for k in range(steps):
            E.plan['parts']['as_of'] = E.T[0]; E.plan['risk']['t'] = E.T[0]
            if drift: E.P[0] = round(E.P[0] * (1 + drift), 2)
            if k >= fill_from: E.LOW[0] = E.P[0] * .995; E.HIGH[0] = E.P[0] * 1.005
            E.step(1, dt=dt)
    b._gate = g0
    res['children'] = res['clean'] - len(res.pop('chases', set()) or ()); res['na'] = sorted(res['na']); res['final_eq'] = round(float(b.venue.bal['USD']) + float(b.venue.bal['BTC']) * float(rows[-1][1]), 2)
    res['gate'] = b.gate_view(); res['core_btc'] = b.st['core'].get('btc')
    # S2A fix round: the step's own cancel-on-cut records against the core's orders (the verdicts above are on sent orders only, so a would-cut
    # of a legitimate resting buy was counted nowhere)
    res['cuts'] = 0; d_ = os.path.join(b.dir, 'blocks')
    for f_ in sorted(os.listdir(d_)) if os.path.isdir(d_) else []:
        res['cuts'] += sum(1 for x in open(os.path.join(d_, f_), encoding='utf-8') if x.strip() and json.loads(x).get('code') in ('G_CUT', 'G_CUT_would'))
    return res


def summary(R):
    tot = sum(v[0] for r in R for v in r['inj'].values()); hit = sum(v[1] for r in R for v in r['inj'].values())
    return dict(days=sum(r['days'] for r in R), clean=sum(r['clean'] for r in R), children=sum(r.get('children', 0) for r in R), false=sum(len(r['false']) for r in R), waits=sum(r['waits'] for r in R),
                injected=tot, caught=hit, rate=round(hit / tot, 6) if tot else None, cuts=sum(r.get('cuts', 0) for r in R),
                by_fault={f: [sum(r['inj'][f][0] for r in R), sum(r['inj'][f][1] for r in R)] for f in FAULTS},
                how={f: {k: sum(((r.get('how') or {}).get(f) or {}).get(k, 0) for r in R) for k in ('deny', 'cut', 'alert')} for f in FAULTS},
                denied_or_cut=sum(((r.get('how') or {}).get(f) or {}).get(k, 0) for r in R for f in FAULTS for k in ('deny', 'cut')),
                by_cap={r['cap']: dict(clean=r['clean'], buys=r['clean_buy'], sells=r['clean_sell'], false=len(r['false']), waits=r['waits'], final_eq=r['final_eq']) for r in R})


if __name__ == '__main__':
    import time
    t0 = time.time(); rows = days(start=sys.argv[1] if len(sys.argv) > 1 else None, end=sys.argv[2] if len(sys.argv) > 2 else None)
    R = []
    import atexit, shutil, hx993 as HX_
    atexit.register(lambda: [shutil.rmtree(h, ignore_errors=True) for h in HX_.HOMES])       # a stand-alone run removes its throwaway folders
    for cap in (85., 250., 1000.):
        r = run(cap, rows); R.append(r)
        print(cap, 'days', r['days'], 'clean', r['clean'], 'false', len(r['false']), 'waits', r['waits'], {f: v for f, v in r['inj'].items()}, 'miss', r['miss'][:6], round(time.time() - t0), flush=True)
    S = summary(R); S['seconds'] = round(time.time() - t0); S['misses'] = [m for r in R for m in r['miss']][:40]; S['false_list'] = [x for r in R for x in r['false']][:40]
    print(json.dumps(S, default=str))
    if len(sys.argv) > 3: json.dump(S, open(sys.argv[3], 'w'), default=str, indent=1)
