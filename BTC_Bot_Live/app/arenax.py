#!/usr/bin/env python3
"""9.9.22: the arena's accounts on every coin. An account that earns on bitcoin alone has one history to be lucky in. The same account,
unchanged, is run on each coin's hourly candles; its daily results are averaged across the coins, and that one series is judged
(FIT apart from the last 180 days). The bar is the arena's own: it counts every account the arena ever tried.
Only accounts that read nothing but the price can be moved to another coin (the other data is bitcoin's). Paper only."""
import math, time
import numpy as np, pandas as pd


def coin_frame(k):
    """the collector's table (t, o, h, l, c, v) as the arena's candles"""
    k = k.drop_duplicates('t', keep='last').sort_values('t')
    return pd.DataFrame(dict(open=k.o.values, high=k.h.values, low=k.l.values, close=k.c.values, volume=k.v.values), index=pd.to_datetime(k.t.values, unit='s', utc=True))


def run(frames, pop, tested, top=16, min_coins=3):
    import arena as AR
    Ms = {}
    for s, h in frames.items():
        if len(h) >= 24 * 500:
            try: Ms[s] = AR.Market(h.iloc[-24 * AR.HIST_DAYS:], None)
            except Exception: continue
    if len(Ms) < min_coins: return dict(ok=False, why=f'צריך לפחות {min_coins} מטבעות עם 500 ימים; יש {len(Ms)}')
    any_m = next(iter(Ms.values())); price_kinds = set(any_m.kinds()); gs = [g for g in pop if g['kind'] in price_kinds and not (g['kind'] == 'compose' and g['p'].get('entry') in AR.ENTRY_NEEDS)][:top]
    need = AR.t_required(tested) if hasattr(AR, 't_required') else round(math.sqrt(2 * math.log(max(2, tested))) + .5, 2); rows = []
    for g in gs:
        D = {}
        for s, M in Ms.items():
            try: D[s] = AR.daily(M, AR.net(M, AR.position(M, g)))
            except Exception: continue
        if len(D) < min_coins: continue
        T = pd.DataFrame(D); pooled = T.mean(axis=1).dropna(); cut = pooled.index[-1] - pd.Timedelta(days=AR.HOLD_DAYS); f = pooled[pooled.index < cut]; h = pooled[pooled.index >= cut]
        pos = int(sum(float(T[c][T.index >= cut].sum()) > 0 for c in T)); th = AR.tstat(h.values); tf = AR.tstat(f.values)
        rows.append(dict(id=AR.gid(g), text=AR.describe(g), kind=g['kind'], coins=len(D), fit_t=round(float(tf), 2), hold_t=round(float(th), 2), hold_ret_pct=round(float(np.prod(1 + h.values) - 1) * 100, 2),
                         coins_positive=pos, passed=bool(th >= need and tf > 0)))
    rows.sort(key=lambda r: -r['hold_t'])
    return dict(ok=True, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), coins=sorted(c.replace('USDT', '') for c in Ms), accounts=len(rows), skipped=len(pop) - len(gs), t_required=need, rows=rows, passed=[r['text'] for r in rows if r['passed']],
                note='העלות כאן היא של הזירה (0.3% לכל שינוי), גבוהה מזו של בורסת חוזים. חשבונות שקוראים נתונים שאינם מחיר לא נבדקים כאן.')
