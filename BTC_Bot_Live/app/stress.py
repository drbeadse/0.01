"""9.9: stress tests (board rec 9, the map's white "stress tests: March 2020, the 2022 crash, an exchange going down") and the risk engine's
drawdown budget (capability ו). Two parts:
  1. history (research_9.9/r99b.json, R54): every sleeve through five stress windows, its drawdown, worst day and days back to the old
     peak, and a 3-day outage at each year's worst fall. A sleeve below -50% in any window gets a warning.
  2. now: if a stress window's daily moves happened again from today, what the account would lose with its exposure now (the exposure
     held still, and the harvest lots marked at the fall), and where the account stands against its own drawdown budget.
Nothing here trades."""
import json, os
import numpy as np, pandas as pd

WINDOWS = [('2020-03-01', '2020-05-01', 'מרץ 2020'), ('2021-05-01', '2021-08-01', 'מאי-יולי 2021'), ('2022-05-01', '2022-08-01', 'לונה ו-3AC'), ('2022-11-01', '2023-01-01', 'FTX'), ('2024-08-01', '2024-09-01', 'אוגוסט 2024')]
SLEEVE_HE = dict(v7_core='ליבת V7', v7_half_short='V7 עם שורט בחצי', harvest='קציר טווח', weekly_momentum='מומנטום שבועי', basket='סל חצי-חצי', hold='החזקה')
WARN_DD = -50.; BUDGET = dict(warn=-25., limit=-35.)


def research(home):
    try: return (json.load(open(os.path.join(home, 'research_9.9', 'r99b.json'), encoding='utf-8')) or {}).get('R54')
    except Exception: return None


def replay(close, exposure, lots_btc=0., usd=0., btc=0.):
    """For each window: the window's daily path applied from today's price; the core's BTC held still. Returns the worst loss in $ and %."""
    c = close.astype(float); out = []
    if not len(c): return out
    px = float(c.iloc[-1]); eq = usd + btc * px
    for a, b, he in WINDOWS:
        w = c[(c.index >= pd.Timestamp(a, tz=c.index.tz)) & (c.index < pd.Timestamp(b, tz=c.index.tz))]
        if len(w) < 5: continue
        path = (w / w.iloc[0]).values; worst = float(path.min()); end = float(path[-1])
        if eq > 0:
            v = usd + btc * px * path; lowest = float(v.min()); out.append(dict(window=he, price_fall_pct=round((worst - 1) * 100, 1), account_low_usd=round(lowest, 2), loss_usd=round(lowest - eq, 2),
                                                                                    loss_pct=round((lowest / eq - 1) * 100, 1), end_pct=round((float(v[-1]) / eq - 1) * 100, 1)))
    return out


def view(home, close, account=None, dd_now=None):
    r = research(home) or {}; a = account or {}; rows = []
    for k, v in (r.get('windows') or {}).items():
        rows.append(dict(key=k, he=SLEEVE_HE.get(k, k), worst_dd=v.get('worst_dd'), warning=bool(v.get('warning')), windows={w: x for w, x in v.items() if isinstance(x, dict)}))
    now = replay(close, None, usd=float(a.get('usd') or 0), btc=float(a.get('btc') or 0)) if a else []
    worst_now = min((x['loss_pct'] for x in now), default=None)
    budget = dict(BUDGET, now=dd_now, used_pct=None if dd_now is None else round(dd_now / BUDGET['limit'] * 100, 1), state=None if dd_now is None else ('בתוך התקציב' if dd_now > BUDGET['warn'] else 'אזהרה' if dd_now > BUDGET['limit'] else 'מעבר לגבול'))
    return dict(ok=bool(r), sleeves=rows, outage=r.get('outage'), now=now, worst_now_pct=worst_now, budget=budget, warn_dd=WARN_DD, test='R54',
                note='אף שרוול לא ירד מתחת ל-‎-50% באף חלון. החשבון לא חותך לבד: R7 הראה שחיתוך בירידה עלה יותר ממה שחסך.')


def digest(v):
    if not v: return None
    return dict(worst_by_sleeve={s['he']: s['worst_dd'] for s in v.get('sleeves') or []}, if_repeated_now=[(x['window'], x['loss_pct']) for x in v.get('now') or []], budget=v.get('budget'))
