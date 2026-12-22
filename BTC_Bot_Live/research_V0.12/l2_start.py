"""research_V0.12 batch L2, first script (PREREG-2 section 3 "Rules"; carry.md 2.1): verify the pinned PREREG hash, then copy V0.11's
four library files into research_V0.12 and record their hashes in out/lib_provenance.csv (with out/lib_provenance.sha256).

Runs once. It refuses to overwrite a library file that already exists in research_V0.12 unless that file is still byte-identical to its
V0.11 source (then it only records it), and it refuses to run again once out/lib_provenance.csv exists (only the single final run of a
component writes to out/). No git command, no network, nothing outside research_V0.12 is written; research_V0.11 is only read."""
import csv, hashlib, io, os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'research_V0.11')
OUT = os.path.join(HERE, 'out')
FILES = ('lib.py', 'lib_stats.py', 'lib_engine.py', 'lib_power.py')


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def check_prereg():
    """header item (2) of PREREG-2: the first script of L2 only verifies the pinned hash (no git)"""
    want = open(os.path.join(OUT, 'prereg.sha256')).read().split()[0]
    have = sha256_file(os.path.join(HERE, 'PREREG.md'))
    if want != have: raise SystemExit(f'PREREG.md does not match out/prereg.sha256 ({have[:16]} vs {want[:16]}): nothing is run')
    return have


def main():
    prereg = check_prereg()
    prov = os.path.join(OUT, 'lib_provenance.csv')
    if os.path.exists(prov): raise SystemExit('out/lib_provenance.csv exists: the start step already ran (it runs once)')
    rows = []; utc = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    for f in FILES:
        s = os.path.join(SRC, f); d = os.path.join(HERE, f); hs = sha256_file(s)
        if os.path.exists(d):
            if sha256_file(d) != hs: raise SystemExit(f'{f} already exists in research_V0.12 and differs from its V0.11 source: not overwritten')
            action = 'present, identical'
        else:
            shutil.copyfile(s, d); action = 'copied'
        hd = sha256_file(d)
        rows.append(dict(file=f, source=f'research_V0.11/{f}', source_sha256=hs, copy=f'research_V0.12/{f}', copy_sha256_at_start=hd,
                         identical=hd == hs, bytes=os.path.getsize(d), action=action, utc=utc))
    if not all(r['identical'] for r in rows): raise SystemExit('a copy differs from its source')
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator='\n'); w.writeheader(); w.writerows(rows)
    data = buf.getvalue().encode()
    with open(prov + '.tmp', 'wb') as fh: fh.write(data)
    os.replace(prov + '.tmp', prov)
    with open(os.path.join(OUT, 'lib_provenance.sha256'), 'w') as fh: fh.write(f'{hashlib.sha256(data).hexdigest()}  out/lib_provenance.csv\n')
    print('[L2 start] PREREG', prereg[:16], 'matches out/prereg.sha256')
    for r in rows: print('[L2 start]', r['file'], r['action'], r['source_sha256'][:16], 'identical', r['identical'])
    print('[L2 start] wrote out/lib_provenance.csv and out/lib_provenance.sha256')


if __name__ == '__main__':
    main()
