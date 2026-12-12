#!/usr/bin/env python3
"""7.8: the list of accounts and each one's own settings (state/accounts.json). 'main' is the account of every earlier version and
always exists. A spot account is another CEX.IO sub-account with its own API key (its own request budget), its own risk dial and caps,
its own confirmation and its own records. A margin account is a CEX.IO margin account (read, then paper, real only behind its own locks).
Keys never go in this file: each account keeps them in secrets/cex_keys_<name>.json (main: secrets/cex_keys.json)."""
import json, os, re, threading, time

KINDS = ('spot', 'margin')
SETTING_KEYS = ('risk_dial', 'max_equity_usd', 'max_order_usd', 'lab_trial_share', 'reprice_minutes', 'use_post_only', 'use_exchange_stop', 'event_guard', 'lab_rules', 'sleeves',
                'leverage', 'allow_2x', 'max_loss_day_pct', 'max_loss_total_pct', 'paper_usd', 'short_share', 'actions', 'action_params')


class Accounts:
    def __init__(self, home):
        self.home = home; self.p = f'{home}/state/accounts.json'; self.lock = threading.Lock(); os.makedirs(f'{home}/state', exist_ok=True)
        try: self.d = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.d = {}
        self.d.setdefault('accounts', [])
        if not any(a['name'] == 'main' for a in self.d['accounts']):
            self.d['accounts'].insert(0, dict(name='main', label='ראשי', kind='spot', created=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), settings={}))
        self._save()

    def _save(self):
        json.dump(self.d, open(self.p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(self.p + '.tmp', self.p)

    def list(self): return [dict(a) for a in self.d['accounts']]

    def get(self, name): return next((dict(a) for a in self.d['accounts'] if a['name'] == name), None)

    def add(self, name, label='', kind='spot'):
        name = (name or '').strip().lower()
        if not re.fullmatch(r'[a-z0-9_]{2,20}', name): return dict(ok=False, error='שם: 2-20 אותיות לטיניות קטנות, ספרות או _')
        if kind not in KINDS: return dict(ok=False, error='סוג לא מוכר')
        with self.lock:
            if any(a['name'] == name for a in self.d['accounts']): return dict(ok=False, error='כבר קיים חשבון בשם הזה')
            if len(self.d['accounts']) >= 8: return dict(ok=False, error='עד 8 חשבונות')
            a = dict(name=name, label=(label or name)[:40], kind=kind, created=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), settings={}); self.d['accounts'].append(a); self._save()
        return dict(ok=True, account=a)

    def remove(self, name):
        if name == 'main': return dict(ok=False, error='החשבון הראשי לא נמחק')
        with self.lock:
            n0 = len(self.d['accounts']); self.d['accounts'] = [a for a in self.d['accounts'] if a['name'] != name]
            if len(self.d['accounts']) == n0: return dict(ok=False, error='אין חשבון כזה')
            self._save()
        return dict(ok=True, note='הרשומות והמפתחות של החשבון נשארו בתיקייה (state, secrets) ולא נמחקו')

    def settings(self, name): return dict((self.get(name) or {}).get('settings') or {})

    def save_settings(self, name, s):
        with self.lock:
            for a in self.d['accounts']:
                if a['name'] == name:
                    a['settings'] = {k: v for k, v in {**(a.get('settings') or {}), **{k: v for k, v in (s or {}).items() if k in SETTING_KEYS}}.items()}; self._save(); return dict(ok=True)
        return dict(ok=False, error='אין חשבון כזה')
