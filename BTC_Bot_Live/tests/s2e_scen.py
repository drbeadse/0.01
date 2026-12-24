"""V0.11 stage 2, batch S2E: the scenarios of the two-way real/shadow layer (not a test itself; tests/test_v011_s2e.py runs it).

The executor itself (livebot.LiveBot in real money, its own RealVenue) against the in-process CEX.IO of tests/s2c_scen.py, on a simulated clock and a
synthetic price path. No internet, no keys, no real orders, no stored market data.

mods(hm)    six compressed days with every module in real money at once: the core up and down, a range buy, a harvest ladder with lots, the swing with
            its signals and the laboratory's rules; the owner moves the harvest with the buttons that existed before this batch (real, shadow, real again).
            Returned: every order and cancel with its time, the books, the halts, the pauses and the journal. tests/fixtures/s2e_base.json.gz holds
            it (and s2c_scen.native) as recorded on the code before this batch: python3 tests/s2e_scen.py <app folder> <output file>.
real(...)   an executor in real money with chosen modules (the module tests)."""
import os, sys, json, gzip, random, time
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import s2c_scen as SC

LAB = 'r1'


def _day(k): return f'2027-01-{15 + k:02d}'


def _iso(t): return time.strftime('%Y-%m-%d %H:%M', time.gmtime(t))


def real(seed=5, hm='warn', app=None, usd=1000., btc=0., sleeves=None, safety=None, enforce=None, cfg=None, budget=0., lots=(), flat=False, vol=1.2, home=None, sim=None, x=None, LB=None, **cex):
    """(LB, sim, x, b): a real-money executor whose modules are the ones asked for"""
    os.environ['BOT_HALT_MODE'] = hm
    if x is None: LB, sim, x = SC.world(seed, app=app, usd=usd, btc=btc, vol=vol, flat=flat, **cex)
    sl = dict(core=True, bid=False, swing=False, lab=False); sl.update(sleeves or {})
    sf = dict(swing_real=True, swing_max_share=.2, kill_switch=False); sf.update(safety or {})
    b = SC.bot(LB, sim, x, home=home, cfg=dict(dict(sleeves=sl, chase_max_hours=.5, chase_minutes=5, reprice_minutes=5, halt_mode=hm, lab_rules=[LAB], lab_trial_share=.1, swing_entry_hours=6), **(cfg or {})), safety=sf, enforce=enforce, halt_mode=hm)
    if home is None:
        b.st['swing_ok'] = dict(on=True, t='x')
        if budget or lots: SC.ladder(b, sim, budget=budget, lots=lots)
        b.save()
    return LB, sim, x, b


def plan(sim, target=.5, k=0, bid=None, swing=None, lab=None, gate=True):
    """a function: the engine's plan of this bar (s2c_scen.step calls it)"""
    def f():
        p = dict(twin=SC.twin(target, _day(k), sim, bid=bid or dict(state=0)), harvest=dict(SC.HV_PLAN, gate=gate), lab=[dict(id=LAB, target=lab)] if lab is not None else [])
        if swing: p['swing'] = dict(swing)
        return p
    return f


def books(b, x, T0, cancels):
    st = b.st; b._hv(); R = st['harvest'].get('real') or {}
    return dict(orders=[(round(o['t'] - T0, 1), o['side'], o['type'], round(o['qty'], 8), o['price'], o['tif'], bool(o.get('exp')), round(o['true'], 8), o['status']) for o in x.orders_], cancels=cancels,
                usd=round(x.usd, 4), btc=round(x.btc, 8), core=round(float(st['core']['btc']), 8), pending=bool(st['core'].get('pending')), target=st['core'].get('target'),
                lots={k: round(float(st[k].get('lot') or 0.), 8) for k in ('bid', 'swing', 'lab')}, states={k: st[k].get('state') for k in ('bid', 'swing')}, hv_mode=st['harvest'].get('mode'),
                hv=[(l['id'], round(l['q'], 8), round(l['tp'], 2)) for l in R.get('lots') or []], hv_cash=round(float(R.get('cash') or 0.), 4), budget=round(float(R.get('budget_in') or 0.), 4),
                halts=sorted((h['kind'], bool(h.get('entry_only'))) for h in st['halts']), warns=sorted(k for k in (st.get('warnings') or {})) if isinstance(st.get('warnings'), dict) else None, pauses=sorted(st['pauses']),
                journal=[r for r in SC.journal_rows(b)])


def mods(hm='warn', app=None, enforce=None, safety=None, seed=21, hook=None, cfg=None, watch=None):
    """hook(b, i): called before every step (the tests drive the twin layer there); watch(b): after it"""
    LB, sim, x, b = real(seed, hm, app=app, sleeves=dict(bid=True, swing=True, lab=True), enforce=enforce, safety=safety, cfg=cfg)
    random.seed(seed); m0 = sim.mid(); q0 = .0004; x.btc = 2 * q0; x.usd = 1000. - 2 * q0 * m0; SC.ladder(b, sim, budget=200., lots=[(q0, m0, m0 * 1.012), (q0, m0 * .99, m0 * 1.03)]); b.save()
    T0 = sim.t; cancels = []; c0 = x.cancel; n = [0]
    def cancel(cid, oid=None): cancels.append((round(sim.t - T0, 1), next((o['side'] + ':' + str(o['qty']) for o in x.by_cid.get(cid, ())), '?'))); return c0(cid, oid)
    x.cancel = cancel
    def go(k, dt, pl):
        for _ in range(k):
            if hook: hook(b, n[0])
            SC.step(b, sim, dt=dt, plan=pl); n[0] += 1
            if watch: watch(b)
    sg = lambda: dict(at=_iso(sim.t), p=.8, theta=.65)
    go(40, 10., plan(sim, .5, 0, lab=.5)); s = sg(); go(40, 60., plan(sim, .5, 0, swing=s, lab=.5)); go(20, 300., plan(sim, .5, 0, swing=s, lab=1.))
    w = _iso(sim.t); bd = dict(state=1, placed=w, level=sim.mid() * .998, notional=200., hold_days=1); go(60, 120., plan(sim, .5, 0, bid=bd, swing=s, lab=1.))
    b.set_harvest(mode='shadow'); go(30, 60., plan(sim, .5, 0, bid=bd, swing=s, lab=1.)); go(30, 300., plan(sim, .75, 1, bid=bd, swing=s, lab=.2))
    b.set_harvest(mode='real', budget=60., confirm=LB.HV_CONFIRM); s2 = sg(); go(40, 120., plan(sim, .75, 1, bid=bd, swing=s2, lab=.2)); go(30, 60., plan(sim, .25, 2, swing=s2, lab=.6))
    b.set_harvest(mode='paused'); go(40, 300., plan(sim, .25, 2, swing=s2, lab=.6)); go(30, 60., plan(sim, 1., 3, swing=s2, lab=0.)); go(20, 300., plan(sim, 0., 4, swing=s2, lab=0.))
    x.btc = max(x.btc - .002, 0.); go(20, 60., plan(sim, .5, 5, swing=s2, lab=.5))
    return books(b, x, T0, cancels), b, x


def record(app, out):
    r = dict(note='recorded on the code before batch S2E (the tree after batch THIRD): python3 tests/s2e_scen.py <app> <out>', native={}, mods={})
    for hm in ('warn', 'entry', 'stop'):
        for flt in (False, True): r['native'][('faults:' if flt else '') + hm] = json.loads(json.dumps(SC.native(hm, app=app, faults=flt)[0]))
        r['mods'][hm] = json.loads(json.dumps(mods(hm, app=app)[0]))
    json.dump(r, gzip.open(out, 'wt', encoding='utf-8'), separators=(',', ':')); SC.cleanup(); return r


if __name__ == '__main__':
    os.fsync = lambda fd: None; os.environ['BOT_NO_CONTINUE'] = '1'
    r = record(os.path.abspath(sys.argv[1]), sys.argv[2])
    for k, v in r['mods'].items(): print(k, len(v['orders']), 'orders', len(v['cancels']), 'cancels', v['lots'], v['hv_mode'], v['core'], v['halts'], {q: sum(1 for j in v['journal'] if j[2] == q) for q in ('core', 'bid', 'swing', 'lab', 'harvest')})
    for k, v in r['native'].items(): print(k, len(v['orders']), 'orders')
