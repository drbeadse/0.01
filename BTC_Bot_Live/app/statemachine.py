"""9.9.3 batch C5 (adaptive-intelligence report, proposal C): the operational market state. From data the engine already has on every
bar it names one state, plus the UTC hour and weekday:

  data_degraded  the bar's data-quality record is blocked (clock, stale candles), the live stream is down, or no live trade for price_age_s (120 s)
  dislocated     CEX.IO's price (an account's last quote) is more than dislocation_pct (1%) away from Bitstamp's
  crash          the last 1-hour or 4-hour move is below R53's crash_pit (1%) level (surprise.py), or the move of the last 4 hours is below
                 -crash_pct (6%); it stays at least hold_min (60) minutes
  turbulent      R53's hourly volatility is in the top turbulent_pct (80%) of its last 365 days, or a move is outside R53's 2.5%-97.5%
  calm           the volatility is in the bottom calm_pct (20%) and nothing is extreme
  normal         everything else
The first that applies wins, in this order.

Record only by default (state.enforce false, for at least two weeks): the state goes into every plan as plan['state'] with enforce=false,
into the decision record, state/market_state.json and, on every change and once an hour, state/market_state_log.jsonl. The page shows
since when it records and how long each state lasted.
When enforced it changes only HOW the executor trades, never WHAT it targets (exec, per state, config.json state.exec):
  slice              each order of a non-urgent chase is at most this share of the chase (the rest follows after it fills)
  reprice_minutes    the re-price interval of a resting chase order
  max_cash_share     a new buy uses at most this share of the free cash (crash and dislocated: no new order of all the cash;
                     data_degraded: 0, no new entries until the data is good again)
slice and reprice_minutes apply to every non-urgent chase (also a core sell, which then goes in smaller pieces); urgent exits (a stop,
the emergency sale), the swing's target and stop orders and max_cash_share's limit on sells do not exist: nothing is ever held back
from selling. The core's target, the range buy's level and every other target stay as they are."""
import json, os, threading, time

STATES = ('calm', 'normal', 'turbulent', 'crash', 'dislocated', 'data_degraded')
HE = {'calm': 'רגוע', 'normal': 'רגיל', 'turbulent': 'סוער', 'crash': 'קריסה', 'dislocated': 'פער בין בורסות', 'data_degraded': 'נתונים פגומים'}
EXEC = {'calm': dict(slice=1., reprice_minutes=None, max_cash_share=1.), 'normal': dict(slice=1., reprice_minutes=None, max_cash_share=1.),
        'turbulent': dict(slice=.5, reprice_minutes=10, max_cash_share=1.), 'crash': dict(slice=.25, reprice_minutes=5, max_cash_share=.5),
        'dislocated': dict(slice=.25, reprice_minutes=5, max_cash_share=.5), 'data_degraded': dict(slice=.5, reprice_minutes=None, max_cash_share=0.)}
DEF = dict(on=True, enforce=False, price_age_s=120, dislocation_pct=1., crash_pit=.01, crash_pct=6., turbulent_pct=80., calm_pct=20., extreme_pit=.025, hold_min=60, exec=EXEC)
WD = ('שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת', 'ראשון')


def classify(sur=None, dq=None, quotes=None, px=None, ws_ok=True, cfg=None):
    """One state from the inputs; returns (state, reasons). sur: surprise.Monitor.step() output; dq: the engine's data-quality record;
    quotes: {account: CEX.IO mid}; px: Bitstamp's price."""
    c = dict(DEF); c.update(cfg or {}); why = []
    dq = dq if isinstance(dq, dict) else {}
    bl = dq.get('blocked') if isinstance(dq.get('blocked'), (list, tuple)) else []
    pa = (dq.get('price') or {}).get('age_s')
    if bl: why.append('איכות הנתונים חסומה: ' + ' · '.join(str((x or {}).get('k') or x) for x in bl))
    if not ws_ok: why.append('הזרם החי מ-Bitstamp מנותק')
    try:
        if pa is not None and float(pa) > float(c['price_age_s']): why.append(f'אין עסקה חיה מ-Bitstamp {float(pa):.0f} שניות')
    except Exception: pass
    if why: return 'data_degraded', why
    try:
        if px and quotes:
            dev = max(abs(float(q) / float(px) - 1) * 100 for q in quotes.values() if q)
            if dev > float(c['dislocation_pct']): return 'dislocated', [f'מחיר CEX.IO רחוק {dev:.2f}% מ-Bitstamp (סף {float(c["dislocation_pct"]):g}%)']
    except Exception: pass
    sur = sur or {}; pit = sur.get('pit') or {}
    for h in ('1h', '4h'):
        p = (pit.get(h) or {}).get('r53')
        if p is not None and p < float(c['crash_pit']): why.append(f'תנועת {h} מתחת ל-{float(c["crash_pit"])*100:g}% של R53 (PIT {p:.4f})')
    r4 = (pit.get('4h') or {}).get('ret_pct')
    if r4 is not None and r4 <= -float(c['crash_pct']): why.append(f'ירידה של {-r4:.1f}% ב-4 שעות')
    if why: return 'crash', why
    vp = sur.get('vol_pct')
    if vp is not None and vp * 100 >= float(c['turbulent_pct']): why.append(f'התנודתיות השעתית באחוזון {vp*100:.0f} של השנה')
    for h in ('1h', '4h', '1d'):
        p = (pit.get(h) or {}).get('r53')
        if p is not None and (p < float(c['extreme_pit']) or p > 1 - float(c['extreme_pit'])): why.append(f'תנועת {h} בקצה הפס (PIT {p:.3f})')
    if why: return 'turbulent', why
    if vp is not None and vp * 100 <= float(c['calm_pct']): return 'calm', [f'התנודתיות השעתית באחוזון {vp*100:.0f} של השנה']
    return 'normal', ([] if vp is not None else ['אין עדיין מדד תנודתיות'])


class Machine:
    def __init__(self, home, cfg=None, clock=time.time, log=None):
        self.home = home; self.clock = clock; self.log = log or (lambda *a: None); self.lock = threading.Lock()
        self.path = os.path.join(home, 'state', 'market_state.json'); self.lpath = os.path.join(home, 'state', 'market_state_log.jsonl'); self.set_cfg(cfg)
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('since', None); self.st.setdefault('cur', None); self.st.setdefault('durations', {}); self.st.setdefault('counts', {})

    def set_cfg(self, cfg):
        c = dict(DEF); ex = {k: dict(v) for k, v in EXEC.items()}
        for k, v in (cfg or {}).items():
            if k == 'exec' and isinstance(v, dict):
                for s, d in v.items():
                    if s in ex and isinstance(d, dict): ex[s].update({x: d[x] for x in d if x in ('slice', 'reprice_minutes', 'max_cash_share')})
            elif k in DEF: c[k] = v
        c['exec'] = ex; self.cfg = c

    def step(self, sur=None, dq=None, quotes=None, px=None, ws_ok=True, cycle_id=None):
        """The state of this bar, as plan['state']."""
        if not self.cfg.get('on', True): return None
        with self.lock:
            now = self.clock(); s, why = classify(sur, dq, quotes, px, ws_ok, self.cfg); cur = self.st.get('cur') or {}
            if self.st.get('since') is None: self.st['since'] = now
            # crash and dislocation last at least hold_min minutes (one calm bar in the middle of a crash does not end it)
            if cur.get('state') in ('crash', 'dislocated') and s in ('calm', 'normal', 'turbulent') and now - float(cur.get('t0') or now) < float(self.cfg['hold_min']) * 60:
                why = [f"{HE[cur['state']]} נמשך לפחות {float(self.cfg['hold_min']):.0f} דקות"] + why; s = cur['state']
            changed = s != cur.get('state')
            if changed:
                if cur.get('state'): self.st['durations'][cur['state']] = round(float(self.st['durations'].get(cur['state'], 0.)) + now - float(cur.get('t0') or now), 1)
                cur = dict(state=s, t0=now); self.st['counts'][s] = int(self.st['counts'].get(s, 0)) + 1
            cur['why'] = why; cur['t'] = now; self.st['cur'] = cur
            tm = time.gmtime(now); ex = dict(self.cfg['exec'].get(s) or {}); ex['state'] = s; ex['state_he'] = HE[s]
            out = dict(v=1, state=s, he=HE[s], why=why, since=round(float(cur['t0'])), hour_utc=tm.tm_hour, weekday=tm.tm_wday, weekday_he=WD[tm.tm_wday], enforce=bool(self.cfg.get('enforce')),
                       exec=ex, record_since=round(float(self.st['since'])), record_days=round((now - float(self.st['since'])) / 86400, 1), cycle_id=cycle_id)
            if changed or now - float(self.st.get('log_t') or 0) >= 3600:
                self.st['log_t'] = now
                try:
                    with open(self.lpath, 'a', encoding='utf-8') as f: f.write(json.dumps(dict(t=time.strftime('%Y-%m-%d %H:%M', tm), state=s, why=why, changed=changed), ensure_ascii=False) + '\n')
                except Exception as e: self.log('state log', type(e).__name__)
            try:
                import atomicio as AIO
                AIO.write_json(self.path, self.st, fsync=False)
            except Exception: pass
            self.last = out
            return out

    def view(self):
        rows = []
        try:
            with open(self.lpath, 'rb') as f:
                f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 40000)); ls = f.read().decode('utf-8', 'replace').splitlines()[-60:]
            for l in ls:
                try: rows.append(json.loads(l))
                except Exception: pass
        except Exception: pass
        d = dict(self.st.get('durations') or {}); cur = self.st.get('cur') or {}
        if cur.get('state'): d[cur['state']] = round(float(d.get(cur['state'], 0.)) + self.clock() - float(cur.get('t0') or self.clock()), 1)
        return dict(cfg=self.cfg, last=getattr(self, 'last', None), durations_h={k: round(v / 3600, 1) for k, v in d.items()}, counts=self.st.get('counts'), log=rows[::-1], names=HE,
                    record_since=None if not self.st.get('since') else time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.st['since'])))
