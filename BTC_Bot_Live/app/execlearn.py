"""9.9.14 (track 3 of the plan: execution learning, on paper first). How long should an order wait as a limit before it goes at once?

The executor has one fixed answer: a limit at the best price, repriced every 15 minutes, and after 4 hours the rest at once (or never,
in limit-only mode). Nothing ever measured whether 4 hours is right for this market. This module measures it, on paper:

  events    every change of V7's own daily target since 2022 (the trades the core really has to make), at 00:05 UTC of the day of that
            target: the engine trades row D's target in the first 5 minutes of day D (V0.11 FINB, OWN-1: until then a day later);
  policies  wait 0 (at once), 15 minutes, 1 hour, 4 hours (today), 24 hours, each then at once; and limit-only (never at once, given
            up after 72 hours);
  the fill  a limit rests at the best price of its side (the minute's close less half a spread) and is moved every 15 minutes. It is
            filled only when a later minute trades THROUGH it (low strictly below a buy, high strictly above a sell): touching is
            not enough, which is the cautious choice for a small order at the back of the queue;
  the cost  the price paid against the price at the decision, in basis points, plus the fee of that kind of fill (maker for a limit,
            taker for an order at once), signed so that higher is worse. An order limit-only never filled costs the move it missed.

Learning honestly: the best waiting time is chosen on the first 60% of the events and reported on the last 40%, which it never saw.
The result is a recommendation. It changes no order: a choice that passes is a proposal that waits for the owner's answer
(engine_safety.exec_propose; off = 9.9.17: the engine sets the wait by itself, engine.exec_apply).

A second table compares the model with reality: the account's own filled orders (what they cost against the mid when they were placed)
beside what the model says for the policy that produced them. If the two differ a lot, the model is not to be trusted yet."""
import json, os, time
import numpy as np, pandas as pd

POLICIES = (('now', 0.), ('m15', .25), ('h1', 1.), ('h4', 4.), ('h24', 24.), ('limit_only', None))
POLICY_HE = dict(now='מיד', m15='לימיט 15 דקות ואז מיד', h1='לימיט שעה ואז מיד', h4='לימיט 4 שעות ואז מיד (היום)', h24='לימיט 24 שעות ואז מיד', limit_only='לימיט בלבד (ויתור אחרי 72 שעות)')
REPRICE_MIN = 15; GIVE_UP_H = 72.
TIMES = 2          # the version of the events' times, kept with a study and with a wait it set: 2 = the engine's own (D 00:05 UTC); without it: a day late (until V0.11 FINB)


def simulate(side, o, h, l, c, wait_h, maker=.0015, taker=.0025, half_spread=.00015):
    """One order. side +1 buy, -1 sell; o,h,l,c: minute arrays from the decision minute on. Returns dict(cost_bp, how, minutes)."""
    p0 = float(o[0]); n = len(c)
    def at_once(i):
        px = float(c[i]) * (1 + side * half_spread); return dict(cost_bp=(side * (px / p0 - 1) + taker) * 1e4, how='taker', minutes=i)
    if wait_h is not None and wait_h <= 0: return dict(cost_bp=(half_spread + taker) * 1e4, how='taker', minutes=0)
    end = int(min(n - 1, (GIVE_UP_H if wait_h is None else wait_h) * 60)); lim = p0 * (1 - side * half_spread)
    for i in range(1, end + 1):
        if (i - 1) % REPRICE_MIN == 0 and i > 1: lim = float(c[i - 1]) * (1 - side * half_spread)
        if (side > 0 and l[i] < lim) or (side < 0 and h[i] > lim):
            return dict(cost_bp=(side * (lim / p0 - 1) + maker) * 1e4, how='maker', minutes=i)
    if wait_h is None: return dict(cost_bp=side * (float(c[end]) / p0 - 1) * 1e4, how='missed', minutes=end)
    return at_once(end)


def events_from_v7(days, since='2022-01-01'):
    """V7's own target changes: [(time of the order, side)]. days: V7's daily frame with 'target' (index = the day D the target is traded in: the engine's ledger has
    row D's trade at D 00:05 UTC, the end of the day's first 5-minute bar)."""
    t = pd.to_numeric(days['target'], errors='coerce').ffill(); d = t.diff(); out = []
    for day, x in d.items():
        if x is None or not np.isfinite(x) or abs(x) < 1e-9 or str(day)[:10] < since: continue
        out.append((pd.Timestamp(day) + pd.Timedelta(minutes=5), 1 if x > 0 else -1))
    return out


def study(m, events, maker=.0015, taker=.0025, half_spread=.00015, train=.6):
    """m: minute bars (open, high, low, close; UTC index). Returns the table per policy on the train part and on the test part, the
    policy chosen on train, and what it would have changed on test against today's 4 hours."""
    ix = m.index; O = m['open'].values; H = m['high'].values; L = m['low'].values; C = m['close'].values; rows = []
    for t, side in events:
        t = t if t.tzinfo is not None else t.tz_localize('UTC'); i = int(ix.searchsorted(t))
        if i >= len(ix) - 60 or (ix[i] - t) > pd.Timedelta(minutes=30): continue
        j = min(len(ix), i + int(GIVE_UP_H * 60) + 2); r = dict(t=str(ix[i]), side=side)
        for name, w in POLICIES: r[name] = simulate(side, O[i:j], H[i:j], L[i:j], C[i:j], w, maker, taker, half_spread)
        rows.append(r)
    n = len(rows)
    if n < 20: return dict(ok=False, why=f'רק {n} שינויי יעד עם נתוני דקות; צריך לפחות 20', n=n)
    k = int(n * train)
    def table(part):
        out = {}
        for name, _ in POLICIES:
            x = np.array([r[name]['cost_bp'] for r in part]); hw = [r[name]['how'] for r in part]
            out[name] = dict(label=POLICY_HE[name], n=len(x), mean_bp=round(float(x.mean()), 2), median_bp=round(float(np.median(x)), 2), p90_bp=round(float(np.percentile(x, 90)), 2),
                             se_bp=round(float(x.std(ddof=1) / np.sqrt(len(x))), 2) if len(x) > 1 else None, maker_pct=round(hw.count('maker') / len(hw) * 100, 1),
                             missed_pct=round(hw.count('missed') / len(hw) * 100, 1), minutes_median=float(np.median([r[name]['minutes'] for r in part])))
        return out
    tr = table(rows[:k]); te = table(rows[k:]); cand = [p for p, w in POLICIES if w is not None]       # limit-only is reported, never chosen: it can miss the trade
    best = min(cand, key=lambda p: tr[p]['mean_bp']); d = np.array([r[best]['cost_bp'] - r['h4']['cost_bp'] for r in rows[k:]])
    se = float(d.std(ddof=1) / np.sqrt(len(d))) if len(d) > 1 and d.std(ddof=1) > 0 else None
    gain = dict(policy=best, label=POLICY_HE[best], vs_h4_bp=round(float(d.mean()), 2), se_bp=None if se is None else round(se, 2), t=None if not se else round(float(d.mean() / se), 2), n=len(d))
    if best == 'h4': text = 'על החלק שנבחר ממנו, 4 שעות (מה שהבוט עושה היום) היא ההמתנה הזולה ביותר. אין מה לשנות.'
    elif gain['t'] is not None and gain['t'] <= -2: text = f"{POLICY_HE[best]} הייתה זולה מ-4 שעות ב-{-gain['vs_h4_bp']:.1f} נקודות בסיס לפקודה על החלק שלא נראה (t={gain['t']}). מועמדת לשינוי, בהחלטה שלך."
    else: text = f"{POLICY_HE[best]} נבחרה על החלק הראשון, אבל על החלק שלא נראה ההפרש מול 4 שעות הוא {gain['vs_h4_bp']:+.1f} נקודות בסיס (t={gain['t']}): לא מובהק. אין המלצה לשנות."
    return dict(ok=True, n=n, n_train=k, n_test=n - k, since=rows[0]['t'][:10], until=rows[-1]['t'][:10], train=tr, test=te, chosen=gain, text=text,
                fees=dict(maker_bp=maker * 1e4, taker_bp=taker * 1e4, half_spread_bp=half_spread * 1e4), made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()))


def reality(orders):
    """The account's own filled orders: cost against the mid when the order was placed, in basis points, with the fee paid."""
    rows = []
    for o in (orders or {}).values():
        q = float(o.get('filled') or 0); avg = o.get('avg'); mid = o.get('mid')
        if q <= 0 or not avg or not mid: continue
        sd = 1 if o.get('side') == 'buy' else -1; usd = q * float(avg); fee = float(o.get('fee') or 0)
        rows.append(dict(sleeve=o.get('sleeve'), bp=(sd * (float(avg) / float(mid) - 1) + (fee / usd if usd else 0)) * 1e4, usd=usd, maker=bool(o.get('maker')) if o.get('maker') is not None else 'IOC' not in str(o.get('tif'))))
    if not rows: return dict(n=0)
    x = np.array([r['bp'] for r in rows]); core = np.array([r['bp'] for r in rows if r['sleeve'] == 'core'])
    return dict(n=len(rows), mean_bp=round(float(x.mean()), 2), median_bp=round(float(np.median(x)), 2), maker_pct=round(sum(r['maker'] for r in rows) / len(rows) * 100, 1),
                core_n=int(len(core)), core_mean_bp=round(float(core.mean()), 2) if len(core) else None, usd=round(sum(r['usd'] for r in rows), 2),
                note='מעט מדי מילויים להשוואה' if len(rows) < 30 else None)


def fill_share(home, account='live'):
    """The check of the fill model against the exchange's own list of the account's orders (state/<account>/exchange_history.json): of
    the core's limit orders, how many were filled before they were moved or cancelled. The model's number for the same thing is the
    maker share of the 15-minute policy."""
    try:
        H = json.load(open(os.path.join(home, 'state', account, 'exchange_history.json'), encoding='utf-8')); R = H.get('rows') or {}
        R = list(R.values()) if isinstance(R, dict) else R
    except Exception: return dict(n=0)
    L = [o for o in R if str(o.get('cid') or '').startswith('blco') and str(o.get('type')) == 'Limit' and str(o.get('status')) in ('filled', 'cancelled', 'partial')]
    f = sum(1 for o in L if float(o.get('filled') or 0) > 0)
    return dict(n=len(L), filled=f, pct=round(f / len(L) * 100, 1) if L else None, note='מעט מדי פקודות להשוואה' if len(L) < 30 else None)


def save(home, res):
    p = os.path.join(home, 'state', 'execlearn.json'); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(res, f, ensure_ascii=False, default=str)
    os.replace(p + '.tmp', p)


def load(home):
    try: return json.load(open(os.path.join(home, 'state', 'execlearn.json'), encoding='utf-8'))
    except Exception: return None
