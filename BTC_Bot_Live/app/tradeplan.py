"""9.9.17: one plan of the account's next steps, with what each step is expected to cost. On paper (shown and recorded; it sends nothing).

Until now each part of the account (the core that follows V7, the harvest ladder, the range buy, the swing) decided by itself and took
its dollars as it came. Nobody put the wants side by side, so two parts could work against each other (the core selling while the
harvest buys), or a part could ask for dollars that another had already been promised.

plan(status) reads what the executor already publishes and returns, for this moment:
  steps      every order a part wants now: side, dollars, the reason, its cost in dollars (fee and half a spread) and the cost as a
             share of the step; a step under the exchange's minimum is listed as 'accumulating', not as an order;
  order      the steps in the order the free dollars are given: exits first (they free money and cut risk), then the core (the
             tested rule), then the harvest ladder, then the rest;
  conflicts  a buy and a sell of different parts at the same moment (they pay two fees to move nothing), and wants larger than the
             free dollars;
  verdict    one sentence.
The daily count of conflicts and of steps that cost more than 1% of their size goes to the research queue: if they are frequent, that
is where a merged planner would earn its place on real money. Nothing here changes an order."""
PRIORITY = dict(exit=0, core=1, harvest=2, bid=3, swing=4, other=5)
COSTLY = .01


def plan(status, fee=.0025, half_spread=.00015):
    s = status or {}; ex = s.get('explain') or {}; q = s.get('quote') or {}; px = q.get('mid'); hv = s.get('harvest') or {}; holds = s.get('holds') or {}
    mn = float(ex.get('min_usd') or 12.); free = holds.get('free_usd'); steps = []
    def add(part, side, usd, why, kind=None):
        usd = abs(float(usd)); cost = usd * (fee + half_spread)
        steps.append(dict(part=part, side=side, usd=round(usd, 2), why=why, kind=kind or ('exit' if side == 'sell' else part), cost_usd=round(cost, 4),
                          cost_pct=round((fee + half_spread) * 100, 3), state='order' if usd >= mn else 'accumulating', vs_min=round(usd / mn, 2) if mn else None))
    g = ex.get('gap_usd')
    if g is not None and abs(float(g)) >= .01 and ex.get('state') not in ('too_small', 'not_trading', 'no_twin', 'waiting_data'):
        add('core', 'buy' if g > 0 else 'sell', g, f"הליבה: היעד {round(float(ex.get('target') or 0) * 100)}%, פער {float(g):+.2f}$")
    b = hv.get('buy') or {}
    if hv.get('mode') == 'real' and (b.get('usd') or b.get('amt')): add('harvest', 'buy', b.get('usd') or b.get('amt'), f"קציר: קנייה ברמה {b.get('level') or b.get('price')}")
    for l in ((hv.get('real') or {}).get('lots') or [])[:3]:
        if l.get('sell_cid') is None and l.get('q') and px: add('harvest', 'sell', float(l['q']) * float(px), 'קציר: מנה בלי פקודת מכירה', kind='exit')
    steps.sort(key=lambda x: (PRIORITY.get(x['kind'], 9), -x['usd'])); conflicts = []
    live = [x for x in steps if x['state'] == 'order']; buys = [x for x in live if x['side'] == 'buy']; sells = [x for x in live if x['side'] == 'sell']
    if buys and sells and {x['part'] for x in buys} != {x['part'] for x in sells}:
        conflicts.append(dict(kind='opposite', text=f"{', '.join(sorted({x['part'] for x in sells}))} מוכר בזמן ש-{', '.join(sorted({x['part'] for x in buys}))} קונה: שתי עמלות על תנועה שמתקזזת",
                              waste_usd=round(2 * min(sum(x['usd'] for x in buys), sum(x['usd'] for x in sells)) * (fee + half_spread), 4)))
    want = sum(x['usd'] for x in buys)
    if free is not None and want > float(free) + .01: conflicts.append(dict(kind='short_of_cash', text=f'הקניות רוצות {want:.2f}$ ויש {float(free):.2f}$ פנויים: לפי הסדר, {buys[0]["part"]} ראשון', short_usd=round(want - float(free), 2)))
    left = float(free) if free is not None else None
    for x in buys:
        if left is None: x['funded'] = None
        else: x['funded'] = bool(left >= x['usd'] - .01); left = max(0., left - x['usd'])
    n_acc = sum(1 for x in steps if x['state'] == 'accumulating')
    verdict = 'אין צעד לבצע עכשיו' if not steps else (f"{len(live)} צעדים לביצוע" + (f", {n_acc} נצברים מתחת למינימום ({mn:.0f}$)" if n_acc else '') + (f"; {len(conflicts)} התנגשויות" if conflicts else '; בלי התנגשויות'))
    return dict(steps=steps, conflicts=conflicts, free_usd=free, min_usd=round(mn, 2), verdict=verdict, n_orders=len(live), n_conflicts=len(conflicts))


class Tally:
    """How often the plan found a conflict, kept by day (state/tradeplan.json)."""
    def __init__(self, home):
        import os, json
        self.path = os.path.join(home, 'state', 'tradeplan.json'); self._json = json; self._os = os
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = dict(days={})

    def note(self, day, p):
        d = self.st['days'].setdefault(day, dict(bars=0, with_steps=0, conflicts=0, opposite=0, short_of_cash=0, waste_usd=0.))
        d['bars'] += 1; d['with_steps'] += int(bool(p.get('steps'))); d['conflicts'] += int(bool(p.get('conflicts')))
        for c in p.get('conflicts') or []: d[c['kind']] = d.get(c['kind'], 0) + 1; d['waste_usd'] = round(d['waste_usd'] + float(c.get('waste_usd') or 0), 4)
        for k in sorted(self.st['days'])[:-120]: self.st['days'].pop(k)
        if d['bars'] % 12 == 1:
            self._os.makedirs(self._os.path.dirname(self.path), exist_ok=True)
            with open(self.path + '.tmp', 'w', encoding='utf-8') as f: self._json.dump(self.st, f, ensure_ascii=False)
            self._os.replace(self.path + '.tmp', self.path)

    def view(self):
        D = self.st['days']; ks = sorted(D)[-30:]; tot = dict(days=len(ks), bars=sum(D[k]['bars'] for k in ks), conflicts=sum(D[k]['conflicts'] for k in ks), opposite=sum(D[k].get('opposite', 0) for k in ks),
                                                           short_of_cash=sum(D[k].get('short_of_cash', 0) for k in ks), waste_usd=round(sum(D[k].get('waste_usd', 0) for k in ks), 4))
        tot['conflict_pct'] = round(tot['conflicts'] / tot['bars'] * 100, 1) if tot['bars'] else None; return dict(last30=tot, days=[dict(day=k, **D[k]) for k in ks[-10:]])
