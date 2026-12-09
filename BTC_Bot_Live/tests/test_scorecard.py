"""7.9: the scorecard verdicts, the daily report (text, length, schedule, lab changes), the data alerts (start, no repeat, recovery,
grace for short reconnects), the research tab (rounds 11a to 13), the orders-page filters, the checklist and the README section.
No network: everything is fed with dictionaries shaped like the engine's own output."""
import os, re, sys, json, tempfile, datetime as dt, re
here = os.path.dirname(os.path.abspath(__file__)); app = os.path.join(here, '..', 'app'); sys.path.insert(0, app)
import scorecard as SC, tools as TL
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
NOW = dt.datetime(2026, 11, 14, 6, 0, tzinfo=dt.timezone.utc)
lv = lambda o: o['level']

# ---------------- accounts
base = dict(name='main', label='ראשי', running=True, mode='live', equity=1050., start_equity=1000., pnl_pct=5., hold_pct=3., divergence_pct=.8, divergence_alert_pct=3.,
            max_dd_pct=-6., days=45., fills=40, fees=3.1, costs=dict(fills=20, days=30, cost_bp=28., model_bp=30., maker_pct=70.), halts=[], pauses={}, value_per100=105., warn_floor=85., halt_floor=75.)
check('account: normal after 30 days is ok and says it', lv(SC.spot_account(base)) == 'ok' and 'כמצופה' in json.dumps(SC.spot_account(base), ensure_ascii=False), SC.spot_account(base)['verdicts'])
check('account: not running is urgent', lv(SC.spot_account(dict(base, running=False))) == 'bad')
check('account: halted is urgent and names the halt', lv(SC.spot_account(dict(base, halts=[dict(kind='daily_loss')]))) == 'bad' and 'daily_loss' in SC.spot_account(dict(base, halts=[dict(kind='daily_loss')]))['verdicts'][0]['text'])
check('account: off is information only', lv(SC.spot_account(dict(base, mode='off'))) == 'info')
check('account: early (under 30 days) is information, not ok', lv(SC.spot_account(dict(base, days=5))) == 'info', SC.spot_account(dict(base, days=5))['verdicts'])
check('account: divergence over the alert line is a warning', lv(SC.spot_account(dict(base, divergence_pct=-3.5))) == 'warn')
check('account: divergence over twice the line is urgent', lv(SC.spot_account(dict(base, divergence_pct=6.5))) == 'bad')
check('account: execution cost 10 bp over the model is a warning', lv(SC.spot_account(dict(base, costs=dict(fills=20, days=30, cost_bp=45., model_bp=30.)))) == 'warn')
check('account: cost verdict needs 5 fills', lv(SC.spot_account(dict(base, costs=dict(fills=3, days=30, cost_bp=90., model_bp=30.)))) == 'ok')
check('account: below the halt floor is urgent, below the warning floor a warning', lv(SC.spot_account(dict(base, value_per100=70.))) == 'bad' and lv(SC.spot_account(dict(base, value_per100=80.))) == 'warn')
check('account: shadow mode early stays information', lv(SC.spot_account(dict(base, mode='shadow', days=2, costs={}))) == 'info')
# ---------------- margin
check('margin: read, paper are information; live ok; halted urgent; not running urgent',
      [lv(SC.margin_account(dict(name='m', running=True, stage=s))) for s in ('read', 'paper', 'live')] == ['info', 'info', 'ok']
      and lv(SC.margin_account(dict(name='m', running=True, stage='paper', halted='הפסד יומי'))) == 'bad' and lv(SC.margin_account(dict(name='m', running=False))) == 'bad')
# ---------------- paper
P = SC.paper_accounts([dict(key='v7', name='V7', value=1100, stats=dict(n=40, ret_pct=10, hold_pct=5, vs_hold_pp=5, max_dd_pct=-4)),
                       dict(key='v7v', name='V8', value=1100, stats=dict(n=200, ret_pct=10, hold_pct=20, vs_hold_pp=-10, max_dd_pct=-4, btc_mult=.9)),
                       dict(key='s1', name='S1', value=1300, stats=dict(n=200, ret_pct=30, hold_pct=20, vs_hold_pp=10, max_dd_pct=-9)), dict(key='x', name='X', stats=None)])
check('paper: under 90 days information; ahead of holding ok; behind information (not alarm); no data information', [p['level'] for p in P] == ['info', 'info', 'ok', 'info'], [p['level'] for p in P])
# ---------------- lab
rows = [dict(id='a', name='כלל א', status='testing', live_days=12, live_excess=1.5, live_t=.3), dict(id='b', name='כלל ב', status='eligible', live_days=95, live_excess=9., live_t=2.6),
        dict(id='c', name='כלל ג', status='demoted', live_days=200), dict(id='d', name='כלל ד', status='approved', live_days=150, live_excess=4., live_t=2.5)]
L = dict(n=4, by_status=dict(testing=1, eligible=1, demoted=1, approved=1), rows=rows, rules=dict(min_days=90, t=2.4, boot=.9), history_passes=0, last_step=dict(t='2026-11-14 05:58'),
         r13=dict(A=dict(status='בוצע', days=10), B=dict(B1=dict(status='אין נתונים')), C=dict(status='בוצע')))
lp = SC.lab_part(L, NOW)
check('lab: a rule waiting for approval is a warning that names it', any(v['level'] == 'warn' and 'כלל ב' in v['text'] for v in lp['verdicts']), lp['verdicts'])
check('lab: a demoted rule is a warning', any('כלל ג' in v['text'] and v['level'] == 'warn' for v in lp['verdicts']))
check('lab: counts, longest forward test, eligible and approved lists, best live first', lp['live_days'] == 200 and [x['id'] for x in lp['eligible']] == ['b'] and [x['name'] for x in lp['approved']] == ['כלל ד'] and lp['best_live'][0]['name'] == 'כלל ב')
check('lab: a forward test stuck for 40 minutes is a warning', any('לא התקדם' in v['text'] for v in SC.lab_part(dict(L, last_step=dict(t='2026-11-14 05:20')), NOW)['verdicts']))
check('lab: round 13 status line present', any(v['area'] == 'סבב 13' for v in lp['verdicts']))
check('lab: missing lab is a warning, not a crash', SC.lab_part({'error': 'x'}, NOW)['level'] == 'warn')
# ---------------- forecasts
F = dict(dir=[dict(h=1, windows={'90': dict(n=10, skill_pct=5, verdict='מוקדם מדי')}), dict(h=7, windows={'90': dict(n=60, skill_pct=2.5, verdict='טוב מהנאיבית')}), dict(h=30, windows={'90': dict(n=60, skill_pct=-3, verdict='לא טוב מהתחזית הנאיבית')})],
         history=dict(dir=[dict(h=1, skill_vs_base=.24)]), swq_history={'0.02': dict(skill_vs_dir_only_pct=0., score=dict(verdict='לא טוב מהתחזית הנאיבית'))})
fp = SC.forecast_part(F, [dict(h=1, p_up=51.2, low=72000, high=76000)])
check('forecasts: under 30 checked = information; positive skill ok; negative skill warning', [r['level'] for r in fp['rows']] == ['info', 'ok', 'warn'], fp['rows'])
check('forecasts: current forecast and history line carried', fp['current'][0]['p_up'] == 51.2 and any('כל ההיסטוריה' in v['text'] for v in fp['verdicts']))
# ---------------- data
D = dict(record=dict(on=True, streams=[dict(name='bitstamp', label='Bitstamp', enabled=True, state='מחובר', last_age_s=.5, reconnects=0, gaps=0),
                                      dict(name='binance', label='Binance', enabled=True, state='מתחבר', last_age_s=900., reconnects=3, gaps=1, gap_minutes=15., error='timeout'),
                                      dict(name='cex', label='CEX.IO', enabled=False, state='כבוי', last_age_s=None)], budget_gb=20, size_gb=1.),
         sources=[dict(name='okx', state='כשל', err='HTTP 451'), dict(name='fred', state='תקין')],
         verify=dict(t='2026-11-13 06:00:00', summary=dict(ok=30, fail=1, not_checked=3), lines=[dict(name='שעון מול CEX.IO', ok=False, detail='הפרש 45 שניות'), dict(name='x', ok=True)]),
         macro=dict(upcoming=[dict(kind='FOMC', name='ריבית', t='2026-11-15 19:00', in_hours=37.)]))
dp = SC.data_part(D, NOW)
check('data: a stream silent 15 minutes is urgent; a disabled stream is ignored', any(v['level'] == 'bad' and 'Binance' in v['text'] for v in dp['verdicts']) and [s['name'] for s in dp['streams']] == ['bitstamp', 'binance'])
check('data: a failing source is a warning with its name', any(v['level'] == 'warn' and 'okx' in v['text'] for v in dp['verdicts']))
check('data: a failed verification line is urgent and named', any(v['level'] == 'bad' and 'שעון מול CEX.IO' in v['text'] for v in dp['verdicts']))
check('data: a 24-hour-old verification is fine; a 30-hour-old one is a warning', not any('לפני' in v['text'] and v['area'] == 'בדיקה' for v in dp['verdicts'])
      and any(v['area'] == 'בדיקה' and 'לפני 30' in v['text'] for v in SC.data_part(dict(D, verify=dict(D['verify'], t='2026-11-13 00:00:00')), NOW)['verdicts']))
dok = SC.data_part(dict(record=dict(on=True, streams=[D['record']['streams'][0]]), sources=[], verify=dict(t='2026-11-14 05:00:00', summary=dict(ok=30, fail=0), lines=[])), NOW)
check('data: all well gives only ok verdicts', dok['level'] == 'ok', dok['verdicts'])
# ---------------- research
R = json.load(open(os.path.join(app, 'research.json'), encoding='utf-8'))
rp = SC.research_part(R)
check('research.json has rounds 11, 12, 13 with name, status, result', all(k in R and R[k] and all(x.get('name') and x.get('status') and x.get('result') for x in R[k]) for k in ('round11', 'round12', 'round13')), [len(R.get(k) or []) for k in ('round11', 'round12', 'round13')])
check('research: rounds listed in order 2..13 and the bottom line found', [r['round'] for r in rp['rounds']][-3:] == ['11', '12', '13'] and rp['bottom'] and 'V7' in rp['bottom'], [r['round'] for r in rp['rounds']])
check('research: tools lists match research.json (same names)', [x['name'] for x in TL.ROUND11] == [x['name'] for x in R['round11']] and [x['name'] for x in TL.ROUND13] == [x['name'] for x in R['round13']])
txt = json.dumps(R['round11'] + R['round12'] + R['round13'], ensure_ascii=False)
check('research: key numbers from the result files are in the texts', all(x in txt for x in ('פי 4.31', 'פי 1.17', '0.66', 'פי 4.15', '3.94', '386', '126', 'פי 3.06', '+14')), [x for x in ('פי 4.31', 'פי 1.17', '0.66', 'פי 4.15', '3.94', '386', '126', 'פי 3.06', '+14') if x not in txt])
_r11p = os.path.join(os.environ.get('BOT_RESEARCH_SRC', ''), 'v17', 'r11a.json')                 # the research sources, only where they exist (not in the package)
r11 = json.load(open(_r11p)) if os.environ.get('BOT_RESEARCH_SRC') and os.path.exists(_r11p) else None
if r11: check('research: 11a numbers match r11a.json (24 positive, 2 beat holding, 0 beat V7, chosen 1.5/15)', r11['periods']['2022+']['positive']['real'] == 24 and r11['periods']['2022+']['beat_buy_hold']['real'] == 2 and r11['periods']['2022+']['beat_v7']['real'] == 0 and r11['chosen']['setting'] == '1.5/15')
# ---------------- whole scorecard
sc = SC.build(dict(version='BTC_Bot_Live_v7.9.zip', price=74906.4, accounts=[base, dict(base, name='spot2', label='שני', divergence_pct=7.)], margins=[dict(name='mg1', label='מרג׳ין', running=True, stage='paper', paper=dict(equity=100.1, pnl_pct=.1, wanted=.5, why='חלון'))],
                   paper=[dict(key='v7', name='V7', value=1000, stats=dict(n=40, ret_pct=1, hold_pct=2, vs_hold_pp=-1, max_dd_pct=-3))], lab=L, forecasts=F, forecast_now=[dict(h=1, p_up=51., low=1, high=2)], data=D, research=R,
                   system=dict(telegram=False, mem_mb=900, uptime_h=5, ws='מחובר')), NOW)
check('scorecard: attention lists urgent first, then warnings', sc['attention'] and sc['attention'][0]['level'] == 'bad' and all(RANK >= RANK2 for RANK, RANK2 in zip([SC.RANK[v['level']] for v in sc['attention']], [SC.RANK[v['level']] for v in sc['attention']][1:])))
check('scorecard: overall level is the worst; headline counts the items', sc['level'] == 'bad' and str(len(sc['attention'])) in sc['headline'] and sum(sc['counts'].values()) >= len(sc['attention']))
check('scorecard: Telegram missing is shown as information', any('טלגרם' in v['text'] for v in sc['system']['verdicts']))
check('system: memory given as (current, peak) like tools.proc_mem_mb() works; 3.2GB is normal, 5.5GB a warning', SC.system_part(dict(mem_mb=(5500., 5600.), telegram=True))['level'] == 'warn' and SC.system_part(dict(mem_mb=(3200., 3300.), telegram=True, uptime_h=2))['level'] == 'ok')
check('scorecard: JSON-serialisable', bool(json.dumps(sc, ensure_ascii=False)))
# ---------------- report text
t = SC.report_text(sc, dict(price_24h_pct=1.234, v7=dict(target=25, value=999.1, bot_pct=-.1, hold_pct=.3), lab_changes=['כלל ב: בבדיקה ← עבר, מחכה לאישורך']))
check('report: price, 24h change, V7, every account and the margin account', all(x in t for x in ('74,906$', '+1.2%', 'יעד ליבה 25%', 'ראשי', 'שני', 'מרג׳ין')), t[:400])
check('report: lab line and changes, forecast, data line, upcoming event, attention', all(x in t for x in ('מעבדה: 4 כללים', 'כלל ב: בבדיקה', 'תחזית כיוון', 'נתונים:', 'FOMC 2026-11-15 19:00', 'לתשומת לבך')), t)
check('report: ends with the disclaimer', t.rstrip().endswith('זה אינו ייעוץ השקעות'))
big = SC.build(dict(version='v', price=1, accounts=[dict(base, name=f'a{i}', label='חשבון ' + 'x' * 200, divergence_pct=9) for i in range(8)], lab=L, data=D, research=R, system={}), NOW)
tb = SC.report_text(big, dict(lab_changes=['שינוי ' + 'y' * 300] * 20))
check('report: never over the Telegram limit, still ends with the disclaimer', len(tb) <= 4096 and tb.rstrip().endswith('זה אינו ייעוץ השקעות'), len(tb))
secret = 'SECRETKEY123456789'
sc2 = SC.build(dict(version='v', price=1, accounts=[dict(base, key=secret, keys=dict(key=secret, secret=secret))], system=dict(telegram_token=secret)), NOW)
check('report and scorecard verdicts never carry a key or token passed in other fields', secret not in SC.report_text(sc2) and secret not in json.dumps([v for a in sc2['accounts'] for v in a['verdicts']] + sc2['attention'], ensure_ascii=False))
# ---------------- lab changes
ch, mp = SC.lab_changes({}, rows)
check('lab changes: first report has no changes (nothing to compare)', ch == [] and mp == {'a': 'testing', 'b': 'eligible', 'c': 'demoted', 'd': 'approved'})
rows2 = [dict(r) for r in rows]; rows2[0]['status'] = 'eligible'; rows2 = rows2[:3] + [dict(id='e', name='כלל ה', status='testing')]
ch2, _ = SC.lab_changes(mp, rows2)
check('lab changes: status change, new rule and removed rule reported', any('כלל א' in c and 'בבדיקה' in c for c in ch2) and any('כלל חדש: כלל ה' == c for c in ch2) and any('הוסרו' in c for c in ch2), ch2)
# ---------------- reporter schedule
home = tempfile.mkdtemp(prefix='sc_'); os.makedirs(f'{home}/state')
rp_ = SC.Reporter(home, 6)
check('reporter: due at the configured hour, not before or after', rp_.due(NOW) and not rp_.due(NOW.replace(hour=5)) and not rp_.due(NOW.replace(hour=7)))
t1 = rp_.make(sc, {}, rows); rp_.mark(NOW, t1)
check('reporter: once a day (not again the same day), again the next day', not rp_.due(NOW.replace(minute=30)) and rp_.due(NOW + dt.timedelta(days=1)))
rp2 = SC.Reporter(home, 6)
check('reporter: remembers the last day and the lab statuses after a restart', rp2.st.get('last_day') == '2026-11-14' and rp2.st.get('lab', {}).get('b') == 'eligible' and not rp2.due(NOW))
tt = rp2.make(sc, {}, rows2, test=True)
check('reporter: a test report is titled as a test and does not move the lab baseline', tt.startswith('דוח בדיקה') and rp2.st['lab'].get('a') == 'testing')
# ---------------- alerts
al = SC.Alerts(home)
D1 = dict(record=dict(streams=[dict(name='binance', label='Binance', enabled=True, state='מתחבר', last_age_s=700.)]), verify=dict(lines=[]))
m1 = al.check(D1, NOW)
check('alerts: a stream silent 11 minutes alerts once', len(m1) == 1 and 'Binance' in m1[0], m1)
check('alerts: not repeated while it lasts', al.check(D1, NOW + dt.timedelta(minutes=1)) == [])
m3 = al.check(dict(record=dict(streams=[dict(name='binance', label='Binance', enabled=True, state='מחובר', last_age_s=.2)]), verify=dict(lines=[])), NOW + dt.timedelta(minutes=2))
check('alerts: one message when it comes back, with the stream label', len(m3) == 1 and m3[0].startswith('✅') and 'Binance' in m3[0], m3)
Dq = dict(record=dict(streams=[dict(name='cex', label='CEX.IO', enabled=True, state='מתחבר', last_age_s=None)]), verify=dict(lines=[]))
check('alerts: a short reconnect (under 10 minutes) is not an alert', al.check(Dq, NOW) == [] and al.check(Dq, NOW + dt.timedelta(minutes=5)) == [])
check('alerts: still not connected after 10 minutes alerts', len(al.check(Dq, NOW + dt.timedelta(minutes=11))) == 1)
Dv = dict(record=dict(streams=[]), verify=dict(lines=[dict(name='שעון מול CEX.IO', ok=False, detail='45 שניות'), dict(name='y', ok=None)]))
mv = al.check(Dv, NOW + dt.timedelta(minutes=12))
check('alerts: a failed verification line alerts; an unchecked one does not; the cleared stream reports back', sum('בדיקת הנתונים נכשלה' in m for m in mv) == 1 and not any(': y' in m for m in mv), mv)
al2 = SC.Alerts(home)
check('alerts: open alerts survive a restart (no repeat after restart)', any(k.startswith('verify:') for k in al2.st['open']) and al2.check(Dv, NOW + dt.timedelta(minutes=13)) == [])
check('alerts: view lists open alerts and the log', al2.view()['open'] and al2.view()['log'])
# ---------------- pages and engine wiring (static)
eng = open(os.path.join(app, 'engine.py'), encoding='utf-8').read()
check('engine: version 8.x (7.9 scorecard kept), scorecard route, report routes, page served, research11 to the opportunities page',
      re.search(r"PKG='BTC_Bot_Live_v\d+\.\d+(\.\d+)?\.zip'", eng) is not None and "'/api/scorecard'" in eng and "'/api/report/'" in eng and "'/api/report/preview'" in eng and "'scorecard','timemachine'" in eng and 'research11=TL.ROUND11+TL.ROUND12+TL.ROUND13' in eng)
check('engine: export carries accounts, scorecard, alerts, every spot and margin account without keys', all(x in eng for x in ("('accounts',accounts_view)", "('scorecard',", "('spot_accounts',", "('margin_accounts',", "if k_!='keys'")))
check('engine: an alert goes to Telegram once (the event list records it without a second push)', "A.ev('alert:'+m_[:60],m_,False,0)" in eng and "A.ev('data',m_,True" not in eng)
check('engine: test report requires the page token (POST) and never returns the Telegram token', "def tg_now" in eng and "conf['telegram_token']" in eng.split('def tg_now')[1].split('\ndef ')[0] and "'text':t_" in eng)
o = open(os.path.join(app, 'orders.html'), encoding='utf-8').read()
check('orders page: account filter by real account (with exchange-made orders) and a lab-rule filter, saved and cleared', all(x in o for x in ('id="f_real"', 'id="f_lab"', "r.part=='כלל מהמעבדה'", "r.acct_key==f.rk", "o.f_lab=", "$('f_lab').checked=false")))
check('orders page: cancel works for every real account (acct passed)', "cancel(r.id,r.acct_key=='real'?'main':r.acct_key.slice(5))" in o and "/api/live/cancel?acct=" in o)
check('ledger names the lab sleeve', TL.SLEEVE_HE.get('lab') == 'כלל מהמעבדה')
s_ = open(os.path.join(app, 'scorecard.html'), encoding='utf-8').read()
check('scorecard page: nav, all nine sections, refresh, disclaimer', s_.count('<h2>') >= 8 and 'href="/scorecard"' in s_ and "fetch('/api/scorecard'" in s_ and 'זה אינו ייעוץ השקעות' in s_)
nav_ok = all('href="/scorecard"' in open(os.path.join(app, f), encoding='utf-8').read() for f in os.listdir(app) if f.endswith('.html'))
check('every page links the scorecard in its navigation', nav_ok)
tl = open(os.path.join(app, 'tools.html'), encoding='utf-8').read()
check('tools page: report hour, on/off, test button', all(x in tl for x in ('id="rhour"', 'id="ron"', 'rtest()', "/api/report/test", "/api/report/settings")))
mo = open(os.path.join(app, 'monitor.html'), encoding='utf-8').read(); op = open(os.path.join(app, 'opps.html'), encoding='utf-8').read()
check('research tab rows for rounds 11-13 (monitor) and the opportunities page table', all(x in mo for x in ('round11', 'round12', 'round13')) and "rows('res11',o.research11" in op)
# ---------------- checklist and README
root = os.path.join(here, '..')
ck = open(os.path.join(root, 'CHECKLIST.txt'), encoding='utf-8').read() if os.path.exists(os.path.join(root, 'CHECKLIST.txt')) else ''
items = [l for l in ck.splitlines() if re.match(r'^\s*\d+\.\d+', l)]
ST_ = ('[בוצע]', '[לא אפשרי כאן]', '[חלקי]', '[לא בוצע]')
check('checklist exists, every item has a status (בוצע / חלקי / לא בוצע / לא אפשרי כאן)', len(items) >= 40 and all(any(w in l for w in ST_) for l in items), (len(items), [l for l in items if not any(w in l for w in ST_)][:3]))
check('checklist covers the four phases 7.6, 7.7, 7.8, 7.9', all(f'{v}.' in ck for v in ('7.6', '7.7', '7.8', '7.9')))
rd = open(os.path.join(root, 'README.txt'), encoding='utf-8').read()
check('README keeps the 7.9 section (scorecard, report, alerts, research) under the 8.x and 9.x ones', 'חדש ב-7.9' in rd and 'חדש ב-8.0' in rd and re.search(r'גרסה [89]\.\d', rd) is not None and 'ציון' in rd and 'telegram_report_hour' in rd)
print('\nFAILED:', fails) if fails else print('\nALL PASSED')
sys.exit(1 if fails else 0)
