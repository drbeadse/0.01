#!/usr/bin/env python3
"""Checks the paper fill assumptions against the live trade tape and order book.
The bot fills a limit order on closed 5-minute bars when the low trades 5 bp through the level. Here each level is also followed trade by trade:
how much volume really traded beyond it, and would a resting order of our size plausibly have been filled.
Many shadow levels are followed, so a sample builds up in weeks rather than years. Market orders are compared with walking the real book."""
import json, os, threading, time
import numpy as np

EPS = .0005; SIZES = (1000., 10000., 50000.)


class FillAudit:
    def __init__(self, home, slip=.0005):
        self.home = home; self.slip = slip; self.L = threading.Lock(); self.levels = {}; self.done = []; self.cost = []; self.bids = []; self.asks = []; self.last_cost = 0
        self.f = f'{home}/state/fill_audit.json'
        try:
            o = json.load(open(self.f, encoding='utf-8')); self.done = o.get('done', [])[-3000:]; self.cost = o.get('cost', [])[-3000:]
        except Exception:
            pass

    def set_levels(self, items, now):
        """items: dicts with key, price, usd, expires (unix). A level keeps its counters while it stays listed."""
        with self.L:
            for it in items:
                if it['key'] not in self.levels and it['price'] > 0 and it['expires'] > now:
                    self.levels[it['key']] = dict(it, touched=0., beyond=0., n_beyond=0, first=None, low=None, bar_fill=False, t_set=now)

    def on_trade(self, p, a):
        with self.L:
            for x in self.levels.values():
                if p <= x['price']:
                    x['touched'] += a
                    if x['first'] is None: x['first'] = time.time()
                    if p < x['price'] * (1 - EPS): x['beyond'] += a; x['n_beyond'] += 1
                    x['low'] = p if x['low'] is None else min(x['low'], p)

    def on_bar(self, low, now):
        """A closed bar: apply the same rule as the backtest, then close levels that were filled or expired."""
        with self.L:
            for k, x in list(self.levels.items()):
                if x['t_set'] >= now - 60: continue            # placed this bar: may fill only from the next one
                if low < x['price'] * (1 - EPS) and not x['bar_fill']: x['bar_fill'] = True
                if x['bar_fill'] or now >= x['expires']:
                    qty = x['usd'] / x['price']; self.done.append(dict(key=k, kind=x.get('kind'), price=round(x['price'], 2), expired=not x['bar_fill'], bar_fill=x['bar_fill'], beyond_btc=round(x['beyond'], 5), touched_btc=round(x['touched'], 5), trades=x['n_beyond'], qty=round(qty, 6), tick_fill=bool(x['beyond'] >= qty), t=now)); self.done = self.done[-3000:]; del self.levels[k]

    def on_book(self, bids, asks):
        try:
            b = [(float(x[0]), float(x[1])) for x in bids[:100]]; a = [(float(x[0]), float(x[1])) for x in asks[:100]]
        except Exception:
            return
        now = time.time()
        if not b or not a or now - self.last_cost < 300: return
        self.last_cost = now; mid = (b[0][0] + a[0][0]) / 2; row = dict(t=now, spread_bp=round((a[0][0] - b[0][0]) / mid * 1e4, 3))
        for usd in SIZES:
            for side, book in (('buy', a), ('sell', b)):
                left = usd; paid = 0.; got = 0.
                for px, q in book:
                    v = min(left, px * q); paid += v; got += v / px; left -= v
                    if left <= 0: break
                row[f'{side}_{int(usd)}'] = None if left > 0 else round(abs(paid / got / mid - 1) * 1e4, 3)
        with self.L: self.cost.append(row); self.cost = self.cost[-3000:]

    def save(self):
        try:
            with self.L: o = dict(done=self.done, cost=self.cost)
            tmp = self.f + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(o, f)
            os.replace(tmp, self.f)
        except Exception:
            pass

    def summary(self):
        with self.L: d = list(self.done); c = list(self.cost); act = len(self.levels)
        fi = [x for x in d if x['bar_fill']]; ag = sum(1 for x in fi if x['tick_fill']); exp = [x for x in d if x['expired']]; missed = sum(1 for x in exp if x['beyond_btc'] > 0)
        o = dict(active=act, filled=len(fi), expired=len(exp), agree_pct=None if not fi else round(ag / len(fi) * 100, 1), bar_only=len(fi) - ag, tick_only=missed, median_beyond_btc=None if not fi else round(float(np.median([x['beyond_btc'] for x in fi])), 4), need=200, verdict=None, cost={})
        if len(fi) >= 200: o['verdict'] = 'הנחת המילוי מחזיקה' if o['agree_pct'] >= 90 else ('הנחת המילוי אופטימית מדי: צריך להעלות את סף המעבר' if o['agree_pct'] < 75 else 'הנחת המילוי סבירה, עם סטייה')
        if c:
            for usd in SIZES:
                v = [x[f'{s}_{int(usd)}'] for x in c for s in ('buy', 'sell') if x.get(f'{s}_{int(usd)}') is not None]
                o['cost'][str(int(usd))] = None if not v else round(float(np.median(v)), 2)
            o['spread_bp'] = round(float(np.median([x['spread_bp'] for x in c])), 2); o['samples'] = len(c); o['assumed_bp'] = round(self.slip * 1e4, 1)
        return o
