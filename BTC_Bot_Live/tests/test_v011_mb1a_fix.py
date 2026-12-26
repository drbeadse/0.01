"""V0.11 stage 1, batch MB1A fix round: the verifier's findings on the mechanism foundations I (M1, M7, T4, T3), each reproduced on the first-round
code and fixed.
FX-1 (serious) M1: with enforce.registry on, turning on a switch whose ON raises risk (swing_real, expect_lift, hv_release_gate) needed a reason, the
     control page asked for one only when turning a switch off and sent '' on "on", so every click failed with a message about widening a limit.
     Now /api/switches says which switches need it (reason_on), the page asks before it sends (and once more when the server answers need_reason),
     and the message names the switch.
FX-2 T4: an account added or removed on the page was no approved change path (within the hour: would_halt, a phone message, manifest_would).
FX-3 M1: margin.py's switches read through its alias S() (4) and engine_safety.replace_retry read straight from conf were not declared.
FX-4 T3: the renewal list took a phrase as the owner's approval for any kind (a level 2 of the autonomy ladder the authority set with its own phrase
     was listed) and excluded an AI authority the owner approved by a click on the authority's card while the governance delay was off.
FX-5 docs: the persisted section is 'guard_state', not 'guard'.
FX-6 M1: the guardian (the independent second process) imported the executor and parsed engine.py to check its own 7 settings.
FX-7 M1: widening a cap on the live page (set_risk) had no switch_gov record or wait, and a mistyped cap became "no cap".
FX-8 the control page and the phone showed raw manifest codes; the start-up warning sent the owner to a page that cannot change numbers.
FX-9 off-equivalence: guard_persist off still stamped an old guard section; registry shadow let the undeclared switches be set.
Each check fails on the first-round code and passes now; throwaway folders, the paper venue, a local HTTP server on a free port and mock amounts:
no internet, no keys, no real orders."""
import os, sys, json, time, copy, re, ast, shutil, tempfile, traceback, subprocess, threading, http.client
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, policy as PL, auditlog as AL, consent as CNSN, margin as MG, guardian as GD

NODE = shutil.which('node') or shutil.which('nodejs')
REASON = 'סיבה שנכתבה בבדיקה של הדף'


def sect(name, fn):
    try: fn()
    except BaseException as e:
        if isinstance(e, SystemExit): raise
        check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def journal(home): return AL.entries(home)


class Stub:
    expire_mode = None
    def sync_time(self): pass
    def orders(self, *a, **k): return []


def mkenv(enforce=None, **kw):
    E = Env(usd=1000., px=70000., core_target=.5, cfg=(dict(enforce=enforce) if enforce is not None else None), **kw)
    E.cfg0 = dict(poll_sec=1, sleeves=dict(core=True, bid=False, swing=False, lab=False)); E.cfg0.update(dict(enforce=enforce) if enforce is not None else {})
    return E


def restart(E, enforce='keep'):
    if enforce != 'keep': E.cfg0['enforce'] = enforce
    old = E.bot
    b = LB.LiveBot(E.home, cfg=copy.deepcopy(E.cfg0), notify=E.msgs.append, clock=E.clock, sim_quote=E.quote, log=lambda *a: None, api_factory=lambda k, s: Stub())
    b.curves = None; b.venue = old.venue; b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0]); E.bot = b
    return b


# ================================================================ FX-3: every switch the code reads is declared (the scan the first round missed)
def scan():
    """the keys read through an alias of self.safe (S = self.safe), straight from a section (.get('safety') / .get('engine_safety') ... .get(k)), and
    instlock's _es(home, k); margin.py's are margin keys"""
    live, marg, eng = set(), set(), set()

    def sec_of(v):
        """'safety' / 'engine_safety' when v is X.get('<section>') (or that 'or {}')"""
        if isinstance(v, ast.BoolOp): v = v.values[0]
        if isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) and v.func.attr == 'get' and v.args and isinstance(v.args[0], ast.Constant) and v.args[0].value in ('safety', 'engine_safety'):
            return v.args[0].value
        return None
    for f in sorted(os.listdir(APP)):
        if not f.endswith('.py') or f == 'policy.py': continue
        t = ast.parse(src(f))
        for fn in [n for n in ast.walk(t) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module))]:
            al = {x.id for n in ast.walk(fn) if isinstance(n, ast.Assign) and isinstance(n.value, ast.Attribute) and n.value.attr in ('safe', '_lsafe') for x in n.targets if isinstance(x, ast.Name)}
            for n in ast.walk(fn):
                if not isinstance(n, ast.Call) or not n.args or not isinstance(n.args[0], ast.Constant) or not isinstance(n.args[0].value, str): continue
                k = n.args[0].value
                if isinstance(n.func, ast.Name) and n.func.id in al: (marg if f == 'margin.py' else live).add(k)
                if f == 'instlock.py' and isinstance(n.func, ast.Name) and n.func.id == '_es' and len(n.args) > 1 and isinstance(n.args[1], ast.Constant): eng.add(n.args[1].value)
                if isinstance(n.func, ast.Attribute) and n.func.attr == 'get':
                    s_ = sec_of(n.func.value)
                    if s_ == 'engine_safety': eng.add(k)
                    elif s_ == 'safety': (marg if f == 'margin.py' else live).add(k)
    return live, marg, eng


def fx3():
    R = PL.registry(); live, marg, eng = scan()
    miss = sorted(['live.safety.' + k for k in live if 'live.safety.' + k not in R] + ['margin.safety.' + k for k in marg if 'margin.safety.' + k not in R]
                  + ['engine_safety.' + k for k in eng if 'engine_safety.' + k not in R])
    cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))
    ex = sorted([f'margin.safety.{k}' for k in MG.DEF['safety'] if f'margin.safety.{k}' not in R] + [f'margin.safety.{k}' for k in (cx.get('margin_safety') or {}) if not k.startswith('_') and f'margin.safety.{k}' not in R]
                + [f'engine_safety.{k}' for k in (cx.get('engine_safety') or {}) if not k.startswith('_') and f'engine_safety.{k}' not in R]
                + [f'live.safety.{k}' for k in ((cx.get('live') or {}).get('safety') or {}) if not k.startswith('_') and f'live.safety.{k}' not in R])
    want = {'margin.safety.caps_on_fresh_px', 'margin.safety.gone_reads', 'margin.safety.halted_reconcile', 'margin.safety.open_timeout_s', 'engine_safety.replace_retry'}
    check('FX-3a. reproduced and fixed: the keys margin.py reads through its alias S = self.safe (caps_on_fresh_px, gone_reads, halted_reconcile, open_timeout_s) and '
          'engine_safety.replace_retry read straight from conf are declared; a wider AST scan (aliases of safe(), .get(\'safety\'/\'engine_safety\').get(k), instlock\'s _es) '
          'finds no undeclared key, and every key of margin.DEF[\'safety\'] and of config.example.json\'s live.safety, engine_safety and margin_safety is declared',
          not miss and not ex and want <= set(R) and {'caps_on_fresh_px', 'gone_reads', 'halted_reconcile', 'open_timeout_s'} <= marg and 'replace_retry' in eng, dict(miss=miss[:10], example=ex[:10]))
    g, o = R['margin.safety.gone_reads'], R['margin.safety.open_timeout_s']
    check('FX-3b. their declarations: gone_reads an int 1..100 (0 = the 9.9.2 single read, the loosest), open_timeout_s a number of seconds (0 = no wait), both "lower = looser" '
          'and able to delay a new short; the margin defaults agree with margin.DEF', g['type'] == 'int' and g['zero_off'] and g['risk'] == 'down' and o['risk'] == 'down' and g['deny'] and o['deny']
          and all(R['margin.safety.' + k]['default'] == MG.DEF['safety'][k] for k in ('caps_on_fresh_px', 'gone_reads', 'halted_reconcile', 'open_timeout_s'))
          and PL.validate('margin.safety.gone_reads', 0)['ok'] and not PL.validate('margin.safety.gone_reads', -1)['ok'] and R['engine_safety.replace_retry']['type'] == 'bool', (g, o))


sect('FX-3 registry completeness', fx3)


# ================================================================ FX-6: the guardian checks its settings without the executor
GUARD_JS = r"""
import os, sys, json, time, tempfile
sys.path.insert(0, sys.argv[1]); h = tempfile.mkdtemp(prefix='mb1gx_'); os.makedirs(h + '/state')
t0 = time.time(); import guardian as G; g = G.Guardian(h, cfg=dict(every_s=0, stall_min=0)); dt = time.time() - t0
import policy as PL
rows = [json.loads(x) for x in open(h + '/state/guardian.jsonl', encoding='utf-8')] if os.path.exists(h + '/state/guardian.jsonl') else []
print(json.dumps(dict(mods=sorted(m for m in ('livebot', 'cexapi', 'harvest', 'execution', 'engine') if m in sys.modules), cache=sorted(PL._CACHE), every=g.cfg['every_s'],
                      bad=sorted(r.get('key') for r in rows if r.get('ev') == 'bad_value'), dt=round(dt, 2))))
"""


def fx6():
    d = tempfile.mkdtemp(prefix='mb1gs_'); EG.HOMES.append(d); p = os.path.join(d, 'g.py'); open(p, 'w', encoding='utf-8').write(GUARD_JS)
    r = subprocess.run([sys.executable, p, os.path.abspath(APP)], capture_output=True, text=True, encoding='utf-8', timeout=180)
    try: o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: o = dict(_error=(r.stdout + r.stderr)[-500:])
    check('FX-6a. reproduced and fixed: the guardian, a process of its own, checks its 7 settings against the registry without importing the executor (livebot, cexapi, '
          'harvest, execution) or parsing engine.py (the first round did both: a broken executor module silently turned the guardian\'s check off); the check still works '
          '(every_s=0 takes its default, stall_min=0 is recorded)', o.get('mods') == [] and o.get('cache') == ['small'] and o.get('every') == 60 and o.get('bad') == ['every_s', 'stall_min'], o)


sect('FX-6 guardian', fx6)


# ================================================================ FX-4: T3's renewal list
def fx4():
    rt = [dict(route='autonomy', kind='autonomy', acct='main'), dict(route='ai_authority', kind='ai_authority', acct='main', by='authority'), dict(route='swing', kind='swing', acct='main')]
    L1, X1 = AL.classify_routes(rt, consent_rows=[dict(kind='autonomy', how='phrase', t='2026-11-01 10:00:00'), dict(kind='ai_authority', how='phrase', t='2026-11-01 10:00:00'),
                                                  dict(kind='ai_authority', how='click', t='2026-11-20 09:00:00'), dict(kind='swing', how='phrase', t='2026-11-02 10:00:00')])
    L2, X2 = AL.classify_routes(rt, consent_rows=[dict(kind='ai_authority', how='phrase', t='2026-11-21 10:00:00'), dict(kind='ai_authority', how='click', t='2026-11-20 09:00:00'),
                                                  dict(kind='autonomy', how='click', t='2026-11-03 10:00:00')])
    l1, x1, l2, x2 = [x['route'] for x in L1], [x['route'] for x in X1], [x['route'] for x in L2], [x['route'] for x in X2]
    check('FX-4a. reproduced and fixed: a level 2 of the autonomy ladder whose only consent row is the phrase (the authority supplied it to itself in V0.10) is excluded, not '
          'listed as the owner\'s; an AI authority the authority holds whose latest consent row is the owner\'s click (the approve button on its card with the governance '
          'delay off: no governance record) is listed; when the latest row of the kind is the phrase after an older click, it is excluded; a phrase still counts for a kind '
          'the authority never phrased (swing), and an owner\'s click on the ladder is listed',
          l1 == ['ai_authority', 'swing'] and x1 == ['autonomy'] and 'סמכות' in X1[0]['why'] and l2 == ['autonomy'] and x2 == ['ai_authority', 'swing'], dict(l1=l1, x1=x1, l2=l2, x2=x2))


sect('FX-4 renewal list', fx4)


# ================================================================ FX-5: the docs name the persisted section as the code does
def fx5():
    cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); d_ = (cx.get('enforce') or {}).get('_doc', ''); h_ = (cx.get('_doc_V0.11') or {}).get('enforce.guard_persist', '')
    E = mkenv(); E.step(1); g_ = isinstance(E.bot.st.get('guard_state'), dict) and 'causes' in E.bot.st['guard_state']
    check('FX-5a. reproduced and fixed: config.example.json (enforce._doc and the Hebrew _doc_V0.11 entry enforce.guard_persist) names the persisted section \'guard_state\', '
          'as the executor writes it (the first round said \'guard\'); the fix round has its own _doc_V0.11 entry',
          "section 'guard_state' of its state.json" in d_ and "section 'guard' of" not in d_ and '"guard_state"' in h_ and '"guard"' not in h_ and g_
          and 'MB1A fix round' in (cx.get('_doc_V0.11') or {}), (d_[d_.find('guard_persist'):][:120], h_[:120]))


sect('FX-5 docs', fx5)


# ================================================================ FX-1 at the executor, FX-7 set_risk, FX-8 the start-up text, FX-9 off-equivalence
def fx1_bot():
    E = mkenv(); b = E.bot; out = {}
    for k in ('swing_real', 'expect_lift', 'hv_release_gate'):
        r0 = b.set_safety(k, True, ''); r1 = b.set_safety(k, True, REASON); v = b.safe(k); b.set_safety(k, False, REASON)
        out[k] = (r0.get('ok'), r0.get('need_reason'), r0.get('error'), r1.get('ok'), v)
    n0 = b.set_safety('kill_orders_h', 30, '')
    check('FX-1a. reproduced and fixed at the executor: with enforce.registry on, turning on swing_real, expect_lift or hv_release_gate without a reason is refused with '
          'need_reason and a message that names the switch and says turning it on raises risk (the first round: "widening a safety limit"); with the reason it applies; '
          'widening a number names the limit and its values', all(o[0] is False and o[1] is True and k in (o[2] or '') and 'הדלקת' in (o[2] or '') and 'הרחבה של גבול בטיחות' not in (o[2] or '')
                                                                   and o[3] is True and o[4] is True for k, o in out.items())
          and n0.get('need_reason') and 'kill_orders_h' in n0.get('error', '') and '→ 30' in n0.get('error', ''), (out, n0))


def fx7_bot():
    E = mkenv(); b = E.bot
    a = b.set_risk(max_equity_usd=100., max_order_usd=50.); r1 = b.set_risk(max_equity_usd=-5.); c1 = b.cfg.get('max_equity_usd')
    r2 = b.set_risk(max_order_usd=float('nan')); c2 = b.cfg.get('max_order_usd'); r3 = b.set_risk(risk_dial=0.); d3 = b.dial(); r4 = b.set_risk(risk_dial=3.); d4 = b.dial()
    J = [x['data'] for x in journal(E.home) if x['kind'] == 'registry' and (x['data'] or {}).get('op') == 'refused']
    E0 = mkenv(enforce=dict(registry='off')); b0 = E0.bot; b0.set_risk(max_equity_usd=100.); s0 = b0.set_risk(max_equity_usd=-5.)
    Es = mkenv(enforce=dict(registry='shadow')); bs = Es.bot; bs.set_risk(max_equity_usd=100.); ss = bs.set_risk(max_equity_usd=-5.)
    Js = [x['data'] for x in journal(Es.home) if x['kind'] == 'registry' and (x['data'] or {}).get('op') == 'would_refuse']
    check('FX-7a. reproduced and fixed: on the live page a mistyped capital cap (-5) or order cap (NaN) became 0 = no cap (the first round: set_risk took it); now it is refused '
          'with its code and the cap stays; a dial of 0 still becomes 0.05 and a dial of 3 still becomes 1 (the clamp never refuses a save that does not raise risk); '
          'enforce.registry off = stage 0 (the cap is gone), shadow = applied and journaled would_refuse',
          a['ok'] and not r1['ok'] and r1.get('code') == 'bad_value' and c1 == 100. and not r2['ok'] and r2.get('code') == 'bad_type' and c2 == 50. and r3['ok'] and d3 == .05 and r4['ok'] and d4 == 1.
          and {x['key'] for x in J} == {'max_equity_usd', 'max_order_usd'} and s0['ok'] and b0.cfg['max_equity_usd'] == 0. and ss['ok'] and bs.cfg['max_equity_usd'] == 0. and Js,
          (r1, r2, r3, r4, c1, c2, s0, ss))
    ok_b = all(abs(PL.spec('live.' + n)['lo'] - lo) < 1e-12 and abs(PL.spec('live.' + n)['hi'] - hi) < 1e-12 for n, lo, hi in LB.RISK_BOUNDS)
    check('FX-7b. the clamp\'s bounds of the live page\'s limits are the registry\'s declared ranges (one list, LB.RISK_BOUNDS, pinned against policy.LIMITS)', ok_b, LB.RISK_BOUNDS)


def fx8_bot():
    Eb = mkenv(safety=dict(kill_orders_h=0)); ev = [e['text'] for e in Eb.bot.st['events'] if 'ערך לא חוקי' in e['text']]
    check('FX-8a. reproduced and fixed: the start-up warning about an invalid setting sends the owner to the rules page ("כללים ואחוזים", /rules), which sets numbers too, '
          'not to the safety page (on/off buttons only; the first round: "תקן בדף הבטיחות")', ev and '/rules' in ev[0] and 'כללים ואחוזים' in ev[0] and 'תקן בדף הבטיחות' not in ev[0], ev)
    m = AL.diff_he(['bootstrap', 'code', 'frozen', 'restore', 'part:engine', 'part:live:main', 'part:live:acct2'])
    check('FX-8b. the manifest\'s difference names in Hebrew (bootstrap, code, frozen/, restore, the engine\'s settings, an account\'s settings)',
          len(m) == 7 and not any(re.search(r'[a-z]{4,}:|^bootstrap$|^code$', x) for x in m) and m[5].endswith('main') and 'הגדרות המנוע' == m[4], m)


def fx9_bot():
    E = mkenv(); b = E.bot; E.step(2); b.save(); at0 = json.load(open(b.dir + '/state.json', encoding='utf-8'))['guard_state']['at']
    b2 = restart(E, enforce=dict(guard_persist='off')); E.T[0] += 500; b2.save(); g2 = json.load(open(b2.dir + '/state.json', encoding='utf-8')).get('guard_state') or {}
    check('FX-9a. reproduced and fixed: with enforce.guard_persist off, a guard_state section left by an earlier run is written back as it was (stage 0 knows nothing of it); the '
          'first round stamped its time at every write', g2.get('at') == at0 and at0 is not None, (at0, g2.get('at')))
    Es = mkenv(enforce=dict(registry='shadow')); bs = Es.bot; r = bs.set_safety('manage_manual', False, REASON); v = bs.safe('manage_manual', True)
    J = [x['data'] for x in journal(Es.home) if x['kind'] == 'registry' and (x['data'] or {}).get('op') == 'would_accept']
    Eo = mkenv(); ro = Eo.bot.set_safety('manage_manual', False, REASON)
    check('FX-9b. reproduced and fixed: with enforce.registry in shadow a switch stage 0 did not know (manage_manual) stays unknown, as in stage 0, and the acceptance \'on\' '
          'would give is journaled (would_accept); the first round set it; on: it is set', not r['ok'] and 'לא מוכר' in r.get('error', '') and v is True and J and J[-1].get('key') == 'manage_manual'
          and ro['ok'], (r, J[-1:], ro))


sect('FX-1 executor', fx1_bot)
sect('FX-7 set_risk', fx7_bot)
sect('FX-8 texts', fx8_bot)
sect('FX-9 off-equivalence', fx9_bot)


# ================================================================ the real engine
home = EG.make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = EG.import_engine(home)
TGS = []
E.tg = lambda t, *a, **k: TGS.append(str(t))
srv = E.Srv(('127.0.0.1', 0), E.H); port = srv.server_address[1]; E.PORT = port; E.S['port'] = port; E.TOKEN = 'tokMB1x' + 'x' * 25
threading.Thread(target=srv.serve_forever, daemon=True).start()


def req(method, path, body=None):
    h = {'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN} if method == 'POST' else {}
    k = http.client.HTTPConnection('127.0.0.1', port, timeout=120); k.request(method, path, body=None if body is None else json.dumps(body), headers=h); r = k.getresponse(); b = r.read(); k.close()
    return r.status, (json.loads(b) if b[:1] in (b'{', b'[') else b)


def post(path, body): return req('POST', path, body)[1]


PAGE_JS = r"""// control.html's inline scripts with a small DOM: the safety-switch table (sw) is drawn from the given rows and the given keys are clicked in turn
const fs=require('fs');const html=fs.readFileSync(process.argv[2],'utf8');const C=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const scr=[...html.matchAll(/<script(?![^>]*src=)[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]).join('\n;\n');
class El{constructor(tag,id){this.tagName=tag;this.id=id||'';this.children=[];this.style={};this.className='';this._t='';this.dataset={};this.value='';this.checked=false;this.files=[]}
 get textContent(){return this._t+this.children.map(c=>c.textContent).join('')} set textContent(v){this._t=String(v);this.children=[]}
 set innerHTML(v){this._t=''} get innerHTML(){return ''} append(...c){this.children.push(...c)} appendChild(c){this.children.push(c);return c} replaceChildren(...c){this.children=[...c]}
 setAttribute(){} addEventListener(){} querySelectorAll(){return []} querySelector(){return null} remove(){} focus(){} get classList(){return {add(){},remove(){},toggle(){},contains:()=>false}}}
const E={};for(const m of html.matchAll(/<(\w+)[^>]*\sid="([A-Za-z0-9_]+)"/g))E[m[2]]=new El(m[1].toLowerCase(),m[2]);
global.document={getElementById:i=>E[i]||(E[i]=new El('div',i)),createElement:t=>new El(t),createElementNS:(n,t)=>new El(t),querySelectorAll:()=>[],querySelector:()=>null,body:new El('body'),addEventListener(){}};
global.window={addEventListener(){}};global.location={hash:'',search:'',pathname:'/control'};global.setInterval=()=>0;global.setTimeout=()=>0;global.localStorage={getItem:()=>null,setItem(){}};
global.confirm=()=>true;global.alert=()=>{};
const POSTS=[],BOXES=[],N={};
global.fetch=async(u,o)=>{u=String(u);if(u.includes('/api/switch_set')){const b=JSON.parse(o.body);POSTS.push(b);const L=C.answers[b.key]||[{ok:true}];const i=N[b.key]=(N[b.key]||0);N[b.key]++;const a=L[Math.min(i,L.length-1)];
  return {status:200,ok:true,json:async()=>Object.assign({value:b.value},a)}}
 if(u.includes('/api/switches'))return {status:200,ok:true,json:async()=>({ok:true,rows:C.rows,note:''})};return {status:200,ok:true,json:async()=>({})}};
process.on('unhandledRejection',e=>{console.log(JSON.stringify({unhandled:String(e)}));process.exit(3)});
try{(0,eval)(scr)}catch(e){console.log(JSON.stringify({evalerr:String(e)}));process.exit(2)}
window.reasonBox=async(k,on)=>{BOXES.push([k,!!on]);return C.reason};
(async()=>{for(let i=0;i<6;i++)await new Promise(r=>setImmediate(r));E.swall.checked=true;await sw();const out={clicked:[]};
 for(const k of C.click){const tr=E.sw.children.find(t=>t.children[0]&&t.children[0].textContent.split(' ')[0]===k);if(!tr){out.clicked.push([k,'no row']);continue}
  const bt=tr.children[tr.children.length-1].children.find(x=>x.tagName==='button');if(!bt){out.clicked.push([k,'no button']);continue}out.clicked.push([k,bt.textContent]);await bt.onclick();
  for(let i=0;i<4;i++)await new Promise(r=>setImmediate(r))}
 out.posts=POSTS;out.boxes=BOXES;out.msg=E.msg?E.msg.textContent:null;console.log(JSON.stringify(out))})();
"""


def page_run(rows, click, answers=None, reason=REASON):
    d = tempfile.mkdtemp(prefix='mb1page_'); EG.HOMES.append(d); js = os.path.join(d, 'p.js'); cf = os.path.join(d, 'c.json')
    open(js, 'w', encoding='utf-8').write(PAGE_JS); json.dump(dict(rows=rows, click=click, answers=answers or {}, reason=reason), open(cf, 'w', encoding='utf-8'), ensure_ascii=False, default=str)
    r = subprocess.run([NODE, js, os.path.join(APP, 'control.html'), cf], capture_output=True, text=True, encoding='utf-8', timeout=120)
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return dict(_error=(r.stdout + r.stderr)[-600:])


def fx1_engine():
    b = E.LVB; keys = ('swing_real', 'expect_lift', 'hv_release_gate')
    for k in keys: b.cfg.setdefault('safety', {})[k] = False
    rs = {k: E.safety_switch_set(dict(scope='live', key=k, value=True, reason='')) for k in keys}
    check('FX-1b. reproduced on the engine\'s setter (the verifier\'s run): with the defaults, swing_real, expect_lift and hv_release_gate turned on with an empty reason (what '
          'the control page sent) are refused; the answer now carries need_reason and names the switch (the first round: "widening a safety limit", no need_reason)',
          all(r.get('ok') is False and r.get('need_reason') is True and k in r.get('error', '') and 'הדלקת' in r.get('error', '') for k, r in rs.items()), rs)
    _, V = req('GET', '/api/switches'); rows = {r['key']: r for r in V.get('rows') or [] if r.get('scope') == 'live'}
    reg0 = E.conf.setdefault('enforce', {}).get('registry'); E.conf['enforce']['registry'] = 'off'; Voff = E.safety_switches_view(); E.conf['enforce']['registry'] = reg0 if reg0 is not None else 'on'
    check('FX-1c. GET /api/switches says which switches need a reason to be turned on (reason_on: the three whose ON raises risk, under enforce.registry on), with each '
          'row\'s direction of risk; kill_switch (ON lowers risk) does not; with the registry off none does (stage 0: "on applies at once")',
          all(rows.get(k, {}).get('reason_on') is True and rows[k].get('risk') == 'on' for k in keys) and rows.get('kill_switch', {}).get('reason_on') is False
          and not any(r.get('reason_on') for r in Voff['rows']) and all(k in V.get('note', '') for k in keys), {k: rows.get(k) for k in keys + ('kill_switch',)})
    if not NODE: print('NOTE: node is not installed: FX-1d/e (the control page in a DOM) not run'); return
    R_ = [dict(rows[k], now=False) for k in keys] + [dict(rows['kill_switch'], now=False), dict(rows['kill_switch'], key='one_gate', now=True, reason_on=False, risk='off')]
    o = page_run(R_, list(keys) + ['kill_switch', 'one_gate'])
    P = {p['key']: p for p in o.get('posts') or []}; B = o.get('boxes') or []
    check('FX-1d. reproduced and fixed on the control page (its script in a DOM, fed by the real /api/switches rows): clicking "הדלק" on swing_real, expect_lift and '
          'hv_release_gate opens the reason box (worded for turning on) and sends the typed reason (the first round sent reason \'\' without asking); "הדלק" on kill_switch '
          'sends at once without asking; "כבה" still asks (worded for turning off)',
          all(P.get(k, {}).get('reason') == REASON and P[k].get('value') is True and [k, True] in B for k in keys) and P.get('kill_switch', {}).get('reason') == ''
          and ['kill_switch', True] not in B and P.get('one_gate', {}).get('reason') == REASON and ['one_gate', False] in B and P['one_gate'].get('value') is False, o)
    res = {k: E.safety_switch_set(P[k]) for k in keys if k in P}; now = {k: b.safe(k) for k in keys}
    for k in keys: b.set_safety(k, False, REASON)
    check('FX-1e. end to end: what the page now sends for each of the three switches is accepted by the engine\'s setter and the switch is on (the owner can turn them on '
          'from the control page again)', len(res) == 3 and all(r.get('ok') for r in res.values()) and all(now.values()), (res, now))
    o2 = page_run([dict(rows['swing_real'], now=False, reason_on=False)], ['swing_real'], answers=dict(swing_real=[dict(ok=False, need_reason=True, error='x'), dict(ok=True)]))
    P2 = o2.get('posts') or []
    check('FX-1f. a page whose rows do not say reason_on (a server of the first round) still gets there: the answer need_reason opens the box once and the switch is sent '
          'again with the reason', len(P2) == 2 and P2[0].get('reason') == '' and P2[1].get('reason') == REASON and o2.get('boxes') == [['swing_real', True]], o2)
    c_ = src('control.html')
    check('FX-1g. the page\'s reason box is worded for the direction (turn on: "למה להדליק", its button "הדלק"; turn off as before: "למה לכבות", "כבה")',
          'למה להדליק את' in c_ and 'למה לכבות את' in c_ and "on?'הדלק':'כבה'" in c_)


def fx2_engine():
    E.TRAIL['t'] = 0; E.trail_boot(); E.trail_approve(dict(confirm=CNSN.CLICK)); E.TRAIL['t'] = 0; r0 = E.trail_tick()
    n0 = len(journal(home)); t0 = len(TGS)
    a = post('/api/accounts/add', dict(name='acct2', label='acct2', kind='spot')); E.TRAIL['t'] = 0; r1 = E.trail_tick()
    W1 = [x for x in journal(home)[n0:] if x['kind'] in ('would_halt', 'would_wait')]; A1 = [x for x in AL.approvals(home) if x['kind'] == 'account_add']
    M1 = AL.m_load(home); n1 = len(journal(home))
    rm = post('/api/accounts/remove', dict(name='acct2', confirm='מחק')); E.TRAIL['t'] = 0; r2 = E.trail_tick()
    W2 = [x for x in journal(home)[n1:] if x['kind'] in ('would_halt', 'would_wait')]; A2 = [x for x in AL.approvals(home) if x['kind'] == 'account_remove']; M2 = AL.m_load(home)
    tg_ = [t for t in TGS[t0:] if 'צל' in t and 'השתנו' in t]
    check('FX-2a. reproduced and fixed: an account added on the page (POST /api/accounts/add) writes its approval and its manifest part in the same step, so the hourly check '
          'says ok (the first round: would_halt "a change by another path", a phone message, manifest_would in every live account); removing it (its approval) takes the part '
          'out of the approved baseline; no would-record and no message either way',
          (r0 or {}).get('state') == 'ok' and a.get('ok') and (r1 or {}).get('state') == 'ok' and not W1 and A1 and A1[-1]['by'] == 'user' and 'live:acct2' in M1['approved']['parts']
          and rm.get('ok') and (r2 or {}).get('state') == 'ok' and not W2 and A2 and 'live:acct2' not in M2['approved']['parts'] and 'live:main' in M2['approved']['parts'] and not tg_,
          dict(p1=sorted(M1['approved']['parts']), p2=sorted(M2['approved']['parts']), A1=len(A1), A2=len(A2), r0=r0, r1=r1, r2=r2, W1=[x['data'] for x in W1], W2=[x['data'] for x in W2], tg=tg_, a=a, rm=rm))


def fx4_engine():
    L0 = copy.deepcopy({k: E.LOOP.st.get(k) for k in ('envelope', 'autonomy', 'authority')}); cfg0 = E.LOOP.cfg.get('ladder')
    try:
        E.LOOP.st['envelope'] = dict(E.LOOP.st.get('envelope') or {}, on=True); E.LOOP.cfg['ladder'] = True
        E.LOOP.st['autonomy'] = dict(level=2, confirmed_at='2026-11-02 09:00', steps={}); E.LOOP.st.setdefault('authority', {}).update(on=True, at='2026-11-02 09:00'); E.LOOP.st['authority'].pop('on_reduce_only', None)
        by1 = [r for r in E.renewal_routes() if r['kind'] == 'autonomy']; own1 = E.AUTH._ladder_own(); lv1 = E.LOOP.level()
        E.LOOP.st['autonomy'] = dict(level=2, confirmed_at='2026-11-05 14:30', steps={})
        by2 = [r for r in E.renewal_routes() if r['kind'] == 'autonomy']; own2 = E.AUTH._ladder_own(); lv2 = E.LOOP.level()
    finally:
        for k, v in L0.items():
            if v is None: E.LOOP.st.pop(k, None)
            else: E.LOOP.st[k] = v
        E.LOOP.cfg['ladder'] = cfg0
    check('FX-4b. reproduced and fixed: the renewal list (built at the first V0.11 start, before the authority\'s daily lowers the ladder) marks a level 2 the authority set '
          '(confirmed at the minute of its "on") as the authority\'s (by authority), and one the owner confirmed at another time not; the daily still lowers only the '
          'authority\'s (the same test, read only: AUTH.ladder_by_authority)', by1 and by1[0].get('by') == 'authority' and by2 and by2[0].get('by') is None and own1 and lv1 == 1
          and own2 == [] and lv2 == 2, (by1, by2, own1, lv1, own2, lv2))


def fx7_engine():
    b = E.LVB; b.set_risk(max_order_usd=50., max_equity_usd=500., risk_dial=.8); n0 = len(journal(home))
    w = post('/api/live/risk?acct=main', dict(acct='main', max_order_usd=200., risk_dial=.8, max_equity_usd=500.)); c1 = b.cfg.get('max_order_usd')
    W1 = [x['data'] for x in journal(home)[n0:] if x['kind'] == 'would_wait' and (x['data'] or {}).get('scope') == 'risk']; n1 = len(journal(home))
    t = post('/api/live/risk?acct=main', dict(acct='main', max_order_usd=100., risk_dial=.8)); W2 = [x for x in journal(home)[n1:] if x['kind'] == 'would_wait']
    check('FX-7c. reproduced and fixed: widening the order cap on the live page (50 -> 200, POST /api/live/risk) with enforce.switch_gov in shadow (the default) applies at once, '
          'as stage 0, and journals the 24-hour wait it would have made (would_wait, scope risk, with the values); tightening (200 -> 100) records nothing (the first round: '
          'no record at all)', w.get('ok') and c1 == 200. and len(W1) == 1 and W1[0].get('key') == 'max_order_usd' and W1[0].get('was') == 50. and W1[0].get('value') == 200.
          and t.get('ok') and not W2, (w, W1, t))
    E.conf['enforce']['switch_gov'] = 'on'
    try:
        p = post('/api/live/risk?acct=main', dict(acct='main', max_order_usd=300., risk_dial=.5, max_equity_usd=500.)); c2 = (b.cfg.get('max_order_usd'), b.dial())
        G = E._gov_load(); q = dict((G.get('pending') or {}).get('risk:main') or {})
        if q: G['pending']['risk:main']['at'] = time.time() - 1; E._gov_save(G)
        E.gov_tick(); c3 = b.cfg.get('max_order_usd')
        S_ = E.ACM.settings('main')
    finally: E.conf['enforce']['switch_gov'] = 'shadow'
    check('FX-7d. with enforce.switch_gov on, widening the order cap (100 -> 300) waits the governance delay as the request risk:main (cancellable on the control page) while the '
          'rest of the same save (the dial lowered to 0.5) applies at once; when it comes due the cap is applied by the same setter and saved in the account\'s settings',
          p.get('ok') and p.get('pending') and c2 == (100., .5) and (q.get('args') or {}).get('values') == {'max_order_usd': 300.} and c3 == 300. and S_.get('max_order_usd') == 300.,
          (p, c2, q, c3, S_))
    b.set_risk(max_order_usd=0., max_equity_usd=0., risk_dial=1.)


def fx8_engine():
    b = E.LVB; E.trail_approve(dict(confirm=CNSN.CLICK)); t0 = len(TGS)
    b.cfg.setdefault('safety', {})['kill_orders_h'] = 77; E.TRAIL['t'] = 0; r = E.trail_tick(); b.cfg['safety'].pop('kill_orders_h', None)
    msg = [t for t in TGS[t0:] if 'השתנו' in t]; cv = E.control_view()['state']['manifest']
    check('FX-8c. reproduced and fixed: a change by another path (a hand edit of the account\'s settings) is told on the phone and on the control page in Hebrew ("הגדרות החשבון '
          'main"), not as the raw code "part:live:main"; the raw list stays in pending for the page\'s logic', (r or {}).get('would') == 'halt' and msg and 'part:' not in msg[-1]
          and 'הגדרות החשבון main' in msg[-1] and cv.get('pending') == ['part:live:main'] and cv.get('pending_he') == ['הגדרות החשבון main'] and '(s.pending_he||s.pending)' in src('control.html'),
          (r, msg[-1:], cv))
    E.trail_approve(dict(confirm=CNSN.CLICK))


def fx9_engine():
    reg0 = E.conf['enforce'].get('registry'); E.conf['enforce']['registry'] = 'shadow'; n0 = len(journal(home))
    try: r = E.safety_switch_set(dict(scope='engine', key='view_workers', value=3, reason=REASON))
    finally: E.conf['enforce']['registry'] = reg0 if reg0 is not None else 'on'
    J = [x['data'] for x in journal(home)[n0:] if x['kind'] == 'registry' and (x['data'] or {}).get('op') == 'would_accept']
    r1 = E.safety_switch_set(dict(scope='engine', key='view_workers', value=0, reason=REASON))
    check('FX-9c. the engine\'s setter: with enforce.registry in shadow an engine switch stage 0 did not list (view_workers) stays unknown, with a would_accept record (the first '
          'round set it in shadow); on: it is known and checked (0 refused, bad_value)', not r.get('ok') and 'לא מוכר' in r.get('error', '') and J and r1.get('code') == 'bad_value', (r, J, r1))


sect('FX-1 engine and page', fx1_engine)
sect('FX-2 accounts', fx2_engine)
sect('FX-4 engine', fx4_engine)
sect('FX-7 engine', fx7_engine)
sect('FX-8 engine', fx8_engine)
sect('FX-9 engine', fx9_engine)
try: srv.shutdown()
except Exception: pass
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
