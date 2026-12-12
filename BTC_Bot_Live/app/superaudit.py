#!/usr/bin/env python3
"""9.9.22: the engine above the studies. It does not trade and decides nothing about money; it checks the checking.

  cards    one card for every study the bot keeps (research.json, the loop's families): what was asked, the verdict, and what the text
           of the study says about how wide it looked (horizons, periods, short side). A negative study that looked at one horizon,
           one period or one side is marked "closed too early". Read from the study's own text, so it is a pointer, not a proof.
  grid     the answer to "one minute against one minute is not the whole question": a signal measured on a window of W is tested
           against EVERY holding time H that is not shorter than its candle, following it and fading it, on candles from one minute to
           one day. Thresholds come from FIT only; HOLD is judged; the vault days are not touched.
           A cell is: alive (HOLD t above the bar that rises with the number of cells tried), interesting (good in FIT, positive in
           HOLD, below the bar), dead (even the optimistic end of its range does not cover the cost) or NOT DECIDED (too few cases to
           tell: this is not a failure and the question stays open). Each cell is judged at two costs: CEX.IO spot and a futures venue.
  floor    for every holding time, the usual move against the cost of getting in and out: where a method can exist at all.
  forecasts every lean the board wrote is graded at ALL horizons, and each miss is sorted: wrong direction, right direction at
           another time (early or late), or a move too small to matter.
No keys, no orders."""
import json, math, os, re, time
import numpy as np, pandas as pd

TFS = (1, 5, 15, 60, 240, 1440)                              # candle, minutes
HORIZONS = (1, 5, 15, 60, 240, 1440, 10080)                  # holding time, minutes
WINDOWS = (1, 4, 12)                                         # signal window, in candles
VENUES = dict(cex=dict(he='CEX.IO ספוט', side=.0030), perp=dict(he='בורסת חוזים', side=.0007))
HE_MIN = {1: 'דקה', 5: '5 דקות', 15: '15 דקות', 60: 'שעה', 240: '4 שעות', 1440: 'יום', 10080: 'שבוע'}
P0 = dict(vault_days=365, hold_days=365, q=.1, min_n=30, max_minutes_days=1100)


def t_required(n): return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)


def he_min(m): return HE_MIN.get(int(m)) or (f'{int(m) // 1440} ימים' if m >= 1440 else f'{int(m) // 60} שעות' if m >= 60 else f'{int(m)} דקות')


def _signals(c, w):
    """causal, at the close of each candle"""
    r = np.r_[np.full(w, np.nan), c[w:] / c[:-w] - 1]
    s = pd.Series(c); lo = s.rolling(max(2, 4 * w)).min().values; hi = s.rolling(max(2, 4 * w)).max().values
    with np.errstate(invalid='ignore', divide='ignore'): pos = (c - lo) / np.where(hi > lo, hi - lo, np.nan) - .5
    return dict(mom=r, place=pos)
SIG_HE = dict(mom='תנועה בחלון', place='מקום בטווח')


def _pick(idx, gap):
    """entries at least `gap` candles apart, so that no two cases share a holding time"""
    out = []; last = -10 ** 12
    for i in idx:
        if i - last >= gap: out.append(i); last = i
    return np.asarray(out, dtype=np.int64)


def _cell(c, sig, hb, cut_fit, cut_hold, q, side):
    """one question: enter when the signal is in its extreme tenth (threshold from FIT only), hold hb candles. Returns gross returns."""
    n = len(c); ok = np.isfinite(sig); fit = sig[:cut_fit][ok[:cut_fit]]
    if len(fit) < 500: return None
    hi = np.quantile(fit, 1 - q); lo = np.quantile(fit, q); res = {}
    fwd = np.r_[c[hb:] / c[:-hb] - 1, np.full(hb, np.nan)]
    for name, mask, sgn in (('top', sig >= hi, 1.), ('bottom', sig <= lo, -1.)):
        idx = _pick(np.flatnonzero(mask & ok & np.isfinite(fwd)), hb); g = sgn * side * fwd[idx]
        res[name] = (g[idx < cut_fit - hb], g[(idx >= cut_fit) & (idx < cut_hold - hb)])
    f = np.r_[res['top'][0], res['bottom'][0]]; h = np.r_[res['top'][1], res['bottom'][1]]
    return f, h


def _st(x):
    x = x[np.isfinite(x)]
    if len(x) < 2: return dict(n=int(len(x)), mean=0., se=float('inf'), t=0.)
    se = float(x.std(ddof=1) / math.sqrt(len(x))) or 1e-12
    return dict(n=int(len(x)), mean=float(x.mean()), se=se, t=float(x.mean() / se))


def grid(bars, P=None, now=None):
    """bars: {candle minutes: Series of closes with a time index}. Every candle may be absent."""
    P = dict(P0, **(P or {})); cells = []; floor = {}
    for tf in TFS:
        s = bars.get(tf)
        if s is None or len(s) < 3000: continue
        s = s.dropna(); end = s.index[-1] - pd.Timedelta(days=P['vault_days']); s = s[s.index <= end]
        if len(s) < 3000: continue
        c = s.values.astype(float); cut_hold = len(c); cut_fit = int(np.searchsorted(s.index.values, np.datetime64((s.index[-1] - pd.Timedelta(days=P['hold_days'])).to_datetime64())))
        if cut_fit < 1500 or cut_hold - cut_fit < 200: continue
        for H in HORIZONS:
            if H < tf or H // tf >= (cut_hold - cut_fit) // 20: continue
            hb = H // tf
            if H not in floor or tf == max(t for t in TFS if t <= H and bars.get(t) is not None):
                mv = np.abs(c[hb:] / c[:-hb] - 1)[cut_fit:]; floor[H] = float(np.nanmedian(mv)) if len(mv) else 0.
            for w in WINDOWS:
                S = _signals(c, w)
                for sn, sig in S.items():
                    for side, she in ((1., 'עם האות'), (-1., 'נגד האות')):
                        r = _cell(c, sig, hb, cut_fit, cut_hold, P['q'], side)
                        if r is None: continue
                        cells.append(dict(tf=tf, w=w, H=H, sig=sn, side=she, fit=_st(r[0]), hold=_st(r[1])))
    N = len(cells); bar = t_required(N); out = []
    for x in cells:
        f, h = x['fit'], x['hold']; v = {}
        for vk, vv in VENUES.items():
            rt = 2 * vv['side']; nf = f['mean'] - rt; nh = h['mean'] - rt; th = nh / h['se'] if h['n'] >= 2 else 0.; tf_ = nf / f['se'] if f['n'] >= 2 else 0.
            alln = f['n'] + h['n']; gm = (f['mean'] * f['n'] + h['mean'] * h['n']) / max(1, alln); se = min(f['se'], h['se']) if alln else float('inf')
            if h['n'] < P['min_n'] or f['n'] < P['min_n']: verdict = 'לא הוכרע'
            elif th >= bar and nf > 0: verdict = 'חי'
            elif gm + 2 * se < rt: verdict = 'מת'
            elif tf_ >= 2 and nh > 0: verdict = 'מעניין'
            else: verdict = 'לא הוכרע'
            v[vk] = dict(verdict=verdict, net_hold_bp=round(nh * 1e4, 1), t_hold=round(th, 2), net_fit_bp=round(nf * 1e4, 1), t_fit=round(tf_, 2))
        out.append(dict(tf=x['tf'], w=x['w'], H=x['H'], sig=x['sig'], side=x['side'], n_fit=f['n'], n_hold=h['n'], gross_hold_bp=round(h['mean'] * 1e4, 1), **{k: v[k] for k in v},
                        text=f"{SIG_HE[x['sig']]}, חלון {he_min(x['tf'] * x['w'])} (נר {he_min(x['tf'])}), החזקה {he_min(x['H'])}, {x['side']}"))
    summ = {}
    for vk in VENUES:
        cnt = {}
        for x in out: cnt[x[vk]['verdict']] = cnt.get(x[vk]['verdict'], 0) + 1
        summ[vk] = dict(he=VENUES[vk]['he'], round_trip_pct=round(2 * VENUES[vk]['side'] * 100, 2), counts=cnt,
                        alive=sorted([x for x in out if x[vk]['verdict'] == 'חי'], key=lambda x: -x[vk]['t_hold'])[:10],
                        interesting=sorted([x for x in out if x[vk]['verdict'] == 'מעניין'], key=lambda x: -x[vk]['t_fit'])[:10])
    # the example the study must not stop at: per signal and window, the verdict of the SAME candle against the best other holding time
    wider = []
    for key in sorted({(x['tf'], x['w'], x['sig'], x['side']) for x in out}):
        g = [x for x in out if (x['tf'], x['w'], x['sig'], x['side']) == key]; same = [x for x in g if x['H'] == key[0]]
        if not same: continue
        best = max(g, key=lambda x: x['perp']['t_hold'])
        if same[0]['perp']['net_hold_bp'] < 0 and best['perp']['net_hold_bp'] > 0 and best['H'] != key[0] and best['perp']['verdict'] != 'מת':
            wider.append(dict(text=same[0]['text'], same_bp=same[0]['perp']['net_hold_bp'], best_H=he_min(best['H']), best_bp=best['perp']['net_hold_bp'], best_t=best['perp']['t_hold'], best_verdict=best['perp']['verdict']))
    fl = [dict(H=H, he=he_min(H), median_move_pct=round(m * 100, 3), **{vk: dict(ratio=round(m / (2 * vv['side']), 2), possible=bool(m > 2 * vv['side'])) for vk, vv in VENUES.items()}) for H, m in sorted(floor.items())]
    return dict(ok=True, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(now or time.time())), cells=N, t_required=bar, candles=[he_min(t) for t in TFS if bars.get(t) is not None and len(bars[t]) >= 3000],
                venues=summ, floor=fl, wider=sorted(wider, key=lambda x: -x['best_t'])[:15], n_wider=len(wider), all=out,
                rules=dict(q=P['q'], min_n=P['min_n'], hold_days=P['hold_days'], vault_days=P['vault_days']))


# ---------------------------------------------------------------- the cards
NEG = ('נדחה', 'נכשל', 'אין יתרון', 'לא עבר', 'לא עזר', 'לא הוסיף', 'לא שיפר', 'אף כלל לא', 'אף אחד לא')
H_PAT = (('דקה', r'דק(ה|ות)'), ('שעה', r'שע(ה|ות|תי)'), ('יום', r'(יומי|ימים|\bיום\b|נר יום)'), ('שבוע', r'שבוע'), ('חודש', r'חודש'))


def card(src, name, status, result):
    txt = f'{name} {status} {result}'; neg = any(k in f'{status} {result[:80]}' for k in NEG)
    hs = [h for h, p in H_PAT if re.search(p, txt)]; periods = sorted(set(re.findall(r'20[12]\d', txt))); short = bool(re.search(r'שורט|מכיר(ה|ת) בחסר', txt)); costs = bool(re.search(r'עלו(ת|יות)|עמל', txt))
    flags = []
    if neg:
        if len(hs) <= 1: flags.append('נבדק באופק אחד' if hs else 'לא כתוב באיזה אופק נבדק')
        if len(periods) <= 1: flags.append('תקופה אחת' if periods else 'לא כתוב על איזו תקופה')
        if not short: flags.append('רק צד הקנייה')
        if not costs: flags.append('לא כתוב באילו עלויות')
    return dict(src=src, name=name[:140], status=status[:90], negative=neg, horizons=hs, periods=periods, short=short, costs=costs, flags=flags, early=bool(neg and len(flags) >= 4))


def cards(research, fam=None):
    out = []
    for k, v in (research or {}).items():
        if isinstance(v, list):
            for x in v:
                if isinstance(x, dict) and x.get('name'): out.append(card(k, str(x.get('name')), str(x.get('status') or ''), str(x.get('result') or '')))
    for k, f in (fam or {}).items():
        if f.get('test') and f.get('test') != '—': out.append(card('loop', str(f.get('label') or k), 'עבר' if f.get('passed') else 'לא עבר', str(f.get('test'))))
    early = [c for c in out if c['early']]
    return dict(n=len(out), negative=sum(c['negative'] for c in out), early=len(early), reopen=sorted(early, key=lambda c: -len(c['flags']))[:25],
                by_flag={f: sum(f in c['flags'] for c in out) for f in sorted({f for c in out for f in c['flags']})},
                note='הכרטיסים נקראים מהטקסט של כל מחקר. מחקר שלא כתוב בו על מה נבדק מסומן, גם אם בפועל נבדק רחב יותר.')


# ---------------------------------------------------------------- the forecasts, at every horizon
F_H = (1, 4, 24, 72, 168)                                    # hours


def forecasts(rows, price_at, now, small=.003):
    """rows: the daily boards (t, px, rows=[{src, label, lean, group}]). Each lean is graded at every horizon that has passed."""
    by = {}; cases = 0
    for r in rows or []:
        px = {}
        for h in F_H:
            if now < r['t'] + h * 3600: continue
            try: p = price_at(r['t'] + h * 3600)
            except Exception: p = None
            if p: px[h] = float(p) / float(r['px']) - 1
        if not px: continue
        for v in r.get('rows') or []:
            l = float(v.get('lean') or 0)
            if abs(l) < .05: continue
            own = dict(short=24, week=168, long=168).get(v.get('group'), 24); own = own if own in px else None
            if own is None: continue
            b = by.setdefault(v['src'], dict(src=v['src'], label=v.get('label') or v['src'], n=0, right=0, wrong_dir=0, timing_early=0, timing_late=0, too_small=0, by_h={h: [0, 0] for h in F_H})); b['n'] += 1; cases += 1
            sg = 1 if l > 0 else -1
            for h, m in px.items(): b['by_h'][h][0] += 1; b['by_h'][h][1] += int(sg * m > 0)
            m = px[own]
            if sg * m > small: b['right'] += 1
            elif abs(m) <= small: b['too_small'] += 1
            elif any(sg * px[h] > small for h in px if h < own): b['timing_early'] += 1      # it was right sooner than its horizon, and gave it back
            elif any(sg * px[h] > small for h in px if h > own): b['timing_late'] += 1       # it became right after its horizon
            else: b['wrong_dir'] += 1
    out = []
    for b in by.values():
        bh = {he_min(h * 60): (round(100 * k[1] / k[0], 1) if k[0] >= 5 else None) for h, k in b['by_h'].items()}; best = max((h for h in F_H if b['by_h'][h][0] >= 10), key=lambda h: b['by_h'][h][1] / b['by_h'][h][0], default=None)
        out.append(dict({k: b[k] for k in ('src', 'label', 'n', 'right', 'wrong_dir', 'timing_early', 'timing_late', 'too_small')}, right_pct_by_h=bh, best_h=he_min(best * 60) if best else None))
    return dict(cases=cases, parts=sorted(out, key=lambda x: -x['n']), note='"תזמון" = הכיוון היה נכון באופק אחר מזה שהחלק הצהיר עליו. מעט מקרים הם לא ראיה.' if cases < 100 else '"תזמון" = הכיוון היה נכון באופק אחר מזה שהחלק הצהיר עליו.')


class Super:
    def __init__(self, home, log=None, clock=None):
        self.p = f'{home}/state/superaudit.json'; os.makedirs(os.path.dirname(self.p), exist_ok=True); self.log = log or (lambda *a: None); self.clock = clock or time.time
        try: self.st = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.st = {}

    def save(self):
        json.dump(self.st, open(self.p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(self.p + '.tmp', self.p)

    def run(self, bars=None, research=None, fam=None, boards=None, price_at=None, P=None, grid_every_days=7):
        now = self.clock(); day = time.strftime('%Y-%m-%d', time.gmtime(now))
        try: self.st['cards'] = cards(research, fam)
        except Exception as e: self.st['cards'] = dict(error=f'{type(e).__name__}: {e}')
        try: self.st['forecasts'] = forecasts(boards, price_at, now) if price_at else None
        except Exception as e: self.st['forecasts'] = dict(error=f'{type(e).__name__}: {e}')
        if bars and (not self.st.get('grid') or now - self.st.get('grid_t', 0) > grid_every_days * 86400):
            t0 = time.time(); g = grid(bars, P, now); g.pop('all', None); g['secs'] = round(time.time() - t0, 1); self.st['grid'] = g; self.st['grid_t'] = now
        self.st['day'] = day; self.save(); return self.view()

    def view(self): return dict(ok=bool(self.st), **{k: self.st.get(k) for k in ('day', 'cards', 'grid', 'forecasts')})

    def questions(self):
        """for the research that runs by itself: what is worth opening again"""
        g = self.st.get('grid') or {}; q = []
        for x in ((g.get('venues') or {}).get('perp') or {}).get('interesting', [])[:3]: q.append(dict(kind='grid', text='מעניין ולא הוכרע: ' + x['text']))
        for c in ((self.st.get('cards') or {}).get('reopen') or [])[:3]: q.append(dict(kind='card', text='נסגר מוקדם מדי: ' + c['name'] + ' (' + ', '.join(c['flags']) + ')'))
        return q
