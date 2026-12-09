#!/usr/bin/env python3
"""9.9.20: several tracks of trading at once, on several coins, on paper only. No keys, no orders.

Tracks (each is a small family of variants written here in advance; nothing is added after seeing results):
  trend  a trend rule on every coin, long or short, sized by the coin's own volatility        decided once a day
  rank   long the strong coins and short the weak ones, the same amount on both sides          decided once a week
  carry  the coin bought and its perpetual contract sold: collects the funding, no direction   decided once a day
  fast   breakouts on hourly candles, long or short                                             decided every hour
  alloc  splits the money between the four by their own risk and their own record               decided once a day
Costs: a fee and slippage on every change of position, and the funding paid or received on every contract position.
Judge: the variant of each track is chosen on the FIT period only; the last HOLD days are never seen by the choice. The t a track
needs in HOLD rises with the number of variants tried (sqrt(2 ln N) + 0.5), the same rule as the arena.
Every position is decided from prices that were already closed (tests check that changing later prices changes nothing earlier)."""
import json, math, os, time
import numpy as np, pandas as pd

P0 = dict(fee_perp=.0005, slip=.0002, fee_spot=.001, hold_days=180, paper_usd=10000., min_order_usd=10., vol_target=.20, min_days=400, min_coins=3, delay=0)
VARIANTS = dict(
    trend=[dict(id='t_20_60_120_ls', looks=(20, 60, 120), short=True), dict(id='t_10_30_60_ls', looks=(10, 30, 60), short=True), dict(id='t_50_100_200_ls', looks=(50, 100, 200), short=True),
           dict(id='t_20_60_120_l', looks=(20, 60, 120), short=False), dict(id='t_10_30_60_l', looks=(10, 30, 60), short=False), dict(id='t_50_100_200_l', looks=(50, 100, 200), short=False)],
    rank=[dict(id='r_30', look=30), dict(id='r_14', look=14), dict(id='r_60', look=60)],
    carry=[dict(id='c_10_3', enter=.10, exit=.03), dict(id='c_15_5', enter=.15, exit=.05), dict(id='c_5_0', enter=.05, exit=0.)],
    fast=[dict(id='f_48_24', n=48, m=24), dict(id='f_24_12', n=24, m=12), dict(id='f_96_48', n=96, m=48)])
LABEL = dict(trend='מגמה', rank='דירוג', carry='מימון', fast='מהיר', alloc='המקצה', alloc_risk='המקצה עם בקרת סיכון של כל התיק', hold_btc='החזקת ביטקוין', hold_eq='החזקה שווה בכל המטבעות')
PACE = dict(trend='פעם ביום', rank='פעם בשבוע', carry='פעם ביום', fast='כל שעה', alloc='פעם ביום', alloc_risk='פעם ביום')
N_TRIED = sum(len(v) for v in VARIANTS.values())
N_JUDGED = N_TRIED + 1                                       # 9.9.22: the allocator with the risk overlay is one more try
RISK = dict(vol_target=.15, brake_dd=.10, release_dd=.05, brake_scale=.5, peak_days=90)


def t_required(n): return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)


def _to_hours(Wd, idx):
    """a table decided at the close of each day -> held during the hours of the next day"""
    W = Wd.shift(1); W.index = pd.to_datetime(W.index)
    return W.reindex(idx.normalize()).set_axis(idx).fillna(0.)


def _pnl(W, R, F, cost, perp=True):
    W = W.fillna(0.); turn = (W - W.shift(1).fillna(0.)).abs().sum(axis=1); p = (W * R).sum(axis=1) - cost * turn
    if perp: p = p - (W * F).sum(axis=1)                    # a long contract pays the funding when it is positive, a short one receives it
    return p


def w_trend(D, v, P):
    r = D.pct_change(fill_method=None); vol = r.rolling(30, min_periods=20).std() * math.sqrt(365)
    s = sum(np.sign(D / D.shift(k) - 1) for k in v['looks']) / len(v['looks'])
    if not v['short']: s = s.clip(lower=0)
    n = D.notna().sum(axis=1).clip(lower=1)
    return (s * (P['vol_target'] / vol).clip(upper=1.)).div(n, axis=0).mul(np.minimum(n, 5), axis=0).clip(-.5, .5).fillna(0.)      # with many coins the gross position is at most about five full slots


def w_rank(D, v, P):
    sc = D.shift(1) / D.shift(1 + v['look']) - 1; n = sc.notna().sum(axis=1); rk = sc.rank(axis=1, pct=True)
    k = (n // 3).clip(lower=1); W = pd.DataFrame(0., index=D.index, columns=D.columns)
    top = sc.rank(axis=1, ascending=False) <= np.asarray(k)[:, None]; bot = sc.rank(axis=1, ascending=True) <= np.asarray(k)[:, None]
    W[top] = 1.; W[bot] = -1.; W = W.div(2 * k, axis=0); W[(n < 6).values] = 0.
    day = np.asarray((pd.to_datetime(D.index) - pd.Timestamp('1970-01-01')).days)
    W[(day % 7 != 0)] = np.nan                                 # decided once a week, held in between
    return W.ffill().fillna(0.)


def w_carry(Fd, D, v, P):
    ann = Fd.rolling(7, min_periods=5).mean() * 365; n = max(1, D.shape[1]); slot = .9 / n; A = ann.values; ok = D.notna().values
    W = np.zeros(A.shape)
    for j in range(A.shape[1]):
        on = False
        for i in range(A.shape[0]):
            a = A[i, j]
            if not ok[i, j] or not np.isfinite(a): on = False
            elif not on and a > v['enter']: on = True
            elif on and a < v['exit']: on = False
            W[i, j] = slot if on else 0.
    return pd.DataFrame(W, index=D.index, columns=D.columns)


def w_fast(C, v, P):
    hi = C.shift(1).rolling(v['n']).max(); lo = C.shift(1).rolling(v['n']).min(); ma = C.rolling(v['m']).mean()
    L = pd.DataFrame(np.where(C > hi, 1., np.where(C < ma, 0., np.nan)), index=C.index, columns=C.columns).ffill()
    S = pd.DataFrame(np.where(C < lo, -1., np.where(C > ma, 0., np.nan)), index=C.index, columns=C.columns).ffill()
    n = C.notna().sum(axis=1).clip(lower=1)
    return (L.fillna(0.) + S.fillna(0.)).where(C.notna(), 0.).div(n, axis=0).shift(1).fillna(0.)      # decided on a closed candle, held from the next one


def stats(d):
    d = d.dropna()
    if not len(d): return dict(n=0, ret=0., sharpe=0., t=0., dd=0.)
    eq = (1 + d).cumprod(); sd = float(d.std()) if len(d) > 1 else 0.; ok = len(d) >= 5 and sd > 1e-9; cl = lambda x: round(float(min(99., max(-99., x))), 2)
    return dict(n=int(len(d)), ret=round(float(eq.iloc[-1] - 1) * 100, 2), sharpe=cl(d.mean() / sd * math.sqrt(365)) if ok else 0., t=cl(d.mean() / sd * math.sqrt(len(d))) if ok else 0.,
                dd=round(float((eq / eq.cummax() - 1).min()) * 100, 2))


def run(C, F, P=None):
    """every variant of every track over the whole history. Returns the daily returns, the hourly returns and the positions held now."""
    P = dict(P0, **(P or {})); C = C.dropna(how='all'); F = F.reindex(C.index).fillna(0.).reindex(columns=C.columns).fillna(0.)
    R = C.pct_change(fill_method=None).fillna(0.); D = C.resample('1D').last(); Fd = F.resample('1D').sum(); cp = P['fee_perp'] + P['slip']; cc = P['fee_perp'] + P['fee_spot'] + 2 * P['slip']
    H = {}; NOW = {}; dl = int(P.get('delay') or 0); _late = lambda W: W.shift(dl).fillna(0.) if dl else W      # the stress test of the time machine: every decision late
    for v in VARIANTS['trend']: W = _late(_to_hours(w_trend(D, v, P), C.index)); H[v['id']] = _pnl(W, R, F, cp); NOW[v['id']] = W.iloc[-1]
    for v in VARIANTS['rank']: W = _late(_to_hours(w_rank(D, v, P), C.index)); H[v['id']] = _pnl(W, R, F, cp); NOW[v['id']] = W.iloc[-1]
    for v in VARIANTS['carry']:
        W = _late(_to_hours(w_carry(Fd, D, v, P), C.index)); turn = (W - W.shift(1).fillna(0.)).abs().sum(axis=1); H[v['id']] = (W * F).sum(axis=1) - cc * turn; NOW[v['id']] = W.iloc[-1]
    for v in VARIANTS['fast']: W = _late(w_fast(C, v, P)); H[v['id']] = _pnl(W, R, F, cp); NOW[v['id']] = W.iloc[-1]
    H = pd.DataFrame(H); Dly = (1 + H).resample('1D').prod() - 1
    b = C['BTCUSDT'] if 'BTCUSDT' in C else C.iloc[:, 0]
    bench = pd.DataFrame({'hold_btc': b.resample('1D').last().pct_change(fill_method=None), 'hold_eq': D.pct_change(fill_method=None).mean(axis=1)}).fillna(0.)
    return dict(hourly=H, daily=Dly, now=NOW, bench=bench, P=P)


def choose(Dly, P):
    """for every track, the variant with the best FIT record. The HOLD days are not read here."""
    fit = Dly.iloc[:-P['hold_days']]; ch = {}
    for tr, vs in VARIANTS.items():
        sh = {v['id']: stats(fit[v['id']])['sharpe'] for v in vs}; ch[tr] = max(sh, key=lambda k: sh[k])
    return ch


def allocate(T):
    """T: daily returns of the chosen variant of each track. Weights for a day come from the days before it only."""
    vol = T.rolling(60, min_periods=30).std().shift(1); gate = (T.rolling(180, min_periods=60).mean().shift(1) > 0).astype(float) * .75 + .25
    w = (gate / vol.clip(lower=1e-4)).where(vol.notna()); eq = w.isna().all(axis=1); w = w.fillna(0.)      # a track without a record yet gets nothing while others have one
    w = w.div(w.sum(axis=1).replace(0, np.nan), axis=0)
    for _ in range(2):                                         # no track gets more than half (a quiet track would otherwise take everything); the others share the rest
        m = w > .5; rest = w.where(~m, 0.); left = 1 - .5 * m.sum(axis=1); rs = rest.sum(axis=1)
        w = rest.mul(left / rs.replace(0, np.nan), axis=0).fillna(0.).where(~m, .5)
    w[eq] = 1. / T.shape[1]
    return w, (w * T).sum(axis=1)


def risk_overlay(a, R=None):
    """9.9.22: one risk rule for the whole portfolio, on top of the allocator. The size of a day comes from the days before it:
    smaller when the portfolio's own 30-day volatility is above the target, and halved after a 10% fall from its 90-day peak until
    the fall is back under 5%. Returns (scale, returns)."""
    R = dict(RISK, **(R or {})); a = a.fillna(0.); vol = a.rolling(30, min_periods=15).std().shift(1) * math.sqrt(365)
    base = (R['vol_target'] / vol.replace(0, np.nan)).clip(upper=1.).fillna(1.).values; x = a.values; sc = np.ones(len(x)); eq = np.ones(len(x) + 1); braked = False
    for i in range(len(x)):
        lo = max(0, i + 1 - R['peak_days']); dd = eq[i] / eq[lo:i + 1].max() - 1
        if not braked and dd <= -R['brake_dd']: braked = True
        elif braked and dd >= -R['release_dd']: braked = False
        sc[i] = base[i] * (R['brake_scale'] if braked else 1.); eq[i + 1] = eq[i] * (1 + sc[i] * x[i])
    s = pd.Series(sc, index=a.index); return s, s * a


def judge(Dly, bench, P):
    ch = choose(Dly, P); h = P['hold_days']; bar = t_required(N_JUDGED); rows = []
    T = pd.DataFrame({tr: Dly[ch[tr]] for tr in VARIANTS}); w, a = allocate(T); T['alloc'] = a; rs, T['alloc_risk'] = risk_overlay(a)
    for tr in list(VARIANTS) + ['alloc', 'alloc_risk']:
        f = stats(T[tr].iloc[:-h]); o = stats(T[tr].iloc[-h:])
        rows.append(dict(track=tr, label=LABEL[tr], pace=PACE[tr], variant=ch.get(tr, '-'), fit=f, hold=o, t_required=bar, passed=bool(o['t'] >= bar and f['sharpe'] > 0),
                         clean_hold=tr != 'alloc' or True))
    for bk in ('hold_btc', 'hold_eq'): rows.append(dict(track=bk, label=LABEL[bk], pace='-', variant='-', fit=stats(bench[bk].iloc[:-h]), hold=stats(bench[bk].iloc[-h:]), t_required=None, passed=None))
    return dict(rows=rows, chosen=ch, weights={k: round(float(x), 3) for k, x in w.iloc[-1].items()}, T=T, t_required=bar, tried=N_JUDGED, risk_scale=round(float(rs.iloc[-1]), 3))


class Multi:
    def __init__(self, home, log=None, clock=None):
        self.p = f'{home}/state/multi.json'; os.makedirs(os.path.dirname(self.p), exist_ok=True); self.log = log or (lambda *a: None); self.clock = clock or time.time; self.out = None; self.targets = {}; self.prices = {}
        try: self.st = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('live', {}); self.st.setdefault('last_t', None); self.st.setdefault('since', None)

    def save(self):
        json.dump(self.st, open(self.p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(self.p + '.tmp', self.p)

    def step(self, C, F, P=None, progress=None):
        P = dict(P0, **(P or {})); C = C.dropna(how='all')
        if C.shape[1] < P['min_coins'] or len(C) < 24 * P['min_days']:
            self.out = dict(ready=False, why=f'ההיסטוריה עדיין יורדת: {C.shape[1]} מטבעות, {len(C) // 24} ימים (צריך לפחות {P["min_coins"]} מטבעות ו-{P["min_days"]} ימים)', progress=progress); return self.out
        C = C.iloc[:-1] if len(C) and (self.clock() - C.index[-1].timestamp()) < 3600 else C      # the running candle is not closed
        r = run(C, F, P); J = judge(r['daily'], r['bench'], P); ch = J['chosen']; H = r['hourly']
        # the live record: appended forward only, hour by hour, with the variant that was chosen at that hour
        last = pd.Timestamp(self.st['last_t']) if self.st['last_t'] else None
        if last is None: self.st['since'] = str(C.index[-1]); self.st['chosen_at_start'] = ch
        else:
            new = H.index[H.index > last]; w = J['weights']
            for t in new:
                day = f'{t:%Y-%m-%d}'; a = 0.
                for tr in VARIANTS:
                    x = float(H.at[t, ch[tr]]); L = self.st['live'].setdefault(tr, {}); L[day] = (1 + L.get(day, 0.)) * (1 + x) - 1; a += w.get(tr, 0.) * x
                L = self.st['live'].setdefault('alloc', {}); L[day] = (1 + L.get(day, 0.)) * (1 + a) - 1
                L = self.st['live'].setdefault('alloc_risk', {}); L[day] = (1 + L.get(day, 0.)) * (1 + J['risk_scale'] * a) - 1
                bt = float(C['BTCUSDT'].pct_change(fill_method=None).get(t, 0.) or 0.) if 'BTCUSDT' in C else 0.
                L = self.st['live'].setdefault('hold_btc', {}); L[day] = (1 + L.get(day, 0.)) * (1 + (bt if np.isfinite(bt) else 0.)) - 1
        self.st['last_t'] = str(C.index[-1])
        self.st.setdefault('live_var', {})[f'{C.index[-1]:%Y-%m-%d}'] = ch      # 9.9.21: which variant the live record followed on each day, for the parity check of the time machine
        usd = P['paper_usd']; live = {}
        for tr, L in self.st['live'].items():
            s = pd.Series(L, dtype=float); live[tr] = dict(stats(s), value=round(usd * float((1 + s).prod()), 2), days=int(len(s)))
        pos = {}
        for tr in VARIANTS:
            w = r['now'][ch[tr]]; w = w[w.abs() > 1e-9].sort_values(key=abs, ascending=False)
            pos[tr] = dict(gross=round(float(w.abs().sum()), 3), net=round(float(w.sum()), 3), small=int(((w.abs() * usd * J['weights'].get(tr, 0.)) < P['min_order_usd']).sum()),
                           coins=[dict(sym=k.replace('USDT', ''), w=round(float(x) * 100, 1), side=('קנוי' if x > 0 else 'שורט') if tr != 'carry' else 'ספוט מול חוזה') for k, x in w.head(8).items()])
        rows = [{k: v for k, v in x.items()} for x in J['rows']]
        for x in rows: x['live'] = live.get(x['track']); x['weight'] = J['weights'].get(x['track']); x['now'] = pos.get(x['track'])
        tw = {}                                                 # 9.9.22: the whole portfolio's target per coin (allocator weights x each track's positions x the risk scale), for the test network
        for tr in ('trend', 'rank', 'fast'):
            for k, v in r['now'][ch[tr]].items(): tw[k] = tw.get(k, 0.) + J['weights'].get(tr, 0.) * float(v) * J['risk_scale']
        self.targets = {k: round(v, 5) for k, v in tw.items() if abs(v) > 1e-6}; self.prices = {k: float(v) for k, v in C.iloc[-1].items() if np.isfinite(v)}
        self.out = dict(ready=True, at=str(C.index[-1]), since=self.st['since'], coins=[c.replace('USDT', '') for c in C.columns], days=int(len(C) // 24), from_=str(C.index[0])[:10],
                        rows=rows, t_required=J['t_required'], tried=J['tried'], risk_scale=J['risk_scale'], risk=RISK, paper_usd=usd, hold_days=P['hold_days'],
                        costs=dict(perp_pct=round((P['fee_perp'] + P['slip']) * 100, 3), carry_pct=round((P['fee_perp'] + P['fee_spot'] + 2 * P['slip']) * 100, 3)),
                        passed=[x['label'] for x in rows if x['passed']], progress=progress,
                        notes=['כל המסלולים על נייר בלבד; אין בבוט חיבור לבורסת חוזים.', 'מחירי הייחוס: החוזים הרציפים של Binance. מחיר הספוט במסלול המימון מוערך כמחיר החוזה (בלי סיכון הפער ביניהם).',
                               'ההיסטוריה של המקצה לפני תקופת השיפוט משתמשת בבחירה שנעשתה על כל תקופת ההתאמה, ולכן רק תקופת השיפוט והרשומה החיה שלו נקיות.'])
        self.save(); return self.out

    def view(self): return self.out or dict(ready=False, why='עדיין לא רץ')
