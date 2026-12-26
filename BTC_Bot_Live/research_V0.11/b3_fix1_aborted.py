"""research_V0.11 batch B3, fix round 1: status lines for the 4 B3.3 fix-round registrations of the aborted first attempt.

The first 'python3 b3_fix1.py run' (2026-12-17 04:16:29 UTC) registered the 4 B3.3 fix-round variants and then stopped at the script's own
model-hash check before any arm was computed: b3_sleeves.freeze_models(write=False) returns no hash, so the check compared None with the
registered hashes (a bug in b3_fix1.py, not a model difference). The check was corrected (b3_fix1.model_hashes) and the run repeated at
04:17:06 under new keys (the key hashes the code files). The aborted registrations stay in the register and in every DSR N (they are
counted, conservatively); this script only adds an 'archived' status line to each, so the register says that they produced no outcome.
Usage: python3 b3_fix1_aborted.py (once)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

ABORTED = {'B3.3-crashbuy-A': '2f4076617ebfcbaaeb5ec4e1c99be1060ce4f050c729c5bfeecdadc8682a4d39',
           'B3.3-crashbuy-B': '5c9cba24820740518d1b52a077453c39d0b711e650835b21a3f5c0795390ebd9',
           'B3.3-ladder-A': '0e9236f2dc525502c37c529c891300126afe9abc9ffcd5faaa861aa3470713fc',
           'B3.3-ladder-B': 'd57edffa25b1c0870bffeb9ae2611fe455db1909144e6f0beff0edb30f6bcd6a'}
NOTE = ('aborted: the first fix-round attempt stopped at its own model-hash check (a bug in b3_fix1.py) before any arm was computed; '
        'repeated under new keys at 04:17:06; this registration produced no outcome and stays counted in N')

def main():
    lib.check_prereg(); REG = lib.register()
    rows = REG.T.rows()
    for arm, k in ABORTED.items():
        mine = [r for r in rows if r.get('key') == k]
        if not mine or mine[0].get('status') != 'registered' or '-fix1' not in mine[0].get('name', ''): raise SystemExit(f'unexpected register state for {arm} {k[:16]}')
        if any(r.get('status') == 'archived' for r in mine): print('already archived', arm); continue
        REG.update(k, 'archived', note=NOTE); print('archived', arm, k[:16])

if __name__ == '__main__': main()
