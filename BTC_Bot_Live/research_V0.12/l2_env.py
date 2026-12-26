"""research_V0.12 batch L2: write the package versions to out/env.json (with out/env.sha256) once, and assert them (PREREG-2 section 3,
systemic fixes; carry.md 2.1 "Versions"; L2 acceptance K6). Every later V0.12 batch calls lib.check_env() before it runs.

Runs once: it refuses to run again once out/env.json exists. No git command, no network."""
import hashlib, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib


def main():
    lib.check_prereg()
    p = os.path.join(lib.OUT, 'env.json')
    if os.path.exists(p): raise SystemExit('out/env.json exists: the versions were already written (this step runs once)')
    v = lib.env_versions()
    rec = dict(python=v['python'], packages=v['packages'], prereg_observed=lib.ENV_DESIGN,
               equal_to_prereg={k: v['packages'].get(k) == x for k, x in lib.ENV_DESIGN.items()},
               note='asserted by every V0.12 batch (lib.check_env); PREREG-2 section 3 lists the versions observed while designing',
               utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    data = (json.dumps(rec, indent=1, sort_keys=True) + '\n').encode()
    with open(p + '.tmp', 'wb') as f: f.write(data)
    os.replace(p + '.tmp', p)
    with open(os.path.join(lib.OUT, 'env.sha256'), 'w') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  out/env.json\n')
    lib.check_env()
    print('[L2 env] python', rec['python'], rec['packages'])
    print('[L2 env] equal to the versions PREREG-2 section 3 observed:', rec['equal_to_prereg'])
    print('[L2 env] wrote out/env.json and out/env.sha256; lib.check_env() passed')


if __name__ == '__main__':
    main()
