"""9.9.6: the scenario engine in the running bot.

  shadow   before every core move and every range buy of a real account, the planner builds its plan (three scenarios, every action
           compared on the same paths, the choice, the reason, when it decides again) next to what the existing rule does, and writes
           both to data/scen/decisions.jsonl. It changes no order: the real money keeps the existing rules until the planner passes its
           pre-registered test (C13) and a live paper run, and you type its phrase (not in this version).
  paper    the live paper run: the existing rules (V1) and the planner with the new forecast (V4c: planner-3, the default) side by side on the live minutes, in the
           simulator (latency, partial fills, the cancel race), each from 1,000$ on the day it starts, with V7's signals of each day.
           Kept in data/scen/paper.pkl, so it goes on after a restart.
  view     what the page "תרחישים" shows: the market and the data quality, the three scenarios now for 4 and 24 hours (F1 and F0 beside),
           the last decisions, the paper run, and the research result.
Nothing here can stop or slow the real executor: every call is in try/except, the shadow runs in its own thread."""
import json, math, os, pickle, threading, time, traceback
import numpy as np
import scenpaths as SPX
import scensim as SSM
import scen as SC
import scenrun as RUN

PAPER_DAYS = 12                                        # the minutes the paper simulator keeps (it only needs the candles still to come)
BARS_DAYS = 800                                        # the forecasts read at most 730 days of past windows and 30 days of volatility


class Live:
    def __init__(self, home, cfg=None, log=None):
        self.home = home; self.cfg = dict(cfg or {}); self.dir = os.path.join(home, 'data', 'scen'); os.makedirs(self.dir, exist_ok=True)
        self.log = log or (lambda *a: None); self.P = SC.Planner(dict(paths=int(self.cfg.get('paths') or 500), risk=self.cfg.get('risk') or {}))
        self.J = SC.Journal(os.path.join(self.dir, 'decisions.jsonl')); self.bars = None; self.bars_key = None; self.lock = threading.Lock(); self.busy = False
        self.paper = None; self.now_view = None; self.err = None; self.m = None
        if self.cfg.get('paper', True):
            try: self.paper = Paper(self)
            except Exception: self.err = traceback.format_exc()[-400:]; self.log('scenario paper', self.err)

    # ------------------------------------------------------------ the 5-minute bars the forecasts read, from the engine's minutes
    def update_bars(self, m):
        """m: the engine's minute frame (UTC minutes, columns open/high/low/close). Rebuilt when a new minute came."""
        try:
            k = (len(m), str(m.index[-1]))
            if k == self.bars_key: return self.bars
            w = m.iloc[-BARS_DAYS * 1440:]                                 # only what the forecasts read (memory: the whole history cost ~350 MB a bar)
            t = w.index.as_unit('s').asi8.astype(np.int64)                 # seconds whatever the unit of the index (pandas 3: often microseconds)
            B = SPX.Bars.from_minutes(t, w['open'].to_numpy(float), w['high'].to_numpy(float), w['low'].to_numpy(float), w['close'].to_numpy(float))
            self.bars, self.bars_key, self.m = B, k, m; return B
        except Exception: self.err = traceback.format_exc()[-400:]; return self.bars

    # ------------------------------------------------------------ the shadow planner of a real account
    def shadow(self, bot, kind, ctx):
        """Called by livebot before the existing rule sends a core or range-buy order. Runs in its own thread; writes one record."""
        if not self.cfg.get('shadow', True) or self.bars is None: return
        st = self._state_of(bot); q = dict(getattr(bot, 'last_quote', None) or {})
        if not q.get('mid'): return
        def run():
            try:
                fm, ft = (bot.st.get('fees') or [.0025, .0025])[:2]; fill = SSM.presets(float(fm), float(ft))['base']
                t = float(bot.clock()); i0 = self.bars.idx_at(t)
                c = dict(t=t, bars=self.bars, i0=i0, quote=dict(bid=float(q.get('bid') or q['mid']), ask=float(q.get('ask') or q['mid']), mid=float(q['mid'])), state=st, fill=fill,
                         model=self.cfg.get('model') or 'F1'); c.update(ctx)
                rec = self.P.decide(kind, c); rec['account'] = getattr(bot, 'name', 'main'); rec['mode'] = bot.st.get('mode')
                rec['existing'] = dict(name='chase' if kind == 'core' else 'v7', he='הכלל הקיים: ' + ('מרדף ללימיט במחיר הטוב, מיידי אחרי 4 שעות' if kind == 'core' else 'קניית הטווח של V7 כמו שהיא'))
                rec['shadow'] = True; rec['agrees'] = rec['decision']['name'] == rec['existing']['name']
                with self.lock: self.J.add(rec)
            except Exception: self.err = traceback.format_exc()[-400:]; self.log('scenario shadow', self.err)
        threading.Thread(target=run, daemon=True, name='scen_shadow').start()

    def _state_of(self, bot):
        b = getattr(bot, 'last_bal', None) or {}; q = getattr(bot, 'last_quote', None) or {}; px = float(q.get('mid') or 0.)
        usd = float((b.get('USD') or {}).get('total', 0.)); btc = float((b.get('BTC') or {}).get('total', 0.))
        orders = [dict(side=r.get('side'), open=max(float(r.get('qty') or 0.) - float(r.get('filled') or 0.), 0.), price=float(r.get('price') or px or 0.), role=r.get('sleeve'), status=r.get('status'))
                  for r in (bot.st.get('orders') or {}).values() if not r.get('final')]
        sl = dict(core=float((bot.st.get('core') or {}).get('btc') or 0.), bid=float((bot.st.get('bid') or {}).get('lot') or 0.))
        return SC.State(usd, btc, px or 1., sl, orders=orders)

    # ------------------------------------------------------------ every bar of the engine
    def on_bar(self, m, signals=None):
        self.update_bars(m)
        if self.busy: return
        self.busy = True
        def run():
            try:
                self.now_view = self._now()
                if self.paper is not None:
                    with self.paper.lock: self.paper.step(m, signals)
            except Exception: self.err = traceback.format_exc()[-400:]; self.log('scenario engine', self.err)
            finally: self.busy = False
        try: threading.Thread(target=run, daemon=True, name='scen_bar').start()
        except Exception: self.busy = False

    def _now(self):
        """The three scenarios now, for 4 and 24 hours, by both models (display; the same thresholds for both)."""
        B = self.bars
        if B is None or not len(B): return None
        i0 = len(B) - 1; t = time.time(); qu = SPX.quality(B, i0, now=t)
        qu['safe_mode'] = any(f.get('k') in tuple(self.P.cfg['safe_flags']) for f in qu.get('flags') or [])    # as the planner decides (R4: flat minutes are a warning)
        out = dict(t=int(t), price=float(B.c[i0]), quality=qu, horizons={})
        for n, nm in ((48, '4 שעות'), (288, '24 שעות')):
            row = {}
            for mdl in ('F1', 'F0'):
                try:
                    ps = SPX.make(mdl, B, i0, n, N=500, now=t); sm = SPX.summarize(ps); sm['digest'] = ps.digest(B); row[mdl] = sm
                except Exception as e: row[mdl] = dict(no_prob=True, why=f'{type(e).__name__}')
            out['horizons'][nm] = row
        return out

    def view(self):
        rec = self.J.read(60)
        pv = None
        if self.paper is not None:
            with self.paper.lock: pv = self.paper.view()
        return dict(ok=True, version=SC.VERSION, now=self.now_view, decisions=rec[::-1], paper=pv, error=self.err,
                    research=_research(self.home), cfg=dict(shadow=self.cfg.get('shadow', True), paper=self.cfg.get('paper', True), model=self.cfg.get('model') or 'F1',
                                                          risk=self.P.cfg['risk'], enforce=False))


def _research(home):
    p = os.path.join(home, 'app', 'scen_research.json')
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None


class Paper:
    """V1 and V4 on the live minutes, each in its own simulator, from 1,000$ on the day it starts."""

    def __init__(self, live):
        self.L = live; self.path = os.path.join(live.dir, 'paper.pkl'); self.R = {}; self.started = None; self.seen = dict(day=None, bid=None); self.lock = threading.Lock()
        if os.path.exists(self.path):
            try:
                d = pickle.load(open(self.path, 'rb')); self.R = d['R']; self.started = d['started']; self.seen = d.get('seen') or self.seen
            except Exception: self.R = {}; live.log('scenario paper: the saved state could not be read; a new run starts', traceback.format_exc()[-200:])

    def _arrays(self, m):
        w = m.iloc[-PAPER_DAYS * 1440:]; t = w.index.as_unit('s').asi8.astype(np.int64)
        return t, w['open'].to_numpy(float), w['high'].to_numpy(float), w['low'].to_numpy(float), w['close'].to_numpy(float)

    def _attach(self, sim, arr):
        t, o, h, l, c = arr; sim.t, sim.o, sim.h, sim.l, sim.c = t, o, h, l, c
        sim.j = int(np.searchsorted(t, int(sim.now), side='left'))

    def step(self, m, sig):
        arr = self._arrays(m); last = float(arr[0][-1])                   # the open time of the last minute; it is complete at last + 60
        if not self.R:
            self.started = last + 60
            for v in ('V1', 'V4c'):                              # V4c = planner-3 with F1, the default of the bot (C13: V4 is planner-1)
                fill = SSM.presets()['base']; sim = SSM.Sim(*arr, 60, fill, cash=1000., start=last + 60)
                r = RUN.Runner(v, sim, dict(core=[], bids=[]), self.L.bars, planner=self.L.P if v == 'V4c' else None, model='F1' if v == 'V4c' else None)
                if v == 'V4c': r.at(last + 60 + 3 * 3600, 'range')
                self.R[v] = r
        for v, r in self.R.items():
            self._attach(r.sim, arr); r.B = self.L.bars
            if v == 'V4c': r.P = self.L.P; r.cfg = self.L.P.cfg                     # the settings of now, also after a restart with a changed config
        sig = sig or {}
        if sig.get('day') and sig['day'] != self.seen.get('day') and sig.get('target') is not None:
            self.seen['day'] = sig['day']
            for r in self.R.values(): r.at(max(r.sim.now, float(sig.get('t') or r.sim.now)), 'core', target=float(sig['target']), day=sig['day'])
        b = sig.get('bid')
        if b and b.get('key') and b['key'] != self.seen.get('bid'):
            self.seen['bid'] = b['key']
            for r in self.R.values(): r.at(max(r.sim.now, float(b.get('t') or r.sim.now)) + 1, 'bid', level=float(b['level']), frac=float(b['frac']), hold_days=int(b['hold_days']),
                                           w_ts=float(b.get('w_ts') or b.get('t') or r.sim.now))
        for r in self.R.values():
            d0 = (int(r.sim.now) // 86400 + 1) * 86400
            if not any(k == 'mark' for _, _, k, _ in r.q) and d0 < last + 86400: r.at(d0, 'mark')
            r.advance(last + 60)
        self.save()

    def save(self):
        keep = {}
        for v, r in self.R.items():
            s = r.sim; keep[v] = (s.t, s.o, s.h, s.l, s.c, r.B, r.P, r.J); s.t = s.o = s.h = s.l = s.c = np.zeros(0); r.B = None; r.P = None; r.J = None
        try:
            with open(self.path + '.tmp', 'wb') as f: pickle.dump(dict(R=self.R, started=self.started, seen=self.seen), f)
            os.replace(self.path + '.tmp', self.path)
        finally:
            for v, r in self.R.items():
                s = r.sim; s.t, s.o, s.h, s.l, s.c, r.B, r.P, r.J = keep[v]

    def view(self):
        out = dict(started=self.started, versions={})
        for v, r in self.R.items():
            s = r.sim; q = s.quote() if len(s.t) else dict(mid=None)
            out['versions'][v] = dict(value=round(s.value(), 2) if len(s.t) else None, cash=round(s.cash, 2), btc=round(s.btc, 8), by_sleeve={k: round(x, 8) for k, x in s.sleeve.items()},
                                      trades=len(s.trades), fees=round(s.fees, 4), flags=dict(s.flags), open_orders=[o.view() for o in s.book.live()][:20],
                                      last_trades=[dict(t=int(x['t']), side=x['side'], qty=round(x['qty'], 8), px=round(x['px'], 2), role=x['role']) for x in s.trades[-12:]][::-1],
                                      daily=[(int(t), round(x, 2)) for t, x in r.daily[-90:]], decisions=r.stats)
        return out
