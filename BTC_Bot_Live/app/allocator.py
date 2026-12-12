"""9.9.3 batch C5 (audit v2 stage 5.2, component 11): the Allocator, the single source of the sleeve caps of each account.

For every account on every bar it turns what each part wants into a cap, as a share of the account's equity (harvest money included):
  core        V7's (or the AI's, or the experiment's) core target x the conservative scale x the risk dial, on the equity the core uses
  harvest     the harvest sleeve's own budget (real or paused)
  experiment  the experiment's budget when the core is in experiment mode (it replaces the core's target)
  lab         the lab rules' trial shares (at most safety.lab_share_cap) x the dial
  swing       safety.swing_max_share x the dial
  bid         the range buy's notional when V7's window is open (its share of the twin) x the dial
The caps are filled in priority order (allocator.order: core, experiment, harvest, lab, swing, bid by default), each one at most what it
wants, at most its configured ceiling (allocator.caps, share of equity, default 1 = no ceiling of its own) and at most what is left, so
the caps of an account always sum to 100% or less (checked on 10,000 random combinations in tests/test_v993_allocator.py).
A measured correlation enters the cap: a sleeve whose daily returns move with the core's (loop books, at least 30 common days) gets its
cap divided by (1 + rho) for rho > 0 (rho <= 0 changes nothing), because it adds concentration rather than diversification.

Shadow only by default (allocator.enforce false): the caps and 'what would have been capped' (a sleeve holding or asking more than its
cap) are computed every bar, put in the plan as plan['alloc'] with enforce=false, written to state/alloc.json and, when the list of
would-be caps changes, to state/alloc_log.jsonl. Nothing reads them for money until enforce is true; then the executor (livebot
_entry_usd) keeps every new buy of a sleeve inside cap - holding. It never sells to meet a cap."""
import json, math, os, threading, time

SLEEVES = ('core', 'experiment', 'harvest', 'lab', 'swing', 'bid')
SLEEVE_HE = {'core': 'ליבה', 'experiment': 'ניסוי', 'harvest': 'קציר טווח', 'lab': 'מעבדה', 'swing': 'תנודה קצרה', 'bid': 'קניית טווח'}
DEF = dict(on=True, enforce=False, order=list(SLEEVES), caps={s: 1. for s in SLEEVES}, corr_min_days=30, log_max_lines=20000)


def _n(x, d=0.):
    try:
        v = float(x)
        return v if math.isfinite(v) else d
    except Exception:
        return d


def caps(want, ceil=None, order=SLEEVES, corr=None):
    """want: {sleeve: share of equity it asks for}; ceil: {sleeve: its own ceiling}; corr: {sleeve: rho with the core}.
    Returns {sleeve: cap}, each in [0, min(want, ceil, what is left)], summing to <= 1."""
    ceil = ceil or {}; corr = corr or {}; left = 1.; out = {}
    for s in list(order) + [x for x in want if x not in order]:
        w = max(_n(want.get(s), 0.), 0.); c = min(max(_n(ceil.get(s, 1.), 1.), 0.), 1.)
        r = _n(corr.get(s), 0.) if s != 'core' else 0.
        if r > 0: c = c / (1. + min(r, 1.))
        v = max(0., min(w, c, left)); out[s] = v; left = max(0., left - v)
    return out


def want_of(bot, px, plan=None):
    """What each sleeve of a spot account (livebot.LiveBot) asks for, as shares of its whole equity, and what it holds in dollars.
    Read without the bot's lock; None when the account has no balance or price."""
    try:
        b = bot.last_bal; px = _n(px, 0.) or _n((bot.last_quote or {}).get('mid'), 0.)
        if not b or px <= 0: return None
        E = _n(b['USD']['total']) + _n(b['BTC']['total']) * px
        if E <= 0: return None
        st = bot.st; pl = (plan if plan is not None else bot.plan) or {}; tw = pl.get('twin') or {}; cfg = bot.cfg; dial = bot.dial(); hv = _n(bot.hv_value(px)) if hasattr(bot, 'hv_value') else 0.
        eqc = max(E - hv, 0.); mx = _n(cfg.get('max_equity_usd'), 0.)
        if mx > 0: eqc = min(eqc, mx)
        w = {s: 0. for s in SLEEVES}
        if st.get('core_mode') == 'experiment' and (st.get('experiment') or {}).get('state') == 'on':
            ex = st['experiment']; pe = pl.get('experiment') or {}
            w['experiment'] = _n(pe.get('target'), 0.) * min(eqc, _n(ex.get('budget_usd'), 0.)) / E
        else:
            t = tw.get('core_target'); w['core'] = (_n(t, 0.) * _n(bot.core_scale(), 1.) * dial * eqc / E) if t is not None else 0.
        h = st.get('harvest') or {}
        if h.get('mode') in ('real', 'paused'): w['harvest'] = _n(h.get('budget'), 0.) / E
        sl = cfg.get('sleeves') or {}
        if sl.get('lab', True):
            ids = set(cfg.get('lab_rules') or []); on = [r for r in (pl.get('lab') or []) if r.get('id') in ids and r.get('target') is not None]
            lt = sum(min(1., max(0., _n(r['target']))) for r in on) * _n(cfg.get('lab_trial_share', .1), .1) * dial
            cap_ = _n((cfg.get('safety') or {}).get('lab_share_cap'), 0.)
            if cap_ > 0: lt = min(lt, cap_ * dial)
            w['lab'] = lt * eqc / E
        if sl.get('swing', True): w['swing'] = _n((cfg.get('safety') or {}).get('swing_max_share'), 0.) * dial * eqc / E
        bd = tw.get('bid') or {}
        if sl.get('bid', True) and bd.get('state') == 1 and _n(tw.get('value'), 0.) > 0: w['bid'] = _n(bd.get('notional')) / _n(tw['value']) * dial * eqc / E
        held = {'core': _n(st['core'].get('btc')) * px, 'bid': _n(st['bid'].get('lot')) * px, 'swing': _n(st['swing'].get('lot')) * px, 'lab': _n(st['lab'].get('lot')) * px, 'harvest': hv,
                'experiment': _n(st['core'].get('btc')) * px if w['experiment'] > 0 else 0.}
        if w['experiment'] > 0: held['core'] = 0.
        return dict(E=E, want=w, held=held)
    except Exception:
        return None


class Allocator:
    def __init__(self, home, cfg=None, clock=time.time, log=None):
        self.home = home; self.clock = clock; self.log = log or (lambda *a: None); self.lock = threading.Lock()
        self.path = os.path.join(home, 'state', 'alloc.json'); self.lpath = os.path.join(home, 'state', 'alloc_log.jsonl'); self.set_cfg(cfg)
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('accounts', {}); self.st.setdefault('sig', {}); self.st.setdefault('counts', {}); self.corr = {}

    def set_cfg(self, cfg):
        c = dict(DEF); c['caps'] = dict(DEF['caps'])
        for k, v in (cfg or {}).items():
            if k == 'caps' and isinstance(v, dict): c['caps'].update({s: v[s] for s in v if s in SLEEVES})
            elif k in DEF: c[k] = v
        self.cfg = c

    def set_corr(self, corr):
        self.corr = {k: v for k, v in (corr or {}).items() if k in SLEEVES and v is not None}

    def plan_for(self, bot, px, cycle_id=None, plan=None):
        """plan['alloc'] for one spot account (None when it cannot be computed: no balance yet). plan: the plan being built (its twin)."""
        if not self.cfg.get('on', True): return None
        w = want_of(bot, px, plan)
        if not w: return None
        c = caps(w['want'], self.cfg['caps'], self.cfg.get('order') or SLEEVES, self.corr); E = w['E']
        cu = {s: round(v * E, 2) for s, v in c.items()}
        would = [s for s in SLEEVES if w['want'].get(s, 0.) > c.get(s, 0.) + 1e-9 or w['held'].get(s, 0.) > cu.get(s, 0.) + max(1., .001 * E)]
        out = dict(v=1, enforce=bool(self.cfg.get('enforce')), t=round(self.clock()), cycle_id=cycle_id, equity=round(E, 2), caps={s: round(v, 6) for s, v in c.items()}, caps_usd=cu,
                   want={s: round(v, 6) for s, v in w['want'].items()}, held_usd={s: round(v, 2) for s, v in w['held'].items()}, would_cap=would, sum=round(sum(c.values()), 6),
                   corr={k: round(v, 3) for k, v in self.corr.items()})
        with self.lock:
            self.st['accounts'][bot.name] = out
            for s in would: self.st['counts'][s] = int(self.st['counts'].get(s, 0)) + 1
            if self.st['sig'].get(bot.name) != would:
                self.st['sig'][bot.name] = would; self._log(dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), account=bot.name, would_cap=would, caps=out['caps'], want=out['want'], held_usd=out['held_usd'], enforce=out['enforce']))
        return out

    def save(self):
        with self.lock:
            try:
                import atomicio as AIO
                AIO.write_json(self.path, self.st, fsync=False)
            except Exception as e: self.log('alloc save', type(e).__name__)

    def view(self):
        rows = []
        try:
            with open(self.lpath, 'rb') as f:
                f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 65536)); ls = f.read().decode('utf-8', 'replace').splitlines()[-30:]
            for l in ls:
                try: rows.append(json.loads(l))
                except Exception: pass
        except Exception: pass
        return dict(cfg=self.cfg, accounts=self.st.get('accounts'), counts=self.st.get('counts'), corr=self.corr, log=rows[::-1], names=SLEEVE_HE)

    def _log(self, rec):
        try:
            with open(self.lpath, 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False, default=str) + '\n')
            if os.path.getsize(self.lpath) > 300 * int(self.cfg.get('log_max_lines') or 20000):
                ls = open(self.lpath, encoding='utf-8').read().splitlines()[-int(self.cfg.get('log_max_lines') or 20000) // 2:]
                open(self.lpath, 'w', encoding='utf-8').write('\n'.join(ls) + '\n')
        except Exception as e: self.log('alloc log', type(e).__name__)


def corr_from_books(series_fn, min_days=30):
    """Measured correlations of the sleeves' daily returns with the core's, from the loop's shadow books (loop.Loop.series):
    harvest = hv_shadow, swing = s1, bid = V7 minus V7-without-range-buy, against the core-only account v6c. None where there are fewer
    than min_days common days."""
    import pandas as pd
    def ser(f):
        try:
            s = series_fn(f)
            if s is None or not len(s): return None
            s = pd.Series(s).astype(float); return s[~s.index.duplicated(keep='last')].sort_index()
        except Exception: return None
    core = ser('v6c'); out = {}
    if core is None: return out
    rc = core.pct_change()
    def rho(r):
        d = pd.concat([rc, r], axis=1).dropna()
        if len(d) < min_days or d.iloc[:, 0].std() == 0 or d.iloc[:, 1].std() == 0: return None
        return float(d.iloc[:, 0].corr(d.iloc[:, 1]))
    for s, f in (('harvest', 'hv_shadow'), ('swing', 's1')):
        x = ser(f)
        if x is not None: out[s] = rho(x.pct_change())
    a, b = ser('v7'), ser('v7s')
    if a is not None and b is not None: out['bid'] = rho(a.pct_change() - b.pct_change())
    return {k: v for k, v in out.items() if v is not None}
