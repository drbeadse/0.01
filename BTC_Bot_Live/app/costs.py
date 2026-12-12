#!/usr/bin/env python3
"""9.9.24: the one cost of a trade. Step 2 of the order every number in 9.9.24 is computed in:
    1. what the market did (gross, measured)  ->  2. what a trade costs (here)  ->  3. what could really be taken (measure.py).
A round trip = the fee to get in + the fee to get out + what is lost to the spread and to the depth of the book for an order of
THIS size. The fee is what the account really paid (the median of its last fills) when there are fills, else what the exchange
declares, else 0.25% a side. The slippage is what the bot's own recordings of the order book say for 10$, 100$, 1,000$ and 10,000$
(execmodel.py), interpolated for sizes between them; where there is no recording a fall-back number is used and marked 'מונח'
(assumed), and everything built on it carries that mark (the stamp is lowered by it).

  an order that takes the market (bought at a candle's open, sold when time runs out)   pays the fee and the slippage
  an order that rests at a price (a limit at a target, a limit below the market)          pays the fee only; it is filled at its price
So a buy at the market that is sold by a resting limit costs  fee + slippage + fee, and one that is sold at the market when its
time is up costs  fee + slippage + fee + slippage. With 0.25% a side and no slippage that is the 0.50% everyone starts from.

audit() lists the fixed costs and targets older modules carry (they belong to studies that were registered before they ran, so they
are not edited) beside the cost measured here. New code takes its cost from this file and from nowhere else.
Nothing here places an order or reads a key."""
import json, math, os, time

FEE_DEF = .0025                                                   # 0.25% a side: the fee of the user's account when nothing else is known
SIZES = (10., 100., 1000., 10000.)
SLIP_ASSUMED_BP = {10.: 5., 100.: 5., 1000.: 5., 10000.: 15.}     # a side, used only where no order book was recorded; 5 bp is what tfengine and steps always assumed
EXCHANGE = 'cex'
LEGACY = (('tfengine', 'COST_RT', 'הלוך ושוב במנוע טווחי הזמן'), ('scanner', 'COST_RT', 'הלוך ושוב בסורק'), ('steps', 'COST_RT', 'הלוך ושוב במדרגות'), ('board', 'ROUND_TRIP', 'הלוך ושוב בלוח'),
          ('consensus', 'MOVE', 'התזוזה שנחשבת "צדק" בקונצנזוס'), ('missed', 'NEED', 'הרווח המינימלי בדוח הפספוסים'), ('harness', 'COST', 'עלות לצד במבחן הרעיונות'), ('arena', 'COST', 'עלות לצד בזירה'),
          ('ruletest', 'COST', 'עלות לצד במבחן הכללים'), ('swings_live', 'COST', 'עלות לצד בתנודות'), ('tfsim', 'FEE', 'עמלה לצד בסימולציית הטווחים'), ('tfsim', 'SLIP', 'החלקה לצד בסימולציית הטווחים'),
          ('pathmodel', 'FEE_DEF', 'עמלה לצד במודל המסלול'), ('pathmodel', 'SLIP', 'החלקה לצד במודל המסלול'), ('evaluate', 'FEE', 'עמלה לצד בהערכה'))
FIXED_TARGETS = (('livebot.py', 'tp = entry * 1.05, sl = entry * .95, 7 ימים', 'יעד, סטופ וזמן קבועים של מסלול התנודה'), ('harvest.py', 'max(m * vol, 2 * fee + 0.3%)', 'רצפת יעד הקציר'),
                 ('missed.py', 'כלל קבוע 0.5% / 0.6%', 'הכלל הקבוע שמולו נמדדים הפספוסים'), ('fwdplan.py', 'MOVES = -20 .. +20', 'מדרגות התזוזה של התוכנית קדימה'), ('pathmodel.py', 'PLANS', 'שש תוכניות יעד/סטופ קבועות'))


class Costs:
    def __init__(self, fee_side=FEE_DEF, fee_src='ברירת מחדל 0.25%', slip=None, slip_src=None, fee_in=None, fee_out=None, at=None, days=0, fee_maker=None, fee_maker_src=None):
        """slip: {order size in dollars: slippage of one side as a fraction} for the recorded sizes; None = nothing recorded"""
        self.fee_in = float(fee_side if fee_in is None else fee_in); self.fee_out = float(fee_side if fee_out is None else fee_out); self.fee_src = fee_src
        self.measured = bool(slip); self.slip = {float(k): float(v) for k, v in (slip or {}).items() if v is not None and math.isfinite(float(v)) and float(v) >= 0}
        self.measured = bool(self.slip); self.slip_src = slip_src or ('ספר הפקודות המוקלט' if self.measured else 'מונח: אין הקלטה של ספר הפקודות'); self.at = at or int(time.time()); self.days = int(days or 0)
        if not self.slip: self.slip = {k: v / 1e4 for k, v in SLIP_ASSUMED_BP.items()}
        # V0.02: the fee of an order that rests in the book (maker), when the account's balance measured it; None = the same as a taker's
        self.fee_maker = None if fee_maker is None else float(fee_maker); self.fee_maker_src = fee_maker_src

    # ---- one side
    def slippage(self, usd):
        """the slippage of one market order of `usd` dollars: read at the recorded sizes, a straight line in log(size) between them,
        the nearest recorded size outside them (and above the largest one it grows with the size, never shrinks)"""
        ks = sorted(self.slip); usd = float(usd or 0)
        if usd <= ks[0]: return self.slip[ks[0]]
        if usd >= ks[-1]: return self.slip[ks[-1]] * (usd / ks[-1]) ** .5        # past the largest recorded size the book is walked deeper: the square-root rule, said in the page
        for a, b in zip(ks[:-1], ks[1:]):
            if a <= usd <= b: w = (math.log(usd) - math.log(a)) / (math.log(b) - math.log(a)); return self.slip[a] + w * (self.slip[b] - self.slip[a])
        return self.slip[ks[-1]]

    def side(self, usd, taker=True, out=False):
        if not taker and self.fee_maker is not None: return self.fee_maker                    # V0.02: a resting order pays the measured maker fee, no slippage
        return (self.fee_out if out else self.fee_in) + (self.slippage(usd) if taker else 0.)

    # ---- a whole trade
    def round_trip(self, usd=100., entry='market', exit='limit'):
        """the fraction of the position a buy and its sell cost. entry / exit: 'market' (takes the book) or 'limit' (rests at its price)"""
        return self.side(usd, entry == 'market') + self.side(usd, exit == 'market', out=True)

    def limit_exit(self, usd=100.): return self.round_trip(usd, 'market', 'limit')          # bought at the market, sold by a resting limit at a target
    def market_exit(self, usd=100.): return self.round_trip(usd, 'market', 'market')        # bought at the market, sold at the market when time ran out
    def rest_both(self, usd=100.): return self.round_trip(usd, 'limit', 'limit')            # bought by a resting limit, sold by a resting limit
    def rest_in_market_out(self, usd=100.): return self.round_trip(usd, 'limit', 'market')

    def with_(self, fee_side=None, slip_mult=None, slip_add=None):
        """a copy with another fee or slippage: for the sensitivity sweep only"""
        s = {k: v * (1. if slip_mult is None else float(slip_mult)) + (0. if slip_add is None else float(slip_add)) for k, v in self.slip.items()}
        c = Costs(self.fee_in if fee_side is None else fee_side, self.fee_src if fee_side is None else 'בדיקת רגישות', s, self.slip_src, None if fee_side is not None else self.fee_in, None if fee_side is not None else self.fee_out, self.at, self.days)
        c.fee_maker = self.fee_maker if fee_side is None else None; c.fee_maker_src = self.fee_maker_src if fee_side is None else None
        c.measured = self.measured; return c

    def table(self, sizes=SIZES):
        return [dict(usd=s, fee_in_pct=round(self.fee_in * 100, 4), fee_out_pct=round(self.fee_out * 100, 4), slip_side_pct=round(self.slippage(s) * 100, 4), limit_exit_pct=round(self.limit_exit(s) * 100, 4),
                     market_exit_pct=round(self.market_exit(s) * 100, 4), rest_both_pct=round(self.rest_both(s) * 100, 4), cost_usd_limit_exit=round(self.limit_exit(s) * s, 4), assumed=not self.measured) for s in sizes]

    def view(self):
        return dict(ok=True, at=self.at, fee_in=self.fee_in, fee_out=self.fee_out, fee_src=self.fee_src, fee_maker=self.fee_maker, fee_maker_src=self.fee_maker_src, slip_measured=self.measured, slip_src=self.slip_src, days_recorded=self.days, slip={str(int(k)): v for k, v in sorted(self.slip.items())}, table=self.table(),
                    base_round_trip_pct=round((self.fee_in + self.fee_out) * 100, 4),
                    note='עלות הלוך ושוב = עמלת כניסה + עמלת יציאה + החלקה לפי גודל הפקודה. פקודה שנחה במחיר (לימיט) משלמת עמלה בלבד; פקודה שלוקחת את השוק משלמת גם החלקה.'
                         + ('' if self.measured else ' ההחלקה כאן מונחת (אין הקלטה של ספר הפקודות): כל מספר שנשען עליה מסומן "מונח".'))

    def save(self, path):
        import atomicio
        atomicio.write_json(path, self.view(), fsync=False); return path


def from_view(v):
    """the object back from what view() / the saved file holds; the defaults when there is nothing"""
    if not v or not v.get('ok'): return Costs()
    return Costs(fee_src=v.get('fee_src'), slip={float(k): x for k, x in (v.get('slip') or {}).items()} if v.get('slip_measured') else None, slip_src=v.get('slip_src'), fee_in=v.get('fee_in'), fee_out=v.get('fee_out'), at=v.get('at'), fee_maker=v.get('fee_maker'), fee_maker_src=v.get('fee_maker_src'), days=v.get('days_recorded'))


def load(home):
    try: return from_view(json.load(open(os.path.join(home, 'state', 'costs.json'), encoding='utf-8')))
    except Exception: return Costs()


def build(home, live_state=None, cfg=None, exec_view=None, measured=False, min_n=2):
    """from what the account paid and what was recorded. live_state: the real account's state (its fees and its last fills);
    exec_view: execmodel.build's result when the caller already has it. cfg: the 'costs' section of config.json."""
    cfg = cfg or {}; fee = None; src = None; fmk = None; fmk_src = None
    if cfg.get('fee_side') is not None: fee = float(cfg['fee_side']); src = 'config.json'
    elif live_state is not None and measured:
        # V0.02 (safety.fee_measured): the taker fee and the maker fee as the account's balance showed them (livebot.fee_measured)
        try:
            import livebot
            F = livebot.fee_measured(live_state, min_n); fee = float(F['taker']); src = F['src_taker']
            if F['maker_measured']: fmk = float(F['maker']); fmk_src = F['src_maker']
        except Exception: fee = None
    elif live_state is not None:
        try:
            st = live_state or {}; dec = st.get('fees'); fr = sorted(c['fee_rate'] for c in (st.get('costs') or [])[-20:] if c.get('mode') == 'live' and c.get('fee_rate') is not None)
            if len(fr) >= 3: fee = fr[len(fr) // 2] if len(fr) % 2 else (fr[len(fr) // 2 - 1] + fr[len(fr) // 2]) / 2; src = f'מילויים אמיתיים ({len(fr)})'
            elif dec: fee = float(dec[0]); src = 'הבורסה'
        except Exception: fee = None
    if fee is None or not (0 <= fee < .05): fee = FEE_DEF; src = 'ברירת מחדל 0.25%'
    slip = None; days = 0; ssrc = None
    try:
        if exec_view is None:
            import execmodel
            exec_view = execmodel.build(home, days=int(cfg.get('book_days', 14)))
        row = next((r for r in (exec_view or {}).get('exchanges') or [] if r.get('exchange') == cfg.get('exchange', EXCHANGE)), None)
        if row and row.get('rows', 0) >= int(cfg.get('min_book_rows', 500)):
            q = 'p90_bp' if cfg.get('use_p90') else 'median_bp'; s = {float(x['usd']): float(x[q]) / 1e4 for x in row.get('sizes') or [] if x.get(q) is not None and math.isfinite(float(x[q])) and float(x.get('too_deep_pct') or 0) < 50}
            if len(s) >= 2: slip = s; days = row.get('days', 0); ssrc = f'ספר הפקודות המוקלט של CEX.IO, {days} ימים, {"אחוזון 90" if cfg.get("use_p90") else "חציון"}'
    except Exception: slip = None
    return Costs(fee, src, slip, ssrc, days=days, fee_maker=fmk, fee_maker_src=fmk_src)


def audit(c=None, usd=100.):
    """every fixed cost an older module carries, beside the cost measured here for an order of `usd` dollars"""
    import importlib
    c = c or Costs(); rt = c.limit_exit(usd); rows = []
    for mod, name, he in LEGACY:
        try: v = getattr(importlib.import_module(mod), name)
        except Exception: continue
        if not isinstance(v, (int, float)): continue
        is_rt = name in ('COST_RT', 'ROUND_TRIP', 'MOVE', 'NEED'); mine = rt if is_rt else (c.slippage(usd) if name == 'SLIP' else c.fee_in if name in ('FEE', 'FEE_DEF') else c.side(usd))
        rows.append(dict(module=mod + '.py', name=name, he=he, kind='הלוך ושוב' if is_rt else 'צד אחד', fixed_pct=round(float(v) * 100, 4), measured_pct=round(mine * 100, 4), gap_pct=round((float(v) - mine) * 100, 4)))
    return dict(usd=usd, round_trip_pct=round(rt * 100, 4), rows=rows, fixed_targets=[dict(module=m, what=w, he=h) for m, w, h in FIXED_TARGETS],
                note='הקבועים הישנים שייכים למחקרים שנרשמו מראש ולכן לא נערכו. כל חישוב חדש (ברוטו, נטו, בר-מימוש, חותמת, לקחים) לוקח את העלות מ-costs בלבד.')
