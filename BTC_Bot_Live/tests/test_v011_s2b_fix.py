"""V0.11 stage 2, batch S2B (B3: price, flow and headroom): the fix round after the adversarial review.
Each section is one of the review's findings: checks that fail on the batch as first built and pass on the fix. W3, F3, F4, F5, C3, C4, N3 and
N4 pass on both: they pin wiring or an acceptance item that no test held (each has its break in tests/mutate.py, or is an equivalence).
W  what the gate enforces is decided per reason (0.3-2): a would-deny of a mechanism in shadow neither hides an enforced wait nor is hidden by an
   enforced answer; orders compared with the time each one was sent (findings 1 and 13).
Q  the sentinel's daily volatility is a field of its own in the plan: the chase's inside-peg price reads prices only (finding 2).
J  the venue's legal pages: every dated document followed by its own title, a silent first reading, no alarm from an ordinary clause, L3 from
   measured facts only (finding 3); the engine's watch writes to the account under its lock (finding 14).
Y  the ladder against both references with the same sign, L1a and L2a as the design writes them (findings 6, 7), and said when it cannot be
   evaluated.
H  the headroom: the cap itself against the whole exposure, in the executor, in the gate's check 9 and at the guardian; what the plan explains
   stays explained while the price drifts; the acceptance replays under an owner cap (findings 4, 15).
G  the guardian's audit: open orders only, a record of now, the stamp of the process that runs now, the venue's numbers (finding 11).
F  the day's turnover with the approved sleeves' planned notional and its additive floor (finding 10); the flow brake, conservation and k in the
   executor's own wiring (finding 9); the brake's clean run with API-degradation episodes injected (finding 15).
C  the collar's reference with one outside source and in the first minute of an hour (finding 12), its quote's age in the executor, the L1
   episode with a pending exit (finding 8).
N  the notes that are written once a day, the wiring of the sentinel, the L2a alert and the kill switch's record (findings 9, 15).
tests/fixtures/s2b_fix_equiv.json was recorded on the code at this batch's start (tests/s2b_fix_scen.py). Throwaway folders, the in-process
paper venue, fake exchange readers and constructed pages only: no internet, no keys, no real orders. The legal pages in these tests carry
invented names. Stored market data: daily prices and V7ns targets only (tests/fixtures/v7ns_daily_2014_2025.json.gz): H6 2020-10-01 to 2021-05-31
(its stand-alone run, a fixture, ends 2025-12-08), F6 and N4 2021-05-01 to 2021-06-10. Nothing here reads a row dated 2025-12-09 or later."""
import os, sys, json, time, copy, math, random, re, shutil, tempfile, threading, traceback, collections
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, gapaudit as GA, policy as PL, cexapi as CX, pretrade as PT, tradestate as TS, guardian as GD, refprice as RF, venuewatch as VW, risk as RK, execution as EXE
import s2b_scen as SC, s2b_fix_scen as FS, s2a_replay as RP

ALL_ON, B3_OFF = FS.ALL_ON, FS.B3_OFF
FIX = json.load(open(os.path.join(here, 'fixtures', 's2b_fix_equiv.json'), encoding='utf-8'))
B3_MECH = ('collar', 'flow_brake', 'headroom')
T0 = 1_800_000_000 // 3600 * 3600          # an hour start


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


def codes(b): return collections.Counter(x.get('code') for x in blocks(b))


def mk(enforce=None, usd=1000., core=.5, cap=None, **kw):
    """an executor on the paper venue; cap: the Risk Authority's room in dollars (max_buy_usd), as its decision gives it"""
    E = Env(usd=usd, px=70000., core_target=core, cfg=dict(dict(enforce=dict(enforce or {'gate': 'shadow'})), **(kw.pop('cfg', None) or {})), **kw)

    def comp(p, cap=cap, cap_usd=None):
        p['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=E.T[0]); p['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=cap, **({} if cap_usd is None else dict(cap_usd=cap_usd)))
    E.comp = comp; comp(E.plan); return E


def fill(E, n=4, **k):
    for _ in range(n): E.comp(E.plan, **k); E.LOW[0] = E.P[0] * .99; E.step(1, dt=30.)


def lim(): return dict(base_min=LB.Limits(None).base_min, quote_min=10., lot=1e-8)


def cctx(bid=70000., ask=70001., **kw):
    mid = (bid + ask) / 2.
    return dict(dict(ok=True, why=None, bid=bid, ask=ask, mid=mid, ref=mid, w1=math.log1p(.003), w2=math.log1p(.004), vel_ref=0., vel_mid=0., vel_thr=math.log1p(.02), cool_until=None, l1={}, ref_bs=None, w2_bs=None, tick=.1, now=1.8e9, n_src=3), **kw)


def ctx0(**kw):
    c = dict(now=1.8e9, na={'dup_intent': 'provider_absent:intent_ids', 'envelope': 'provider_absent:envelope', 'clock': 'paper_venue', 'budget': 'not_built'}, px=70000., lim=lim(), lot1=PT.min_qty(70000., lim()),
             fee=.0025, settle_s=30., plan_age_s=10., plan_max_age_s=900., parts_bad={}, books=dict(core=.002, harvest=0., bid=0., swing=0., lab=0., manual=0.), orders=[],
             explained=dict(core=dict(buy=.004, sell=.004, decision='d1')), enabled=dict(core=True, bid=False, swing=False, lab=False, harvest=True), free_usd=1000., free_btc=.002, bot_free_btc=.002, open_n=0,
             inputs={}, collar=cctx(), flow=dict(tripped=None, turnover={}), headroom=dict(caps={}, of={}, lot_usd=10.))
    c.update(kw); return c


def order(side='buy', qty=.001, sleeve='core', price=70000., **kw):
    o = dict(sleeve=sleeve, side=side, qty=qty, price=price, otype='Limit', tif='GTC', pair='BTC-USD', decision='d1'); o.update(kw); return o


SETTLING = [dict(cid='old', sleeve='core', side='buy', qty=.002, filled=0., final=True, status='cancelled', placed=1.8e9 - 900, final_t=1.8e9 - 10.)]      # the chase's old child, cancelled 10 s ago
HEAD = dict(caps={'acct:core': dict(cap_usd=300., mo_usd=50., exp_usd=290., expl_usd=100.)}, of={'core': ['acct:core']}, lot_usd=10.)


# ================================================================ W. what the gate enforces, reason by reason (findings 1, 13)
def per_reason_pure():
    faults = dict(ref=dict(collar=dict(ok=False, why='test')), velocity=dict(collar=cctx(vel_mid=.03)), l1a=dict(collar=cctx(l1=dict(l1a=True))), headroom=dict(headroom=HEAD), flow=dict(flow=dict(tripped=dict(why='ratio'), turnover={})))
    mech = dict(ref='collar', velocity='collar', l1a='collar', headroom='headroom', flow='flow_brake'); bad = {}
    for nm, k in faults.items():
        g = PT.check(order(qty=.002), ctx0(orders=SETTLING, **k))
        on = lambda live: (lambda x: x.prov is None or x.prov in live)
        v0, v1, v2 = PT.enforced(g, on(())), PT.enforced(g, on((mech[nm],))), PT.enforced(g, lambda x: False)
        r = (g['verdict'], [c for c, _ in g['waits']], (v0[0], v0[1] and v0[1][0]), v1[0], v2[0])
        if r != ('deny', ['G_SETTLE'], ('wait', 'G_SETTLE'), 'deny', None): bad[nm] = r
    g0 = PT.check(order(qty=.002), ctx0(orders=SETTLING)); g1 = PT.check(order(qty=.002), ctx0()); gx = PT.check(order(side='sell', qty=.001), ctx0(orders=SETTLING, explained=dict(core=dict(buy=.0005, sell=.0005, decision='d1'))))
    check('W1. the answer of the gate carries its waits beside its denials, and what acts is decided reason by reason (pretrade.enforced): the core\'s re-priced buy inside the settle window '
          'of the child it replaces, with a would-deny of a mechanism that only watches (no fresh reference, a CEX.IO-only move, L1a, a headroom, a tripped brake), still waits (G_SETTLE); '
          'with that mechanism on it is denied; with every check in shadow nothing acts; an allowed order and an exit have nothing to enforce',
          not bad and PT.enforced(g0, lambda x: True)[0] == 'wait' and PT.enforced(g0, lambda x: True)[1][0] == 'G_SETTLE' and PT.enforced(g1, lambda x: True) == (None, None) and gx['allow'] and not gx['waits'], (bad, g0['verdict'], gx))


def per_reason_bot():
    bad = {}; n = 0
    for kind, code in (('ref', 'G_SAFETY_INPUT'), ('velocity', 'G_VELOCITY'), ('l1a', 'G_STALE_QUOTE'), ('headroom', 'G_HEADROOM'), ('flow', 'G_FLOW')):
        for hm in ('warn', 'entry', 'stop') if kind == 'ref' else ('stop',):
            off = FS.settle(kind, dict(ALL_ON, **B3_OFF), hm); sh = FS.settle(kind, ALL_ON, hm); n += 1
            Go, Gs = off.st['gate'], sh.st['gate']; rec = [x for x in blocks(sh) if x['code'] == code + '_would' and x.get('denied_by') == 'G_SETTLE']
            r = dict(orders=FS.orders_t(off) == FS.orders_t(sh), waits=(Go.get('wait') or {}).get('G_SETTLE'), waits_sh=(Gs.get('wait') or {}).get('G_SETTLE'), rec=len(rec), sent=[x.get('sent') for x in rec][:1], deny=Go.get('deny') == Gs.get('deny'))
            if not (r['orders'] and r['waits'] and r['waits'] == r['waits_sh'] and rec and rec[0].get('sent') is False and r['deny'] and len(off.st['orders']) >= 2): bad[(kind, hm)] = (r, FS.orders_t(off), FS.orders_t(sh))
    check(f'W2. the same in the executor ({n} pairs of runs, every gate check on: the core\'s maker buy is left behind by a 0.3% move, re-priced after 15 minutes, and its new child meets the settle '
          'window while a mechanism of B3 in shadow finds something): the orders AND the time each was sent are those of the run with B3 off, the settle waits are the same and are recorded '
          'as G_SETTLE, and the mechanism that only watched keeps its own would-deny beside them (sent false, denied_by G_SETTLE)', not bad, bad)


def equiv_times():
    bad = []; n = 0
    for key, rec in sorted(FIX['orders'].items()):
        hm, hook = key.split('|'); hook = None if hook == 'None' else hook
        runs = {nm: FS.orders_t(SC.run(hm, enforce=en, hook=hook)['bot']) for nm, en in (('off', B3_OFF), ('shadow', None), ('on_off', dict(ALL_ON, **B3_OFF)), ('on_shadow', ALL_ON))}; n += 4
        if runs['off'] != rec or runs['shadow'] != rec: bad.append((key, 'fixture', runs['off'] == rec, runs['shadow'] == rec))
        if runs['on_off'] != runs['on_shadow']: bad.append((key, 'gate on'))
    check(f'W3. the equivalence with times ({n} runs: the scenario, the cascade and the quiet day in every halt_mode): the bot\'s orders with the second each one was sent, their status and '
          'their fills are those recorded at this batch\'s start with B3 off and at its defaults; with every gate check on, B3 in shadow gives what the gate gives with B3 off',
          not bad and len(FIX['orders']) == 9, bad)


def records_by_mechanism():
    E = mk(dict(ALL_ON), core=.5); b = E.bot
    for _ in range(3): E.comp(E.plan); E.step(1, dt=30.)
    c0 = b._gate_ctx

    def run(enforce, **k):
        b.cfg['enforce'] = dict(enforce); E.T[0] += 400.; n0 = len(blocks(b)); g_ = copy.deepcopy(b.st.get('gate') or {})
        b._gate_ctx = lambda o: dict(c0(o), **k)
        g = b._gate(dict(sleeve='manual', side='buy', qty=.0003, price=b.last_quote['bid'], otype='Limit', pair='BTC-USD')); G = b.st['gate']
        d = {(x, y): v - int((g_.get(x) or {}).get(y) or 0) for x in ('deny', 'would', 'wait') for y, v in (G.get(x) or {}).items() if v != int((g_.get(x) or {}).get(y) or 0)}
        return g, d, {x['code']: (x.get('sent'), x.get('denied_by') or x.get('beside')) for x in blocks(b)[n0:] if x['code'].startswith('G_')}
    H = dict(caps={'acct': dict(cap_usd=300., mo_usd=50., exp_usd=290., expl_usd=100.)}, of={'manual': ['acct']}, lot_usd=10.)
    ga, da, ra = run(ALL_ON, headroom=H, collar=cctx(vel_mid=.03), open_n=20)
    gs, ds, rs = run({'gate': 'shadow'}, headroom=H, collar=cctx(vel_mid=.03), open_n=20)
    check('W4. one order, three mechanisms that find something (the headroom and the velocity hold in shadow, the venue\'s 20-order cap): with the gate on the denial is recorded and counted '
          'under G_OPEN_CAP, the check that enforced it, and the headroom and the collar each keep their own would-deny (sent false, denied_by G_OPEN_CAP); with everything in shadow each '
          'of the three keeps its own would-deny (sent true): no mechanism\'s count hides another\'s',
          ga['enforce'] and ga['code_enf'] == 'G_OPEN_CAP' and da == {('deny', 'G_OPEN_CAP'): 1, ('would', 'G_HEADROOM'): 1, ('would', 'G_VELOCITY'): 1}
          and ra == {'G_OPEN_CAP': (None, None), 'G_HEADROOM_would': (False, 'G_OPEN_CAP'), 'G_VELOCITY_would': (False, 'G_OPEN_CAP')} and not gs['enforce']
          and ds == {('would', 'G_HEADROOM'): 1, ('would', 'G_VELOCITY'): 1, ('would', 'G_OPEN_CAP'): 1} and rs == {'G_HEADROOM_would': (True, None), 'G_VELOCITY_would': (True, 'G_HEADROOM'), 'G_OPEN_CAP_would': (True, 'G_HEADROOM')},
          (da, ra, ds, rs))


sect('W1_per_reason', per_reason_pure)
sect('W2_per_reason_bot', per_reason_bot)
sect('W3_equiv_times', equiv_times)
sect('W4_records', records_by_mechanism)


# ================================================================ Q. the sentinel's volatility and the chase's inside-peg price (finding 2)
def quote_alt():
    VOL = dict(sigma_d=.02, slots=[round(1. / 288, 8)] * 288, as_of=20000, n_days=400)

    def run(shape, policy):
        E = mk(core=.5, safety=dict(quote_policy=policy)); b = E.bot; b.venue.qf = E.quote = lambda: dict(bid=E.P[0] - 40, ask=E.P[0] + 40, last=E.P[0], t=E.T[0])      # a wide spread: the inside-peg price differs from bid + tick
        E.plan['twin']['core_target'] = .8; E.plan['twin']['decision_day'] = '2027-02-02'
        for i in range(140):
            E.P[0] = round(E.P[0] * 1.00016, 2); E.T[0] += 60.; E.plan['px'] = E.P[0]; E.comp(E.plan); E.plan['ref'] = dict(binance=round(E.P[0] * 1.0003, 2), bitstamp=round(E.P[0], 2)); E.plan.pop('ref_vol', None)
            if shape == 'field': E.plan['ref_vol'] = VOL                     # as engine.ref_extra sends it
            if shape == 'inside': E.plan['ref']['vol'] = VOL                 # as the first build sent it: a value there that is no price
            b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0]); b.ref_live = dict(binance=(E.plan['ref']['binance'], E.T[0]), bitstamp=(E.P[0], E.T[0])); b._bal_t = 0; b.step()
        return FS.orders_t(b), [r.get('alt_px') for r in b.st['orders'].values()], codes(b).get('sentinel_na', 0)
    out = {(s, p): run(s, p) for p in ('current', 'inside_peg') for s in ('none', 'field', 'inside')}; bad = []
    for p in ('current', 'inside_peg'):
        o0, a0, na0 = out[('none', p)]
        if len(o0) < 5 or any(x is None for x in a0) or not na0: bad.append((p, 'the base run', len(o0), a0, na0))
        for s in ('field', 'inside'):
            if out[(s, p)][0] != o0 or out[(s, p)][1] != a0: bad.append((p, s, out[(s, p)][:2], a0))
        if out[('field', p)][2]: bad.append((p, 'the sentinel did not read plan["ref_vol"]', out[('field', p)][2]))
    check('Q1. the chase\'s inside-peg price (V0.06 quote_policy) under both policies, with the engine\'s daily volatility in the plan: every chase order keeps its recorded alternative price '
          '(alt_px) and the orders, their prices, times and fills are those of the run without it, also with quote_policy inside_peg, where that price is the real one; a value inside '
          'plan["ref"] that is not one of the two prices is never read as a price; the sentinel reads plan["ref_vol"]', not bad and out[('none', 'current')][0] != out[('none', 'inside_peg')][0], bad)


def engine_ref():
    h = EG.make_home(cfg=dict(enforce=dict(sentinel='shadow'))); E = EG.import_engine(h); import pandas as pd, numpy as np
    n = 288 * 70; c = 30000. * np.exp(np.cumsum(np.random.default_rng(5).normal(0., .0015, n))); I_ = dict(b5=pd.DataFrame(dict(close=c), index=pd.date_range('2026-01-01', periods=n, freq='5min', tz='UTC')))
    rec0 = E.REC[0]; now = time.time(); E.REC[0] = type('R', (), dict(book_now={v: dict(t=now, bid=p - 1., ask=p + 1.) for v, p in (('binance', 70020.), ('bitstamp', 70000.))}))()
    try:
        E.REFVOL.update(day=None, v=None); x = E.ref_extra(I_); en0 = E.conf.get('enforce'); E.conf['enforce'] = dict(en0 or {}, sentinel='off'); y = E.ref_extra(I_); E.conf['enforce'] = en0
    finally: E.REC[0] = rec0
    v = x.get('ref_vol') or {}; em = T0 // 60 + 4; R = RF.fresh()
    row = lambda e, m: dict(em=e, bc=m - 4., ac=m + 4., bs=70000., bn=69980.)
    RF.sentinel_step(R, row(em, 70000.), v); z = RF.sentinel_step(R, row(em + 5, 72000.), v)
    check('Q2. engine.ref_extra: plan["ref"] holds the two prices and nothing else (V0.06\'s field unchanged); the sentinel\'s daily inputs are plan["ref_vol"] (288 slot shares and a positive '
          'sigma_day), and the sentinel judges a move with them; with enforce.sentinel off the field is not there',
          x.get('ref') == dict(binance=70020., bitstamp=70000.) and len(v.get('slots') or []) == 288 and v.get('sigma_d', 0) > 0 and z and z.get('kind') == 'glitch' and 'ref_vol' not in y and y.get('ref') == x['ref'], (x.get('ref'), str(v)[:80], z, list(y)))


sect('Q1_quote_alt', quote_alt)
sect('Q2_engine_ref', engine_ref)


# ================================================================ J. the venue's legal pages, L3, and the engine's watch (findings 3, 14)
DOCS = [('ALPHA EXAMPLE LTD (AA)', 'March 4, 2026'), ('BETA EXAMPLE CO. (BB)', '12 May 2026'), ('GAMMA EXAMPLE INC. (CC)', '3rd of February, 2025'), ('Privacy Policy', '7 April 2026'), ('Privacy Policy', '2026-04-06')]
PAIRS = {f'P{i}-USD' for i in range(20)} | {'BTC-USD'}


def legal_pure():
    page = FS.legal(DOCS); D = VW.legal_docs(page); D1 = VW.legal_docs(FS.legal(DOCS, scripts=False))
    dates = {s: VW.date_of(s) for s in ('March 4, 2026', '12 May 2026', '3rd of February, 2025', 'August 6th, 2024', '2026-05-10', '” date at the top of the Terms, or by an', 'June 2026', '45 June 2026', 'March 4, 2026 or later')}
    check('J1. a legal page is read as its visitor sees it: every dated document once (the two copies of the text inside scripts are not documents), in order, by its own title line, two '
          'documents of the same title apart, whatever way the page writes its dates; a sentence that speaks of the "Last Updated" date is prose, never a document',
          [(x['title'], x['date']) for x in D] == [('ALPHA EXAMPLE LTD (AA)', '2026-03-04'), ('BETA EXAMPLE CO. (BB)', '2026-05-12'), ('GAMMA EXAMPLE INC. (CC)', '2025-02-03'), ('Privacy Policy', '2026-04-07'), ('Privacy Policy', '2026-04-06')]
          and [x['key'] for x in D[3:]] == ['Privacy Policy#1', 'Privacy Policy#2'] and D == D1 and 'ALPHA' in D[0]['intro']
          and list(dates.values()) == ['2026-03-04', '2026-05-12', '2025-02-03', '2024-08-06', '2026-05-10', None, None, None, None], (D, dates))
    W = {}; t0 = 1.8e9; day = 86400.
    a = VW.l2c_step(W, 'terms', page, t0); b = VW.l2c_step(W, 'terms', page, t0 + day)
    c = VW.l2c_step(W, 'terms', page.replace('or by any other communication method', 'or by an e-mail to the User'), t0 + 2 * day)                                  # the prose around "Last Updated" is edited
    d = VW.l2c_step(W, 'terms', FS.legal([DOCS[0], ('BETA EXAMPLE CO. (BB)', '2 December 2026')] + DOCS[2:]), t0 + 3 * day); e = VW.l2c_step(W, 'terms', FS.legal([DOCS[0], ('BETA EXAMPLE CO. (BB)', '2 December 2026')] + DOCS[2:]), t0 + 4 * day)
    D2 = [DOCS[0], ('BETA EXAMPLE CO. (BB)', '2 December 2026')] + DOCS[3:] + [('DELTA EXAMPLE CO. (DD)', '3 December 2026')]; f = VW.l2c_step(W, 'terms', FS.legal(D2), t0 + 5 * day)
    new_ = 'CEX.IO will cease all operations on 1 March 2027 and enter withdrawal-only mode.'; g = VW.l2c_step(W, 'terms', FS.legal(D2, extra=(new_,)), t0 + 6 * day); h = VW.l2c_step(W, 'terms', FS.legal(D2, extra=(new_,)), t0 + 7 * day)
    td, tg = VW.l2c_text(d, 'https://example.invalid/terms'), VW.l2c_text(g)
    check('J2. L2c on a page of five documents whose text carries ordinary clauses about withdrawal-only and a wind-down: the first reading is a silent baseline, the same page and an edit of the prose '
          'around "Last Updated" say nothing; a new date is said once, by that document\'s own title with the old and the new date, and asks the owner whether it is theirs (it gives no order to stop '
          'or withdraw); an added and a removed document are said; a sentence about a wind-down that was not there before is said once, with its words, and only it says what to do if it is an official notice',
          a is None and b is None and c is None and d and [(x['title'], x['old'], x['new']) for x in d['changed']] == [('BETA EXAMPLE CO. (BB)', '2026-05-12', '2026-12-02')] and not d['added'] and not d['removed'] and not d['notices'] and e is None
          and f and [x['title'] for x in f['added']] == ['DELTA EXAMPLE CO. (DD)'] and [x['title'] for x in f['removed']] == ['GAMMA EXAMPLE INC. (CC)'] and not f['changed'] and g and g['notices'] == [new_] and not g['changed'] and h is None
          and 'BETA EXAMPLE CO. (BB)' in td and '2026-12-02' in td and 'ALPHA' not in td and 'שחל על החשבון שלך' in td and 'הפסק לסחור' not in td and 'רשימת היציאה' not in td and new_ in tg and 'הודעה רשמית' in tg and 'רשימת היציאה' in tg,
          (a, b, c, d, e, f, g, h, td))
    W2 = {}; n1 = [VW.l2c_step(W2, 'terms', x, t0) for x in (None, '<html><body><p>Access denied</p></body></html>')]; na1 = VW.l2c_na(W2); VW.l2c_step(W2, 'terms', page, t0); na2 = VW.l2c_na(W2)
    n2 = VW.l2c_step(W2, 'terms', None, t0 + day); na3 = VW.l2c_na(W2); n3 = VW.l2c_step(W2, 'terms', page, t0 + 2 * day)
    check('J3. a legal page that could not be read, or that shows no dated document, is "not read" (listed as n/a until it is read again), keeps the baseline and says no change',
          n1 == [None, None] and na1 == ['terms'] and na2 == [] and n2 is None and na3 == ['terms'] and n3 is None and VW.l2c_na(W2) == [] and len(W2['legal']['terms']['docs']) == 5, (na1, na2, na3, W2['legal']['terms'].get('fail')))
    W3 = {}; VW.l2c_step(W3, 'terms', page, t0); VW.l2c_step(W3, 'terms', FS.legal(DOCS, extra=(new_,)), t0 + day)
    l = [VW.l3_step(W3, False, False, PAIRS, t0 + day), VW.l3_step(W3, True, False, PAIRS, t0 + 2 * day), VW.l3_step(W3, True, False, PAIRS, t0 + 4 * day), VW.l3_step(W3, False, True, PAIRS, t0 + 6 * day), VW.l3_step(W3, False, True, PAIRS, t0 + 8 * day)]
    m = [VW.l3_step(W3, True, True, PAIRS, t0 + 10 * day), VW.l3_step(W3, True, True, PAIRS, t0 + 10 * day + 23 * 3600), VW.l3_step(W3, True, True, PAIRS, t0 + 11 * day), VW.l3_step(W3, True, False, PAIRS, t0 + 11 * day + 3600), VW.l3_step(W3, False, False, PAIRS - {'BTC-USD'}, t0 + 12 * day), VW.l3_step(W3, False, False, PAIRS, t0 + 12 * day + 3600)]
    check('J4. L3 comes from measured facts only: a wind-down sentence on a page is no L3; L2a alone or L2b alone, however long, is no L3; both together for 24 hours are, and BTC-USD gone from the '
          'pairs is; it clears when they do', l == [False] * 5 and m == [False, False, True, False, True, False], (l, m))


def legal_engine():
    h = EG.make_home(cfg=dict(enforce=dict(venue='on', venue_freeze='shadow'))); E = EG.import_engine(h); E.HOME = h          # one engine module serves every section of this file: this section's own folder
    ok_ = {'data': {'BTC': {'blockchains': {'bitcoin': {'withdrawal': 'enabled'}}}, 'USDT': {'blockchains': {'solana': {'withdrawal': 'enabled'}}}}}
    st = dict(legal=FS.legal(DOCS)); calls = []; told = []
    def fetch(kind, arg=None): calls.append(kind); return ok_ if kind == 'processing' else PAIRS if kind == 'pairs' else st['legal']
    Eb = mk(dict(gate='shadow')); b = Eb.bot; held = []; v0, c0 = b._venue_l2, b.venue_l2_clear
    b._venue_l2 = lambda *a, **k: (held.append(b.lock._is_owned()), v0(*a, **k))[1]; b.venue_l2_clear = lambda *a: (held.append(b.lock._is_owned()), c0(*a))[1]
    tg0, l0 = E.tg, E.LVB; E.tg = lambda t, *a, **k: told.append(t); E.LVB = b; t0 = float(1.8e9 // 86400 * 86400 + 600); R = []
    try:
        try: os.remove(os.path.join(h, 'state', 'venuewatch.json'))
        except OSError: pass
        for i in range(30): R.append(E.venue_watch_hourly(fetch=fetch, now=t0 + i * 3600))
        n_base = (len(told), calls.count('legal'), codes(b).get('venue_freeze_would', 0), sum(1 for x in R if x['l3'] or x['l2c']))
        st['legal'] = FS.legal([DOCS[0], ('BETA EXAMPLE CO. (BB)', '2 December 2026')] + DOCS[2:]); r2 = E.venue_watch_hourly(fetch=fetch, now=t0 + 2 * 86400); fz = [x for x in blocks(b) if x['code'] == 'venue_freeze_would']; told2 = list(told); l2 = dict(b.st.get('venue_w') or {})
        r3 = E.venue_watch_hourly(fetch=fetch, now=t0 + 3 * 86400); l2b_ = dict(b.st.get('venue_w') or {})
        st['legal'] = None; calls.clear(); R4 = [E.venue_watch_hourly(fetch=fetch, now=t0 + 4 * 86400 + i * 3600) for i in range(10)]; n4 = calls.count('legal')
        st['legal'] = FS.legal([DOCS[0], ('BETA EXAMPLE CO. (BB)', '2 December 2026')] + DOCS[2:]); r5 = E.venue_watch_hourly(fetch=fetch, now=t0 + 5 * 86400)
    finally: E.tg = tg0; E.LVB = l0
    check('J5. the engine\'s hourly watch with such pages: thirty hours from the first run on say nothing to the owner, raise no L2c and no L3 and record no freeze, reading each page once a day (the first '
          'build told him on its first run to stop trading and withdraw everything, and kept L3 for good); a new date of one document gives one message a page, with that document\'s title and the question whether '
          'it is his, and one would-freeze that says it needs his answer (owner_check); the episode ends at the next reading without a change; a page that cannot be read is tried 4 times that day and shown as not read (l2c_na)',
          n_base == (0, 4, 0, 0) and r2['l2c'] and not r2['l3'] and len(told2) == 2 and all('BETA EXAMPLE' in x and 'שחל על החשבון שלך' in x and 'ALPHA' not in x and 'הפסק לסחור' not in x for x in told2)
          and len(fz) == 1 and fz[0].get('level') == 'l2c' and fz[0].get('owner_check') is True and l2.get('l2c') and not l2b_.get('l2c') and not r3['l2c'] and n4 == 8 and sorted(R4[-1]['l2c_na']) == ['privacy', 'terms']
          and not any(x['l3'] or x['l2c'] for x in R4) and r5['l2c_na'] == [] and not r5['l2c'] and r5['l2c_docs'] == dict(terms=5, privacy=5) and len(told) == 2, (n_base, r2, told2[:2], fz, l2, l2b_, n4, R4[-1], r5))
    check('J6. the engine\'s watch changes the executor\'s books only under the account\'s lock, as every other engine writer of an account\'s state (its step may be saving the same dicts)', held and all(held), collections.Counter(held))


sect('J1_legal_pages', legal_pure)
sect('J5_legal_engine', legal_engine)


# ================================================================ Y. the ladder against both references (findings 6, 7)
def ladder_both():
    m0 = 70000.; em0 = T0 // 60
    def quiet(L, em, n=7 * 60):
        for i in range(n): VW.on_minute(L, dict(em=em, bo=m0 - 5, bh=m0 - 3, bl=m0 - 5, bc=m0 - 4 + (i % 2), ao=m0 + 3, ah=m0 + 5, al=m0 + 3, ac=m0 + 4 + (i % 2), bs=m0, bn=m0 / 1.0003)); em += 1
        return em
    def stale(fb, fn, n=20):
        """a CEX.IO quote frozen for n minutes at m0 while Bitstamp stands fb and Binance fn away from it (fractions; None: no price)"""
        L = VW.fresh(); em = quiet(L, em0)
        for i in range(n): VW.on_minute(L, dict(em=em, bo=m0 - 4, bh=m0 - 4, bl=m0 - 4, bc=m0 - 4, ao=m0 + 4, ah=m0 + 4, al=m0 + 4, ac=m0 + 4, bs=None if fb is None else m0 * (1 + fb), bn=None if fn is None else m0 * (1 + fn) / 1.0003)); em += 1
        return L['ep']['l1a'], L['flags']['l1a']
    r = dict(both=stale(.005, .005), bitstamp_only=stale(.005, 0.), binance_only=stale(0., .005), opposite=stale(.005, -.005), smaller=stale(.006, .0035), no_binance=stale(.005, None))
    check('Y1. L1a as the design writes it, a gap of 40 bp and more against BOTH references with the same sign: a quote frozen for 20 minutes is an episode when Bitstamp and Binance both moved 50 bp '
          'away on the same side, and none when only one of them did, when they moved to opposite sides, when one of the two gaps is 35 bp, or when one reference has no price',
          r['both'] == (1, True) and all(v == (0, False) for k, v in r.items() if k != 'both'), r)
    def days(gb, gn, n=1):
        L = VW.fresh(); em = (T0 // 86400 + 1) * 1440; em = quiet(L, em, 1440)
        for d in range(n):
            for i in range(1440): VW.on_minute(L, dict(em=em, bo=m0 - 5, bh=m0 - 3, bl=m0 - 5, bc=m0 - 4 + (i % 2), ao=m0 + 3, ah=m0 + 5, al=m0 + 3, ac=m0 + 4 + (i % 2), bs=None if gb is None else m0 / (1 + gb), bn=None if gn is None else m0 / (1 + gn) / 1.0003)); em += 1
        quiet(L, em, 1); return L['ep']['l2a'], bool(L['flags']['l2a'])
    q = dict(both=days(.0025, .0025), bitstamp_only=days(.0025, 0.), binance_only=days(0., .0025), opposite=days(.0025, -.0025), no_binance=days(.0025, None), under=days(.0015, .0015), below=days(-.0025, -.0025))
    check('Y2. L2a\'s day as the design writes it: a UTC day whose median gap is beyond 20 bp against both references with the same sign (above or below) is an L2a day; an offset of one venue alone, '
          'opposite signs or a missing reference is none', q['both'] == (1, True) and q['below'] == (1, True) and all(v == (0, False) for k, v in q.items() if k not in ('both', 'below')), q)
    # the ladder and the reference count over whole arrays agree on made minutes with every kind of gap
    import numpy as np
    rng = np.random.default_rng(4); n = 1440 * 6; mid = 70000. * np.exp(np.cumsum(rng.normal(0., .0002, n))); bs = mid.copy(); bn = mid / 1.0003
    for a, z, x, y in ((600, 640, .006, .006), (1500, 1540, .006, 0.), (2200, 2240, .006, -.006), (2900, 3060, -.0065, -.0065), (4320, 5760, .0025, .0025), (5800, 6400, .007, .007)): bs[a:z] *= 1 + x; bn[a:z] *= 1 + y
    b_ = mid - 4.; a_ = mid + 4.; bo, bh, bl, ao, ah, al = b_ - 1, b_ + 1, b_ - 1, a_ - 1, a_ + 1, a_ - 1
    for a, z in ((600, 640), (1500, 1540), (2200, 2240)):
        for X, v in ((b_, b_[a]), (a_, a_[a]), (bo, b_[a]), (bh, b_[a]), (bl, b_[a]), (ao, a_[a]), (ah, a_[a]), (al, a_[a])): X[a:z] = v
    em = np.arange((T0 // 86400 + 1) * 1440, (T0 // 86400 + 1) * 1440 + n); V = VW.counts_vec(em, bo, bh, bl, b_, ao, ah, al, a_, bs, bn); L = VW.fresh()
    for i in range(n): VW.on_minute(L, dict(em=int(em[i]), bo=bo[i], bh=bh[i], bl=bl[i], bc=b_[i], ao=ao[i], ah=ah[i], al=al[i], ac=a_[i], bs=float(bs[i]), bn=float(bn[i])))
    VW.flush(L, int(em[-1]) + 1); O = VW.counts(L)
    check('Y3. the executor\'s own ladder, minute by minute, and the reference count over whole arrays agree on six made days that hold every kind of gap (both references, one, opposite signs, an L1b '
          'hour, an L2a day, a six-hour run), and the one-reference reading of L1a is a side figure of the count only', {k: V[k] for k in ('l1a', 'l1b', 'l1c', 'l2a')} == {k: O[k] for k in ('l1a', 'l1b', 'l1c', 'l2a')} and V['l1a'] == 1 and V['l1a_one_ref'] == 3 and V['l2a'] >= 2 and V['l1b'] >= 1, (V, O))


sect('Y1_ladder', ladder_both)


# ================================================================ H. the headroom: the cap itself against the whole exposure (findings 4, 15)
def audit(b, bal=None, opn=None, known=None, now=None, **k):
    """the guardian's audit of this executor's account on the paper venue's own balance and open orders"""
    q = b.last_quote; v = b.venue
    opn = [dict(clientOrderId=c, side=str(o['side']).upper(), status='NEW', requestedAmountCcy1=o['qty'], executedAmountCcy1=o['filled'], price=o['price']) for c, o in v.ords.items() if o['status'] == 'open'] if opn is None else opn
    return GD.audit_one({'BTC': {'balance': v.bal['BTC'] if bal is None else bal}}, opn, dict(bestBid=q['bid'], bestAsk=q['ask']), b.st.get('headroom_pub') or {}, b.st['orders'] if known is None else known, b.clock() if now is None else now, **k)


def headroom_older():
    # the owner's cap is 40% of the account, the core sits on its plan of 30%; three buys nothing explains rest under the market for six minutes, through
    # two later risk decisions whose room is the same (nothing filled: the authority sees the BTC value only). (Third fix round: such buys are taken back to
    # what the cap leaves, live.safety.cap_all_sleeves; it is off here, so that what the gate and the guardian find is seen)
    E = mk(core=.3, cfg=dict(safety=dict(cap_all_sleeves=False))); b = E.bot; fill(E, 6); q = b.last_quote; mid = q['mid']; held = float(b.st['core']['btc']); room = round(.4 * b.equity(q) - held * mid, 2)
    clean = []
    for _ in range(4): E.comp(E.plan, cap=room); E.step(1, dt=30.)
    clean = [PT.headroom({}, b._headroom_ctx(), 'core', .0003, mid), audit(b)['findings']]
    for i in range(3): b._place('core', 'buy', round(60. / mid, 8), round(q['bid'] * (.985 - .001 * i), 1), tif='GTC')
    for _ in range(12): E.comp(E.plan, cap=room); E.step(1, dt=30.)
    H = b._headroom_ctx(); c = H['caps']; g = b._gate(dict(sleeve='core', side='buy', qty=.0003, price=q['bid'], otype='Limit', decision=b.st['core'].get('day'))); a = audit(b)
    rest = sum((float(r['qty']) - float(r.get('filled') or 0.)) * float(r['price']) for r in b.st['orders'].values() if r.get('side') == 'buy' and not r.get('final'))
    check('H1. resting buys that the plan does not explain, older than the last risk decision (an owner cap of 40%, the core on its 30%, three buys of 60 USD under the market for six minutes): the cap the '
          'executor compares with and publishes is the owner\'s cap itself, not "the exposure + the room", so the core\'s next buy finds G_HEADROOM and the guardian finds the headroom of the account from '
          'the venue; before those buys neither finds anything (the first build saw nothing: every older resting buy was added to the cap as well)',
          clean == [[], []] and abs(c['acct']['cap_usd'] - (held * mid + room)) < .5 and rest > 170 and abs(c['acct']['exp_usd'] - (held * mid + rest)) < .5 and 'G_HEADROOM' in [x for x, _ in g['codes']]
          and [f['kind'] for f in a['findings']] == ['headroom'] and abs(a['findings'][0]['cap_usd'] - c['acct']['cap_usd']) < .01, (clean, c, rest, g['codes'], a))


def owner_cap():
    A = lambda **k: RK.Authority(tempfile.mkdtemp(prefix='s2bf_'), cfg=k, clock=lambda: 1.8e9)
    r = lambda n, usd, btc: dict(name=n, kind='spot', mode='live', group='live', eq=usd + btc * 7e4, btc_usd=btc * 7e4, btc=btc, px=7e4, nf=0., key='k', plan_at=1.8e9)
    d = lambda a, *rows: {k: (v.get('max_buy_usd'), v.get('cap_usd')) for k, v in a.decide(list(rows), dq={})['accounts'].items()}
    one = d(A(max_btc_exposure_pct=80.), r('main', 700., .3 / 70)); usd_ = d(A(max_btc_usd=400.), r('main', 700., .3 / 70)); over = d(A(max_btc_exposure_pct=20.), r('main', 700., .3 / 70)); none_ = d(A(), r('main', 700., .3 / 70))
    two = d(A(max_btc_exposure_pct=50.), r('a', 900., .1 / 70), r('b', 700., .3 / 70)); full = d(A(max_btc_exposure_pct=15.), r('a', 900., .1 / 70), r('b', 700., .3 / 70))
    near = lambda x, y: x is not None and abs(x - y) < .02
    # the same number in the executor, whatever its own books say about the room; and the default cap gives no headroom at all
    E = mk(core=.3); b = E.bot; fill(E, 4); E.comp(E.plan, cap=100., cap_usd=512.34); E.step(1); H1 = b._headroom_ctx()['caps']; E.comp(E.plan, cap=None); E.plan['risk']['cap_set'] = False; E.step(1); H0 = b._headroom_ctx(); hr = b.st.get('hr')
    check('H2. the cap in dollars comes from the Risk Authority\'s own decision (cap_usd beside max_buy_usd, only when a cap is set: a percentage, a dollar cap, two accounts that share the room; at or over the '
          'cap an account\'s number is its share, never above what it holds) and the executor uses that number; with the default 100% cap (the physical limit) there is no cap to keep a headroom from: no '
          'account cap in the context (M6: headroom against the physical cap would stop every bull phase)',
          near(one['main'][0], 500.) and near(one['main'][1], 800.) and near(usd_['main'][1], 400.) and over['main'][0] == 0. and near(over['main'][1], 200.) and none_['main'] == (None, None)
          and near(two['a'][1], 100. + 600. * .5) and near(two['b'][1], 300. + 600. * .5) and full['a'][0] == 0. and near(full['a'][1], 100.) and near(full['b'][1], 150.)
          and near(H1['acct']['cap_usd'], 512.34) and near(H1['acct:core']['cap_usd'], 512.34) and 'acct' not in H0['caps'] and 'acct:core' not in H0['caps'] and hr is None, (one, usd_, over, none_, two, full, H1, H0, hr))


def explained_drift():
    out = {}
    def run(path, fault=None, usd=1000., pct=80.):
        rows = [(f'2027-01-{i + 1:02d}', p, t) for i, (p, t) in enumerate(path)]; return FS.capped(usd, rows, pct=pct, on_day=fault)
    up = [70000. * 1.03 ** i for i in range(12)]; dn = [70000. * .97 ** i for i in range(12)]; zz = [70000. * (1.08 if i % 2 else 1.) for i in range(12)]
    for nm, px, t in (('rally at the cap', up, 1.), ('fall at the cap', dn, 1.), ('zigzag at the cap', zz, 1.), ('target equal to the cap', up, .8), ('target under the cap', zz, .75)):
        r = run([(p, t) for p in px]); out[nm] = (r['headroom_would'], r['guardian'], r['exposure_would'], r['orders'], r['capped_steps'] == r['steps'], r['over_cap'])
    x = run([(70000., .8)] * 4 + [(70000. * 1.02, .3), (70000. * 1.03, .3), (70000., .8), (70000. * 1.05, 0.)]); out['exits from the cap'] = (x['headroom_would'], x['guardian'], x['exposure_would'], x['orders'], x['capped_steps'] == x['steps'], x['over_cap'])
    ok = all(v[0] == 0 and v[1] == 0 and v[2] == 0 and v[3] >= 1 and v[4] and v[5] <= 12. for v in out.values())
    # the faults, on the same path: today's core buy sent a second time (it fills), and a buy that nothing explains left resting
    def dup(E, b, day):
        if day == '2027-01-06': b._place('core', 'buy', round(150. / E.P[0], 8), round(E.P[0] * 1.002, 1), tif='IOC')
    def rest(E, b, day):          # (third fix round: with live.safety.cap_all_sleeves on, the buy is taken back to what the cap leaves and there is nothing to find)
        if day == '2027-01-06': b.cfg['safety'] = dict(b.cfg.get('safety') or {}, cap_all_sleeves=False); b._place('core', 'buy', round(120. / E.P[0], 8), round(E.P[0] * .97, 1), tif='GTC')
    d1 = run([(p, .7) for p in zz], dup); d2 = run([(p, .7) for p in zz], rest)
    check('H3. a plan that sits at the owner\'s cap is no breach however the price drifts (the real Risk Authority at a cap of 80%, twelve days: V7 at 100% in a rally, a fall and a zigzag, a target equal to the '
          'cap, one just under it, and exits from the cap that take their time): 0 G_HEADROOM, 0 findings of the guardian, 0 G_EXPOSURE_CAP, no buy that filled above the cap by more than one order; on the '
          'same path a second buy for the same decision that filled (until the core sold it back to its target), and a resting buy nothing explains, are found by the guardian that very day, not before',
          ok and d1['guardian'] >= 1 and d1['days_found'][0] == '2027-01-06' and d2['guardian'] >= 3 and d2['days_found'][0] == '2027-01-06', (out, d1['guardian'], d1['days_found'][:3], d2['guardian'], d2['days_found'][:3], d1['examples'][:2]))


def headroom_owner_btc():
    # an owner cap of 80%, V7 at the cap, and 2 lots of the owner's own BTC on the account
    E = mk(core=.8, usd=1000.); b = E.bot; fill(E, 5); mid = b.last_quote['mid']; cap = round(.8 * b.equity(b.last_quote), 2); two = round(2 * b.venue.limits().min_usd(mid) * 1.2 / mid, 8)
    real = float(b.venue.bal['BTC'])
    def look(lot, on_venue, keep):
        b.st['manual'].update(lot=lot, keep=lot if keep else 0.); b.venue.bal['BTC'] = real + on_venue; out = []
        for _ in range(4): E.comp(E.plan, cap=0., cap_usd=cap); E.step(1); out += audit(b)['findings']
        return out, b._headroom_ctx()['caps']['acct']
    f0, c0 = look(0., 0., True); f1, c1 = look(two, two, True); f2, c2 = look(0., two, True)
    b.st['headroom_pub']['ext_btc'] = two; f3 = audit(b)['findings']; b.st['core'].update(day=None); b.st['halts'] = []; b._streak = 0
    core0 = float(b.st['core']['btc']); f4, c4 = look(two, two, False); took = float(b.st['core']['btc']) - core0          # a lot he does not keep apart is taken over by the core (manage_manual)
    # the owner's own page buy, resting: his action, explained; the range buy inside its plan, explained; the same order from a sleeve with no plan is not
    E2 = mk(core=.5, usd=1000., cfg=dict(sleeves=dict(core=True, bid=True, swing=False, lab=False))); b2 = E2.bot; fill(E2, 5); eq = b2.equity(b2.last_quote); cap2 = round(.6 * eq, 2); p0 = b2.last_quote['bid']; r2 = {}
    for nm, sl, plan in (('page', 'manual', False), ('range buy in its plan', 'bid', True), ('range buy with no plan', 'bid', False)):
        for k in [k for k, r in b2.st['orders'].items() if r.get('sleeve') in ('manual', 'bid')]: b2._cancel(b2.st['orders'][k]); b2.st['orders'][k]['final'] = True
        b2.st['hr'] = None; E2.plan['twin']['bid'] = dict(state=1, level=p0 * .98, notional=120., placed='x', hold_days=2) if plan else dict(state=0); E2.plan['twin']['value'] = 1000.; b2.st['bid'].update(state='idle', last_window='x')
        E2.comp(E2.plan, cap=max(cap2 - 500., 0.), cap_usd=cap2); E2.step(1, dt=30.); b2._place(sl, 'buy', round(110. / p0, 8), round(p0 * .98, 1), tif='GTC'); E2.step(1, dt=30.); r2[nm] = [f['kind'] for f in audit(b2)['findings']]
    check('H4. what the owner and the approved sleeves hold is explained: an 80% cap, V7 at the cap and a manual lot of 2 lots in the books give no finding, the same BTC on the venue with no books entry does (M6\'s '
          'manual-lot test), and as attested external BTC it does not; a manual lot the core takes over stays explained in the core; the owner\'s own resting page buy and a range buy inside the plan\'s '
          'amount are explained, the same range buy with no plan is a finding',
          f0 == [] and f1 == [] and abs(c1['expl_usd'] - c0['expl_usd'] - two * mid) < .1 and len(f2) == 4 and {f['kind'] for f in f2} == {'headroom'} and f3 == [] and f4 == [] and abs(took - two) < 1e-8
          and r2 == {'page': [], 'range buy in its plan': [], 'range buy with no plan': ['headroom']}, (f0, c0, f1, c1, len(f2), f3, f4, c4, took, two, r2))


def check9_inflight():
    # the gate's own check 9 (in-line: P_risk + the order <= the cap): every open buy counts, also one older than the risk decision, and so does the BTC bought since it
    E = mk(dict(ALL_ON), core=.3); b = E.bot; fill(E, 5); mid = b.last_quote['mid']; b.cfg['enforce'] = dict(ALL_ON, **{'gate.side_size': 'off', 'gate.inflight': 'off'}); b.st['chases'].clear()
    def ask(usd): g = b._gate(dict(sleeve='core', side='buy', qty=round(usd / mid, 8), price=b.last_quote['bid'], otype='Limit', decision=b.st['core'].get('day'))); return g['enforce'], g['code_enf'], [c for c, _ in g.get('codes') or []]
    def decide(room):
        E.T[0] += 300.; E.comp(E.plan, cap=room); b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0]); b._bal_t = E.T[0]; b.last_quote['t'] = E.T[0]; b._headroom_ctx()
    decide(100.); g1 = ask(90.); o = b.venue.place('blcoX', 'buy', 'Limit', round(80. / mid, 8), round(b.last_quote['bid'] * .99, 1), 'GTC', None)
    b.st['orders']['blcoX'] = dict(cid='blcoX', sleeve='core', side='buy', qty=round(80. / mid, 8), price=round(b.last_quote['bid'] * .99, 1), placed=E.T[0] - 200., status='open', filled=0., final=False)
    decide(100.); g2 = ask(90.); c2 = b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=mid))['cap_inflight_usd']
    b.st['orders']['blcoX'].update(status='filled', filled=round(80. / mid, 8), final=True); b.st['core']['btc'] = float(b.st['core']['btc']) + 80. / mid; b.venue.bal['BTC'] += 80. / mid; b.last_bal = b.venue.balances(); g3 = ask(90.); c3 = b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=mid))['cap_inflight_usd']
    decide(100.); g4 = ask(90.)
    check('H5. the gate\'s check 9 counts everything in flight against the owner\'s cap (M6 in-line: P_risk + the order <= the cap): with 100 USD of room a buy of 90 passes; with a resting buy of 80 older than '
          'the risk decision it is denied (G_EXPOSURE_CAP), and also after that buy filled, until the next decision knows the BTC (the first build counted only the buys placed since the decision)',
          not g1[0] and g2[:2] == (True, 'G_EXPOSURE_CAP') and abs(c2 - 80.) < 1.5 and g3[:2] == (True, 'G_EXPOSURE_CAP') and abs(c3 - 80.) < 1.5 and not g4[0], (g1, g2, c2, g3, c3, g4))


def capped_replay():
    rows = RP.days(start='2020-10-01', end='2021-05-31'); out = {}
    for usd, pct, bud in ((85., 80., 0.), (1000., 80., 0.), (1000., 100., 0.), (1000., 80., 150.)):
        r = FS.capped(usd, rows, pct=pct, budget=bud); out[(usd, pct, bud)] = {k: r[k] for k in ('days', 'orders', 'buys', 'headroom_would', 'exposure_would', 'core_would', 'guardian', 'over_cap', 'at_cap_days', 'capped_steps')}; out[(usd, pct, bud)]['ex'] = r['examples'][:2]
    F = json.load(open(os.path.join(here, 'fixtures', 's2b_fix_capped_2014_2025-12-08.json'), encoding='utf-8')); full = {(r['usd'], r['pct'], r['budget']): r for r in F['runs']}
    ok = all(v['headroom_would'] == 0 and v['guardian'] == 0 and v['core_would'] == 0 and v['exposure_would'] <= (1 if k[2] else 0) and v['over_cap'] <= .1 and v['buys'] >= 2 for k, v in out.items()) and out[(1000., 80., 0.)]['at_cap_days'] > 60 and out[(1000., 100., 0.)]['capped_steps'] == 0
    quiet_ = all(r['headroom_would'] == 0 and r['guardian'] == 0 and r['escalation_days_per_year'] <= 4. for r in full.values())
    check(f'H6. M6\'s acceptance on the executor itself, V7ns\'s daily targets of the bull phase 2020-10-01 to 2021-05-31 with the real Risk Authority and the guardian\'s audit: no G_HEADROOM, no core order that check 9 would deny and no finding under an '
          f'owner cap of 80% (85 and 1,000 USD, and 1,000 USD with the harvest ladder beside the core) and none with the default 100% cap; the stand-alone run over {" to ".join(F["span"])} at 85, 250 and 1,000 USD, the '
          f'harvest\'s too, under both caps ({len(full)} runs, tests/fixtures/s2b_fix_capped_2014_2025-12-08.json) gives {max(r["escalation_days_per_year"] for r in full.values())} escalation days a year (the design allows 4)',
          ok and quiet_ and len(full) == 8 and F['span'][1] <= '2025-12-08', (out, {k: (r['headroom_would'], r['guardian'], r['escalation_days_per_year']) for k, r in full.items()}))
    lad = full[(1000., 80., 150.)]; most = max(r['over_cap'] for r in full.values())
    check(f'H7. M6\'s "0 hard-cap breaches" in that run: met, for the core alone and with the harvest ladder beside it: after no core buy of {lad["days"]} days is the account more than {most:.2f} USD above an 80% cap (a price step). Until the '
          f'second fix round the core was sized to the cap less the BTC it held, so with the ladder two buys ended up to 4.96 USD above it and check 9 would have denied 4 orders; now its size leaves the ladder\'s resting buys their '
          f'room (live.safety.core_room_open_buys): check 9 would deny no core order, and {lad["exposure_would"]} order of the ladder itself, placed at the cap on {", ".join(lad["exposure_days"])}',
          most <= .1 and lad['over_days'] == [] and lad['core_would'] == 0 and lad['exposure_would'] <= 1 and lad['at_cap_days'] > 1000 and all(r['exposure_would'] == 0 for k, r in full.items() if not k[2]), (most, lad))


sect('H1_older_buys', headroom_older)
sect('H2_owner_cap', owner_cap)
sect('H3_drift', explained_drift)
sect('H4_owner_btc', headroom_owner_btc)
sect('H5_check9', check9_inflight)
sect('H6_capped_replay', capped_replay)


# ================================================================ G. the guardian's audit (finding 11)
def audit1(*a, started=None):
    """audit_one with the engine's last start; the code before the fix round has no such argument (these checks also run on it)"""
    try: return GD.audit_one(*a, started=started)
    except TypeError: return GD.audit_one(*a)


def guardian_pure():
    now = 1.8e9; tk = dict(bestBid='69990', bestAsk='70010'); bal = {'BTC': {'balance': '0.008'}}
    pub = dict(t=now - 10., caps={'acct': dict(cap_usd=1000., mo_usd=200., expl_usd=600.)}, lot_usd=10., booted_t=now - 1000., ext_btc=0., mid=70000.)
    b_ = lambda cid, st, q='0.004', **k: dict(dict(clientOrderId=cid, side='BUY', status=st, requestedAmountCcy1=q, executedAmountCcy1='0', price='70000'), **k)
    known = {'bl1': {}, 'bl2': {}}; one = [b_('bl1', 'NEW', '0.001')]
    listed = {s: GD.audit_one(bal, one + [b_('bl2', s)], tk, pub, known, now) for s in ('CANCELLED', 'FILLED', 'REJECTED', 'EXPIRED', 'NEW', 'PARTIALLY_FILLED', 'PENDING_NEW')}
    gone = GD.audit_one(bal, one + [b_('blZ', 'CANCELLED')], tk, pub, known, now); there = GD.audit_one(bal, one + [b_('blZ', 'NEW', '0.0003')], tk, pub, known, now)
    check('G1. the audit counts the orders the exchange still works: a cancelled, filled, refused or expired buy that a list still holds adds no exposure and is no unknown order; an open one (new, partly '
          'filled, pending) counts at its rest', all(abs(listed[s]['exposure_usd'] - 630.) < .01 and not listed[s]['findings'] for s in ('CANCELLED', 'FILLED', 'REJECTED', 'EXPIRED'))
          and all(abs(listed[s]['exposure_usd'] - 910.) < .01 and [f['kind'] for f in listed[s]['findings']] == ['headroom'] for s in ('NEW', 'PARTIALLY_FILLED', 'PENDING_NEW')) and gone['unknown'] == [] and there['unknown'] == ['blZ'],
          {s: (x['exposure_usd'], x['findings']) for s, x in listed.items()})
    big = {'BTC': {'balance': '0.0125'}}; ages = {a: GD.audit_one(big, [b_('blZ', 'NEW', '0.0003')], tk, dict(pub, t=now - a), known, now) for a in (10, 170, 200, 7200)}; nt = GD.audit_one(big, [], tk, {k: v for k, v in pub.items() if k != 't'}, known, now)
    check('G2. a record the executor has not renewed for 3 of the guardian\'s periods is no statement about now: the audit still tells the exposure it read, finds nothing against the old cap or the old books, and '
          'says how old the record is (the first build judged a record of two hours ago as if it were current)',
          all([f['kind'] for f in ages[a]['findings']] == ['headroom', 'unknown_order'] and ages[a].get('stale') is None for a in (10, 170)) and all(not ages[a]['findings'] and ages[a].get('stale') == a and ages[a]['exposure_usd'] > 800 for a in (200, 7200)) and nt.get('stale') == -1 and not nt['findings'],
          {a: (x['findings'], x.get('stale')) for a, x in ages.items()})
    z = [b_('blZ', 'NEW', '0.0003')]; r = {nm: [f['kind'] for f in audit1({'BTC': {'balance': '0'}}, z, tk, dict(pub, booted_t=bt), known, now, started=st)['findings']] for nm, bt, st in
         (('booted before the last start', now - 1000., now - 60.), ('not booted yet', None, now - 60.), ('in the grace', now - 100., now - 160.), ('after the grace', now - 400., now - 460.), ('start unknown', now - 400., None))}
    check('G3. an order the executor does not know counts only after the booted stamp of the process that runs now + 5 minutes: a stamp from before the engine\'s last start is the previous process\'s '
          '(the first build found a leftover of the previous run at once after a restart)', r == {'booted before the last start': [], 'not booted yet': [], 'in the grace': [], 'after the grace': ['unknown_order'], 'start unknown': ['unknown_order']}, r)


def guardian_process():
    # the guardian's own process on a folder: its own reads, the executor's record and books, the engine's start stamp
    h = tempfile.mkdtemp(prefix='s2bg_'); EG.HOMES.append(h); os.makedirs(os.path.join(h, 'state', 'live')); os.makedirs(os.path.join(h, 'secrets')); now = [float(int(time.time()))]
    json.dump(dict(key='k', secret='s', account_id='a'), open(os.path.join(h, 'secrets', 'cex_keys.json'), 'w')); json.dump(dict(enforce=dict(headroom='shadow')), open(os.path.join(h, 'config.json'), 'w'))
    V = dict(btc=.008, orders=[], late=None); log = []
    class Api:
        def balances(self, acc): log.append('balances'); return {'BTC': {'balance': str(V['btc'])}}
        def orders(self, acc):
            log.append('orders')
            if V['late']: books(**V['late'])                       # an order sent (and written to the books first) between the guardian's reads
            return V['orders']
        def ticker(self, pair): return dict(bestBid='69990', bestAsk='70010')
        def cancel(self, *a, **k): log.append('CANCEL')
        def __getattr__(self, k): raise AttributeError(k)
    def books(t=0., booted=-1000., expl=600., core=.008, orders=(), **k):
        json.dump(dict(dict(mode='live', core=dict(btc=core), orders={c: {} for c in orders}, headroom_pub=dict(t=now[0] + t, booted_t=None if booted is None else now[0] + booted, caps={'acct': dict(cap_usd=700., mo_usd=50., expl_usd=expl)}, lot_usd=10., ext_btc=0., mid=70000.)), **k),
                  open(os.path.join(h, 'state', 'live', 'state.json'), 'w'))
    def port(t): p = os.path.join(h, 'state', 'port.txt'); open(p, 'w').write('1'); os.utime(p, (now[0] + t, now[0] + t))
    g = GD.Guardian(h, api_factory=lambda k, s: Api(), notify=lambda t: None, clock=lambda: now[0]); o_ = lambda c: dict(clientOrderId=c, side='BUY', status='NEW', requestedAmountCcy1='0.0003', executedAmountCcy1='0', price='69000')
    recs = lambda: [json.loads(x) for x in open(os.path.join(h, 'state', 'guardian.jsonl'), encoding='utf-8')] if os.path.exists(os.path.join(h, 'state', 'guardian.jsonl')) else []
    out = {}
    def look(nm): a = g.audit()[0]; out[nm] = ([f['kind'] for f in a['findings']], a['exposure_usd'], a.get('stale'))
    port(-5000.); books(); look('explained')
    books(core=.016); look('the books say twice the BTC'); V['btc'] = .012; books(core=.008); look('the venue holds more than the books'); V['btc'] = .008
    V['orders'] = [o_('blA')]; books(); look('unknown'); books(orders=('blA',)); look('known'); books(stale_hold={'blA': now[0]}); look('held back by the executor'); books(twin_ext=['blA']); look('another copy\'s')
    V['late'] = dict(orders=('blA',)); books(); look('sent between the reads'); V['late'] = None
    port(-60.); books(); look('restarted a minute ago'); port(-5000.); books(t=-4000.); look('the executor is down'); n_stale = sum(1 for r in recs() if r['ev'] == 'audit_stale'); look('the executor is down'); n_stale2 = sum(1 for r in recs() if r['ev'] == 'audit_stale')
    want = {'explained': [], 'the books say twice the BTC': [], 'the venue holds more than the books': ['headroom'], 'unknown': ['unknown_order'], 'known': [], 'held back by the executor': [], 'another copy\'s': [], 'sent between the reads': [],
            'restarted a minute ago': [], 'the executor is down': []}
    check('G4. the guardian\'s process: the exposure is the venue\'s own number (books that say twice the BTC change nothing; more BTC on the venue than the plan explains is found), an order the executor holds back '
          'as a leftover or names as the other copy\'s is its business, an order sent between the guardian\'s two reads is known (the books are read after the venue), after a restart of the engine nothing is '
          'unknown yet, and while the executor is down the audit is n/a, said once an hour (audit_stale); nothing is ever cancelled',
          {k: v[0] for k, v in out.items()} == want and out['the books say twice the BTC'][1] == out['explained'][1] == 560. and out['the executor is down'][2] == 4000 and n_stale == n_stale2 == 1 and 'CANCEL' not in log, (out, n_stale, n_stale2))
    # the executor: the previous process's stamp is gone from the books it loads, before its first sync
    E = mk(core=.3); b = E.bot; b._booted = False; fill(E, 2); st0 = (b.st['headroom_pub'] or {}).get('booted_t'); b._persist()
    b2 = LB.LiveBot(b.home, cfg=b.cfg, notify=lambda t: None, clock=b.clock, sim_quote=lambda: dict(b.last_quote), log=lambda *a: None)
    check('G5. a new process of the executor publishes no booted stamp of the one before it: the stamp is None in its books until its own first sync', st0 is not None and (b2.st.get('headroom_pub') or {}).get('booted_t', 0) is None, (st0, (b2.st.get('headroom_pub') or {}).get('booted_t', 0)))


sect('G1_audit', guardian_pure)
sect('G4_guardian_process', guardian_process)


# ================================================================ F. the day's turnover, the flow brake and conservation in the executor's own wiring (findings 9, 10)
def newday(E): E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 + 300)


def turnover():
    def quiet(**sl):
        """a new UTC day on which V7ns changes nothing: the core already holds its target"""
        E = mk(core=.3, cfg=dict(sleeves=dict(dict(core=True, bid=False, swing=False, lab=False), **sl))); fill(E, 4); newday(E); fill(E, 3); return E, E.bot
    def buy(b, sleeve, usd, n=0, **k):
        mid = b.last_quote['mid']; c = f'bl{sleeve[:2]}_t{n}'; b.st['orders'][c] = dict(dict(cid=c, sleeve=sleeve, side='buy', type='Limit', qty=usd / mid, price=mid, tif='GTD', placed=b.clock() - 5, status='open', filled=0., final=False, chase=None), **k)
    told = lambda b: codes(b).get('turnover_would', 0); r = {}
    E, b = quiet(bid=True); E.plan['twin'].update(value=1000., bid=dict(state=1, level=b.last_quote['bid'] * .97, notional=140., placed='w1', hold_days=2)); b.st['bid']['last_window'] = 'w1'; fill(E, 1); buy(b, 'bid', 140.); fill(E, 2)
    E.plan['twin']['bid'] = dict(state=2, level=None, notional=None, placed='w1'); fill(E, 1); r['range buy in its plan'] = (b._turnover(b.clock(), b.last_quote['mid']), told(b))
    E, b = quiet(bid=True); buy(b, 'bid', 140.); fill(E, 2); r['range buy with no plan'] = (b._turnover(b.clock(), b.last_quote['mid']), told(b))
    E, b = quiet(); buy(b, 'core', 12.); fill(E, 2); r['one small order'] = (b._turnover(b.clock(), b.last_quote['mid']), told(b))
    E, b = quiet()
    for i in range(8): buy(b, 'core', 30., i, final=True, status='cancelled', cancel_t=b.clock())
    buy(b, 'core', 30., 9); fill(E, 1); r['re-placed after eight cancels'] = (b._turnover(b.clock(), b.last_quote['mid']), told(b))
    E, b = quiet(lab=True); b.cfg['lab_rules'] = ['r1']; seq = []
    for t_ in (0., 1., 0., 1., 1., 0.): b.st['lab'].update(targets=dict(r1=t_), share=.1); b._flow_step(); seq.append(round((b.st['flow']['day'].get('sl') or {}).get('lab', 0.), 1))
    lots = PL.param('flow.turnover_k_lots') * b.venue.limits().min_usd(b.last_quote['mid']); w = b.safe('swing_max_share', 0); sw_ = lambda b_: b_._sleeve_plan(b_.last_quote)['swing'] if hasattr(b_, '_sleeve_plan') else -1.
    E2, b2 = quiet(swing=True); s0 = sw_(b2); b2.cfg['safety'] = dict(b2.cfg.get('safety') or {}, swing_real=True, swing_needs_confirm=False); b2.plan['swing'] = dict(p=.5, theta=.65); s1 = sw_(b2); b2.plan['swing'] = dict(p=.8, theta=.65); s2 = sw_(b2)
    a, c, d, e = (r[k] for k in ('range buy in its plan', 'range buy with no plan', 'one small order', 're-placed after eight cancels'))
    check('F1. the day\'s turnover cap on a day with no V7ns change (M5 c): a range buy of the plan\'s own amount is explained, also after the plan\'s window turned into a holding (the first build called it an owner-only '
          'stop); the same buy with no plan behind it passes the cap and is recorded; the additive floor of 4 lots lets one small order go; eight cancelled orders and one in their place are one order\'s turnover; '
          'the lab explains its target\'s rises, and the swing its share only while it trades the account\'s money and a signal is there',
          a[1] == 0 and a[0]['used'] >= 139. and a[0]['expl'] >= 135. and c[1] == 1 and c[0]['expl'] < 5. and d[1] == 0 and d[0]['used'] >= 11. and d[0]['expl'] < 3. and d[0]['cap'] >= lots - .01 and e[1] == 0 and abs(e[0]['used'] - 30.) < .5
          and seq[0] == 0. and seq[1] > 90. and seq[2] == seq[1] and abs(seq[3] - 2 * seq[1]) < 1. and seq[4] == seq[3] == seq[5] and s0 == 0. and s1 == 0. and abs(s2 - w * b2.eq_used(b2.last_quote)) < .01, (r, seq, lots, s0, s1, s2))


def conservation_bot():
    E = mk(dict(ALL_ON), core=.5); b = E.bot
    for _ in range(2): E.comp(E.plan); E.step(1, dt=30.)
    k = next(iter(b.st['chases'])); ch = b.st['chases'][k]; q0 = float(ch['qty']); mid = b.last_quote['mid']; now = b.clock(); kid = lambda i, **x: b.st['orders'].__setitem__(f'blk{i}', dict(dict(cid=f'blk{i}', sleeve='core', side='buy', qty=q0, price=mid, placed=now - 100., status='open', filled=0., final=False, chase=k), **x))
    def ask(q=q0, chase=k):
        g = b._gate(dict(sleeve='core', side='buy', qty=round(q, 8), price=mid, otype='Limit', chase=chase, decision=ch.get('dec'))); return sorted({c for c, _ in g.get('codes') or [] if c in ('G_CONSERVATION', 'G_FLOW')}), sorted({x[0] for x in list(g.get('codes') or []) + list(g.get('waits') or []) if x.prov == 'flow_brake'})
    base = {c for c, r in b.st['orders'].items() if r.get('chase') == k}; cut = lambda: b._chase_slices(ch, mid) if hasattr(b, '_chase_slices') else None
    for c in base: b.st['orders'].pop(c)
    r = {}; r['nothing sent'] = ask()
    kid(1, status='unknown'); r['a child the venue did not answer'] = ask(); kid(1, status='unknown', placed=now - 1000.); r['the same, sent 17 minutes ago'] = ask(); kid(1, status='open'); r['a live child'] = ask(); kid(1, status='filled', final=True, filled=q0); r['filled'] = ask()
    kid(1, status='cancelled', final=True, filled=0., cancel_t=now - 5.); b.st['gate']['ft'] = {'blk1': now - 5.}; r['cancelled 5 s ago'] = ask(); kid(1, status='cancelled', final=True, filled=0., cancel_t=now - 100.); b.st['gate']['ft'] = {'blk1': now - 90.}; r['cancelled 90 s ago'] = ask()
    for i in range(2, 22): kid(i, status='cancelled', final=True, filled=0., cancel_t=now - 100., placed=now - 5000.)
    r['the 22nd child'] = ask(); b.plan['state'] = dict(enforce=True, exec=dict(slice=.25)); n25 = cut(); r['the 22nd child, four slices'] = ask(); b.plan.pop('state'); b.cfg['max_order_usd'] = q0 * mid / 5.5; n6 = cut()
    b.cfg['max_order_usd'] = 0; b.cfg['exec_split'] = True; b.depth_fn = lambda s: .01; nd = cut(); b.cfg['exec_split'] = False; n1 = cut()
    C = ['G_CONSERVATION']
    check('F2. conservation per intent in the executor\'s own context (M5 b): the first order of a chase passes; with a live child, a child the venue never answered (at full size, also when the ten-minute window no longer sees it), or a filled one, the same quantity '
          'again is G_CONSERVATION; a child cancelled 5 seconds ago makes it a wait of the flow brake, one cancelled 90 seconds ago makes no difference; the 22nd child is past k, and k grows by the slices the '
          'chase\'s own path makes (the enforced market state\'s slice, max_order_usd, the depth split)',
          r == {'nothing sent': ([], []), 'a child the venue did not answer': (C, C), 'the same, sent 17 minutes ago': (C, C), 'a live child': (C, C), 'filled': (C, C), 'cancelled 5 s ago': ([], ['G_SETTLE']), 'cancelled 90 s ago': ([], []), 'the 22nd child': (C, C), 'the 22nd child, four slices': ([], [])}
          and n25 == 4 and n6 == 6 and nd == math.ceil(q0 * mid / EXE.MIN_SLICE_USD - 1e-9) and n1 == 1, (r, n25, n6, nd, n1))


def brake_bot():
    # a runaway: every minute one more live buy on a chase that already has one; the brake sees the sends no intent explains
    def run(storm, side='buy', n=14):
        E = mk(core=.5); b = E.bot; fill(E, 2); mid = b.last_quote['mid']; b._chases = lambda q: None; b._core = lambda q: None; pl0 = b.venue.place
        if storm == 'unanswered':
            def place(*a, **k): raise CX.CexError('timeout (test)')
            b.venue.place = place
        b.st['chases']['cX'] = dict(id='cX', sleeve='core', side=side, qty=.01, filled=0., start=b.clock(), cid=None, urgent=False, last=0., market=False); ctx = []
        for i in range(n):
            E.comp(E.plan); E.step(1, dt=60.); r_ = b._place('core', side, .0003, round(mid * (.97 if side == 'buy' else 1.03), 1), tif='GTC', chase='cX')
            if storm == 'resend and cancel' and i: b._cancel(r_)                     # the extra child is gone before the minute ends: no extra live order is left to see
            ctx.append(bool(b._flow_ctx(dict(sleeve='core', side='buy', price=mid)).get('tripped')))
        fw = [x for x in blocks(b) if x['code'] == 'flow_brake_would']; last = (b.st['flow'].get('trip') or {}).get('t')
        E.comp(E.plan); E.T[0] = float(last or E.T[0]) + 30.; near = bool(b._flow_ctx(dict(sleeve='core', side='buy', price=mid)).get('tripped')); E.T[0] += 60.; far = bool(b._flow_ctx(dict(sleeve='core', side='buy', price=mid)).get('tripped'))
        return dict(kinds=[x.get('kind') for x in fw], near=near, far=far, exits=b.st['flow'].get('exits'), sent=len(b._flow_cur()['sent']), n=len(fw), live=sum(1 for r in b.st['orders'].values() if r.get('chase') == 'cX' and not r.get('final') and not r.get('cancel_req')))
    st = run('resend'); ex = run('unanswered', side='sell'); by = run('unanswered'); rc = run('resend and cancel')
    check('F3. the flow brake in the executor: more live buys on one chase than its intent explains trip it within minutes as a money-rule cause; the trip is in the gate\'s context for its own minute and not '
          'for good; the same when every extra order is cancelled again within its minute and none stays live; sells the venue never answers (exit attempts) are counted apart and never trip it, the same '
          'buys do (as data-integrity: the exchange did not answer)',
          st['n'] >= 1 and set(st['kinds']) == {'money'} and st['near'] and not st['far'] and ex['n'] == 0 and ex['exits'] >= 12 and by['n'] >= 1 and set(by['kinds']) == {'integrity'} and rc['n'] >= 1 and set(rc['kinds']) == {'money'} and rc['live'] <= 1, (st, ex, by, rc))
    # the brake alone: it does not end by itself, and how late one ack may come
    B = PT.FlowBrake()
    for c in range(1, 9): B.cycle(c * 60., [f'x{c}'], 0, [], 0, 0, 0, 1, 1)
    h0 = copy.deepcopy(B.s['halted'])
    for c in range(9, 400): B.cycle(c * 60., [f'x{c}'], 1, [f'x{c}'], 1, 0, 0, 1, 1)
    h1 = copy.deepcopy(B.s['halted']); B.reset()
    def late(n):
        """one order whose ack comes n minutes after it was sent, in a chase that otherwise runs clean: does it trip the brake?"""
        X = PT.FlowBrake(); why = None
        for c in range(1, 40): why = why or X.cycle(c * 60., ['a'] if c == 5 else [], 0, ['a'] if c == 5 + n else [], 0, 0, 0, 1 if c >= 5 else 0, 1)
        return why
    L = {n: late(n) for n in range(0, 12)}
    check('F4. the brake alone: once tripped it stays so however clean the flow gets, until it is reset (M5: it never resumes by itself); one ack that comes up to 6 minutes late never trips it, from 7 minutes on '
          'it does: with D9.6\'s values a single send the venue leaves unanswered for 7 minutes is a trip (a limit of the brake, listed with the acceptance items: M5\'s run with clean API-degradation episodes)',
          h0 and h1 == h0 and B.s['halted'] is None and [n for n, w in L.items() if w] == list(range(7, 12)), (h0, h1, L))


def kill_record():
    E = mk(core=.5); b = E.bot; fill(E, 2); mid = b.last_quote['mid']; now = b.clock()
    def orders(buys, sells):
        for c in [c for c in b.st['orders'] if c.startswith('blq')]: b.st['orders'].pop(c)
        for i in range(buys + sells): b.st['orders'][f'blq{i}'] = dict(cid=f'blq{i}', sleeve='core', side='buy' if i < buys else 'sell', qty=.0003, price=mid, placed=b.clock() - 60. * i, status='filled', filled=.0003, final=True)
    n = {}; orders(3, 5); b._flow_step(); n['8 orders'] = codes(b).get('kill_exits_would', 0); orders(3, 12); b._flow_step(); b._flow_step(); n['3 buys, 12 exits'] = codes(b).get('kill_exits_would', 0)
    E.T[0] += 3700.; orders(14, 2); b._flow_step(); n['14 buys, 2 exits'] = codes(b).get('kill_exits_would', 0)
    check('F5. what M5 (d) would change in the kill switch is recorded: more than 12 orders in the hour of which at most 12 are no exits is one kill_exits_would an hour; too few orders, or too many without the '
          'exits, are none', n == {'8 orders': 0, '3 buys, 12 exits': 1, '14 buys, 2 exits': 1}, n)


sect('F1_turnover', turnover)
sect('F2_conservation', conservation_bot)
sect('F3_brake', brake_bot)
sect('F5_kill_record', kill_record)


def degraded_api():
    # M5: "at most 1 false brake per simulated year on clean V7ns ..., with clean API-degradation episodes injected (timeouts, 429s, late cancel confirmations, a 2025-10-10-like window)"
    rows = RP.days(start='2021-05-01', end='2021-05-25'); R = {}
    for kind in (None,) + FS.EPISODES:
        X = [FS.degraded(cap, rows, kind) for cap in (85., 250., 1000.)]
        R[kind or 'clean'] = dict(episodes=sum(x['episodes'] for x in X), orders=sum(x['orders'] for x in X), money=sum(x['trips']['money'] for x in X), integrity=sum(x['trips']['integrity'] for x in X), other=sum(sum(x['other'].values()) for x in X), halts=sorted({h for x in X for h in x['halts']}))
    trip = lambda k: R[k]['money'] + R[k]['integrity']; quiet_ = ('clean', 'timeouts', 'late cancels', 'window')
    check(f"F6. M5's clean run with API-degradation episodes injected, on the executor's own chase (85, 250 and 1,000 USD, a 20-minute episode inside every chase): an answer that never comes for an order that reached the "
          f"venue ({R['timeouts']['episodes']} episodes), cancels that take effect 5 minutes late ({R['late cancels']['episodes']}) and a window in which nothing answers ({R['window']['episodes']}) trip nothing; a send that never reached the "
          f"venue trips the brake in {trip('lost sends')} of {R['lost sends']['episodes']} episodes and HTTP 429 in {trip('429')} of {R['429']['episodes']}, always as data-integrity (an automatic resume within the cap), never as the owner-only money rule; "
          f"no turnover, conservation or kill-switch record. So the design's 'at most 1 false brake a simulated year' holds only while such episodes hit a chase at most once a year (it gives no rate): NOT MET as an "
          f"unconditional statement, and this line pins it", all(trip(k) == 0 for k in quiet_) and all(R[k]['money'] == 0 and R[k]['other'] == 0 and not R[k]['halts'] for k in R) and all(R[k]['episodes'] >= 5 for k in FS.EPISODES)
          and 1 <= trip('lost sends') <= R['lost sends']['episodes'] and 1 <= trip('429') <= R['429']['episodes'], R)


sect('F6_degraded_api', degraded_api)


# ================================================================ C. the collar: its reference, its bands at an hour's start, its quote (findings 8, 12)
def feed(R, t0, n, mid_fn, bs_fn=None, bn_fn=None, spread=1.2e-4):
    for i in range(n):
        for k in (1, 31):
            t = t0 + i * 60 + k; m = mid_fn(i); h = m * spread / 2.; bs = bs_fn(i) if bs_fn else m; bn = bn_fn(i) if bn_fn else m / 1.0003
            RF.feed(R, t, round(m - h, 2), round(m + h, 2), bs=(bs, t), bn=(bn, t))


def hour_start():
    m0 = 70000.; R = RF.fresh(); feed(R, T0, 6 * 60, lambda i: m0); feed(R, T0 + 6 * 3600, 60, lambda i: m0 * 1.006, bs_fn=lambda i: m0, bn_fn=lambda i: m0 / 1.0003)      # six quiet hours, then one hour of CEX.IO 60 bp over both
    t7 = T0 + 7 * 3600; w = {}; r = {}
    before = RF.context(R, t7 - 25., m0 - 4, m0 + 4, q_t=t7 - 25., bs=(m0, t7 - 25.), bn=(m0 / 1.0003, t7 - 25.))
    for s in (5, 35, 65, 125):
        RF.feed(R, t7 + s, m0 - 4, m0 + 4, bs=(m0, t7 + s), bn=(m0 / 1.0003, t7 + s)); C = RF.context(R, t7 + s, m0 - 4, m0 + 4, q_t=t7 + s, bs=(m0, t7 + s), bn=(m0 / 1.0003, t7 + s)); w[s] = round(C['w2'] * 1e4, 1); r[s] = C['hours']
    try: v = [RF.bands(R)[1], RF.bands(R, None, t7 + 125)[1]]
    except TypeError: v = [RF.bands(R)[1], None]                                                  # the code before the fix round takes no moment
    check('C1. the bands (arm C: the prior M complete hours) hold the hour that just ended from the first second of the next one: an hour of CEX.IO 60 bp over both references gives w2 = 2 x 60 bp at 07:00:05 '
          'already (the first build waited for the first minute of the new hour to close, 07:01), counted once, and not while that hour still runs',
          before['w2'] * 1e4 < 41 and len(set(w.values())) == 1 and abs(w[5] - 120.8) < 1. and set(r.values()) == {7} and v[1] is not None and abs(v[0] - v[1]) < 1e-12, (before['w2'] * 1e4, w, r, v))


def weak_reference():
    m0 = 70000.; R = RF.fresh(); feed(R, T0, 8 * 60 + 5, lambda i: m0); now = T0 + 8 * 3600 + 5 * 60 + 40.; mid = m0 * 1.007
    x = lambda bs, bn: RF.context(R, now, mid - 4, mid + 4, q_t=now, bs=(m0, now) if bs else None, bn=(m0 / 1.0003, now) if bn else None)
    f = lambda C, exit=False: PT.collar(dict(side='sell' if exit else 'buy', price=mid + 4), C, not exit, exit, 'core', 'risk', now)
    three, two, twob = x(1, 1), x(1, 0), x(0, 1); r = {k: ([c for c, _ in f(C)[0]], [c for c, _ in f(C)[1]]) for k, C in (('three', three), ('bitstamp', two), ('binance', twob))}; txt = f(two)[1][0][1] if f(two)[1] else ''
    E = mk(dict(gate='shadow')); b = E.bot
    for i in range(3): E.comp(E.plan); E.plan['ref'] = {}; b.ref_live = {}; E.step(1, dt=30.)                                    # no Binance at all: Bitstamp and CEX.IO only
    k0 = len(blocks(b)); b._place('harvest', 'buy', .0003, round(E.P[0] * .98, 1), tif='GTC'); new = [y['code'] for y in blocks(b)[k0:]]; v2 = b.collar_view().get('n_src')
    check('C2. with one outside source the median of two is their mean, so CEX.IO 70 bp over Bitstamp shows as 35 bp and passes a 40 bp band that three sources enforce (arm C as it was tested: "of those '
          'present"): the collar does not tighten it, and says so: the order carries collar_weak with the source, the full distance and the band, in the ledger too (collar_weak_would), and the page shows '
          'how many sources there are; with three sources, and for an exit, there is no such note',
          three['n_src'] == 3 and two['n_src'] == 2 == twob['n_src'] and r['three'][0] == ['G_COLLAR_REF', 'G_COLLAR_REF'] and r['three'][1] == [] and r['bitstamp'] == ([], ['collar_weak']) and r['binance'] == ([], ['collar_weak'])
          and 'Bitstamp' in txt and ' 70 ' in txt and ' 35 ' in txt and not any(c == 'collar_weak' for c, _ in f(two, True)[1]) and 'collar_weak_would' in new and GA.GATES['collar_weak_would']['kind'] == 'note' and v2 == 2, (r, txt, new, v2))
    # the age of CEX.IO's own quote at the order (O7), in the executor
    E = mk(dict(ALL_ON, collar='on')); b = E.bot
    for _ in range(4): E.comp(E.plan); E.step(1, dt=30.)
    def ask(age): b.last_quote['t'] = b.clock() - age; g = b._gate(dict(sleeve='harvest', side='buy', qty=.0003, price=b.last_quote['bid'], otype='Limit')); return [w for c, w in g.get('codes') or [] if c == 'G_SAFETY_INPUT' and 'CEX.IO' in w], bool(g.get('enforce'))
    a5, a59, a90 = ask(5.), ask(59.), ask(90.)
    check('C3. the executor hands the collar the time of its CEX.IO quote: a quote 90 seconds old fails closed for a buy (G_SAFETY_INPUT, enforced with the collar on), one of 59 seconds does not',
          a5[0] == [] and a59[0] == [] and len(a90[0]) == 1 and a90[1], (a5, a59, a90))


def l1_pending_exit():
    out = {}
    for nm, en in (('everything on', dict(ALL_ON, collar='on')), ('the gate on, B3 off', dict(ALL_ON, **B3_OFF)), ('defaults', {'gate': 'shadow'}), ('B3 off', dict({'gate': 'shadow'}, **B3_OFF))):
        b, r = FS.l1_exit(en); c = codes(b); out[nm] = dict(r, paged=c.get('mon_exit_blocked', 0), note=c.get('G_STALE_QUOTE_would', 0), sold=round(sum(float(x.get('qty') or 0) for x in b.st['orders'].values() if x.get('sleeve') == 'core' and x.get('side') == 'sell'), 8))
    on, gon, df, off = out['everything on'], out['the gate on, B3 off'], out['defaults'], out['B3 off']; same = lambda x, y: x['first'] == y['first'] and x['sold'] == y['sold'] and x['order'] == y['order']
    check('C4. M4\'s acceptance item "an L1 episode with a pending exit", in the executor: CEX.IO\'s quote frozen 60 bp under both references (L1a on) at the moment the core must sell: its first sale goes out within '
          '2 steps, the same with every mechanism on, at the defaults and with B3 off, and the exits watchdog pages nothing; a buy of the core and of a sleeve at that moment meets G_STALE_QUOTE, enforced '
          'only with the collar on', on['l1a'] and df['l1a'] and on['l1a_after'] and same(on, gon) and same(df, off) and on['first'] == df['first'] and on['first'] is not None and on['first'] <= 2 and off['sold'] > .005
          and not on['paged'] and not df['paged'] and all('G_STALE_QUOTE' in on['buys'][s][1] and on['buys'][s][0] for s in ('core', 'harvest')) and all('G_STALE_QUOTE' in df['buys'][s][1] and not df['buys'][s][0] for s in ('core', 'harvest')) and on['note'] >= 1, out)


sect('C1_hour_start', hour_start)
sect('C2_weak_reference', weak_reference)
sect('C4_l1_exit', l1_pending_exit)


# ================================================================ N. the notes that are written once a day, and the executor's wiring of the ladder (findings 9, 15)
def daily_notes():
    E = mk(dict(gate='shadow'), core=.3); b = E.bot; rng = random.Random(3); n = {}
    def run(hours, bn=True, vol=None):
        for _ in range(int(hours * 60)):
            E.comp(E.plan); E.T[0] += 60. + rng.uniform(-2., 9.); E.plan['px'] = E.P[0]; E.plan['ref'] = {}; b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0]); b.ref_live = dict(dict(bitstamp=(E.P[0], E.T[0])), **(dict(binance=(E.P[0] * 1.0003, E.T[0])) if bn else {}))
            if vol: b.plan['ref_vol'] = vol
            b._bal_t = 0; b.step()
    E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 + 60)                      # the start of a UTC day
    k0 = codes(b); run(17); k1 = codes(b); run(3); k2 = codes(b); d = lambda a, c, k: a.get(k, 0) - c.get(k, 0)
    check('N1. "once a day" is once a UTC day in the running bot, whose steps do not come at round times: over 18 hours without the engine\'s volatility the sentinel says n/a once (the first build wrote it '
          'again after every bar that came a few seconds late), and the ladder says once that hours without both references were not evaluated (its Binance ratio needs six hours)',
          d(k1, k0, 'sentinel_na') == 1 and d(k1, k0, 'venue_na') == 1 and d(k2, k1, 'sentinel_na') == 0 and d(k2, k1, 'venue_na') == 0, (dict(k0), dict(k1), dict(k2)))
    E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 + 60); k3 = codes(b); run(2, vol=dict(sigma_d=.02, slots=[1. / 288] * 288)); k4 = codes(b); na0 = b.collar_view()['venue'].get('na'); run(2, bn=False); k5 = codes(b); na1 = b.collar_view()['venue'].get('na')
    check('N2. with the volatility and both references neither note is written, and when Binance stops the ladder says so within the hour and the page shows it (L1a, L1b and L2a are not evaluated: n/a, never a silent pass)',
          d(k4, k3, 'sentinel_na') == 0 and d(k4, k3, 'venue_na') == 0 and na0 is False and d(k5, k4, 'venue_na') == 1 and na1 is True and (GA.GATES.get('venue_na') or {}).get('kind') == 'note', (d(k4, k3, 'sentinel_na'), d(k4, k3, 'venue_na'), na0, d(k5, k4, 'venue_na'), na1))


def l2a_bot():
    # a UTC day of CEX.IO 30 bp under both references, minute by minute through the executor's own step of the ladder
    E = mk(dict(gate='shadow'), core=.3); b = E.bot; E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 - 6.5 * 3600); m0 = 70000.; rng = random.Random(5); told = lambda: [e for e in b.st['events'] if 'L2a' in e['text']]; n = {}
    def minutes(k, gap):
        for _ in range(k):
            E.T[0] += 60.; m = m0 * (1 + gap) + rng.uniform(-3, 3); q = dict(bid=round(m - 4, 1), ask=round(m + 4, 1), mid=m, t=E.T[0]); b.last_quote = q; b.px_live = (m0, E.T[0]); b.ref_live = dict(bitstamp=(m0, E.T[0]), binance=(m0 * 1.0003, E.T[0])); b._ref_step(q)
    minutes(6 * 60 + 30, 0.); n['quiet'] = len(told()); minutes(1439, -.003); n['before the day closes'] = len(told()); minutes(3, 0.); n['after'] = len(told()); fz = [x for x in blocks(b) if x['code'] == 'venue_freeze_would']; on = bool((b.st.get('venue_w') or {}).get('l2a'))
    minutes(1440, 0.); n['the day after'] = len(told()); off = bool((b.st.get('venue_w') or {}).get('l2a'))
    check('N3. an L2a that the executor\'s own ladder finds is said to the owner: a day of CEX.IO 30 bp under both references is told once when the day closes, with the exit checklist, and recorded as the buy '
          'freeze it would ask for; the next normal day ends the episode', n == {'quiet': 0, 'before the day closes': 0, 'after': 1, 'the day after': 1} and 'רשימת היציאה' in told()[0]['text'] and len(fz) == 1 and fz[0]['level'] == 'l2a' and on and not off, (n, fz, on, off))


def clean_children():
    rows = RP.days(start='2021-05-01', end='2021-06-10'); R = []; seen = collections.Counter()
    for cap in (85., 1000.):
        n0 = len(HX.HOMES); r = RP.run(cap, rows, enforce=dict(gate='shadow'), steps=24, fill_from=99, dt=60., drift=.0004, cfg_extra=dict(chase_max_hours=.3, reprice_minutes=5.)); R.append(r)
        d = os.path.join(HX.HOMES[n0], 'state', 'live', 'blocks')
        for f in os.listdir(d) if os.path.isdir(d) else []: seen.update(json.loads(x)['code'] for x in open(os.path.join(d, f), encoding='utf-8') if x.strip())
    b3 = {c: n for c, n in seen.items() if c.split('_would')[0] in ('G_COLLAR_TOUCH', 'G_COLLAR_REF', 'G_VELOCITY', 'G_STALE_QUOTE', 'G_FLOW', 'G_CONSERVATION', 'G_HEADROOM') or c in ('flow_brake_would', 'turnover_would', 'kill_exits_would')}
    check(f'N4. the clean run on the executor\'s own chase (M5, M2 test 6): {sum(r["days"] for r in R)} decision-days at 85 and 1,000 USD whose maker orders are left behind, re-priced and then crossed '
          f'({sum(r["clean"] for r in R)} core orders, {sum(r["children"] for r in R)} of them later children) with B3 at its defaults: not one would-deny or would-stop of the collar, the flow brake, conservation, the '
          f'turnover cap or the headroom', not b3 and sum(r['children'] for r in R) >= 20 and not any(r['false'] for r in R), (b3, [(r['clean'], r['children'], r['false'][:2]) for r in R]))


sect('N1_daily_notes', daily_notes)
sect('N3_l2a', l2a_bot)
sect('N4_clean_chase', clean_children)


SC.cleanup()
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
