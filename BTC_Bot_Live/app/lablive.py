#!/usr/bin/env python3
"""7.7: the live lab. About 390 trading rules run side by side on paper, on the same Bitstamp minutes the bot sees, with the costs of
the real account. Each rule is written down (a frozen specification with a fingerprint) before it runs; from that moment its results
are out of sample. Nothing here sends an order: a rule reaches money only after it passes the promotion test below, the user approves
it on the lab page, and (7.8) the router gives it a small trial size.

Two records per rule:
  history  the rule over all minutes since 2016, recomputed once a day (context: what it would have done; chosen on 2016-21, judged on 2022+)
  live     the rule from its birth onward, a few minutes at a time, append-only (the evidence for promotion)
Baseline: the V7 real-money configuration (the twin), daily values from the frozen V7 code (rt_history in the engine).

Promotion (all of them, on the live record, against the twin over the same days; set before the lab started):
  at least 90 days, and at least 30 trades (or 365 days for rules that trade less), t of the daily excess return >= 2.4,
  bootstrap chance of ending above the twin >= 0.9 (blocks of 20 days, 2,000 draws), drawdown not worse by more than 2 points,
  deflated Sharpe of the excess >= 0.95 (counting every rule ever registered), then the user's approval.
Demotion after approval: the last 90 days' t below 0, or drawdown worse than the twin's by more than 5 points.
Generator: once a week, at most 20 new neighbours (parameters x0.8 and x1.25) of the best live rules; each is a new trial.

9.9.3 (audit v3 K5, G2 F1-F3; switches in research_safety.lab, all on by default; off = the 9.9.2 gate):
  dsr_normal       the deflated Sharpe uses the normal denominator. The skew/kurtosis term of the PSR, estimated from 90-400 sparse,
                   positively skewed daily excess values, fell to about 0.25 (denominator 0.5) and doubled the z-score: all 95 real
                   promotions depended on it, and zero-edge rules shaped like the real ones were promoted about 20x more often than
                   twin-shaped nulls;
  sr_var_trials    the variance of the Sharpe ratio across trials is measured (the live daily SR of every dollar rule with at least 30
                   days) and used when it is larger than 1/T (it grows from about 0.7/T at 90 days to 1.4/T at 730);
  no_exec_promote  the 'exec' family (limit-order offsets and waits) is an execution setting, not an edge: never 'eligible'
                   (66% of its eligible events were below the reference over the next year);
  n_eff            the effective number of independent trials (participation ratio of the live excess correlation) is shown
                   beside n_trials: only about 3 of the ~390 rules are independent, so n_trials is a conservative count."""
import hashlib, json, math, os, pickle, threading, time, traceback
import numpy as np, pandas as pd
import labk as K

VERSION = 'lab-1'
SAFE = dict(dsr_normal=True, sr_var_trials=True, no_exec_promote=True, n_eff=True)
COST = dict(taker=.003, maker=.0015)                       # per side; replaced by the account's fees when known
T0 = '2016-01-01'
FAM_HE = {'follow': 'עוקב (מסנן אחוזים)', 'follow_mk': 'עוקב, ביצוע בפקודה מוגבלת', 'follow_vol': 'עוקב לפי תנודתיות', 'follow_gate': 'עוקב עם מסנן מצב',
          'follow_ml': 'עוקב עם מסנן לומד', 'short': 'עוקב שורט (נייר)', 'grid': 'רשת', 'candle': 'בתוך הנר', 'panic': 'ריבאונד אחרי בהלה', 'macro': 'מאקרו',
          'onchain': 'שרשרת', 'rl': 'למידת חיזוק', 'v7': 'וריאציות של V7', 'btc': 'צבירת ביטקוין', 'exec': 'ביצוע', 'fng': 'פחד ותאוות בצע', 'ext': 'חשבונות הנייר'}
RULES = dict(min_days=90, min_trades=30, slow_days=365, t=2.4, boot=.9, dd_pts=2., dsr=.95, demote_t=0., demote_dd=5., gen_per_week=20)


# ------------------------------------------------------------------ the rule set
def default_rules():
    R = []
    def add(fam, name, p, ex=None, measure='usd'):
        R.append(dict(fam=fam, name=name, p=p, ex=ex or dict(mode='taker'), measure=measure))
    G = [.005, .01, .015, .02, .03, .05, .08, .12, .20]
    for X in G:
        for Y in G: add('follow', f'עוקב {X*100:g}%/{Y*100:g}%', dict(X=X, Y=Y))
    for X in G:
        for Y in G: add('follow_mk', f'עוקב {X*100:g}%/{Y*100:g}% במוגבלת', dict(X=X, Y=Y), dict(mode='maker', off=.001, T=30))
    for kx in (.5, 1., 1.5, 2., 3.):
        for ry in (.5, 1., 2.): add('follow_vol', f'עוקב {kx:g}σ/{kx*ry:g}σ', dict(kx=kx, ky=kx * ry))
    G3 = [.02, .05, .12]
    for gate, gm, gh in (('ma200', 0, 'רק מעל ממוצע 200'), ('v7core', 0, 'רק כשליבת V7 50%+'), ('state34', 0, 'רק במצבי עלייה'), ('not0', 0, 'לא בירידה חדה'),
                         ('macro_out', 0, 'מחוץ ל-±24ש\' מאירוע מאקרו'), ('macro_after', 1, 'כניסה רק 12ש\' אחרי אירוע')):
        for X in G3:
            for Y in G3: add('follow_gate', f'עוקב {X*100:g}%/{Y*100:g}% {gh}', dict(X=X, Y=Y, gate=gate, gmode=gm))
    for X in (.02, .05, .12):
        for ry in (.5, 1.): add('follow_ml', f'עוקב {X*100:g}%/{X*ry*100:g}% עם מסנן לומד', dict(X=X, Y=X * ry, gate='ml', gmode=1))
    for X in G3:
        for Y in G3: add('short', f'שורט {X*100:g}%/{Y*100:g}%', dict(X=X, Y=Y, side=-1))
    for s in (.005, .01, .02, .03, .05):
        for L in (4, 8):
            for an in ('dayopen', 'mean7'): add('grid', f'רשת {s*100:g}% × {L} ({"פתיחת יום" if an == "dayopen" else "ממוצע 7 ימים"})', dict(step=s, L=L, anchor=an), dict(mode='own'))
    for tf, th in ((60, 'שעה'), (240, '4 שעות'), (1440, 'יום')):
        for k in (.25, .5, 1.): add('candle', f'קציר בנר של {th}, {k:g}×טווח', dict(tf=tf, k=k, mode=0), dict(mode='own'))
        for k in (.25, .5, 1.): add('candle', f'פריצה בנר של {th}, {k:g}×טווח', dict(tf=tf, k=k, mode=1), dict(mode='own'))
    for tf, th in ((240, '4 שעות'), (1440, 'יום')):
        for k in (0., .5): add('candle', f'רבע ראשון של נר {th}, סף {k:g}×טווח', dict(tf=tf, k=k, mode=2), dict(mode='own'))
    for d in (.02, .03, .05, .08, .12):
        for w in (1, 4, 24):
            for hold in (4, 24, 72): add('panic', f'ריבאונד: ירידה {d*100:g}% ב-{w}ש\', החזקה {hold}ש\'', dict(d=d, w=w, hold=hold * 60))
    for k in (.5, 1.):
        add('macro', f'אחרי אירוע: נפילה מעל {k:g}σ ב-30 דק\', החזקה 24ש\'', dict(kind='drift', k=k, dir=-1))
        add('macro', f'אחרי אירוע: עלייה מעל {k:g}σ ב-30 דק\', החזקה 24ש\'', dict(kind='drift', k=k, dir=1))
    add('macro', 'V7 יוצא שעה לפני עד שעתיים אחרי אירוע', dict(kind='v7out', before=60, after=120))
    add('macro', 'V7 יוצא 24ש\' לפני עד 6ש\' אחרי אירוע', dict(kind='v7out', before=1440, after=360))
    for X in (.01, .02, .03): add('macro', f'עוקב {X*100:g}% רק ב-24ש\' אחרי אירוע', dict(kind='follow_after', X=X, Y=X, after=1440))
    for b in (.8, 1., 1.2):
        for s in (2.4, 3., 3.5): add('onchain', f'MVRV: קונה מתחת {b:g}, מוכר מעל {s:g}', dict(kind='mvrv', lo=b, hi=s))
    add('onchain', 'V7 בחצי כשקצב האש בירידה (hash ribbons)', dict(kind='hash_v7'))
    add('onchain', 'ביטקוין חוץ מכניעת כורים', dict(kind='hash_long'))
    add('onchain', 'V7 בחצי כשמודל השרשרת שלילי (O1b)', dict(kind='o1b'))
    for v, nm in (('vol200', 'מצב+תנודתיות, 200 סבבים'), ('vol50', 'מצב+תנודתיות, 50 סבבים'), ('ma200', 'מצב+ממוצע 200'), ('g80', 'מצב+תנודתיות, היוון 0.8')):
        add('rl', f'Q-learning יומי: {nm}', dict(variant=v))
    add('v7', 'V7 כמו החשבון האמיתי (בביצוע של המעבדה)', dict(kind='twin'))
    for d in (.10, .15, .20, .25): add('v7', f'V7 עם הגנה: חצי חשיפה בירידה של {d*100:g}% מהשיא', dict(kind='protect', d=d))
    for k in (.25, .5, .75, 1.25, 1.5): add('v7', f'V7 בחשיפה ×{k:g}' + (' (מינוף, נייר)' if k > 1 else ''), dict(kind='dial', k=k))
    for X in (.02, .05, .12): add('v7', f'V7 + עוקב {X*100:g}% על המזומן הפנוי', dict(kind='overlay', X=X, Y=X))
    for f in (.25, .5): add('btc', f'V7 עם רצפה של {f*100:g}% בביטקוין', dict(kind='floor', f=f), measure='btc')
    for d in (.10, .20): add('btc', f'קנייה ברבעים בירידה של {d*100:g}% מהשיא של 30 יום, בלי מכירה', dict(kind='dip', d=d), measure='btc')
    add('btc', 'קנייה שבועית קבועה (1/52), בלי מכירה', dict(kind='dca'), measure='btc')
    add('btc', 'החזקת ביטקוין', dict(kind='hodl'), measure='btc')
    add('exec', 'V7 כמו המבצע היום: מוגבלת במחיר הנוכחי, עד 4 שעות', dict(kind='twin', base=True), dict(mode='maker', off=0., T=240))
    for off in (.0005, .002):
        for T in (60, 240): add('exec', f'V7 בפקודה מוגבלת {off*1e4:g} נק\' בסיס, עד {T} דק\'', dict(kind='twin'), dict(mode='maker', off=off, T=T))
    add('exec', 'V7 בפריסה על 4 שעות', dict(kind='twap', minutes=240, steps=16))
    add('fng', 'V7 ±25% בפחד (20-) ובתאוות בצע (80+)', dict(kind='overlay'))
    add('fng', 'קונה בפחד קיצוני (20-), מוכר ב-60+', dict(kind='contra'))
    add('fng', 'V7 עם רצפה 50% בפחד קיצוני', dict(kind='floor'))
    add('ext', 'V8 מועמד (חשבון נייר)', dict(kind='file', f='history_v7v.csv'))
    add('ext', 'V7 נייר (עם שורט וריבית)', dict(kind='file', f='history_v7.csv'))
    return R


def needs(r):
    """The daily input a rule cannot run without (None = prices only)."""
    f, p = r['fam'], r['p']; k = p.get('kind')
    if f == 'fng': return 'fng'
    if f == 'onchain': return {'mvrv': 'mvrv', 'hash_v7': 'capit', 'hash_long': 'capit', 'o1b': 'o1'}[k]
    if f == 'follow_gate' and p.get('gate') in ('state34', 'not0'): return 'state'
    if f == 'rl': return 'rl_' + p['variant']
    if v7_based(r) or (f == 'v7' and k == 'twin'): return 'tw_x'
    return None


def v7_based(r):
    """Rules that change V7's exposure: their effect is measured against the lab's own replay of V7 (same execution model).
    Execution rules are measured against the replay executed the way the real executor does now (limit at the price, up to 4 hours)."""
    f, k = r['fam'], r['p'].get('kind')
    if f == 'exec': return not r['p'].get('base')
    return (f == 'v7' and k != 'twin') or (f == 'btc' and k == 'floor') or (f == 'fng' and k in ('overlay', 'floor')) \
        or (f == 'macro' and k == 'v7out') or (f == 'onchain' and k in ('hash_v7', 'o1b'))


def base_key(r): return 'exec_base' if r['fam'] == 'exec' else 'lab_base'


def spec_hash(r):
    b = json.dumps(dict(v=VERSION, fam=r['fam'], p=r['p'], ex=r['ex'], measure=r['measure']), sort_keys=True).encode()
    return hashlib.sha256(b).hexdigest()[:16]


# ------------------------------------------------------------------ inputs
def mins(index):
    """Minutes since 1970 of a DatetimeIndex (any time unit)."""
    return (pd.DatetimeIndex(index).as_unit('s').asi8 // 60).astype(np.int64)


class Inputs:
    """Everything the rules read, built once a day. Daily columns are already moved to the day they can be used."""
    def __init__(self, m, rt_days=None, home=None, fng=None, cm=None, states=None, fees=None, log=None):
        log = log or (lambda *a: None); t0 = time.time()
        i0 = int(m.index.searchsorted(pd.Timestamp(T0, tz='UTC') - pd.Timedelta(days=1)))      # slices, not copies of the whole frame (memory)
        self.tm = mins(m.index[i0:])
        self.c = np.ascontiguousarray(m['close'].values[i0:], dtype=np.float64); self.h = np.ascontiguousarray(m['high'].values[i0:], dtype=np.float64); self.l = np.ascontiguousarray(m['low'].values[i0:], dtype=np.float64)
        dly = m.resample('1D').agg({'close': 'last', 'high': 'max', 'low': 'min'}).dropna(); cl = dly.close; lr = np.log(cl).diff()
        D = pd.DataFrame(index=dly.index)
        D['prev'] = cl.shift(1); D['sig30'] = lr.rolling(30).std().shift(1); D['ma200'] = (cl > cl.rolling(200).mean()).astype(float).shift(1)
        D['hi30'] = dly.high.rolling(30).max().shift(1); D['mean7'] = cl.rolling(7).mean().shift(1)
        D['tw_x'] = np.nan; D['tw_t'] = np.nan; D['tw_v'] = np.nan
        if rt_days is not None and len(rt_days):
            rd = rt_days.copy(); rd.index = pd.DatetimeIndex(rd.index); rd.index = rd.index.tz_localize('UTC') if rd.index.tz is None else rd.index.tz_convert('UTC'); rd.index = rd.index.normalize()
            rd = rd[~rd.index.duplicated(keep='last')]
            for a, b, sh in (('tw_x', 'exposure', 1), ('tw_t', 'target', 1), ('tw_v', 'value', 0)):     # end-of-day exposure of day D-1 is what is held on day D
                if b in rd: D[a] = rd[b].reindex(D.index).shift(sh)
        D['state'] = np.nan
        if states is not None and len(states): s_ = states.copy(); s_.index = pd.DatetimeIndex(s_.index).normalize(); D['state'] = s_[~s_.index.duplicated()].reindex(D.index).shift(1)
        D['fng'] = np.nan
        if fng is not None and len(fng): D['fng'] = fng.reindex(D.index).shift(1)
        for k in ('mvrv', 'capit', 'o1'): D[k] = np.nan
        if cm is not None and len(cm):
            cm = cm.reindex(D.index)
            if 'CapMVRVCur' in cm: D['mvrv'] = cm.CapMVRVCur.shift(2)
            if 'HashRate' in cm:
                hr = cm.HashRate; D['capit'] = (hr.rolling(30).mean() < hr.rolling(60).mean()).astype(float).where(hr.rolling(60).count() >= 55).shift(2)
            try: D['o1'] = o1_pred(cm, cl).reindex(D.index)
            except Exception as e: log('lab o1', type(e).__name__, e)
        try: D = rl_targets(D, cl)
        except Exception as e: log('lab rl', type(e).__name__, e)
        self.D = D; self.day0 = int(mins(D.index[:1])[0] // 1440)
        self.R = {}
        for tf in (60, 240, 1440):
            b = m.iloc[int(m.index.searchsorted(pd.Timestamp(T0, tz='UTC') - pd.Timedelta(days=60))):].resample(f'{tf}min').agg({'open': 'first', 'high': 'max', 'low': 'min'}).dropna()
            r = ((b.high - b.low) / b.open).rolling(30).mean().shift(1).dropna(); ids = mins(r.index) // tf
            self.R[tf] = (ids.astype(np.int64), r.values.astype(np.float64))
        try:
            import macro as MC
            ev = MC.events(home)
            em = lambda v: np.array(sorted(set(mins(pd.DatetimeIndex(v)).tolist())), np.int64)
            self.ev = {'all': em(ev['FOMC'] + ev['CPI']), 'FOMC': em(ev['FOMC']), 'CPI': em(ev['CPI'])}
        except Exception: self.ev = {'all': np.zeros(0, np.int64)}
        self.fees = fees or (COST['maker'], COST['taker']); self.made = time.time(); self.sec = round(time.time() - t0, 1)

    def view(self, tm):
        return View(self, tm)


class View:
    """Per-minute values for a run of minutes, computed when first asked and kept."""
    def __init__(self, inp, tm): self.i = inp; self.tm = tm; self.cache = {}

    def _dn(self):
        if 'dn' not in self.cache: self.cache['dn'] = np.clip(self.tm // 1440 - self.i.day0, 0, len(self.i.D) - 1).astype(np.int32)
        return self.cache['dn']

    def daily(self, col):
        k = 'd_' + col
        if k not in self.cache: self.cache[k] = np.ascontiguousarray(self.i.D[col].values.astype(np.float32)[self._dn()])     # float32: half the memory over 5.6M minutes
        return self.cache[k]

    def flag(self, col, test):
        k = f'f_{col}_{test}'
        if k not in self.cache:
            v = self.daily(col)
            self.cache[k] = {'pos': (v > 0), 'ge50': (v >= .5), 'in34': ((v == 3) | (v == 4)), 'not0': (v != 0) & (v == v)}[test].astype(np.uint8)
        return self.cache[k]

    def evmask(self, before, after, kind='all'):
        k = f'ev_{before}_{after}_{kind}'
        if k not in self.cache:
            ev = self.i.ev.get(kind, self.i.ev['all']); tm = self.tm
            if not len(ev): self.cache[k] = np.zeros(len(tm), np.uint8)
            else:
                j = np.searchsorted(ev, tm); nxt = ev[np.minimum(j, len(ev) - 1)]; prv = ev[np.maximum(j - 1, 0)]
                a = ((nxt >= tm) & (nxt - tm <= before)) | ((prv <= tm) & (tm - prv <= after))
                self.cache[k] = a.astype(np.uint8)
        return self.cache[k]

    def after(self, minutes, kind='all'):
        return self.evmask(0, minutes, kind)

    def R(self, tf):
        k = f'R{tf}'
        if k not in self.cache:
            ids, v = self.i.R[tf]; cid = self.tm // tf; j = np.searchsorted(ids, cid, side='right') - 1
            self.cache[k] = np.where(j >= 0, v[np.maximum(j, 0)], np.nan)
        return self.cache[k]


def fng_series(home):
    try:
        d = pd.read_csv(f'{home}/data/collect/fear_greed.csv'); s = pd.Series(d.value.values.astype(float), index=pd.DatetimeIndex(pd.to_datetime(d.t, unit='s', utc=True)).normalize())
        return s[~s.index.duplicated(keep='last')].sort_index()
    except Exception: return None


def cm_frame(home):
    """Frozen Coin Metrics file (to 2026-05-23) continued by the live community file (rows after the frozen file's last full day)."""
    def rd(f):
        try:
            d = pd.read_csv(f); d.index = pd.to_datetime(d.pop('time').astype(str).str[:10], utc=True); return d[~d.index.duplicated(keep='last')].sort_index()
        except Exception: return None
    a = rd(f'{home}/frozen/cm_btc.csv'); b = rd(f'{home}/data/collect/cm_live.csv')
    if a is None: return b
    if b is None or not len(b): return a
    last = a.dropna(subset=['CapMVRVCur']).index.max() if 'CapMVRVCur' in a else a.index.max()
    return pd.concat([a[a.index <= last], b[b.index > last]]).sort_index()


def o1_pred(cm, close):
    """O1 lite: walk-forward gradient boosting (refit each January on earlier years only) on the on-chain values the free data has,
    predicting the next 30-day log return. Values are used two days after their date."""
    from sklearn.ensemble import HistGradientBoostingRegressor as HGR
    F = pd.DataFrame(index=cm.index)
    if 'CapMVRVCur' in cm: F['mvrv'] = cm.CapMVRVCur
    for c_, a, b in (('AdrActCnt', 7, 90), ('HashRate', 30, 90), ('TxCnt', 7, 90)):
        if c_ in cm: F[c_] = np.log(cm[c_].rolling(a).mean() / cm[c_].rolling(b).mean())
    cl = close.copy(); cl.index = cl.index.normalize(); D = cl.reindex(F.index)
    F['p30'] = np.log(D / D.shift(30)); F = F.shift(2); y30 = np.log(D.shift(-30) / D)
    pred = pd.Series(np.nan, index=F.index)
    for Y in range(2016, pd.Timestamp.now().year + 1):
        a = pd.Timestamp(f'{Y}-01-01', tz='UTC'); b = pd.Timestamp(f'{Y + 1}-01-01', tz='UTC')
        tr = (F.index >= pd.Timestamp('2013-01-01', tz='UTC')) & (F.index < a - pd.Timedelta(days=31)) & y30.notna().values & F.notna().all(axis=1).values
        te = (F.index >= a) & (F.index < b) & F.notna().all(axis=1).values
        if tr.sum() < 500 or not te.any(): continue
        mdl = HGR(max_depth=3, learning_rate=.05, max_iter=300, min_samples_leaf=50, l2_regularization=1.).fit(F[tr].values, y30[tr].values); pred[te] = mdl.predict(F[te].values)
    return pred


def rl_targets(D, close):
    """Daily tabular Q-learning (round 12 setup): state = sign of the 7- and 30-day returns x volatility tercile (or above/below the
    200-day average) x position; actions stay or switch; reward next day's log return x position - 0.30% per switch. Retrained each
    January on all earlier days (from 2013), then greedy through the year. The position for day D is decided at the end of day D-1."""
    cl = close.copy(); cl.index = cl.index.normalize(); lr = np.log(cl).diff().fillna(0.)
    s7 = (np.log(cl) - np.log(cl.shift(7)) > 0).astype(np.int64).values; s30 = (np.log(cl) - np.log(cl.shift(30)) > 0).astype(np.int64).values
    vol = lr.rolling(30).std().values; ma = (cl > cl.rolling(200).mean()).astype(np.int64).values; ti = cl.index
    for v, ep, gm, use_ma in (('vol200', 200, .95, False), ('vol50', 50, .95, False), ('ma200', 200, .95, True), ('g80', 200, .8, False)):
        pos_out = pd.Series(np.nan, index=ti); pos = 0
        for Y in range(2016, pd.Timestamp.now().year + 1):
            a = pd.Timestamp(f'{Y}-01-01', tz='UTC'); b = pd.Timestamp(f'{Y + 1}-01-01', tz='UTC')
            tr = np.where((ti >= pd.Timestamp('2013-01-01', tz='UTC')) & (ti < a) & np.isfinite(vol))[0]; te = np.where((ti >= a) & (ti < b))[0]
            if len(tr) < 300 or not len(te): continue
            if use_ma: vb = ma.copy()
            else:
                q1, q2 = np.nanquantile(vol[tr], [1 / 3, 2 / 3]); vb = np.where(np.isfinite(vol), (vol > q1).astype(np.int64) + (vol > q2).astype(np.int64), 1)
            Q = K_q_train(s7[tr], s30[tr], vb[tr], lr.values[tr], COST['taker'], ep, .05, gm, .1, 0)
            for t in te:                                        # pos decided with day t's data applies to day t+1
                s = (s7[t] * 2 + s30[t]) * 6 + vb[t] * 2 + pos
                if not (Q[s, 0] >= Q[s, 1]): pos = 1 - pos
                pos_out.iloc[t] = pos
        D['rl_' + v] = pos_out.reindex(D.index).shift(1)
    return D


from numba import njit


@njit(cache=True)
def K_q_train(st7, st30, vb, rr, cost, epochs, alpha, gamma, eps_, seed):
    np.random.seed(seed); Q = np.zeros((4 * 3 * 2, 2)); n = len(rr)
    for ep_ in range(epochs):
        pos = 0
        for t in range(n - 1):
            s = (st7[t] * 2 + st30[t]) * 6 + vb[t] * 2 + pos
            a = np.random.randint(2) if np.random.random() < eps_ else (0 if Q[s, 0] >= Q[s, 1] else 1)
            npos = pos if a == 0 else 1 - pos
            rew = npos * rr[t + 1] - (cost if a == 1 else 0.)
            s2 = (st7[t + 1] * 2 + st30[t + 1]) * 6 + vb[t + 1] * 2 + npos
            Q[s, a] += alpha * (rew + gamma * max(Q[s2, 0], Q[s2, 1]) - Q[s, a]); pos = npos
    return Q


# ------------------------------------------------------------------ the false-start classifier (follower entries)
ML_FEATS = ['r15', 'r60', 'r240', 'r1440', 'volr', 'dhi', 'dlo', 'hour', 'sig30']


def _feat5(tm5, c5, sig5):
    """Features from 5-minute closes: returns over 15/60/240/1440 minutes, 1-hour vs 1-day volatility, distance from the 1-day high and low,
    hour of day, 30-day daily volatility. Only closes at or before each point are used."""
    s = pd.Series(c5); lc = np.log(s); r1 = lc.diff()
    f = pd.DataFrame({'r15': lc - lc.shift(3), 'r60': lc - lc.shift(12), 'r240': lc - lc.shift(48), 'r1440': lc - lc.shift(288),
                      'volr': r1.rolling(12).std() / r1.rolling(288).std(), 'dhi': s / s.rolling(288).max() - 1, 'dlo': s / s.rolling(288).min() - 1,
                      'hour': (tm5 // 60) % 24, 'sig30': sig5})
    return f.values.astype(np.float32)


def ml_features(tm, c, sig30):
    """Features on the 5-minute grid (every 5th minute), with their minute positions (5x less memory than per minute)."""
    idx = np.arange(0, len(c), 5); return idx, _feat5(tm[idx], c[idx], np.asarray(sig30)[idx])


def ml_gate(inp, X, Y, models=None, log=None, feats=None):
    """Walk-forward by year: a classifier of whether a follower entry ends above its costs, trained on entries that ended before the
    year began. Gate per minute = predicted chance > 0.5 (held for the 5 minutes after each prediction). Returns (gate, models)."""
    from sklearn.ensemble import HistGradientBoostingClassifier as HGC
    c, tm = inp.c, inp.tm; v = inp.view(tm); sig = v.daily('sig30')
    ei, xi = K.follow_trades(c, X, Y, 1); ok = (xi > 0)
    ret = np.where(ok, c[np.maximum(xi, 0)] / c[ei] - 1 - 2 * COST['taker'], np.nan); lab = (ret > 0).astype(int)
    idx, F = feats if feats is not None else ml_features(tm, c, sig); Fi = np.full((len(ei), F.shape[1]), np.nan, np.float32)
    pos = np.searchsorted(idx, ei, side='right') - 1; Fi[:] = F[np.maximum(pos, 0)]
    yr = pd.to_datetime(tm[idx] * 60, unit='s').year.values; eyr_end = pd.to_datetime(tm[np.maximum(xi, 0)] * 60, unit='s')
    P = np.full(len(idx), np.nan, np.float32); models = models or {}
    for Y_ in range(2018, pd.Timestamp.now().year + 1):
        tr = ok & (eyr_end < pd.Timestamp(f'{Y_}-01-01')) & np.isfinite(Fi).all(axis=1)
        te = yr == Y_
        if tr.sum() < 40 or not te.any() or len(set(lab[tr])) < 2: continue
        mdl = models.get(Y_) if Y_ in models else HGC(max_depth=3, learning_rate=.05, max_iter=200, min_samples_leaf=20).fit(Fi[tr], lab[tr]); models[Y_] = mdl
        Fx = F[te]; good = np.isfinite(Fx).all(axis=1); pr = np.full(te.sum(), np.nan, np.float32); pr[good] = mdl.predict_proba(Fx[good])[:, 1]; P[te] = pr
    gi = (P > .5).astype(np.uint8); pos = np.searchsorted(idx, np.arange(len(c)), side='right') - 1; g = gi[np.maximum(pos, 0)].astype(np.uint8)
    models['_phase'] = int(tm[0] % 5)
    return g, models


def ml_gate_live(models, tm, c_tail, sig30_tail, n_new):
    """Gate for the last n_new minutes from a tail of closes (at least a day before them), with this year's model; each minute takes
    the prediction of the last 5-minute point at or before it, exactly as in the history run (points where minute index % 5 == 0 of the
    history's grid are the minutes whose tm % 5 equals the history's first minute % 5)."""
    out = np.zeros(n_new, np.uint8)
    if not models: return out
    Y_ = pd.to_datetime(int(tm[-1]) * 60, unit='s').year; ks = [k for k in models if isinstance(k, int)]; mdl = models.get(Y_) or (models[max(ks)] if ks else None)
    if mdl is None: return out
    ph = int(models.get('_phase', 0)); g5 = np.where((tm - ph) % 5 == 0)[0]
    if not len(g5): return out
    F = _feat5(tm[g5], c_tail[g5], np.asarray(sig30_tail)[g5]); good = np.isfinite(F).all(axis=1); P = np.zeros(len(g5), np.uint8)
    if good.any(): P[good] = (mdl.predict_proba(F[good])[:, 1] > .5).astype(np.uint8)
    pos = np.searchsorted(g5, np.arange(len(tm)), side='right') - 1; full = np.where(pos >= 0, P[np.maximum(pos, 0)], 0).astype(np.uint8)
    return full[-n_new:]


# ------------------------------------------------------------------ one rule over a run of minutes
def _one(v): return np.array([v], np.float64)


def targets(r, tm, c, h, l, v, ks, ctx):
    """Target exposure for each minute of the run (NaN = no change), own fill prices and fee types. ks: the rule's kernel state (kept)."""
    n = len(c); tgt = np.full(n, np.nan); fpx = np.zeros(n); fty = np.zeros(n, np.int8); p = r['p']; fam = r['fam']; G1 = np.ones(1, np.uint8)
    def st(name, size):
        if name not in ks: ks[name] = np.zeros(size)
        return ks[name]
    def twin():
        x = v.daily('tw_x'); return np.where(np.isfinite(x), x, 0.)
    if fam in ('follow', 'follow_mk'):
        K.k_follow(c, _one(p['X']), _one(p['Y']), G1, 0, 1, st('f', 4), tgt)
    elif fam == 'follow_vol':
        s = v.daily('sig30'); s = np.where(np.isfinite(s), s, .03); K.k_follow(c, p['kx'] * s, p['ky'] * s, G1, 0, 1, st('f', 4), tgt)
    elif fam == 'follow_gate':
        g = p['gate']
        gate = {'ma200': lambda: v.flag('ma200', 'pos'), 'v7core': lambda: v.flag('tw_t', 'ge50'), 'state34': lambda: v.flag('state', 'in34'), 'not0': lambda: v.flag('state', 'not0'),
                'macro_out': lambda: (1 - v.evmask(1440, 1440)).astype(np.uint8), 'macro_after': lambda: v.after(720)}[g]()
        K.k_follow(c, _one(p['X']), _one(p['Y']), np.ascontiguousarray(gate), p['gmode'], 1, st('f', 4), tgt)
    elif fam == 'follow_ml':
        gate = ctx.get(('ml', p['X'], p['Y']))
        if gate is None: gate = np.zeros(n, np.uint8)
        K.k_follow(c, _one(p['X']), _one(p['Y']), gate, 1, 1, st('f', 4), tgt)
    elif fam == 'short':
        K.k_follow(c, _one(p['X']), _one(p['Y']), G1, 0, -1, st('f', 4), tgt)
    elif fam == 'grid':
        an = v.daily('prev') if p['anchor'] == 'dayopen' else v.daily('mean7'); an = np.where(np.isfinite(an), an, 0.)
        K.k_grid(tm, c, h, l, an, p['step'], float(p['L']), st('g', 3 + 16), tgt, fpx, fty)
    elif fam == 'candle':
        R = v.R(p['tf']); R = np.where(np.isfinite(R), R, 0.); K.k_candle(tm, c, h, l, p['tf'], p['k'], R, p['mode'], st('c', 6), tgt, fpx, fty)
    elif fam == 'panic':
        K.k_panic(tm, c, h, p['d'], float(p['w']), float(p['hold']), st('p', 6 + 24), tgt)
    elif fam == 'macro':
        if p['kind'] == 'drift':
            s = v.daily('sig30'); s30 = np.where(np.isfinite(s), s, .03) * math.sqrt(30 / 1440.)
            K.k_event_drift(tm, c, ctx['ev_ref'], s30, p['k'], p['dir'], 1440., st('e', 4), tgt)
        elif p['kind'] == 'v7out': tgt[:] = twin() * (1 - v.evmask(p['before'], p['after']))
        else: K.k_follow(c, _one(p['X']), _one(p['Y']), np.ascontiguousarray(v.after(p['after'])), 0, 1, st('f', 4), tgt)
    elif fam == 'onchain':
        if p['kind'] == 'mvrv': K.k_hyst(v.daily('mvrv'), p['lo'], p['hi'], st('h', 1), tgt)
        elif p['kind'] == 'hash_v7': cap = v.daily('capit'); tgt[:] = twin() * np.where(cap == 1, .5, 1.)
        elif p['kind'] == 'hash_long': cap = v.daily('capit'); tgt[:] = np.where(cap == 1, 0., 1.)
        else: o = v.daily('o1'); tgt[:] = twin() * np.where(o < 0, .5, 1.)
    elif fam == 'rl':
        x = v.daily('rl_' + p['variant']); tgt[:] = np.where(np.isfinite(x), x, 0.)
    elif fam in ('v7', 'exec'):
        tw = twin()
        if p['kind'] == 'twin': tgt[:] = tw
        elif p['kind'] == 'protect':
            dd = v.daily('tw_dd'); out = np.empty(n)             # half exposure after the twin falls d from its peak, back after recovering to d/2
            K.k_hyst(np.ascontiguousarray(-np.where(np.isfinite(dd), dd, 0.)), -p['d'], -p['d'] / 2, st('pr', 1), out)
            tgt[:] = tw * np.where(out == 1., .5, 1.)
        elif p['kind'] == 'dial': tgt[:] = tw * p['k']
        elif p['kind'] == 'overlay':
            f = np.full(n, np.nan); K.k_follow(c, _one(p['X']), _one(p['Y']), G1, 0, 1, st('f', 4), f); f = np.where(np.isfinite(f), f, 0.); tgt[:] = tw + (1 - tw) * f
        elif p['kind'] == 'twap':
            K.k_twap(tm, np.ascontiguousarray(tw), float(p['minutes']), float(p['steps']), st('tw', 4), tgt)
    elif fam == 'btc':
        if p['kind'] == 'floor': tgt[:] = np.maximum(twin(), p['f'])
        elif p['kind'] == 'dip': hi = v.daily('hi30'); K.k_dipbuy(tm, c, np.where(np.isfinite(hi), hi, 0.), p['d'], st('d', 2), tgt)
        elif p['kind'] == 'dca': K.k_dca(tm, st('d', 2), tgt)
        else: tgt[:] = 1.
    elif fam == 'fng':
        fg = v.daily('fng'); tw = twin()
        if p['kind'] == 'overlay': tgt[:] = np.clip(tw * np.where(fg <= 20, 1.25, np.where(fg >= 80, .75, 1.)), 0, 1)
        elif p['kind'] == 'contra': K.k_hyst(np.where(np.isfinite(fg), fg, np.nan), 20.5, 60., st('h', 1), tgt)
        else: tgt[:] = np.where(fg <= 20, np.maximum(tw, .5), tw)
    return tgt, fpx, fty


def run(r, tm, c, h, l, v, S, ctx, fees, borrow_day, n_days_hint=None):
    """Runs one rule over the minutes and continues its saved state S = {'k': kernel states, 'x': executor state}. Returns day rows."""
    if 'k' not in S: S['k'] = {}
    if 'x' not in S: S['x'] = K.new_exec_state()
    tgt, fpx, fty = targets(r, tm, c, h, l, v, S['k'], ctx)
    ex = r['ex']; mk_T = float(ex.get('T', 0)) if ex.get('mode') == 'maker' else 0.; mk_off = float(ex.get('off', 0.))
    nd = n_days_hint or int((tm[-1] - tm[0]) // 1440 + 3); dd, du, db, dx, dt_ = K.day_buffers(nd)
    S['x'][13] = 0.
    K.execute(tm, c, h, l, np.ascontiguousarray(tgt, dtype=np.float64), fpx, fty, fees[1], fees[0], mk_off, mk_T, borrow_day, S['x'], dd, du, db, dx, dt_)
    k = int(S['x'][13]); return dd[:k], du[:k], db[:k], dx[:k], dt_[:k]


# ------------------------------------------------------------------ statistics
def _mdd(e):
    e = np.asarray(e, float); pk = np.maximum.accumulate(e); return float(np.max(1 - e / pk)) if len(e) else 0.


def boot_p(rc, rt, n=2000, block=20, seed=1):
    """Chance (stationary block bootstrap, blocks of about 20 days) that the rule ends above the twin over the same days."""
    rc = np.asarray(rc, float); rt = np.asarray(rt, float)
    if len(rc) < 10: return None
    return float(K.boot_wins(np.log1p(rc), np.log1p(rt), n, float(block), seed))


def dsr(ex, n_trials, sr_var=None, normal=False):
    """Deflated Sharpe ratio (Bailey & Lopez de Prado) of the daily excess returns, n_trials rules tried.
    9.9.3 (K5): normal=True uses the normal denominator (1) instead of the skew/kurtosis term."""
    from statistics import NormalDist
    ex = np.asarray(ex); T = len(ex)
    if T < 30 or ex.std() == 0: return None
    N = NormalDist(); sr = ex.mean() / ex.std(); sk = float(pd.Series(ex).skew()); ku = float(pd.Series(ex).kurt()) + 3
    v = sr_var if sr_var else 1. / T; e = .5772156649
    sr0 = math.sqrt(v) * ((1 - e) * N.inv_cdf(1 - 1. / max(n_trials, 2)) + e * N.inv_cdf(1 - 1. / (max(n_trials, 2) * math.e)))
    den = 1. if normal else math.sqrt(max(1e-12, 1 - sk * sr + (ku - 1) / 4 * sr * sr))
    return float(N.cdf((sr - sr0) * math.sqrt(T - 1) / den))


def dsr_from(sr, T, n_trials, sr_var=None):
    """9.9.3: the DSR with the normal denominator from a daily Sharpe ratio and its number of days (used when sr_var is measured after
    the first pass over the rules)."""
    from statistics import NormalDist
    if sr is None or not T or T < 30: return None
    N = NormalDist(); v = max(sr_var or 0., 1. / T) if sr_var else 1. / T; e = .5772156649
    sr0 = math.sqrt(v) * ((1 - e) * N.inv_cdf(1 - 1. / max(n_trials, 2)) + e * N.inv_cdf(1 - 1. / (max(n_trials, 2) * math.e)))
    return float(N.cdf((sr - sr0) * math.sqrt(T - 1)))


def n_eff(ex_rows):
    """9.9.3: the effective number of independent trials, the participation ratio of the eigenvalues of the excess correlation:
    (sum l)^2 / sum l^2. ex_rows: equal-length daily excess series, one per rule. None with fewer than 3 usable rows."""
    X = np.array([r for r in ex_rows if len(r) and np.std(r) > 0], float)
    if X.ndim != 2 or len(X) < 3 or X.shape[1] < 10: return None
    C = np.corrcoef(X); C = np.nan_to_num(C); lam = np.clip(np.linalg.eigvalsh(C), 0, None)
    return float(lam.sum() ** 2 / (lam * lam).sum()) if (lam * lam).sum() > 0 else None


def compare(days, usd, tw_days, tw_val, n_trials, trades=None, sr_var=None):
    """Rule vs twin on the days both have. Returns the promotion numbers."""
    a = pd.Series(usd, index=days); b = pd.Series(tw_val, index=tw_days); j = a.index.intersection(b.index)
    if len(j) < 3: return dict(days=int(len(j)))
    a = a[j]; b = b[j]; rc = a.pct_change().dropna().values; rt = b.pct_change().dropna().values; ex = rc - rt
    t = float(ex.mean() / ex.std() * math.sqrt(len(ex))) if len(ex) > 2 and ex.std() > 0 else None
    o = dict(days=int(len(j)), ret_pct=round((a.iloc[-1] / a.iloc[0] - 1) * 100, 2), twin_pct=round((b.iloc[-1] / b.iloc[0] - 1) * 100, 2),
             excess_pts=round((a.iloc[-1] / a.iloc[0] - b.iloc[-1] / b.iloc[0]) * 100, 2), t=None if t is None else round(t, 2),
             boot=None, dd_pct=round(_mdd(a.values) * 100, 1), twin_dd_pct=round(_mdd(b.values) * 100, 1),
             sharpe=round(float(rc.mean() / rc.std() * math.sqrt(365)), 2) if rc.std() > 0 else None, twin_sharpe=round(float(rt.mean() / rt.std() * math.sqrt(365)), 2) if rt.std() > 0 else None,
             dsr=None)
    if len(ex) >= 10:
        o['boot'] = round(boot_p(rc, rt), 3); d_ = dsr(ex, n_trials, sr_var, normal=bool(SAFE.get('dsr_normal'))); o['dsr'] = None if d_ is None else round(d_, 3)
        if SAFE.get('dsr_normal') or SAFE.get('sr_var_trials'):
            o['sr_d'] = round(float(ex.mean() / ex.std()), 6) if ex.std() > 0 else None; o['n_ex'] = int(len(ex))
    if trades is not None: o['trades'] = int(trades)
    return o


def perf(days, usd, btc, x, tr, a=None, b=None):
    s = pd.DataFrame(dict(usd=usd, btc=btc, x=x, tr=tr), index=days)
    if a is not None: s = s[s.index >= a]
    if b is not None: s = s[s.index < b]
    if len(s) < 2: return None
    r = s.usd.pct_change().dropna(); yrs = len(s) / 365.
    return dict(mult=round(float(s.usd.iloc[-1] / s.usd.iloc[0]), 4), btc_mult=round(float(s.btc.iloc[-1] / s.btc.iloc[0]), 4), cagr_pct=round(((s.usd.iloc[-1] / s.usd.iloc[0]) ** (1 / max(yrs, 1e-9)) - 1) * 100, 1),
                dd_pct=round(_mdd(s.usd.values) * 100, 1), sharpe=round(float(r.mean() / r.std() * math.sqrt(365)), 2) if r.std() > 0 else None,
                expo_pct=round(float(s.x.abs().mean()) * 100, 1), trades=int(s.tr.iloc[-1] - s.tr.iloc[0]), trades_per_year=round(float(s.tr.iloc[-1] - s.tr.iloc[0]) / max(yrs, 1e-9), 1), days=int(len(s)))


def dayno(ts): return int(pd.Timestamp(ts).value // (86400 * 10 ** 9))


# ------------------------------------------------------------------ the lab
class Lab:
    def __init__(self, home, log=None, notify=None, cfg=None):
        self.home = home; self.dir = f'{home}/state/lab'; os.makedirs(self.dir, exist_ok=True); self.log = log or (lambda *a: None); self.notify = notify or (lambda *a: None)
        self.cfg = dict(borrow_day=.0012, on=True); self.cfg.update(cfg or {}); self.lock = threading.Lock(); self.busy = False; self.err = None
        SAFE.update({k: bool(v) for k, v in (self.cfg.get('safety') or {}).items() if k in SAFE})          # 9.9.3: research_safety.lab
        self.reg = self._load_json('registry.json') or {}; self.inp = None; self.hist = self._load_json('hist.json') or {}; self.live = {}; self.models = {}; self.last_step = None
        try: self.live = pickle.load(open(f'{self.dir}/live.pkl', 'rb'))
        except Exception: self.live = {}
        if not self.reg.get('rules'):
            now = time.strftime('%Y-%m-%d %H:%M', time.gmtime()); rules = []
            for r in default_rules():
                r = dict(r, id=spec_hash(r), born=now, status='testing', origin='initial'); rules.append(r)
            self.reg = dict(rules=rules, started=now, version=VERSION, n_trials=len(rules), gen_log=[], rules_text=RULES, approvals=[], gen_week=time.strftime('%G-W%V', time.gmtime())); self._save_reg()
        self.by_id = {r['id']: r for r in self.reg['rules']}

    def _load_json(self, f):
        try: return json.load(open(f'{self.dir}/{f}', encoding='utf-8'))
        except Exception: return None

    def _save_reg(self):
        p = f'{self.dir}/registry.json'; json.dump(self.reg, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(p + '.tmp', p)

    def _save_live(self):
        p = f'{self.dir}/live.pkl'; pickle.dump(self.live, open(p + '.tmp', 'wb')); os.replace(p + '.tmp', p)

    # ---- once a day: inputs, history for every rule, live states for new rules, promotion, generator
    def daily(self, m, rt_days, states=None, fees=None, ext_values=None):
        if self.busy: return
        self.busy = True; t0 = time.time()
        try:
            inp = Inputs(m, rt_days, self.home, fng_series(self.home), cm_frame(self.home), states, fees, self.log)
            tw = inp.D.tw_v; pk = tw.cummax(); inp.D['tw_dd'] = (1 - tw / pk).shift(1)
            self.inp = inp; ctx = self._ctx(inp, inp.tm, inp.c, history=True); v = inp.view(inp.tm); H = {}; nd = int((inp.tm[-1] - inp.tm[0]) // 1440 + 3)
            twd = np.array([dayno(x) for x in inp.D.index]); twv = inp.D.tw_v.values; self.lab_base = None
            order = sorted(self.reg['rules'], key=lambda r: 0 if (r['fam'] == 'v7' and r['p'].get('kind') == 'twin') or r['p'].get('base') else 1); self.bases = {}
            for r in order:
                if r['fam'] == 'ext': continue
                _checkpoint()                                    # V0.11 F3 (FB-13): one rule at a time, never beside the money step
                try:
                    S = {}; dd, du, db, dx, dtr = run(r, inp.tm, inp.c, inp.h, inp.l, v, S, ctx, inp.fees, self.cfg['borrow_day'], nd)
                    if r['fam'] == 'v7' and r['p'].get('kind') == 'twin': self.bases['lab_base'] = (dd.copy(), du.copy()); self.reg['lab_base'] = r['id']
                    if r['p'].get('base'): self.bases['exec_base'] = (dd.copy(), du.copy()); self.reg['exec_base'] = r['id']
                    H[r['id']] = self._hist_summary(r, dd, du, db, dx, dtr, twd, twv)
                    if r['id'] not in self.live:                     # born now: the live record starts from this state
                        self.live[r['id']] = dict(S=S, days=[], usd=[], btc=[], x=[], tr=[], last=int(inp.tm[-1]), base=None, born=r['born'])
                except Exception as e:
                    H[r['id']] = dict(error=f'{type(e).__name__}: {e}'[:200]); self.log('lab rule', r['id'], traceback.format_exc()[-300:])
            self.hist = dict(made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), sec=round(time.time() - t0, 1), inputs_sec=inp.sec, rules=H,
                             data_until=str(pd.Timestamp(int(inp.tm[-1]) * 60, unit='s'))[:16], fees=dict(maker=inp.fees[0], taker=inp.fees[1]),
                             twin=self._twin_hist(inp))
            p = f'{self.dir}/hist.json'; json.dump(self.hist, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(p + '.tmp', p)
            self.ext_values = ext_values or {}
            self._promote(); self._generate(); self._save_reg(); self._save_live()
            self.log(f'lab: history of {len(H)} rules in {time.time() - t0:.0f}s')
        except Exception as e:
            self.err = f'{type(e).__name__}: {e}'[:300]; self.log('lab daily', traceback.format_exc()[-800:])
        finally: self.busy = False

    def _ctx(self, inp, tm, c, history=False, tail=None):
        ctx = {'ev_ref': inp.ev['all'] - 1}; feats = None
        for r in self.reg['rules']:
            if r['fam'] != 'follow_ml': continue
            key = ('ml', r['p']['X'], r['p']['Y'])
            if key in ctx: continue
            if history:
                if feats is None: feats = ml_features(inp.tm, inp.c, inp.view(inp.tm).daily('sig30'))
                g, mdl = ml_gate(inp, r['p']['X'], r['p']['Y'], feats=feats); ctx[key] = g; self.models[key] = mdl
            else:
                mdl = self.models.get(key)
                if tail is not None and mdl: ctx[key] = ml_gate_live(mdl, tail[0], tail[1], tail[2], len(tm))
        return ctx

    def _twin_hist(self, inp):
        D = inp.D.dropna(subset=['tw_v'])
        if not len(D): return None
        out = {}
        for nm, a, b in (('2016_21', '2016-01-01', '2022-01-01'), ('2022_', '2022-01-01', None)):
            s = D.tw_v[(D.index >= pd.Timestamp(a, tz='UTC')) & ((D.index < pd.Timestamp(b, tz='UTC')) if b else True)]
            if len(s) > 2: out[nm] = dict(mult=round(float(s.iloc[-1] / s.iloc[0]), 4), dd_pct=round(_mdd(s.values) * 100, 1))
        return out

    def _hist_summary(self, r, dd, du, db, dx, dtr, twd, twv):
        if not len(dd): return dict(error='אין ימים')
        dts = pd.to_datetime(dd * 86400, unit='s', utc=True)
        o = dict(sel=perf(dts, du, db, dx, dtr, pd.Timestamp('2016-01-01', tz='UTC'), pd.Timestamp('2022-01-01', tz='UTC')), hold=perf(dts, du, db, dx, dtr, pd.Timestamp('2022-01-01', tz='UTC')),
                 all=perf(dts, du, db, dx, dtr))
        n = self.reg.get('n_trials', 400)
        for nm, a, b in (('sel_vs', 0, dayno('2022-01-01')), ('hold_vs', dayno('2022-01-01'), 10 ** 9)):
            mk = (dd >= a) & (dd < b); mk2 = (twd >= a) & (twd < b) & np.isfinite(twv)
            trd = (dtr[mk][-1] - dtr[mk][0]) if mk.any() else 0
            o[nm] = compare(dd[mk], du[mk], twd[mk2], twv[mk2], n, trd) if mk.any() and mk2.any() else None
        nd_ = needs(r); D = self.inp.D if self.inp is not None else None
        if nd_ and D is not None and nd_ in D and D[nd_][D.index >= pd.Timestamp('2022-01-01', tz='UTC')].notna().sum() < 30:
            o['no_data'] = nd_                                    # the input is missing: the result is not a test of the rule
        if v7_based(r) and (getattr(self, 'bases', None) or {}).get(base_key(r)) is not None:
            bd, bu = self.bases[base_key(r)]
            for nm, a, b in (('sel_vs_lab', 0, dayno('2022-01-01')), ('hold_vs_lab', dayno('2022-01-01'), 10 ** 9)):
                mk = (dd >= a) & (dd < b); mk2 = (bd >= a) & (bd < b)
                o[nm] = compare(dd[mk], du[mk], bd[mk2], bu[mk2], n, (dtr[mk][-1] - dtr[mk][0]) if mk.any() else 0) if mk.any() and mk2.any() else None
        rz = np.where(du < .01)[0]; o['ruined'] = str(pd.Timestamp(int(dd[rz[0]]) * 86400, unit='s'))[:10] if len(rz) else None
        h = (o.get('hold_vs_lab') if v7_based(r) else o.get('hold_vs')) or {}; s_ = (o.get('sel_vs_lab') if v7_based(r) else o.get('sel_vs')) or {}
        if r['measure'] == 'btc' or o.get('no_data'):
            o['passes'] = None                                     # measured in bitcoin, or without its input: no pass/fail on dollars
        else:
            o['passes'] = bool(h.get('t') is not None and h['t'] >= RULES['t'] and (h.get('boot') or 0) >= RULES['boot'] and h['dd_pct'] <= h['twin_dd_pct'] + RULES['dd_pts']
                               and h['excess_pts'] > 0 and (s_.get('excess_pts') or -1) > 0)
        y = pd.Series(du, index=dts).resample('YE').last(); y0 = pd.concat([pd.Series([du[0]], index=[dts[0]]), y]).pct_change().dropna()
        o['years'] = {str(k.year): round(float(v) * 100, 1) for k, v in y0.items()}
        wk = pd.DataFrame(dict(u=du, b=db), index=dts).resample('W').last().dropna()
        o['weekly'] = dict(t=[str(x)[:10] for x in wk.index], usd=[round(float(x), 5) for x in wk.u], btc=[round(float(x), 7) for x in wk.b])
        return o

    # ---- every 5 minutes: the live records
    def step(self, m_tail, force_until=None):
        """m_tail: the last few days of minutes (index UTC, open/high/low/close). Moves every rule forward over the minutes it has not seen."""
        if self.busy or self.inp is None or not self.live: return 0
        with self.lock:
            inp = self.inp; mt = m_tail[m_tail.index >= pd.Timestamp(T0, tz='UTC')]
            tm_all = mins(mt.index)
            c_all = mt.close.values.astype(np.float64); h_all = mt.high.values.astype(np.float64); l_all = mt.low.values.astype(np.float64)
            last = min((x['last'] for x in self.live.values()), default=None)
            if last is None: return 0
            new = tm_all > last
            if not new.any(): return 0
            sig = inp.view(tm_all).daily('sig30'); tail = (tm_all, c_all, sig)
            t0 = time.time(); n_done = 0; groups = {}
            for rid, L in self.live.items(): groups.setdefault(L['last'], []).append(rid)
            for lt, ids in groups.items():
                sel = tm_all > lt
                if not sel.any(): continue
                tm, c, h, l = tm_all[sel], c_all[sel], h_all[sel], l_all[sel]; v = inp.view(tm)
                ctx = self._ctx(inp, tm, c, tail=(tm_all, c_all, sig) if sel.sum() <= len(tm_all) - 1440 else None)
                for rid in ids:
                    r = self.by_id.get(rid); L = self.live[rid]
                    if r is None or r['fam'] == 'ext': continue
                    try:
                        dd, du, db, dx, dtr = run(r, tm, c, h, l, v, L['S'], ctx, inp.fees, self.cfg['borrow_day'])
                        for a, b in (('days', dd), ('usd', du), ('btc', db), ('x', dx), ('tr', dtr)): L[a] += [float(z) for z in b] if a != 'days' else [int(z) for z in b]
                        L['last'] = int(tm[-1]); n_done += 1
                    except Exception as e: L['err'] = f'{type(e).__name__}: {e}'[:200]
            self.last_step = dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), rules=n_done, minutes=int(new.sum()), sec=round(time.time() - t0, 2))
            if n_done and time.time() - getattr(self, '_saved', 0) > 1800: self._save_live(); self._saved = time.time()
            return n_done

    # ---- promotion, approval, demotion
    def live_numbers(self, rid, twd, twv):
        L = self.live.get(rid) or {}; r = self.by_id.get(rid) or {}
        if r.get('fam') == 'ext':
            ev = (getattr(self, 'ext_values', None) or {}).get(r['p'].get('f'))
            if ev is None or not len(ev): return dict(days=0)
            born = dayno(r['born'][:10]); s = ev[ev.index >= pd.Timestamp(r['born'][:10], tz='UTC')]
            dd = np.array([dayno(x) for x in s.index]); return compare(dd, s.values, twd, twv, self.reg['n_trials'])
        if not L.get('days'): return dict(days=0, trades=0)
        dd = np.array(L['days']); du = np.array(L['usd']); tr = np.array(L['tr'])
        o = compare(dd, du, twd, twv, self.reg['n_trials'], trades=(tr[-1] - tr[0]) if len(tr) else 0)
        o['btc_pct'] = round((L['btc'][-1] / L['btc'][0] - 1) * 100, 2) if len(L['btc']) > 1 and L['btc'][0] else None
        o['expo_pct'] = round(float(np.mean(np.abs(L['x']))) * 100, 1) if L['x'] else None
        return o

    def _twin_series(self):
        if self.inp is None: return np.zeros(0, np.int64), np.zeros(0)
        D = self.inp.D.dropna(subset=['tw_v']); return np.array([dayno(x) for x in D.index]), D.tw_v.values

    def _base_live(self, key='lab_base'):
        b = self.live.get(self.reg.get(key) or '') or {}
        return np.array(b.get('days', []), np.int64), np.array(b.get('usd', []), float)

    def _trial_stats(self):
        """9.9.3 (G2 F3): sr_var measured across the trials (the live daily excess SR of every dollar rule with 30+ days) and the effective
        number of independent trials (participation ratio of the last 90 days of live excess)."""
        srs = [r['live']['sr_d'] for r in self.reg['rules'] if r.get('fam') != 'ext' and r.get('measure') != 'btc' and (r.get('live') or {}).get('sr_d') is not None and (r['live'].get('n_ex') or 0) >= 30]
        sv = float(np.var(srs, ddof=1)) if len(srs) >= 10 else None; ne = None
        if SAFE.get('n_eff'):
            try:
                twd, twv = self._twin_series(); BL = {k: self._base_live(k) for k in ('lab_base', 'exec_base')}; rows = []
                for r in self.reg['rules']:
                    L = self.live.get(r['id']) or {}
                    if r.get('fam') == 'ext' or r.get('measure') == 'btc' or len(L.get('days') or []) < 91: continue
                    bd, bu = BL[base_key(r)] if v7_based(r) else (twd, twv)
                    a = pd.Series(L['usd'][-91:], index=L['days'][-91:]); b = pd.Series(bu, index=bd).reindex(a.index)
                    if b.isna().any(): continue
                    rows.append((a.pct_change() - b.pct_change()).dropna().values)
                ne = n_eff(rows)
            except Exception: ne = None
        self.reg['trials'] = dict(sr_var=None if sv is None else round(sv, 6), rules_with_sr=len(srs), n_eff=None if ne is None else round(ne, 1),
                                  note='n_trials סופר כל כלל שנרשם; רק כמה מהם בלתי תלויים (n_eff), ולכן הספירה שמרנית. sr_var נמדד בין הכללים ומשמש כשהוא גדול מ-1/T.')
        return sv

    def _promote(self):
        twd, twv = self._twin_series(); R_ = RULES; BL = {k: self._base_live(k) for k in ('lab_base', 'exec_base')}
        for r in self.reg['rules']:
            bd, bu = BL[base_key(r)]
            o = self.live_numbers(r['id'], bd, bu) if v7_based(r) else self.live_numbers(r['id'], twd, twv); r['live'] = o; o['vs'] = base_key(r) if v7_based(r) else 'twin'
        sv = self._trial_stats() if (SAFE.get('sr_var_trials') or SAFE.get('n_eff')) else None
        for r in self.reg['rules']:
            o = r['live']
            if r['measure'] == 'btc' or r['fam'] == 'ext': continue
            if SAFE.get('sr_var_trials') and sv is not None and o.get('sr_d') is not None and (o.get('n_ex') or 0) >= 30 and sv > 1. / o['n_ex']:
                o['dsr_1T'] = o.get('dsr'); d_ = dsr_from(o['sr_d'], o['n_ex'], self.reg['n_trials'], sv); o['dsr'] = None if d_ is None else round(d_, 3); o['sr_var'] = round(sv, 6)
            ok = (o.get('days', 0) >= R_['min_days'] and (o.get('trades', 0) >= R_['min_trades'] or o.get('days', 0) >= R_['slow_days']) and (o.get('t') or 0) >= R_['t']
                  and (o.get('boot') or 0) >= R_['boot'] and o.get('dd_pct', 99) <= o.get('twin_dd_pct', 0) + R_['dd_pts'] and (o.get('dsr') or 0) >= R_['dsr'])
            if SAFE.get('no_exec_promote') and r['fam'] == 'exec':
                if ok: o['no_promote'] = 'וריאנט ביצוע (מחיר ותזמון של פקודה), לא יתרון: לא מקודם'
                ok = False
            if r['status'] == 'testing' and ok:
                r['status'] = 'eligible'; r['eligible_at'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime())
                self.notify(f"🧪 מעבדה: הכלל '{r['name']}' עבר את מבחן הקידום על {o['days']} ימים חיים (t={o['t']}). ממתין לאישורך בדף המעבדה.")
            elif r['status'] == 'eligible' and not ok: r['status'] = 'testing'
            elif r['status'] == 'approved':
                bd, bu = BL[base_key(r)]; L = self.live.get(r['id']) or {}
                if len(L.get('days', [])) >= 90:
                    k = len(L['days']) - 90; bd_, bv_ = (bd, bu) if v7_based(r) else (twd, twv); o90 = compare(np.array(L['days'][k:]), np.array(L['usd'][k:]), bd_, bv_, self.reg['n_trials'])
                    if (o90.get('t') is not None and o90['t'] < R_['demote_t']) or o90.get('dd_pct', 0) > o90.get('twin_dd_pct', 0) + R_['demote_dd']:
                        r['status'] = 'demoted'; r['demoted_at'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime()); r['demote_numbers'] = o90
                        self.notify(f"🧪 מעבדה: הכלל המאושר '{r['name']}' הורד (90 הימים האחרונים: t={o90.get('t')}, ירידה {o90.get('dd_pct')}% מול {o90.get('twin_dd_pct')}%).")

    def approve(self, rid, yes, note=''):
        r = self.by_id.get(rid)
        if r is None: return dict(ok=False, error='כלל לא מוכר')
        if yes and r['status'] != 'eligible': return dict(ok=False, error='אפשר לאשר רק כלל שעבר את מבחן הקידום')
        r['status'] = 'approved' if yes else 'rejected'; r['decided_at'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime())
        self.reg.setdefault('approvals', []).append(dict(id=rid, name=r['name'], yes=bool(yes), t=r['decided_at'], note=str(note)[:200])); self._save_reg()
        return dict(ok=True, status=r['status'])

    def _generate(self):
        """Weekly: neighbours of the best live rules (or the best history rules while the live record is short)."""
        wk = time.strftime('%G-W%V', time.gmtime())
        if self.reg.get('gen_week') == wk: return
        twd, twv = self._twin_series(); cand = []
        for r in self.reg['rules']:
            if r['fam'] not in ('follow', 'follow_mk', 'follow_vol', 'grid', 'candle', 'panic', 'short') or r.get('origin') == 'generated' and r['status'] == 'rejected': continue
            o = r.get('live') or {}; h = ((self.hist.get('rules') or {}).get(r['id']) or {}).get('hold_vs') or {}
            score = o.get('t') if o.get('days', 0) >= 30 and o.get('t') is not None else h.get('t')
            if score is not None: cand.append((score, r))
        cand.sort(key=lambda x: -x[0]); have = set(self.by_id); new = []
        for score, r in cand[:5]:
            for k, v in r['p'].items():
                if not isinstance(v, (int, float)) or isinstance(v, bool) or k in ('mode', 'side', 'tf', 'L', 'gmode', 'w'): continue
                for f in (.8, 1.25):
                    p2 = dict(r['p']); p2[k] = round(v * f, 6); r2 = dict(fam=r['fam'], name=r['name'] + f' ({k}×{f:g})', p=p2, ex=r['ex'], measure=r['measure']); h2 = spec_hash(r2)
                    if h2 in have or len(new) >= RULES['gen_per_week']: continue
                    have.add(h2); new.append(dict(r2, id=h2, born=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), status='testing', origin='generated', parent=r['id']))
        self.reg['gen_week'] = wk
        if new:
            self.reg['rules'] += new; self.reg['n_trials'] = len(self.reg['rules']); self.by_id = {r['id']: r for r in self.reg['rules']}
            self.reg['gen_log'] = (self.reg.get('gen_log') or []) + [dict(week=wk, added=len(new), from_=[r['id'] for _, r in cand[:5]])]
            if self.inp is not None:                               # their live record starts now
                v = self.inp.view(self.inp.tm); ctx = self._ctx(self.inp, self.inp.tm, self.inp.c, history=False); nd = int((self.inp.tm[-1] - self.inp.tm[0]) // 1440 + 3)
                twd_, twv_ = self._twin_series()
                for r in new:
                    S = {}; dd, du, db, dx, dtr = run(r, self.inp.tm, self.inp.c, self.inp.h, self.inp.l, v, S, ctx, self.inp.fees, self.cfg['borrow_day'], nd)
                    self.hist.setdefault('rules', {})[r['id']] = self._hist_summary(r, dd, du, db, dx, dtr, twd_, twv_)
                    self.live[r['id']] = dict(S=S, days=[], usd=[], btc=[], x=[], tr=[], last=int(self.inp.tm[-1]), base=None, born=r['born'])

    # ---- views
    def view(self, detail=None):
        twd, twv = self._twin_series(); H = (self.hist or {}).get('rules') or {}; rows = []
        for r in self.reg['rules']:
            h = H.get(r['id']) or {}; o = r.get('live') or {}
            rows.append(dict(id=r['id'], fam=r['fam'], fam_he=FAM_HE.get(r['fam'], r['fam']), name=r['name'], born=r['born'], status=r['status'], origin=r.get('origin'), measure=r['measure'],
                             live_days=o.get('days'), live_trades=o.get('trades'), live_excess=o.get('excess_pts'), live_t=o.get('t'), live_boot=o.get('boot'), live_dd=o.get('dd_pct'), live_twin_dd=o.get('twin_dd_pct'), live_dsr=o.get('dsr'), live_btc=o.get('btc_pct'),
                             h_mult=(h.get('hold') or {}).get('mult'), h_btc=(h.get('hold') or {}).get('btc_mult'), h_hold_excess=(hv := (h.get('hold_vs_lab') if v7_based(r) else h.get('hold_vs')) or {}).get('excess_pts'), h_hold_t=hv.get('t'), h_hold_boot=hv.get('boot'),
                             h_sel_excess=((h.get('sel_vs_lab') if v7_based(r) else h.get('sel_vs')) or {}).get('excess_pts'), h_tpy=(h.get('hold') or {}).get('trades_per_year'), h_dd=(h.get('hold') or {}).get('dd_pct'), h_pass=h.get('passes'),
                             h_vs=('V7 במעבדה, ביצוע כמו היום' if r['fam'] == 'exec' else 'V7 במעבדה') if v7_based(r) else 'התאום', no_data=h.get('no_data'), ruined=h.get('ruined'), err=h.get('error')))
        st = {}
        for x in rows: st[x['status']] = st.get(x['status'], 0) + 1
        o = dict(started=self.reg.get('started'), n=len(rows), n_trials=self.reg.get('n_trials'), by_status=st, rules=RULES, rows=rows, families=FAM_HE, hist_made=(self.hist or {}).get('made'),
                 hist_sec=(self.hist or {}).get('sec'), data_until=(self.hist or {}).get('data_until'), twin=(self.hist or {}).get('twin'), fees=(self.hist or {}).get('fees'),
                 last_step=self.last_step, busy=self.busy, error=self.err, gen_log=(self.reg.get('gen_log') or [])[-10:], approvals=(self.reg.get('approvals') or [])[-20:],
                 history_passes=sum(1 for x in rows if x['h_pass']), trials=self.reg.get('trials'), safety=dict(SAFE))
        if detail and detail in self.by_id:
            r = self.by_id[detail]; L = self.live.get(detail) or {}
            o['detail'] = dict(spec=dict(fam=r['fam'], p=r['p'], ex=r['ex'], measure=r['measure'], version=VERSION), id=detail, name=r['name'], hist=H.get(detail),
                               live=dict(days=[str(pd.Timestamp(d * 86400, unit='s'))[:10] for d in L.get('days', [])], usd=L.get('usd', []), btc=L.get('btc', [])),
                               twin=dict(days=[str(pd.Timestamp(d * 86400, unit='s'))[:10] for d in twd[-400:]], val=[float(x) for x in twv[-400:]]), numbers=r.get('live'), status=r['status'])
        return o

    def targets_now(self):
        """The exposure each approved rule wants right now (its executor's last target), for the router's trial sleeve."""
        out = []
        for r in self.reg['rules']:
            if r['status'] != 'approved': continue
            L = self.live.get(r['id']) or {}; x = (L.get('S') or {}).get('x')
            t = None if x is None or not np.isfinite(x[5]) else float(x[5])
            out.append(dict(id=r['id'], name=r['name'], fam=r['fam'], target=t, short=r['fam'] == 'short'))
        return out

    def approved(self):
        return [dict(id=r['id'], name=r['name'], fam=r['fam'], p=r['p'], ex=r['ex'], decided_at=r.get('decided_at')) for r in self.reg['rules'] if r['status'] == 'approved']


def _checkpoint():
    """V0.11 stage 1, batch F3 (FB-13): between two units of this research work, wait while the engine's money step runs (health.checkpoint;
    jobs.research_gate). Outside the engine (tests, research scripts) it returns at once."""
    try:
        import health as _H
        _H.checkpoint(step_only=True)          # F3 fix round: the money step itself, not the executors' apply after it (the daily keeps the per-bar step idle)
    except Exception: pass
