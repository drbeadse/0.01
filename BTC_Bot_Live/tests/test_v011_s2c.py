"""V0.11 stage 2, batch S2C (B4): M8 the crash-consistent send path (the lookup before a resend, the intent ids, the order's states, atomic
events), M9 the Simplex envelope that falls back to V7ns with the approvals of the real-money routes, T1 the per-rule controllers, T5 the harm
monitors. Everything runs the executor itself (LiveBot on its own RealVenue) against an in-process CEX.IO on a simulated clock (s2c_scen.py), and the
engine's own plan builder in a throwaway folder. No internet, no keys, no real orders; synthetic prices only (no stored market data is read).

Each section stands alone. A = the send path, B = the equivalence with the code before this batch (tests/fixtures/s2c_base.json.gz, recorded on it),
C = the envelope, D = the controllers, E = the harm monitors, F = the registry, the pages and the documents."""
import os, sys, json, gzip, time, math, random, traceback, collections, copy
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'; os.environ.setdefault('BOT_HALT_MODE', 'warn')
real_fsync = os.fsync; os.fsync = lambda fd: None                      # thousands of state writes; the durability itself is stage 0's test
import s2c_scen as SC
FAILED = []


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


B4 = ('lookup_before_resend', 'intent_ids', 'order_fsm', 'envelope', 'sleeve_ctl', 'harm')
ALL_OFF = {k: 'off' for k in B4}
SAFE_OFF = dict(event_order=False, late_fill_book=False, net_hold_cycle=False, old_fill_set=False, chance_kept=False, exp_end_v7ns=False, liq_parts=False, exit_cash_check=False, exit_backoff=False, balance_confirm=False, module_moves=False, own_fill_book=False)          # (module_moves: the journal's lines of the modules, S2E)


def blocks(b, code=None):
    out = []; d = f'{b.dir}/blocks'
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(f'{d}/{f}', encoding='utf-8') if x.strip()]
    return [r for r in out if code is None or r['code'] == code]


def lone(sleeve='lab', btc=.5, seed=3, flat=True, enforce=None, safety=None, cfg=None, **cex):
    """a real-money executor with no sleeve of its own running: the test makes the chases"""
    LB, sim, x = SC.world(seed, flat=flat, btc=btc, usd=100000., **cex)
    b = SC.bot(LB, sim, x, cfg=dict(dict(chase_max_hours=1., chase_minutes=15), **(cfg or {})), enforce=enforce, safety=dict(dict(kill_switch=False), **(safety or {})))
    b.st['core']['btc'] = btc if sleeve == 'core' else 0.; b.st['lab']['lot'] = btc if sleeve == 'lab' else 0.; b.save(); SC.step(b, sim); return LB, sim, x, b


def sent(x, side=None): return [o for o in x.orders_ if side is None or o['side'] == side]


# ================================================================ A1. ids
def a_ids():
    import sendpath as SP, livebot as LB
    iid = SP.key('core', '2027-01-15', 'buy'); t = 1_800_000_123.456; c = SP.make_cid('blco', t, iid, 7); p = SP.parse_cid(c)
    check('A1a. an id carries bl + sleeve + the 13-digit SEND time + the intent\'s digest + the attempt: 23 characters, read back whole, and stage 0\'s reader of an id\'s time (_cid_time) reads the send time',
          len(c) == 23 and p == dict(pre='blco', t=1_800_000_123.456, digest=SP.digest(iid), epoch=7) and abs(LB.LiveBot._cid_time(c) - t) < .001, (c, p, LB.LiveBot._cid_time(c)))
    check('A1b. the digest is the intent\'s own (the same after a restart, another for another decision), not a draw', SP.digest(iid) == SP.digest('core|2027-01-15|buy') and SP.digest(iid) != SP.digest('core|2027-01-16|buy') and SP.parse_cid('blco' + '1800000123456' + '77') is None)
    B = {}
    for k in range(70): SP.add_attempt(B, iid, f'c{k}', t + k, .001, 'buy')
    check('A1c. the attempts table numbers every attempt once, also after its oldest rows left (a cut table never gives a number twice), and an attempt that was never sent is taken back',
          SP.add_attempt(B, iid, 'c70', t + 70, .001, 'buy') == 70 and len(B[iid]['att']) == 60 and (SP.drop_attempt(B, iid, 'c70') or B[iid]['att'][-1][0] == 'c69'), B[iid].get('cut'))
    v = [SP.verdict(False, True, 100, 41, 60), SP.verdict(False, True, 101, 41, 60), SP.verdict(False, False, 9e9, 0, 60), SP.verdict(True, True, 0, 0, 60)]
    check('A1d. absent only by an answered lookup made transit_s or more after the send; an unanswered one never decides, whatever the clock says', v == ['pending', 'absent', 'unknown', 'found'], v)
    bad = [SP.fsm(('cancelled', .1), ('cancelled', .2)), SP.fsm(('filled', .2), ('open', .1)), SP.fsm(('rejected', 0), ('open', 0)), SP.fsm(('open', .1), ('open', .3), .2)]
    good = [SP.fsm(('sent', 0), ('unknown', 0)), SP.fsm(('unknown', 0), ('open', 0)), SP.fsm(('open', 0), ('filled', .2), .2), SP.fsm(('lost', 0), ('filled', .2), .2), SP.fsm(('open', .1), ('cancelled', .1), .2)]
    check('A1e. the order\'s states: a fill after the end, a quantity that goes down, a refused order that opens and a fill beyond the order are alarms; the normal lives are not',
          [sorted(k for k, _ in x) for x in bad] == [['late_fill'], ['illegal', 'regress'], ['illegal'], ['overfill']] and not any(good), (bad, good))


# ================================================================ A2. D8.4's kill schedules on the executor (REL-H8V, PAT-H12V), every de-dup window
def a_crash():
    kills = collections.Counter(); bad = []; n = 0; steps = 0
    arms = [('plain', {}), ('transit', dict(transit=(0., 29.))), ('lost answers, a 45 s lookup lag', dict(p_noanswer=.3, lag_s=45.)), ('late fills after a cancel', dict(p_late=.3))]
    for i, (arm, kw) in enumerate(arms):
        for sd in (range(i * 9, i * 9 + 9) if arm[:4] != 'late' else range(15)):
            sch = SC.make_schedule(sd)
            for w in (['w0'] if (sd % 3) else list(SC.DEDUP)):
                r = SC.Run(sch, SC.DEDUP[w], **kw).run(); n += 1; steps += r['steps']; kills.update(p for p, _ in r['kills'])
                if r['dup'] or r['orphans'] or r['unknown'] or not r['done'] or abs(r['gap']) > 1e-7 or r['sell_excess'] > 1e-7: bad.append((arm, w, r))
    check(f'A2a. crash schedules on the executor itself (a sample: {n} runs, {steps} steps, kills {dict(kills)}; de-duplication windows 0, 1 minute, 1 hour, unlimited; restarts after seconds to days; plain, late arrivals, lost answers, late fills after a cancel): '
          '0 duplicate exposures, 0 sold twice, 0 orphans, 0 old unknown orders, the books equal the exchange, every leg finished', not bad and n >= 70 and len(kills) == 5, bad[:3])
    # the core and the lab (and the harvest) at work at the same time, 0.2 BTC of the owner's in the account; and the schedules that broke an earlier version of this batch
    LA, ALL = dict(p_late=.3), dict(p_late=.3, p_noanswer=.3, lag_s=45., transit=(0., 29.), p_stale=.2); two = [(c, sd, list(SC.DEDUP)[sd % 4], kw) for c in (SC.Pair, SC.Trio) for sd in range(8) for kw in (LA, ALL)] + [(c, sd, list(SC.DEDUP)[sd % 4], dict(LA, p_open_late=.5)) for c in (SC.Pair, SC.Trio) for sd in range(8, 12)]
    old = [(SC.Run, 472, 'w0', LA), (SC.Run, 553, 'w1m', LA), (SC.Run, 227, 'unlimited', LA), (SC.Run, 437, 'w1m', LA), (SC.Run, 336, 'w0', dict(LA, transit=(0., 29.), p_stale=.2)), (SC.Run, 17, 'w0', dict(LA, transit=(0., 29.), p_stale=.2)),
           (SC.Pair, 843, 'unlimited', {}), (SC.Pair, 1126, 'w1h', {}), (SC.Pair, 215, 'unlimited', {}), (SC.Pair, 482, 'w1h', {}), (SC.Pair, 996, 'w0', LA), (SC.Pair, 309, 'w1m', LA), (SC.Pair, 337, 'w1m', LA), (SC.Pair, 640, 'w0', LA), (SC.Pair, 961, 'w1m', LA), (SC.Pair, 1016, 'w0', LA), (SC.Trio, 31, 'unlimited', LA), (SC.Trio, 215, 'unlimited', ALL), (SC.Trio, 443, 'unlimited', ALL), (SC.Trio, 487, 'unlimited', dict(p_late=.3, p_noanswer=.3, lag_s=45)), (SC.Trio, 2181, 'w1m', ALL), (SC.Pair, 1149, 'w1m', ALL), (SC.Pair, 1125, 'w1m', dict(p_late=.3, p_noanswer=.3, lag_s=45, lines=True))] + [(SC.Trio, sd, w, dict(p_late=.8, p_open_late=.8)) for sd, w in ((190, 'w1h'), (213, 'w1m'), (428, 'w0'))]
    for nm, L, tx in (('A2c', two, f'the core and the lab at work at once, in half of the runs with the harvest\'s ladder between them, the owner\'s 0.2 BTC in the same account ({len(two)} runs: late fills alone, every fault together, and resting orders that fill and are shown open for up to 30 s more)'), ('A2d', old, f'{len(old)} schedules that broke an earlier version (a second read answered with an older state, an older lost sale beside one that had just ended, two orders that ended together, opposite fills in an outage of days, a resting buy that had filled and was still shown open)')):
        bad = []
        for cls, sd, w, kw in L:
            r = cls(SC.make_schedule(sd), SC.DEDUP[w], fast=not kw.get('lines'), **kw).run()
            if r['dup'] or r['orphans'] or r['unknown'] or not r['done'] or abs(r['gap']) > 1e-7 or r['sell_excess'] > 1e-7: bad.append((cls.__name__, w, r))
        check(f'{nm}. {tx}: nothing bought or sold twice, no orphan, the books equal the exchange, every leg finished', not bad, bad[:3])
    F = json.load(open(os.path.join(here, 'fixtures', 's2c_crash.json'), encoding='utf-8'))
    ok = all(a['dup'] == a['orphans'] == a['unknown'] == a['not_done'] == a['gap'] == a['oversold'] == 0 for a in F['arms']) and any('late fills' in a['arm'] for a in F['arms']) and {w for a in F['arms'] for w in a['windows']} == set(SC.DEDUP) and F['runs'] == sum(a['runs'] for a in F['arms']) >= 1000
    diff = [p for p, h in F['code'].items() if __import__('hashlib').md5(open(os.path.join(here, '..', p), 'rb').read()).hexdigest() != h]
    if diff: print(f"NOTE A2b. the recorded long run (tests/fixtures/s2c_crash.json: {F['runs']} runs) belongs to other code (changed since: {', '.join(diff)}): it says nothing about this code and counts for nothing here; python3 tests/s2c_long.py makes a new one", flush=True)
    else: check(f"A2b. the long run this sample stands for, on this very code (tests/fixtures/s2c_crash.json: {F['runs']} runs of {F['schedules']} schedules, {F['kills']} kills, all four windows), had none either", ok, {k: v for k, v in F.items() if k != 'arms'})


# ================================================================ A3. a buy waits for the lookup of its predecessor
def lost_buy(enforce=None, fail_after=False, hold_h=.2):
    """a lab buy whose request got no answer and that the exchange never received; its lookups fail from the start (fail_after: only after the hold)"""
    LB, sim, x, b = lone('lab', enforce=enforce, safety=dict(lost_hold_h=hold_h)); x.next_send = ['lost']; x.fail_lookups = not fail_after
    b._new_chase('lab', 'buy', .01, urgent=True); tr = []
    for i in range(260):
        if fail_after and i == 60: x.fail_lookups = True
        SC.step(b, sim); tr.append(len(sent(x, 'BUY')))
    n_wait = tr[-1]; x.fail_lookups = False; before = len(blocks(b, 'G_LOOKUP_WAIT'))
    for _ in range(12): SC.step(b, sim)
    return b, x, n_wait, before


def a_wait():
    b, x, n, w = lost_buy(); L = blocks(b, 'G_LOOKUP_WAIT')
    check('A3a. a buy whose lookups never succeeded is not sent again, hold or no hold (43 minutes, a 12-minute hold), and goes out within seconds of the first answer: delayed, never denied, never doubled',
          n == 0 and len(sent(x, 'BUY')) == 1 and sent(x, 'BUY')[0]['status'] == 'FILLED', (n, len(sent(x)), b.st.get('lookup_wait')))
    check('A3b. the delay is one G_LOOKUP_WAIT record in the gap ledger with its dollars (heartbeats only while it lasts), and a gate of the ledger',
          len([r for r in L if not r.get('hb')]) == 1 and abs(L[0]['want_usd'] - .01 * L[0]['px']) < 5 and L[0]['side'] == 'buy' and __import__('gapaudit').GATES['G_LOOKUP_WAIT']['kind'] == 'block', L[:3])
    b0, x0, n0, _ = lost_buy(enforce=dict(lookup_before_resend='off'))
    check('A3c. off = stage 1: the buy goes out again after the hold although no lookup was ever answered', n0 >= 1 and not blocks(b0, 'G_LOOKUP_WAIT'), n0)
    b2, x2, n2, _ = lost_buy(fail_after=True)
    check('A3d. a predecessor confirmed absent an hour ago is asked for once more right before the new buy: while that lookup fails the buy waits', n2 == 0 and len(sent(x2, 'BUY')) == 1, (n2, len(sent(x2))))
    x2.fail_lookups = True; b2._new_chase('lab', 'buy', .01, urgent=True); [SC.step(b2, x2.sim) for _ in range(3)]
    check('A3g. once a new buy has gone out after it, that predecessor is not asked about again: the next buy goes out at once while no lookup is answered', len(sent(x2, 'BUY')) == 2 and sent(x2, 'BUY')[1]['status'] == 'FILLED', (len(sent(x2, 'BUY')), b2.st.get('lookup_wait')))
    # the exchange shows it filled between the last watch (once a minute) and the end of the hold: the lookup right before the new buy finds it
    def found(enforce=None):
        LB, sim, x, b = lone('lab', enforce=enforce, safety=dict(lost_hold_h=345 / 3600.)); x.next_send = ['noanswer']; b._new_chase('lab', 'buy', .01, urgent=True); SC.step(b, sim); cid = sent(x, 'BUY')[0]['cid']; x.hide[cid] = 9e18; r = b.st['orders'][cid]
        for _ in range(400):
            if not r.get('lost'): SC.step(b, sim)
        x.hide[cid] = r['lost_t'] + 330
        for _ in range(60): SC.step(b, sim)
        return b, x
    b, x = found(); b0, x0 = found(dict(lookup_before_resend='off'))
    check('A3e. a filled buy that the exchange shows only seconds before the hold ends: found by the lookup right before the new buy, booked once, nothing is bought twice (off = stage 1: its last look was up to a minute old, and the sleeve bought again)',
          len(sent(x, 'BUY')) == 1 and abs(b._books_btc() - x.btc) < 1e-9 and abs(b.st['lab']['lot'] - .51) < 1e-9 and len(sent(x0, 'BUY')) == 2, (len(sent(x, 'BUY')), b.st['lab']['lot'], len(sent(x0, 'BUY'))))

    # the points of the lookups: the real API client and the real venue class (its transport answers "nothing here"), in the budget the gate's check 13 reads
    import cexapi as CX, livebot as LV
    seen = []; api = CX.CexSpot('lookup-points-test', 's', post=lambda u, body, h, t: (seen.append(json.loads(body)), (200, '{"ok":"ok","data":[]}'))[1]); r = LV.RealVenue(api, 'sub1').order('blcr17980000000001234', since=time.time() - 60)
    b.venue.api.prv_bucket = api.prv_bucket; used = b._gate_ctx(dict(sleeve='lab', side='buy', qty=.001, price=sim_px(b), otype='Limit')).get('points_used')
    check('A3f. a lookup asks by the order\'s own id and then the archive of finished orders, 5 points each, and both are in the minute\'s budget that check 13 of the gate reads', r is None and len(seen) == 2 and seen[0].get('clientOrderId') and seen[1].get('archived') is True and used == 10, (r, seen, used))


def sim_px(b): return float(b.last_quote['mid'])


# ================================================================ A4. a lost exit goes out once more, at the size the balance leaves it
def lost_exit(how, enforce=None, manual=.2, lag=None, fail=False, n=60, sleeve='lab', btc=.5, qty=.3, after=None):
    """a sale of qty whose answer never came. how: 'lost' (never arrived), 'noanswer' (it filled, or rests: how2). manual: the owner's own BTC in the account"""
    LB, sim, x, b = lone(sleeve, btc=btc + manual, enforce=enforce); b.st['manual'].update(lot=manual, keep=manual); b.st['core']['btc'] = btc if sleeve == 'core' else 0.; b.st['lab']['lot'] = btc if sleeve == 'lab' else 0.; b.save(); SC.step(b, sim)
    x.next_send = ['lost' if how == 'lost' else 'noanswer']; x.fail_lookups = fail; b._new_chase(sleeve, 'sell', qty, urgent=how != 'rest'); SC.step(b, sim); t0 = sim.t
    if how == 'filled' or how == 'rest': x.hide[sent(x, 'SELL')[0]['cid']] = sim.t + (lag or 1e9)
    tr = []
    for i in range(n):
        if after: after(i, x, sim, b)
        SC.step(b, sim); tr += [(round(sim.t - t0), o['qty']) for o in sent(x, 'SELL')[len(tr) + (0 if how == 'lost' else 1):]]
    return b, x, sim, tr


def a_exit():
    b, x, sim, tr = lost_exit('lost', fail=True)
    check('A4a. an exit whose lookups all fail goes out once more after n_unknown_exit_s (120 s), not after 30 failures (stage 1: 5 minutes), at its full size: the balance shows nothing of the lost one',
          len(tr) == 1 and 120 <= tr[0][0] <= 150 and abs(tr[0][1] - .3) < 1e-9 and any(r.get('forced') for r in b.st['orders'].values()), tr)
    b1, _, _, tr1 = lost_exit('lost', fail=True, enforce=dict(lookup_before_resend='off'))
    check('A4b. off = stage 1: the same exit waits for 30 failed lookups', len(tr1) == 1 and tr1[0][0] >= 290, tr1)
    b, x, sim, tr = lost_exit('filled', n=55); own = .5 + .2 - .3
    check('A4c. the lost exit had in fact filled and the exchange hides it: the fresh balance no longer holds its BTC, so nothing more is sold; the owner\'s manual lot (0.2) is never touched',
          not tr and abs(x.btc - own) < 1e-9 and len(blocks(b, 'exit_resend_wait')) >= 1, (tr, x.btc))
    b0, x0, _, tr0 = lost_exit('filled', enforce=dict(lookup_before_resend='off'), n=90)
    check('A4d. off = stage 1: sized from the books alone, the sale goes out again and again: 0.4 BTC more than asked, down to the owner\'s own BTC', len(tr0) >= 1 and x0.btc < own - .19, (tr0, x0.btc))
    b, x, sim, tr = lost_exit('lost', fail=True, after=lambda i, x, sim, b: x.next_send.__setitem__(slice(None), ['lost']) if i < 200 else None, n=140)
    lost_n = sum(1 for r in b.st['orders'].values() if r['side'] == 'sell')
    check('A4e. one forced resend per exit while its predecessor is unknown: when it is lost too, no third order goes out until the exchange answers (23 minutes of failing lookups: 2 orders in all)', lost_n == 2 and not sent(x, 'SELL'), lost_n)
    x.fail_lookups = False; x.next_send = []
    for _ in range(12): SC.step(b, sim)
    check('A4f. ...and it goes out as soon as the exchange confirms both absent', len(sent(x, 'SELL')) == 1 and abs(sent(x, 'SELL')[0]['qty'] - .3) < 1e-9 and abs(b._books_btc() - x.btc) < 1e-9, [(o['qty'], o['status']) for o in sent(x, 'SELL')])
    # neither the lookups nor the balance answer: what is the bot's own even if the lost sale filled still goes out (0.5 held, 0.3 lost: 0.2 now)
    b, x, sim, tr = lost_exit('lost', fail=True, qty=.3, n=16, after=lambda i, x, sim, b: setattr(x, 'balances', lambda acc: (_ for _ in ()).throw(x.CX.CexError('no balance', retry=True))))
    check('A4k. no lookup and no balance answers for minutes: the exit is not held; the part that is the bot\'s own even if the lost sale had filled goes out (0.2 of 0.3), never the owner\'s BTC', len(tr) == 1 and abs(tr[0][1] - .2) < 1e-9, tr)
    # the balance fell for another reason (BTC withdrawn while the exit's answer was missing): ten minutes of the exchange's answers that the lost one is not there outweigh it
    b, x, sim, tr = lost_exit('lost', n=100, after=lambda i, x, sim, b: setattr(x, 'btc', x.btc - .1) if i == 3 else None)
    q1 = [q for t, q in tr if t < 600]; check('A4l. BTC withdrawn while an exit is unknown looks like its fill: the exit goes out at once for the rest (0.2), and for all of it ten minutes later (never held for good); the owner\'s manual lot stays', abs(sum(q1) - .2) < 1e-9 and abs(sum(q for _, q in tr) - .3) < 1e-9 and x.btc >= .2 - 1e-9, (tr, x.btc))
    # the lost one rests at the exchange: its BTC is locked, the resend is only the rest
    b, x, sim, tr = lost_exit('rest', n=40)
    o1 = sent(x, 'SELL')[0]
    check('A4g. the lost exit rests unseen: the exchange holds its BTC, so no second sale is offered for it (0 sold beyond the exit)', o1['status'] in ('NEW', 'CANCELLED') and sum(o['qty'] for o in sent(x, 'SELL') if o['status'] in ('NEW', 'FILLED')) <= .3 + 1e-9, [(o['qty'], o['status']) for o in sent(x, 'SELL')])
    # no reference in the books (a state file of an earlier version), and one that holds BTC missing from before as known (0.3 withdrawn, of the owner's lot first; the exit never arrived)
    r4 = []
    for ref in (None, [.3, 0.]):
        LB, sim, x, b = lone('lab', btc=.7); b.st['manual'].update(lot=.2, keep=.2); b.st['lab']['lot'] = .5; b.save(); SC.step(b, sim)
        if ref: x.btc -= .3; SC.step(b, sim)
        x.next_send = ['lost' if ref else 'noanswer']; b._new_chase('lab', 'sell', .3, urgent=True); SC.step(b, sim); r1 = next(iter(b.st['orders'].values())); x.hide[r1['cid']] = 9e18; x.fail_lookups = True
        b.st.pop('gap0', None)
        if ref: b.st['gap0'] = dict(v=list(ref), t=sim.t, ok=list(ref))
        for _ in range(40): SC.step(b, sim)
        r4.append((round(x.btc, 8), [(o['qty'], o['status']) for o in sent(x, 'SELL')]))
    check('A4j. the lost exit had filled. A state file of an earlier version holds no reference: the BTC that is missing is seen as its fill and nothing is sold again. Books that know 0.3 missing from before (the owner withdrew his 0.2 and 0.1 more): his lot is not there to protect, so the one resend goes out in full, once', r4[0] == (.4, [(.3, 'FILLED')]) and r4[1] == (.1, [(.3, 'FILLED')]), r4)
    # another sleeve's lost sale explains the missing BTC first: this exit is not held back by it
    LB, sim, x, b = lone('core', btc=.6); b.st['core']['btc'] = .4; b.st['lab']['lot'] = .2; b.save(); SC.step(b, sim); x.fail_lookups = True
    x.next_send = ['noanswer', 'lost']; b._new_chase('core', 'sell', .3, urgent=True); b._new_chase('lab', 'sell', .1, urgent=True); SC.step(b, sim); x.hide[sent(x)[0]['cid']] = 9e18
    for _ in range(20): SC.step(b, sim)
    lab = [o for o in sent(x, 'SELL') if o['cid'].startswith('blla')]; co = [o for o in sent(x, 'SELL') if o['cid'].startswith('blco')]
    check('A4h. two sales lost together, the core\'s filled and the lab\'s never arrived: the missing BTC has the size of the core\'s, so the lab\'s goes out again in full and the core\'s does not', len(lab) == 1 and abs(lab[0]['qty'] - .1) < 1e-9 and len(co) == 1, [(o['cid'][:4], o['qty'], o['status']) for o in sent(x)])
    # inside one decision the core's chase can end and a new one begin (a deposit, the dial, a harvest release): it is still the same exit
    def resized(resize, day2=None):
        LB, sim, x = SC.world(6, flat=True, btc=.5, usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), max_equity_usd=1e6), safety=dict(kill_switch=False, manage_manual=False)); b.st['core']['btc'] = .3; b.st['manual'].update(lot=.2, keep=.2); b.save()
        x.next_send = ['lost'] * 50; x.fail_lookups = True
        for i in range(150):
            if i in resize: b.st['core']['pending'] = True
            SC.step(b, sim, plan=dict(twin=SC.twin(0., 'd1' if day2 is None or i < day2 else 'd2', sim)))
        S = [r for r in b.st['orders'].values() if r['side'] == 'sell']; return len(S), sum(bool(r.get('forced')) for r in S), len({r['chase'] for r in S} | set(b.st['chases'])), b, x, sim
    n1 = resized((40, 80, 120)); n2 = resized((), day2=100); b, x, sim = n1[3:]; x.fail_lookups = False; x.next_send = []
    for _ in range(12): SC.step(b, sim, plan=dict(twin=SC.twin(0., 'd1', sim)))
    check('A4m. a core exit and its one resend both unknown, and the core re-sized three times inside the same decision (a deposit, the dial): the new chases are the same exit, so no third sale goes out; the next daily decision gets its own; when the exchange answers, one sale goes out',
          n1[:2] == (2, 1) and n1[2] >= 2 and n2[:2] == (3, 2) and len(sent(x, 'SELL')) == 1 and abs(sent(x, 'SELL')[0]['qty'] - .3) < 1e-9, (n1[:3], n2[:3], [(o['qty'], o['status']) for o in sent(x, 'SELL')]))
    LB, sim, x = SC.world(6, flat=True, btc=.5, usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=False, bid=False, swing=False, lab=True), max_equity_usd=1e6, lab_rules=['r1'], lab_trial_share=1.), safety=dict(kill_switch=False, manage_manual=False, exit_backoff=False)); b.st['lab']['lot'] = .3; b.st['manual'].update(lot=.2, keep=.2); b.save()
    x.next_send = ['lost'] * 50; x.fail_lookups = True; ks = set()
    for i in range(130):
        for c in b.st['chases'].values() if i in (40, 80, 110) else (): c['ioc_tries'] = 5          # its five immediate tries are used up: the chase ends and the lab begins a new one at once
        SC.step(b, sim, plan=dict(twin=SC.twin(0., 'd1', sim), lab=[dict(id='r1', target=0.)])); ks |= set(b.st['chases'])
    nl = [bool(r.get('forced')) for r in b.st['orders'].values() if r['side'] == 'sell']; sim.advance(86400.); [SC.step(b, sim, plan=dict(twin=SC.twin(0., 'd2', sim), lab=[dict(id='r1', target=0.)])) for _ in range(20)]
    check('A4n. the lab the same way: its sale and the one resend unknown, its chase ends and begins again three times in one day: no third sale; the next day has its own (an exit is never held for good)', nl == [False, True] and len(ks) >= 3 and sum(1 for r in b.st['orders'].values() if r['side'] == 'sell') == 3, (nl, len(ks), sum(1 for r in b.st['orders'].values() if r['side'] == 'sell')))
    import sendpath as SP
    sh = [SP.share(.3, .3, [.1], 1e-6), SP.share(.3, .1, [.3], 1e-6), SP.share(.2, .2, [.2], 1e-6), SP.share(.25, .3, [.1], 1e-6), SP.share(.3, .3, [], 1e-6)]
    check('A4i. whose sale the missing BTC is: by size when only one set of the lost sales fits; else only what the others cannot explain holds an exit back', all(abs(a - b) < 1e-9 for a, b in zip(sh, [.3, 0., 0., .15, .3])), sh)


# ================================================================ A5. a late fill (E18), an event that fails to apply, the journal
def a_vanish():
    def run(how, filled=False, enforce=None, safety=None):
        def act(b, x, sim):
            o = x.orders_[-1]; cid = o['cid']; f0 = x.orders
            if not filled: x.late.clear(); o['true'] = 0.; x.btc += .003; x.usd -= .003 * float(o['price'])
            if how == 'silent': x.fail_lookups = True                     # cancelled, and no lookup answers from then on
            elif how == 'rests': x.hide[cid] = sim.t + 1e9                # it cannot be found, so its cancel is refused: it rests unseen
            else: x.orders = lambda *a, **k: [r for r in f0(*a, **k) if r['clientOrderId'] != cid or r['status'] == 'NEW']          # cancelled, and every lookup answers that it is not there
        b, x, S, tr = hidden_fill('lab', 'sell', None, act=act, n=130, enforce=enforce, **(dict(safety=safety) if safety else {})); return [(round(o['t'] - S[0].get('hid', S[0]['t'])), o['true']) for o in S[1:]], round(x.btc, 8)
    N = {h: run(h) for h in ('silent', 'gone', 'rests')}; O = {h: run(h, enforce=dict(ALL_OFF)) for h in N}; F = {h: run(h, True) for h in ('silent', 'gone')}; F['gone, no cash check'] = run('gone', True, safety=dict(exit_cash_check=False))
    check('A4o. an exit that was seen resting, then cancelled, and nothing tells its end (no lookup answers, or each says it is not there): it goes out once more n_unknown_exit_s (120 s) after it went missing, once; stage 1 waited until 15 minutes after its placement',
          all(len(N[h][0]) == 1 and 120 <= N[h][0][0][0] <= 140 and N[h][0][0][1] == .003 and N[h][1] == .2 and O[h][0][0][0] >= 700 for h in ('silent', 'gone')), (N, O))
    check('A4p. ...when it had in fact filled: the balance no longer holds its BTC, nothing more is sold and the owner\'s lot (0.2) stays whole while no lookup answers. An exchange that answers "not there" about a filled sale for more than ten minutes ends that: the dollars it brought decide (live.safety.exit_cash_check, the second fix round), so it is booked and not sent again; with that switch off the exit goes out once more, out of the owner\'s own BTC', F['silent'] == F['gone'] == ([], .2) and len(F['gone, no cash check'][0]) == 1 and 700 <= F['gone, no cash check'][0][0][0] <= 760 and F['gone, no cash check'][1] == .197, F)
    check('A4q. ...when its cancel was refused because the exchange cannot find it, and it rests there unseen: its BTC is still locked, so no second sale is offered for it; stage 1 offered one, which sold 0.003 of the owner\'s lot', N['rests'] == ([], .203) and len(O['rests'][0]) == 1 and O['rests'][1] == .2, (N['rests'], O['rests']))


def a_late():
    def run(safety=None, sleeve='core'):
        LB, sim, x, b = lone(sleeve, flat=False, seed=5, safety=safety); x.p_late = 1.; b._new_chase(sleeve, 'buy', .01); SC.step(b, sim); b._cancel(next(r for r in b.st['orders'].values()), why='test'); b.st['chases'].clear(); q = x.btc
        for _ in range(12): SC.step(b, sim)
        return b, x, q
    b, x, _ = run(); r = next(iter(b.st['orders'].values()))
    check('A5a. a fill just before the cancel, which the exchange shows seconds after it (E18): read once more settle_s after the end, booked, and the core looks at its target again', x.btc > .5 and abs(b._books_btc() - x.btc) < 1e-9 and r.get('settled') and b.st['core']['pending'], (x.btc, b._books_btc(), r.get('settled')))
    b, x, _ = run(SAFE_OFF)
    check('A5b. off = stage 1: that fill is never booked (the books are short of the exchange for good)', x.btc - b._books_btc() > 1e-6, (x.btc, b._books_btc()))
    # the harvest: a buy cancelled for a re-price that had filled; a sale that filled before its cancel
    def hv(safety=None):
        LB, sim, x = SC.world(4, flat=True, btc=.0008, usd=1000.); b = SC.bot(LB, sim, x, safety=dict(dict(kill_switch=False), **(safety or {}))); b.st['core']['btc'] = 0.; m = sim.mid(); SC.ladder(b, sim, lots=[(.0008, m, m * 1.05)]); b.save()
        P = dict(harvest=dict(SC.HV_PLAN)); x.p_late = 1.
        for _ in range(3): SC.step(b, sim, plan=P)
        L = [r for r in b.st['orders'].values() if not r.get('final')]
        for r in L: b._cancel(r, why='test')
        x.p_late = 0.; b.st['harvest']['mode'] = 'paused'
        for _ in range(9): SC.step(b, sim, plan=P)
        lots = [round(l['q'], 8) for l in b.st['harvest']['real']['lots']]; return b, x, lots, {r['side']: round(float(r.get('hv_q') or 0.), 8) for r in L}
    b, x, lots, f = hv()
    check('A5c. the harvest: a late fill of a cancelled buy becomes a lot (paid from the ladder\'s cash), a late fill of a cancelled sale leaves its lot; the books equal the exchange', abs(b._books_btc() - x.btc) < 1e-8 and f.get('buy', 0) > 0 and f.get('sell', 0) > 0 and abs(sum(lots) - x.btc) < 1e-8, (lots, f, b._books_btc(), x.btc))
    b, x, lots, f = hv(SAFE_OFF); check('A5d. off = stage 1: neither is booked', abs(b._books_btc() - x.btc) > 1e-6, (b._books_btc(), x.btc))
    # the range buy whose lost order shows up filled after its window ended: not left where nothing sells it
    LB, sim, x, b = lone('core', btc=.1); b.st['bid'].update(state='idle', lot=0.); old = 'blbi' + '1800000000000' + '001'; b.st['orders'][old] = dict(cid=old, sleeve='bid', side='buy', type='Limit', qty=.01, price=49000., placed=sim.t - 4000, status='lost', final=True, lost=True, lost_t=sim.t - 3900, filled=0., fee=0.)
    x.orders_.append(dict(cid=old, oid=99, side='BUY', type='Limit', status='FILLED', qty=.01, true=.01, filled=.01, quote=490., price=49000., tif='GTD', exp=None, t=sim.t - 4000, reject=None, stop=None, fills=[])); x.btc += .01
    for _ in range(9): SC.step(b, sim)
    check('A5e. a range buy found filled after its window ended goes to the core (which trades to its target); stage 1 left it in the range buy\'s books in state idle, where nothing ever sells it', b.st['bid']['lot'] == 0. and abs(b.st['core']['btc'] - .11) < 1e-9 and b.st['core']['pending'], (b.st['bid'], b.st['core']['btc']))


def a_settle():
    import pretrade as PT
    def late(enforce, seed, bal=False):
        """the core's own decisions, every cancel of a re-price hiding a fill that shows seconds later (bal: in the balance too): the most BTC ever held and on offer beyond the target, in lots"""
        LB, sim, x = SC.world(seed, btc=0., usd=1000., vol=1.2); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_minutes=.5, reprice_minutes=.5, chase_max_hours=.5), enforce=enforce, safety=dict(kill_switch=False)); b.st['core']['btc'] = 0.; x.p_late = 1.; x.late_bal = bal; ex = 0.; end = []
        for k, tg in enumerate((.4, .8, .3, .7)):
            want = None
            for i in range(230):
                SC.step(b, sim, plan=dict(twin=SC.twin(tg, f'd{k}', sim))); x.settle()
                if want is None and b.st['chases']: want = max(float(c.get('want') or 0.) for c in b.st['chases'].values())
                tot = x.btc + sum(o['qty'] - o['true'] for o in x.orders_ if o['side'] == 'BUY' and o['status'] in ('NEW', 'PARTIALLY_FILLED')); now = tg * (x.usd + x.btc * sim.mid()) / sim.mid()
                if k != 2 and want: ex = max(ex, tot - max(want, now))
            end.append(abs(x.btc - now) / .00026)
        return ex / .00026, abs(b._books_btc() - x.btc), max(end), (b.st.get('gate') or {}).get('wait') or {}
    ON = dict(gate='on', **{'gate.' + c: ('on' if c == 'inflight' else 'shadow') for c in PT.CHECKS}); on = [late(ON, s, True) for s in range(4)]; df = [late(None, s) for s in range(4)]; dl = [late(None, s, True) for s in range(4)]
    check('A5f. late fills after every cancel, at the shipped defaults: the balance shows them before the order\'s record does, so the next child leaves them out: 0 BTC beyond the target in four decisions of four price paths, the books equal the exchange, every decision ends within 1.5 lots',
          all(r[0] <= 1. and r[1] < 1e-9 and r[2] <= 1.5 for r in df), df)
    check('A5g. an exchange whose balance is as late as its record: the gate with its in-flight check on (the owner\'s click) holds the next child until the read (G_SETTLE): 0 BTC beyond the target there too, the books equal the exchange', all(r[0] <= 1. and r[1] < 1e-9 for r in on) and any(r[3].get('G_SETTLE') for r in on), on)
    check('A5h. on such an exchange, with that check in shadow (the default), the fill is still bought twice; it is booked (stage 1 lost it), so the core trades back to its target by itself: the books equal the exchange and every decision ends within 1.5 lots', max(r[0] for r in dl) > 1. and all(r[1] < 1e-9 and r[2] <= 1.5 for r in dl), dl)


def hidden_fill(sleeve, side, part=None, enforce=None, safety=None, hv=False, own=.003, manual=.2, act=None, n=60, other=0.):
    """a resting order of a chase that is cancelled at the chase's deadline after it had in fact filled (part of it, or all), which its record shows 25 s later; what is left then goes to the market at once"""
    LB, sim, x = SC.world(3, flat=True, btc=manual + (own + other if side == 'sell' else 0.) + (.0016 if hv else 0.), usd=100000.)
    b = SC.bot(LB, sim, x, cfg=dict(chase_max_hours=.05, chase_minutes=10), enforce=enforce, safety=dict(dict(kill_switch=False), **(safety or {}))); m = sim.mid()
    b.st['manual'].update(lot=manual, keep=manual); b.st['core']['btc'] = own if (sleeve, side) == ('core', 'sell') else other if sleeve == 'lab' else 0.; b.st['lab']['lot'] = own if (sleeve, side) == ('lab', 'sell') else other if sleeve == 'core' else 0.
    if hv: SC.ladder(b, sim, lots=[(.0008, m, m * 1.05), (.0008, m, m * 1.06)])
    b.save(); P = dict(harvest=dict(SC.HV_PLAN)) if hv else None
    for _ in range(2): SC.step(b, sim, plan=P)
    c0 = x.cancel
    def cancel(cid, oid=None):
        o = next((o for o in x.by_cid.get(cid, ()) if o['side'] == side.upper() and o['status'] in ('NEW', 'PARTIALLY_FILLED') and abs(o['qty'] - own) < 1e-9), None)
        if o is not None:
            q = round(o['qty'] * (part or 1.), 8); x._fill(o, q, float(o['price']), record=False); x.late.append((sim.t + 25., o, q)); o['hid'] = sim.t
            if act: act(b, x, sim)
        return c0(cid, oid)
    x.cancel = cancel; b._new_chase(sleeve, side, own); tr = []
    for _ in range(n): SC.step(b, sim, plan=P); tr.append((sim.t, round(sum(o['true'] for o in x.orders_ if o['side'] == side.upper() and o['cid'][2:4] == sleeve[:2]), 8)))
    S = [o for o in x.orders_ if o['side'] == side.upper() and o['cid'][2:4] == sleeve[:2]]; return b, x, S, tr


def a_ended():
    R = {(s, p): hidden_fill(s, 'sell', p) for s in ('core', 'lab') for p in (None, .4565)}; own = lambda r: sum(o['true'] for o in r[2])
    check('A5i. an exit cancelled at its deadline after it had filled (all of it, or 46%), its record late: the balance shows the BTC gone, so only the rest is sold (0.003 in all) and the owner\'s lot (0.2) stays whole; stage 1 sold up to 0.003 of it',
          all(abs(own(r) - .003) < 1e-8 and abs(r[1].btc - .2) < 1e-8 and abs(r[0]._books_btc() - r[1].btc) < 1e-8 and not r[0].st['chases'] for r in R.values()), {k: (own(r), r[1].btc, r[0]._books_btc()) for k, r in R.items()})
    b, x, S, tr = hidden_fill('core', 'sell', .4565, hv=True)
    b2, x2, S2, _ = hidden_fill('core', 'buy', .4565, hv=True); rests = lambda b, sd: sum(1 for r in b.st['orders'].values() if r['sleeve'] == 'harvest' and r['side'] == sd and not r.get('final'))
    check('A5j. the same beside the harvest\'s own resting sales and buys, which could have filled too: they were read in this step, so they do not hide it; not sold twice, not bought twice, the owner\'s lot and the harvest\'s two lots stay whole',
          abs(sum(o['true'] for o in S) - .003) < 1e-8 and abs(x.btc - .2016) < 1e-8 and rests(b, 'sell') == 2 and abs(sum(o['true'] for o in S2) - .003) < 1e-8 and abs(x2.btc - .2046) < 1e-8 and rests(b2, 'buy') >= 1, (x.btc, x2.btc, [(o['qty'], o['true']) for o in S + S2]))
    B = {(s, p): hidden_fill(s, 'buy', p) for s in ('core', 'lab') for p in (None, .4565)}
    check('A5k. a buy cancelled at its deadline after it had filled (all of it, or 46%): not bought twice (0.003 in all; stage 1: up to 0.006), the books equal the exchange', all(abs(own(r) - .003) < 1e-8 and abs(r[0]._books_btc() - r[1].btc) < 1e-8 and not r[0].st['chases'] for r in B.values()), {k: own(r) for k, r in B.items()})
    # nothing hidden: nothing waits and nothing is smaller
    def plain(safety):
        LB, sim, x, b = lone('lab', btc=.5, flat=False, seed=2, safety=safety, cfg=dict(chase_minutes=.5, reprice_minutes=.5, chase_max_hours=.2), vol=1.2); T0 = sim.t
        for sd_, q_ in (('sell', .2), ('buy', .1), ('sell', .15), ('buy', .2)):
            b._new_chase('lab', sd_, q_)
            for i in range(90):
                if i in (3, 12, 21): sim.shift(60 if sd_ == 'buy' else -60)          # the market leaves the resting order: it is cancelled and placed again
                SC.step(b, sim)
        return [(round(o['t'] - T0, 3), o['side'], o['qty'], o['price'], o['tif'], o['status']) for o in x.orders_], b
    a_, b1 = plain(None); o_, _ = plain(dict(late_fill_book=False)); check(f'A5l. no hidden fill: every order and its time as without this rule ({len(a_)} orders, {sum(1 for z in a_ if z[5] == "CANCELLED")} cancelled for a re-price), and nothing recorded', a_ == o_ and sum(1 for z in a_ if z[5] == 'CANCELLED') >= 6 and not blocks(b1, 'late_fill_seen'), (a_, o_))
    # no balance answer: an exit is not held for it for long, a buy waits for it
    def dead(s_):
        def act(b, x, sim):
            b0 = x.balances; t0 = sim.t
            def bal(acc):
                if sim.t < t0 + s_: raise x.CX.CexError('get_my_account_status_v3: timeout', action='get_my_account_status_v3', retry=True)
                return b0(acc)
            x.balances = bal
        return act
    t2 = lambda r: [round(o['t'] - r[2][0]['hid']) for o in r[2][1:]]; qs = lambda r: [(round(o['t'] - r[2][0]['hid']), o['qty'], o['true']) for o in r[2][1:]]
    b, x, S, tr = r_ = hidden_fill('lab', 'sell', .4565, act=dead(1e9), manual=0.); check('A5m. the balance does not answer after the end, and only this exit\'s own BTC is at the exchange (which refuses more than that by itself): not held at all, it goes out as asked in the step that sees the end', len(S) >= 2 and t2(r_)[0] <= 11 and abs(S[1]['qty'] - .003) < 1e-9, qs(r_))
    ra, rb = hidden_fill('lab', 'sell', .4565, act=dead(15)), hidden_fill('lab', 'sell', .4565, act=dead(1e9))
    check('A5r. ...with the owner\'s lot there too: it waits for the balance, at most settle_s (30 s), by when the ended order itself is read again; only the rest is sold, the owner\'s lot stays whole', all(len(r[2]) == 2 and t2(r)[0] <= 41 and abs(own(r) - .003) < 1e-8 and abs(r[1].btc - .2) < 1e-8 for r in (ra, rb)) and t2(ra)[0] <= 21, (qs(ra), qs(rb)))
    r_ = hidden_fill('lab', 'buy', .4565, act=dead(1e9)); w_ = [r for r in blocks(r_[0], 'G_LOOKUP_WAIT') if r.get('state') == 'ended']
    check('A5s. a buy waits for it (one G_LOOKUP_WAIT with its dollars), and buys only the rest once the ended order is read again', abs(own(r_) - .003) < 1e-8 and len(r_[2]) == 2 and t2(r_)[0] <= 41 and len([w for w in w_ if not w.get('hb')]) == 1 and w_[0]['want_usd'] > 100, (qs(r_), w_[:2]))
    # BTC that leaves the account just then for another reason (a withdrawal) looks the same: the exit is smaller until the ended order is read again, then the rest goes
    def wd(b, x, sim): x.late.clear(); o = x.orders_[-1]; o['true'] = 0.; x.usd -= .003 * float(o['price']); b._boot -= 3600.      # the order did not fill; 0.003 BTC was withdrawn (in the first five minutes after a start what is missing waits longer: live.safety.own_fill_book, test_v011_look3)
    b, x, S, tr = hidden_fill('lab', 'sell', None, act=wd); t0 = S[0]['hid']; t1 = next((t for t, q in tr if q > 0), 1e12)
    check('A5n. BTC the owner withdraws at that very moment looks like the fill: the exit waits only until the ended order is read again (under a minute), then all of it goes out', 20. < t1 - t0 <= 60. and abs(tr[-1][1] - .003) < 1e-8, (t1 - t0, tr[-1]))
    def deaf(also=None):                                               # the exchange tells the end of the order, and from then on answers no lookup
        def act(b, x, sim):
            f0 = x.orders; cid = x.orders_[-1]['cid']
            if also: also(b, x, sim)
            def orders(*a, **k):
                L = f0(*a, **k)
                if k.get('client_id') == cid and L and L[0]['status'] == 'CANCELLED' and not x.__dict__.get('deaf'): x.fail_lookups = x.deaf = True
                return L
            x.orders = orders
        return act
    b, x, S, tr = r_ = hidden_fill('lab', 'sell', None, act=deaf(), n=220); q0 = (len(S), round(x.btc, 8), b.st['orders'][S[0]['cid']].get('settled')); nl_ = sum(1 for t, c in x.calls_log if c == 'get_my_orders:id' and t > b.clock() - 900); x.fail_lookups = False
    for _ in range(36): SC.step(b, x.sim)
    check('A5q. the exit had filled and no lookup answers for half an hour: the owner\'s lot is not sold (an unanswered read is no read, however often it was tried); with the first answer the fill is booked and the exit is done. The questions grow rarer: every step three times, then 20, 40 and 60 s apart, after 30 of them five minutes apart (the fix round: a budget of 200 points a minute is shared with the exits)', q0 == (1, .2, None) and 10 <= nl_ <= 16 and abs(b._books_btc() - .2) < 1e-8 and not b.st['chases'] and round(x.btc, 8) == .2, (q0, nl_, b._books_btc(), b.st['chases'], qs(r_)))
    b, x, S, tr = r_ = hidden_fill('lab', 'sell', None, act=deaf(wd), n=110, other=.003); check('A5t. ...it had not (the owner withdrew that much): after ten minutes the exit goes out by itself, from the bot\'s own BTC: an exit is never held for good', len(S) == 2 and 590 <= t2(r_)[0] <= 640 and abs(tr[-1][1] - .003) < 1e-8 and round(x.btc, 8) == .2, qs(r_))
    b, x, S, tr = r_ = hidden_fill('lab', 'sell', None, act=lambda *a: (dead(1e9)(*a), deaf(wd)(*a)), n=60); check('A5u. neither the balance nor a lookup answers any more: the exit waits settle_s (30 s) and goes out as asked', len(S) == 2 and 30 <= t2(r_)[0] <= 41 and S[1]['qty'] == .003, qs(r_))
    # two harvest lots of one size whose resting sales end together, one of them filled: whose it was cannot be told
    def lots(safety=None):
        LB, sim, x = SC.world(4, flat=True, btc=.2016, usd=1000.); b = SC.bot(LB, sim, x, safety=dict(dict(kill_switch=False), **(safety or {}))); b.st['core']['btc'] = 0.; b.st['manual'].update(lot=.2, keep=.2); m = sim.mid(); SC.ladder(b, sim, lots=[(.0008, m, m * 1.05), (.0008, m, m * 1.05)]); b.save()
        P = dict(harvest=dict(SC.HV_PLAN)); [SC.step(b, sim, plan=P) for _ in range(3)]; L = [o for o in x.orders_ if o['side'] == 'SELL']
        x._fill(L[0], .0008, float(L[0]['price']), record=False); x.late.append((sim.t + 25., L[0], .0008))
        for r in [r for r in b.st['orders'].values() if r['side'] == 'sell' and not r.get('final')]: b._cancel(r, why='test')
        top = 0.
        for i in range(30):
            SC.step(b, sim, plan=P); top = max(top, x.holds()[1] - (x.btc - .2))
            if i == 1: sim.shift(m * .06)                                 # the price jumps over both targets at once
        return len(L), round(top, 8), round(x.btc, 8), round(b._books_btc(), 8)
    hn, ho = lots(), lots(dict(late_fill_book=False)); check('A5v. two harvest sales of one size end together and one had filled, then the price jumps over both targets: never more on offer than the bot\'s own BTC, the owner\'s lot stays whole and the books equal the exchange; stage 1 sold 0.0008 of it', hn[0] == 2 and hn[1] <= 1e-8 and hn[2] == hn[3] == .2 and ho[1] > 1e-4 and ho[2] < .2, (hn, ho))
    # the balance is as late as the record: the lot is sold a second time, and it is gone when the first sale's fill shows. The core holds nothing: the other lot, whose sale rests above, pays
    def gone(safety=None):
        LB, sim, x = SC.world(4, flat=True, btc=.2019, usd=1000.); b = SC.bot(LB, sim, x, safety=dict(dict(kill_switch=False), **(safety or {}))); b.st['core']['btc'] = 0.; b.st['manual'].update(lot=.2, keep=.2); m = sim.mid(); SC.ladder(b, sim, lots=[(.0008, m, m * 1.02), (.0011, m, m * 1.05)]); b.save()
        P = dict(harvest=dict(SC.HV_PLAN)); [SC.step(b, sim, plan=P) for _ in range(3)]; o = [o for o in x.orders_ if o['side'] == 'SELL'][0]
        x._fill(o, .0008, float(o['price']), record=False); x.late.append((sim.t + 25., o, .0008)); x.late_bal = True; b._cancel(b.st['orders'][o['cid']], why='test'); st_ = lambda: (round(x.btc, 8), round(b._books_btc(), 8))
        for i in range(40):
            SC.step(b, sim, plan=P)
            if i == 20: mid = st_()
            if i in (1, 20): sim.shift(300)                               # 3%: over the first lot's target; 6%: over the other one's too
        return mid, st_()
    gn, go = gone(), gone(dict(late_fill_book=False)); check('A5w. one harvest lot is sold twice (the balance showed the first sale as late as its record did): when that shows, its lot is gone and the core holds nothing, so the other lot is left with 0.0003 and its resting sale is sent again at that size: the books equal the exchange and the owner\'s lot stays whole; stage 1 sold 0.0008 of it', gn == ((.2003, .2003), (.2, .2)) and go[1][0] < .1993, (gn, go))
    # two sleeves whose exits ended together: whose fill it was cannot be told; the owner's lot does not pay in any case
    def two(b, x, sim):
        if not b.st['orders'].get('zz'): b.st['orders']['zz'] = dict(cid='zz', sleeve='lab', side='sell', type='Limit', qty=.003, filled=0., price=float(x.orders_[-1]['price']), placed=sim.t - 100, status='cancelled', final=True, final_t=sim.t, settled=False, b0=[0., 0.])
    O2 = [hidden_fill('core', 'sell', None, act=two, other=o_) for o_ in (.003, 0.)]; check('A5o. the lab\'s exit ended in the same step, so the missing BTC can be either\'s: what is sold after it comes only from the bot\'s own BTC (whether it has some left or none), the owner\'s 0.2 stays whole', all(x.btc >= .2 - 1e-9 for _, x, _, _ in O2), [(x.btc, [(o['qty'], o['true']) for o in S]) for _, x, S, _ in O2])
    L = blocks(R[('lab', None)][0], 'late_fill_seen'); check('A5p. it is recorded once (late_fill_seen, a note of the gap ledger: no gate), and the late fill itself when it is booked', len([r for r in L if not r.get('hb')]) == 1 and L[0]['late_btc'] == .003 and __import__('gapaudit').GATES['late_fill_seen']['kind'] == 'note' and R[('lab', None)][0].st['fsm']['by'].get('late_fill') == 1, L[:2])


def outage(undone=(), days=3., safety=None, deaf=0., other=0., cut=False, steps=12):
    """the core's resting buy and the lab's resting sale both fill while the computer is off, for days. undone: the sides whose fill another copy of the bot took back meanwhile; deaf: for so
    many seconds after the start the sale's lookup gets no answer; other: BTC in the account that the books do not know; cut: the lab's sale was cancelled seconds before the computer went off, after it had filled, and not read again"""
    LB, sim, x = SC.world(3, flat=True, btc=.7 + other, usd=100000.); kw = dict(cfg=dict(chase_max_hours=1., chase_minutes=15), safety=dict(dict(kill_switch=False), **(safety or {})))
    b = SC.bot(LB, sim, x, **kw); b.st['manual'].update(lot=.2, keep=.2); b.st['core']['btc'] = .3; b.st['lab']['lot'] = .2; b.save()
    for _ in range(20): SC.step(b, sim)
    b._new_chase('core', 'buy', .003); b._new_chase('lab', 'sell', .001); SC.step(b, sim); O = list(x.orders_)
    if cut: x._fill(O[1], O[1]['qty'], float(O[1]['price']), record=False); x.late.append((sim.t + 25., O[1], O[1]['qty'])); b._cancel(b.st['orders'][O[1]['cid']], why='test'); SC.step(b, sim); O = O[:1] + [dict(O[1], side='-')]
    for o in O:
        if o['side'] != '-': x._fill(o, o['qty'], float(o['price']))
        if o['side'] in undone: x.btc += -o['qty'] if o['side'] == 'BUY' else o['qty']
    sim.advance(days * 86400); b = SC.bot(LB, sim, x, home=b.home, **kw); t0 = sim.t; f0 = x.orders; cid = O[1]['cid']
    def orders(*a, **k):
        if k.get('client_id') == cid and sim.t < t0 + deaf: raise x.CX.CexError('timeout', retry=True)
        return f0(*a, **k)
    x.orders = orders
    for _ in range(steps): SC.step(b, sim)
    return b, x, dict(sent=len(x.orders_), core=round(b.st['core']['btc'], 8), lab=round(b.st['lab']['lot'], 8), gap=round(x.btc - other - b._books_btc(), 8), refused=['buy' if 'קנייה' in e['text'] else 'sell' for e in b.st['events'] if 'מילוי ישן' in e['text']], **({} if steps == 12 else dict(said=sum('היתרה לא אישרה אותו' in e['text'] for e in b.st['events']))), **({'wait': sorted(f['side'] for f in b.st['fill_wait'].values())} if b.st.get('fill_wait') else {}))


def a_outage():
    G = dict(sent=2, core=.303, lab=.199, gap=0., refused=[]); r = [outage(**k)[2] for k in ({}, dict(other=.05), dict(days=.5), dict(cut=True))]
    check('A10a. a buy of the core and a sale of the lab both filled while the computer was off for three days: each alone looks as if the balance did not hold it, together they explain it: both are booked and neither is sent again (also with BTC in the account that the books never knew, and when the sale had been cancelled seconds before, after it had filled)', all(z == G for z in r), r)
    r = outage(steps=1, cut=True)[2]; check('A10a2. ...in the very first step after the start, also when the sale had been cancelled seconds before the stop: neither of them waits for a second look', r == dict(G, said=0), r)
    r0 = outage(safety=dict(old_fill_set=False))[2]; check('A10b. off = V0.08 to stage 1: neither was booked and both were sent again (0.003 bought twice, 0.001 sold twice)', r0['sent'] == 4 and r0['refused'] == ['buy', 'sell'] and abs(r0['gap'] - .002) < 1e-8, r0)
    r1, r2 = outage(undone=('BUY',))[2], outage(undone=('BUY', 'SELL'))[2]; check('A10c. a fill that another copy of the bot took back is not booked while the balance does not show it: the buy alone; or both of them. Its booking waits and nothing of it is sent again (V0.11 last checks, second fix round: until then it was thrown away in the first step)', r1.get('wait') == ['buy'] and r1['lab'] == .199 and r1['gap'] == 0. and r1['sent'] == 2 and r2.get('wait') == ['buy', 'sell'] and r2['gap'] == 0. and r2['sent'] == 2 and r1['refused'] == r2['refused'] == [], (r1, r2))
    r4, r5 = (outage(undone=u, steps=400)[2] for u in (('BUY',), ('BUY', 'SELL'))); check('A10e. ...and after the thirty minutes of the wait it is booked by the exchange\'s own answer about the order, with a message that the balance did not confirm it (it is thrown away only when the exchange does not know the order): the books then differ from the balance by what the other copy did, and the message says so', all(r['sent'] == 2 and r['core'] == .303 and r['lab'] == .199 and 'wait' not in r and r['refused'] == [] for r in (r4, r5)) and r4['said'] == 1 and r5['said'] >= 1 and r4['gap'] == -.003 and r5['gap'] == -.002, (r4, r5))
    b, x, r3 = outage(deaf=35.); check('A10d. while the other order\'s lookup gets no answer nothing is decided and nothing is sent; with the answer both are booked', r3 == G and any('נרשם עכשיו במלואו' in e['text'] for e in b.st['events']), r3)
    # an old sale found one step later, after a new order has filled: the balance of the step before is older than the books
    o = dict(cid='blla179999000000001', sleeve='lab', side='sell', qty=.001, filled=0., placed=b._boot - 3 * 86400, status='lost', final=True, lost=True); b.st['orders'][o['cid']] = o; x.btc -= .001; b.last_bal = b.venue.balances(); b._bal_t = b.clock(); x.btc -= .002; b.st['core']['btc'] -= .002
    b._need_bal = False; z0 = b._old_fill_unsupported(o, .001, 0.); b._need_bal = True; z1 = b._old_fill_unsupported(o, .001, 0.); check('A10n. an old fill is held against a balance read after the last fill that was booked, not one from before it', z0 is True and z1 is False, (z0, z1))
    # a sale of the harvest from before the start rests on, and fills seconds after a balance read. deaf: for so many seconds no balance is answered
    def rests(deaf=0., n=30):
        LB, sim, x = SC.world(5, flat=True, btc=.2008, usd=100000.); m = sim.mid(); hv = dict(harvest=SC.HV_PLAN); b = SC.bot(LB, sim, x, safety=dict(kill_switch=False)); b.st['manual'].update(lot=.2, keep=.2); b.st['core']['btc'] = 0.; SC.ladder(b, sim, budget=400., lots=[(.0008, m, m * 1.004)]); b.save()
        for _ in range(3): SC.step(b, sim, plan=hv)
        o = next(y for y in x.orders_ if y['side'] == 'SELL'); sim.advance(2 * 86400); b = SC.bot(LB, sim, x, home=b.home, safety=dict(kill_switch=False)); [SC.step(b, sim, plan=hv) for _ in range(3)]; q0 = (o['status'], o['true']); f0 = x.balances; t0 = sim.t
        def bal(acc):
            if sim.t < t0 + deaf: raise x.CX.CexError('no balance', retry=True)
            return f0(acc)
        x.balances = bal; x._fill(o, o['qty'], float(o['price'])); [SC.step(b, sim, plan=hv) for _ in range(n)]
        return q0, [(y['qty'], y['true'], y['status']) for y in x.orders_ if y['side'] == 'SELL'], round(b.hv_btc(), 8), round(x.btc - b._books_btc(), 8), [e['text'][:90] for e in b.st['events'] if 'מילוי ישן' in e['text']]
    r = [rests(), rests(35.)]; check('A10p. a resting sale of the harvest from before the start fills seconds after a balance read: the fill is booked (V0.08 held it against that read and left it out, and the lot was sold again); while the balance is not answered the fill waits for it', all(z == (('NEW', 0.), [(.0008, .0008, 'FILLED')], 0., 0., []) for z in r), r)
    r = rests(n=1); check('A10p2. ...in the first step that sees it: the balance is read again after the order\'s answer, so the fill does not wait for the next step', r == (('NEW', 0.), [(.0008, .0008, 'FILLED')], 0., 0., []), r)
    # an order of the harvest that rested for four days is cancelled just after it filled; its record shows it 25 s later
    def old_cancel(side):
        LB, sim, x = SC.world(5, flat=True, btc=.2008 if side == 'SELL' else .2, usd=100000.); m = sim.mid(); hv = dict(harvest=SC.HV_PLAN); b = SC.bot(LB, sim, x, safety=dict(kill_switch=False)); b.st['manual'].update(lot=.2, keep=.2); b.st['core']['btc'] = 0.; SC.ladder(b, sim, budget=400., lots=[(.0008, m, m * 1.004)] if side == 'SELL' else []); b.save()
        for _ in range(3): SC.step(b, sim, plan=hv)
        o = next(y for y in x.orders_ if y['side'] == side); sim.advance(4 * 86400); b = SC.bot(LB, sim, x, home=b.home, safety=dict(kill_switch=False)); [SC.step(b, sim, plan=hv) for _ in range(3)]; q0 = o['status']
        x._fill(o, o['qty'], float(o['price']), record=False); x.late.append((sim.t + 25., o, o['qty'])); b._cancel(b.st['orders'][o['cid']], why='test'); [SC.step(b, sim, plan=hv) for _ in range(30)]
        return q0, round(sum(y['true'] for y in x.orders_ if y['side'] == side) - o['qty'], 8), round(x.btc - b._books_btc(), 8), round(sum(y['qty'] - y['true'] for y in x.orders_ if y['side'] == 'SELL' and y['status'] == 'NEW') - b.hv_btc(), 8)
    r = {s_: old_cancel(s_) for s_ in ('SELL', 'BUY')}; check('A10q. an order of the harvest that rested for four days is cancelled just after it filled: it stays in the books until it is read again, so the fill is booked and the lot is not sold, or bought, a second time (until now an order more than three days old left the books in the step it ended)', all(z == ('NEW', 0., 0., 0.) for z in r.values()), r)


def ended(*legs, lost=0, own=.005, n=40, act=None, before=None, safety=None, urgent=False):
    """resting orders of sleeves (sleeve, side, quantity, hidden) cancelled in one step, each after a fill of 'hidden' that its record shows 25 s later. lost: the first leg's first order never
    reached the exchange and no lookup answered until its forced resend went out; that resend is the order that ends here, so many steps after the first; urgent: what is left then crosses the market
    -> (bot, exchange, {sleeve: BTC traded and still on offer}, {sleeve: seconds from the cancel to its next order}, the orders)"""
    LB, sim, x = SC.world(3, flat=True, btc=.2 + 2 * own, usd=100000.); b = SC.bot(LB, sim, x, cfg=dict(chase_max_hours=2., chase_minutes=60, reprice_minutes=60), safety=dict(dict(kill_switch=False), **(safety or {})))
    b.st['manual'].update(lot=.2, keep=.2); b.st['core']['btc'] = b.st['lab']['lot'] = own; b.save()
    for _ in range(2): SC.step(b, sim)
    if before: before(b, x, sim)
    if lost: x.next_send = ['lost']
    b._new_chase(*legs[0][:3])
    for i in range(lost): x.fail_lookups = i < 16; SC.step(b, sim)
    for g in legs[1:]: b._new_chase(*g[:3])
    for _ in range(2): SC.step(b, sim)
    t0 = sim.t; n0 = len(x.orders_)
    for g in legs:
        r = next(r for r in b.st['orders'].values() if r['sleeve'] == g[0] and not r.get('final')); o = x.by_cid[r['cid']][0]
        if g[3]: x._fill(o, g[3], float(o['price']), record=False); x.late.append((sim.t + 25., o, g[3]))
        b._cancel(r, why='test')
        if urgent: b.st['chases'][r['chase']]['urgent'] = True
    if act: act(b, x, sim)
    for _ in range(n): SC.step(b, sim)
    of = lambda s: [o for o in x.orders_ if o['cid'][2:4] == s[:2]]
    return b, x, {g[0]: round(sum(o['true'] + (o['qty'] - o['true'] if o['status'] in ('NEW', 'PARTIALLY_FILLED') else 0.) for o in of(g[0])), 8) for g in legs}, {g[0]: next((round(o['t'] - t0) for o in of(g[0]) if o['t'] > t0), None) for g in legs}, [(round(o['t'] - t0), o['cid'][2:4], o['side'], o['qty'], o['true']) for o in x.orders_]


def a_two():
    ALLQ = lambda r: all(q == .003 for q in r[2].values()) and abs(r[1].btc - r[0]._books_btc()) < 1e-8; S = lambda h: ('core', 'sell', .003, h); L = lambda sd, h: ('lab', sd, .003, h); fast = lambda r, s_: r[3][s_] is not None and r[3][s_] <= 10
    r = [ended(L('sell', 0.), S(h)) for h in (.003, .002)]; o = ended(L('sell', 0.), S(.003), safety=dict(late_fill_book=False))
    check('A10e. two sleeves\' exits end together and one had filled (all of it, or 0.002): the balance cannot say whose it was, so both wait for the second read (40 s in all); nothing is sold twice and the other exit goes out whole. Stage 1 sold it again', all(ALLQ(z) and z[3]['lab'] == 40 for z in r) and o[2]['core'] == .006, ([z[2:] for z in r], o[2:]))
    r = [ended(L('sell', 0.), S(.003), act=a_, n=60) for a_ in (lambda b, x, sim: setattr(x, 'fail_lookups', True), lambda b, x, sim: (SC.step(b, sim), setattr(x, 'fail_lookups', True)))]
    check('A10f. ...and no lookup answers any more (from the cancel on, or from the second read on): an exit is not held beyond n_unknown_exit_s (120 s): both go out then, from the bot\'s own BTC', all(t is not None and 120 <= t <= 140 for z in r for t in z[3].values()) and all(z[1].btc - sum(o[3] - o[4] for o in z[4] if o[0] > 0) >= .2 - 1e-9 for z in r), [z[2:] for z in r])
    z = ended(L('sell', 0.), S(.003), own=.003, act=lambda b, x, sim: (SC.step(b, sim), setattr(x, 'fail_lookups', True)), n=20); new = [o for o in z[4] if o[0] > 0]
    check('A10t. ...and their two lots (0.003 each) are all the bot has beside the owner\'s 0.2: the exit that goes out first takes what is left, and the other one, in the same step, counts that sale although the balance was read before it: none of the owner\'s BTC is offered', sum(o[3] for o in new) == .003 and z[1].btc - sum(o[3] - o[4] for o in new) >= .2 - 1e-9, z[2:])
    def absent(b, x, sim):                                                # the lab's sale never arrives and the exchange says it is not there; the exit it served has ended
        x.next_send = ['lost']; b._new_chase('lab', 'sell', .003); SC.step(b, sim); q = next(r for r in b.st['orders'].values() if r['sleeve'] == 'lab')
        for _ in range(60):
            if not q.get('absent'): SC.step(b, sim)
        b.st['chases'].clear()
    z = ended(S(.002), before=absent); check('A10u. ...an order of another sleeve that the exchange has said is not there explains nothing: the missing 0.002 is the core\'s own fill, and the other 0.001 goes out at once', z[2] == dict(core=.003) and fast(z, 'core') and [o[3:] for o in z[4] if o[0] > 0] == [(.001, 0.)], z[2:])
    u = ended(L('sell', 0.), S(.002), urgent=True); check('A10g. ...and what is left crosses the market: the part that is certain (0.001 of each) goes out at once, the rest after the read', ALLQ(u) and fast(u, 'lab') and fast(u, 'core') and [q for t, s, _, q, _ in u[4] if s == 'la' and t > 0] == [.001, .002], u[2:])
    z = ended(L('sell', 0.), ('core', 'sell', .001, .0004), urgent=True, act=lambda b, x, sim: x.next_send.append('noanswer')); check('A10r. ...and the certain part of the first (0.0026) is sold without an answer: the BTC that is missing is now exactly the first one\'s old order (0.003), which does not say that the second had not filled: it waits for its read too', z[2] == dict(lab=.003, core=.001) and abs(z[1].btc - z[0]._books_btc()) < 1e-8, z[2:])
    r = [ended(L('buy', 0.), ('core', 'buy', .003, h)) for h in (.003, .002)]; check('A10h. two buys end together and one had filled: both wait for the read, neither is bought twice (one G_LOOKUP_WAIT each)', all(ALLQ(z) and z[3]['lab'] in (30, 40) and len([w for w in blocks(z[0], 'G_LOOKUP_WAIT') if not w.get('hb')]) == 2 for z in r), [z[2:] for z in r])
    B = lambda h: ('core', 'buy', .003, h); a, e, k = ended(L('buy', .001), S(.002)), ended(L('buy', .002), S(0.)), ended(L('sell', .001), B(.002)); n_, f = ended(L('buy', 0.), S(0.)), ended(L('sell', 0.), B(.003)); u = ended(L('sell', .001), B(.002), urgent=True)
    check('A10i. a buy of one sleeve and a sale of the other end together: their hidden fills move the BTC in opposite directions and hide each other; none is traded twice, also when more came in than went out and no BTC is missing. A sale does not wait when nothing moved, or when what came in is exactly the buy; one that crosses the market sends what is certain (0.001) at once',
          all(ALLQ(z) for z in (a, e, k, n_, f, u)) and fast(n_, 'core') and fast(f, 'lab') and not blocks(n_[0], 'exit_resend_wait') and k[3]['lab'] == e[3]['core'] == 40 and fast(u, 'lab') and [q for t, s, _, q, _ in u[4] if s == 'la' and t > 0] == [.001, .001], [z[2:] for z in (a, e, k, n_, f, u)])
    # the other sleeve's sale rests, fills, and the exchange still shows it open for a while: the BTC it locked is not locked any more
    def shown_open(q): return dict(before=lambda b, x, sim: b._new_chase('core', 'sell', q), act=lambda b, x, sim: (lambda o: (x._fill(o, q, float(o['price']), record=False), x.late.append((sim.t + 25., o, q))))(next(o for o in x.orders_ if o['cid'][2:4] == 'co')))
    f1, f2 = ended(L('buy', .002), **shown_open(.0025)), ended(L('sell', 0.), **shown_open(.002)); check('A10o. an open sale of the other sleeve has filled and is still shown open: it does not hide the late fill of a buy (nothing is bought twice); an exit whose own order ended at that moment waits for its read (30 s) and goes out whole', f1[2]['lab'] == .003 and abs(f1[1].btc - f1[0]._books_btc()) < 1e-8 and f1[3]['lab'] == 30 and f2[2]['lab'] == .003 and f2[3]['lab'] == 30, (f1[2:], f2[2:]))
    # the mirror of it: the other sleeve's buy rests, fills (whole, or a part) and is still shown open; the balance shows only the difference
    def buy_open(q, f): return dict(before=lambda b, x, sim: (b._new_chase('core', 'buy', q), SC.step(b, sim)), act=lambda b, x, sim: (lambda o: (x._fill(o, f, float(o['price']), record=False), x.late.append((sim.t + 25., o, f))))(next(o for o in x.orders_ if o['cid'][2:4] == 'co')))
    g = [ended(L('sell', h), **buy_open(q, f)) for h, q, f in ((.002, .0025, .0025), (.003, .002, .002), (.003, .003, .001), (0., .0025, .0025), (0., .0025, 0.))]; g2 = ended(L('sell', .002), lost=30, **buy_open(.0025, .0025))
    check('A10s. a resting buy of the other sleeve has filled (whole, or a part) and is still shown open: it does not hide the late fill of a sale, which waits for its read (30 s) and is not sold twice; the same after a forced resend. It does not wait when nothing moved, or when what came in is exactly the buy',
          all(z[2]['lab'] == .003 and abs(z[1].btc - z[0]._books_btc()) < 1e-8 for z in g) and [z[3]['lab'] for z in g] == [30, None, None, 10, 10] and sum(o[4] for o in g2[4] if o[1] == 'la') + sum(o[3] - o[4] for o in g2[4][-1:] if o[1] == 'la') <= .003 + 1e-9 and abs(g2[1].btc - g2[0]._books_btc()) < 1e-8, ([z[2:] for z in g], g2[2:]))
    # the exit's first order was lost, no lookup answered, and it went out once more (forced); that resend ends with a rest after it had filled. The lost one is still on the watch
    no = lambda b, x, sim: (setattr(x, 'fail_lookups', True), setattr(x, 'balances', lambda acc: (_ for _ in ()).throw(x.CX.CexError('no balance', retry=True))))
    k = [ended(L('sell', .003), lost=n) for n in (30, 100)]; m = ended(L('sell', .002), ('core', 'buy', .003, .001), lost=30); m2 = ended(L('sell', .001), ('core', 'buy', .003, .002), lost=30); v = ended(L('sell', .002), S(0.), lost=30); w = ended(L('sell', .003), lost=30, act=no, n=2)
    def only(b, x, sim):          # the lab's lot is all the bot has beside the owner's 0.2, and no balance is answered from the forced resend on
        b.st['core'].update(btc=0.); x.btc -= .003; f0 = x.balances
        def bal(acc):
            if any(o['side'] == 'SELL' for o in x.orders_): raise x.CX.CexError('no balance', retry=True)
            return f0(acc)
        x.balances = bal
    w2 = ended(L('sell', .003), lost=30, own=.003, before=only, act=lambda b, x, sim: (SC.step(b, sim), setattr(x, 'fail_lookups', True)), n=1)
    check('A10j. an exit whose first order was lost, and whose resend had filled when it ended: the resend\'s fill is seen beside the older lost order (alone, with a buy of the other sleeve that hides part of it or all of it, and with a sale of the other sleeve that could explain it: then both wait for the read); with no balance and no lookup nothing more goes out in the seconds after the end than is surely the bot\'s own',
          all(ALLQ(z) for z in k) and ALLQ(m) and ALLQ(m2) and ALLQ(v) and v[3]['lab'] == v[3]['core'] == 30 and w[1].btc - (w[2]['lab'] - .003) >= .2 + .004 - 1e-9 and w2[2]['lab'] == .003 and abs(w2[1].btc - .2) < 1e-9, ([z[2:] for z in k], m[2:], m2[2:], v[2:], w[1].btc, w[2:], w2[1].btc, w2[2:]))
    # an answer older than the end at the second read
    def old(b, x, sim):
        f0 = x.orders; o = x.orders_[-1]; t0 = sim.t; n = []
        def orders(*a, **k):
            if k.get('client_id') == o['cid'] and sim.t > t0 + 15 and not n: n.append(sim.t - t0); x.stale[o['cid']] = dict(o, status='NEW', filled=0., quote=0.)
            return f0(*a, **k)
        x.orders = orders; x.seen_old = n
    y = ended(L('buy', .002), act=old); check('A10k. the second read is answered with an older state of the order (open, nothing filled): it is not a read; asked again in the next step, the late fill is booked and not bought twice', ALLQ(y) and y[1].btc > .211 and y[1].seen_old == [40.], (y[1].seen_old, y[2:]))


def a_ref():
    """the difference between the books and the exchange that no order explains (st gap0.ok)"""
    LB, sim, x, b = lone('lab', btc=.5); b._boot -= 3600.; b.st['orders'].clear(); ok = lambda: tuple(b.st['gap0']['ok']); SC.step(b, sim); a0 = ok(); x.btc += .01; T = []
    for _ in range(16): SC.step(b, sim); T.append(ok()[0])
    n1 = sum(t == 0. for t in T); x.btc -= .004; b.st['orders']['zz'] = z = dict(cid='zz', sleeve='core', side='sell', type='Limit', qty=.004, filled=0., price=50000., placed=sim.t, status='lost', final=True, lost=True, lost_t=sim.t, lost_check=sim.t)
    b._order_lookup = lambda cid, rec: (None, None)
    for _ in range(40): SC.step(b, sim)
    t1 = ok()[0]; z.update(absent=sim.t, lost=True); [SC.step(b, sim) for _ in range(50)]; t2 = ok()[0]; [SC.step(b, sim) for _ in range(25)]; t3 = ok()[0]
    check('A10l. BTC that comes from outside counts as nobody\'s fill only after it has stood for two minutes; a difference that a lost order can explain is not taken until ten minutes after the exchange answered that the order is not there', a0 == (0., 0.) and 12 <= n1 <= 14 and abs(T[-1] + .01) < 1e-8 and abs(t1 + .01) < 1e-8 and abs(t2 + .01) < 1e-8 and abs(t3 + .006) < 1e-8, (a0, T, t1, t2, t3))
    wd = lambda s: ended(('lab', 'sell', .003, 0.), before=lambda b, x, sim: (setattr(x, 'btc', x.btc - .001), [SC.step(b, sim) for _ in range(s // 10)]))
    p, q = wd(170), wd(30); check('A10m. BTC withdrawn minutes before an exit\'s order ends does not hold it (it goes out whole in the next step); withdrawn just before the end it looks like a fill until the read', p[3]['lab'] == 10 and p[2]['lab'] == .003 and q[2]['lab'] <= .003 and [z_[3] for z_ in q[4] if z_[0] > 0][0] == .002, (p[2:], q[2:]))


def a_atomic():
    def run(safety=None):
        LB, sim, x = SC.world(4, flat=True, btc=0., usd=1000.); b = SC.bot(LB, sim, x, safety=dict(dict(kill_switch=False), **(safety or {}))); m = sim.mid(); SC.ladder(b, sim); b.save(); P = dict(harvest=dict(SC.HV_PLAN)); f0 = b._hv_final; st = dict(n=0)
        for _ in range(2): SC.step(b, sim, plan=P)
        def boom(rec):
            st['n'] += 1
            if st['n'] <= 3: raise RuntimeError('mock: the lot could not be made')
            return f0(rec)
        b._hv_final = boom; r = next(r for r in b.st['orders'].values() if r['side'] == 'buy'); o = x.by_cid[r['cid']][0]; x._fill(o, o['qty'], o['price'])
        seen = []
        for _ in range(6): SC.step(b, sim, plan=P); seen.append(abs(b._books_btc() - x.btc) < 1e-9)
        J = [j for j in SC.journal_rows(b) if j[1] == 'fill']; return b, x, seen, J, r
    b, x, seen, J, r = run(); lots = b.st['harvest']['real']['lots']
    check('A6a. an event that fails to apply (the lot of a filled harvest buy cannot be made, three reads in a row) leaves the order and the books as they were and is applied whole by the next read: '
          'one lot, one journal line, the books equal the exchange, nothing left to repair', seen[-1] and not seen[0] and len(lots) == 1 and len(J) == 1 and not r.get('ev_q') and r.get('hv_lot_made') == lots[0]['id'], (seen, len(lots), len(J), r.get('ev_q')))
    b, x, seen, J, r = run(SAFE_OFF)
    check('A6b. off = stage 1: the filled amount was written before the failure, so the lot is never made', not b.st['harvest']['real']['lots'], len(b.st['harvest']['real']['lots']))
    # journal.csv cannot be written (open in Excel): no order is doubled, no fill is lost, its lines come later
    def jr(safety=None):
        LB, sim, x, b = lone('lab', safety=safety); j = f'{b.dir}/journal.csv'
        if os.path.exists(j): os.remove(j)
        os.makedirs(j); b._new_chase('lab', 'buy', .01)
        for _ in range(6): SC.step(b, sim)
        n = len(sent(x, 'BUY')); os.rmdir(j); o = sent(x, 'BUY')[0]
        if o['status'] == 'NEW': x._fill(o, o['qty'], o['price'])
        for _ in range(3): SC.step(b, sim)
        return b, x, n, SC.journal_rows(b)
    b, x, n, J = jr(); b0, x0, n0, _ = jr(SAFE_OFF)
    check('A6c. journal.csv cannot be written for a minute: one order (its chase knows it), and its "place" and "fill" lines are written once, with their own times, when the file is free', n == 1 and [r[1] for r in J] == ['place', 'fill'] and J[0][0] < J[1][0] and not b.st.get('journal_q'), (n, J))
    check('A6d. off = stage 1: the order went out, its line failed, and the chase that did not know it sent another one every step (a duplicate of a real order)', n0 > 1, n0)
    # an older answer after a newer one, repeated answers: nothing is counted twice
    LB, sim, x, b = lone('lab'); b._new_chase('lab', 'buy', .01); SC.step(b, sim); o = sent(x, 'BUY')[0]; old = dict(o); x._fill(o, .004, o['price']); SC.step(b, sim); x._fill(o, .006, o['price']); r = b.st['orders'][o['cid']]
    for snap in (o, old, o, dict(o, filled=.004, quote=.004 * o['price'], status='PARTIALLY_FILLED'), o): b._update(r, b.venue._o(x._raw(o, snap)))
    check('A6e. repeated and reordered answers of the exchange: the fill is booked once and the final order stays final; each one that went backwards is an alarm of the order\'s states (a record)', abs(b.st['lab']['lot'] - .51) < 1e-9 and r['final'] and r['filled'] == .01 and (b.st.get('fsm') or {}).get('n', 0) >= 2, (b.st['lab']['lot'], r['status'], b.st.get('fsm')))


# ================================================================ A7. two opposite orders of one cycle
def a_net():
    def run(safety=None):
        LB, sim, x, b = lone('core', btc=1., seed=5, safety=safety, cfg=dict(chase_max_hours=.05)); b._new_chase('lab', 'buy', .001); next(iter(b.st['chases'].values()))['start'] -= 3600; b._new_chase('core', 'sell', .01); n = 0
        for n in range(200):
            SC.step(b, sim)
            if not any(c['sleeve'] == 'core' for c in b.st['chases'].values()): break
        return b, n + 1
    b, n = run(); b0, n0 = run(dict(net_hold_cycle=False))
    check('A7a. V7 lowers the core in the bar in which another sleeve buys at the market: the core\'s sale is held for this cycle only (5 minutes at most) and goes out', abs(b.st['core']['btc'] - .99) < 1e-9 and n <= 62 and (b.st.get('net_held') or 0) >= 1, (n, b.st['core']['btc'], b.st.get('net_held')))
    check('A7b. off = stage 1: the hold compared the cycle each chase was born in, so the sale never goes out (an exit blocked)', n0 == 200 and b0.st['core']['btc'] == 1., (n0, b0.st['core']['btc'], b0.st.get('net_held')))


# ================================================================ A8. the readers of an id with no record (another copy, an orphan, a leftover); the restart
def a_readers():
    import sendpath as SP
    LB, sim, x, b = lone('core', enforce=dict(intent_ids='on')); b._twin_after = sim.t
    sim.advance(3 * 3600); chase0 = sim.t - 3 * 3600                         # the other copy's chase began three hours ago; its re-price child goes out now
    child = SP.make_cid('blco', sim.t, SP.key('core', 'd', 'buy'), 4); x._receive(sim.t, dict(cid=child, side='BUY', otype='Limit', qty=.001, price=round(sim.mid() * .98, 1), tif='GTC', exp=None, extra={}, stamp=sim.t))
    SC.step(b, sim); h = [z for z in b.st['halts'] if z['kind'] == 'twin']; t1 = h[0].get('last') or h[0].get('t') if h else None
    sim.advance(1200); c2 = SP.make_cid('blco', sim.t, SP.key('core', 'd', 'buy'), 5); x._receive(sim.t, dict(cid=c2, side='BUY', otype='Limit', qty=.001, price=round(sim.mid() * .97, 1), tif='GTC', exp=None, extra={}, stamp=sim.t)); SC.step(b, sim)
    h2 = [z for z in b.st['halts'] if z['kind'] == 'twin']
    check('A8a. another copy\'s re-price child sent three hours into its chase is read by its send time: a twin (its order is left alone) and it refreshes the entry block', len(h) == 1 and x.by_cid[child][0]['status'] == 'NEW' and h2 and float(h2[0].get('last') or 0) > float(t1), (h, h2))
    late = LB.LiveBot._cid_time(SP.make_cid('blco', chase0, 'i', 4)) <= b._twin_after + 120
    check('A8b. the mutant shows why: with the decision\'s time in that slot the same child reads as this copy\'s own old leftover (which would be cancelled)', late)
    # a fill sent in the last seconds of a run by a chase that began long before: booked at the start
    LB, sim, x, b = lone('core', btc=.1, enforce=dict(intent_ids='on')); home = b.home; b.st['saved_at'] = sim.t; b.save(); t = sim.t + 2
    cid = SP.make_cid('blco', t, SP.key('core', 'd', 'buy'), 3); x.orders_.append(dict(cid=cid, oid=77, side='BUY', type='Limit', status='FILLED', qty=.01, true=.01, filled=.01, quote=500., price=50000., tif='IOC', exp=None, t=t, reject=None, stop=None, fills=[])); x.by_cid[cid] = [x.orders_[-1]]; x.btc += .01; x.usd -= 500.
    sim.advance(600); b2 = SC.bot(LB, sim, x, home=home, cfg=dict(chase_max_hours=1.), enforce=dict(intent_ids='on')); b2.st['core']['btc'] = .1
    for _ in range(20): SC.step(b2, sim)
    check('A8c. an orphan fill of a chase that began long before the scan\'s window is booked: the id carries its send time', abs(b2._books_btc() - x.btc) < 1e-9 and cid in b2.st['orders'], (b2._books_btc(), x.btc))
    lo = SP.make_cid('blco', sim.t - 90000, 'z', 1); x._receive(sim.t, dict(cid=lo, side='BUY', otype='Limit', qty=.001, price=round(sim.mid() * .98, 1), tif='GTC', exp=None, extra={}, stamp=sim.t))
    for _ in range(80): SC.step(b2, sim)
    check('A8d. this account\'s own leftover from before the start is still handled as stale (cancelled), not as a twin', x.by_cid[lo][0]['status'] == 'CANCELLED' and not [z for z in b2.st['halts'] if z['kind'] == 'twin'], (x.by_cid[lo][0]['status'], b2.st['halts']))


def a_intents():
    # the core's real decision on a restart: the intent is derived again and its attempts are in the write-ahead record
    for mode in ('shadow', 'on'):
        out, b, x = SC.native('warn', enforce=dict(intent_ids=mode))
        O = [r for r in b.st['orders'].values() if r.get('intent')]; ids = {r['cid'] for r in O}; tab = {a[0]: k for k, v in b.st['intents'].items() for a in v['att']}
        LB = sys.modules['livebot']; b2 = SC.bot(LB, x.sim, x, home=b.home, cfg=dict(sleeves=dict(core=True, bid=True, swing=False, lab=False)), enforce=dict(intent_ids=mode))
        same = b2.st['intents'] == json.loads(json.dumps(b.st['intents'])) and b2._intent('core', 'buy') == b._intent('core', 'buy') is not None
        sh = b.st['intent_sh']; form = [bool(__import__('sendpath').parse_cid(c)) for c in ids]
        check(f'A9a ({mode}). every strategy order has its intent and its attempt number in the books that were written before it was sent; a restart reads the same table and derives the same intent; no clash, every id parses to its send time',
              len(O) >= 15 and all(tab.get(r['cid']) == r['intent'] for r in O) and same and sh['bad'] == 0 and sh['clash'] == 0 and (all(form) if mode == 'on' else not any(form)), (len(O), same, sh, form[:3]))
        if mode == 'on': check('A9b. the exchange received the intent ids, and the orders and their times are those of the current ids', json.loads(json.dumps(out)) == json.load(gzip.open(os.path.join(here, 'fixtures', 's2c_base.json.gz'), 'rt'))['modes']['warn'], None)
        hv = sorted({r['intent'] for r in O if r['sleeve'] == 'harvest' and r['side'] == 'buy'})
        if mode == 'shadow': check('A9c. the harvest\'s buys: one intent per lot of the ladder, its re-prices are attempts of it', len(hv) >= 2 and all(k.startswith('harvest|lot') for k in hv) and max(len(b.st['intents'][k]['att']) for k in hv if k in b.st['intents']) >= 2, hv)
    # check 10 of the gate: a second order of an intent whose first can still fill
    import pretrade as PT
    LB, sim, x, b = lone('lab', enforce=dict(gate='on', intent_ids='on', envelope='off', **{'gate.' + c: ('on' if c == 'dup_intent' else 'off') for c in PT.CHECKS})); b._new_chase('lab', 'buy', .01); SC.step(b, sim)
    k = next(iter(b.st['chases'])); b.st['chases'][k]['cid'] = None; n1 = len(sent(x, 'BUY')); SC.step(b, sim); n2 = len(sent(x, 'BUY')); d = (b.st['gate'].get('deny') or {})
    o = sent(x, 'BUY')[0]; x._fill(o, o['qty'], o['price']); SC.step(b, sim)
    check('A9d. check 10 (gate and intent_ids on): a chase that lost sight of its live order does not send a second one for the same intent (G_DUP_INTENT); a duplicate only the ids can see', n1 == n2 == 1 and d.get('G_DUP_INTENT', 0) >= 1, (n1, n2, d))
    LB, sim, x, b = lone('lab', enforce=dict(gate='shadow', envelope='off')); b._new_chase('lab', 'buy', .01); SC.step(b, sim); b.st['chases'][next(iter(b.st['chases']))]['cid'] = None; SC.step(b, sim)
    check('A9e. in shadow (the default) the same case is recorded (G_DUP_INTENT_would) and the order goes out as before', len(sent(x, 'BUY')) == 2 and (b.st['gate'].get('would') or {}).get('G_DUP_INTENT', 0) + sum(1 for r in blocks(b, 'G_DUP_INTENT_would')) >= 1, (len(sent(x, 'BUY')), b.st['gate'].get('would')))

    # which switch decides: a reason of checks 10 and 15 follows its own check and its own mechanism, whatever the switches of the other checks are
    def sends(own, key, own_m, key_m, safety_m):
        LB, sim, x, b = lone('lab', enforce=dict(gate='on', **dict(dict(intent_ids='off', envelope='off'), **{key: key_m}), **{'gate.' + c: 'off' for c in PT.CHECKS if c not in (own, 'safety')}, **{'gate.' + own: own_m, 'gate.safety': safety_m}))
        def lost(*a): raise RuntimeError('the context is lost')
        setattr(b, '_intent_ctx' if own == 'dup_intent' else '_env_ctx', lost); b._new_chase('lab', 'buy', .01); SC.step(b, sim); return len(sent(x, 'BUY'))
    M = ('off', 'shadow', 'on'); bad = [(own, a_, k_, s_, n_) for own, key in (('dup_intent', 'intent_ids'), ('envelope', 'envelope')) for a_ in M for k_ in M for s_ in M
                                        for n_ in [sends(own, key, a_, k_, s_)] if n_ != (0 if a_ == k_ == 'on' else 1)]
    check('A9f. a buy whose intent (check 10) or envelope (check 15) context is lost is held only when that check and its own mechanism are both on, whatever the switch of check 3 (safety) is: in shadow it goes out, '
          'and with both on it is held also while gate.safety is off (27 mixtures of the three switches for each)', not bad, bad)


# ================================================================ B. off-, shadow- and default-equivalence with the code before this batch
def b_equiv():
    F = json.load(gzip.open(os.path.join(here, 'fixtures', 's2c_base.json.gz'), 'rt', encoding='utf-8'))['modes']; bad = []; n = 0
    # (the share of the key's points that lookups may use at its top, 150 a minute: at the default's 66 the lookups of two unanswered orders at once are spread over more steps,
    # which moves the time a fill is booked; tests/test_v011_s2c_fix.py, points)
    sets = [('off', ALL_OFF, SAFE_OFF), ('default', None, None), ('all on', dict(lookup_before_resend='on', intent_ids='on', order_fsm='shadow', envelope='on', sleeve_ctl='on', harm='shadow'), None)]
    for hm in ('warn', 'entry', 'stop'):
        for nm, en, sf in sets:
            for flt in (False, True):
                r, b, x = SC.native(hm, enforce=en, safety=sf, faults=flt, cfg=None if nm == 'off' else dict(params={'send.lookup_points': 150.})); n += 1; f = F[('faults:' if flt else '') + hm]; r = json.loads(json.dumps(r)); d = [k for k in f if r[k] != f[k]]
                if d: bad.append((hm, nm, flt, d, [(a, c) for a, c in zip(f[d[0]], r[d[0]]) if a != c][:2] if isinstance(f[d[0]], list) else (f[d[0]], r[d[0]])))
                if nm == 'off' and any(k in b.st for k in ('intents', 'intent_sh', 'fsm', 'lookup_wait', 'ctl', 'harm', 'journal_q')): bad.append((hm, nm, 'left records', [k for k in ('intents', 'fsm', 'ctl', 'harm') if k in b.st]))
    check(f'B1. the executor\'s own sleeves over six decisions (the core up and down, a harvest ladder with its lots, a range buy, a stale plan, a price pause, a balance mismatch), without faults and with lost answers: '
          f'every order and every cancel with its time, the journal, the books, the halts and the pauses are those recorded on the code before this batch, with the batch off, at its defaults and with every value it allows on (the lookups\' share of the points at 150), under halt_mode warn, entry and stop ({n} runs)', not bad and n == 18, bad[:3])


# ================================================================ C. M9
NOW = 1.8e9
def prop(_r='ai_authority', target=.9, age=10, **k): return dict(dict(route=_r, target=target, as_of=NOW - age, max_age_s=100., ok=True), **k)
def appr(route='ai_authority', d=1., days=5., state='ok'): return {route: dict(expires=NOW + days * 86400, delta_lots=d, state=state, src='approval')}
def ctx(**k): return dict(dict(now=NOW, lot=.05, constraints={}, hard_max=1., manifest_ok=True, turn_max=1.), **k)


def c_pure():
    import envelope as EV
    D = lambda v, p, a, c: EV.decide(v, p, a, c)
    check('C1a. no proposal: T is V7ns itself, bit for bit; no V7 target: none is sent', all(D(v, [], {}, ctx()) == (v, [], []) for v in (0., .1, 1 / 3, .55, 1.)) and D(None, [prop()], appr(), ctx())[0] is None)
    check('C1b. an unapproved route falls back to F, above V7ns and below it', D(.5, [prop(target=.9)], {}, ctx())[0] == .5 and D(.5, [prop(target=.2)], {}, ctx())[0] == .5 and D(.5, [prop()], {}, ctx())[2] == [('ai_authority', 'no_approval')])
    check('C1c. an approved route with a deviation of one lot is cut to V7ns +- one lot, whatever its own size', abs(D(.5, [prop(target=.9)], appr(), ctx())[0] - .55) < 1e-12 and abs(D(.5, [prop(target=.1)], appr(), ctx())[0] - .45) < 1e-12 and abs(D(.5, [prop(target=.52)], appr(), ctx())[0] - .52) < 1e-12)
    why = {n: D(.5, [prop(**dict(dict(target=.52), **pk))], a, ctx(**ck)) for n, pk, a, ck in (('expired', {}, appr(days=-1), {}), ('revoked', {}, appr(state='revoked'), {}), ('stale', dict(age=101), appr(), {}), ('stale2', dict(ok=False), appr(), {}), ('stale3', dict(as_of=None), appr(), {}),
              ('manifest', {}, appr(), dict(manifest_ok=False)), ('harm', {}, appr(), dict(harmed={'ai_authority'})), ('loss_budget', {}, appr(), dict(spent={'ai_authority'})), ('throttle', {}, appr(), dict(turned=dict(ai_authority=1.2))), ('bad_target', dict(target=float('nan')), appr(), {}))}
    check('C1d. each of the six conditions alone returns it to V7ns: an approval that expired or was revoked, a stale, incomplete or undated input, a manifest that is not approved, a harm alarm, a spent loss budget, the throttle, a target that is no number',
          all(v[0] == .5 and v[1] == [] for v in why.values()) and [v[2][0][1] for v in why.values()] == ['expired', 'revoked', 'stale', 'stale', 'stale', 'manifest', 'harm', 'loss_budget', 'throttle', 'bad_target'], why)
    check('C1e. an active reduce-only constraint is kept: with no approvals T = F, never V7ns above it; an approved route cannot pass it either', D(.5, [], {}, ctx(constraints=dict(hold=.3)))[0] == .3 and D(.5, [prop()], {}, ctx(constraints=dict(hold=.3)))[0] == .3 and D(.5, [prop(target=.55)], appr(), ctx(constraints=dict(hold=.3)))[0] == .3)
    # a route below V7ns whose approval ends: the target comes back by one lot a day at most
    st = None; T = []; A = appr(d=None, days=.5)
    for d in range(9):
        r = EV.evaluate(.5, [prop(target=.2, as_of=NOW + d * 86400)], A, ctx(now=NOW + d * 86400, prev=st)); st = r['state']; T.append(round(r['target'], 6))
    check('C1f. an approval of a route under V7ns that expires: the target steps up by at most one lot a day until it is F; of a route above V7ns: F at the next bar', T == [.2, .25, .3, .35, .4, .45, .5, .5, .5] and EV.evaluate(.5, [prop(target=.8, as_of=NOW + 86400)], appr(d=None, days=.5), ctx(now=NOW + 86400, prev=dict(T=.8, F=.5, route='ai_authority')))['target'] == .5, T)
    g = EV.evaluate(.5, [prop(target=.2)], {}, ctx(prev=dict(T=.2, F=.5, route='ai_authority'))); v0 = EV.evaluate(0., [prop(target=0.)], {}, ctx(prev=g['state'])); v1 = EV.evaluate(.75, [prop(target=.2)], {}, ctx(prev=g['state']))
    check('C1g. during that step V7ns\'s own moves pass: down to 0 at once, up by its own 25 points; the owner\'s approval of the step, or the route ending by itself, ends it at once',
          v0['target'] == 0. and abs(v1['target'] - (.75 - .25)) < 1e-9 and EV.evaluate(.5, [prop(target=.2)], {}, ctx(prev=g['state'], step_ok=True))['target'] == .5 and EV.evaluate(.5, [], {}, ctx(prev=g['state']))['target'] == .5, (v0['target'], v1['target']))
    R = random.Random(5); bad = []; st = None
    for _ in range(20000):
        v = R.choice([0., .25, .5, .75, 1., R.random()]); K = {} if R.random() < .6 else dict(a=R.random()); ps = [prop(R.choice(list(EV.ROUTES)), R.uniform(-.5, 1.5), age=R.choice([5, 500])) for _ in range(R.randint(0, 3))]; A = {}
        for q in EV.ROUTES:
            if R.random() < .5: A.update(appr(q, R.choice([None, 0., 1., 3.]), R.choice([-1, 5])))
        c = ctx(constraints=K, prev=st if R.random() < .7 else None, manifest_ok=R.random() < .9); r = EV.evaluate(v, ps, A, c); st = r['state']; F = min([v] + list(K.values())); hi = F
        for q in ps:
            a = A.get(q['route'])
            if a and a['expires'] > NOW: hi = max(hi, min(max(q['target'], 0.) if a['delta_lots'] is None else min(max(q['target'], v - a['delta_lots'] * .05), v + a['delta_lots'] * .05), 1., *K.values()) if K else min(max(q['target'], 0.) if a['delta_lots'] is None else min(max(q['target'], v - a['delta_lots'] * .05), v + a['delta_lots'] * .05), 1.))
        if r['target'] > max(F, hi) + 1e-9 or r['target'] < -1e-12 or (K and r['target'] > min(K.values()) + 1e-9): bad.append((v, K, ps, r['target'], F, hi))
    check('C1h. property, 20,000 random cases: the target is never above max(F, an approved route\'s target within its deviation), never above an active constraint, never negative', not bad, bad[:2])
    rec = [dict(kind='route_approve', by='user', route='ai_authority', t=NOW - 9, expires=NOW + 9, limits=dict(acct='main', delta_lots=1.), id='a1'), dict(kind='route_approve', by='authority', route='one_real', t=NOW - 9, expires=NOW + 9, limits=dict(acct='main', delta_lots=9.)),
           dict(kind='route_approve', by='user', route='swing', t=NOW - 9, expires=NOW + 9, limits=dict(acct='main', delta_lots=1.)), dict(kind='route_approve', by='user', route='swing', t=NOW - 5, expires=None, limits=dict(acct='main', revoke=True)), dict(kind='route_approve', by='user', route='lab_rule', t=NOW - 5, expires=None, limits=dict(acct='main', delta_lots=1.))]
    ren = dict(deadline=NOW + 86400, listed=[dict(route='harvest_real:main', kind='harvest_real', acct='main'), dict(route='swing', kind='swing', acct='main')]); A = EV.approvals_of(rec, ren, NOW, 'main'); A2 = EV.approvals_of(rec, ren, NOW + 2 * 86400, 'main')
    check('C1i. the approvals: only a record of the owner counts (one written by the authority is none), a revocation is read, a record without an expiry is no standing approval, a route from before V0.11 stands on the renewal list until its deadline',
          {k: v['state'] for k, v in A.items()} == dict(ai_authority='ok', swing='revoked', lab_rule='expired', harvest_real='ok') and A2['harvest_real']['state'] == 'expired' and 'one_real' not in A and EV.approvals_of(rec, ren, NOW, 'b') == {}, A)


_E = {}
def engine():
    """the engine in a throwaway folder (once for this file)"""
    if 'E' in _E: return _E['E']
    from eng993 import make_home, import_engine
    h = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False))); E = import_engine(h); E.tg = lambda *a, **k: _E.setdefault('tg', []).append(a[0] if a else ''); _E['E'] = E; return E


def plan_rig(name='main', oc=None, days=(.5, .5), d=None):
    """the engine's own plan builder (live_plan_one) with the frozen twin's daily targets given, and a real-money executor on the fake exchange"""
    import numpy as np, pandas as pd
    E = engine(); LB, sim, x = SC.world(6, flat=True, btc=.01, usd=500., p0=50000.); sim.t = time.time(); sim.t0 = sim.t - 100; x.last_t = sim.t
    b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False))); b.name = name; b.st['core']['btc'] = .01; b.st['started_at'] = sim.t - 86400 * 40; b.st['start_equity'] = 1000.; SC.step(b, sim)
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min') - pd.Timedelta(minutes=1), periods=3 * 1440, freq='1min'); c = np.full(len(ix), 50000.); M = pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.), index=ix)
    T = dict(v=list(days)); D0 = [time.strftime('%Y-%m-%d', time.gmtime(time.time() - 86400 * k)) for k in (1, 0)]
    def stub(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
        return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=pd.DataFrame(dict(target=T['v']), index=pd.to_datetime(D0).tz_localize('UTC')), cash=500., btc=.01, bid_btc=0., short_btc=0., short_entry=None, gate=True,
                    L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
    E.decide_rt = stub; E.harvest_inputs = lambda pr: None; pr = dict(day=D0[1], onchain=dict(oc or {}), d=d); E.ACCTS.clear(); E.ACCTS[name] = b; E.LVB = b; E.OCHM.update(H=None, alert_day=None, rel={})
    def plan(parts=None): E.live_plan_one(b, M, pr, dict(b5=M), None, 50000., int(ix[-1].timestamp()), labt=[], extra=dict(cycle_id='c', parts=dict(parts or dict(dq='ok', risk='ok', state='ok')))); return b.plan
    return E, b, sim, x, plan, T, D0


def mode(E, k, v): E.conf.setdefault('enforce', {})[k] = v


def c_plan():
    E, b, sim, x, plan, T, D0 = plan_rig(); E.ENVM['S'] = {}; sv = (E.AIB.real_target, E.AUTH.champion_target, E.one_route); keep = lambda p: {k: v for k, v in p.items() if k not in ('envelope',)}
    strip = lambda p: json.dumps({k: v for k, v in p['twin'].items()}, sort_keys=True, default=str)
    try:
        out = {}
        for m in ('off', 'shadow', 'on'):
            mode(E, 'envelope', m); seq = []
            for v in ([.5, .5], [.5, .25], [.25, 0.], [0., .75], [.75, 1.], [1., 1 / 3]): T['v'] = v; seq.append(strip(plan()))
            out[m] = seq; has = 'envelope' in b.plan
            if m == 'off': noenv = not has
        check('C2a. with no override the plan of the core is the same in off, shadow and on, bit for bit (target, decision id, every field of the twin), and off publishes no envelope at all', out['off'] == out['shadow'] == out['on'] and noenv and b.plan['envelope']['target'] == 1 / 3, [k for k in out if out[k] != out['off']])
        # every change of V7ns's daily target from 2014 to 2025-12-08 (the frozen engine's own, tests/fixtures/v7ns_daily_2014_2025.json.gz), through the plan builder
        rows = [r for r in json.load(gzip.open(os.path.join(here, 'fixtures', 'v7ns_daily_2014_2025.json.gz'), 'rt'))['rows'] if r[0] <= '2025-12-08']; ch = [(float(a[2]), float(b_[2])) for a, b_ in zip(rows, rows[1:]) if a[2] != b_[2]]; diff = 0
        for v in ch:
            T['v'] = list(v); mode(E, 'envelope', 'off'); p0 = strip(plan()); mode(E, 'envelope', 'on'); p1 = plan(); diff += strip(p1) != p0 or p1['envelope']['target'] != v[1]
        check(f'C2l. each of the {len(ch)} changes of V7ns\'s daily target from {rows[0][0]} to {rows[-1][0]}: the plan through the envelope (on, overrides off) equals the plan without it, bit for bit', diff == 0 and len(ch) >= 150, (diff, len(ch)))
        sv0 = E.STARTED; E.STARTED = time.time(); w = {}; E.conf.setdefault('engine_safety', {})
        Ew, bw, _, _, planw, _, _ = plan_rig(oc=dict(on=True, source='frozen', mode='reduced', need_check=True, why='mock: not checked yet'))
        for m in ('off', 'shadow', 'on'): mode(E, 'envelope', m); w[m] = dict(planw())
        E.STARTED = sv0; ev = w['on'].pop('envelope'); w['shadow'].pop('envelope')
        check('C2m. the start wait (no on-chain data yet): no V7 decision, so no core target from the envelope either; the rest of the plan is the same in every mode', 'twin' not in w['off'] and w['off'].get('waiting') and json.dumps(w['off'], default=str) == json.dumps(w['shadow'], default=str) == json.dumps(w['on'], default=str) and ev['target'] is None, (list(w['off']), ev.get('target')))
        E, b, sim, x, plan, T, D0 = plan_rig(); E.ENVM['S'] = {}
        # the on-chain hold: the reduced target is never what the envelope starts from
        E.wjson(E.OCH_PATH(), {'main': dict(target=.5, day=D0[0], t=round(time.time() - 86400))}); E2, b2, sim2, x2, plan2, T2, _ = plan_rig(oc=dict(on=True, source='live', mode='reduced', age_days=3.2, why='mock: 3.2 days old'), days=(.5, 0.)); r = {}
        for m in ('off', 'shadow', 'on'): mode(E, 'envelope', m); E.OCHM.update(H=None, alert_day=None, rel={}); p = plan2(); r[m] = (strip(p), (p.get('envelope') or {}).get('F'))
        check('C2b. stale on-chain data: V7ns is the target after the hold (50%, not the reduced 0%), through the envelope as without it', r['off'][0] == r['shadow'][0] == r['on'][0] and r['on'][1] == .5 and p['twin']['core_target'] == .5 and p['twin']['onchain_hold']['held'], r['on'])
        os.remove(E.OCH_PATH()); open(E.OCH_PATH(), 'w').write('{'); E.OCHM.update(H=None, alert_day=None, rel={}); b2.st['core']['day'] = D0[0]; p = plan2()
        check('C2c. the held target cannot be read: V7 gives no target, the envelope sends none (the core keeps its own)', p['twin']['core_target'] is None and p['envelope']['target'] is None and ['v7ns', 'no_target'] in p['envelope']['codes'], (p['twin']['core_target'], p['envelope']['codes'])); os.remove(E.OCH_PATH())
        # V8's conservative scale: a reduce-only constraint the executor applies after the plan. The envelope neither drops it (V7ns whole) nor puts it in twice
        import numpy as np, pandas as pd
        dd = pd.DataFrame(dict(close=50000. * np.exp(np.cumsum([.06, -.06] * 20))), index=pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('D') - pd.Timedelta(days=1), periods=40, freq='1D')); w = {}; rt0 = E.AIB.real_target
        for m in ('off', 'shadow', 'on'):
            _, b, sim, x, plan, T, D0 = plan_rig(d=dd); E.ENVM['S'] = {}; b.st['core_mode'] = 'conservative'; mode(E, 'envelope', m)
            if m == 'on': E.AIB.st.update(decisions=[dict(id='d1', t=time.time() - 60, exposure=.9, harvest=False)]); E.AIB.real_target = lambda base=None: dict(target=.9, decision='d1', harvest=False, raw=.9, clamped=False)      # an override nobody approved, too
            p = plan(); SC.step(b, sim, plan=lambda: p); sc = p['twin']['cons_scale']; w[m] = (p['twin']['core_target'], sc, round(sum(c['want'] for c in b.st['chases'].values() if c['sleeve'] == 'core' and c['side'] == 'sell'), 6), (p.get('envelope') or {}).get('later'))
        E.AIB.real_target = rt0; want = round(.5 * w['off'][1] * 1000. / 50000., 6)      # the BTC the core is to hold: V7ns 50% x the scale of a 1,000 USD account at 50,000
        check('C2n. V8\'s conservative scale is in force (0.34 of V7ns after a month of 6% days) and nothing is approved: the core goes to V7ns times the scale, in off, shadow and on alike: never V7ns above it, never the scale twice, never the unapproved override; the plan records it',
              w['off'][1] < .5 and all(v[0] == .5 and v[1] == w['off'][1] and abs(v[2] - want) < 5e-6 for v in w.values()) and w['on'][3] == dict(cons_scale=w['on'][1]), (w, want))
        E3, b, sim, x, plan, T, D0 = plan_rig(); E.ENVM['S'] = {}
        E.AIB.st.update(decisions=[dict(id='d1', t=time.time() - 60, exposure=.9, harvest=False)]); E.AIB.real_target = lambda base=None: dict(target=.9, decision='d1', harvest=False, raw=.9, clamped=False)
        mode(E, 'envelope', 'off'); p0 = strip(plan()); mode(E, 'envelope', 'shadow'); p1 = plan()
        check('C2d. the AI brain drives the core with no approval: shadow records that the envelope would send V7ns (no_approval) and changes nothing', strip(p1) == p0 and p1['twin']['core_target'] == .9 and p1['envelope']['target'] == .5 and p1['envelope']['applied'] is False and ['ai_authority', 'no_approval'] in p1['envelope']['codes'], p1['envelope'])
        mode(E, 'envelope', 'on'); p2 = plan()
        check('C2e. on: the plan carries V7ns with V7\'s own decision id, and no longer says the AI decided', p2['twin']['core_target'] == .5 and p2['twin']['decision_day'] == D0[1] and 'ai' not in p2['twin'] and p2['twin'].get('ai_refused'), (p2['twin']['core_target'], p2['twin']['decision_day']))
        r = E.route_approval('ai_authority', 'main', 'test'); p3 = plan(); lot = p3['envelope']['lot']
        check('C2f. after the owner\'s approval (a T4 record with a deviation of one lot and an expiry of 30 days) the AI moves the core, by one lot at most', r['ok'] and p3['envelope']['accepted'] == ['ai_authority'] and abs(p3['twin']['core_target'] - (.5 + lot)) < 1e-9 and p3['twin']['ai'] is True and 29 < (r['expires'] - time.time()) / 86400 < 31, (p3['twin']['core_target'], lot))
        q = plan(dict(dq='failed', risk='ok', state='ok')); check('C2g. a failed data-quality part of the plan is an incomplete input: V7ns', q['twin']['core_target'] == .5 and ['ai_authority', 'stale'] in q['envelope']['codes'], q['envelope']['codes'])
        E.AIB.st['decisions'][-1]['t'] = time.time() - 30 * 86400; q = plan(); E.AIB.st['decisions'][-1]['t'] = time.time(); check('C2h. a decision of the brain older than its own limit: V7ns', q['twin']['core_target'] == .5, q['envelope']['codes'])
        # inside a decision day: the approval ends, the core follows within one bar
        E.AIB.real_target = lambda base=None: None; E.one_route = lambda t: dict(target=.52, v7=t, stake=.1); E.CNB['t'] = time.time(); E.route_approval('one_real', 'main', 'test'); a = plan(); SC.step(b, sim, plan=lambda: a); t1 = b.st['core']['target']
        E.route_approval('one_real', 'main', 'test', revoke=True); c = plan(); SC.step(b, sim, plan=lambda: c); t2 = b.st['core']['target']
        check('C2i. a route above V7ns whose approval ends in the middle of a decision day: the next bar\'s plan has a new decision id, and the core takes V7ns within that bar', .5 < t1 <= .52 and t2 == .5 and c['twin']['decision_day'].startswith(D0[1] + '~e') and c['twin']['decision_day'] != a['twin']['decision_day'], (t1, t2, a['twin']['decision_day'], c['twin']['decision_day']))
        # an approved route held the core five lots under V7ns and its approval ends: one lot a day, or at once by the owner's approval of the step (a click, then 24 hours)
        import consent as CN
        E.ENVM['S'] = {}; E.conf['params'] = {'envelope.delta_lots': 5.}; E.one_route = lambda t: dict(target=.1, v7=t, stake=.1); E.CNB['t'] = time.time(); E.route_approval('one_real', 'main', 'test'); E.conf.pop('params'); u0 = plan(); E.route_approval('one_real', 'main', 'test', revoke=True); u1 = plan(); lt = u1['envelope']['lot']; gd = E.gov_delay_on; E.gov_delay_on = lambda: True
        q0 = E.env_route_set(dict(route='envelope_step')); q1 = E.env_route_set(dict(route='envelope_step', confirm=CN.CLICK)); u2 = plan()
        with E.GOV_LK: G = E._gov_load(); G['pending']['route:envelope_step:main']['at'] = 0; E._gov_save(G)
        E.gov_tick(); u3 = plan(); E.gov_delay_on = gd; E.one_route = lambda t: dict(target=.52, v7=t, stake=.1); tt = [round(u['twin']['core_target'], 6) for u in (u0, u1, u2, u3)]
        check('C2o. an approved route holds the core five lots under V7ns and its approval ends: the plan goes up one lot today, not five; the owner\'s approval of the whole step waits its 24 hours, and then the plan is V7ns at once', tt == [round(.5 - 5 * lt, 6), round(.5 - 4 * lt, 6), round(.5 - 4 * lt, 6), .5] and ['envelope', 'step'] in u1['envelope']['codes'] and not q0['ok'] and q0.get('need_confirm') and q1.get('pending') and E.env_view('main')['plan']['gap'] == 0., (tt, lt, q0, q1))
        E.env_state()['main'] = 'broken'; e = plan(); check('C2j. doubt (its own record is damaged): V7ns, with the error on record', e['twin']['core_target'] == .5 and e['envelope'].get('error') is True, (e['twin']['core_target'], e['envelope'].get('error'))); E.ENVM['S'] = {}
        # T5: a route the owner demoted falls back in shadow too, until a new approval
        mode(E, 'envelope', 'shadow'); E.route_approval('one_real', 'main', 'test'); b.st['harm'] = dict(s={}, cards={}, pages=[], demoted=dict(one_real=dict(t=1))); d = plan(); E.route_approval('one_real', 'main', 'test'); d2 = plan()
        check('C2k. a route demoted for harm (the owner accepted the proposal) falls back to V7ns although it is approved and the envelope is in shadow; a new approval ends that', d['twin']['core_target'] == .5 and ['one_real', 'harm'] in d['envelope']['codes'] and d2['twin']['core_target'] == .52 and not b.st['harm']['demoted'], (d['twin']['core_target'], d2['twin']['core_target']))
    finally: E.AIB.real_target, E.AUTH.champion_target, E.one_route = sv; E.conf['enforce'].pop('envelope', None); E.ENVM['S'] = {}


def c_gate():
    import pretrade as PT
    ON = dict(gate='on', envelope='on', **{'gate.' + c: ('on' if c == 'envelope' else 'off') for c in PT.CHECKS})
    def go(env, en=ON, target=.5, sleeve='core', side='up'):
        LB, sim, x = SC.world(6, flat=True, btc=.004, usd=800.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)), enforce=en); b.st['core']['btc'] = .004
        pl = dict(twin=SC.twin(target, 'd1', sim), **({'envelope': env} if env else {}))
        for _ in range(3): SC.step(b, sim, plan=pl)
        return b, x
    E = lambda t, codes=(), sl=None: dict(v=1, mode='on', t=1, target=t, F=t, v7=t, accepted=[], codes=[list(c) for c in codes], sleeves=sl or {})
    b, x = go(None); b1, x1 = go(E(.5)); b2, x2 = go(E(.1, [('ai_authority', 'no_approval')])); b3, x3 = go(None, target=0.)
    den = lambda b: (b.st['gate'].get('deny') or {})
    check('C3a. check 15 on: a core buy whose plan carries no decision of the envelope is refused (G_ENVELOPE), one inside the envelope\'s target goes out, one beyond it because its route has no approval is refused (G_NO_APPROVAL)',
          not sent(x) and den(b).get('G_ENVELOPE') and len(sent(x1, 'BUY')) == 1 and not den(b1) and not sent(x2) and den(b2).get('G_NO_APPROVAL'), (den(b), den(b1), den(b2)))
    check('C3b. an exit is never asked: V7 goes to 0% under a plan with no envelope and the core sells', len(sent(x3, 'SELL')) >= 1 and not den(b3), den(b3))
    c = dict(now=0., na={k: 'x' for k in PT.CHECKS if k != 'envelope'}, books={}, orders=[], lim=dict(base_min=.0001, quote_min=10., lot=1e-8), px=50000., env=dict(route=dict(ok=False, why='expired')), enabled=dict(harvest=True))
    o = dict(sleeve='harvest', side='buy', qty=.001, price=50000., otype='Limit'); v = PT.check(o, c); v2 = PT.check(o, dict(c, env=dict(route=dict(ok=True)))); v3 = PT.check(dict(o, sleeve='bid'), dict(c, env=dict(mode='on')))
    check('C3c. a sleeve\'s buy without an approval in force is G_NO_APPROVAL; with one it passes; the range buy is V7\'s own track and needs none', v['code'] == 'G_NO_APPROVAL' and v2['code'] is None and v3['code'] is None, (v['codes'], v2['codes'], v3['codes']))
    def mid(env, before=None):          # the core's decision of the day was taken before the envelope existed (an upgrade, or the owner turned it on at noon)
        LB, sim, x = SC.world(6, flat=True, btc=0., usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)), enforce=ON); b.st['core'].update(btc=0., target=.5, day='d1', pending=True); b.st['core'].pop('env_t', None)
        for _ in range(3): SC.step(b, sim, plan=dict(twin=SC.twin(.5, 'd1', sim), envelope=env))
        return b, x
    b5, x5 = mid(E(.5)); b6, x6 = mid(E(.1, [('ai_authority', 'no_approval')]))
    check('C3e. a decision of the day that was taken before the envelope: its buy goes by the envelope\'s target for that same day: inside it goes out, beyond it is refused', len(sent(x5, 'BUY')) == 1 and not den(b5) and not sent(x6) and den(b6).get('G_NO_APPROVAL'), (den(b5), den(b6), len(sent(x5)), len(sent(x6))))
    b4, x4 = go(E(.1, [('ai_authority', 'no_approval')]), en=None); check('C3d. at the defaults (shadow) the same buy goes out and G_NO_APPROVAL_would is on record', len(sent(x4, 'BUY')) == 1 and len(blocks(b4, 'G_NO_APPROVAL_would')) == 1, [r['code'] for r in blocks(b4)])


def c_routes():
    import consent as CN
    E, b, sim, x, plan, T, D0 = plan_rig(); sv = E.gov_delay_on; E.gov_delay_on = lambda: True; C = CN.CLICK
    try:
        b.st['harvest'] = dict(b._hv(), mode='real', budget=100., real=dict(cash=100., lots=[], seq=0)); E.wjson(f'{E.HOME}/state/renewals.json', dict(deadline=time.time() + 86400, listed=[], excluded=[]))
        open(os.path.join(E.HOME, 'state', 'approvals.jsonl'), 'w').close(); v = E.env_view('main'); p = plan()['envelope']
        check('C4a. the harvest in real money with no approval on record: named on the page and in the plan (no_approval); its sells and lots are not touched', v['need'] == ['harvest_real'] and p['sleeves']['harvest']['why'] == 'no_approval', (v['need'], p['sleeves']))
        r0 = E.env_route_set(dict(route='harvest_real')); r1 = E.env_route_set(dict(route='harvest_real', confirm=C)); g = E._gov_load()['pending'].get('route:harvest_real:main'); bad = E.env_route_set(dict(route='core', confirm=C))
        check('C4b. an approval needs the owner\'s click, and a new one waits the 24-hour governance; an unknown route is refused', not r0['ok'] and r0.get('need_confirm') and r1.get('pending') and g and 23.9 < (g['at'] - time.time()) / 3600 <= 24.01 and not bad['ok'], (r0, r1))
        with E.GOV_LK: G = E._gov_load(); G['pending']['route:harvest_real:main']['at'] = 0; E._gov_save(G)
        E.gov_tick(); A = E.env_approvals('main'); r2 = E.env_route_set(dict(route='harvest_real', confirm=C)); q = plan()['envelope']['sleeves']['harvest']
        check('C4c. when it comes due the record is written (by the owner, one lot, 30 days) and the route is in force; renewing one in force is at once', A['harvest_real']['state'] == 'ok' and A['harvest_real']['delta_lots'] == 1. and r2.get('renewed') and q['ok'] is True, (A, r2))
        r3 = E.env_route_set(dict(route='harvest_real', revoke=True)); check('C4d. ending an approval is at once', r3['ok'] and E.env_approvals('main')['harvest_real']['state'] == 'revoked', r3)
        r4 = E.env_route_set(dict(route='one_real', confirm=C)); w1 = 'route:one_real:main' in E._gov_load()['pending']; E.env_route_set(dict(route='one_real', revoke=True)); w2 = 'route:one_real:main' in E._gov_load()['pending']; E.env_route_set(dict(route='champion', confirm=C)); b.st['harm'] = dict(s={}, cards={'core:champion': dict(stream='core:champion', route='champion', state='waiting', he='x', id='h')}, pages=[], demoted={}); r5 = E.sleeve_set('harm', dict(stream='core:champion', accept=True, confirm=C))
        with E.GOV_LK:
            G = E._gov_load(); w3 = sorted(G['pending'])
            for g_ in G['pending'].values(): g_['at'] = 0
            E._gov_save(G)
        E.gov_tick(); A = E.env_approvals('main'); check('C4h. the owner\'s last word counts: an approval that still waits its 24 hours is cancelled when he ends that approval, or accepts that route\'s demotion', r4.get('pending') and w1 and not w2 and r5['ok'] and not w3 and A['one_real']['state'] == 'revoked' and 'champion' not in A and 'champion' in b.st['harm']['demoted'], (r4, w1, w2, w3, r5, A)); b.st.pop('harm')
        import auditlog as ALG
        n0 = len(ALG.approvals(E.HOME, 999)); f = ALG.record_approval(E.HOME, 'route_approve', route='ai_authority', limits=dict(acct='main', delta_lots=5.), expires=time.time() + 9e5, by='authority')
        check('C4e. a component other than the owner\'s page cannot write an approval', not f['ok'] and len(ALG.approvals(E.HOME, 999)) == n0 and 'ai_authority' not in E.env_approvals('main'), f)
        k = 'harvest_real:main'; E.route_gov_approval(k, {}); g_ = E.env_approvals('main')['harvest_real']['state']; b.cfg['lab_rules'] = ['r1']; E.route_clicked(b, 'risk', dict(lab_rules=['r1']), dict(ok=True), ['r1']); l0 = E.env_approvals('main').get('lab_rule'); E.route_clicked(b, 'risk', dict(lab_rules=['r1']), dict(ok=True), []); E.route_clicked(b, 'swing', dict(on=True), dict(ok=False)); s0 = E.env_approvals('main').get('swing'); E.route_clicked(b, 'swing', dict(on=True), dict(ok=True)); A = E.env_approvals('main'); b.cfg['lab_rules'] = []
        check('C4f. a governance request that turned a real-money route on writes that route\'s approval, and so does a click that turns one on at once (a new rule of the lab, the swing); a refused one, or a form saved again with the same rules, writes none', g_ == 'ok' and l0 is None and s0 is None and A['lab_rule']['state'] == 'ok' and A['swing']['state'] == 'ok', (g_, l0, s0, A))
        s = E.trail_view(); check('C4g. the page\'s answer carries the send path, the envelope, the inventory and the monitors of every account', s['sendpath']['main']['lookup'] == 'on' and s['envelope']['main']['routes'] and len(s['sleeves']['main']['inventory']) == 8 and 'harm' in s['sleeves']['main'], list(s))
    finally: E.gov_delay_on = sv


# ================================================================ D. T1
def ticket(kind='sleeve_restart'):
    """the one-time ticket of a critical action, as the page's window gives it, without its two seconds of waiting"""
    import consent as CN
    CN.CFG['min_wait_s'] = 0.; return CN.ticket(kind, {})['ticket']


def d_iso():
    def run(en, sf=None):
        LB, sim, x = SC.world(8, flat=True, btc=.004, usd=800.); b = SC.bot(LB, sim, x, safety=sf, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=.02), enforce=en); b.st['core']['btc'] = .004; SC.ladder(b, sim); b._harvest = lambda q: (_ for _ in ()).throw(RuntimeError('mock: the harvest is broken'))
        tr = []
        for k, tg in enumerate((.5, .25, .75, 0.)):
            for _ in range(20): SC.step(b, sim, plan=dict(twin=SC.twin(tg, f'd{k}', sim), harvest=dict(SC.HV_PLAN)))
            eq = b.eq_used(b.last_quote); tr.append(abs(b.st['core']['btc'] * sim.mid() - tg * eq) / (.00026 * sim.mid()))
        return b, x, tr
    b, x, tr = run(None); c = b.st['ctl']['sl']
    check('D1a. a harvest that raises on every step: only its own controller moves (to REDUCING, after 3 in 10 minutes), the core follows V7ns through four decisions within one lot, and no other sleeve is touched',
          c['harvest']['state'] == 'REDUCING' and c['harvest']['n_exc'] >= 60 and list(c) == ['harvest'] and max(tr) <= 1.01 and len(blocks(b, 'sleeve_reducing_would')) >= 1, (tr, {k: v['state'] for k, v in c.items()}))
    b0, x0, tr0 = run(ALL_OFF, SAFE_OFF); check('D1b. the orders are those of the batch switched off (shadow: a record)', [(o['side'], o['qty'], o['price']) for o in x.orders_] == [(o['side'], o['qty'], o['price']) for o in x0.orders_] and 'ctl' not in b0.st)
    # on: the reduced sleeve takes no new entry, its exits go on; it comes back by itself, twice a day at most
    LB, sim, x, b = lone('lab', enforce=dict(sleeve_ctl='on'))
    for _ in range(3): b._ctl_exc('lab', RuntimeError('x'))
    b._new_chase('lab', 'buy', .01); SC.step(b, sim); n1 = len(sent(x, 'BUY')); b.st['chases'].clear(); b._new_chase('lab', 'sell', .01, urgent=True); SC.step(b, sim); n2 = len(sent(x, 'SELL')); n3 = (b.st['ctl']['sl']['lab']['state'])
    for _ in range(95): SC.step(b, sim)
    st1 = b.st['ctl']['sl']['lab']['state']; b._core_boom = [b._ctl_exc('core', RuntimeError('y')) for _ in range(9)]
    check('D1c. on: the sleeve\'s new buy is held (sleeve_ctl) while its sale goes out; after 15 minutes without a fault it is active again; the core\'s own faults are counted and never stop it',
          n1 == 0 and n2 == 1 and n3 == 'REDUCING' and st1 == 'ACTIVE' and b.st['ctl']['sl']['core']['state'] == 'ACTIVE' and b.st['ctl']['sl']['core']['n_exc'] == 9 and len(blocks(b, 'sleeve_ctl')) == 1, (n1, n2, n3, st1))


    LB, sim, x, b = lone('lab')
    for _ in range(3): b._ctl_exc('lab', RuntimeError('x'))
    b._new_chase('lab', 'buy', .01); SC.step(b, sim); check('D1d. at the default (shadow) the same buy goes out and sleeve_ctl_would is on record with its dollars', len(sent(x, 'BUY')) == 1 and len(blocks(b, 'sleeve_ctl_would')) == 1 and blocks(b, 'sleeve_ctl_would')[0]['want_usd'] > 400, len(sent(x, 'BUY')))


def d_budget():
    P = {'sleeve_ctl.budget_lab': 50.}
    LB, sim, x, b = lone('lab', btc=.5, enforce=dict(sleeve_ctl='on'), cfg=dict(params=P)); b.st['lab']['lot'] = .5
    for _ in range(4): SC.step(b, sim, fresh_bal=True)
    sim.shift(-300)
    for _ in range(4): SC.step(b, sim, fresh_bal=True)
    c = b.st['ctl']['sl']['lab']; home = b.home; b._new_chase('lab', 'buy', .01); SC.step(b, sim); n1 = len(sent(x, 'BUY')); b2 = SC.bot(LB, sim, x, home=home, cfg=dict(params=P), enforce=dict(sleeve_ctl='on')); sim.advance(3 * 86400)
    for _ in range(4): SC.step(b2, sim)
    b2.st['chases'].clear(); b2._new_chase('lab', 'buy', .01); SC.step(b2, sim); n2 = len(sent(x, 'BUY')); no = b2.restart_sleeve('lab'); c2 = b2.st['ctl']['sl']['lab']; s2 = c2['state']
    import consent as CN
    no2 = b2.restart_sleeve('lab', confirm=CN.CLICK); s3 = c2['state']; ok = b2.restart_sleeve('lab', confirm=ticket()); s4 = c2['state']; b2.st['chases'].clear(); b2._new_chase('lab', 'buy', .01); SC.step(b2, sim); n3 = len(sent(x, 'BUY'))
    check('D2a. a loss budget of 50$ on a sleeve that loses 750$: it stops (HALTED), takes no new buy, is still stopped three days and a restart later, and starts again only with the owner\'s ticket', c['spent'] and c['state'] == 'HALTED' and n1 == n2 == 0 and s2 == s3 == 'HALTED' and not no['ok'] and no.get('need_confirm') and not no2['ok'] and ok['ok'] and s4 == 'ACTIVE' and not c2['spent'] and n3 == 1, (c, n1, n2, s2, no, no2, ok, s4, n3))
    LB, sim, x, b = lone('lab', btc=.5, enforce=dict(sleeve_ctl='on')); b.st['lab']['lot'] = .5
    for _ in range(3): SC.step(b, sim, fresh_bal=True)
    sim.shift(-3000)
    for _ in range(3): SC.step(b, sim, fresh_bal=True)
    check('D2b. with no budget set (the default) no loss stops a sleeve; what it lost is measured', not b.st['ctl']['sl']['lab']['spent'] and b.st['ctl']['sl']['lab']['dd'] > 1000, b.st['ctl']['sl']['lab'])
    import tradestate as TS
    c = TS.sleeve_new(); TS.sleeve_cost(c, .2, .13, 1.); s1 = c['state']; TS.sleeve_cost(c, .1, .13, 2.); check('D2c. the cost speed limit: over 0.13 Sharpe a year the sleeve goes to shadow, under it it is back; unknown cost decides nothing', s1 == 'SHADOW' and c['state'] == 'ACTIVE' and not TS.sleeve_cost(c, None, .13, 3.))


def d_restart():
    """the page's own path, with the real consent and the real governance: a stop is at once; a start again needs the ticket and waits the 24 hours, and then it does start"""
    import consent as CN
    E, b, sim, x, plan, T, D0 = plan_rig(); sv = E.gov_delay_on; st = lambda: b.st['ctl']['sl']['lab']['state']
    with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); E._gov_save(G)          # (the engine's folder is shared by the sections)
    E.route_approval('swing', 'main', 'test', revoke=True)
    try:
        E.gov_delay_on = lambda: True; r0 = E.sleeve_set('stop', dict(sleeve='lab')); r1 = E.sleeve_set('stop', dict(sleeve='lab', confirm=CN.CLICK)); s1 = st()
        r2 = E.sleeve_set('restart', dict(sleeve='lab', confirm=CN.CLICK)); r3 = E.sleeve_set('restart', dict(sleeve='lab', confirm=ticket())); s3 = st(); k = 'sleeve:lab:main'; g = E._gov_load()['pending'].get(k)
        with E.GOV_LK: G = E._gov_load(); G['pending'][k]['at'] = 0; E._gov_save(G)
        E.gov_tick(); s4 = st(); left = E._gov_load()['pending'].get(k)
        check('D2d. on the page: the stop needs a click and is at once; the start needs the ticket (a plain click is refused) and waits 24 hours, still stopped; when it comes due the sleeve is active again', not r0['ok'] and r1['ok'] and s1 == 'HALTED' and not r2['ok'] and r2.get('need_confirm') and r3.get('pending') and s3 == 'HALTED' and g and 23.9 < (g['at'] - time.time()) / 3600 <= 24.01 and s4 == 'ACTIVE' and left is None, (r0, r1, s1, r2, r3, s3, s4, left))
        E.gov_delay_on = lambda: False; E.sleeve_set('stop', dict(sleeve='lab', confirm=CN.CLICK)); s5 = st(); r6 = E.sleeve_set('restart', dict(sleeve='lab', confirm=ticket())); check('D2e. with the governance delay off (the owner\'s switch) the ticket starts it at once', s5 == 'HALTED' and r6.get('ok') and st() == 'ACTIVE', (s5, r6, st()))
        E.gov_delay_on = lambda: True; b.st['harvest'] = dict(b._hv(), mode='shadow'); E.sleeve_set('stop', dict(sleeve='harvest', confirm=CN.CLICK)); E.sleeve_set('restart', dict(sleeve='harvest', confirm=ticket())); E.gov_request('harvest_real:main', 'x', dict(acct='main')); w = sorted(E._gov_load()['pending']); r7 = E.sleeve_set('stop', dict(sleeve='harvest', confirm=CN.CLICK))
        check('D2f. a stop also cancels the owner\'s own earlier requests that still wait their 24 hours (a start of this sleeve, the harvest in real money)', w == ['harvest_real:main', 'sleeve:harvest:main'] and r7['ok'] and not E._gov_load()['pending'] and b.st['ctl']['sl']['harvest']['state'] == 'HALTED', (w, r7, sorted(E._gov_load()['pending'])))
        E.sleeve_set('restart', dict(sleeve='harvest', confirm=ticket())); E.env_route_set(dict(route='swing', confirm=CN.CLICK)); E.gov_request('route:swing:second', 'x', dict(route='swing', acct='second')); w0 = sorted(E._gov_load()['pending']); E.raises_end('x', 'main'); w1 = sorted(E._gov_load()['pending']); E.sleeve_set('restart', dict(sleeve='harvest', confirm=ticket())); E.halt_all('mock stop'); w2 = sorted(E._gov_load()['pending'])
        check('D2g. "stop everything" ends every waiting start and approval of these; an emergency sale or the removal of an account ends that account\'s own', w0 == ['route:swing:main', 'route:swing:second', 'sleeve:harvest:main'] and w1 == ['route:swing:second'] and not w2 and b.st['halts'], (w0, w1, w2))
    finally: E.gov_delay_on = sv


def d_stop():
    LB, sim, x = SC.world(9, flat=True, btc=.0012, usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False))); m = sim.mid(); b.st['core'].update(btc=0.); SC.ladder(b, sim, lots=[(.0004, m, m * 1.05), (.0008, m, m * 1.06)]); b.save()
    P = lambda: dict(twin=SC.twin(0., 'd1', sim), harvest=dict(SC.HV_PLAN))
    for _ in range(4): SC.step(b, sim, plan=P())
    n0 = len([o for o in x.orders_ if o['status'] == 'NEW']); b.st['core'].update(day='d1', target=0., pending=False); eq0 = b.equity(b.last_quote, x and b.venue.balances()); r = b.stop_sleeve('harvest'); mk = [o for o in x.orders_ if o['side'] == 'SELL' and o['type'] == 'Market' or o['tif'] == 'IOC']
    left = [o for o in x.orders_ if o['status'] in ('NEW', 'PARTIALLY_FILLED') and o['cid'].startswith('blha')]
    check('D3a. "stop the sleeve": every resting order with its prefix is cancelled and the exchange itself shows none open; its two lots go to the core as a recorded transfer at the bid; nothing is sold at the market by the stop; the account is worth what it was',
          n0 >= 3 and r['ok'] and r['done'] and not left and not mk and abs(b.st['core']['btc'] - .0012) < 1e-9 and not b.st['harvest']['real']['lots'] and b.st['ctl']['transfers'][-1]['btc'] == .0012 and ['transfer'] == [j[1] for j in SC.journal_rows(b) if j[1] == 'transfer'] and abs(b.equity(b.last_quote, b.venue.balances()) - eq0) < .02 and b.st['harvest']['mode'] == 'off', (n0, r, left, b.st['core'], b.st['ctl'].get('transfers')))
    for _ in range(12): SC.step(b, sim, plan=P())
    check('D3b. the sleeve stays stopped in shadow too (the owner\'s own act), and the core sells the BTC in its own way, to its target', b.st['ctl']['sl']['harvest']['state'] == 'HALTED' and not [o for o in x.orders_ if o['cid'].startswith('blha') and o['status'] == 'NEW'] and any(o['cid'].startswith('blco') and o['side'] == 'SELL' for o in x.orders_) and not any(o['tif'] == 'IOC' for o in x.orders_), [(o['cid'][:4], o['side'], o['tif'], o['status']) for o in x.orders_])
    # a cancel the exchange does not answer: no transfer until its list shows nothing of the sleeve
    LB, sim, x = SC.world(9, flat=True, btc=.0008, usd=1000.); b = SC.bot(LB, sim, x); m = sim.mid(); b.st['core']['btc'] = 0.; SC.ladder(b, sim, lots=[(.0008, m, m * 1.05)]); b.save()
    for _ in range(4): SC.step(b, sim, plan=dict(harvest=dict(SC.HV_PLAN)))
    c0 = x.cancel
    def nocancel(cid, oid=None): raise x.CX.CexError('do_cancel_my_order: timeout', retry=True)
    x.cancel = nocancel; r = b.stop_sleeve('harvest'); SC.step(b, sim); mid_ = (b.st['core']['btc'], len(b.st['harvest']['real']['lots'])); x.cancel = c0
    for _ in range(4): SC.step(b, sim)
    check('D3c. cancels that get no answer: nothing is handed over while the exchange still lists an order of the sleeve; when they go through the stop finishes by itself', r['ok'] and not r['done'] and mid_ == (0., 1) and abs(b.st['core']['btc'] - .0008) < 1e-9 and not b.st['ctl']['sl']['harvest'].get('stopping'), (r, mid_, b.st['core']['btc']))
    LB, sim, x = SC.world(9, flat=True, btc=.0008, usd=1000.); b = SC.bot(LB, sim, x); m = sim.mid(); b.st['core']['btc'] = 0.; SC.ladder(b, sim, lots=[(.0008, m, m * 1.05)]); b.save(); x.cancel = nocancel
    SC.step(b, sim); b.st['harvest']['real']['lots'][0]['sell_cid'] = None; b.stop_sleeve('harvest'); r0 = next(r for r in b.st['orders'].values() if r['side'] == 'sell'); r0.update(final=True); x.by_cid[r0['cid']][0]['status'] = 'CANCELLED'; x.fail_all = True
    for _ in range(3): SC.step(b, sim)
    x.fail_all = False; b._stop_finish = lambda s: False; n1 = len(sent(x, 'SELL')); SC.step(b, sim); n2 = len(sent(x, 'SELL')); sim.advance(130); SC.step(b, sim); n3 = len(sent(x, 'SELL'))
    check('D3f. a stop the exchange never confirms holds the sleeve\'s own exits 120 seconds at most (send.n_unknown_exit_s), then they go on', n1 == n2 == 1 and n3 == 2, (n1, n2, n3))
    # the state file is cut by a power loss (or the program dies between the click and the write): the books that load were written before the owner's act
    NB = dict(sleeves=dict(core=True, bid=False, swing=False, lab=False))
    def lost(act, how='cut', enforce=None):
        LB, sim, x = SC.world(9, flat=True, btc=.0008, usd=1000.); b = SC.bot(LB, sim, x, cfg=NB, enforce=enforce); m = sim.mid(); b.st['core']['btc'] = 0.; SC.ladder(b, sim, lots=[(.0008, m, m * 1.05)]); b.save(); Q = lambda: dict(twin=SC.twin(0., 'd1', sim), harvest=dict(SC.HV_PLAN))
        for _ in range(4): SC.step(b, sim, plan=Q())
        sim.advance(400); b.save(); sim.advance(1); b.save(); p = f'{b.dir}/state.json'; was = open(p, encoding='utf-8').read(); act(b)
        if how != 'kept': open(p, 'w', encoding='utf-8').write(was if how == 'old' else was[:len(was) // 2])
        b2 = SC.bot(LB, sim, x, home=b.home, cfg=NB, enforce=enforce); c = json.loads(json.dumps(b2._ctl('harvest'))); n0 = len(x.orders_)
        for _ in range(40): SC.step(b2, sim, plan=Q())
        return dict(ctl=c, now=b2.st['ctl']['sl']['harvest'], new=[o['cid'][:4] for o in x.orders_[n0:]], live=[o['cid'][:4] for o in x.orders_ if o['status'] in ('NEW', 'PARTIALLY_FILLED') and o['cid'].startswith('blha')], mode=b2.st['harvest']['mode'], lots=len(b2.st['harvest']['real']['lots']), moved=len(b2.st['ctl'].get('transfers') or []),
                    said=sum('יומן הביקורת' in e['text'] for e in b2.st['events']), file=(b2._restored or {}).get('name'))
    stop = lambda b: b.stop_sleeve('harvest')
    LB, sim, x = SC.world(9, flat=True, btc=.0008, usd=1000.); b = SC.bot(LB, sim, x, cfg=NB); m = sim.mid(); b.st['core']['btc'] = 0.; SC.ladder(b, sim, lots=[(.0008, m, m * 1.05)]); b.save()
    for _ in range(4): SC.step(b, sim, plan=dict(twin=SC.twin(0., 'd1', sim), harvest=dict(SC.HV_PLAN)))
    x.fail_all = True
    try: r = b.stop_sleeve('harvest')
    except Exception as e: r = dict(raised=repr(e))
    disk = json.load(open(f'{b.dir}/state.json', encoding='utf-8'))['ctl']['sl'].get('harvest') or {}; x.fail_all = False
    for _ in range(6): SC.step(b, sim, plan=dict(twin=SC.twin(0., 'd1', sim), harvest=dict(SC.HV_PLAN)))
    check('D3j. the exchange cannot be reached when the owner clicks: he is told the stop is on its way, it is on the disk, and it finishes by itself when the exchange is back', r.get('ok') and not r.get('done') and disk.get('state') == 'HALTED' and not b.st['ctl']['sl']['harvest'].get('stopping') and abs(b.st['core']['btc'] - .0008) < 1e-9 and not [o for o in x.orders_ if o['cid'].startswith('blha') and o['status'] == 'NEW'], (r, disk))
    def again(b): b.stop_sleeve('harvest'); r = b.restart_sleeve('harvest', confirm=ticket()); assert r['ok'], r
    A = {h: lost(stop, h) for h in ('cut', 'old', 'kept')}
    check('D3h. the owner stopped the harvest and the books that load were written before it (state.json cut by a power loss; the program died before the write): his stop is read from the audit journal and carried out again: no order of the harvest goes out, its BTC goes to the core, and he is told; a plain restart does nothing twice',
          A['cut']['file'] == 'state.json.1' and all(v['ctl']['stopped'] and v['now']['state'] == 'HALTED' and not v['now'].get('stopping') and 'blha' not in v['new'] and not v['live'] and v['mode'] == 'off' and v['lots'] == 0 and v['moved'] == 1 for v in A.values()) and [A[h]['said'] for h in ('cut', 'old', 'kept')] == [1, 1, 0] and not A['kept']['ctl'].get('stopping'), A)
    r1 = lost(again); r2 = lost(stop, enforce=dict(sleeve_ctl='off', harm='off'))
    check('D3i. a stop and a start after the copy: both come back in their order (the sleeve may trade, the harvest itself waits for its own approval); with the controllers off nothing is read', r1['ctl']['state'] == 'ACTIVE' and not r1['ctl']['stopped'] and r1['mode'] == 'off' and r1['moved'] == 1 and 'blha' not in r1['new'] and r2['said'] == 0 and r2['mode'] == 'real', (r1, r2))
    # books that came from another folder (restored or copied by hand): their last act is not in this folder's journal, which has older acts of its own
    def moved(older, newer=()):
        import auditlog as AL
        LB, sim, x = SC.world(9, flat=True, btc=.0008, usd=1000.); b = SC.bot(LB, sim, x, cfg=NB); b.st['core']['btc'] = .0008; b.save(); SC.step(b, sim, plan=dict(twin=SC.twin(0., 'd1', sim))); sim.advance(9000); stop(b); t0 = sim.t; b.save()
        os.remove(AL.jpath(b.home)); AL._TAIL.clear()
        for dt, op in [(-5000 + 100 * i, o) for i, o in enumerate(older)] + [(500 + 100 * i, o) for i, o in enumerate(newer)]: AL.append(b.home, 'sleeve', dict(op=op, sleeve='harvest'), acct=b.name, t=t0 + dt)
        sim.advance(3000); b2 = SC.bot(LB, sim, x, home=b.home, cfg=NB); return b2.st['ctl']['sl']['harvest']['state'], sum('יומן הביקורת' in e['text'] for e in b2.st['events'])
    v = [moved(('stop', 'restart')), moved(('stop', 'restart'), ('restart',)), moved(())]
    check('D3k. books whose last act is not in this folder\'s journal: only what came after that act is read, so an old start does not start a sleeve he stopped later; a later start does', v == [('HALTED', 0), ('ACTIVE', 1), ('HALTED', 0)], v)
    check('D3d. the range buy is V7\'s own track: it is not stopped here', not b.stop_sleeve('bid')['ok'] and not b.stop_sleeve('core')['ok'])
    import promote as PRM
    I = PRM.inventory(dict(b.rule_facts(), approvals=dict(harvest_real=dict(state='ok', id='ap_1', t=NOW - 9, expires=NOW, src='approval')), ledger=PRM.ledger(b.st)))
    LB, sim, x = SC.world(9, flat=True, btc=.0008, usd=1000.); b2 = SC.bot(LB, sim, x); m = sim.mid(); b2.st['core']['btc'] = 0.; SC.ladder(b2, sim, lots=[(.0008, m, m * 1.05)]); b2.save()
    for _ in range(4): SC.step(b2, sim, plan=dict(harvest=dict(SC.HV_PLAN)))
    g = PRM.ledger(b2.st); op = [o for o in x.orders_ if o['status'] == 'NEW']; need = sum(o['qty'] * o['price'] for o in op if o['side'] == 'BUY')
    check('D3g. each rule\'s own money in the inventory: the harvest\'s BTC, the dollars of its ladder, its open orders (as many as the exchange shows), what its buys need and its sells offer; the core\'s are its own',
          g['harvest'] == dict(btc=.0008, cash=round(b2.st['harvest']['real']['cash'], 2), open=len(op), buys_usd=round(need, 2), sells_btc=.0008) and len(op) >= 2 and need > 0 and g['core'] == dict(btc=0., cash=None, open=0, buys_usd=0., sells_btc=0.) and I[2]['ledger'] == PRM.ledger(b.st)['harvest'], (g['harvest'], len(op), need))
    check('D3e. the inventory names every rule with its purpose, state, limits, approval, expiry and kill switch; the core\'s approval is the live consent, with no expiry', [r['rule'] for r in I] == list(PRM.RULES) and all(r['purpose'] and r['kill'] and r['state'] in PRM.STATES and r['owner'] for r in I) and I[0]['expires'] is None and I[0]['approval']['state'] == 'ok' and I[2]['approval']['ticket'] == 'ap_1' and I[2]['approval']['t'] == NOW - 9 and any('תקציב' in f for f in I[2]['flags']), I[:3])


# ================================================================ E. T5
def e_harm():
    import monitors as MO, numpy as np
    # the port against the research's formula (research_V0.11 b_D5.wr_first: c = 100, alarm at e >= 20 from day 28, S > 0), written out here in arrays
    def first(y, c=100., k=20., n0=28):
        n = np.arange(1, len(y) + 1.); S = np.cumsum(y); V = np.cumsum(y * y); m = .5 * np.log(c / (n + c)) - n / 2 * np.log1p(-S * S / ((n + c) * V)); i = np.where((m >= np.log(k)) & (S > 0) & (n >= n0))[0]; return int(i[0]) if len(i) else None
    def port(y):
        e = MO.HarmE({});
        for i, v in enumerate(y):
            if e.update(float(v), i): return i
        return None
    R = np.random.default_rng(3); Y = [R.normal(m, 1., 400) for m in (0., .1, .3, -.2) for _ in range(12)]
    a = [(first(y), port(y)) for y in Y]; check('E1a. the monitor is the t e-process of PREREG-2 O1(b), day by day (48 series: the same first alarm or none)', all(p == q for p, q in a) and any(p is not None for p, _ in a), [z for z in a if z[0] != z[1]][:4])
    # clean series: a fat-tailed daily sleeve result with no mean, a stationary block bootstrap of it, two years each
    base = R.standard_t(4, 700) * .004 * np.repeat(R.choice([.6, 1., 1.8], 70), 10); base -= base.mean(); n = 400; al = 0; D = []
    for i in range(n):
        out = []; j = R.integers(700)
        while len(out) < 730: out.append(base[j]); j = R.integers(700) if R.random() < 1 / 10 else (j + 1) % 700
        al += port(np.array(out)) is not None
    for i in range(100): D.append(port(R.normal(.004, .008, 400)))
    ok_ = [d for d in D if d is not None]
    check(f'E1b. clean block-bootstrapped series (two years each): {al} of {n} ever alarmed ({al / n:.1%}; the bound is 5% over any horizon, i.e. under one false alarm in {730 * n / max(al, 1) / 365:.0f} years of one stream); '
          f'a planted harm of half a daily sigma: {len(ok_)} of 100 found, the median on day {int(np.median(ok_))}', al / n <= .05 + 2.33 * math.sqrt(.05 * .95 / n) and len(ok_) >= 95 and np.median(ok_) <= 90, (al, len(ok_)))
    st = {}; e = MO.HarmE(st); [e.update(1. + .1 * (i % 3), i) for i in range(40)]; n1 = st['alarm']['n']; [e.update(1., i) for i in range(40)]
    check('E1c. an alarm is held until the owner answers: it never restarts by itself (no second alarm, no reset)', n1 == 28 and st['alarm']['n'] == 28 and st['n'] == 80 and (e.answer() or st['n'] == 0 and st['alarm'] is None), st)
    P = []; got = [MO.page_budget(P, d * 86400., 6) for d in range(30)]; check('E1d. at most six pages a year for all the monitors together', sum(got) == 6 and MO.page_budget(P, 400 * 86400., 6))
    # the executor's own measure: a sleeve that holds BTC through a falling market loses against V7ns; at the 28th active day a proposal, and nothing else
    LB, sim, x, b = lone('lab', btc=.5); b.st['lab']['lot'] = .5; hard = None
    for d in range(45):
        sim.shift(-60 - 20 * (d % 3)); sim.advance(86400 - 20)
        for _ in range(2): SC.step(b, sim, fresh_bal=True)
        if hard is None and (b.st.get('harm') or {}).get('cards'): hard = d
    H = b.st['harm']; c = H['cards'].get('lab') or {}; n_orders = len(sent(x))
    check('E2a. a sleeve that loses every day against V7ns: on the 28th active day one proposal to the owner (its days, its mean loss, its evidence), one message; no order, no change of the sleeve', hard is not None and 27 <= hard <= 31 and c.get('state') == 'waiting' and c.get('route') == 'lab_rule' and n_orders == 0 and len(blocks(b, 'harm_would')) == 1 and len(H['pages']) == 1 and not H['demoted'], (hard, c, n_orders))
    r = b.harm_answer('lab', True); check('E2b. the owner accepts: the sleeve is stopped and its BTC goes to the core; the count starts again', r['ok'] and b.st['lab']['lot'] == 0. and abs(b.st['core']['btc'] - .5) < 1e-9 and b.st['harm']['s']['lab']['n'] == 0 and not b.harm_answer('lab', True)['ok'], r)
    LB, sim, x, b = lone('core', btc=.5); b.st['core'].update(target=.9, day='d')
    for d in range(33):
        sim.shift(-80 - 20 * (d % 3)); sim.advance(86400 - 20)
        for _ in range(2): SC.step(b, sim, fresh_bal=True, plan=dict(twin=dict(SC.twin(.9, 'd', sim), v7_target=.3, champion=dict(target=.9))))
    c = b.st['harm']['cards'].get('core:champion') or {}; r = b.harm_answer('core:champion', True)
    check('E2c. a route that holds the core above V7ns in a falling market: the proposal names that route, and accepting it marks the route demoted (what the envelope reads)', c.get('route') == 'champion' and r['ok'] and 'champion' in b.st['harm']['demoted'], (list(b.st['harm']['cards']), c))
    b3 = SC.bot(LB, sim, x, home=b.home); d1 = dict(b3.st['harm']['demoted']); p = f'{b.dir}/state.json'; o = json.load(open(p, encoding='utf-8')); o['harm']['demoted'] = {}; [o['ctl'].pop(k, None) for k in ('op', 'op_t')]; json.dump(o, open(p, 'w', encoding='utf-8'))
    b3 = SC.bot(LB, sim, x, home=b.home); d2 = dict(b3.st['harm']['demoted']); b3.st['harm']['demoted'].pop('champion'); b3._ctl_op(op='demote_end', route='champion'); json.dump(o, open(p, 'w', encoding='utf-8')); b3 = SC.bot(LB, sim, x, home=b.home)
    check('E2e. the demotion survives a restart, and books written before it (the audit journal); one that a new approval ended does not come back', 'champion' in d1 and 'champion' in d2 and 'champion' not in b3.st['harm']['demoted'], (d1, d2, b3.st['harm']['demoted']))
    LB, sim, x, b2 = lone('core', btc=.2); b2.st['core'].update(target=.5, day='d'); b2.st['core_mode'] = 'conservative'
    for d in range(33):
        sim.shift(80 + 20 * (d % 3)); sim.advance(86400 - 20)
        for _ in range(2): SC.step(b2, sim, fresh_bal=True, plan=dict(twin=dict(SC.twin(.5, 'd', sim), v7_target=.5, cons_scale=.4)))
    c2 = b2.st['harm']['cards'].get('core:v8_scale') or {}; r2 = b2.harm_answer('core:v8_scale', True); st2 = c2.get('state'); r3 = b2.harm_answer('core:v8_scale', False)
    check('E2f. the conservative mode in a rising market: a setting of the owner, not a route: the proposal says where he changes it, "accept" is refused and changes nothing, and he can only answer that he saw it', c2.get('act', 0) is None and 'מצב הליבה' in c2['text'] and not r2['ok'] and st2 == 'waiting' and b2.st['core_mode'] == 'conservative' and not b2.st['harm']['demoted'] and r3['ok'], (list(b2.st['harm']['cards']), c2, r2, r3))
    b2.st['core_mode'] = 'experiment'; b2.st['experiment'] = dict(id='i1', state='on', budget_usd=50.); b2._harm_card('core:experiment', dict(n=28, e=21., mean=.001), 'd'); r4 = b2.harm_answer('core:experiment', True)
    check('E2g. an experiment: accepting ends the experiment itself', r4['ok'] and b2.st['experiment']['state'] == 'off' and 'experiment' in b2.st['harm']['demoted'], (r4, b2.st['experiment']))
    b.st['harm']['cards']['lab'] = dict(stream='lab', state='waiting', route='lab_rule', he='x', id='h'); b.harm_answer('lab', False); check('E2d. dismissing changes nothing but the count', b.st['harm']['cards']['lab']['state'] == 'dismissed' and 'lab_rule' not in b.st['harm']['demoted'])


# ================================================================ F. the registry, the ledger, the pages, the documents
def f_reg():
    import policy as PL, gapaudit as GA, pretrade as PT, livebot as LB, consent as CN
    d = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); doc = d['_doc_V0.11']
    check('F1a. the six switches: declared, at the shipped defaults (the lookup on, the rest in shadow), in config.example.json and explained there; order_fsm and harm have no "on" to turn on by mistake',
          all(k in PL.ENFORCE and d['enforce'].get(k) == PL.ENFORCE[k][1] and doc.get('enforce.' + k) for k in B4) and PL.ENFORCE['lookup_before_resend'][:2] == (('off', 'on'), 'on') and PL.validate('enforce.order_fsm', 'on').get('code') == 'not_yet' and not PL.validate('enforce.harm', 'on')['ok'] and PL.validate('enforce.envelope', 'on')['ok'], [k for k in B4 if not doc.get('enforce.' + k)])
    check('F1b. the three bug fixes are live.safety switches (on), in the example and explained', all(LB.V006_SAFE[k][0] is True and d['live']['safety'].get(k) is True and doc.get('live.safety.' + k) for k in SAFE_OFF))
    pr = [k for k in PL.PARAMS if k.split('.')[0] in ('send', 'envelope', 'sleeve_ctl', 'harm')]
    check('F1c. every number of the batch is a declared parameter at its design default, marked uncalibrated, with its range and its source; the loss budgets are unset', len(pr) == 22 and all('param.' + k in PL.uncalibrated() and PL.PARAMS[k][5] for k in pr) and all(PL.PARAMS['sleeve_ctl.budget_' + s][1] == 0. for s in ('harvest', 'swing', 'lab')), pr)
    codes = ('G_LOOKUP_WAIT', 'exit_resend_wait', 'late_fill_seen', 'G_ORDER_FSM_would', 'G_UNKNOWN_would', 'sleeve_ctl', 'sleeve_ctl_would', 'sleeve_reducing', 'sleeve_reducing_would', 'sleeve_budget', 'sleeve_budget_would', 'harm_would', 'G_DUP_INTENT_would', 'G_ENVELOPE_would', 'G_NO_APPROVAL_would')
    check('F1d. every code the batch writes is in the gap ledger\'s registry; the shadow ones are never a gate of a lost rise', all(c in GA.GATES for c in codes) and all(GA.GATES[c]['kind'] in ('would', 'note') for c in codes if c.endswith('_would')), [c for c in codes if c not in GA.GATES])
    na = PT.na_checks({k: v[1] for k, v in PL.ENFORCE.items()}, set(PL.ENFORCE)); check('F1e. checks 10 and 15 of the gate have their providers now: no longer n/a at the defaults; n/a when the provider is off', 'dup_intent' not in na and 'envelope' not in na and PT.na_checks(dict(intent_ids='off', envelope='off'), set(PL.ENFORCE)).get('envelope') == 'provider_off:envelope', na)
    h = open(os.path.join(APP, 'control.html'), encoding='utf-8').read(); check('F1f. the control page has the routes table and the four approvals', all(k in CN.KINDS and k + ':{link' in h for k in ('route_approve', 'sleeve_stop', 'sleeve_restart', 'harm_answer')) and '/api/envelope/route' in h and '/api/sleeve/stop' in h and CN.KINDS['sleeve_restart'][2] is True)


def f_unknown():
    LB, sim, x, b = lone('lab', safety=dict(lost_hold_h=2.)); x.next_send = ['lost']; x.fail_lookups = True; b._new_chase('lab', 'buy', .01, urgent=True)
    for _ in range(50): SC.step(b, sim)
    n0 = len(blocks(b, 'G_UNKNOWN_would'))
    for _ in range(30): SC.step(b, sim)
    v = b.sendpath_view(); check('F2. a buy whose outcome is unknown for more than ten minutes: recorded once as a sleeve that would go to REDUCING (the other sleeves are not), and shown', n0 == 0 and len(blocks(b, 'G_UNKNOWN_would')) == 1 and list(v['reducing']) == ['lab'] and len(v['unknown']) == 1 and v['waits'] >= 0, (n0, v))
    b.st['orders'][v['unknown'][0]]['absent'] = 1.; SC.step(b, sim); check('F2b. ...and gone from the record when it is resolved', not b.sendpath_view()['reducing'])


SECTIONS = [('ids', a_ids), ('wait', a_wait), ('exit', a_exit), ('vanish', a_vanish), ('late', a_late), ('settle', a_settle), ('ended', a_ended), ('atomic', a_atomic), ('net', a_net), ('readers', a_readers), ('intents', a_intents), ('crash', a_crash), ('equiv', b_equiv),
            ('envelope', c_pure), ('plan', c_plan), ('gate', c_gate), ('routes', c_routes), ('isolation', d_iso), ('budget', d_budget), ('restart', d_restart), ('stop', d_stop), ('harm', e_harm), ('registry', f_reg), ('unknown', f_unknown)]
sect('ids', a_ids)
sect('wait', a_wait)
sect('exit', a_exit)
sect('vanish', a_vanish)
sect('late', a_late)
sect('settle', a_settle)
sect('ended', a_ended)
sect('outage', a_outage)
sect('two', a_two)
sect('ref', a_ref)
sect('atomic', a_atomic)
sect('net', a_net)
sect('readers', a_readers)
sect('intents', a_intents)
sect('crash', a_crash)
sect('equiv', b_equiv)
sect('envelope', c_pure)
sect('plan', c_plan)
sect('gate', c_gate)
sect('routes', c_routes)
sect('isolation', d_iso)
sect('budget', d_budget)
sect('restart', d_restart)
sect('stop', d_stop)
sect('harm', e_harm)
sect('registry', f_reg)
sect('unknown', f_unknown)
SC.cleanup()
try:
    from eng993 import HOMES
    import shutil
    for h_ in HOMES: shutil.rmtree(h_, ignore_errors=True)
except Exception: pass
print('FAILED:', len(FAILED), flush=True)
sys.exit(1 if FAILED else 0)
