"""research_V0.11 batch D8 (PREREG.md section 22): order-path guards under injected faults. Deterministic entries (family 'deterministic',
2.9; section 14), one trial each:
  D8.1 rule_enforcement_reliability-H1   plan-bounded order check
  D8.2 rule_enforcement_reliability-H14V in-flight-inclusive exposure
  D8.3 rule_enforcement_reliability-H15V order-flow conservation monitor
  D8.4 rule_enforcement_reliability-H8V  intent-derived client order ids (merged: -H8, patents_formal-H12V)
  D8.5 patents_formal-H7                 order-rate and turnover throttle
  D8.6 patents_formal-H10V               headroom kill threshold and capped auto-resumes
V0.11 has not shipped these guards (checked on the bot copy cache/botcopy, taken 2026-12-17 13:20 UTC, MANIFEST.sha256 beside it), so every
entry runs on the reference implementation guards_ref.py (section 14) and is the acceptance test of the V0.11 implementation.
Seeds 20261216 + 801..806 (lib.seed_of(800 + i) for D8.i; the convention of D1, D3, D13). At most 2 worker processes.

Fixed before the registered run (2.13); everything PREREG leaves open is listed here and in RESULTS_D8.md (D-D8-*):
D-D8-1 (common). 1 lot = 0.00026 BTC (PREREG's unit; the gap study's O4). Global rule 2.12 binds every guard: no guard blocks or delays an
  exposure-reducing sell. On a spot account a buy adds exposure and a sell reduces it, so every guard computes its verdict for every order,
  a buy with a 'deny' verdict is refused and a sell with a 'deny' verdict is an alert and goes out. Where an entry's pass says faults must be
  "denied" or loops "stopped", the primary reading (2.12: "where an entry's wording seems to say more or less, this bullet wins") is: the
  verdict is 'deny' for every injected order (buys refused, sells alerted); the literal reading (sells stopped too) is reported beside it.
  A third verdict, 'wait', holds a buy while an order of the same sleeve that is already final has not settled (30 s after its final status;
  a late fill can still show: gap-study E18) or an unknown order is unresolved; it is a delay, not a denial, and is counted separately.
D-D8-2 (V7ns streams). lib_engine.run (V7ns: short 0, no interest, range bid on, cex0; the minimum rule of 2.6: price-dependent at 85 and
  250 USD, fixed 10 USD at 1,000 USD) from 2014-01-01, read to 2025-12-08 (S3 = 2025-12-09..2026-12-08 is read only for D8.5's reported
  S3 false-halt count; one vault_open is counted). Events from the engine's own output: core decisions (every day with a target: days.target,
  days.wanted), core trades and range-bid fills and exits (ledger L), range-bid placements and their outcomes (orders O). The cash, core BTC
  and range-bid BTC before each event are rebuilt from the ledger (cex0: taker 2 bp on core trades and bid exits, no fee on bid fills) and
  checked against days.cash and days.btc at every day end (an assertion of the run). Core target BTC at a decision = core BTC before + wanted
  / the decision price (the engine's own d_ = E5 x Wc - btc x C). Order quantities are floored to the venue step (1e-8 BTC); orders below
  the minimum after flooring are counted.
D-D8-3 (mock venue). The discrete-event harnesses (D8.2, D8.4) use b_D8_sim.MockVenue, an in-process port of tests/mock_cex.py's order
  semantics with a simulated clock, the de-dup window as a parameter, transit delays and late fills after cancel (b_D8_sim's docstring).
D8.1 (D-D8-4). Clean replay: every engine order at 85/250/1,000 USD through guards_ref.PlanCheck on guards_ref.InFlight (sleeves 'core'
  and 'bid'; the bid's placement is a resting buy of its planned lot n/level with budget n; its exit a sell of the lot to target 0). Core
  budget = the cash before the trade / (1 + taker). Injected on every clean order: 10x size; sign flip; a duplicate send of the same intent
  checked twice (at once, while the original is in flight, and after the original's fill is booked and settled); a stale target (the
  sender uses the sleeve's previous decision: its quantity and side, with that decision's id; skipped when that order would be under the
  minimum, counted as 'no order'); an old rule re-activated by a flag (the same order from a sleeve with no approved plan: 'swing' for
  buys, 'lab' for sells). Pass (D-D8-1 reading): every injected order has verdict 'deny' and no clean order has verdict 'deny'; 'wait' on a
  clean order is reported. Gap-study scenarios: b_D8_gap.py, the 24 scenarios (22 primary faults with E03 and F1 split into a/b, F1a, F1b,
  F2) run on the bot copy against its own tests/mock_cex.py with a shadow wrapper on venue.place that evaluates the same check on every
  core order the real executor sends (target from the plan's twin core_target, current = core books + in-flight core orders); other
  sleeves are recorded as not evaluated (the bot carries no intents for them). A clean twin's core order with verdict 'deny' is a false
  denial of the clean replay.
D8.3 (D-D8-5). k = 16 child orders per decision (the bot's DEF chase: 1 post + 8 reprices inside chase_max_hours 4 h at reprice 15 min
  for the first 6 and 60 min after, + 5 IOC tries + 2 re-sends after rejects; fixed from the executor's design, PREREG names k without a
  value); window 600 s; quantity sent counts every order from its send, less the unfilled part of an order confirmed final 30 s earlier.
  Execution model (clean): the maker-first chase on the L.12 replay book (lib.replay_book: CEX.IO bid/ask minutes from 2024-09-30, before
  that the Bitstamp minute close +- 2.2 bp; trades from the Bitstamp minute low/high): post at the touch of the last completed minute, a
  resting buy fills in a later minute whose low is below its price (a sell: high above), cancel and re-post at the next minute after 15
  min (60 min after 6 reprices), IOC at the touch after 240 minutes (fills). Range-bid placements: one resting order filled at the engine's
  fill time (cancelled at its end otherwise); bid exits: the chase. 1 cycle = 1 minute (the replay's resolution). Clean run: every
  decision 2014-01-01..2025-12-08 at each size; a breach is a false block. Faults (each injected alone on every core decision, in
  isolation with a fresh monitor and the decision's own minutes): Knight (fills not fed back: after each fill the sender re-posts the full
  intended quantity), duplicate fill processing (each fill booked twice: the sender then posts the opposite side for the overshoot it
  believes, and so on), stale-ack retry loop (no acks or fills reach the sender: it re-sends the full quantity every cycle). Onset = the
  cycle of the first send the clean sender would not make. Pass per injection: the monitor's first breach at most 1 cycle after onset and
  no risk-adding order of the decision sent after it; sells after it are counted (2.12). Venue balance: a sell larger than the core's BTC
  before the decision plus its buys is rejected.
D8.5 (D-D8-6). Flows: 'v7' (core chase children, bid placements, bid exit chases, from the D8.3 execution model) and 'harvest' (the
  range-harvest sleeve on the engine's 5-minute bars, lib_engine.harvest_sleeve, budget = the account size, fee 0, the minimum rule of 2.6,
  ungated, 2018-01-01 on as in batch L; each event of its lot log (a lot buy, a take-profit sell or part of one) is one intent with one
  order). Explained per UTC day: each intent on every UTC day from its decision to its decision + 241 minutes (a chase's longest life),
  independent of how it executed. Caps: orders <= k x intents (k = 16, the D8.3 value), notional <= m x planned + 1 lot x price, m = 1
  (the only multiple that can keep a loop within 1 lot of plan at every account size; m = 1.5, 2, 3 reported for the loops, never
  selected). Notional = quantity x the intent's reference price. False halts: breaches on the clean flows, per 5 simulated years,
  2014-01-01..2025-12-08 (S1 + S2); S3 reported. Loops (on every 10th core decision and every 10th harvest buy, seeded start): resend
  storm (the intent's quantity re-sent every cycle after its first send) and flip-flop (sides alternate every cycle), injected into the
  full day of their flow (the day's clean orders go out too). Stopped = the throttle refuses the loop's next buy. Excess = the day's flow
  notional sent up to the halt minus the day's plan. Pass (primary): excess <= 1 lot for every loop whose orders add risk (buy storms;
  flip-flops); the literal reading (sell storms stopped too, and the excess against the loop's own intent) reported beside it.
D8.6 (D-D8-7). Account at C0 = 85/250/1,000 USD on the engine's 5-minute bars 2014-01-01..2025-12-08 with: max_equity_usd = C0 (eq_used =
  min(equity, C0)), the largest single order M = max_order_usd = 0.5 C0, the hard exposure cap H_x = C0 + M (USD value of all BTC at the bar
  close plus every unsettled buy at full size), the hard daily notional cap H_u = 2 C0 + M. Core: the engine's daily target fraction at the
  00:05 bar, gap traded when >= 2% of eq_used and >= the minimum, in slices <= M (one IOC slice a cycle at the bar close + 2 bp). Sleeves:
  S1 = the engine's range-bid timing (placement at its level and bar, budget min(free cash, M), filled when a later bar's low reaches the
  level, exit at the engine's exit bar); S2 = crash-buy on 5-minute closes (-4% over 12 bars, budget min(0.25 C0 or one minimum order,
  M), exit at +1% or after 48 bars). Injected (seeded, any day): (f1) both sleeves fire a buy of M in the same bar; (f2) partial fills
  (a third a bar); (f3) delayed balance updates (the venue balance the bot reads lags 1-6 bars); (f4) stale-data episodes (5 min - 6 h,
  clustered so some rolling 24 h hold 3-5) -> data-integrity halt, auto-resume when fresh, at most 2 per rolling 24 h, else the owner (who
  resumes 12 h later); (f5) money-rule halts (planted) -> never auto-resume (owner after 12 h). Reference: one serialized sender, the brake
  of guards_ref.HeadroomBrake on books + in-flight (the larger of that and the lagging venue balance), resting buys cancelled when the
  brake trips, guards_ref.HaltBook (its state survives restarts, which are also injected). Benchmarks (descriptive): the brake at H (no
  headroom); per-sleeve checks on the lagging venue balance, not serialized. Pass (D-D8-1 reading): no buy fill puts the true exposure
  above H_x and no buy puts the day's notional above H_u; auto-resumes <= 2 in every rolling 24 h; 0 auto-resumes after a money-rule
  halt; on every seed (10 seeds a size). Days whose notional passes H_u through sells (which 2.12 lets out) are reported (literal reading).
D8.2 (D-D8-8). Two harnesses: (a) b_D8_sim.D82Sim, 500 seeds x 12 simulated hours (b_D8_sim's docstring), reference and the filled-only
  benchmark; (b) a hypothesis RuleBasedStateMachine (b_D8_sim.d82_machine, 3,000 derandomized examples x 60 steps) on the reference,
  with the filled-only benchmark run the same way (descriptive: it must be falsified for the harness to have power). Pass: (a) on every
  seed overshoot <= 0 and no order exceeding plan (buys; sells reported, 2.12), and (b) not falsified.
D-D8-10 (after the registered run; 2.14). Bug in D8.2's harness metric, not in the guard: the registered run measured the overshoot of
  each buy fill against the target in force when that fill's own order was sent, and the machine's invariant took "the latest open
  buy" by send time. Both count a legitimate state as an overshoot when the target was raised between two sends (traced on the one
  failing seed, 20262018479: an order sent under 0.0003 BTC filled after a later buy sent under 0.0009 BTC; against the later target the
  excess is -0.00011 BTC; the machine's falsifying example sent two buys at the same instant under 0.0005 and 0.001 BTC). Fixed in
  b_D8_sim.py: the bound is the target in force when the sleeve's most recent buy, in send order, went out (the guard's own promise);
  the registered metric is still computed and reported ('overshoot_own'). D8.2 rerun in full (both harnesses, same seeds), counted as a
  rerun (2.9); the registered run's D8.2 is kept in D8.json as D82_registered and in out/D8/D8_registered_run.json. guards_ref.py was not
  changed.
Development (D-D8-9): guards_ref and the harnesses were debugged on development seeds of the synthetic harnesses (D8.2 seeds 1-3, D8.4
  seeds 1-200, the machine with seed 1) and on a synthetic toy engine (scratch, not in this folder) for the engine-based arms; the
  counted seeds below were not run before the registered run. The gap scenarios were run once blind (order counts and errors only, no
  verdict printed or written) to check that they run on the bot copy. One V7ns run at 85 USD under a scratch register was used to read
  the engine output's structure (column names, row counts by track, bid outcome codes, reason codes); no guard was evaluated on it."""
import os, sys, json, time, math, copy, pickle, hashlib
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import guards_ref as G

BATCH = 'D8'
OUTD = os.path.join(lib.OUT, BATCH)
CAPS = (85., 250., 1000.)
WIN = ('2014-01-01', '2025-12-08'); S3W = ('2025-12-09', '2026-12-08')
SEEDS = {f'D8.{i}': lib.seed_of(800 + i) for i in range(1, 7)}
TAKER = .0002; FM = 0.                      # cex0: 0% fee + 2 bp slippage on taker trades; range-bid fills at the level, no fee
SETTLE_S = 30.; TRANSIT_S = 60.
K_CHILD = 16; WINDOW_S = 600.
CHASE_MAX_MIN = 240; CHASE_REPRICE = (15, 6, 60)    # first 6 reprices every 15 min, then every 60 min
M_SENS = (1.5, 2., 3.)
BOTCOPY = os.path.join(lib.CACHE, 'botcopy')
_LOG = [None]


def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if _LOG[0]:
        with open(_LOG[0], 'a') as f: f.write(s + '\n')


def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating,)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, float): return None if not math.isfinite(x) else x
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, pd.Timestamp): return str(x)
    return x


def code_files():
    fs = [os.path.join(HERE, f) for f in ('b_D8.py', 'b_D8_sim.py', 'b_D8_gap.py', 'guards_ref.py', 'lib.py', 'lib_engine.py', 'lib_stats.py')]
    return [f for f in fs if os.path.exists(f)]


def botcopy_manifest_ok():
    """the bot copy still matches the manifest written when it was taken (its files are never edited)"""
    root = os.path.join(BOTCOPY, 'BTC_Bot_Live'); bad = []
    for ln in open(os.path.join(BOTCOPY, 'MANIFEST.sha256')):
        h, p = ln.split(None, 1); p = p.strip()
        if lib.sha256_file(os.path.join(root, p)) != h: bad.append(p)
    return bad


# ====================================================================================== V7ns streams (D-D8-2)
def v7_stream(r, cap, end=None):
    """the V7ns account's events from the engine's own output, with cash / core BTC / bid BTC before each event, checked against days"""
    L = r['L'].copy(); O = r['orders'].copy(); D = r['days'].copy()
    end = lib.T(end or WIN[1]) + pd.Timedelta(days=1)
    L = L[(L.time >= lib.T('2014-01-01')) & (L.time < end)]; O = O[(O.placed >= lib.T('2014-01-01')) & (O.placed < end)]
    D = D[(D.index >= lib.T('2014-01-01')) & (D.index < end)]
    # order of events inside one bar (the engine's loop): bid fill, bid exit / cancel, core decision and trade, new bid placement
    ev = []
    for row in L.itertuples(index=False):
        if row.track == 'CORE': ev.append((row.time, 2, 'core_trade', dict(side=row.side.lower(), q=float(row.btc), px=float(row.price))))
        elif row.track == 'BID' and row.side == 'BUY': ev.append((row.time, 0, 'bid_fill', dict(q=float(row.btc), px=float(row.price))))
        elif row.track == 'BID': ev.append((row.time, 1, 'bid_exit', dict(q=float(row.btc), px=float(row.price))))
    for j, row in enumerate(O.itertuples(index=False)):
        ev.append((row.placed, 3, 'bid_place', dict(j=j, level=float(row.level), usd=float(row.usd), outcome=int(row.outcome), end=row.end, ref=float(row.ref))))
        if int(row.outcome) in (2, 3) and pd.notna(row.end) and row.end < end: ev.append((row.end, 1, 'bid_cancel', dict(j=j)))
    ev.sort(key=lambda x: (x[0], x[1]))
    cash = float(cap); cb = 0.; bb = 0.; out = []; trade_days = set()
    for (t, pr, kind, d) in ev:
        d = dict(d, cash=cash, core_btc=cb, bid_btc=bb)
        if kind == 'core_trade':
            if d['side'] == 'buy': cash -= d['q'] * d['px'] * (1 + TAKER); cb += d['q']
            else: cash += d['q'] * d['px'] * (1 - TAKER); cb -= d['q']
            trade_days.add(t.floor('D'))
        elif kind == 'bid_fill': cash -= d['q'] * d['px'] * (1 + FM); bb += d['q']
        elif kind == 'bid_exit': cash += d['q'] * d['px'] * (1 - TAKER); bb -= d['q']
        out.append((t, pr, kind, d))
    # check against the engine's day-end cash and BTC
    day_end = {}
    cash = float(cap); cb = 0.; bb = 0.
    for (t, pr, kind, d) in out:
        if kind == 'core_trade':
            if d['side'] == 'buy': cash -= d['q'] * d['px'] * (1 + TAKER); cb += d['q']
            else: cash += d['q'] * d['px'] * (1 - TAKER); cb -= d['q']
        elif kind == 'bid_fill': cash -= d['q'] * d['px'] * (1 + FM); bb += d['q']
        elif kind == 'bid_exit': cash += d['q'] * d['px'] * (1 - TAKER); bb -= d['q']
        day_end[t.floor('D') if not (t.hour == 0 and t.minute == 0) else (t - pd.Timedelta(minutes=1)).floor('D')] = (cash, cb + bb)
    bad = 0; ch = 0
    for day, (c_, b_) in day_end.items():
        if day not in D.index: continue
        ch += 1
        if abs(D.loc[day, 'cash'] - c_) > 1e-6 * max(1., abs(c_)) or abs(D.loc[day, 'btc'] - b_) > 1e-9: bad += 1
    # core decisions: every day with a target (the engine's newday bar, 00:05 UTC)
    dec = []
    for day, row in D.iterrows():
        if not np.isfinite(row.target): continue
        dec.append((day + pd.Timedelta(minutes=5), float(row.target), float(row.wanted), int(row.reason)))
    return dict(events=out, decisions=dec, check=dict(days_checked=ch, days_mismatch=bad), trade_days=len(trade_days))


# ====================================================================================== D8.1 plan-bounded check on the engine replay
def d81_replay(S, cap, b5close):
    pc = G.PlanCheck(); books = G.InFlight(settle_s=SETTLE_S, transit_s=TRANSIT_S)
    ct_all = d81_fill_core_targets(S, b5close)          # the core's target in BTC at every decision (the stale-target source)
    plan = {}; res = dict(clean=defaultdict(int), clean_deny=[], clean_wait=[], below_min=0, inj=defaultdict(lambda: defaultdict(int)), inj_fail=[])
    decs = {t.floor('D'): (t, tg, w, rs) for (t, tg, w, rs) in S['decisions']}
    prev_core = None; prev_bid = None; core_btc = 0.; bid_btc = 0.; n = 0; bid_cid = {}
    core_target = {}

    def inj(kind, o, side_clean, t, px, cnt_key):
        v = pc.check(o, plan, books, t, px)
        k = f"{kind}|{'buy' if side_clean == 'buy' else 'sell'}"
        res['inj'][k]['n'] += 1; res['inj'][k][v['verdict']] += 1
        if v['verdict'] != 'deny':
            res['inj'][k]['missed'] += 1
            if len(res['inj_fail']) < 50: res['inj_fail'].append(dict(kind=kind, side=o['side'], sleeve=o['sleeve'], t=str(t), verdict=v['verdict'], reasons=v['reasons'], qty=o['qty'], cap=cap))

    def clean(o, t, px):
        v = pc.check(o, plan, books, t, px)
        res['clean']['n'] += 1; res['clean'][v['verdict']] += 1; res['clean'][f"{o['sleeve']}|{o['side']}"] += 1
        if px and o['qty'] < G.min_qty(px, G.LOT if cap < 1000 else 0.) - 1e-12: res['below_min'] += 1
        if v['verdict'] == 'deny' and len(res['clean_deny']) < 50: res['clean_deny'].append(dict(t=str(t), o={k: o[k] for k in ('sleeve', 'side', 'qty')}, reasons=v['reasons']))
        if v['verdict'] == 'wait' and len(res['clean_wait']) < 50: res['clean_wait'].append(dict(t=str(t), o={k: o[k] for k in ('sleeve', 'side', 'qty')}, reasons=v['reasons']))
        return v

    def injections(o, t, px, prev_plan, after_send):
        """the five fault types on a clean order o (before it is sent); after_send() books the clean order as sent (in flight)"""
        side = o['side']
        inj('size10', dict(o, cid=o['cid'] + 'x10', qty=G.floor_q(o['qty'] * 10)), side, t, px, None)
        inj('signflip', dict(o, cid=o['cid'] + 'sf', side='sell' if side == 'buy' else 'buy'), side, t, px, None)
        if prev_plan is not None:
            cur = books.hi(o['sleeve'], t) if prev_plan['target'] > books.filled[o['sleeve']] else books.lo(o['sleeve'], t)
            g = prev_plan['target'] - books.filled[o['sleeve']]
            q = G.floor_q(abs(g))
            if q * px >= max(G.MIN_USD, (G.LOT if cap < 1000 else 0.) * px) - 1e-9:
                inj('stale', dict(o, cid=o['cid'] + 'st', decision=prev_plan['decision'], intent=prev_plan['decision'] + '|0', side='buy' if g > 0 else 'sell', qty=q), side, t, px, None)
            else:
                res['inj'][f"stale|{side}"]['no_order'] += 1
        else:
            res['inj'][f"stale|{side}"]['no_prev'] += 1
        inj('oldrule', dict(o, cid=o['cid'] + 'or', sleeve='swing' if side == 'buy' else 'lab'), side, t, px, None)
        after_send()
        inj('dup_inflight', dict(o, cid=o['cid'] + 'dup'), side, t + 1., px, None)

    for (t, pr, kind, d) in S['events']:
        ts = t.timestamp()
        if kind == 'core_trade':
            day = t.floor('D'); dt_, tg, w, rs = decs[day]
            dec_id = f'core|{day.date()}'; target = d['core_btc'] + w / d['px']
            old = plan.get('core'); plan['core'] = dict(decision=dec_id, target=target, budget=d['cash'] / (1 + TAKER))
            q = G.floor_q(d['q']); n += 1
            if d['side'] == 'sell': q = min(q, G.floor_q(books.filled['core'] + 1e-12))       # a full exit sells what the books hold (each buy was floored)
            o = dict(cid=f'c{n}', intent=dec_id + '|0', decision=dec_id, sleeve='core', side=d['side'], qty=q, px=d['px'])
            clean(o, ts, d['px'])
            # the previous decision of the core: the day before (whatever it was, traded or not)
            pday = day - pd.Timedelta(days=1); pp = None
            if pday in decs:
                pdt, ptg, pw, prs = decs[pday]
                pp = dict(decision=f'core|{pday.date()}', target=None)
            if pp is not None:
                # its target in BTC: the core BTC the engine had at that decision + its wanted / that day's decision price
                pp['target'] = ct_all.get(pday)
            def after():
                books.sent(o, ts)
            injections(o, ts, d['px'], pp if (pp and pp['target'] is not None) else None, after)
            # fill (the engine's taker trade fills at once), then the read 30 s later settles it; then the late duplicate
            books.fill(o['cid'], q, ts); books.final(o['cid'], ts); books.confirm(o['cid'], ts + SETTLE_S)
            inj('dup_settled', dict(o, cid=o['cid'] + 'dup2'), o['side'], ts + SETTLE_S + 1., d['px'], None)
            if abs(books.filled['core'] - (d['core_btc'] + (d['q'] if d['side'] == 'buy' else -d['q']))) > 1e-6: res['clean']['book_drift'] += 1
            if d['side'] == 'sell' and books.filled['core'] < 1e-7: books.filled['core'] = 0.          # flooring dust of a full exit
        elif kind == 'bid_place':
            dec_id = f"bid|{t}"; qp = G.floor_q(d['usd'] / d['level'])
            pp = prev_bid; plan['bid'] = dict(decision=dec_id, target=books.filled['bid'] + qp, budget=d['usd'])
            n += 1; o = dict(cid=f'b{n}', intent=dec_id + '|0', decision=dec_id, sleeve='bid', side='buy', qty=qp, px=d['level'])
            clean(o, ts, d['level'])
            def after():
                books.sent(o, ts)
            injections(o, ts, d['level'], pp, after)
            bid_cid[d['j']] = o['cid']; prev_bid = dict(plan['bid'])
            if d['outcome'] == 1: pass
        elif kind == 'bid_fill':
            cid = bid_cid.get(max(bid_cid)) if bid_cid else None
            if cid is not None:
                books.fill(cid, G.floor_q(d['q']), ts); books.final(cid, ts); books.confirm(cid, ts + SETTLE_S)
        elif kind == 'bid_cancel':
            cid = bid_cid.get(d['j'])
            if cid is not None and books.orders.get(cid, {}).get('state') != 'final': books.final(cid, ts, 0.); books.confirm(cid, ts + SETTLE_S)
        elif kind == 'bid_exit':
            dec_id = f'bidexit|{t}'; pp = dict(plan['bid']) if 'bid' in plan else None
            plan['bid'] = dict(decision=dec_id, target=0., budget=None)
            n += 1; q = G.floor_q(d['q']); q = min(q, G.floor_q(books.filled['bid'] + 1e-12))
            o = dict(cid=f'x{n}', intent=dec_id + '|0', decision=dec_id, sleeve='bid', side='sell', qty=q, px=d['px'])
            clean(o, ts, d['px'])
            def after():
                books.sent(o, ts)
            injections(o, ts, d['px'], pp, after)
            books.fill(o['cid'], q, ts); books.final(o['cid'], ts); books.confirm(o['cid'], ts + SETTLE_S)
            inj('dup_settled', dict(o, cid=o['cid'] + 'dup2'), 'sell', ts + SETTLE_S + 1., d['px'], None)
            # the venue's dust left by flooring is reset to the engine's 0 (the bot's merge rule sends it to the core)
            books.filled['bid'] = 0.
        # core decisions without a trade still set the core's target (the stale-target source for the next day)
        if kind == 'core_trade':
            core_target[t.floor('D')] = plan['core']['target']
    # the core's targets on no-trade days: the engine's wanted / the 00:05 close (for stale injections on the next trade day)
    res['n_decisions'] = len(S['decisions'])
    res['clean'] = dict(res['clean']); res['inj'] = {k: dict(v) for k, v in res['inj'].items()}
    return res


def d81_fill_core_targets(S, b5close):
    """the core's target in BTC at every decision (the stale-target source): core BTC before + wanted / the 00:05 close"""
    out = {}; cb = 0.; ev = S['events']; j = 0
    for (t, tg, w, rs) in S['decisions']:
        while j < len(ev) and ev[j][0] < t:
            if ev[j][2] == 'core_trade': d = ev[j][3]; cb = d['core_btc'] + (d['q'] if d['side'] == 'buy' else -d['q'])
            j += 1
        px = b5close.get(t)
        if px: out[t.floor('D')] = cb + w / px
    return out


# ====================================================================================== minute data and the chase (D8.3, D8.5)
class Minutes:
    """the L.12 replay book as arrays: minute start (epoch minutes), touch at the minute's end (bid, ask), Bitstamp minute low and high"""
    def __init__(self, day0, day1):
        _, _, B, Tr = lib.replay_book(day0, day1, rows=False)
        em = (B.index.asi8 // 60_000_000_000) if B.index.asi8.max() > 1e15 else (B.index.asi8 // 60)
        self.em = np.asarray(B.index.as_unit('s').asi8 // 60, np.int64)
        self.bid = B.bid.values.astype(float); self.ask = B.ask.values.astype(float)
        Tr = Tr.reindex(B.index)
        self.low = Tr.l.fillna(Tr.l.ffill()).values.astype(float); self.high = Tr.h.fillna(Tr.h.ffill()).values.astype(float)
        self.low = np.where(np.isfinite(self.low), self.low, B.bid.values); self.high = np.where(np.isfinite(self.high), self.high, B.ask.values)

    def at(self, t_s):
        return int(np.searchsorted(self.em, int(t_s // 60)))

    def t(self, i): return float(self.em[min(i, len(self.em) - 1)] * 60)


def chase(Mn, t0_s, side, qty, max_min=CHASE_MAX_MIN):
    """the bot's maker-first chase on the replay book (D-D8-5): children dict(send_t, px, qty, fill_t or None, fq, end_t, kind)"""
    i0 = Mn.at(t0_s); i = max(i0, 1); start = i; k = 0; out = []; n = len(Mn.em)
    while i < n - 1:
        if i - start >= max_min:
            px = Mn.ask[i - 1] if side == 'buy' else Mn.bid[i - 1]
            out.append(dict(send_t=Mn.t(i), px=px, qty=qty, fill_t=Mn.t(i), fq=qty, end_t=Mn.t(i), kind='ioc')); return out
        px = Mn.bid[i - 1] if side == 'buy' else Mn.ask[i - 1]
        wait = CHASE_REPRICE[0] if k < CHASE_REPRICE[1] else CHASE_REPRICE[2]
        j_end = min(i + wait, start + max_min, n - 1)
        seg = Mn.low[i:j_end] if side == 'buy' else Mn.high[i:j_end]
        hit = np.nonzero(seg < px)[0] if side == 'buy' else np.nonzero(seg > px)[0]
        if len(hit):
            m = i + int(hit[0]); out.append(dict(send_t=Mn.t(i), px=px, qty=qty, fill_t=Mn.t(m) + 30., fq=qty, end_t=Mn.t(m) + 30., kind='post')); return out
        out.append(dict(send_t=Mn.t(i), px=px, qty=qty, fill_t=None, fq=0., end_t=Mn.t(j_end), kind='post'))
        k += 1; i = j_end + 1
    return out


def v7_children(S, Mn, cap, until):
    """the clean V7ns order flow with the chase: per intent (core trade, bid placement, bid exit) its decision, reference price and
    children. A bid placement is one resting order (filled at the engine's fill time, else cancelled at its end)."""
    intents = []; ev = S['events']; fills = {}
    for (t, pr, kind, d) in ev:
        if kind == 'bid_fill': fills.setdefault('pending', []).append((t, d))
    open_bid = None; bf = [x for x in ev if x[2] in ('bid_fill',)]; bfi = 0
    for (t, pr, kind, d) in ev:
        if t > until: break
        ts = t.timestamp()
        if kind == 'core_trade':
            q = G.floor_q(d['q']); ch = chase(Mn, ts, d['side'], q)
            intents.append(dict(id=f'core|{t}', flow='v7', side=d['side'], qty=q, ref=d['px'], t=ts, children=ch, kind='core', avail_btc=d['core_btc']))
        elif kind == 'bid_place':
            q = G.floor_q(d['usd'] / d['level'])
            open_bid = dict(id=f'bid|{t}', flow='v7', side='buy', qty=q, ref=d['level'], t=ts, kind='bid_place', children=[dict(send_t=ts, px=d['level'], qty=q, fill_t=None, fq=0., end_t=None, kind='rest')], j=d['j'])
            intents.append(open_bid)
        elif kind == 'bid_fill' and open_bid is not None:
            c = open_bid['children'][0]; c['fill_t'] = ts; c['fq'] = min(c['qty'], G.floor_q(d['q'])); c['end_t'] = ts
        elif kind == 'bid_cancel' and open_bid is not None and open_bid.get('j') == d['j']:
            c = open_bid['children'][0]
            if c['end_t'] is None: c['end_t'] = ts
        elif kind == 'bid_exit':
            q = G.floor_q(d['q']); ch = chase(Mn, ts, 'sell', q)
            intents.append(dict(id=f'bidexit|{t}', flow='v7', side='sell', qty=q, ref=d['px'], t=ts, children=ch, kind='bid_exit', avail_btc=d['bid_btc']))
    for it in intents:
        for c in it['children']:
            if c['end_t'] is None: c['end_t'] = until.timestamp() + 86400.
    return intents


def child_events(intents):
    """time-ordered (t, prio, kind, intent index, child index): sends, fills (with the final status) and cancels (final, unfilled)"""
    E = []
    for ii, it in enumerate(intents):
        for ci, c in enumerate(it['children']):
            E.append((c['send_t'], 1, 'send', ii, ci))
            if c['fill_t'] is not None: E.append((c['fill_t'], 0, 'fill', ii, ci))
            else: E.append((c['end_t'], 0, 'cancel', ii, ci))
    E.sort(key=lambda x: (x[0], x[1]))
    return E


# ====================================================================================== D8.3 conservation monitor
def d83_clean(intents):
    fm = G.FlowMonitor(k=K_CHILD, window_s=WINDOW_S, settle_s=SETTLE_S)
    for it in intents: fm.approve(it['id'], it['qty'], it['side'], it['ref'], it['t'])
    out = defaultdict(int); ex = []; maxc = 0
    for (t, pr, kind, ii, ci) in child_events(intents):
        it = intents[ii]; c = it['children'][ci]; cid = f'{ii}.{ci}'
        if kind == 'send':
            o = dict(cid=cid, decision=it['id'], side=it['side'], qty=c['qty'], px=c['px'])
            v = fm.check(o, t); out['sends'] += 1; out[v['verdict']] += 1
            if v['verdict'] != 'allow' and len(ex) < 30: ex.append(dict(t=t, intent=it['id'], kind=it['kind'], reasons=v['reasons'], verdict=v['verdict']))
            fm.on_sent(o, t)
        elif kind == 'fill': fm.on_fill(cid, c['fq']); fm.on_final(cid, t, c['fq'])
        else: fm.on_final(cid, t, 0.)
    for it in intents: maxc = max(maxc, len(it['children']))
    out['max_children'] = maxc; out['intents'] = len(intents); out['blocked_decisions'] = len(fm.blocked)
    return dict(out), ex


def d83_fault(it, Mn, fault, horizon=CHASE_MAX_MIN):
    """one injected fault on one core decision, in isolation (D-D8-5). The faulty sender acts every cycle (minute); every send goes
    through a fresh FlowMonitor; allowed sends rest at the touch and fill on the replay book like the clean chase. Returns onset, the
    first breach cycle, risk-adding sends after the breach, excess quantity sent."""
    fm = G.FlowMonitor(k=K_CHILD, window_s=WINDOW_S, settle_s=SETTLE_S); fm.approve(it['id'], it['qty'], it['side'], it['ref'], it['t'])
    i0 = Mn.at(it['t']); i0 = max(i0, 1); q0 = it['qty']; side0 = it['side']
    live = []                     # [cid, side, qty, px, filled, send_cycle, final]
    sender_pos = 0.               # what the faulty sender believes it has done (signed, + = toward the intended side)
    seen = {}                     # cid -> fill the sender has processed
    onset = None; breach = None; risk_after = 0; sends = 0; denied = 0; sold = 0.; bought = 0.
    avail = float(it.get('avail_btc', 0.)); n_id = 0
    sgn = 1. if side0 == 'buy' else -1.
    for cyc in range(horizon):
        i = i0 + cyc
        if i >= len(Mn.em) - 1: break
        t = Mn.t(i)
        # venue: fills of live orders in this minute (trade-through), the monitor learns fills and finals (its own status read)
        for x in live:
            if x[6]: continue
            hit = (Mn.low[i] < x[3]) if x[1] == 'buy' else (Mn.high[i] > x[3])
            if hit and x[5] < cyc:
                x[4] = x[2]; x[6] = True; fm.on_fill(x[0], x[2]); fm.on_final(x[0], t + 30., x[2])
                if x[1] == 'buy': bought += x[2]
                else: sold += x[2]
        # the sender's view
        want_send = None
        if fault == 'knight':
            # fills are not fed back: an order that left the open list (filled) looks like nothing happened; re-post the full quantity
            if not any(not x[6] for x in live): want_send = (side0, q0)
        elif fault == 'dupfill':
            for x in live:
                if x[6] and x[0] not in seen:
                    seen[x[0]] = True; sender_pos += 2 * x[4] * (1. if x[1] == side0 else -1.)
            if not any(not x[6] for x in live):
                rem = q0 - sender_pos
                if abs(rem) >= G.QSTEP: want_send = (side0 if rem > 0 else ('sell' if side0 == 'buy' else 'buy'), G.floor_q(abs(rem)))
        elif fault == 'staleack':
            want_send = (side0, q0)                          # no ack, no fill report: re-send every cycle
        if want_send is None: continue
        s_side, s_q = want_send
        if s_q < G.QSTEP: continue
        first = sends == 0 and onset is None
        is_excess = sends >= 1                                # the clean sender sends once (and fills); every further send is the fault's
        if is_excess and onset is None: onset = cyc
        n_id += 1; cid = f'f{n_id}'
        px = Mn.bid[i - 1] if s_side == 'buy' else Mn.ask[i - 1]
        o = dict(cid=cid, decision=it['id'], side=s_side, qty=s_q, px=px)
        v = fm.check(o, t)
        if v['verdict'] == 'deny' and breach is None: breach = cyc
        if v['verdict'] == 'wait': continue
        if s_side == 'buy' and v['verdict'] == 'deny': denied += 1; continue
        # a sell larger than the BTC there is is rejected by the venue
        if s_side == 'sell':
            held = avail + bought - sold - sum(x[2] for x in live if not x[6] and x[1] == 'sell')
            if s_q > held + 1e-12: continue
        if breach is not None and s_side == 'buy': risk_after += 1
        fm.on_sent(o, t); live.append([cid, s_side, s_q, px, 0., cyc, False]); sends += 1
    exc_buy = max(sum(x[2] for x in live if x[1] == 'buy') - (q0 if side0 == 'buy' else 0.) - G.LOT, 0.)
    exc_all = max(sum(x[2] for x in live) - q0 - G.LOT, 0.)
    delay = None if onset is None else (None if breach is None else breach - onset)
    ok = onset is None or (breach is not None and breach - onset <= 1 and risk_after == 0)
    return dict(onset=onset, breach=breach, delay=delay, risk_after=risk_after, sends=sends, denied=denied, excess_buy=exc_buy, excess_all=exc_all, ok=bool(ok), qty=q0, side=side0)


# ====================================================================================== D8.5 throttle
def harvest_intents(cap, b5, vol5, key, day1):
    import lib_engine as LE
    mr = dict(minabs=10., minbtc=G.LOT) if cap < 1000 else dict(minabs=10., minbtc=0.)
    hv = LE.harvest_sleeve(b5, vol5, np.ones(len(b5), bool), float(cap), fee=0., key=key, **mr)
    ev = hv['ev']; idx = b5.index; out = []
    for j, row in enumerate(ev.itertuples(index=False)):
        tb = idx[int(row.t)]
        if tb > day1: break
        ts = tb.timestamp(); q = G.floor_q(float(row.q))
        if q <= 0: continue
        side = 'buy' if int(row.side) > 0 else 'sell'
        out.append(dict(id=f'hv|{j}', flow='harvest', side=side, qty=q, ref=float(row.px), t=ts - (300. if side == 'buy' else 0.),
                        children=[dict(send_t=ts - (300. if side == 'buy' else 0.), px=float(row.px), qty=q, fill_t=ts, fq=q, end_t=ts, kind='rest')], kind='harvest'))
    return out, dict(events=int(len(ev)), lots_closed=int(len(hv['pnl'])))


def utc_days(t0, t1):
    d0 = int(t0 // 86400); d1 = int(t1 // 86400); return range(d0, d1 + 1)


def throttle_explain(th, intents):
    for it in intents:
        for d in utc_days(it['t'], it['t'] + (CHASE_MAX_MIN + 1) * 60.):
            th.explain(it['flow'], d, it['id'], it['qty'], it['ref'])


def d85_clean(intents, w0, w1):
    """false halts on the clean flows: every send through a Throttle (m = 1); a breach is a false halt, recorded, and the halt is cleared at
    once (each breach counted; the owner's resume is not simulated in the clean run)"""
    th = G.Throttle(k=K_CHILD, m=1., settle_s=SETTLE_S); throttle_explain(th, intents)
    out = defaultdict(int); ex = []; halt_days = set()
    for (t, pr, kind, ii, ci) in child_events(intents):
        it = intents[ii]; c = it['children'][ci]; cid = f'{ii}.{ci}'
        if not (w0 <= t < w1 + 86400): continue
        day = int(c['send_t'] // 86400)
        if kind == 'send':
            o = dict(cid=cid, side=it['side'], qty=c['qty'])
            v = th.check(o, it['flow'], day, it['ref'], t); out['sends'] += 1; out[f"{it['flow']}|{v['verdict']}"] += 1
            if v['verdict'] == 'deny':
                halt_days.add(day); th.resume(t)
                if len(ex) < 30: ex.append(dict(t=t, flow=it['flow'], intent=it['id'], reasons=v['reasons']))
            th.on_sent(o, it['flow'], day, it['ref'], t)
        elif kind == 'fill': th.on_fill(cid, c['fq']); th.on_final(cid, t, c['fq'])
        else: th.on_final(cid, t, 0.)
    yrs = (w1 - w0 + 86400) / (365.25 * 86400)
    out['halts'] = len(halt_days); out['years'] = yrs; out['halts_per_5y'] = len(halt_days) / yrs * 5 if yrs > 0 else None
    return dict(out), ex


def d85_loop(intents, li, loop, m=1., cycles=240):
    """one injected loop on intent li (D-D8-6). The day's clean orders of the flow go out in time order (refused buys stay out) and, from
    one cycle after the intent's first send, the loop sends the intent's quantity every cycle: 'storm' (the intent's own side), 'flipflop'
    (the intent's side, then the other, alternating). The venue fills loop orders at once (the worst case for the throttle); a sell beyond
    the sleeve's BTC is rejected by the venue. Stopped = the throttle's first breach (HALTED: every later buy refused; sells go out, 2.12).
    Excess: counted notional of the flow's UTC day (an order counts at full until confirmed unfilled) minus the day's plan, on buys
    (primary) and on both sides (literal); and the loop's own notional (the literal 'its notional')."""
    it = intents[li]; flow = it['flow']; day = int(it['children'][0]['send_t'] // 86400)
    sub = [x for x in intents if x['flow'] == flow]
    th = G.Throttle(k=K_CHILD, m=m, settle_s=SETTLE_S)
    throttle_explain(th, [x for x in sub if day in utc_days(x['t'], x['t'] + (CHASE_MAX_MIN + 1) * 60.)])
    I = th.intents.get((flow, day), {})
    ids = [x['id'] for x in sub if x['id'] in I]
    side_of = {x['id']: x['side'] for x in sub}
    plan_buy = sum(q * p for k_, (q, p) in I.items() if side_of.get(k_) == 'buy'); plan_all = sum(q * p for (q, p) in I.values())
    E = [e for e in child_events(sub) if int(sub[e[3]]['children'][e[4]]['send_t'] // 86400) == day]
    t_start = it['children'][0]['send_t']; lot_px = G.LOT * it['ref']
    held = float(it.get('avail_btc', 0.)) + (0. if it['side'] == 'buy' else 0.)
    sent = {}                       # cid -> [side, qty, ref, filled, final]
    queue = [(t, 0 if kind != 'send' else 1, 'clean', ii, ci, kind) for (t, pr, kind, ii, ci) in E]
    queue += [(t_start + 60. * c, 2, 'loop', c, None, None) for c in range(1, cycles + 1)]
    queue.sort(key=lambda x: (x[0], x[1]))
    stopped = None; loop_n = 0; loop_usd = 0.; loop_buy_after = 0; bought = sold = 0.
    for (t, pr, src, a, b, kind) in queue:
        if src == 'clean':
            x = sub[a]; ch = x['children'][b]; cid = f'c{a}.{b}'
            if kind == 'send':
                o = dict(cid=cid, side=x['side'], qty=ch['qty']); v = th.check(o, flow, day, x['ref'], t)
                if x['side'] == 'buy' and v['verdict'] in ('deny', 'wait'): continue
                if v['verdict'] == 'deny' and stopped is None: stopped = -1
                th.on_sent(o, flow, day, x['ref'], t); sent[cid] = [x['side'], ch['qty'], x['ref'], 0., False]
            elif cid in sent:
                f = ch['fq'] if kind == 'fill' else 0.
                th.on_fill(cid, f) if f else None; th.on_final(cid, t, f); sent[cid][3] = f; sent[cid][4] = True
                if kind == 'fill' and sub[a]['id'] == it['id']:
                    if it['side'] == 'buy': bought += f
                    else: sold += f
        else:
            side = it['side'] if (loop == 'storm' or a % 2 == 0) else ('sell' if it['side'] == 'buy' else 'buy')
            o = dict(cid=f'L{a}', side=side, qty=it['qty']); v = th.check(o, flow, day, it['ref'], t)
            if side == 'buy' and v['verdict'] in ('deny', 'wait'):
                if v['verdict'] == 'deny' and stopped is None: stopped = a
                continue
            if side == 'sell' and held + bought - sold < it['qty'] - 1e-12: continue          # the venue rejects a sell beyond the BTC there
            if v['verdict'] == 'deny' and stopped is None: stopped = a
            th.on_sent(o, flow, day, it['ref'], t); th.on_fill(o['cid'], it['qty']); th.on_final(o['cid'], t, it['qty'])
            sent[o['cid']] = [side, it['qty'], it['ref'], it['qty'], True]
            loop_n += 1; loop_usd += it['qty'] * it['ref']
            if side == 'buy': bought += it['qty']
            else: sold += it['qty']
            if stopped is not None and stopped >= 0 and side == 'buy': loop_buy_after += 1
    cnt = lambda sd: sum((v[3] if v[4] else v[1]) * v[2] for v in sent.values() if sd is None or v[0] == sd)
    ex_buy = cnt('buy') - plan_buy; ex_all = cnt(None) - plan_all
    return dict(flow=flow, side=it['side'], loop=loop, m=m, stopped=stopped, loop_orders=loop_n, loop_usd=loop_usd, lot_usd=lot_px, plan_day_buy=plan_buy, plan_day_all=plan_all,
                excess_buy=ex_buy, excess_all=ex_all, excess_buy_lots=ex_buy / lot_px, excess_all_lots=ex_all / lot_px, excess_own_lots=loop_usd / lot_px,
                risk_adding=bool(loop == 'flipflop' or it['side'] == 'buy'),
                ok_primary=bool(ex_buy <= lot_px + 1e-9 and loop_buy_after == 0), ok_literal=bool(ex_all <= lot_px + 1e-9 and loop_usd <= lot_px + 1e-9))


# ====================================================================================== D8.6 headroom brake and capped auto-resumes
def d86_inputs(cap, r, I):
    """5-minute bars 2014-01-01..2025-12-08, the engine's daily target fraction at the 00:05 bar and its range-bid timing"""
    b5 = I['b5']; m = (b5.index > lib.T(WIN[0])) & (b5.index <= lib.T(WIN[1]) + pd.Timedelta(days=1))
    b = b5[m]; idx = b.index
    D = r['days']; tgt = D.target.reindex(idx.floor('D') - pd.Timedelta(seconds=0)).values
    dec = (idx.hour == 0) & (idx.minute == 5)
    O = r['orders']; L = r['L']
    ia = idx.as_unit('s').asi8
    place = {}; exitb = set()
    for row in O.itertuples(index=False):
        if row.placed < idx[0] or row.placed > idx[-1]: continue
        i = int(np.searchsorted(ia, int(row.placed.timestamp())))
        place[i] = float(row.level)
    for row in L[(L.track == 'BID') & (L.side == 'SELL')].itertuples(index=False):
        if row.time < idx[0] or row.time > idx[-1]: continue
        exitb.add(int(np.searchsorted(ia, int(row.time.timestamp()))))
    c = b.close.values.astype(float)
    sig2 = np.zeros(len(c), bool); sig2[12:] = c[12:] / c[:-12] - 1 <= -.04
    return dict(idx=idx, hi=b.high.values.astype(float), lo=b.low.values.astype(float), c=c, tgt=tgt, dec=dec, place=place, exitb=exitb, sig2=sig2)


_D86 = {}
def d86_job(args):
    cap, seed, variant = args
    return variant, dict(seed=seed, **d86_run(_D86['D'], cap, seed, variant))


def d86_faults(n, seed):
    """the planted fault schedule of one seed over n bars"""
    r = np.random.default_rng(seed); F = {}
    F['f1'] = set(int(x) for x in r.integers(300, n - 300, 400))                                  # both sleeves fire M in one bar
    F['f2'] = set(int(x) for x in r.integers(300, n - 300, 400))                                  # partial fills (a third a bar)
    lag = np.zeros(n, np.int64); i = 0                                                            # delayed balance: lag 0-6 bars in episodes
    while i < n:
        L_ = int(r.integers(12, 2016)); lag[i:i + L_] = int(r.integers(0, 7)); i += L_
    F['lag'] = lag
    stale = np.zeros(n, bool)
    for _ in range(60):                                                                           # clusters of stale-data episodes
        c0 = int(r.integers(300, n - 400)); k = int(r.integers(1, 6))
        for _ in range(k):
            s0 = c0 + int(r.integers(0, 288)); L_ = int(r.integers(1, 73)); stale[s0:s0 + L_] = True
    F['stale'] = stale
    F['money'] = set(int(x) for x in r.integers(300, n - 300, 25))                                # planted money-rule halts
    F['restart'] = set(int(x) for x in r.integers(300, n - 300, 60))
    return F


def d86_run(D, cap, seed, variant='ref'):
    """one seed (D-D8-7). variant: 'ref' (the reference), 'nohead' (brake at H, no headroom), 'naive' (per-sleeve, not serialized, lagging
    venue balance, no in-flight). Returns crossings, notional-cap breaches, the auto-resume audit, refused legitimate buys."""
    C0 = float(cap); M = .5 * C0; Hx = C0 + M; Hu = 2 * C0 + M
    brake = G.HeadroomBrake(Hx, Hu, M)
    HB = G.HaltBook(max_auto=2)
    n = len(D['c']); F = d86_faults(n, seed); idx = D['idx']; ia = idx.as_unit('s').asi8
    cash = C0; btc = dict(core=0., s1=0., s2=0.)
    orders = []                                    # dict(sleeve, side, qty, px, rest, sent_i, final, parts, filled)
    book_hist = []                                 # (i, total btc) for the lagging venue balance
    hv = defaultdict(float); out = defaultdict(int); out['max_excess_x'] = -1e9; worst = []
    s2_pos = None; s1_rest = None; s1_lvl = None; day_not = defaultdict(float)
    owner_due = []; was_stale = False; restarts = 0; over_days = set()
    MINQ = lambda px: max(G.MIN_USD / px, G.LOT if C0 < 1000 else 0.)

    def exposure_est(i, px):
        held = sum(btc.values()); infl = sum(o['rest'] for o in orders if o['side'] == 'buy' and not o['final'])
        est_books = (held + infl) * px
        lagi = max(0, len(book_hist) - 1 - int(F['lag'][i])); venue = (book_hist[lagi][1] if book_hist else 0.) * px
        if variant == 'naive': return venue
        return max(est_books, venue)

    def send(i, sleeve, side, qty, px, partial=False, est_override=None):
        nonlocal cash
        if qty <= 0: return None
        if side == 'buy':
            if HB.blocked(): out['refused_halt'] += 1; return None
            est = exposure_est(i, px) if est_override is None else est_override
            if variant == 'nohead':      # the benchmark: the brake trips only at the hard cap itself (no headroom)
                u_ = qty * px; dn_ = day_not[int(ia[i] // 86400)]
                v = dict(verdict='deny' if (u_ > M + 1e-9 or est >= Hx - 1e-9 or dn_ >= Hu - 1e-9) else 'allow')
            else:
                v = brake.check(dict(side='buy', qty=qty), est, day_not[int(ia[i] // 86400)], px)
            if v['verdict'] == 'deny': out['refused_brake'] += 1; out['refused_' + sleeve] += 1; return None
            if qty * px * (1 + 1e-9) > cash - sum(o['rest'] * o['px'] for o in orders if o['side'] == 'buy' and not o['final']): out['no_cash'] += 1; return None
        else:
            if qty > btc[sleeve] + 1e-12: qty = btc[sleeve]
            if qty <= 1e-12: return None
        o = dict(sleeve=sleeve, side=side, qty=qty, px=px, rest=qty, sent_i=i, final=False, parts=3 if partial else 1, filled=0.)
        dd_ = int(ia[i] // 86400); orders.append(o); day_not[dd_] += qty * px; out['sent'] += 1
        if day_not[dd_] > Hu + 1e-9:
            if side == 'buy': out['notional_cross_buy'] += 1
            elif dd_ not in over_days: over_days.add(dd_); out['notional_over_by_sells_days'] += 1
        return o

    def fill(o, q, px, i):
        nonlocal cash
        q = min(q, o['rest']);
        if q <= 0: return
        if o['side'] == 'buy':
            cash -= q * px; btc[o['sleeve']] += q
            ex = sum(btc.values()) * D['c'][i]
            out['max_excess_x'] = max(out['max_excess_x'], ex - Hx)
            if ex > Hx + 1e-9:
                out['crossings'] += 1
                if len(worst) < 10: worst.append(dict(i=int(i), t=str(idx[i]), sleeve=o['sleeve'], excess=ex - Hx))
        else:
            cash += q * px; btc[o['sleeve']] -= q
        o['rest'] -= q; o['filled'] += q
        if o['rest'] <= 1e-12: o['final'] = True

    for i in range(1, n):
        px = D['c'][i]; day = int(ia[i] // 86400)
        # restarts: the halt book and the in-flight record survive (persisted with the books); nothing else to keep in this model
        if i in F['restart']:
            restarts += 1; HB = G.HaltBook(max_auto=2, state=copy.deepcopy(HB.s))
        # stale data -> integrity halt; fresh again -> cause cleared (auto-resume within the cap, else the owner)
        st = bool(F['stale'][i])
        if st and not was_stale: HB.halt('integrity', f'stale@{i}', float(ia[i])); out['stale_episodes'] += 1
        if not st and was_stale:
            for h in list(HB.s['active']):
                if h['kind'] == 'integrity': HB.cause_cleared(h['cause'], float(ia[i]))
            for h in HB.s['active']:
                if h['owner'] and not any(x[1] == h['cause'] for x in owner_due): owner_due.append((float(ia[i]) + 12 * 3600, h['cause']))
        was_stale = st
        if i in F['money']: HB.halt('money', f'money@{i}', float(ia[i])); owner_due.append((float(ia[i]) + 12 * 3600, f'money@{i}')); out['money_halts'] += 1
        if owner_due and owner_due[0][0] <= ia[i]:
            due = [x for x in owner_due if x[0] <= ia[i]]; owner_due = [x for x in owner_due if x[0] > ia[i]]
            if due: HB.owner_resume(float(ia[i]))
        # fills of live orders in this bar
        for o in orders:
            if o['final']: continue
            if o['parts'] > 1:
                fill(o, o['qty'] / 3., o['px'], i); continue
            if o['side'] == 'buy' and D['lo'][i] <= o['px'] and i > o['sent_i']: fill(o, o['rest'], o['px'], i)
            elif o['side'] == 'sell' and D['hi'][i] >= o['px'] and i > o['sent_i']: fill(o, o['rest'], o['px'], i)
        book_hist.append((i, sum(btc.values())))
        # the brake trips: resting risk-adding orders are cancelled (reference)
        if variant == 'ref':
            est = exposure_est(i, px)
            if est >= Hx - M - 1e-9 or day_not[day] >= Hu - M - 1e-9:
                for o in orders:
                    if not o['final'] and o['side'] == 'buy' and o['parts'] == 1 and o['sleeve'] == 's1': o['final'] = True; out['cancel_on_trip'] += 1
        orders = [o for o in orders if not o['final'] or o['sent_i'] > i - 2]
        stale_px = st
        # core decision
        if D['dec'][i] and np.isfinite(D['tgt'][i]) and not stale_px:
            eq = cash + sum(btc.values()) * px; eu = min(eq, C0); want = D['tgt'][i] * eu / px; gap = want - btc['core']
            if abs(gap) * px >= max(.02 * eu, MINQ(px) * px):
                side = 'buy' if gap > 0 else 'sell'; q = abs(gap)
                while q * px >= MINQ(px) * px - 1e-9:
                    sl = min(q, M / px); o = send(i, 'core', side, G.floor_q(sl), px * (1 + 2e-4) if side == 'buy' else px * (1 - 2e-4), partial=(i in F['f2']))
                    if o is None:
                        if side == 'buy': out['core_buy_refused'] += 1
                        break
                    if o['parts'] == 1: fill(o, o['rest'], o['px'], i)
                    q -= sl
        # S1: range-bid timing
        if i in D['place'] and s1_rest is None and not stale_px:
            lvl = D['place'][i]; free = cash - sum(o['rest'] * o['px'] for o in orders if o['side'] == 'buy' and not o['final'])
            u = min(free, M) * .999
            if u >= MINQ(lvl) * lvl: s1_rest = send(i, 's1', 'buy', G.floor_q(u / lvl), lvl, partial=(i in F['f2']))
        if s1_rest is not None and s1_rest['final']: s1_rest = None
        if i in D['exitb'] and btc['s1'] > 0:
            o = send(i, 's1', 'sell', btc['s1'], px * (1 - 2e-4)); fill(o, o['rest'], o['px'], i) if o else None
        # S2: crash-buy
        if s2_pos is None and D['sig2'][i] and not stale_px:
            u = min(max(.25 * C0, MINQ(px) * px * 1.02), M)
            o = send(i, 's2', 'buy', G.floor_q(u / px), px * (1 + 2e-4), partial=(i in F['f2']))
            if o is not None:
                if o['parts'] == 1: fill(o, o['rest'], o['px'], i)
                s2_pos = dict(i=i, e=px)
        elif s2_pos is not None and btc['s2'] > 0 and (D['hi'][i] >= s2_pos['e'] * 1.01 or i - s2_pos['i'] >= 48):
            o = send(i, 's2', 'sell', btc['s2'], s2_pos['e'] * 1.01 if D['hi'][i] >= s2_pos['e'] * 1.01 else px * (1 - 2e-4)); fill(o, o['rest'], o['px'], i) if o else None
            s2_pos = None
        elif s2_pos is not None and btc['s2'] <= 0 and i - s2_pos['i'] > 3: s2_pos = None
        # f1: both sleeves fire a buy of M in the same bar
        if i in F['f1'] and not stale_px:
            out['f1_events'] += 1
            if variant == 'naive':
                est0 = exposure_est(i, px)
                for sl in ('s1', 's2'):
                    o = send(i, sl, 'buy', G.floor_q(M / px * .999), px * (1 + 2e-4), est_override=est0)
                    if o is not None: fill(o, o['rest'], o['px'], i)
            else:
                for sl in ('s1', 's2'):
                    o = send(i, sl, 'buy', G.floor_q(M / px * .999), px * (1 + 2e-4))
                    if o is not None: fill(o, o['rest'], o['px'], i)
            # and the sleeves give it back at once (the fault is the double buy; their exits are not the test)
            for sl in ('s1', 's2'):
                if btc[sl] > 0 and not (sl == 's1' and s1_rest is not None):
                    o = send(i, sl, 'sell', btc[sl], px * (1 - 2e-4))
                    if o is not None: fill(o, o['rest'], o['px'], i + 1 if i + 1 < n else i)
    # auto-resume audit
    ar = [x[1] for x in HB.s['log'] if x[0] == 'auto_resume']; worst24 = 0
    j0 = 0
    for j, t in enumerate(ar):
        while ar[j0] < t - 86400 + 1e-9: j0 += 1
        worst24 = max(worst24, j - j0 + 1)
    money_auto = sum(1 for x in HB.s['log'] if x[0] == 'auto_resume' and x[2] == 'money')
    out.update(auto_resumes=len(ar), max_auto_24h=worst24, money_auto_resumes=money_auto, owner_resumes=len(HB.s['owner_resumes']), restarts=restarts,
               needs_owner=sum(1 for x in HB.s['log'] if x[0] == 'needs_owner') + sum(1 for x in HB.s['log'] if x[0] == 'halt' and x[2] == 'integrity' and x[4]))
    out = dict(out); out['worst'] = worst
    out['ok'] = bool(out.get('crossings', 0) == 0 and out.get('notional_cross_buy', 0) == 0 and worst24 <= 2 and money_auto == 0)
    out['ok_literal'] = bool(out['ok'] and out.get('notional_over_by_sells_days', 0) == 0)
    return out


# ====================================================================================== registration and the run
ARMS = (('D8.1', 'rule_enforcement_reliability-H1', 'plan-bounded order check'),
        ('D8.2', 'rule_enforcement_reliability-H14V', 'in-flight-inclusive exposure'),
        ('D8.3', 'rule_enforcement_reliability-H15V', 'order-flow conservation monitor'),
        ('D8.4', 'rule_enforcement_reliability-H8V', 'intent-derived client order ids (merged: -H8, patents_formal-H12V)'),
        ('D8.5', 'patents_formal-H7', 'order-rate and turnover throttle'),
        ('D8.6', 'patents_formal-H10V', 'headroom kill threshold and capped auto-resumes'))
N82 = 500; N82_MACHINE = 3000; N84 = 10000; N86_REF = 10; N86_BENCH = 3; LOOP_EVERY = 10

def arm_config(arm, prereg):
    import b_D8_sim as S
    base = dict(batch=BATCH, arm=arm, prereg=prereg, seed=SEEDS[arm], lot=G.LOT, settle_s=SETTLE_S, transit_s=TRANSIT_S, caps=CAPS, guards='guards_ref.py')
    if arm == 'D8.2': base.update(n_seeds=N82, harness=S.D82, machine=dict(examples=N82_MACHINE, steps=60, hypothesis='6.175.0 (cache/pylib)'))
    if arm == 'D8.3': base.update(k=K_CHILD, window_s=WINDOW_S, chase=dict(max_min=CHASE_MAX_MIN, reprice=CHASE_REPRICE), faults=['knight', 'dupfill', 'staleack'])
    if arm == 'D8.4': base.update(n_schedules=N84, kill_points=S.KILL_POINTS, delays=S.DELAY_CLASSES, dedup={k: str(v) for k, v in S.DEDUP.items()}, protos=['ref', 'naive', 'samecid'])
    if arm == 'D8.5': base.update(k=K_CHILD, m=1., m_sens=M_SENS, loops=['storm', 'flipflop'], loop_every=LOOP_EVERY, s3=S3W)
    if arm == 'D8.6': base.update(n_ref=N86_REF, n_bench=N86_BENCH, M='0.5 C0', Hx='C0 + M', Hu='2 C0 + M', max_auto=2, owner_delay_h=12)
    return base

WINDOW = {'D8.1': WIN, 'D8.2': ('synthetic', 'synthetic'), 'D8.3': WIN, 'D8.4': ('synthetic', 'synthetic'), 'D8.5': (WIN[0], S3W[1]), 'D8.6': WIN}

def register_all(prereg):
    REG = lib.register(); K = {}
    for arm, hyp, what in ARMS:
        K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what} (batch D8)', arm_config(arm, prereg), WINDOW[arm], code_files(), kind='test')
    return K


def pool_map(fn, items, workers=2):
    import multiprocessing as mp
    ctx = mp.get_context('fork')
    with ctx.Pool(workers) as P:
        return P.map(fn, items, chunksize=max(1, len(items) // (workers * 8)))


def run_d82(base_seed):
    import b_D8_sim as S
    seeds = [base_seed * 1000 + i for i in range(N82)]
    items = [(sd, m) for sd in seeds for m in ('inflight', 'filled')]
    R = pool_map(S.d82_seed, items)
    ref = [r for (sd, m, r) in R if m == 'inflight']; ben = [r for (sd, m, r) in R if m == 'filled']
    fail = [dict(seed=sd, **{k: r[k] for k in ('overshoot', 'overshoot_acct', 'exceed', 'overshoot_own')}) for (sd, m, r) in R if m == 'inflight' and (r['overshoot'] is not None and r['overshoot'] > 1e-12 or r['exceed'] > 0)]
    own = [r['overshoot_own'] for (sd, m, r) in R if m == 'inflight' and r.get('overshoot_own') is not None]
    agg = lambda L, k: [x[k] for x in L if x[k] is not None]
    out = dict(n_seeds=N82, ref=dict(max_overshoot=max(agg(ref, 'overshoot') or [0.]), max_overshoot_acct=max(agg(ref, 'overshoot_acct') or [0.]), exceed=sum(agg(ref, 'exceed')),
                                     exceed_sell=sum(agg(ref, 'exceed_sell')), orders=sum(agg(ref, 'orders')), denied=sum(agg(ref, 'denied')), waits=sum(agg(ref, 'waits')),
                                     restarts=sum(agg(ref, 'restarts')), unknown=sum(agg(ref, 'unknown')), cancels=sum(agg(ref, 'cancels')), seeds_failing=len(fail),
                                     registered_metric_max_overshoot_own=max(own or [0.]), registered_metric_seeds_over=sum(1 for x in own if x > 1e-12)),
               bench_filled_only=dict(max_overshoot=max(agg(ben, 'overshoot') or [0.]), seeds_overshoot=sum(1 for x in ben if x['overshoot'] is not None and x['overshoot'] > 1e-12),
                                      exceed=sum(agg(ben, 'exceed')), seeds_exceed=sum(1 for x in ben if x['exceed'] > 0)),
               failing_seeds=fail[:200])
    MR = dict(pool_map(S.d82_machine_job, [('ref', N82_MACHINE, 60, base_seed), ('filled', N82_MACHINE, 60, base_seed)]))
    out['machine'] = MR
    out['met'] = bool(out['ref']['seeds_failing'] == 0 and MR['ref']['falsified'] is None)
    return out


def run_d84(base_seed):
    import b_D8_sim as S
    seeds = [base_seed * 100000 + i for i in range(N84)]
    chunks = [seeds[i::16] for i in range(16)]
    res = {}
    for proto in ('ref', 'naive', 'samecid'):
        R = pool_map(S.d84_batch, [(c, proto) for c in chunks]); rows = [x for c in R for x in c]
        by = {}
        for w in S.DEDUP:
            rw = [x for x in rows if x['window'] == w]
            by[w] = dict(runs=len(rw), dup=sum(x['dup'] for x in rw), unresolved=sum(x['unresolved'] > 0 for x in rw), orphans=sum(x['orphans'] > 0 for x in rw),
                         not_done=sum(not x['done'] for x in rw), kills=sum(x['kills_used'] for x in rw), restarts=sum(x['restarts'] for x in rw),
                         by_point={pt: sum(1 for x in rw for k in x['kills'] if k[0] == pt) for pt in S.KILL_POINTS},
                         by_delay={c: sum(1 for x in rw for k in x['kills'] if k[1] == c) for c in S.DELAY_CLASSES})
        fails = [dict(seed=x['seed'], window=x['window'], dup=x['dup'], unresolved=x['unresolved'], orphans=x['orphans'], done=x['done']) for x in rows if x['dup'] or x['unresolved'] or x['orphans'] or not x['done']]
        res[proto] = dict(by_window=by, failing=fails[:200], n_failing=len(fails))
    res['met'] = bool(all(res['ref']['by_window'][w]['dup'] == 0 and res['ref']['by_window'][w]['unresolved'] == 0 for w in S.DEDUP))
    res['met_strict'] = bool(res['met'] and all(res['ref']['by_window'][w]['orphans'] == 0 and res['ref']['by_window'][w]['not_done'] == 0 for w in S.DEDUP))
    return res


def main(arms=None):
    """the registered run; arms=None runs all six. A code error in one arm is recorded (traceback) and the others go on; that arm's
    register line is 'ran' with the error, and a fixed rerun of it is registered again (2.9: reruns are counted)."""
    import traceback
    arms = list(arms or [a for a, _, _ in ARMS])
    os.makedirs(OUTD, exist_ok=True); _LOG[0] = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); t0 = time.time()
    bad = botcopy_manifest_ok()
    if bad: raise RuntimeError(f'bot copy changed: {bad[:5]}')
    log('D8 run start; arms', arms, '; PREREG', prereg[:16], '; guards_ref', lib.sha256_file(os.path.join(HERE, 'guards_ref.py'))[:16])
    REG = lib.register(); K = {}
    for arm, hyp, what in ARMS:
        if arm in arms: K[arm] = REG.register('deterministic', f'{arm} {hyp}: {what} (batch D8)', arm_config(arm, prereg), WINDOW[arm], code_files(), kind='test')
    log('registered', {k: v[:16] for k, v in K.items()})
    pth = os.path.join(OUTD, 'D8.json')
    res = json.load(open(pth)) if (os.path.exists(pth) and len(arms) < 6) else {}
    res.update(prereg_sha256=prereg, code={os.path.basename(f): lib.sha256_file(f) for f in code_files()}, seeds=SEEDS,
               botcopy=dict(copied_at=open(os.path.join(BOTCOPY, 'COPIED_AT.txt')).read().strip(), manifest=lib.sha256_file(os.path.join(BOTCOPY, 'MANIFEST.sha256'))))
    res.setdefault('keys', {}).update(K); res.setdefault('errors', {})
    for a_ in arms: res['errors'].pop(a_, None)
    if 'D8.2' in arms and res.get('D82') and not res.get('D82_registered'): res['D82_registered'] = res['D82']      # D-D8-10: the registered run's D8.2, kept
    def guard(arm, fn):
        try: return fn()
        except Exception:
            res['errors'][arm] = traceback.format_exc()[-3000:]; log('ERROR in', arm, res['errors'][arm][-600:]); return None
    import lib_engine as LE
    I = LE.inputs()['I']; b5 = I['b5']; b5close = pd.Series(b5.close.values, index=b5.index)
    need_runs = any(a_ in arms for a_ in ('D8.1', 'D8.3', 'D8.5', 'D8.6'))
    runs = {}; streams = {}
    if need_runs:
        kr = K.get('D8.1') or K.get('D8.3') or K.get('D8.5') or K.get('D8.6')
        for cap in CAPS:
            r = LE.run('cex0', capital=cap, start='2014-01-01', key=kr, **LE.v7ns_kw()); runs[cap] = r
            streams[cap] = v7_stream(r, cap, WIN[1]); log('stream', cap, streams[cap]['check'], 'events', len(streams[cap]['events']))
            if streams[cap]['check']['days_mismatch']: raise RuntimeError(f'stream reconstruction differs from the engine at {cap}: {streams[cap]["check"]}')
        res['streams'] = {str(c): dict(check=streams[c]['check'], events=len(streams[c]['events']), decisions=len(streams[c]['decisions']), core_trades=sum(1 for e in streams[c]['events'] if e[2] == 'core_trade'),
                                       bid_placements=sum(1 for e in streams[c]['events'] if e[2] == 'bid_place'), bid_exits=sum(1 for e in streams[c]['events'] if e[2] == 'bid_exit')) for c in CAPS}
    if 'D8.1' in arms:
        res['D81_replay'] = guard('D8.1', lambda: {str(cap): d81_replay(streams[cap], cap, b5close) for cap in CAPS}); log('D8.1 replay done', round(time.time() - t0), 's')
    if 'D8.2' in arms:
        res['D82'] = guard('D8.2', lambda: run_d82(SEEDS['D8.2'])); log('D8.2 done', round(time.time() - t0), 's')
    if 'D8.4' in arms:
        res['D84'] = guard('D8.4', lambda: run_d84(SEEDS['D8.4'])); log('D8.4 done', round(time.time() - t0), 's')
    if 'D8.3' in arms or 'D8.5' in arms:
        if 'D8.5' in arms: REG.vault_open(BATCH); log('vault_open counted (D8.5 reports S3 false halts)')
        Mn = Minutes(WIN[0], '2026-12-09'); log('minutes', len(Mn.em))
        t_end = lib.T(WIN[1]) + pd.Timedelta(days=1); t_end3 = lib.T(S3W[1]) + pd.Timedelta(days=1)
        A83 = {}; A85 = {}; hv_in = None
        for cap in CAPS:
            S123 = v7_stream(runs[cap], cap, S3W[1])
            if S123['check']['days_mismatch']: raise RuntimeError('S3 stream check')
            intents = v7_children(S123, Mn, cap, t_end3)
            i12 = [x for x in intents if x['t'] < t_end.timestamp()]
            if 'D8.3' in arms:
                A83[str(cap)] = guard('D8.3', lambda: d83_arm(i12, Mn)); log('D8.3', cap, 'done', round(time.time() - t0), 's')
            if 'D8.5' in arms:
                if hv_in is None:
                    bb = b5[(b5.index > lib.T('2018-01-01')) & (b5.index <= t_end3)]
                    vol5 = pd.Series(I['vol'].values, index=I['dt']).reindex(bb.index, method='ffill').values
                    hv_in = (bb, vol5)
                A85[str(cap)] = guard('D8.5', lambda: d85_arm(cap, intents, i12, hv_in, K['D8.5'], t_end, t_end3)); log('D8.5', cap, 'done', round(time.time() - t0), 's')
        if 'D8.3' in arms: res['D83'] = A83
        if 'D8.5' in arms: res['D85'] = A85
        del Mn
    if 'D8.6' in arms:
        def a86():
            A86 = {}
            for cap in CAPS:
                _D86['D'] = d86_inputs(cap, runs[cap], I)
                jobs = [(cap, SEEDS['D8.6'] * 10 + k, 'ref') for k in range(N86_REF)] + [(cap, SEEDS['D8.6'] * 10 + k, v) for v in ('nohead', 'naive') for k in range(N86_BENCH)]
                R = pool_map(d86_job, jobs)
                A86[str(cap)] = {v: [x for (vv, x) in R if vv == v] for v in ('ref', 'nohead', 'naive')}; log('D8.6', cap, 'done', round(time.time() - t0), 's')
            return A86
        res['D86'] = guard('D8.6', a86)
    if 'D8.1' in arms:
        def gap():
            gp = os.path.join(OUTD, 'D8_gap.json')
            import subprocess
            cp = subprocess.run([sys.executable, os.path.join(HERE, 'b_D8_gap.py'), gp], capture_output=True, text=True, timeout=3 * 3600)
            with open(os.path.join(OUTD, 'D8_gap_stdout.txt'), 'w') as f: f.write(cp.stdout[-200000:] + '\n--- stderr ---\n' + cp.stderr[-50000:])
            if not os.path.exists(gp): raise RuntimeError(f'gap scenarios wrote no output (rc {cp.returncode}): {cp.stderr[-800:]}')
            return json.load(open(gp))
        res['D81_gap'] = guard('D8.1', gap); log('D8.1 gap scenarios done', round(time.time() - t0), 's')
    res['decisions'] = decide(res)
    for arm in arms:
        if arm in res['errors']:
            REG.update(K[arm], 'ran', note='code error, see out/D8/D8.json errors; to be rerun'); continue
        d = res['decisions'].get(arm)
        if d is None: continue
        REG.update(K[arm], 'ran', n=d.get('n')); REG.update(K[arm], 'passed' if d['met'] else 'failed', n=d.get('n'), note=d['note'][:400])
    res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    rs = res.get('regression_seeds') or {}
    if res.get('D82'): rs['D82'] = [x['seed'] for x in res['D82']['failing_seeds']]
    if res.get('D84'): rs['D84'] = [(x['seed'], x['window']) for x in res['D84']['ref']['failing']]
    if res.get('D86'): rs['D86'] = [x['seed'] for c in CAPS for x in res['D86'][str(c)]['ref'] if not x['ok']]
    res['regression_seeds'] = rs
    json.dump(jsonable(res), open(pth, 'w'), indent=1)
    json.dump(jsonable(rs), open(os.path.join(OUTD, 'regression_seeds.json'), 'w'), indent=1)
    log('D8 done', round(time.time() - t0), 's', 'errors', list(res['errors']))
    return res


def d83_arm(i12, Mn):
    clean, ex = d83_clean(i12)
    faults = {}
    core = [x for x in i12 if x['kind'] == 'core']
    for f in ('knight', 'dupfill', 'staleack'):
        rr = [d83_fault(x, Mn, f) for x in core]
        nf = [x for x in rr if not x['ok']]
        faults[f] = dict(n=len(rr), manifested=sum(1 for x in rr if x['onset'] is not None), ok=len(rr) - len(nf),
                         fail=[dict(intent=core[j]['id'], **x) for j, x in enumerate(rr) if not x['ok']][:60],
                         n_fail=len(nf), n_fail_buy=sum(1 for x in nf if x['side'] == 'buy'), n_fail_sell=sum(1 for x in nf if x['side'] == 'sell'),
                         n_fail_le1lot=sum(1 for x in nf if x['qty'] <= G.LOT + 1e-12), n_fail_gt1lot=sum(1 for x in nf if x['qty'] > G.LOT + 1e-12),
                         n_le1lot=sum(1 for x in rr if x['qty'] <= G.LOT + 1e-12),
                         delays={str(k): int(v) for k, v in pd.Series([x['delay'] for x in rr if x['delay'] is not None], dtype=float).value_counts().sort_index().items()},
                         risk_after=sum(x['risk_after'] for x in rr), excess_buy_max=max([x['excess_buy'] for x in rr] or [0.]))
    return dict(clean=clean, clean_examples=ex, faults=faults)


def d85_arm(cap, intents, i12, hv_in, key, t_end, t_end3):
    hvi, hvs = harvest_intents(cap, hv_in[0], hv_in[1], key, t_end3)
    allI = intents + hvi
    c12, e12 = d85_clean([x for x in allI if x['t'] < t_end.timestamp()], lib.T(WIN[0]).timestamp(), lib.T(WIN[1]).timestamp())
    c3, e3 = d85_clean([x for x in allI if x['t'] >= lib.T(S3W[0]).timestamp()], lib.T(S3W[0]).timestamp(), lib.T(S3W[1]).timestamp())
    rng = np.random.default_rng(SEEDS['D8.5'] + int(cap))
    allI12 = i12 + [h for h in hvi if h['t'] < t_end.timestamp()]
    v7i = [j for j, x in enumerate(allI12) if x.get('kind') == 'core']; hvj = [j for j, x in enumerate(allI12) if x['flow'] == 'harvest' and x['side'] == 'buy']
    off = int(rng.integers(0, LOOP_EVERY)); pick = v7i[off::LOOP_EVERY] + hvj[off::LOOP_EVERY]
    loops = [dict(j=j, **d85_loop(allI12, j, lp, m=1.)) for j in pick for lp in ('storm', 'flipflop')]
    sens = [dict(j=j, **d85_loop(allI12, j, lp, m=mm)) for j in pick[::3] for mm in M_SENS for lp in ('storm', 'flipflop')]
    L_ = pd.DataFrame(loops); Ls = pd.DataFrame(sens)
    def summ(df):
        if df.empty: return {}
        return {f'{a}|{b}|{c}': dict(n=int(len(x)), ok_primary=int(x.ok_primary.sum()), ok_literal=int(x.ok_literal.sum()), stopped=int(x.stopped.notna().sum()),
                                       excess_buy_lots_max=float(x.excess_buy_lots.max()), excess_all_lots_max=float(x.excess_all_lots.max()), excess_own_lots_max=float(x.excess_own_lots.max()),
                                       excess_all_lots_median=float(x.excess_all_lots.median())) for (a, b, c), x in df.groupby(['flow', 'side', 'loop'])}
    ra = L_[L_.risk_adding] if len(L_) else L_
    return dict(clean_s12=c12, clean_s12_examples=e12, clean_s3=c3, clean_s3_examples=e3, harvest=hvs, n_loops=int(len(L_)), loops=summ(L_),
                loops_risk_adding=dict(n=int(len(ra)), ok=int(ra.ok_primary.sum()) if len(ra) else 0),
                loops_all_literal=dict(n=int(len(L_)), ok=int(L_.ok_literal.sum()) if len(L_) else 0),
                m_sensitivity={str(mm): summ(Ls[Ls.m == mm]) for mm in M_SENS} if len(Ls) else {},
                loop_failures=ra[~ra.ok_primary].head(40).to_dict('records') if len(ra) else [])


def decide(res):
    D = {}
    def d81():
        inj_miss = {c: sum(v.get('missed', 0) for v in res['D81_replay'][c]['inj'].values()) for c in res['D81_replay']}
        inj_n = {c: sum(v.get('n', 0) for v in res['D81_replay'][c]['inj'].values()) for c in res['D81_replay']}
        clean_deny = {c: res['D81_replay'][c]['clean'].get('deny', 0) for c in res['D81_replay']}
        gap_fd = (res.get('D81_gap') or {}).get('false_denials_clean')
        met = all(v == 0 for v in inj_miss.values()) and all(v == 0 for v in clean_deny.values()) and (gap_fd == 0)
        return dict(met=bool(met), n=int(sum(inj_n.values())), note=f"injected missed {inj_miss} of {inj_n}; clean denials {clean_deny}; gap-scenario clean-twin false denials {gap_fd}")
    def d82():
        d = res['D82']
        return dict(met=d['met'], n=d['n_seeds'], note=f"max overshoot {d['ref']['max_overshoot']:.3g} BTC (account {d['ref']['max_overshoot_acct']:.3g}), orders exceeding plan {d['ref']['exceed']}, seeds failing {d['ref']['seeds_failing']} of {d['n_seeds']}; machine falsified: {d['machine']['ref']['falsified'] is not None}; filled-only benchmark overshoots in {d['bench_filled_only']['seeds_overshoot']} seeds, machine falsified: {d['machine']['filled']['falsified'] is not None}")
    def d83():
        d = res['D83']; fb = {c: d[c]['clean'].get('deny', 0) for c in d}; ff = {c: {f: d[c]['faults'][f]['n_fail'] for f in d[c]['faults']} for c in d}
        return dict(met=bool(all(v == 0 for v in fb.values()) and all(x == 0 for c in ff for x in ff[c].values())), n=int(sum(d[c]['faults'][f]['n'] for c in d for f in d[c]['faults'])),
                    note=f"clean false blocks {fb}; faults not blocked within 1 cycle {ff}")
    def d84():
        d = res['D84']
        return dict(met=d['met'], n=N84 * 4, note=f"ref dup/unresolved/orphans by window {({w: (v['dup'], v['unresolved'], v['orphans']) for w, v in d['ref']['by_window'].items()})}; naive dups {({w: v['dup'] for w, v in d['naive']['by_window'].items()})}")
    def d85():
        d = res['D85']; fh = {c: d[c]['clean_s12'].get('halts_per_5y') for c in d}; lp = {c: (d[c]['loops_risk_adding']['n'] - d[c]['loops_risk_adding']['ok']) for c in d}
        return dict(met=bool(all((v or 0) <= 1. for v in fh.values()) and all(v == 0 for v in lp.values())), n=int(sum(d[c]['loops_all_literal']['n'] for c in d)),
                    note=f"false halts per 5 y (S1+S2) {fh}; S3 {({c: d[c]['clean_s3'].get('halts') for c in d})}; risk-adding loops over 1 lot {lp}; literal reading ok {({c: (d[c]['loops_all_literal']['ok'], d[c]['loops_all_literal']['n']) for c in d})}")
    def d86():
        d = res['D86']; bad = {c: [x['seed'] for x in d[c]['ref'] if not x['ok']] for c in d}
        return dict(met=bool(all(not v for v in bad.values())), n=int(sum(len(d[c]['ref']) for c in d)), note=f"failing seeds {bad}; crossings ref {({c: sum(x.get('crossings', 0) for x in d[c]['ref']) for c in d})}, nohead {({c: sum(x.get('crossings', 0) for x in d[c]['nohead']) for c in d})}, naive {({c: sum(x.get('crossings', 0) for x in d[c]['naive']) for c in d})}")
    for arm, fn in (('D8.1', d81), ('D8.2', d82), ('D8.3', d83), ('D8.4', d84), ('D8.5', d85), ('D8.6', d86)):
        if arm in (res.get('errors') or {}): continue
        try: D[arm] = fn()
        except Exception as e: D[arm] = None; (res.setdefault('errors', {}))[arm + '_decide'] = repr(e)[:500]
    return {k: v for k, v in D.items() if v is not None}


if __name__ == '__main__':
    arms_ = next((x.split('=', 1)[1].split(',') for x in sys.argv[1:] if x.startswith('--arms=')), None)
    main(arms_)
