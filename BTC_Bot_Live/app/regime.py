#!/usr/bin/env python3
"""9.9.22: is the market behaving like the market the methods were learned on? Once a day, four measures of the last 30 days are
placed against their own history of the two years before (median and spread, so one wild month does not move the scale):
volatility, how much an hour follows the hour before it, how straight the month's path was, and how much the coins move together.
Two measures far out (beyond 2.5) = an unusual state. It warns and is written down; it changes no position and no money."""
import json, math, os, time
import numpy as np, pandas as pd

HE = dict(vol='תנודתיות', auto='המשכיות משעה לשעה', straight='יושר המסלול (מגמה מול רעש)', together='המטבעות זזים יחד')
Z_OUT = 2.5; WIN = 30; BACK = 730


def measures(c, panel=None):
    """daily table of the four measures; each row uses hours up to the end of that day only"""
    c = c.dropna(); r = np.log(c).diff(); n = 24 * WIN
    vol = r.rolling(n).std() * math.sqrt(24 * 365); auto = r.rolling(n).corr(r.shift(1)); straight = (np.log(c) - np.log(c.shift(n))).abs() / r.abs().rolling(n).sum()
    M = pd.DataFrame(dict(vol=vol, auto=auto, straight=straight))
    if panel is not None and panel.shape[1] >= 3:
        R = np.log(panel).diff(); m = R.mean(axis=1); k = R.notna().sum(axis=1)
        vm = m.rolling(n).var(); vi = R.var(axis=1) * 0 + R.rolling(n).var().mean(axis=1)      # average correlation from the variance of the mean: var(mean) = v/k + (1-1/k) * rho * v
        rho = ((vm / vi) - 1 / k) / (1 - 1 / k); M['together'] = rho.reindex(M.index)
    return M.resample('1D').last().dropna(how='all')


def now(c, panel=None):
    D = measures(c, panel)
    if len(D) < 200: return dict(ok=False, why='אין מספיק היסטוריה')
    out = []; far = 0
    for k in D.columns:
        s = D[k].dropna()
        if len(s) < 200: continue
        x = float(s.iloc[-1]); h = s.iloc[-BACK - WIN:-WIN]; med = float(h.median()); mad = float((h - med).abs().median()) * 1.4826 or 1e-9; z = (x - med) / mad
        out.append(dict(measure=k, he=HE[k], now=round(x, 4), usual=round(med, 4), z=round(z, 2), far=bool(abs(z) > Z_OUT))); far += int(abs(z) > Z_OUT)
    return dict(ok=True, day=str(D.index[-1].date()), measures=out, far=far, unusual=bool(far >= 2),
                text='מצב חריג: השוק מתנהג אחרת ממה שהשיטות נלמדו עליו' if far >= 2 else 'מדד אחד חריג' if far == 1 else 'השוק מתנהג בטווח הרגיל של השנתיים האחרונות')


class Regime:
    def __init__(self, home, clock=time.time):
        self.p = f'{home}/state/regime.jsonl'; os.makedirs(os.path.dirname(self.p), exist_ok=True); self.clock = clock; self.last = None

    def step(self, c, panel=None):
        o = now(c, panel); self.last = o
        if o.get('ok'):
            day = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); rows = self.read()
            if not rows or rows[-1].get('logged') != day:
                with open(self.p, 'a', encoding='utf-8') as f: f.write(json.dumps(dict(logged=day, day=o['day'], far=o['far'], unusual=o['unusual'], z={m['measure']: m['z'] for m in o['measures']}), ensure_ascii=False) + '\n')
        return o

    def read(self):
        try: return [json.loads(l) for l in open(self.p, encoding='utf-8') if l.strip()]
        except Exception: return []

    def view(self):
        rows = self.read(); return dict(self.last or dict(ok=False, why='עדיין לא רץ'), logged_days=len(rows), unusual_days=sum(1 for r in rows if r.get('unusual')), history=rows[-14:])
