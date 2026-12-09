"""9.9: the package's own check on the user's computer (CHECK.cmd runs it). Runs tests/run_all.py (mock servers on 127.0.0.1 only: no
internet, no keys, no real orders) and writes app/test_results.json {file: {pass, fail}, _total, _failed, _made}, which the "ready" page
reads. Prints the summary; nothing secret is read or written."""
import json, os, re, subprocess, sys, time
home = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(timeout=3600):
    r = subprocess.run([sys.executable, '-X', 'utf8', os.path.join('tests', 'run_all.py')], cwd=home, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    out = {}
    for l in r.stdout.splitlines():
        m = re.match(r'^(test_\w+\.py)\s+exit (\d+)\s+pass\s+(\d+)\s+fail (\d+)', l.strip())
        if m: out[m.group(1)] = {'pass': int(m.group(3)), 'fail': int(m.group(4)) + (1 if m.group(2) != '0' and m.group(4) == '0' else 0)}
    out['_made'] = time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()); out['_total'] = sum(v['pass'] for k, v in out.items() if not k.startswith('_'))
    out['_failed'] = sum(v['fail'] for k, v in out.items() if not k.startswith('_')); out['_files'] = sum(1 for k in out if not k.startswith('_'))
    tmp = os.path.join(home, 'app', 'test_results.json.tmp'); json.dump(out, open(tmp, 'w', encoding='utf-8'), indent=1); os.replace(tmp, os.path.join(home, 'app', 'test_results.json'))
    return r, out


if __name__ == '__main__':
    r, out = run()
    print(r.stdout[-6000:])
    print(f"\n{out['_files']} files, {out['_total']} checks passed, {out['_failed']} failed. Written to app\\test_results.json (the Ready page shows it).")
    sys.exit(0 if out['_failed'] == 0 and r.returncode == 0 else 1)
