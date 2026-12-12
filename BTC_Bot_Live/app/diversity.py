"""9.9.18: how many DIFFERENT things the bot really runs, and what each one adds that V7 does not already have.

The orders page showed six "engines" entering and leaving at the same minute. Counting them as six opinions is counting one opinion six
times. This module measures it, from the values the accounts already write (hourly returns):
  copies      accounts whose returns move together (correlation 0.95 and more) are one group; the group counts once;
  n_eff       the effective number of independent accounts: (sum of the correlation matrix's eigenvalues)^2 / sum of their squares.
              Ten accounts that move as one give about 1; ten unrelated ones give 10;
  adds        for each account, its return with V7's part taken out (a regression on V7): beta (how much of it IS V7), what is left
              per day (alpha), the t of that, and the share of its movement V7 explains. An account with beta near 1 and nothing left
              is V7 under another name; one with a positive alpha adds something, one with low correlation diversifies even at zero alpha;
  verdict     copy of V7 / follows V7 with a difference / different.
It decides nothing. The loop page and the learning page read it, so a row that is a copy is shown as one."""
import numpy as np, pandas as pd

COPY = .95; MIN_N = 60


def analyze(values, bench='v7', labels=None):
    """values: DataFrame of account values over time (hourly), one column an account. Returns dict(rows, groups, n, n_eff)."""
    labels = labels or {}; V = values.dropna(how='all'); R = V.pct_change().replace([np.inf, -np.inf], np.nan)
    cols = [c for c in R.columns if R[c].notna().sum() >= MIN_N]
    if bench not in cols or len(cols) < 2: return dict(ok=False, why='אין עדיין מספיק שעות משותפות למדידה', n=len(cols))
    R = R[cols]; C = R.corr(min_periods=MIN_N); flat = [c for c in cols if not (R[c].abs().sum() > 0)]; live = [c for c in cols if c not in flat]
    groups = []; seen = set()
    for a in live:
        if a in seen: continue
        g = [a] + [b for b in live if b != a and b not in seen and C.loc[a, b] == C.loc[a, b] and C.loc[a, b] >= COPY]; seen.update(g); groups.append(g)
    n_eff = None
    if len(live) >= 2:
        Cm = C.loc[live, live].fillna(0.).to_numpy(copy=True); np.fill_diagonal(Cm, 1.); ev = np.clip(np.linalg.eigvalsh(Cm), 0, None); n_eff = round(float(ev.sum() ** 2 / (ev ** 2).sum()), 2) if (ev ** 2).sum() > 0 else None
    rows = []; b = R[bench]
    for c in cols:
        r = dict(key=c, label=labels.get(c, c), n=int(R[c].notna().sum()), group=next((i + 1 for i, g in enumerate(groups) if c in g), None), copies=[labels.get(x, x) for g in groups if c in g for x in g if x != c])
        if c in flat: r.update(verdict='לא סוחר', why='לא זז בתקופה: אין לו פוזיציה'); rows.append(r); continue
        j = pd.concat([R[c], b], axis=1, keys=['y', 'x']).dropna()
        if c == bench or len(j) < MIN_N: r.update(verdict='המדד' if c == bench else 'מעט מדי נתונים'); rows.append(r); continue
        x = j['x'].values; y = j['y'].values; vx = x.var()
        beta = float(np.cov(y, x)[0, 1] / vx) if vx > 0 else 0.; res = y - beta * x; alpha = float(res.mean()); se = float(res.std(ddof=2) / np.sqrt(len(res))) if len(res) > 2 else 0.
        corr = float(np.corrcoef(y, x)[0, 1]) if vx > 0 and y.var() > 0 else 0.
        r.update(corr=round(corr, 3), beta=round(beta, 2), r2_pct=round(corr * corr * 100, 1), alpha_day_bp=round(alpha * 24 * 1e4, 2), alpha_t=round(alpha / se, 2) if se > 0 else None)
        if corr >= COPY and abs(beta - 1) < .1: r.update(verdict='העתק של V7', why=f'זז כמו V7 ב-{corr * 100:.0f}% מהתנועה: לא נספר כדעה נפרדת')
        elif corr >= .6: r.update(verdict='הולך עם V7, עם הבדל', why=f'V7 מסביר {corr * corr * 100:.0f}% מהתנועה שלו')
        else: r.update(verdict='שונה באמת', why=f'V7 מסביר רק {corr * corr * 100:.0f}% מהתנועה שלו')
        rows.append(r)
    order = {'שונה באמת': 0, 'הולך עם V7, עם הבדל': 1, 'המדד': 2, 'העתק של V7': 3, 'לא סוחר': 4, 'מעט מדי נתונים': 5}
    rows.sort(key=lambda r: (order.get(r.get('verdict'), 9), -(r.get('alpha_t') or -9)))
    return dict(ok=True, rows=rows, n=len(cols), n_trading=len(live), n_groups=len(groups), n_eff=n_eff, copies_of_bench=[r['label'] for r in rows if r.get('verdict') == 'העתק של V7'],
                different=[r['label'] for r in rows if r.get('verdict') == 'שונה באמת'], hours=int(len(R)),
                text=f"{len(live)} חשבונות סוחרים, {len(groups)} קבוצות שונות, ומספר אפקטיבי של {n_eff} חשבונות עצמאיים" if n_eff else None)
