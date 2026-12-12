#!/usr/bin/env python3
"""9.9.22: a language model as a source of ideas, never of decisions. Once a week (and only with the user's own Anthropic key) the
model is shown the arena's vocabulary and what the arena has learned, and is asked for new accounts in that vocabulary. Every answer
is checked field by field against the arena's own grid: an account with an unknown part is dropped. What is left enters the arena as
ordinary new accounts and meets the same judge as every other; each one raises the bar like any other try.
The model does not see prices of the future, sends no orders and changes no setting. Without a key this module does nothing."""
import json, os, re, time, urllib.request

API = 'https://api.anthropic.com/v1/messages'; MODEL = 'claude-sonnet-5-5'
SYSTEM = ('You propose trading-rule candidates for a paper-trading research arena on hourly bitcoin candles. Answer with JSON only: '
          '{"accounts":[{"entry":..., "n":..., "th":..., "filt":..., "exit":..., "hold":..., "short":..., "why":"one short sentence"}]}. '
          'Use only the allowed values given by the user. Propose combinations that differ from the ones already tried. At most 12 accounts.')


def validate(items, grid):
    """keep only accounts whose every field is one of the arena's own values"""
    ok = []; bad = 0; seen = set()
    for x in items or []:
        try:
            p = {k: x[k] for k in grid}
            for k, allowed in grid.items():
                v = p[k]; v = type(allowed[0])(v)
                if v not in allowed: raise ValueError(k)
                p[k] = v
            key = json.dumps(p, sort_keys=True)
            if key in seen: continue
            seen.add(key); ok.append(dict(kind='compose', p=p, why=str(x.get('why') or '')[:160]))
        except Exception: bad += 1
    return ok[:12], bad


class Ideas:
    def __init__(self, home, opener=None, clock=time.time, log=None):
        self.home = home; self.p = f'{home}/state/ideas.json'; self.key_path = f'{home}/secrets/anthropic_key.json'; self.clock = clock; self.log = log or (lambda *a: None)
        self.opener = opener or (lambda req, timeout=90: urllib.request.urlopen(req, timeout=timeout))
        try: self.st = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('rounds', []); self.st.setdefault('pending', [])

    def save(self):
        os.makedirs(os.path.dirname(self.p), exist_ok=True); json.dump(self.st, open(self.p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(self.p + '.tmp', self.p)

    def has_key(self): return os.path.exists(self.key_path)

    def due(self, every_days=7): return self.has_key() and self.clock() - float(self.st.get('last_t') or 0) >= every_days * 86400

    def ask(self, grid, context, model=None):
        if not self.has_key(): return dict(ok=False, error='אין מפתח של Anthropic (secrets/anthropic_key.json)')
        key = json.load(open(self.key_path, encoding='utf-8'))['key']; self.st['last_t'] = self.clock(); self.save()
        user = 'Allowed values:\n' + json.dumps({k: list(v) for k, v in grid.items()}) + '\nWhat the arena knows now:\n' + json.dumps(context, ensure_ascii=False, default=str)[:6000]
        body = json.dumps(dict(model=model or MODEL, max_tokens=2000, system=SYSTEM, messages=[dict(role='user', content=user)])).encode('utf-8')
        req = urllib.request.Request(API, data=body, method='POST', headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
        try: j = json.loads(self.opener(req, timeout=90).read().decode('utf-8'))
        except Exception as e:
            msg = str(e).replace(key, '***')[:200]; self.st['rounds'] = (self.st['rounds'] + [dict(t=self.clock(), ok=False, error=msg)])[-30:]; self.save(); return dict(ok=False, error=msg)
        txt = ''.join(b.get('text', '') for b in (j.get('content') or []) if isinstance(b, dict)); m = re.search(r'\{.*\}', txt, re.S)
        try: items = (json.loads(m.group(0)) if m else {}).get('accounts') or []
        except Exception: items = []
        ok, bad = validate(items, grid); self.st['pending'] = (self.st['pending'] + ok)[-24:]
        self.st['rounds'] = (self.st['rounds'] + [dict(t=self.clock(), when=time.strftime('%Y-%m-%d', time.gmtime(self.clock())), ok=True, proposed=len(items), kept=len(ok), dropped=bad, why=[x['why'] for x in ok][:6])])[-30:]
        self.save(); return dict(ok=True, kept=len(ok), dropped=bad)

    def take(self):
        """the accepted accounts, handed to the arena once"""
        out = self.st['pending']; self.st['pending'] = []; self.st['handed'] = int(self.st.get('handed') or 0) + len(out); self.save(); return out

    def view(self):
        return dict(has_key=self.has_key(), rounds=self.st['rounds'][-6:][::-1], pending=len(self.st['pending']), handed=int(self.st.get('handed') or 0),
                    note='המודל מציע חשבונות לזירה, לא החלטות. כל הצעה נבדקת מול הרשימות של הזירה ועוברת את אותו שופט.' if self.has_key() else 'כבוי: אין מפתח של Anthropic. בלי מפתח המודול לא עושה כלום.')
