"""9.9.24: the run that research_9.9.24/PREREG.md registered. Reads the built store (data/hist/btc.sqlite) read-only and writes
research_9.9.24/out/. No network, no key. Usage: python research_9.9.24/r9924.py [home]   (home = the bot's folder; default: the parent)."""
import os, sys, json, time
here = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(here); sys.path.insert(0, os.path.join(ROOT, 'app'))
import histstore as HS, costs as CO, measure as ME, learn28 as L28, candlex as CX, stamp as SP, tf28 as TF, replay as RP

def main(home=None):
    home = home or ROOT; out = os.path.join(here, 'out'); os.makedirs(out, exist_ok=True); T = {}; t00 = time.time()
    def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
    def put(name, v):
        with open(os.path.join(out, name), 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, indent=1, default=str)
    S = HS.Store(HS.path_of(home), ro=True); C = CO.Costs()                 # the registered costs: 0.25% a side, assumed slippage
    t = time.time(); st = S.stats(); put('store.json', st); T['stats'] = round(time.time() - t, 1); log('store', st.get('minutes'), 'minutes')
    t = time.time(); b = HS.basis(S); put('basis.json', b); T['basis'] = round(time.time() - t, 1); log('basis done')
    put('costs.json', dict(view=C.view(), audit=CO.audit(C)))
    t = time.time(); m = ME.run(S, C, out_dir=os.path.join(out, 'measure'), log=log); T['measure'] = round(time.time() - t, 1); log('measure done', T['measure'])
    t = time.time(); l = L28.run(S, C, out_dir=os.path.join(out, 'learn28'), log=log); T['learn28'] = round(time.time() - t, 1); log('learn28 done', T['learn28'])
    t = time.time(); c = CX.build(S, out_dir=os.path.join(out, 'candlex'), log=log); T['candlex'] = round(time.time() - t, 1); log('candlex done', T['candlex'])
    stp = SP.for_plan(m, store_ok=True); put('stamp.json', stp)
    # the vault, once, after everything else is on disk (PREREG section 2)
    vh = os.path.join(out, 'vault'); os.makedirs(os.path.join(vh, 'state'), exist_ok=True); R = RP.Replay(vh, version='9.9.24')
    t = time.time(); v = ME.vault_once(S, m, R, C); put('vault.json', v); T['vault'] = round(time.time() - t, 1)
    put('timing.json', dict(seconds=T, total=round(time.time() - t00, 1), python=sys.version.split()[0])); log('all done', T)

if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else None)
