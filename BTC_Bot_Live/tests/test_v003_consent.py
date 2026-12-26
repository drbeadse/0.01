"""V0.03: no typed phrases (the user's request). An ordinary action is approved by a click in a confirm window; a critical one by a
second method without typing: the server makes a one-time ticket with a preview of exactly what will happen, the window opens its
button after 3 seconds, and the ticket is good once, for that one action, from 2 to 60 seconds. The old phrases still work; the switch
consent.click off = the phrases as before. Every action that needed a phrase is on one page, "control", that turns it on and off."""
import os, sys, re, json, time, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import consent as CN, livebot as LB, loop as LP, aibrain as AB, margin as MG, risk as RK, factory as FAC
fails = []; TMP = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))
d = tempfile.mkdtemp(); TMP.append(d); CN.LOG_PATH = os.path.join(d, 'state', 'consent_log.jsonl'); CN.CFG.update(click=True, ticket_s=60, min_wait_s=2.)

# ---- 1. the registry: every phrase the code had is one action here
consts = {'CONFIRM': LB.CONFIRM, 'HV_CONFIRM': LB.HV_CONFIRM, 'EXP_CONFIRM': LB.EXP_CONFIRM, 'SWING_CONFIRM': LB.SWING_CONFIRM, 'LAB_CONFIRM': LB.LAB_CONFIRM, 'RESUME_CONFIRM': LB.RESUME_CONFIRM,
          'TWIN_CONFIRM': LB.TWIN_CONFIRM, 'ENV_CONFIRM': LP.ENV_CONFIRM, 'AUTO_CONFIRM': LP.AUTO_CONFIRM, 'CONFIRM_AI': AB.CONFIRM_AI, 'DISCOVER_CONFIRM': MG.DISCOVER_CONFIRM,
          'CONFIRM_MARGIN': MG.CONFIRM_MARGIN, 'RESET_CONFIRM': RK.RESET_CONFIRM, 'EXPERIMENT_CONFIRM': FAC.EXPERIMENT_CONFIRM}
phrases = {v[3] for v in CN.KINDS.values() if v[3]}
check('1a. every phrase constant of the code belongs to an action of the registry', all(v in phrases for v in consts.values()), [k for k, v in consts.items() if v not in phrases])
code = ''.join(open(os.path.join(APP, f), encoding='utf-8').read() for f in os.listdir(APP) if f.endswith('.py'))
check('1b. no phrase is compared by hand any more: every check goes through consent', not re.search(r"\(confirm or ''\)\.strip\(\) [!=]= [A-Z_]*CONFIRM", code) and not re.search(r"\.strip\(\)\s*!=\s*'(מכור הכול|מכור|העבר|מחק)'", code) and "!=KEYS_PHRASE" not in code,
      re.findall(r".{40}\(confirm or ''\)\.strip\(\) [!=]= [A-Z_]*CONFIRM.{20}", code)[:3])
check('1c. the critical actions are the ones the user named and those like them', {k for k, v in CN.KINDS.items() if v[2]} == {'live_on', 'margin_live', 'margin_pre', 'margin_test', 'resume', 'twin', 'backup_keys', 'account_remove', 'liquidate', 'harvest_sell_all', 'verify_exec', 'sleeve_restart'})      # V0.06: two deliberate real orders; V0.11 stage 2 (S2C, T1): a sleeve its loss budget (or you) stopped starts again only with a ticket
check('1d. every action has a Hebrew name, a group of the page and a line on what it does', all(v[0] and v[1] in dict(CN.GROUPS) and v[4] for v in CN.KINDS.values()))

# ---- 2. ordinary actions
check('2a. an ordinary action: the click is enough; empty or anything else is refused; the old phrase still works', CN.ok('swing', CN.CLICK) and CN.ok('swing', True) and not CN.ok('swing', '') and not CN.ok('swing', None)
      and not CN.ok('swing', 'כן') and CN.ok('swing', LB.SWING_CONFIRM))
check('2b. a critical action: a click is NOT enough (it needs its window and ticket); its old phrase still works', not CN.ok('liquidate', CN.CLICK) and not CN.ok('liquidate', True) and CN.ok('liquidate', 'מכור הכול'))

# ---- 3. tickets
t = CN.ticket('liquidate', dict(lines=['x'])); now = time.time()
check('3a. a ticket: one action, with the preview, the 3 seconds and the minute', t['ok'] and t['ticket'].startswith('tk_') and t['preview']['lines'] == ['x'] and t['wait_s'] == 3 and t['expires_s'] == 60)
check('3b. used too soon (a script\'s double click): refused, and the ticket is gone', not CN.redeem('liquidate', t['ticket'], now=now + .5) and not CN.redeem('liquidate', t['ticket'], now=now + 3))
t = CN.ticket('liquidate'); now = time.time()
check('3c. a ticket of another action is refused and stays unused for its own', not CN.redeem('harvest_sell_all', t['ticket'], now=now + 3) and CN.redeem('liquidate', t['ticket'], now=now + 3))
check('3d. good once', not CN.redeem('liquidate', t['ticket'], now=now + 4))
t = CN.ticket('twin'); check('3e. after its minute: refused', not CN.redeem('twin', t['ticket'], now=time.time() + 61))
t = CN.ticket('resume'); time.sleep(2.1)
check('3f. through ok(): the right ticket after 2 seconds passes; an unknown string does not', CN.ok('resume', t['ticket']) and not CN.ok('resume', 'tk_' + '0' * 24))
check('3g. an unknown action gets no ticket', not CN.ticket('no_such')['ok'])

# ---- 4. the switch off = the phrases as before
CN.CFG['click'] = False
check('4a. consent.click off: a click is refused and the phrase is needed again, with the old message', not CN.ok('swing', CN.CLICK) and CN.ok('swing', LB.SWING_CONFIRM) and 'הקלד בדיוק' in CN.err('swing'))
CN.CFG['click'] = True
check('4b. the message without the switch names the window and the old phrase (scripts that read it still find it)', LB.SWING_CONFIRM in CN.err('swing') and 'לחיצה' in CN.err('swing') and 'חלון' in CN.err('liquidate'))

# ---- 5. a module acting on it (the Risk Authority's reset; the loop's autonomy)
ra = RK.Authority(d)
r0 = ra.reset_peak('live', ''); r1 = ra.reset_peak('live', CN.CLICK)
check('5a. the peak reset: refused without approval (and still names its phrase), approved by a click', not r0['ok'] and r0['need_confirm'] == RK.RESET_CONFIRM and (r1['ok'] or r1.get('error') == 'אין קבוצה כזאת'), (r0, r1))
hl = tempfile.mkdtemp(); TMP.append(hl); os.makedirs(os.path.join(hl, 'state')); L = LP.Loop(hl)
ra_ = L.set_envelope(True, 50, 30, 5, 20, ['harvest'], confirm=''); rb_ = L.set_envelope(True, 50, 30, 5, 20, ['harvest'], confirm=CN.CLICK)
check('5b. the loop\'s budget envelope: refused without approval (its message still names the phrase), turned on by a click', not ra_['ok'] and LP.ENV_CONFIRM in ra_['error'] and rb_['ok'], (ra_, rb_))
log = [json.loads(l) for l in open(CN.LOG_PATH, encoding='utf-8')]
check('5c. every approval is written down: when, what, how (phrase, click or window)', log and {x['how'] for x in log} >= {'click', 'phrase', 'ticket'} and all(x.get('t') and x.get('he') for x in log), log[-3:])

# ---- 6. the pages and the engine
pages = {f: open(os.path.join(APP, f), encoding='utf-8').read() for f in os.listdir(APP) if f.endswith('.html')}
check('6a. no page asks to type a phrase any more (no phrase field, no typed prompt)', not [f for f, s in pages.items() if re.search(r'placeholder="[^"]*(משפט|הקלד)|prompt\(', s)],
      [f for f, s in pages.items() if re.search(r'placeholder="[^"]*(משפט|הקלד)|prompt\(', s)])
use = {'live.html': ['live_on', 'resume', 'twin', 'swing', 'lab_rule', 'liquidate', 'harvest_real', 'margin_live', 'margin_pre', 'margin_test', 'margin_discover', 'account_remove', 'migrate', 'cancel_foreign', 'harvest_sell_all'],
       'loop.html': ['envelope', 'autonomy', 'route_accept'], 'ai.html': ['ai_authority'], 'factory.html': ['experiment'], 'tools.html': ['backup_keys'], 'safety.html': ['risk_reset']}
asks = lambda f, k: f"approve('{k}'" in pages[f] or (k in ('resume', 'twin') and f"resumeAfter('{k}')" in pages[f] and 'function resumeAfter(k){approve(k)' in pages[f])
check('6b. each page asks through the shared window, for its own actions', all(asks(f, k) for f, ks in use.items() for k in ks), [(f, k) for f, ks in use.items() for k in ks if not asks(f, k)])
navs = {s[s.index('<!--NAV-->'):s.index('<!--/NAV-->')] for s in pages.values()}
check('6c. one menu in every page, with the "control" page and the shared window script', len(navs) == 1 and 'href="/control"' in next(iter(navs)) and '<script src="/consent.js" defer></script>' in next(iter(navs)))
ctl = pages['control.html']; js = open(os.path.join(APP, 'consent.js'), encoding='utf-8').read()
check('6d. the control page has every action of the registry, a turn-everything-off button, the approvals log and the history import',
      all(re.search(r'\b' + k + r':\{', ctl) for k in CN.KINDS) and "lp('halt_all'" in ctl and "id=\"log\"" in ctl and "/api/lineage/import" in ctl, [k for k in CN.KINDS if not re.search(r'\b' + k + r':\{', ctl)])
check('6e. the window: a click for an ordinary action; for a critical one the server\'s ticket, its preview, and a button that opens after 3 seconds',
      "window.approve" in js and "/api/consent/ticket" in js and 'ok.disabled = true' in js and 't.wait_s || 3' in js and 'CLICK' in js)
eng = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
check('6f. the engine: the ticket route with the preview, the control view, the setting, and its own four checks through consent',
      "self.path.startswith('/api/consent/ticket')" in eng and "CNSN.ticket(k_,consent_preview(k_,b))" in eng and "('/api/control',control_view)" in eng
      and "CNSN.CFG.update({k_:v_ for k_,v_ in (conf.get('consent') or {}).items() if k_ in CNSN.CFG})" in eng
      and all(f"consent_ok('{k}',b)" in eng for k in ('backup_keys', 'migrate', 'account_remove', 'cancel_foreign')) and "'/consent.js'" in eng)
cx = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8'))
check('6g. the setting: consent.click on, explained', cx['consent']['click'] is True and cx['consent']['_doc'])
for t_ in TMP: shutil.rmtree(t_, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
