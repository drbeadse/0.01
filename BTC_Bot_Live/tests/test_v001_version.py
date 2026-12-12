"""V0.01: a new numbering after 9.9.24 (the name stays "בוט ביטקוין"). The package, every page and the glossary say V0.01; the
upgrade in place orders the new series after every old version, so 9.9.24 -> V0.01 is an upgrade and V0.01 -> 9.9.24 is refused."""
import os, sys, json, re, glob, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import upgrade as UPG
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, '' if c else str(i)[:400]); (None if c else fails.append(n))

pkg = os.path.abspath(os.path.join(here, '..'))
eng = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()

# ---- 1. the version itself
check('1a. the package is V0.01', "PKG='BTC_Bot_Live_v0.01.zip'" in eng and UPG.version_of(pkg) == '0.01', UPG.version_of(pkg))
pages = sorted(glob.glob(os.path.join(APP, '*.html'))); nav = [p for p in pages if 'id="ui-ver"' in open(p, encoding='utf-8').read()]
check('1b. every page with the menu shows V0.01, none an old number', len(nav) >= 45 and all('id="ui-ver">V0.01<' in open(p, encoding='utf-8').read() for p in nav),
      [os.path.basename(p) for p in nav if 'id="ui-ver">V0.01<' not in open(p, encoding='utf-8').read()])
check('1c. the name in the menu is still "בוט ביטקוין"', all('בוט ביטקוין <span class="ver" id="ui-ver">V0.01</span>' in open(p, encoding='utf-8').read() for p in nav))
check('1d. the glossary is V0.01', json.load(open(os.path.join(APP, 'glossary.json'), encoding='utf-8'))['version'] == 'V0.01')
ui = open(os.path.join(APP, 'ui.js'), encoding='utf-8').read()
check('1e. the live chip writes "V0.01", not the bare "0.01", over the header', "/^0\\./.test(d.version) ? 'V' + d.version : d.version" in ui)
vis = [os.path.basename(p) for p in pages + [os.path.join(APP, 'x28.js')] if re.search(r'[֐-׿][^<>\n]{0,80}9\.9\.24|9\.9\.24[^<>\n]{0,80}[֐-׿]', re.sub(r'/\*.*?\*/', '', open(p, encoding='utf-8').read(), flags=re.S))]
check('1f. no page and not the shared card shows "9.9.24" as the current version', not vis, vis)

# ---- 2. the order of versions
K = UPG.vkey
check('2a. V0.01 is later than every old version', all(K('0.01') > K(v) for v in ('9.9.24', '9.9.23', '9.9', '8.0', '7.6')))
check('2b. within the new series: 0.02 > 0.01, 0.10 > 0.09', K('0.02') > K('0.01') and K('0.10') > K('0.09'))
check('2c. within the old series as before: 9.9.24 > 9.9.23 > 9.9.9 > 9.9', K('9.9.24') > K('9.9.23') > K('9.9.9') > K('9.9'))
check('2d. "V0.01" with the letter is the same as "0.01"; unknown stays lowest', K('V0.01') == K('0.01') and K('?') < K('7.6') and K(None) < K('0.01'))

# ---- 3. upgrade in place from a 9.9.24 folder, and the refusal backwards
root = tempfile.mkdtemp(prefix='t001_')
def fake(name, v):
    d = f'{root}/{name}/BTC_Bot_Live'; os.makedirs(f'{d}/app'); os.makedirs(f'{d}/secrets'); os.makedirs(f'{d}/state/live'); os.makedirs(f'{d}/learn')
    open(f'{d}/app/engine.py', 'w').write(f"PKG='BTC_Bot_Live_v{v}.zip'\n"); open(f'{d}/app/old_only.py', 'w').write('x')
    open(f'{d}/secrets/cex_keys.json', 'w').write('{"key":"K1","secret":"S1"}')
    json.dump({'mode': 'live', 'started_at': 1}, open(f'{d}/state/live/state.json', 'w')); json.dump({'port': 8765}, open(f'{d}/config.json', 'w'))
    return d
old = fake('BTC_Bot_Live_v9.9.24', '9.9.24')
msgs = []; rc = UPG.upgrade_in_place(pkg, old, yes=True, out=msgs.append)
check('3a. 9.9.24 -> V0.01 is an upgrade: the old folder now runs V0.01', rc == 0 and UPG.version_of(old) == '0.01', (rc, msgs[:3]))
check('3b. keys, state and config are kept; the 9.9.24 program is kept aside', os.path.exists(f'{old}/secrets/cex_keys.json') and json.load(open(f'{old}/state/live/state.json'))['mode'] == 'live'
      and any(n.startswith('app_before_9.9.24') for n in os.listdir(old)) and not os.path.exists(f'{old}/app/old_only.py'), os.listdir(old))
back = fake('BTC_Bot_Live_v9.9.24b', '9.9.24'); newer = fake('BTC_Bot_Live_v0.01', '0.01')
msgs = []; rc2 = UPG.upgrade_in_place(back, newer, yes=True, out=msgs.append)
check('3c. V0.01 -> 9.9.24 is refused ("not going backwards"), the folder untouched', rc2 == 2 and UPG.version_of(newer) == '0.01' and any('לא משדרג אחורה' in m for m in msgs), (rc2, msgs))
shutil.rmtree(root, ignore_errors=True)

print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
