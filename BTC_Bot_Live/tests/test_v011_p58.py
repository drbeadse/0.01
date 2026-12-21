"""V0.11 stage 1, batch P58 (the owner's decision, task 58): the fixed minimum move in place of fees, and the rules management page.
P58-1  one policy for every decision a fee used to decide (app/minmove.py, config "move_policy"): the harvest's sale target floor (the real
       lots and the paper ladders), the swing's target floor, the missed report's NEED and the board's cost gate. off = stage 0 exactly
       (the same numbers, bit for bit); shadow (the default) = stage 0 decides and each decision records what the minimum move would
       change; on = 0.5% decides; measured = the rolling measured round trip (0.25% while nothing is measured). The frozen V7 core is not
       touched.
P58-2  the pages show the decision threshold as the minimum move, not the fee rate (engine_safety.fee_display_min_move); fees stay in the
       ledger; an alert when CEX.IO starts charging (engine_safety.fee_charge_alert).
P58-3  the rules page (/rules, GET /api/rules, POST /api/rules/set) on the M1 registry: every rule and percentage with its description,
       default, bounds and value now; an edit is checked against its declaration and approved by a click (consent rules_edit); an edit
       that makes trading more aggressive waits the 24-hour governance (engine_safety.rules_gov), one that lowers risk applies at once;
       every request is logged.
P58-4  the tax profile (config "tax": profile), empty = set later, generic rule types only (no country), edited on the same page.
Each check fails on the stage-0 code (the module, the parameters or the routes do not exist there, or the numbers differ) and passes on
the change. Throwaway folders, the in-process paper venue and mock amounts only: no internet, no keys, no real orders."""
import os, sys, json, time, copy, re, traceback
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, harvest as HV, board as BD, missed as MS, consent as CNSN, policy as PL
try: import minmove as MM
except ImportError: MM = None
import numpy as np, pandas as pd


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def recs(folder):
    d = os.path.join(folder, 'minmove'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


# ================================================================ P58-1: the policy function
def p1_policy():
    s0 = 2 * .0025 + .003
    u_off = MM.use('hv_target', s0, dict(mode='off')); u_sh = MM.use('hv_target', s0, dict(mode='shadow')); u_on = MM.use('hv_target', s0, dict(mode='on'))
    u_me = MM.use('hv_target', s0, dict(mode='measured'), MM.measured_rt(dict(observed=0.0004))); u_mf = MM.use('hv_target', s0, dict(mode='measured'), MM.measured_rt(dict(observed=None)))
    check('P1a. one policy function: off and shadow use the stage-0 threshold itself (the same number), on the fixed minimum move (0.5%), measured the rolling measured '
          'round trip (twice the measured maker fee) or 0.25% while nothing is measured; shadow is the default', u_off['use'] is s0 and u_sh['use'] is s0 and u_on['use'] == .005
          and abs(u_me['use'] - .0008) < 1e-15 and u_mf['use'] == .0025 and MM.cfg_of(None)['mode'] == 'shadow' and MM.DEF == dict(mode='shadow', min_move_pct=.5, measured_fallback_pct=.25),
          (u_off, u_on, u_me, u_mf))
    bad = MM.cfg_of(dict(mode='turbo', min_move_pct=0.01, measured_fallback_pct='x'))
    check('P1b. a value outside its declaration is never used (an unknown mode, a minimum move under 0.1% or over 5%): the default stands',
          bad == dict(mode='shadow', min_move_pct=.5, measured_fallback_pct=.25) and not MM.validate('min_move_pct', 0.05)['ok'] and not MM.validate('mode', 'turbo')['ok']
          and MM.validate('min_move_pct', '0.7') == dict(ok=True, value=.7), bad)
    a1 = MM.loosens(dict(mode='shadow'), dict(mode='on'), fee=.0025)[0]; a0 = MM.loosens(dict(mode='shadow'), dict(mode='on'), fee=0.)[0]
    a2 = MM.loosens(dict(mode='on'), dict(mode='on', min_move_pct=.3), fee=0.)[0]; a3 = MM.loosens(dict(mode='on'), dict(mode='on', min_move_pct=.8), fee=0.)[0]
    a4 = MM.loosens(dict(mode='on'), dict(mode='shadow'), fee=0.)[0]; a5 = MM.loosens(dict(mode='shadow'), dict(mode='off'), fee=.0025)[0]
    check('P1c. what makes trading more aggressive is computed from the real-money floors: on while the account pays 0.25% lowers the harvest floor (0.8% -> 0.5%: waits); '
          'on at a measured 0% raises it (0.3% -> 0.5%: at once); a lower minimum move waits, a higher one does not; back to the fee at 0% lowers it; off from shadow moves nothing',
          a1 and not a0 and a2 and not a3 and a4 and not a5, (a1, a0, a2, a3, a4, a5))
    T = MM.thresholds(dict(mode='shadow'), fee=.0025)
    check('P1d. the decisions under the policy: the harvest and swing target floors (real money), the missed report\'s NEED and the board\'s cost gate (reports); '
          'their stage-0 thresholds are the fee-based ones (0.8% at 0.25%, none, 0.51%, 0.55%)', set(MM.DECISIONS) == {'hv_target', 'swing_target', 'missed_need', 'cost_gate'}
          and abs(T['hv_target']['stage0'] - .008) < 1e-15 and T['swing_target']['use'] is None and abs(T['missed_need']['stage0'] - MS.NEED) < 1e-15 and abs(T['cost_gate']['stage0'] - (BD.ROUND_TRIP + .0005)) < 1e-15
          and T['hv_target']['money'] and not T['missed_need']['money'], T)


# ================================================================ P58-1: the harvest's target floor in the executor
def hv_env(mode=None, fee=.0025):
    cfg = dict(move_policy=dict(mode=mode)) if mode else None
    E = Env(usd=300., px=70000., cfg=cfg); b = E.bot; b.venue.fm = fee; b.venue.ft = fee
    E.plan['harvest'] = dict(vol=.001, gate=True, k=1., m=2., widen=1.)        # m x vol = 0.2%: the floor decides the target
    E.harvest_on(100.); E.step(2); E.P[0] = 69200.; E.LOW[0] = 69000.; E.step(3)          # the first level (70,000 less 1%) fills, real and paper; the price stays under every target
    return E


def p1_harvest():
    E0 = hv_env(None); Eo = hv_env('off'); Es = hv_env('shadow'); En = hv_env('on'); Em = hv_env('measured')
    L0, Lo, Ls, Ln, Lm = (E.lots() for E in (E0, Eo, Es, En, Em))
    lv = L0[0]['lv'] if L0 else None; s0 = 2 * .0025 + .003
    exp0 = max(lv * (1 + max(2 * .001, s0)), L0[0]['ent'] * (1 + 2 * .0025 + .003)) if L0 else None
    check('P2a. a real harvest lot: with the policy off, in shadow (the default) and with no section, its sale target is the rule\'s, bit for bit (2 x fee + 0.3% over the '
          'level and the fill)', L0 and Lo and Ls and [l['tp'] for l in Lo] == [l['tp'] for l in L0] == [l['tp'] for l in Ls] and L0[0]['tp'] == exp0, (L0, Lo, Ls, exp0))
    check('P2b. with the policy on the floor is the minimum move (0.5%), and the sell order rests at that target; measured with nothing measured: 0.25%',
          Ln and abs(Ln[0]['tp'] - lv * 1.005) < 1e-6 and Lm and abs(Lm[0]['tp'] - lv * 1.0025) < 1e-6
          and any(o[1] == 'sell' and o[5] == 'open' and abs(o[3] - round(Ln[0]['tp'], 1)) < 1. for o in En.hv_orders()), (Ln, Lm, En.hv_orders()))
    R = [r for r in recs(Es.bot.dir) if r['kind'] == 'hv_target']; RR = [r for r in R if (r.get('ctx') or {}).get('real')]
    check('P2c. shadow records, per decision, what the minimum move would have set (the real lot: target, would-be target, the floors) and changes nothing; off records nothing',
          RR and abs(RR[0]['ctx']['would_tp'] - round(lv * 1.005, 2)) < .02 and RR[0]['stage0'] == round(s0, 8) and RR[0]['policy'] == .005 and RR[0]['dir'] == 'looser'
          and not recs(Eo.bot.dir), (R[:2], recs(Eo.bot.dir)[:1]))
    P0 = (E0.bot.st['harvest'].get('shadow') or {}).get('lots') or []; Pn = (En.bot.st['harvest'].get('shadow') or {}).get('lots') or []
    PR = [r for r in R if not (r.get('ctx') or {}).get('real')]
    check('P2d. the paper ladder on live prices follows the same floor (stage 0 in off and shadow, the minimum move when on), and shadow records its lots too',
          P0 and Pn and abs(P0[0]['tp'] - P0[0]['lv'] * (1 + s0)) < 1e-6 and abs(Pn[0]['tp'] - Pn[0]['lv'] * 1.005) < 1e-6 and PR, (P0[:1], Pn[:1], len(PR)))
    L = HV.Ladder(cash=100., fee=.0025); t0 = L.target(70000., .001, 2.); L.mfloor = .005; t1 = L.target(70000., .001, 2.)
    check('P2e. the ladder\'s own rule is unchanged without a policy floor (research and the frozen walk: mfloor None), and only raises to m x vol above it',
          t0 == 70000. * (1 + max(2 * .001, 2 * .0025 + .003, 0.)) and t1 == 70000. * 1.005 and L.target(70000., .01, 2.) == 70000. * 1.02, (t0, t1))


# ================================================================ P58-1: the swing target floor
def p1_swing():
    sw = dict(tp_meas=.003, sl_meas=.02, days_meas=1., meas_real=True, at='2027-01-01T00:00')
    out = {}
    for m in (None, 'off', 'shadow', 'on'):
        E = Env(usd=300., px=70000., cfg=dict(move_policy=dict(mode=m)) if m else None); out[m] = (E.bot._swing_levels(dict(sw), False), E.bot._swing_levels(dict(sw), True), recs(E.bot.dir))
    check('P3a. the swing\'s measured target: as it is with the policy off, in shadow and with no section (0.3%); raised to the minimum move when on (0.5%); the fixed 5% stays',
          out[None][0] == out['off'][0] == out['shadow'][0] == (1.003, .98, 86400., True) and out['on'][0][0] == 1.005 and out['on'][1][0] == 1.005
          and Env(usd=300., px=70000., cfg=dict(move_policy=dict(mode='on'))).bot._swing_levels({}, False) == (1.05, .95, 7 * 86400., False), {k: v[:2] for k, v in out.items()})
    check('P3b. shadow records the swing target it would raise (paper and real once each); off records nothing',
          len([r for r in out['shadow'][2] if r['kind'] == 'swing_target']) == 2 and not out['off'][2] and out['shadow'][2][0]['dir'] == 'stricter', out['shadow'][2])


# ================================================================ P58-1: the missed report's NEED and the board's cost gate
def bars(day, moves):
    """one UTC day of minute bars: every hour opens at 70,000 and its high reaches the move given for that hour"""
    t0 = pd.Timestamp(day, tz='UTC'); idx = pd.date_range(t0, periods=1440, freq='1min'); o = np.full(1440, 70000.); h = o.copy(); l = o.copy() - 1; c = o.copy()
    for k, mv in enumerate(moves):
        h[k * 60 + 30] = 70000. * (1 + mv)
    return pd.DataFrame(dict(open=o, high=h, low=l, close=c), index=idx)


def p1_missed():
    m = bars('2027-01-05', [.00505] * 3 + [.0002] * 21)            # 3 hours move 0.505%: between the minimum move (0.5%) and NEED (0.51%)
    r0 = MS.build(m, '2027-01-05'); rn = MS.build(m, '2027-01-05', move=None)
    ro = MS.build(m, '2027-01-05', move=MM.use('missed_need', MS.NEED, dict(mode='on')))
    rs = MS.build(m, '2027-01-05', move=MM.use('missed_need', MS.NEED, dict(mode='shadow')))
    strip = lambda r: {k: v for k, v in r.items() if k not in ('made',)}
    check('P4a. the missed report: with no policy the report of stage 0 exactly (NEED 0.51%: the three 0.505% hours do not count)', strip(r0) == strip(rn) and r0['need_pct'] == .51 and r0['summary']['1h']['with_move'] == 0, r0['summary']['1h'])
    check('P4b. with the policy on the minimum move counts them (0.5%); in shadow NEED still decides and the report says the minimum move would have counted 3 hours',
          ro['need_pct'] == .5 and ro['summary']['1h']['with_move'] == 3 and rs['summary']['1h']['with_move'] == 0 and rs['move_policy']['would_count']['1h'] == 3 and rs['need_pct'] == .51,
          (ro['summary']['1h'], rs.get('move_policy')))


def p1_board():
    s = dict(aware=dict(horizons=[dict(h='1h', move_pct=.52)]))
    g = lambda r: next(x for x in r['rows'] if x['key'] == 'cost_gate')
    b0 = g(BD.build(s)); bn = g(BD.build(s, move=MM.use('cost_gate', MM.STAGE0_FIXED['cost_gate'], dict(mode='on'))))
    bs = g(BD.build(s, move=dict(MM.use('cost_gate', MM.STAGE0_FIXED['cost_gate'], dict(mode='shadow')), fee_hidden=True)))
    check('P5a. the board\'s cost gate: stage 0 without a policy (an expected 0.52% is under 0.55%: closed, the old text); on: the minimum move opens it; shadow: closed as stage 0, '
          'would_open recorded, and with the display switch the threshold is said with no fee in it', b0['open'] is False and 'עלות סבב 0.5% ועוד 0.05%' in b0['value']
          and bn['open'] is True and bs['open'] is False and bs['would_open'] is True and 'עמלה' not in bs['value'] and 'סבב' not in bs['value'] and '0.55%' in bs['value'], (b0, bn, bs))


# ================================================================ P58-2/3/4: the engine (displays, alert, the rules page, governance, the tax profile)
def engine():
    home = EG.make_home(); E = EG.import_engine(home); b = E.LVB
    v = E.rules_view(); R = {r['key']: r for r in v['rows']}
    check('E1a. GET /api/rules: the M1 registry with each rule\'s description, default, bounds and value now; the minimum move, its mode and the tax profile are rules too; what '
          'the page cannot set says config.json', v['ok'] and v['n'] >= 300 and R['move_policy.mode']['settable'] and R['move_policy.mode']['now'] == 'shadow' and R['move_policy.min_move_pct']['lo'] == .1
          and R['move_policy.min_move_pct']['now'] == .5 and R['tax.profile']['now'] == '' and R['live.safety.kill_orders_h']['settable'] and not R['guardian.stall_min']['settable']
          and R['live.max_order_usd']['settable'] and not R['live.max_orders_per_day']['settable'] and all(R[k].get('he') for k in ('move_policy.mode', 'tax.profile', 'live.safety.kill_orders_h'))
          and set(v['move']['decisions']) == set(MM.DECISIONS) and v['tax']['set'] is False and v['consent'] == 'rules_edit', {k: R[k]['now'] for k in ('move_policy.mode', 'tax.profile')})
    t_ = set(PL.TAX_TYPES)
    check('E1b. the tax profile: empty means set later and the analyses stay generic (tax_profile() None); only generic rule types are offered (no country)',
          E.tax_profile() is None and '' in t_ and t_ >= {'T0', 'F20', 'X40', 'RR', 'NO20'} and all(re.fullmatch(r'[A-Z0-9|]*', k) for k in t_), sorted(t_))
    r_nc = E.rules_set(dict(key='tax.profile', value='X40'))
    r_bad = E.rules_set(dict(key='move_policy.min_move_pct', value=0.05, confirm=CNSN.CLICK)); r_bad2 = E.rules_set(dict(key='tax.profile', value='Atlantis', confirm=CNSN.CLICK))
    r_ro = E.rules_set(dict(key='guardian.stall_min', value=30, confirm=CNSN.CLICK))
    r_tax = E.rules_set(dict(key='tax.profile', value='X40', confirm=CNSN.CLICK))
    check('E2a. an edit needs the click (no typing); a value outside its declaration is refused with its code; a value the page does not set is refused; the tax profile is set at once '
          '(it never trades) and kept in state/tax_set.json', r_nc.get('need_confirm') and not r_bad['ok'] and r_bad['code'] == 'bad_value' and not r_bad2['ok'] and r_ro.get('code') == 'read_only'
          and r_tax['ok'] and not r_tax.get('pending') and E.tax_profile() == 'X40' and json.load(open(os.path.join(home, 'state', 'tax_set.json')))['profile']['v'] == 'X40', (r_nc, r_bad, r_ro, r_tax))
    E.conf.setdefault('governance', {})['delay_h'] = 24
    r_on = E.rules_set(dict(key='move_policy.mode', value='on', confirm=CNSN.CLICK)); G = E._gov_load()['pending']
    check('E3a. turning the minimum move on while the account pays the declared 0.25% lowers the harvest floor (0.8% -> 0.5%): more aggressive, so it waits the 24-hour governance '
          '(cancellable) and nothing changes now', r_on.get('pending') and r_on.get('aggressive') and 'rules:main:move_policy.mode' in G and E.MV()['mode'] == 'shadow' and b.cfg['move_policy'].get('mode') in (None, 'shadow'), r_on)
    G = E._gov_load(); G['pending']['rules:main:move_policy.mode']['at'] = time.time() - 5; E._gov_save(G); E.gov_tick()
    check('E3d. when the 24 hours are over the request applies by the same setter: the accounts take the mode', E.MV()['mode'] == 'on' and b.cfg['move_policy']['mode'] == 'on'
          and 'rules:main:move_policy.mode' not in E._gov_load()['pending'], (E.MV(), E._gov_load()['pending'].keys()))
    r_up = E.rules_set(dict(key='move_policy.min_move_pct', value=0.8, confirm=CNSN.CLICK))
    check('E3b. a higher minimum move lowers risk: applied at once, given to the accounts and kept in state/move_policy_set.json', r_up['ok'] and not r_up.get('pending') and E.MV()['min_move_pct'] == .8
          and b.cfg['move_policy']['min_move_pct'] == .8 and json.load(open(os.path.join(home, 'state', 'move_policy_set.json')))['min_move_pct']['v'] == .8, r_up)
    r_dn = E.rules_set(dict(key='move_policy.min_move_pct', value=0.3, confirm=CNSN.CLICK))
    check('E3c. a lower minimum move is more aggressive: it waits', r_dn.get('pending') and E.MV()['min_move_pct'] == .8, r_dn)
    r_ks = E.rules_set(dict(key='live.safety.kill_switch', value=False, confirm=CNSN.CLICK)); r_ko = E.rules_set(dict(key='live.safety.kill_orders_h', value=6, confirm=CNSN.CLICK))
    r_mo = E.rules_set(dict(key='live.max_order_usd', value=40, confirm=CNSN.CLICK))
    check('E3e. the same rule for every switch and limit: a safety switch turned off waits; a tighter limit (kill_orders_h 12 -> 6, an order cap set) applies at once, through the '
          'account\'s own setter', r_ks.get('pending') and b.safe('kill_switch', True) is True and r_ko['ok'] and not r_ko.get('pending') and b.safe('kill_orders_h') == 6
          and r_mo['ok'] and not r_mo.get('pending') and float(b.cfg.get('max_order_usd')) == 40., (r_ks, r_ko, r_mo))
    E.conf['engine_safety']['rules_gov'] = False; r_now = E.rules_set(dict(key='move_policy.min_move_pct', value=0.4, confirm=CNSN.CLICK)); E.conf['engine_safety']['rules_gov'] = True
    check('E3f. engine_safety.rules_gov off: an aggressive edit applies at once (the switch of this behaviour)', r_now['ok'] and not r_now.get('pending') and E.MV()['min_move_pct'] == .4, r_now)
    L = E.rules_log()
    check('E3g. every request of the page is in its log (applied, waiting, refused, applied after the wait), newest first', {x['result'] for x in L} >= {'applied', 'pending', 'refused', 'applied_after_wait'}
          and L[0]['key'] == 'move_policy.min_move_pct', [(x['key'], x['result']) for x in L[:6]])
    # P58-2: the displays and the fee alert
    lm = E.live_move(b); s_ = E.snapshot(); E.conf['engine_safety']['fee_display_min_move'] = False; s_off = E.snapshot(); E.conf['engine_safety']['fee_display_min_move'] = True
    check('E4a. the pages get the decision threshold as the minimum move (the live page\'s policy block, the overview\'s flag); with the display switch off they get stage 0\'s',
          lm['ok'] and lm['fee_hidden'] and lm['min_move_pct'] == .4 and lm['decisions']['hv_target']['use'] == .004 and s_.get('fee_hidden') is True and 'fee_hidden' not in s_off, (lm.get('mode'), s_.get('min_move')))
    sent = []; E.alert = lambda k, t: sent.append((k, t))
    b.st['mode'] = 'live'; b.st['costs'] = [dict(mode='live', side='buy', fee=0., fee_rate=0., fee_verified=True, rest=True)] * 3
    w0 = E.fee_charge_watch(); n0 = len(sent)
    b.st['costs'] = b.st['costs'] + [dict(mode='live', side='buy', fee=.002, fee_rate=.001, fee_verified=True, rest=True)]
    w1 = E.fee_charge_watch(); w2 = E.fee_charge_watch(); n1 = len(sent)
    b.st['costs'] = b.st['costs'] + [dict(mode='live', side='buy', qty=.001, px=50000., fee=0., fee_rate=0., fee_raw=dict(tradingFeeBalanceAmount=.1), rest=True)]
    w4 = E.fee_charge_watch(); n2 = len(sent)
    E.conf['engine_safety']['fee_charge_alert'] = False; w3 = E.fee_charge_watch(); E.conf['engine_safety']['fee_charge_alert'] = True
    check('E4b. an alert when CEX.IO starts charging: none while every measured fee is 0; one when a live fill shows a fee above 0 (kept in state/fee_charge.json, not repeated); '
          'a fee taken from a trading-fee balance counts too (a new higher rate: one more alert); the switch off checks nothing', n0 == 0 and w0 == {'main': 0.} and n1 == 1
          and abs(w1['main'] - .001) < 1e-12 and 'CEX.IO' in sent[0][1] and w3 is None and n2 == 2 and abs(w4['main'] - .002) < 1e-12 and E.fee_charge_state('main')['rate'] == .002, (w0, w1, w4, sent))
    import markouts as MK
    rep = dict(sent=4, fill_rate=.5, filled_usd=20., maker_share=1., fee_rate=.0025, slip_bps=1.2, markouts={}, vs_assumed_bps=3.)
    t0, t1 = MK.text(rep), MK.text(rep, fee_hidden=True)
    check('E4d. the weekly cost report (Telegram and the risk page) leaves the fee rate out with the display switch (the fees stay in the ledger); without it, stage 0\'s text',
          'עמלה 0.25%' in t0 and '0.20%' in t0 and 'עמלה 0' not in t1 and '0.20%' not in t1 and 'בספרים' in t1 and "MKO.text(rep_,fee_hidden=bool(ES('fee_display_min_move',True)))" in src('engine.py'), (t0, t1))
    mb = E.mm_board(); E.conf['move_policy']['mode'] = 'off'; E.conf['engine_safety']['fee_display_min_move'] = False; mb0 = E.mm_board(); mm0 = E.mm_missed()
    E.conf['engine_safety']['fee_display_min_move'] = True; E.conf['move_policy']['mode'] = 'on'
    check('E4c. the board and the missed report get the policy (on: 0.4% here); with the policy off and the display switch off they get None: stage 0 exactly', mb['mode'] == 'on' and mb['use'] == .004
          and mb0 is None and mm0 is None, (mb, mb0))
    # the page and its routes
    eng = src('engine.py'); pg = src('rules.html')
    navs = set()
    for f in os.listdir(APP):
        if f.endswith('.html'):
            s = src(f)
            if '<!--NAV-->' in s: navs.add(s[s.index('<!--NAV-->'):s.index('<!--/NAV-->')])
    check('E5a. the page /rules is served with the token and the menu, it reads GET /api/rules and edits by POST /api/rules/set with the click; the one menu of every page links to it; '
          'the control page lists its approval', "('/api/rules',rules_view)" in eng and "if self.path.startswith('/api/rules/set')" in eng and "+('control',)+('rules',):" in eng
          and "fetch('/api/rules'" in pg and "'/api/rules/set'" in pg and "approve('rules_edit'" in pg and len(navs) == 1 and 'href="/rules"' in next(iter(navs)) and '<!--NAV-->' in pg
          and 'rules_edit' in CNSN.KINDS and "rules_edit:{link:'/rules'}" in src('control.html') and 'x28card' not in pg, len(navs))
    cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); D = cx['_doc_V0.11']
    check('E5b. the settings: move_policy (shadow, 0.5, 0.25), tax.profile empty, the three engine switches on, each documented in _doc_V0.11', cx['move_policy']['mode'] == 'shadow'
          and cx['move_policy']['min_move_pct'] == .5 and cx['move_policy']['measured_fallback_pct'] == .25 and cx['tax']['profile'] == '' and all(cx['engine_safety'][k] is True for k in ('fee_display_min_move', 'fee_charge_alert', 'rules_gov'))
          and all(k in D for k in ('move_policy.mode', 'move_policy.min_move_pct', 'move_policy.measured_fallback_pct', 'engine_safety.fee_display_min_move', 'engine_safety.fee_charge_alert', 'engine_safety.rules_gov', 'tax.profile')))


def statics():
    lb = src('livebot.py'); imp = [ln for ln in lb.split('\n') if re.match(r'^(import|from) ', ln)]
    check('S1. the executor imports what it imported before (minmove is loaded inside the methods that use it), and the frozen V7 code does not use the policy',
          imp == ['import re, json, os, time, math, threading, traceback, random, csv, calendar, copy', 'import cexapi as CX', 'import harvest as HV', 'import execution as EXE']
          and lb.count('import minmove as MM') == 2 and not any('minmove' in open(os.path.join(here, '..', 'frozen', f), encoding='utf-8', errors='replace').read() for f in os.listdir(os.path.join(here, '..', 'frozen')) if f.endswith('.py')))
    mh = src('missed.html'); lh = src('live.html'); ih = src('index.html')
    check('S2. the pages: the missed report says its threshold from the report (the minimum move), the live page shows the minimum move in place of the fee rate cards, the overview '
          'in place of the paper exchange\'s fee rates, each only with the display switch (else stage 0\'s text)', 'function mmText(D,NP)' in mh and "D.fee_hidden?f(D.need_pct,2):'0.51'" in mh
          and 'if(MV.fee_hidden){' in lh and "else{card(cd,'עמלה בפועל %'" in lh and 's.fee_hidden?`' in ih)
    ok_ = True
    try:
        import shutil, subprocess, tempfile
        node = shutil.which('node') or shutil.which('nodejs')
        if node:
            for f in ('rules.html', 'missed.html', 'live.html', 'index.html', 'control.html'):
                for k, js in enumerate(re.findall(r'<script>(.*?)</script>', src(f), re.S)):
                    tp = os.path.join(tempfile.mkdtemp(), f'{f}_{k}.js'); open(tp, 'w', encoding='utf-8').write(js); EG.HOMES.append(os.path.dirname(tp))
                    ok_ = ok_ and subprocess.run([node, '--check', tp], capture_output=True).returncode == 0
    except Exception: ok_ = False
    check('S3. the inline scripts of the changed pages parse', ok_)


if MM is None: check('P0. app/minmove.py exists (the one policy of task 58)', False)
else:
    sect('policy', p1_policy); sect('harvest', p1_harvest); sect('swing', p1_swing); sect('missed', p1_missed); sect('board', p1_board)
sect('engine', engine); sect('statics', statics)
for h in HX.HOMES: EG.HOMES.append(h)
EG.done()
