"""8.2: the analyst. Two parts.

1. Built in, always on, no outside service: it explains every change of the real account (money in or out, the price of the BTC it held,
   and what the trading itself added or cost, fees included), ranks every family of the closed loop over 7 and 28 days and says which one
   would have been better and by how much, grades each decision of the bot by what the price did in the 24 hours after it, and reads the
   honesty of the forecasts from the prediction ledger (declared vs happened).

2. Optional: an AI model (Claude, through Anthropic's API, with the user's own key in secrets/anthropic_key.json) reads the same summary
   once a day or on request, and writes a review and new hypotheses. The page shows exactly what would be sent before anything is sent;
   keys, balances of other accounts and the user's identity are never in it. A hypothesis goes to a queue "to be pre-registered and tested":
   it never changes a rule, a setting or an order. The research round decides, with a test written before its result."""
import json, os, time, threading, urllib.request, re
import numpy as np, pandas as pd

API = 'https://api.anthropic.com/v1/messages'
DEF_MODEL = 'claude-sonnet-5-5'
SYSTEM = ('אתה אנליסט של בוט מסחר בביטקוין. קיבלת סיכום מספרי של החשבון, של כל המשפחות בצל, של ההחלטות ושל דיוק התחזיות. '
          'כתוב בעברית: (1) מה קרה ולמה, לפי המספרים בלבד; (2) מה היה עובד טוב יותר ולמה, בלי להמציא מספרים; (3) עד 5 השערות חדשות לבדיקה, '
          'כל אחת עם כלל מדויק שאפשר לבדוק על ההיסטוריה, למה היא עשויה לעבוד, ואיך לפסול אותה. אל תמליץ להגדיל סיכון ואל תבטיח רווח. '
          'החזר JSON בלבד: {"review": "...", "better": "...", "hypotheses": [{"name": "...", "rule": "...", "why": "...", "test": "..."}]}')


def _rows(path):
    try: return pd.read_csv(path)
    except Exception: return None


def attribution(eq_path, flows, fills=None, now=None, windows=(1, 7, 30)):
    """Splits the change of the real account's value over each window into: money in/out, the price effect on the BTC held at the start,
    and the rest (what the trading added or cost: rebalancing, harvest lots, fees). fills: [{t (epoch s), fee}]."""
    E = _rows(eq_path)
    if E is None or not len(E): return None
    E['ts'] = pd.to_datetime(E.t, utc=True, errors='coerce'); E = E.dropna(subset=['ts']); E = E[E.equity > 0]
    if len(E) < 2: return None
    now = pd.Timestamp(now, unit='s', tz='UTC') if now else E.ts.iloc[-1]; out = {}
    for w in windows:
        a = E[E.ts >= now - pd.Timedelta(days=w)]
        if len(a) < 2: continue
        r0, r1 = a.iloc[0], a.iloc[-1]; t0, t1 = r0.ts.timestamp(), r1.ts.timestamp()
        fl = sum(float(f.get('usd') or 0) for f in (flows or []) if t0 < float(f.get('t') or 0) <= t1)
        fee = sum(float(f.get('fee') or 0) for f in (fills or []) if t0 < float(f.get('t') or 0) <= t1)
        dE = float(r1.equity - r0.equity); pe = float(r0.btc) * float(r1.price - r0.price); rest = dE - fl - pe
        out[f'{w}d'] = dict(start=round(float(r0.equity), 2), end=round(float(r1.equity), 2), change=round(dE, 2), flows=round(fl, 2), price_effect_usd=round(pe, 2),
                            trading=round(rest, 2), fees=round(fee, 4), **({f'{k}_pct': round(x / float(r0.equity) * 100, 2) for k, x in (('change', dE), ('flows', fl), ('price_effect', pe), ('trading', rest))} if r0.equity else {}), btc_share_start_pct=round(float(r0.btc) * float(r0.price) / float(r0.equity) * 100, 1) if r0.equity else None,
                            price_change_pct=round((float(r1.price) / float(r0.price) - 1) * 100, 2) if r0.price else None,
                            main_cause=max((('הפקדה או משיכה', abs(fl)), ('מחיר הביטקוין שהוחזק', abs(pe)), ('המסחר עצמו (כולל עמלות)', abs(rest))), key=lambda x: x[1])[0])
    return out


def rank(families, key='m28'):
    """Families of the loop ranked by their return over the window; the gap of the real account from the best."""
    rows = [dict(key=f['key'], label=f['label'], ret=(f.get(key) or {}).get('ret_pct'), dd=(f.get(key) or {}).get('dd_pct'), verdict=f.get('verdict'))
            for f in families if (f.get(key) or {}).get('ret_pct') is not None]
    rows.sort(key=lambda r: -r['ret'])
    real = next((r for r in rows if r['key'] == 'real'), None); best = rows[0] if rows else None
    gap = None if not (real and best) else round(best['ret'] - real['ret'], 2)
    return dict(rows=rows, best=best, real=real, gap_pts=gap,
                text=None if gap is None else (f"הכי טוב ב-{key[1:]} ימים: {best['label']} ({best['ret']:+.2f}%). החשבון האמיתי: {real['ret']:+.2f}%, פער {gap:.2f} נקודות."
                                               if best['key'] != 'real' else 'החשבון האמיתי היה הטוב ביותר בחלון הזה.'))


def grade_decisions(events, px_at, horizon_h=24):
    """Each buy/sell decision of the real account, and the price move in the next 24 hours: a buy is 'in favour' when the price rose,
    a sell when it fell. px_at(epoch) -> price or None."""
    out = []
    for e in events or []:
        txt = str(e.get('text') or ''); kind = e.get('kind'); t = e.get('t')
        side = 'buy' if ('קנייה' in txt or 'נקנתה' in txt) else ('sell' if ('מכירה' in txt or 'נמכרה' in txt) else None)
        if side is None or kind not in ('core', 'harvest', 'fill', 'order') or not t: continue
        p0 = px_at(float(t)); p1 = px_at(float(t) + horizon_h * 3600)
        if not p0 or not p1: continue
        mv = p1 / p0 - 1; out.append(dict(t=e.get('when') or t, kind=kind, side=side, move_pct=round(mv * 100, 2), favour=bool(mv > 0 if side == 'buy' else mv < 0), text=txt[:120]))
    n = len(out); fav = sum(1 for x in out if x['favour'])
    return dict(n=n, favour=fav, favour_pct=None if not n else round(fav / n * 100, 1), rows=out[-40:][::-1],
                note='החלטה "בעד" אם המחיר זז לטובתה ב-24 השעות שאחריה. 50% הוא מה שמטבע היה נותן.')


class Analyst:
    def __init__(self, home, log=None, clock=time.time, opener=None):
        self.home = home; self.path = f'{home}/state/analyst.json'; self.key_path = f'{home}/secrets/anthropic_key.json'
        self.log = log or (lambda *a: None); self.clock = clock; self.lock = threading.Lock(); self.opener = opener or urllib.request.urlopen
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('reviews', []), ('hypotheses', []), ('calls', {}), ('cfg', dict(on=False, model=DEF_MODEL, max_calls_day=2, hour=7)), ('last', None)):
            self.st.setdefault(k, v)

    def save(self):
        s = json.dumps(self.st, ensure_ascii=False, default=str); open(self.path + '.tmp', 'w', encoding='utf-8').write(s); os.replace(self.path + '.tmp', self.path)

    def has_key(self):
        try: return bool((json.load(open(self.key_path, encoding='utf-8')).get('key') or '').strip())
        except Exception: return False

    def save_key(self, key):
        key = (key or '').strip()
        if not re.fullmatch(r'sk-ant-[A-Za-z0-9_\-]{20,}', key): return dict(ok=False, error='מפתח לא תקין (מתחיל ב-sk-ant-)')
        os.makedirs(os.path.dirname(self.key_path), exist_ok=True); json.dump(dict(key=key), open(self.key_path, 'w', encoding='utf-8'))
        return dict(ok=True, key='…' + key[-4:])

    def set_cfg(self, on=None, model=None, max_calls_day=None, hour=None):
        c = self.st['cfg']
        if on is not None: c['on'] = bool(on)
        if model: c['model'] = str(model)[:60]
        if max_calls_day is not None: c['max_calls_day'] = max(0, min(10, int(max_calls_day)))
        if hour is not None: c['hour'] = max(0, min(23, int(hour)))
        self.save(); return dict(ok=True, cfg=c)

    @staticmethod
    def digest(attrib, ranks, grades, honesty, verdicts, research, plan):
        """What the AI model reads. Numbers only: no keys, no account ids, no e-mail, no other balances."""
        def slim(v):
            return {k: v[k] for k in ('label', 'verdict', 'why', 'vs_bench_pts', 'm7', 'm28') if k in v}
        return dict(asof=time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), real_account_change=attrib, families_28d=(ranks or {}).get('rows'),
                    best_vs_real=(ranks or {}).get('text'), decisions_24h=dict(n=(grades or {}).get('n'), favour_pct=(grades or {}).get('favour_pct')),
                    forecast_honesty=honesty, verdicts={k: slim(v) for k, v in (verdicts or {}).items()}, research_verdicts=research, current_plan=plan,
                    costs=dict(spot_fee_per_side_pct=.25, margin_open_close_pct=.1, margin_rollover_day_pct=.12))

    def ask(self, digest, force=False):
        """One review by the AI model. Needs the key, the switch on (or force from the page) and the daily cap."""
        c = self.st['cfg']; day = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        if not self.has_key(): return dict(ok=False, error='אין מפתח של Anthropic (secrets/anthropic_key.json)')
        if not (c.get('on') or force): return dict(ok=False, error='האנליסט החיצוני כבוי')
        if self.st['calls'].get(day, 0) >= int(c.get('max_calls_day', 2)): return dict(ok=False, error=f"הגעת למכסה היומית ({c.get('max_calls_day')} קריאות)")
        key = json.load(open(self.key_path, encoding='utf-8'))['key']
        body = json.dumps(dict(model=c.get('model') or DEF_MODEL, max_tokens=2500, system=SYSTEM,
                               messages=[dict(role='user', content='הסיכום של היום (JSON):\n' + json.dumps(digest, ensure_ascii=False, default=str))])).encode('utf-8')
        req = urllib.request.Request(API, data=body, method='POST', headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
        self.st['calls'][day] = self.st['calls'].get(day, 0) + 1; self.st['calls'] = dict(list(self.st['calls'].items())[-14:])
        try:
            r = self.opener(req, timeout=90); j = json.loads(r.read().decode('utf-8'))
        except Exception as e:
            msg = str(e); msg = msg.replace(key, '***') if key else msg
            self.st['last'] = dict(t=self.clock(), ok=False, error=msg[:200]); self.save(); return dict(ok=False, error=f'הקריאה נכשלה: {msg[:200]}')
        txt = ''.join(b.get('text', '') for b in (j.get('content') or []) if isinstance(b, dict))
        m = re.search(r'\{.*\}', txt, re.S); parsed = None
        try: parsed = json.loads(m.group(0)) if m else None
        except Exception: parsed = None
        rv = dict(t=self.clock(), when=time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())), model=j.get('model'), review=(parsed or {}).get('review') or txt[:4000],
                  better=(parsed or {}).get('better'), usage=j.get('usage'))
        hy = []
        for h in ((parsed or {}).get('hypotheses') or [])[:5]:
            if not isinstance(h, dict) or not h.get('rule'): continue
            hy.append(dict(id=f"h{int(self.clock())}{len(hy)}", t=rv['when'], name=str(h.get('name') or '')[:120], rule=str(h['rule'])[:600], why=str(h.get('why') or '')[:600],
                           test=str(h.get('test') or '')[:600], status='ממתין לרישום מראש ולבדיקה', source='AI'))
        with self.lock:
            self.st['reviews'].append(rv); self.st['reviews'] = self.st['reviews'][-60:]; self.st['hypotheses'] = (self.st['hypotheses'] + hy)[-200:]
            self.st['last'] = dict(t=self.clock(), ok=True); self.save()
        return dict(ok=True, review=rv, hypotheses=hy)

    def add_hypothesis(self, name, rule, why='', test='', source='בוט'):
        h = dict(id=f"h{int(self.clock())}{len(self.st['hypotheses'])}", t=time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())), name=name[:120], rule=rule[:600],
                 why=why[:600], test=test[:600], status='ממתין לרישום מראש ולבדיקה', source=source)
        if any(x['rule'] == h['rule'] for x in self.st['hypotheses']): return None
        self.st['hypotheses'].append(h); self.save(); return h

    def due(self):
        c = self.st['cfg']; lt = time.localtime(self.clock()); day = time.strftime('%Y-%m-%d', time.gmtime(self.clock()))
        return bool(c.get('on') and self.has_key() and lt.tm_hour == int(c.get('hour', 7)) and self.st['calls'].get(day, 0) == 0)

    def view(self):
        return dict(cfg=self.st['cfg'], has_key=self.has_key(), reviews=self.st['reviews'][-10:][::-1], hypotheses=self.st['hypotheses'][-60:][::-1], last=self.st['last'],
                    calls_today=self.st['calls'].get(time.strftime('%Y-%m-%d', time.gmtime(self.clock())), 0), api=API)
