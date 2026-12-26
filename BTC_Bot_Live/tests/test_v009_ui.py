"""V0.10 (the user's report on V0.09, 13.12): "the range harvest has no confirmation to click to turn it on in real money, and on the control
page the buttons do not really work". A browser test of the real engine (app/engine.py) against local mocks only (Bitstamp REST, CEX.IO,
the web sources; no internet, no keys, no real orders), driven in Chromium through Node Playwright.

Checks:
  /live 8.1   the real-money confirmation is there and is asked (also after the harvest was real once and was paused: confirmed=true in state,
              where V0.09 hid the row and the mode button sent no approval), accepting it sends the approval, and the answer is shown: with no
              budget the page says so before the approval window and sends nothing (the server refuses it too, not 24 hours later), waiting
              with its time (the 24-hour governance), the same time on a second click
              (the clock is not restarted), applied when it comes due, cancelled (the panel at once, the history names the page); a saved mode
              or budget does not jump back on screen. The default capital (no capital cap): the core spends the free dollars on BTC first, the
              request is still accepted, its budget is set aside while it waits (the core frees it), and it applies when it comes due.
  /control    every button gets an answer the page shows (a note on screen, the row, the line at the top): done, waiting with its time,
              nothing to do, or the server's error; the halts after "turn off all real money" are shown (the rows and the top card); the
              performance row shows from when it measures; no page errors, no refused POST.
  round 3     (the verifier) the AI authority that cannot apply when due is refused when asked, on the page and on the server; a waiting
              harvest request ends with "turn off all real money" and with the emergency sale (nothing is set aside again after the sale),
              and one that comes due while the trading is stopped is not applied and says why (the row too); the sale with the account
              off is refused cleanly, with no halt left and an approval window that says so; the resume refusal names the click, not the
              old phrase; the approval window of "real money on" shows the real balance right after the keys are saved.
  round 4     (the final verifier) the harvest with no budget is refused on /live before the approval window (nothing sent; the server
              refuses it too); a due request that is tried again every minute is shown as retrying, why and until when, on /live (the
              harvest panel) and on /control (the row and the governance table).
Prints PASS/FAIL lines and "FAILED: N"; exit 1 on a failure. "SKIP: playwright/chromium not available" (exit 0) without Node Playwright.
Ports 8811 (engine), 8911 (Bitstamp mock), 9011 (CEX.IO mock), 9111 (web mock); V009UI_PORT moves them."""
import sys, os, json, time, math, shutil, tempfile, subprocess, threading, gzip, urllib.request, re, signal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE)
def base_port():
    """8811 as before; another base when one of its ports is taken (a second copy of this file runs on the same computer). A fifth port, base + 400, stays taken until this copy ends, so a copy that
    starts a few seconds later does not choose the same base before the four are in use"""
    import socket
    for b_ in [8811] + [8811 + 7 * k for k in range(1, 14)]:
        k_ = socket.socket()
        try:
            k_.bind(('127.0.0.1', b_ + 400)); k_.listen(1)
            for p_ in (b_, b_ + 100, b_ + 200, b_ + 300):
                with socket.socket() as s_: s_.bind(('127.0.0.1', p_))
            base_port.held = k_; return b_
        except OSError: k_.close()
    return 8811
PORT = int(os.environ.get('V009UI_PORT') or base_port()); RP, CP, WP = PORT + 100, PORT + 200, PORT + 300
T_START = time.time()
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:900], flush=True); (None if cond else fails.append(name))

base = tempfile.mkdtemp(prefix='v009ui_')
NODE = shutil.which('node')
def skip(why):
    print('SKIP: playwright/chromium not available', f'({why})' if why else '', flush=True); shutil.rmtree(base, ignore_errors=True); sys.exit(0)
if not NODE: skip('no node')
probe = "const {chromium}=require('playwright');chromium.launch().then(b=>b.close()).then(()=>process.exit(0)).catch(e=>{console.error(e.message);process.exit(2)})"
try:
    pr = subprocess.run([NODE, '-e', probe], cwd=base, capture_output=True, text=True, timeout=120)
    if pr.returncode != 0:
        ln = [l.strip() for l in (pr.stderr + pr.stdout).splitlines() if l.strip()]
        skip(next((l for l in ln if 'Cannot find' in l or 'Error' in l or 'Executable' in l), ln[-1] if ln else f'exit {pr.returncode}')[:200])
except Exception as e: skip(type(e).__name__)

# ---- the folder: <base>/inst/home, and two other installs beside it (the scan of other installs stays inside <base>)
def price(ts): return 75000 + 800 * math.sin(ts / 3000) + 150 * math.sin(ts / 200) + 9000 * math.sin(ts / 9e6) * (1 - math.exp(-max(0., T_START - ts) / 2e6))
def candle(t): p0 = price(t); p1 = price(t + 59); return (t, p0, max(p0, p1) * 1.0003, min(p0, p1) * .9997, p1, 1.5 + (t % 7) / 10)
inst = os.path.join(base, 'inst'); home = os.path.join(inst, 'home')
shutil.copytree(f'{PKG}/app', f'{home}/app', ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(f'{PKG}/frozen', f'{home}/frozen')
for d in ('data/historical', 'data/updates', 'state', 'secrets'): os.makedirs(f'{home}/{d}', exist_ok=True)
cfg = json.load(open(f'{PKG}/config.example.json', encoding='utf-8'))
cfg.update(port=PORT, record=False, record_binance=False, record_cex=False, record_liq=False, verify_on_start=False, lab_on=False, eth=False, reconcile=False)
cfg['news'] = dict(cfg.get('news') or {}, on=False)
cfg.setdefault('engine_safety', {})['onchain_wait_start'] = False
# the default capital (no live.max_equity_usd): the core spends the free dollars a minute after real money is on, the case where V0.09's
# request failed 24 hours later. Only the waits are shorter, so the mock fills the core's orders in seconds (a chase goes to the market after 36 s).
cfg.setdefault('live', {}).update(chase_minutes=.5, reprice_minutes=1, chase_max_hours=.01)
json.dump(cfg, open(f'{home}/config.json', 'w'), indent=1)
now = int(time.time()) // 60 * 60; t0 = now - 400 * 86400; cut = now - 2 * 86400
with gzip.open(f'{home}/data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz', 'wt') as f:
    f.write('timestamp,open,high,low,close,volume\n')
    for t in range(t0, cut, 60): f.write('%d,%.2f,%.2f,%.2f,%.2f,%.3f\n' % candle(t))
with open(f'{home}/data/updates/btcusd_bitstamp_1min_latest.csv', 'w') as f:
    f.write('timestamp,open,high,low,close,volume\n')
    for t in range(cut, now - 3 * 3600, 60): f.write('%d,%.2f,%.2f,%.2f,%.2f,%.3f\n' % candle(t))
def sib(name, ver, key, acc, mode, running):      # another install: only the files the scan reads; no program runs there
    d = os.path.join(inst, name)
    for s in ('app', 'secrets', 'state/live'): os.makedirs(f'{d}/{s}', exist_ok=True)
    open(f'{d}/app/engine.py', 'w').write(f"PKG='BTC_Bot_Live_v{ver}.zip'\n")
    json.dump(dict(key=key, secret='x' * 16, account_id=acc), open(f'{d}/secrets/cex_keys.json', 'w'))
    json.dump(dict(mode=mode, started_at='2026-12-01 10:00:00'), open(f'{d}/state/live/state.json', 'w'))
    json.dump(dict(v7_start='2026-11-01'), open(f'{d}/state/run.json', 'w')); open(f'{d}/state/history.csv', 'w').write('t,x\n')
    if running: open(f'{d}/state/heartbeat.csv', 'w').write('t\n')
sib('old_v008', '0.08', 'otherkey11111', 'sub7', 'shadow', False)      # dormant, can be continued
sib('run_v007', '0.07', 'otherkey99999', 'sub9', 'shadow', True)       # "running" (fresh heartbeat), no port.txt: "stop it" cannot reach it

# ---- mock Bitstamp REST (in this process), mock CEX.IO and the web sources (their own processes), the engine
class R(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query); lim = int(q.get('limit', ['1000'])[0]); end = int(time.time()) // 60 * 60
        st = int(q.get('start', [str(end - lim * 60)])[0]) // 60 * 60
        rows = [dict(zip(('timestamp', 'open', 'high', 'low', 'close', 'volume'), map(str, candle(t)))) for t in range(st, min(end, st + lim * 60), 60)]
        b = json.dumps(dict(data=dict(pair='BTC/USD', ohlc=rows))).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)
srv = ThreadingHTTPServer(('127.0.0.1', RP), R); threading.Thread(target=srv.serve_forever, daemon=True).start()
env = dict(os.environ, BOT_HOME=home, BOT_PORT=str(PORT), PYTHONUTF8='1', BOT_WS_URL='ws://127.0.0.1:9', BOT_REST_URL=f'http://127.0.0.1:{RP}/ohlc', MOCK_CEX_LIKE_BITSTAMP='1',
           BOT_CEX_PUBLIC=f'http://127.0.0.1:{CP}/api/spot/rest-public', BOT_CEX_PRIVATE=f'http://127.0.0.1:{CP}/api/spot/rest', BOT_TEST_BASE=f'http://127.0.0.1:{WP}',
           BOT_TG_BASE=f'http://127.0.0.1:{WP}/tg', BOT_OFFICIAL_URL=f'http://127.0.0.1:{WP}/none', BOT_GH_BASE=f'http://127.0.0.1:{WP}/gh', BOT_NO_CONTINUE='1', BOT_INSTALL_ROOTS='',
           BOT_CEX_LEGACY=f'http://127.0.0.1:{WP}/cexlegacy', BOT_CEX_MARGIN=f'http://127.0.0.1:{WP}/cexmargin', BOT_CEX_MARGIN_PUBLIC=f'http://127.0.0.1:{WP}/cexmargin_public')     # no call leaves the machine
procs = []
def spawn(args, log_name, **kw):
    p = subprocess.Popen(args, env=env, stdout=open(os.path.join(base, log_name), 'w'), stderr=subprocess.STDOUT, start_new_session=True, **kw); procs.append(p); return p
for m, p in (('mock_cex', CP), ('mock_web', WP)):
    spawn([sys.executable, '-c', f"import sys,time; sys.path.insert(0,{HERE!r}); import {m} as M; M.serve({p}); time.sleep(10**6)"], f'{m}.log')
eng = spawn([sys.executable, '-X', 'utf8', f'{home}/app/engine.py'], 'engine_stdout.txt', cwd=home)
B = f'http://127.0.0.1:{PORT}'
def get(path):
    with urllib.request.urlopen(B + path, timeout=30) as r: return json.loads(r.read() or b'null')
LOGN = ['engine_stdout.txt']
def logtxt():
    try: return ''.join(open(os.path.join(base, n_), encoding='utf-8', errors='replace').read() for n_ in ('engine_stdout.txt', 'engine_stdout_2.txt') if os.path.exists(os.path.join(base, n_)))
    except Exception: return ''

DRIVER = r"""
const { chromium } = require('playwright'); const fs = require('fs');
const [B, phase, out] = process.argv.slice(2);
const R = { phase, checks: [], dialogs: [], console: [], pageerrors: [], failed: [], posts: [], clicks: [] };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
function check(name, ok, info) { R.checks.push({ name, ok: !!ok, info: ok ? undefined : info }); }
async function waitFor(fn, ms, step) { const t0 = Date.now(); while (Date.now() - t0 < ms) { try { const v = await fn(); if (v) return v; } catch (e) {} await sleep(step || 200); } return null; }
(async () => {
  const browser = await chromium.launch(); const ctx = await browser.newContext({ viewport: { width: 1400, height: 1000 } }); const page = await ctx.newPage();
  page.on('dialog', async d => { R.dialogs.push({ type: d.type(), text: d.message(), t: Date.now() }); await d.accept().catch(() => {}); });
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') R.console.push({ type: m.type(), text: m.text() }); });
  page.on('pageerror', e => R.pageerrors.push(String((e && e.message) || e)));
  page.on('requestfailed', r => R.failed.push({ url: r.url(), err: (r.failure() || {}).errorText }));
  page.on('response', async r => { const q = r.request(); if (q.method() !== 'POST') return; let j = null; try { j = await r.json(); } catch (e) {}
    R.posts.push({ url: q.url().replace(B, ''), body: q.postData(), status: r.status(), json: j, t: Date.now() }); });
  const api = p => page.evaluate(async p => (await fetch(p, { cache: 'no-store' })).json(), p);
  const lastPost = async (part, n0, ms) => waitFor(() => { const p = R.posts.slice(n0).filter(x => x.url.includes(part)); return p.length ? p[p.length - 1] : null; }, ms || 15000);
  // the approval window of a critical action (consent.js): its button opens after 3 seconds
  async function confirmModal(ms) {
    const ok = await waitFor(() => page.evaluate(() => { const b = [...document.querySelectorAll('div[style*="z-index: 9999"] button')].find(x => x.textContent === 'אשר'); return !!(b && !b.disabled); }), ms || 8000);
    if (ok) await page.locator('div[style*="z-index: 9999"] button', { hasText: /^אשר$/ }).first().click(); return !!ok;
  }
  const modalOpen = () => page.evaluate(() => !!document.querySelector('div[style*="z-index: 9999"]'));
  try {
    if (phase === 'live1a' || phase === 'live1' || phase === 'live1r' || phase === 'live2') {
      await page.goto(B + '/live', { waitUntil: 'domcontentloaded' }); await page.waitForFunction(() => { try { return !!(S && S.harvest); } catch (e) { return false; } }, null, { timeout: 90000 }); await sleep(1500);
      const hv = () => page.evaluate(() => { const v = id => { const e = document.getElementById(id); return e ? { text: e.textContent, cls: e.className, shown: !!(e.offsetWidth || e.offsetHeight) } : null; };
        return { lit: ([...document.querySelectorAll('#hv_modes button')].find(b => b.className === 'on') || {}).textContent, budget: document.getElementById('hv_budget').value,
                 msg: v('hv_msg'), confirm_row: v('hv_confirm_row'), gov_row: v('hv_gov_row'), gov: v('hv_gov') }; });
      const clearMsg = () => page.evaluate(() => { document.getElementById('hv_msg').textContent = ''; });
      const msgDone = () => waitFor(async () => { const t = await page.textContent('#hv_msg'); return t && t !== 'שולח…' ? t : null; }, 15000);
      const modeBtn = l => page.locator('#hv_modes button', { hasText: new RegExp('^' + esc(l) + '$') }).first();
      const usdFree = async () => { const s = await api('/api/live?acct=main'); const u = (s.balances || {}).USD; return u ? +(u.total - u.hold).toFixed(2) : null; };
      if (phase === 'live1a') {
        await page.fill('#kk', 'testkey123456'); await page.fill('#ks', 'testsecret987654'); await page.fill('#ka', 'sub1');
        let n0 = R.posts.length; await page.locator('#ka + button').click(); const pk = await lastPost('/api/live/keys', n0);
        check('live: the keys are saved through the form', pk && pk.status === 200 && pk.json && pk.json.ok, pk);
        n0 = R.posts.length; await page.locator('button', { hasText: 'הפעל מסחר אמיתי' }).first().click(); const md = await confirmModal(10000);
        const pm = await lastPost('/api/live/mode', n0);
        check('live: real money on through its approval window', md && pm && pm.json && pm.json.ok && /^tk_/.test(JSON.parse(pm.body).confirm || ''), pm);
        const tkl = R.posts.slice(n0).find(p => p.url.includes('/api/consent/ticket')); const tl = ((((tkl || {}).json || {}).preview || {}).lines || []).join(' ');
        check('live: right after the keys are saved, the approval window shows the account\'s real balance (100$ in the mock; V0.09 said 0$)', /בחשבון: 100\.00\$/.test(tl), tkl);
        check('live: the account is live', await waitFor(async () => (await api('/api/live?acct=main')).mode === 'live', 30000, 1000));
      }
      if (phase === 'live1') {
        // the default capital: the core spends the free dollars on BTC first (the case where V0.09's request was accepted and failed when due)
        // V7 decides once a day, at 00:05 UTC: an account that went live between 00:00 and 00:05 has no target before that (V0.11 integration: the file failed here
        // when it ran over midnight UTC), so in the first ten minutes of a day the wait runs to 00:10 and then as long as always
        const day_s = Date.now() / 1000 % 86400, spent = await waitFor(async () => { const u = await usdFree(); return u != null && u < 30 ? String(u) : null; }, 150000 + Math.max(0, 600 - day_s) * 1000, 2000);
        R.usd_before = spent; check('live: the core spent the free dollars on BTC (under 30$ left) before the request', spent != null, await usdFree());
        await page.locator('#harvest').scrollIntoViewIfNeeded();
        // a saved mode is on screen at once (V0.09: the old one came back for 8-13 s)
        let n0 = R.posts.length; await modeBtn('צל').click(); const ps = await lastPost('/api/live/harvest', n0);
        await sleep(1200); const s1 = await hv();
        check('live: the mode button "צל" is saved and lit at once', ps && ps.json && ps.json.ok && s1.lit === 'צל', { post: ps, s1 });
        // the approval button with no budget (V0.10, the final verifier): the page says to set the budget before the approval window opens, and
        // sends nothing (the first round opened the window and showed the server's refusal after the click); the server still refuses it
        check('live: the button "הפעל בכסף אמיתי" is shown while the harvest is not in real money', (s1.confirm_row || {}).shown, s1);
        let d0 = R.dialogs.length; await clearMsg(); n0 = R.posts.length; await page.locator('#hv_real_btn').click(); await sleep(1200);
        const m0 = await page.textContent('#hv_msg'), c0 = await page.getAttribute('#hv_msg', 'class'), dl0 = R.dialogs.slice(d0), p0 = R.posts.slice(n0).filter(p => p.url.includes('/api/live/harvest'));
        check('live: with no budget "הפעל בכסף אמיתי" says to set the budget first, before any approval window; nothing is sent', !dl0.length && !p0.length && /קבע יתרה/.test(m0 || '') && /bad/.test(c0 || ''), { dialogs: dl0, posts: p0, msg: m0, cls: c0 });
        d0 = R.dialogs.length; await clearMsg(); n0 = R.posts.length; await modeBtn('כסף אמיתי').click(); await sleep(1200); const m0b = await page.textContent('#hv_msg');
        check('live: ...and so does the mode button "כסף אמיתי"', R.dialogs.length === d0 && !R.posts.slice(n0).some(p => p.url.includes('/api/live/harvest')) && /קבע יתרה/.test(m0b || ''), { dialogs: R.dialogs.slice(d0), msg: m0b });
        const sv0 = await page.evaluate(() => post2('/api/live/harvest?acct=main', { acct: 'main', mode: 'real', confirm: 'אישור בלחיצה' }).catch(e => ({ exc: String(e) })));
        check('live: the server still refuses real money with no budget, with the reason (a page that is out of date)', sv0 && sv0.ok === false && /קבע יתרה/.test(sv0.error || '') && !sv0.pending, sv0);
        // the budget: saved and not overwritten by the old value
        await page.fill('#hv_budget', '30'); n0 = R.posts.length; await page.locator('button', { hasText: 'עדכן יתרה' }).click(); const pb = await lastPost('/api/live/harvest', n0);
        await sleep(1000); const b1 = (await hv()).budget; await sleep(3500); const b2 = (await hv()).budget;
        check('live: the budget is saved and stays on screen (no jump back to the old value)', pb && pb.json && pb.json.ok && b1 === '30' && b2 === '30', { post: pb, b1, b2 });
        // the mode button "כסף אמיתי" with the dollars in BTC: asked, sent, waiting 24 hours with its time and the budget set aside, shown
        R.usd_at_click = await usdFree();
        d0 = R.dialogs.length; await clearMsg(); n0 = R.posts.length; await modeBtn('כסף אמיתי').click(); const p1 = await lastPost('/api/live/harvest', n0); const m1 = await msgDone();
        await sleep(800); const s2 = await hv(); const at = p1 && p1.json && p1.json.at; const dl1 = R.dialogs.slice(d0);
        check('live: the mode button "כסף אמיתי" asks for the approval too, and sends it', dl1.length === 1 && p1 && JSON.parse(p1.body).confirm === 'אישור בלחיצה', { dialogs: dl1, post: p1 });
        check('live: the approval says it waits 24 hours and that the budget is set aside until then', dl1.length === 1 && /24/.test(dl1[0].text) && /שמורה/.test(dl1[0].text), dl1);
        check('live: with the dollars in BTC (' + R.usd_at_click + '$ free) the request is accepted: waiting, with its time, the budget set aside', p1 && p1.json && p1.json.ok && p1.json.pending && /^\d{4}-\d\d-\d\d \d\d:\d\d$/.test(at || '') && p1.json.reserve >= 30, p1);
        check('live: the page says it waits and when (not just "saved"), and that the dollars are set aside', at && (m1 || '').includes(at) && /24 שעות/.test(m1) && /שמורים/.test(m1) && /warn/.test((s2.msg || {}).cls), { msg: m1, s2 });
        check('live: the waiting request is shown in the harvest panel with the dollars set aside and a cancel button; the approval button is hidden', at && (s2.gov_row || {}).shown && (s2.gov || {}).text.includes(at) && /שמורים/.test((s2.gov || {}).text) && !(s2.confirm_row || {}).shown, s2);
        // a second click does not start the 24 hours again
        await clearMsg(); n0 = R.posts.length; await modeBtn('כסף אמיתי').click(); const p2 = await lastPost('/api/live/harvest', n0); const m2 = await msgDone();
        check('live: a second click keeps the same time (the clock is not restarted) and says so', p2 && p2.json && p2.json.already && p2.json.at === at && (m2 || '').includes(at), { post: p2, msg: m2 });
        R.at = at;
      }
      if (phase === 'live1r') {
        // V0.10 (the final verifier): a due request that is tried again every minute (the state gov_tick writes) is shown as retrying, why, and until when
        await page.locator('#harvest').scrollIntoViewIfNeeded(); const s = await hv(); s.cancel = await page.evaluate(() => { const e = document.getElementById('hv_gov_cancel'); return !!(e && (e.offsetWidth || e.offsetHeight)); });
        check('live: a due request that retries is shown in the harvest panel: retrying every minute, why, until when, its dollars still set aside, a cancel button',
              (s.gov_row || {}).shown && s.cancel && /מנסה שוב כל דקה עד \d{4}-\d\d-\d\d \d\d:\d\d UTC/.test((s.gov || {}).text) && /גדולה מהדולרים הפנויים/.test((s.gov || {}).text) && /שמורים/.test((s.gov || {}).text) && /warn/.test((s.gov || {}).cls), s);
        await page.goto(B + '/control', { waitUntil: 'domcontentloaded' }); await page.waitForSelector('#groups table tbody tr', { timeout: 60000 }); await sleep(2500);
        const c = await page.evaluate(() => { const tr = [...document.querySelectorAll('#groups tbody tr')].find(t => (t.children[0].querySelector('b') || {}).textContent === 'קציר טווח בכסף אמיתי'); return { row: tr ? tr.children[1].textContent : null, gov: (document.getElementById('gov') || {}).innerText }; });
        check('control: the harvest row and the governance table say the due request is retrying, why, and until when',
              /עוד לא הופעל/.test(c.row || '') && /מנסה שוב כל דקה עד/.test(c.row || '') && /גדולה מהדולרים הפנויים/.test(c.row || '') && /מנסה שוב כל דקה עד/.test(c.gov || ''), c);
      }
      if (phase === 'live2') {
        await page.locator('#harvest').scrollIntoViewIfNeeded(); const s0 = await waitFor(async () => { const s = await hv(); return s.lit === 'כסף אמיתי' ? s : null; }, 10000);
        check('live: after it came due the harvest is in real money on the page, and nothing waits', s0 && !(s0.gov_row || {}).shown && !(s0.confirm_row || {}).shown, s0 || await hv());
        let n0 = R.posts.length; await modeBtn('מושהה').click(); const pp = await lastPost('/api/live/harvest', n0); await sleep(1200); const s1 = await hv();
        check('live: paused, lit at once', pp && pp.json && pp.json.ok && s1.lit === 'מושהה', { post: pp, s1 });
        // the user's case: the harvest had been real (confirmed=true in state) and is paused; V0.09 hid the approval and sent none
        const st = await api('/api/live?acct=main');
        check('live: the state is the user\'s case (confirmed once, now paused)', st.harvest && st.harvest.confirmed === true && st.harvest.mode === 'paused', st.harvest && { mode: st.harvest.mode, confirmed: st.harvest.confirmed });
        check('live: the button "הפעל בכסף אמיתי" is shown again after a pause', (s1.confirm_row || {}).shown, s1);
        let d0 = R.dialogs.length; await clearMsg(); n0 = R.posts.length; await modeBtn('כסף אמיתי').click(); const p1 = await lastPost('/api/live/harvest', n0); const m1 = await msgDone();
        await sleep(800); const s2 = await hv(); const at = p1 && p1.json && p1.json.at;
        check('live: back to real money asks for the approval (a confirmation to click) and sends it', R.dialogs.length - d0 === 1 && p1 && JSON.parse(p1.body).confirm === 'אישור בלחיצה', { dialogs: R.dialogs.slice(d0), post: p1 });
        check('live: ... and the answer is waiting with its time, shown on the page', p1 && p1.json && p1.json.pending && at && (m1 || '').includes(at) && (s2.gov || {}).text.includes(at), { post: p1, msg: m1, s2 });
        // cancelled from the panel: the panel shows it at once, and the history says on which page
        await clearMsg(); n0 = R.posts.length; await page.locator('#hv_gov_cancel').click(); const pc = await lastPost('/api/governance/cancel', n0); const m2 = await msgDone();
        await sleep(400); const s3 = await hv(); const g3 = await api('/api/governance'); const l3 = (g3.done || [])[0] || {};
        check('live: the waiting request can be cancelled from the harvest panel; the panel shows it at once (0.4 s)', pc && pc.json && pc.json.cancelled && /בוטלה/.test(m2 || '') && !(s3.gov_row || {}).shown && (s3.confirm_row || {}).shown, { post: pc, msg: m2, s3 });
        check('live: the history says it was cancelled on this page (not "on the control page")', l3.result === 'בוטל' && l3.why === 'בוטל בדף חשבון אמיתי' && JSON.parse(pc.body).where === 'live', { l3, body: pc && pc.body });
        // off: the ladder's dollars go back to the core, which buys with them; a new request is accepted all the same (V0.09 and the first fix: "bigger than the free dollars")
        n0 = R.posts.length; await modeBtn('כבוי').click(); const po = await lastPost('/api/live/harvest', n0); await sleep(1000); const s4 = await hv();
        check('live: off, lit at once', po && po.json && po.json.ok && s4.lit === 'כבוי', { post: po, s4 });
        const spent = await waitFor(async () => { const u = await usdFree(); return u != null && u < 30 ? String(u) : null; }, 120000, 2000);
        check('live: after "off" the core bought with the harvest\'s dollars (under 30$ free)', spent != null, await usdFree());
        d0 = R.dialogs.length; await clearMsg(); n0 = R.posts.length; await page.locator('#hv_real_btn').click(); const p5 = await lastPost('/api/live/harvest', n0); const m5 = await msgDone();
        await sleep(800); const s5 = await hv(); const at5 = p5 && p5.json && p5.json.at;
        check('live: a new request with the dollars in BTC ("הפעל בכסף אמיתי", the budget set) is asked, accepted and waiting with its time, the budget set aside and said',
              R.dialogs.length - d0 === 1 && p5 && p5.json && p5.json.ok && p5.json.pending && p5.json.reserve >= 30 && at5 && (m5 || '').includes(at5) && /שמורים/.test(m5) && (s5.gov || {}).text.includes(at5), { post: p5, msg: m5, s5, dialogs: R.dialogs.slice(d0) });
        await clearMsg(); n0 = R.posts.length; await page.locator('#hv_gov_cancel').click(); const pc2 = await lastPost('/api/governance/cancel', n0); await msgDone();
        const st6 = await api('/api/live?acct=main');
        check('live: cancelled again, the dollars set aside go back to the core', pc2 && pc2.json && pc2.json.cancelled && !(st6.harvest || {}).reserve, { post: pc2, reserve: (st6.harvest || {}).reserve });
      }
    }
    if (/^control/.test(phase)) {
      await page.goto(B + '/control', { waitUntil: 'domcontentloaded' }); await page.waitForSelector('#groups table tbody tr', { timeout: 60000 }); await sleep(2500);
      const clearToast = () => page.evaluate(() => { const t = document.getElementById('toast'); t.textContent = ''; t.style.display = 'none'; });
      const toastDone = ms => waitFor(() => page.evaluate(() => { const t = document.getElementById('toast'); const x = t.textContent; return x && !x.endsWith('שולח…') && t.style.display !== 'none' ? { text: x, cls: t.className } : null; }), ms || 20000);
      // click one button and wait for the answer the page shows (the approval window of a critical action is confirmed on the way)
      // V0.11 stage 1 (integration): the reason box (window.reasonBox) is answered whenever the page opens one, as a user would, and the click
      // records that it was asked (c.reason). Until then only a safety switch's "off" (opts.reason) answered it, so a row button that asks for a
      // reason (F4 fix round: the loss stop back to shadow raises risk) waited for an answer that never came and left its box open on the page.
      // A switch's "off" still has to offer "כבה"; which row buttons may ask at all is pinned in the row loop below.
      async function press(id, locator, opts) {
        opts = opts || {}; await clearToast(); const n0 = R.posts.length, d0 = R.dialogs.length; let modal = false, reason = false;
        await locator.first().click({ timeout: 10000 });
        const t0 = Date.now(); let ans = null;
        while (Date.now() - t0 < 25000) {
          if (await modalOpen()) { modal = await confirmModal(8000) || modal; }
          const rb = page.locator('div.c:has(textarea)');
          if (await rb.count()) { reason = true; await rb.last().locator('textarea').fill('בדיקה של דף הבקרה'); await rb.last().locator('button', { hasText: opts.reason ? /^כבה$/ : /^(כבה|הדלק)$/ }).click(); }
          ans = opts.answer ? await opts.answer() : await toastDone(300); if (ans) break; await sleep(200);
        }
        await sleep(400); const c = { id, answer: ans, modal, reason, reason_boxes_left: await page.locator('div.c:has(textarea)').count(), dialogs: R.dialogs.slice(d0).map(d => d.text), posts: R.posts.slice(n0).map(p => ({ url: p.url, body: p.body, status: p.status, json: p.json })) };
        R.clicks.push(c); return c;
      }
      // FINA fix round: the page asks for the table again 0.3 s after an answer, and this file read the row after a fixed 0.4 s. On a busy machine the
      // new table was not there yet: the harvest row was read as before the click (one run of ten failed), and the second button of a toggle was
      // skipped without a word. redrawn() waits for the table whose request started after the last answer (the page drops the older ones: CLK in load)
      await page.evaluate(() => { const d = draw; draw = function (J) { d(J); window.__drew = CLK; }; });
      const redrawn = () => waitFor(() => page.evaluate(() => window.__drew === CLK), 20000), not_redrawn = [];
      const rows = () => page.evaluate(() => [...document.querySelectorAll('#groups tbody tr')].map(tr => ({ label: (tr.children[0].querySelector('b') || {}).textContent, state: tr.children[1].textContent, btns: [...tr.children[2].querySelectorAll('button')].map(b => b.textContent) })).filter(r => r.label));
      const rowBtn = (label, text) => page.locator('#groups tbody tr', { has: page.locator('td:nth-child(1) b', { hasText: new RegExp('^' + esc(label) + '$') }) }).locator('td:nth-child(3) button', { hasText: new RegExp('^' + esc(text) + '$') });
      const rowOf = async label => (await rows()).find(r => r.label === label);
      if (phase === 'control') {
      const R0 = await rows(); R.rows_before = R0; let n = 0;
      for (const r of R0) {
        const done = new Set();
        for (let pass = 0; pass < 2; pass++) {                       // a toggle shows its other button after the click (on, then off)
          const cur = await rowOf(r.label); if (!cur) break;
          for (const b of cur.btns) {
            if (done.has(b)) continue; done.add(b); n++;
            const c = await press(r.label + ' / ' + b, rowBtn(r.label, b)); if (!await redrawn()) not_redrawn.push(r.label + ' / ' + b);
            const row = await rowOf(r.label); c.row_after = row && row.state;
            const shown = c.answer && c.answer.text;
            check(`control: "${b}" in the row "${r.label}" gets an answer the page shows`, shown && (shown.includes(r.label) || /^בוטל/.test(shown)), c);
            check(`control: "${b}" in "${r.label}": every request it sent was answered (HTTP 200)`, c.posts.every(p => p.status === 200), c.posts);
            const page_row = await page.evaluate(l => { const tr = [...document.querySelectorAll('#groups tbody tr')].find(t => (t.children[0].querySelector('b') || {}).textContent === l); const d = tr && tr.querySelector('td:nth-child(3) .res'); return d ? d.textContent : null; }, r.label);
            check(`control: "${b}" in "${r.label}": the answer stays in the row`, page_row && shown && page_row === shown, { page_row, shown });
            // V0.11 stage 1 (integration): a row button asks for a reason only when the click raises risk (F4 fix round: the loss stop back to
            // shadow, which lets the sleeves enter again after the drop), the reason goes with the request, and no reason box stays open
            const wantReason = r.label === 'עצירת הפסד בחשבון: אכיפה' && b === 'החזר לצל (רישום בלבד)';
            check(`control: "${b}" in "${r.label}": a reason is asked ${wantReason ? 'and sent with the request (the change raises risk)' : 'only when the click raises risk (not here)'}, and no reason box stays open`,
                  c.reason === wantReason && !c.reason_boxes_left && (!wantReason || c.posts.some(p => (p.body || '').includes('בדיקה של דף הבקרה'))), { reason: c.reason, left: c.reason_boxes_left, posts: c.posts });
            const p = c.posts.find(x => x.json && x.json.pending);
            if (p) check(`control: "${b}" in "${r.label}": a change that waits 24 hours says so, with its time (not "done")`, c.answer.text.includes(p.json.at) && !/: בוצע/.test(c.answer.text) && /warn/.test(c.answer.cls) && (c.row_after || '').includes(p.json.at), { answer: c.answer, row: c.row_after, post: p });
            const e = c.posts.find(x => x.json && x.json.ok === false);
            if (e) check(`control: "${b}" in "${r.label}": the server's refusal is shown with its reason`, c.answer.text.includes('לא בוצע') && (e.json.error ? c.answer.text.includes(e.json.error) : !/שגיאה לא ידועה/.test(c.answer.text)) && /bad/.test(c.answer.cls), { answer: c.answer, post: e });
            if (r.label === 'קציר טווח בכסף אמיתי' && b === 'הפעל') {
              // checked here: the emergency sale further down the page ends a waiting request (V0.10)
              const hr = await rowOf('קציר טווח בכסף אמיתי');
              check('control: the harvest row shows the waiting request, its time and the dollars set aside', hr && /ממתין לכסף אמיתי: ייכנס לתוקף ב-\d{4}-\d\d-\d\d \d\d:\d\d/.test(hr.state) && /שמורים לו/.test(hr.state) && !hr.btns.includes('הפעל'), hr);
              check('control: its approval says it waits 24 hours and that the budget is set aside, and so does the answer', c.dialogs.length === 1 && /24/.test(c.dialogs[0]) && /שמורה/.test(c.dialogs[0]) && /שמורים לו/.test((c.answer || {}).text || ''), { dialogs: c.dialogs, answer: c.answer });
              await page.evaluate(() => gov()); await sleep(1200);
              const gtxt = await page.locator('#gov').innerText();
              check('control: the governance table lists the waiting harvest request right away', /קציר טווח בכסף אמיתי/.test(gtxt), gtxt);
              const gb = page.locator('#gov button', { hasText: /^בטל$/ });
              if (await gb.count()) {
                const c2 = await press('governance / בטל', gb);
                check('control: "בטל" in the governance table gets an answer the page shows', c2.answer && /בוטל/.test(c2.answer.text) && c2.posts.every(p => p.status === 200), c2);
              } else check('control: a "בטל" button in the governance table', false, gtxt);
            }
          }
        }
      }
      check('control: the row buttons were found and pressed', n >= 12, R0);
      check('control: after every answer the page draws the table again with the state after it', n && !not_redrawn.length, not_redrawn);
      const ai = R.clicks.find(c => c.id === 'סמכות למוח AI / הפעל');
      check('control: "הפעל" for the AI authority says at once why it cannot be given now (not a promotion candidate); no approval asked, nothing queued (V0.09: "takes effect in 24 h", then failed)',
            ai && ai.answer && /מועמד לקידום/.test(ai.answer.text) && /bad/.test(ai.answer.cls) && !ai.dialogs.length && !ai.posts.length, ai);
      const air = await rowOf('סמכות למוח AI');
      check('control: the AI authority row says it is not possible yet, and why', air && /עוד לא אפשרי/.test(air.state) && /56/.test(air.state), air);
      const pr0 = R0.find(r => r.label === 'נקודת התחלה חדשה לביצועים'), pr1 = await rowOf('נקודת התחלה חדשה לביצועים');
      check('control: the row "נקודת התחלה חדשה לביצועים" shows from when the profit is measured, and the click changes it', pr0 && /נמדד מ-/.test(pr0.state) && pr1 && /נמדד מ-/.test(pr1.state) && pr1.state !== pr0.state, { pr0, pr1 });
      await page.evaluate(() => gov()); await sleep(1200);
      const gd = await page.locator('#govd').innerText();
      check('control: the earlier requests and their results are listed (cancelled, applied, failed and why)', /בוטל/.test(gd) && /הופעל/.test(gd), gd);
      // turn off all real money: the halts are shown, then the resume lifts them and says what it lifted
      let c = await press('alloff', page.locator('#alloff'));
      check('control: "כבה את כל הכסף האמיתי" gets an answer the page shows', c.answer && /נעצר/.test(c.answer.text) && c.dialogs.length === 1 && c.posts.some(p => p.url.includes('/api/live/halt_all') && p.json && p.json.ok), c);
      await page.evaluate(() => load()); await sleep(1500); const lr = await rowOf('המסחר בכסף אמיתי'), rr = await rowOf('המשך אחרי עצירה');
      check('control: after it the page shows the trading is stopped (not just "on")', lr && /עצור/.test(lr.state) && rr && /עצירה ידנית/.test(rr.state), { lr, rr });
      const card = await page.evaluate(() => { const c = [...document.querySelectorAll('#cards .c')].find(d => (d.querySelector('.l') || {}).textContent === 'הכסף האמיתי'); return c ? c.innerText : null; });
      check('control: the top card "הכסף האמיתי" says stopped too (it said "דלוק")', card && /עצור/.test(card) && /עצירה ידנית/.test(card) && !/^הכסף האמיתי\s*דלוק/.test(card), card);
      c = await press('resume after alloff', rowBtn('המשך אחרי עצירה', 'המשך'));
      check('control: "המשך" lifts the halt and says what it lifted', c.answer && /הוסרה עצירה: עצירה ידנית/.test(c.answer.text) && c.modal, c);
      await sleep(800); const card2 = await page.evaluate(() => { const c = [...document.querySelectorAll('#cards .c')].find(d => (d.querySelector('.l') || {}).textContent === 'הכסף האמיתי'); return c ? c.innerText : null; });
      check('control: after "המשך" the card says on again', card2 && /דלוק/.test(card2) && !/עצור/.test(card2), card2);
      c = await press('resume with nothing to lift', rowBtn('המשך אחרי עצירה', 'המשך'));
      check('control: "המשך" with no halt says nothing changed (not "done")', c.answer && /לא הייתה עצירה/.test(c.answer.text) && /warn/.test(c.answer.cls), c);
      // a safety switch: off needs a reason (the box on the page), on again
      const swk = await page.evaluate(() => { const tr = [...document.querySelectorAll('#sw tr')].find(t => { const b = t.querySelector('button'); return b && b.textContent === 'כבה' && !/gov_delay|one_instance/.test(t.children[0].textContent); }); return tr ? tr.children[0].textContent.split(' ')[0] : null; });
      if (swk) {
        const swb = () => page.locator('#sw tr', { has: page.locator('td:nth-child(1)', { hasText: new RegExp('^' + esc(swk) + '( |$)') }) }).locator('button');
        c = await press('switch off ' + swk, swb(), { reason: true });
        check('control: a safety switch turned off (with its reason) gets an answer the page shows', c.answer && c.answer.text.includes(swk) && /כבוי/.test(c.answer.text), c);
        c = await press('switch on ' + swk, swb());
        check('control: and on again', c.answer && c.answer.text.includes(swk) && /דלוק/.test(c.answer.text), c);
      } else check('control: a safety switch to press', false, 'none found');
      // the installs table
      const irows = await page.evaluate(() => [...document.querySelectorAll('#instt tr')].map(tr => ({ name: tr.children[0].textContent, btns: [...tr.querySelectorAll('button')].map(b => b.textContent) })));
      R.installs = irows;
      const ib = (name, text) => page.locator('#instt tr', { has: page.locator('td:nth-child(1)', { hasText: name }) }).locator('button', { hasText: new RegExp('^' + esc(text) + '$') });
      c = await press('installs stop run_v007', ib('run_v007', 'עצור אותו'));
      check('control: "עצור אותו" says the other bot was not reached (not "stopped")', c.answer && /run_v007/.test(c.answer.text) && !/: נעצר$/.test(c.answer.text) && /לא ענה/.test(c.answer.text) && /warn/.test(c.answer.cls), c);
      c = await press('installs continue old_v008', ib('old_v008', 'המשך מכאן'));
      check('control: "המשך מכאן" answers with the reason it will not continue here (BOT_NO_CONTINUE), not "continues"', c.answer && /old_v008/.test(c.answer.text) && /לא בוצע/.test(c.answer.text) && /BOT_NO_CONTINUE/.test(c.answer.text), c);
      c = await press('installs quarantine run_v007', ib('run_v007', 'העבר מפתחות להסגר'));
      check('control: "העבר מפתחות להסגר" gets an answer the page shows', c.answer && /run_v007/.test(c.answer.text) && /הועברו להסגר/.test(c.answer.text), c);
      // the history import with no file, and the authority card
      c = await press('lineage import, no file', page.locator('#linb'), { answer: async () => { const t = await page.textContent('#linm'); return t ? { text: t } : null; } });
      check('control: "הוסף את ההיסטוריה שבקובץ" with no file says to choose one', c.answer && /בחר קובץ/.test(c.answer.text) && !c.posts.length, c);
      const authMsg = async () => { const t = await page.evaluate(() => { const s = [...document.querySelectorAll('#authcard .row span')].pop(); return s ? s.textContent : ''; }); return t && t !== 'שולח…' ? { text: t } : null; };
      c = await press('authority on', page.locator('#authcard button', { hasText: /^הפעל סמכות מלאה במעטפת$/ }), { answer: authMsg });
      await sleep(1500); const am = await authMsg(); const ae = (c.posts.find(p => p.url.includes('/api/loop/authority')) || {}).json || {};
      check('control: the authority card\'s button gets an answer (done, or the server\'s reason), and it stays after the card is redrawn',
            c.answer && (ae.ok ? /: בוצע$/.test(c.answer.text) : c.answer.text.includes(ae.error || '?')) && am && am.text === c.answer.text, { c, am });
      if (ae.ok) {
        c = await press('authority off', page.locator('#authcard button', { hasText: /^כבה את הסמכות$/ }), { answer: authMsg });
        check('control: the authority card\'s off button gets an answer', c.answer && /כבה את הסמכות: בוצע/.test(c.answer.text), c);
      }
      }
      // V0.10 (the verifier, round 3): a waiting harvest request ends with "turn off all real money" and with the emergency sale, and is not
      // applied while the trading is stopped; the sale with the account off is refused cleanly; the resume refusal names the click
      const newest = async kind => ((await api('/api/governance')).done || []).find(d => d.kind === kind) || {};
      const hvReq = async tag => {
        const c = await press('harvest ' + tag, rowBtn('קציר טווח בכסף אמיתי', 'הפעל')); const p = c.posts.find(x => x.url.includes('/api/live/harvest'));
        check(`control2 (${tag}): "הפעל" in the harvest row: waiting with its time, and the page says so`, p && p.json && p.json.pending && c.answer && c.answer.text.includes(p.json.at) && /warn/.test(c.answer.cls), c);
        return { c, p };
      };
      if (phase === 'control2') {
        await hvReq('before "turn off all"');
        let c = await press('alloff 2', page.locator('#alloff')); let d = await newest('harvest_real:main'); let g = await api('/api/governance');
        check('control2: "כבה את כל הכסף האמיתי" ends the waiting harvest request (V0.09 applied it later under the halt)',
              c.answer && /נעצר/.test(c.answer.text) && !(g.pending || []).some(p => p.kind === 'harvest_real:main') && d.result === 'בוטל' && /עצירה כללית/.test(d.why || ''), { answer: c.answer, d, pending: g.pending });
        await page.evaluate(() => load()); await sleep(1500); const hr = await rowOf('קציר טווח בכסף אמיתי');
        check('control2: ... and the harvest row no longer says it waits', hr && !/ממתין לכסף אמיתי/.test(hr.state) && hr.btns.includes('הפעל'), hr);
        c = await press('resume after alloff 2', rowBtn('המשך אחרי עצירה', 'המשך'));
        check('control2: "המשך" lifts the halt', c.answer && /הוסרה עצירה/.test(c.answer.text), c);
        await hvReq('before the emergency sale');
        c = await press('liquidate with a request waiting', rowBtn('מכירת חירום של כל הביטקוין', 'מכור הכול עכשיו'));
        const pl = c.posts.find(x => x.url.includes('/api/live/liquidate')); d = await newest('harvest_real:main'); g = await api('/api/governance');
        check('control2: the emergency sale sells, ends the waiting harvest request, and the page says so',
              pl && pl.json && pl.json.ok && /בוטלה/.test(pl.json.note || '') && /בוטלה/.test((c.answer || {}).text || '') && !(g.pending || []).some(p => p.kind === 'harvest_real:main') && d.result === 'בוטל' && d.why === 'מכירת חירום', { c, d, pending: g.pending });
        await sleep(1500); const st = await api('/api/live?acct=main'); const ev = ((st.harvest || {}).events || []);       // newest first
        const iB = ev.findIndex(e => /חזרו לליבה/.test(e.text || '')), iR = ev.findIndex(e => /שמורים לבקשה/.test(e.text || ''));
        check('control2: the sale gave the dollars set aside back, and nothing is set aside for the harvest after it (V0.09: "30.00$ שמורים לבקשה" right after the sale)',
              iB >= 0 && iR > iB && !(st.harvest || {}).reserve && (st.harvest || {}).mode === 'off', { iB, iR, ev: ev.slice(0, 6), reserve: (st.harvest || {}).reserve, mode: (st.harvest || {}).mode });
        const r3 = await hvReq('while the trading is stopped');
        check('control2: a request made while the trading is stopped says it will not apply while it is stopped', /עצור/.test(((r3.p || {}).json || {}).note || '') && /עצור/.test((r3.c.answer || {}).text || ''), r3.c);
        R.asked3 = r3.p && r3.p.json && r3.p.json.asked;
      }
      if (phase === 'control3') {
        const hr = await rowOf('קציר טווח בכסף אמיתי');
        check('control3: the harvest row says the request was not applied because the trading is stopped', hr && /לא הופעלה/.test(hr.state) && /עצור/.test(hr.state), hr);
        let c = await press('real money off', rowBtn('המסחר בכסף אמיתי', 'כבה'));
        check('control3: real money off', c.answer && /: בוצע/.test(c.answer.text), c);
        await page.evaluate(() => load()); await sleep(1500); const lq = await rowOf('מכירת חירום של כל הביטקוין');
        check('control3: with the account off the emergency-sale row says there is nothing to sell through', lq && /כבוי/.test(lq.state), lq);
        c = await press('liquidate with the account off', rowBtn('מכירת חירום של כל הביטקוין', 'מכור הכול עכשיו'));
        check('control3: "מכור הכול עכשיו" with the account off says why at once; no approval window, nothing sent', c.answer && /לא בוצע/.test(c.answer.text) && /לא במצב "כסף אמיתי"/.test(c.answer.text) && !c.modal && !c.posts.length, c);
        // the server as well (a page that is out of date, or /live): the approval window says so, the refusal is clean, and no halt is left
        const sv = await page.evaluate(async () => { const t = await p2('/api/consent/ticket', { kind: 'liquidate' }); await new Promise(r => setTimeout(r, 3300));
          const l = await p2('/api/live/liquidate?acct=main', { acct: 'main', confirm: t.ticket }); const s = await (await fetch('/api/live?acct=main', { cache: 'no-store' })).json(); return { t, l, halts: s.halts, mode: s.mode }; });
        check('control3: server: with the account off the approval window of the sale says nothing will be sold (V0.09 promised the sale)', /לא במצב "כסף אמיתי"/.test((((sv.t || {}).preview || {}).lines || []).join(' ')), sv.t);
        check('control3: server: the sale with the account off is refused with the reason (V0.09: \'NoneType\' object has no attribute \'balances\'), and no halt is left',
              sv.l && sv.l.ok === false && /לא במצב "כסף אמיתי"/.test(sv.l.error || '') && !/NoneType/.test(sv.l.error || '') && sv.mode === 'off' && !(sv.halts || []).length, sv);
        c = await press('resume with the account off', rowBtn('המשך אחרי עצירה', 'המשך')); const pr = c.posts.find(x => x.url.includes('/api/live/resume'));
        check('control3: "המשך" with the account off says how to turn it on, by a click in the approval window (not "the approval phrase")',
              pr && pr.json && pr.json.ok === false && /חלון האישור/.test(pr.json.error || '') && !/משפט/.test(pr.json.error || '') && c.answer && c.answer.text.includes(pr.json.error), c);
      }
    }
  } catch (e) { check('the driver ran to the end (' + phase + ')', false, String((e && e.stack) || e).slice(0, 1500)); }
  try { await page.screenshot({ path: out.replace(/\.json$/, '.png'), fullPage: true }); } catch (e) {}
  await browser.close(); fs.writeFileSync(out, JSON.stringify(R, null, 1)); process.exit(0);
})();
"""
drv = os.path.join(base, 'driver.js'); open(drv, 'w', encoding='utf-8').write(DRIVER)
def drive(phase, timeout=300):
    out = os.path.join(base, f'out_{phase}.json')
    try: r = subprocess.run([NODE, drv, B, phase, out], cwd=base, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired: check(f'the browser phase {phase} finished in time', False, timeout); return {}
    try: R_ = json.load(open(out, encoding='utf-8'))
    except Exception: check(f'the browser phase {phase} wrote its report', False, (r.stdout + r.stderr)[-1500:]); return {}
    for c in R_.get('checks') or []: check(c['name'], c['ok'], json.dumps(c.get('info'), ensure_ascii=False, default=str))
    check(f'{phase}: no page errors', not R_.get('pageerrors'), R_.get('pageerrors'))
    bad = [p for p in R_.get('posts') or [] if p.get('status') != 200]
    check(f'{phase}: every POST the page sent was answered with HTTP 200 (none refused for the token)', not bad, bad[:5])
    errs = [c for c in R_.get('console') or [] if c.get('type') == 'error']
    if errs: print('  (console errors:', json.dumps(errs[:5], ensure_ascii=False)[:600], ')', flush=True)
    check(f'{phase}: no console errors', not errs, errs[:5])
    return R_

try:
    t_ = time.time(); up = False
    while time.time() - t_ < 240 and eng.poll() is None:
        try: up = get('/api/ping') is not None; break
        except Exception: time.sleep(1)
    check('the engine answers', up, logtxt()[-2000:])
    if up:
        drive('live1a')
        # a restart with the account live, as the user's bot restarts (START_WINDOWS): the engine decides its first bar at once, so the core of V7
        # has its target now and not at the next 5-minute bar (up to 5 minutes)
        try: os.killpg(eng.pid, signal.SIGTERM)
        except Exception: pass
        try: eng.wait(30)
        except Exception:
            try: os.killpg(eng.pid, signal.SIGKILL)
            except Exception: pass
        eng = spawn([sys.executable, '-X', 'utf8', f'{home}/app/engine.py'], 'engine_stdout_2.txt', cwd=home); LOGN[0] = 'engine_stdout_2.txt'
        t_ = time.time(); up = False
        while time.time() - t_ < 240 and eng.poll() is None:       # the page server can answer before the executor has loaded its state
            try:
                if get('/api/live?acct=main').get('mode') == 'live': up = True; break
            except Exception: pass
            time.sleep(1)
        check('the engine restarted with the account still live', up, logtxt()[-2000:])
        L1 = drive('live1', timeout=300 + max(0, 600 - time.time() % 86400)); at = L1.get('at')          # the wait for V7's decision at 00:05 UTC, see the driver
        G = get('/api/governance'); p_ = next((p for p in G.get('pending') or [] if p.get('kind') == 'harvest_real:main'), None)
        check('server: one waiting request for the harvest, with the time the page showed (two clicks, one clock)', p_ and at and p_.get('at_s') == at, (G, at))
        if p_:
            # V0.10: the pages show a due request that retries (gov_tick writes tries, last_error, until_s into the waiting request; written here
            # while it is not due yet, so the state is fixed while the pages are read), then the request is as it was
            gp = os.path.join(home, 'state', 'governance.json'); g = json.load(open(gp, encoding='utf-8')); t9 = int(time.time())
            g['pending']['harvest_real:main'].update(tries=2, last_code='no_room', last_error='היתרה שביקשת (30.00$) גדולה מהדולרים הפנויים (29.45$).', retry_since=t9, retry_until=t9 + 1800,
                                                     until_s=time.strftime('%Y-%m-%d %H:%M', time.gmtime(t9 + 1800)), last_try_s=time.strftime('%Y-%m-%d %H:%M', time.gmtime(t9)))
            json.dump(g, open(gp, 'w', encoding='utf-8'), ensure_ascii=False); drive('live1r')
            g = json.load(open(gp, encoding='utf-8'))
            for k9 in ('tries', 'last_code', 'last_error', 'retry_since', 'retry_until', 'until_s', 'last_try_s'): g['pending']['harvest_real:main'].pop(k9, None)
            json.dump(g, open(gp, 'w', encoding='utf-8'), ensure_ascii=False)
            # while it waits, the budget is set aside: the core (which had spent the dollars) frees them and does not spend them again
            t_ = time.time(); fr = None; lv = {}
            while time.time() - t_ < 200:
                lv = get('/api/live?acct=main'); u_ = (lv.get('balances') or {}).get('USD') or {}
                fr = float(u_.get('total') or 0) - float(u_.get('hold') or 0)
                if fr >= 30 and not any(c.get('sleeve') == 'core' for c in lv.get('chases') or []): break
                time.sleep(3)
            check('server: while the request waits the core frees the dollars set aside (30$ free on the exchange; V0.09 spent them)', fr is not None and fr >= 30, (fr, (lv.get('harvest') or {}).get('reserve'), L1.get('usd_at_click')))
            gp = os.path.join(home, 'state', 'governance.json'); g = json.load(open(gp, encoding='utf-8'))
            g['pending']['harvest_real:main']['at'] = int(time.time()) - 1; json.dump(g, open(gp, 'w', encoding='utf-8'), ensure_ascii=False)      # it comes due now
            t_ = time.time(); dn = None
            while time.time() - t_ < 100:
                dn = next((d for d in (get('/api/governance').get('done') or []) if d.get('kind') == 'harvest_real:main' and d.get('result') in ('הופעל', 'נכשל')), None)
                if dn: break
                time.sleep(3)
            lv = get('/api/live?acct=main'); h_ = lv.get('harvest') or {}
            check('server: when it came due it was applied (the dollars were there), the harvest is in real money, nothing is set aside twice', dn and dn.get('result') == 'הופעל' and h_.get('mode') == 'real' and h_.get('confirmed') is True and not h_.get('reserve'), (dn, h_.get('mode'), h_.get('confirmed'), h_.get('reserve')))
            if dn and dn.get('result') == 'הופעל': drive('live2')
        drive('control', timeout=420)
        C2 = drive('control2', timeout=200); a3 = C2.get('asked3')
        gp = os.path.join(home, 'state', 'governance.json'); g = json.load(open(gp, encoding='utf-8'))
        if 'harvest_real:main' in g.get('pending') or {}:
            g['pending']['harvest_real:main']['at'] = int(time.time()) - 1; json.dump(g, open(gp, 'w', encoding='utf-8'), ensure_ascii=False)      # it comes due now
            t_ = time.time(); dn = None
            while time.time() - t_ < 100:
                dn = next((d for d in (get('/api/governance').get('done') or []) if d.get('kind') == 'harvest_real:main'), None)
                if dn and dn.get('asked_s') == a3 and dn.get('result') in ('הופעל', 'נכשל'): break
                time.sleep(2)
            h_ = get('/api/live?acct=main').get('harvest') or {}
            check('server: a harvest request that comes due while the trading is stopped (after the sale) is not applied, and says why',
                  dn and dn.get('asked_s') == a3 and dn.get('result') == 'נכשל' and 'עצור' in (dn.get('error') or '') and h_.get('mode') != 'real', (dn, a3, h_.get('mode')))
        else: check('server: the request made while the trading is stopped is waiting', False, g.get('pending'))
        drive('control3', timeout=200)
        A_ = None
        try:      # the AI authority asked directly (a page that is out of date): refused now, nothing waits 24 hours
            tk_ = re.search(r'name="bot-token" content="([^"]+)"', urllib.request.urlopen(B + '/control', timeout=30).read().decode('utf-8')).group(1)
            rq_ = urllib.request.Request(B + '/api/aibrain/authority', json.dumps(dict(on=True, confirm='אישור בלחיצה')).encode(), {'Content-Type': 'application/json', 'X-Bot-Token': tk_})
            A_ = json.loads(urllib.request.urlopen(rq_, timeout=30).read())
        except Exception as e: A_ = dict(exc=repr(e))
        G_ = get('/api/governance')
        check('server: the AI authority asked while the brain is not a promotion candidate is refused now with the reason, nothing waits (V0.09: pending, failed 24 h later)',
              A_ and A_.get('ok') is False and 'מועמד לקידום' in (A_.get('error') or '') and not A_.get('pending') and not any(p.get('kind') == 'ai_authority' for p in G_.get('pending') or []), (A_, G_.get('pending')))
        L = logtxt(); hp = [l for l in L.splitlines() if re.match(r'^\d\d:\d\d:\d\d http (post|Traceback)', l) or re.match(r'^\d\d:\d\d:\d\d http ', l)]
        check('the engine log has no failed page request (http / http post)', not hp, hp[:5])
finally:
    for p in procs:
        try: os.killpg(p.pid, signal.SIGTERM)
        except Exception: pass
    time.sleep(2)
    for p in procs:
        try: os.killpg(p.pid, signal.SIGKILL)
        except Exception: pass
        try: p.wait(5)
        except Exception: pass
    srv.shutdown(); srv.server_close()
    if os.environ.get('V009UI_KEEP'): print('kept:', base)
    else: shutil.rmtree(base, ignore_errors=True)
print(f'time {time.time() - T_START:.0f} s', flush=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
