"""9.9.3 engine tests: a shared helper (not a test itself). A throwaway bot folder (the package's app/ and frozen/, config.example.json
with overrides) and the real engine module imported from it, without starting its loops: no internet, no keys, no orders."""
import os, sys, json, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE)
FAILS = []; HOMES = []


def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600], flush=True); (None if cond else FAILS.append(name))


def make_home(cfg=None, frozen_edit=None):
    h = tempfile.mkdtemp(prefix='e993_'); HOMES.append(h)
    shutil.copytree(f'{PKG}/app', f'{h}/app', ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(f'{PKG}/frozen', f'{h}/frozen', ignore=shutil.ignore_patterns('__pycache__'))
    for d in ('data/historical', 'data/updates', 'data/collect', 'state', 'secrets', 'learn'): os.makedirs(f'{h}/{d}', exist_ok=True)
    c = json.load(open(f'{PKG}/config.example.json', encoding='utf-8'))
    for k, v in (cfg or {}).items():
        if isinstance(v, dict) and isinstance(c.get(k), dict): c[k].update(v)
        else: c[k] = v
    json.dump(c, open(f'{h}/config.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if frozen_edit: frozen_edit(h)
    return h


def import_engine(home):
    os.environ['BOT_HOME'] = home; sys.path.insert(0, home + '/app'); sys.argv = ['engine.py']
    import engine as E
    return E


def done():
    for h in HOMES: shutil.rmtree(h, ignore_errors=True)
    print(f'FAILED {len(FAILS)}: {FAILS}' if FAILS else 'FAILED: 0')
    sys.exit(1 if FAILS else 0)
