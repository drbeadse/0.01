"""V0.11 stage 1, the integration pass: what the full run of the suite found once batches F1-F4, MB1A, MB1B, P58 and H61 were merged.

I1  live.safety.hv_room_cancelling (on: a fix that cannot deny an entry). The room check of a harvest request in real money (_hv_budget_room,
    asked before the 24-hour request is queued) counts the core's buys whose chase has ended but whose cancel the exchange has not confirmed
    yet. tests/test_v009_ui.py (control2) clicks "turn off all real money", "resume" and the harvest's "הפעל" within about six seconds: the
    cancel of the core's resting buy (it held every dollar) was confirmed one second after the request, so the request was refused with
    "0.05$ free, 0.00$ of the core" though every dollar was the core's, and the run failed or passed by where the 10-second poll fell. The
    same check counted the buy while its chase lived. Off = stage 0 (only the buy of a live chase).
(The UI driver's own fix, the reason box answered wherever the page opens one, is checked by tests/test_v009_ui.py itself.)
Each check fails on the code before this pass and passes now; throwaway folders, mock amounts: no internet, no keys, no real orders."""
import os, sys, json, re, copy, traceback
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB


def sect(name, fn):
    try: fn()
    except BaseException as e:
        if isinstance(e, SystemExit): raise
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1200:])


def top(err):
    """the 'up to X$' of a refusal (None when there is none)"""
    m = re.search(r'אפשר לבקש עד ([\d.]+)\$', err or ''); return float(m.group(1)) if m else None


def env(sw=None):
    """a live account whose core (target 100%) has one resting buy holding about all its dollars; cancels land one poll late (as CEX.IO)"""
    E = Env(usd=100., px=70000., core_target=1.0, delay_cancel=True, safety=(None if sw is None else dict(hv_room_cancelling=sw))); E.step(2)
    b = E.bot; ch = [c for c in b.st['chases'].values() if c.get('sleeve') == 'core' and c.get('side') == 'buy']
    rec = b.st['orders'].get(ch[0].get('cid')) if ch else None
    return E, b, rec


def held(b, rec): return max(float(rec['qty']) - float(rec.get('filled') or 0.), 0.) * float(rec['price']) * (1 + b._hv_fee())


def want_top(b, rec): return max(int((b.free_usd(exclude='harvest') + held(b, rec)) / (1 + 2 * b._hv_fee()) * 100) / 100, 0.)


# ================================================================ I1: the core's buy whose cancel is not confirmed yet
def i1_pending():
    E, b, rec = env()
    ok0 = rec is not None and not rec.get('final') and b.free_usd(exclude='harvest') < 1. and b.hv_real_check(30.) is None
    b.halt('manual', 'עצירה לבדיקה'); b.st['halts'] = []                  # "turn off all real money", then "resume": the cancel is sent, not confirmed
    pend = not rec.get('final') and rec.get('cancel_req') and not b.st['chases']
    e_on = b.hv_real_check(30.); nw_on = b._hv_budget_room(30., wait=False)
    E2, b2, rec2 = env(False); b2.halt('manual', 'עצירה לבדיקה'); b2.st['halts'] = []
    e_off = b2.hv_real_check(30.); nw_off = b2._hv_budget_room(30., wait=False)
    E.step(1); e_after = b.hv_real_check(30.)
    check('I1a. reproduced: the core\'s resting buy holds the dollars, a halt ends its chase and sends the cancel, and the cancel lands one poll later; '
          'a harvest request of 30$ made in between is not refused any more (the dollars are the core\'s), and after the poll it still fits. '
          'live.safety.hv_room_cancelling off: refused as in stage 0 ("0.00$ of the core"). The check when a request comes due (wait=False, the free '
          'dollars only) is unchanged either way',
          ok0 and pend and e_on is None and e_after is None and e_off and 'גדולה מהדולרים הפנויים' in e_off and '0.00$' in e_off
          and nw_on and nw_off and nw_on == nw_off, dict(ok0=ok0, pend=pend, on=e_on, off=e_off, after=e_after, nw=(nw_on, nw_off)))


def i1_once():
    E, b, rec = env()
    t_live = top(b.hv_real_check(500.)); w_live = want_top(b, rec)          # the chase lives: its buy counted once (not twice)
    b.halt('manual', 'עצירה לבדיקה'); b.st['halts'] = []
    t_pend = top(b.hv_real_check(500.)); w_pend = want_top(b, rec)
    check('I1b. the buy is counted once, at its price: while its chase lives and while its cancel is pending a budget above the free dollars and the '
          'core\'s money together is still refused, and the "up to" amount is the free dollars plus the order\'s dollars, the same in both moments',
          t_live is not None and t_pend is not None and abs(t_live - w_live) < .011 and abs(t_pend - w_pend) < .011 and abs(t_live - t_pend) < .02,
          dict(live=(t_live, w_live), pend=(t_pend, w_pend)))


def i1_only_core_buys():
    E, b, rec = env()
    b.halt('manual', 'עצירה לבדיקה'); b.st['halts'] = []
    base = top(b.hv_real_check(500.)); want = want_top(b, rec)
    O = b.st['orders']; added = {}          # the made-up ids end in 01..05: the bot ends its own in 10..99 (_new_id), so none can be rec's own id (91..95 were, once in 18 runs)
    for k_, ch_ in (('lost', dict(lost=True)), ('lab', dict(sleeve='lab')), ('sell', dict(side='sell')), ('final', dict(final=True))):
        r_ = copy.deepcopy(rec); r_.update(ch_); r_['cid'] = rec['cid'][:-2] + {'lost': '01', 'lab': '02', 'sell': '03', 'final': '04'}[k_]
        O[r_['cid']] = r_; added[k_] = top(b.hv_real_check(500.)); del O[r_['cid']]
    r_ = copy.deepcopy(rec); r_['cid'] = rec['cid'][:-2] + '05'; O[r_['cid']] = r_; two = top(b.hv_real_check(500.)); del O[r_['cid']]
    check('I1c. only the core\'s buys that are not final are counted: an order the books mark lost (the exchange does not hold it), another sleeve\'s buy, '
          'a sell and a final order add nothing; a second pending core buy adds its own dollars',
          base is not None and abs(base - want) < .011 and all(v is not None and abs(v - base) < .011 for v in added.values())
          and two is not None and two > base + held(b, rec) / (1 + 2 * b._hv_fee()) - .05, dict(base=base, want=want, added=added, two=two))


def i1_declared():
    c = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8'))
    import policy as PL
    sp = PL.spec('live.safety.hv_room_cancelling') or {}
    d_ = (c.get('_doc_V0.11') or {}).get('live.safety.hv_room_cancelling') or ''
    check('I1d. the switch is declared: live.safety.hv_room_cancelling on in the executor (V006_SAFE, with its Hebrew line) and in config.example.json, '
          'explained in _doc_V0.11 (what off gives), and in the switch registry (a bool on by default that cannot deny an entry)',
          LB.V006_SAFE.get('hv_room_cancelling', (None,))[0] is True and len(LB.V006_SAFE['hv_room_cancelling'][1]) > 40
          and c['live']['safety'].get('hv_room_cancelling') is True and 'false' in d_ and 'שלב 0' in d_
          and sp.get('default') is True and not sp.get('deny'), dict(sp=sp, doc=d_[:80]))


for n_, f_ in (('I1 pending', i1_pending), ('I1 once', i1_once), ('I1 only core buys', i1_only_core_buys), ('I1 declared', i1_declared)):
    sect(n_, f_)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
